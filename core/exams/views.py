from django.shortcuts import render
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from .models import Question, User, Course, Test, TestQuestion, Attempt, Result
from .serializers import QuestionSerializer, RegisterSerializer, StudentQuestionSerializer
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .authentication import JWTAuthentication
import jwt
import datetime
from django.conf import settings
from .serializers import RegisterSerializer
from .permissions import IsTeacher, IsOwner, IsStudent
from django.db.models import ProtectedError, Count
from .services.test_generator import generate_test, TestGenerationError
from .services.scoring import score_attempt, ScoringError
from .services.statistics import test_statistics, course_statistics, question_analysis
from django.utils import timezone


@api_view(['GET'])
def get_questions(request):
    questions = Question.objects.all()
    serializer = QuestionSerializer(questions, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def create_question(request):
    serializer = QuestionSerializer(data=request.data)
    if serializer.is_valid():
        question = serializer.save(created_by=request.user)
        return Response(QuestionSerializer(question).data, status=201)
    return Response(serializer.errors, status=400)

@api_view(['POST'])
def register(request):
    serializer = RegisterSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()
        return Response({"message": "User created"}, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def login(request):

    username = request.data.get('username')
    password = request.data.get('password')

    try:
        user = User.objects.get(username=username)

    except User.DoesNotExist:
        return Response({"error": "Invalid username"}, status=401)

    if not user.check_password(password):
        return Response({"error": "Invalid password"}, status=401)

    payload = {
        'id': user.id,
        'role': user.role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }

    token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

    return Response({
        'token': token,
        'role': user.role,
        'username': user.username
    })

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user
    return Response({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,
    })

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def logout(request):
    return Response({
        'message': 'Αποσυνδεθήκατε. Διαγράψτε το token από τον client.'
    })

@api_view(['PUT'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def update_question(request, question_id):
    try:
        question = Question.objects.get(id=question_id)
    except Question.DoesNotExist:
        return Response({'error': 'Η ερώτηση δεν βρέθηκε.'}, status=404)

    owner = IsOwner()
    if not owner.has_object_permission(request, None, question):
        return Response({'error': owner.message}, status=403)

    serializer = QuestionSerializer(question, data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=400)

@api_view(['DELETE'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def delete_question(request, question_id):
    try:
        question = Question.objects.get(id=question_id)
    except Question.DoesNotExist:
        return Response({'error': 'Η ερώτηση δεν βρέθηκε.'}, status=404)

    owner = IsOwner()
    if not owner.has_object_permission(request, None, question):
        return Response({'error': owner.message}, status=403)

    try:
        question.delete()
    except ProtectedError:
        return Response(
            {'error': 'Δεν μπορείτε να διαγράψετε ερώτηση που χρησιμοποιείται '
                      'σε τεστ ή έχει ήδη απαντηθεί.'},
            status=409
        )

    return Response({'message': 'Η ερώτηση διαγράφηκε.'}, status=200)

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def my_questions(request):
    questions = Question.objects.filter(created_by=request.user)
    
    course_name = request.query_params.get('course')
    if course_name:
        questions = questions.filter(course__name=course_name)

    questions = questions.order_by('difficulty', 'text')

    serializer = QuestionSerializer(questions, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def generate_random_test(request):
    course_name = request.data.get('course')
    difficulty_level = request.data.get('difficulty_level', 'medium')

    if not course_name:
        return Response({'error': 'Απαιτείται το μάθημα (course).'}, status=400)

    try:
        course = Course.objects.get(name=course_name)
    except Course.DoesNotExist:
        return Response({'error': 'Το μάθημα δεν βρέθηκε.'}, status=404)

    try:
        test, variety_warning = generate_test(course, difficulty_level)
    except TestGenerationError as e:
        return Response({'error': str(e)}, status=400)

    questions = [
        {
            'position': tq.position,
            'question_id': tq.question.id,
            'text': tq.question.text,
            'difficulty': tq.question.difficulty,
        }
        for tq in test.test_questions.all()
    ]
    return Response({
        'test_id': test.id,
        'title': test.title,
        'difficulty_level': test.difficulty_level,
        'target_difficulty': round(test.target_difficulty, 1),
        'total_time_minutes': test.total_time_minutes(),
        'questions': questions,
        'variety_warning': variety_warning,
    }, status=201)

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def create_manual_test(request):
    title = request.data.get('title')
    course_name = request.data.get('course')
    question_ids = request.data.get('question_ids', [])
    minutes_per_question = request.data.get('minutes_per_question', 2)

    if not title or not course_name:
        return Response({'error': 'Απαιτούνται τίτλος και μάθημα.'}, status=400)
    if not question_ids:
        return Response({'error': 'Επιλέξτε τουλάχιστον μία ερώτηση.'}, status=400)

    try:
        course = Course.objects.get(name=course_name)
    except Course.DoesNotExist:
        return Response({'error': 'Το μάθημα δεν βρέθηκε.'}, status=404)

    
    questions = []
    for qid in question_ids:
        try:
            q = Question.objects.get(id=qid)
        except Question.DoesNotExist:
            return Response({'error': f'Η ερώτηση {qid} δεν βρέθηκε.'}, status=404)
        if q.course != course:
            return Response(
                {'error': f'Η ερώτηση {qid} δεν ανήκει στο μάθημα "{course_name}".'},
                status=400
            )
        questions.append(q)

    total_difficulty = sum(q.difficulty for q in questions)

    test = Test.objects.create(
        title=title,
        test_type='manual',
        instructor=request.user,
        course=course,
        target_difficulty=total_difficulty,
        total_questions=len(questions),
        minutes_per_question=minutes_per_question,
    )
    for position, question in enumerate(questions, start=1):
        TestQuestion.objects.create(test=test, question=question, position=position)

    return Response({
        'test_id': test.id,
        'title': test.title,
        'test_type': test.test_type,
        'total_questions': test.total_questions,
        'target_difficulty': round(total_difficulty, 1),
        'total_time_minutes': test.total_time_minutes(),
    }, status=201)

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def available_tests(request):
    course_name = request.query_params.get('course')

    if not course_name:
        return Response({'error': 'Απαιτείται το μάθημα (course).'}, status=400)

    try:
        course = Course.objects.get(name=course_name)
    except Course.DoesNotExist:
        return Response({'error': 'Το μάθημα δεν βρέθηκε.'}, status=404)

    manual_tests = Test.objects.filter(course=course, test_type='manual')

    return Response({
        'course': course.name,
        'random_available': True,
        'teacher_tests': [
            {
                'test_id': t.id,
                'title': t.title,
                'total_questions': t.total_questions,
                'total_time_minutes': t.total_time_minutes(),
            }
            for t in manual_tests
        ],
    })

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def start_test(request, test_id):
    try:
        test = Test.objects.get(id=test_id)
    except Test.DoesNotExist:
        return Response({'error': 'Το τεστ δεν βρέθηκε.'}, status=404)

    
    existing = Attempt.objects.filter(
        student=request.user, test=test, finished_at__isnull=True
    ).first()

    if existing:
        attempt = existing          
    else:
        attempt = Attempt.objects.create(student=request.user, test=test)

    questions = [
        {
            'position': tq.position,
            **StudentQuestionSerializer(tq.question).data,
        }
        for tq in test.test_questions.all()
    ]

    return Response({
        'attempt_id': attempt.id,
        'test_id': test.id,
        'title': test.title,
        'total_questions': test.total_questions,
        'total_time_minutes': test.total_time_minutes(),
        'started_at': attempt.started_at,
        'questions': questions,
    }, status=201)

@api_view(['POST'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def submit_test(request, attempt_id):
    try:
        attempt = Attempt.objects.get(id=attempt_id)
    except Attempt.DoesNotExist:
        return Response({'error': 'Η προσπάθεια δεν βρέθηκε.'}, status=404)

    # Ο μαθητής υποβάλλει ΜΟΝΟ τη δική του προσπάθεια
    if attempt.student != request.user:
        return Response({'error': 'Δεν έχετε πρόσβαση σε αυτή την προσπάθεια.'}, status=403)

    answers_data = request.data.get('answers', [])

    try:
        result, info = score_attempt(attempt, answers_data)
    except ScoringError as e:
        return Response({'error': str(e)}, status=400)

    return Response({
        'attempt_id': attempt.id,
        'score': result.score,
        'correct_count': info['correct_count'],
        'total_questions': info['total_questions'],
        'standard_error': result.standard_error,
        'score_range': {
            'low': round(max(0, result.score - result.standard_error * 100), 1),
            'high': round(min(100, result.score + result.standard_error * 100), 1),
        } if result.standard_error is not None else None,
        'time_expired': info['time_expired'],
        'elapsed_minutes': info['elapsed_minutes'],
    }, status=200)

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def test_stats(request, test_id):
    try:
        test = Test.objects.get(id=test_id)
    except Test.DoesNotExist:
        return Response({'error': 'Το τεστ δεν βρέθηκε.'}, status=404)
    return Response(test_statistics(test))


@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def course_stats(request):
    course_name = request.query_params.get('course')
    if not course_name:
        return Response({'error': 'Απαιτείται το μάθημα (course).'}, status=400)
    try:
        course = Course.objects.get(name=course_name)
    except Course.DoesNotExist:
        return Response({'error': 'Το μάθημα δεν βρέθηκε.'}, status=404)
    return Response(course_statistics(course))


@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def question_stats(request):
    course_name = request.query_params.get('course')
    if not course_name:
        return Response({'error': 'Απαιτείται το μάθημα (course).'}, status=400)
    try:
        course = Course.objects.get(name=course_name)
    except Course.DoesNotExist:
        return Response({'error': 'Το μάθημα δεν βρέθηκε.'}, status=404)
    return Response(question_analysis(course))

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def list_courses(request):
    courses = Course.objects.all().order_by('name')
    return Response([{'id': c.id, 'name': c.name} for c in courses])

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def my_courses_summary(request):
    """Τα μαθήματα του καθηγητή με το πλήθος ερωτήσεων του καθενός."""
    questions = Question.objects.filter(created_by=request.user)

    summary = (
        questions
        .values('course__name')                 # ομαδοποίησε ανά μάθημα
        .annotate(count=Count('id'))            # μέτρησε ερωτήσεις ανά ομάδα
        .order_by('course__name')               # αλφαβητικά τα μαθήματα
    )

    result = []
    for row in summary:
        result.append({
            'course': row['course__name'] or 'Χωρίς μάθημα',
            'count': row['count'],
        })
    return Response(result)

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def get_question(request, question_id):
    try:
        question = Question.objects.get(id=question_id)
    except Question.DoesNotExist:
        return Response({'error': 'Η ερώτηση δεν βρέθηκε.'}, status=404)

    # Μόνο ο δημιουργός βλέπει τις πλήρεις λεπτομέρειες για edit
    owner = IsOwner()
    if not owner.has_object_permission(request, None, question):
        return Response({'error': owner.message}, status=403)

    return Response(QuestionSerializer(question).data)
@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def my_tests_summary(request):
    """Μαθήματα του καθηγητή με το πλήθος τεστ του καθενός (για folders)."""
    tests = Test.objects.filter(instructor=request.user)

    summary = (
        tests
        .values('course__name')
        .annotate(count=Count('id'))
        .order_by('course__name')
    )

    result = []
    for row in summary:
        result.append({
            'course': row['course__name'] or 'Χωρίς μάθημα',
            'count': row['count'],
        })
    return Response(result)


@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def my_tests(request):
    """Τα τεστ του καθηγητή, προαιρετικά ανά μάθημα."""
    tests = Test.objects.filter(instructor=request.user)

    course_name = request.query_params.get('course')
    if course_name:
        tests = tests.filter(course__name=course_name)

    tests = tests.order_by('-created_at')   # νεότερα πρώτα

    result = []
    for t in tests:
        result.append({
            'test_id': t.id,
            'title': t.title,
            'test_type': t.test_type,
            'total_questions': t.total_questions,
            'total_time_minutes': t.total_time_minutes(),
            'target_difficulty': t.target_difficulty,
            'difficulty_level': t.difficulty_level,
        })
    return Response(result)


@api_view(['DELETE'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsTeacher])
def delete_test(request, test_id):
    try:
        test = Test.objects.get(id=test_id)
    except Test.DoesNotExist:
        return Response({'error': 'Το τεστ δεν βρέθηκε.'}, status=404)

    # Μόνο ο δημιουργός του τεστ
    if test.instructor != request.user:
        return Response({'error': 'Μπορείτε να διαγράψετε μόνο τα δικά σας τεστ.'}, status=403)

    test.delete()
    return Response({'message': 'Το τεστ διαγράφηκε.'}, status=200)

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def attempt_questions(request, attempt_id):
    try:
        attempt = Attempt.objects.get(id=attempt_id)
    except Attempt.DoesNotExist:
        return Response({'error': 'Η προσπάθεια δεν βρέθηκε.'}, status=404)

    # Μόνο η δική του προσπάθεια
    if attempt.student != request.user:
        return Response({'error': 'Δεν έχετε πρόσβαση.'}, status=403)

    # Ήδη υποβληθείσα;
    if attempt.finished_at is not None:
        return Response({'error': 'Το τεστ έχει ήδη υποβληθεί.'}, status=400)

    test = attempt.test

    # Υπολογισμός υπολειπόμενου χρόνου
    elapsed = (timezone.now() - attempt.started_at).total_seconds()
    total_seconds = test.total_time_minutes() * 60
    seconds_left = max(0, total_seconds - elapsed)

    # Οι ερωτήσεις ΧΩΡΙΣ σωστές απαντήσεις (StudentQuestionSerializer)
    questions = [
        {'position': tq.position, **StudentQuestionSerializer(tq.question).data}
        for tq in test.test_questions.all()
    ]

    return Response({
        'attempt_id': attempt.id,
        'title': test.title,
        'seconds_left': seconds_left,
        'total_time_minutes': test.total_time_minutes(),
        'questions': questions,
    })

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def my_attempts(request):
    attempts = (
        Attempt.objects
        .filter(student=request.user, finished_at__isnull=False)   # μόνο ολοκληρωμένες
        .order_by('-finished_at')                                  # νεότερες πρώτα
    )

    result = []
    for a in attempts:
        # Το result μπορεί να μην υπάρχει αν κάτι πήγε στραβά — προστασία
        score = None
        se = None
        if hasattr(a, 'result'):
            score = a.result.score
            se = a.result.standard_error

        result.append({
            'attempt_id': a.id,
            'test_title': a.test.title,
            'course': a.test.course.name if a.test.course else '—',
            'finished_at': a.finished_at,
            'score': score,
            'standard_error': se,
        })
    return Response(result)

@api_view(['GET', 'PUT'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def profile(request):
    user = request.user          # <-- ΑΠΟ ΤΟ TOKEN, όχι από input

    # ---------- GET: δώσε τα τρέχοντα στοιχεία ----------
    if request.method == 'GET':
        return Response({
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'created_at': user.created_at,
        })

    # ---------- PUT: ενημέρωση ----------
    new_username = (request.data.get('username') or '').strip()
    new_email = (request.data.get('email') or '').strip()
    current_password = request.data.get('current_password') or ''
    new_password = request.data.get('new_password') or ''

    if not new_username:
        return Response({'error': 'Το όνομα χρήστη είναι υποχρεωτικό.'}, status=400)
    if not new_email:
        return Response({'error': 'Το email είναι υποχρεωτικό.'}, status=400)

    # Μοναδικότητα — εξαιρώντας τον ΕΑΥΤΟ του
    if User.objects.filter(username=new_username).exclude(id=user.id).exists():
        return Response({'error': 'Το όνομα χρήστη χρησιμοποιείται ήδη.'}, status=400)
    if User.objects.filter(email=new_email).exclude(id=user.id).exists():
        return Response({'error': 'Το email χρησιμοποιείται ήδη.'}, status=400)

    # Αλλαγή κωδικού (προαιρετική)
    if new_password:
        if not current_password:
            return Response({'error': 'Δώστε τον τρέχοντα κωδικό για να τον αλλάξετε.'}, status=400)
        if not user.check_password(current_password):
            return Response({'error': 'Ο τρέχων κωδικός είναι λανθασμένος.'}, status=400)
        if len(new_password) < 6:
            return Response({'error': 'Ο νέος κωδικός πρέπει να έχει τουλάχιστον 6 χαρακτήρες.'}, status=400)
        user.set_password(new_password)

    user.username = new_username
    user.email = new_email
    user.save()

    return Response({
        'message': 'Τα στοιχεία ενημερώθηκαν.',
        'username': user.username,
        'email': user.email,
        'role': user.role,
    })

@api_view(['GET'])
@authentication_classes([JWTAuthentication])
@permission_classes([IsStudent])
def test_info(request, test_id):
    try:
        test = Test.objects.get(id=test_id)
    except Test.DoesNotExist:
        return Response({'error': 'Το τεστ δεν βρέθηκε.'}, status=404)

    # Πόσες φορές το έχει ΟΛΟΚΛΗΡΩΣΕΙ αυτός ο μαθητής
    completed = Attempt.objects.filter(
        student=request.user, test=test, finished_at__isnull=False
    ).count()

    # Έχει ΑΝΟΙΧΤΗ προσπάθεια; (διακόπηκε στη μέση)
    has_open = Attempt.objects.filter(
        student=request.user, test=test, finished_at__isnull=True
    ).exists()

    return Response({
        'test_id': test.id,
        'title': test.title,
        'course': test.course.name if test.course else '—',
        'total_questions': test.total_questions,
        'total_time_minutes': test.total_time_minutes(),
        'test_type': test.test_type,
        'completed_attempts': completed,
        'has_open_attempt': has_open,
    })