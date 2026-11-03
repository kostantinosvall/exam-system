from django.db.models import Avg, Count, Max, Min, StdDev, Variance
from exams.models import Result, Attempt, Test, Question, QuestionStatistics, Answer
import math


def test_statistics(test):
    """Στατιστικά για ΕΝΑ συγκεκριμένο τεστ."""
    results = Result.objects.filter(attempt__test=test)

    if not results.exists():
        return {
            'test_id': test.id,
            'title': test.title,
            'attempts_count': 0,
            'message': 'Κανείς δεν έχει δώσει ακόμα αυτό το τεστ.',
        }

    # ΕΝΑ query -> όλα τα μέτρα ταυτόχρονα
    stats = results.aggregate(
        count=Count('id'),
        average=Avg('score'),
        variance=Variance('score'),
        std_dev=StdDev('score'),
        highest=Max('score'),
        lowest=Min('score'),
        avg_se=Avg('standard_error'),
    )

    return {
        'test_id': test.id,
        'title': test.title,
        'difficulty_level': test.difficulty_level,
        'target_difficulty': test.target_difficulty,
        'attempts_count': stats['count'],
        'average_score': round(stats['average'], 2),
        'variance': round(stats['variance'], 2) if stats['variance'] else 0,
        'std_deviation': round(stats['std_dev'], 2) if stats['std_dev'] else 0,
        'highest_score': stats['highest'],
        'lowest_score': stats['lowest'],
        'average_standard_error': round(stats['avg_se'], 4) if stats['avg_se'] else None,
        'distribution': score_distribution(results),
    }


def score_distribution(results):
    """Κατανομή βαθμών σε 5 ζώνες (για ιστόγραμμα)."""
    bins = [
        ('0-20', 0, 20),
        ('21-40', 20, 40),
        ('41-60', 40, 60),
        ('61-80', 60, 80),
        ('81-100', 80, 100),
    ]
    distribution = []
    for label, low, high in bins:
        count = results.filter(score__gt=low, score__lte=high).count()
        if low == 0:
            count = results.filter(score__gte=0, score__lte=high).count()
        distribution.append({'range': label, 'count': count})
    return distribution


def course_statistics(course):
    """Σύγκριση ΟΛΩΝ των τεστ ενός μαθήματος."""
    tests = Test.objects.filter(course=course)

    comparison = []
    for test in tests:
        results = Result.objects.filter(attempt__test=test)
        if not results.exists():
            continue
        stats = results.aggregate(
            count=Count('id'), average=Avg('score'), variance=Variance('score')
        )
        comparison.append({
            'test_id': test.id,
            'title': test.title,
            'test_type': test.test_type,
            'difficulty_level': test.difficulty_level,
            'target_difficulty': test.target_difficulty,
            'attempts': stats['count'],
            'average_score': round(stats['average'], 2),
            'variance': round(stats['variance'], 2) if stats['variance'] else 0,
        })

    return {
        'course': course.name,
        'tests_compared': len(comparison),
        'tests': comparison,
    }


def question_analysis(course):
    """Ανάλυση ερωτήσεων: δυσκολία (πόσο εύκολες) + διάκριση (πόσο καλές)."""
    stats = QuestionStatistics.objects.filter(
        question__course=course, total_answers__gt=0
    ).select_related('question')

    analysis = []
    for s in stats:
        idx = s.difficulty_index          # ποσοστό σωστών (0-1). Υψηλό = εύκολη.

        # --- ΝΕΟ: δείκτης διάκρισης ---
        disc = compute_discrimination_index(s.question)
        # Τον αποθηκεύουμε ώστε το πεδίο του μοντέλου να πάψει να είναι null.
        if disc != s.discrimination_index:
            s.discrimination_index = disc
            s.save(update_fields=['discrimination_index'])

        # Σημαία δυσκολίας (όπως πριν)
        if idx >= 0.9:
            flag = 'πολύ εύκολη'
        elif idx <= 0.2:
            flag = 'πολύ δύσκολη'
        else:
            flag = 'καλή'

        # --- ΝΕΟ: σημαία διάκρισης ---
        if disc is None:
            disc_flag = 'ανεπαρκή δεδομένα'
        elif disc < 0:
            disc_flag = 'προβληματική (αρνητική)'
        elif disc < 0.2:
            disc_flag = 'αδύναμη'
        elif disc < 0.3:
            disc_flag = 'οριακή'
        else:
            disc_flag = 'καλή διάκριση'

        analysis.append({
            'question_id': s.question.id,
            'text': s.question.text[:60],
            'assigned_difficulty': s.question.difficulty,
            'times_answered': s.total_answers,
            'times_correct': s.correct_answers,
            'success_rate': round(idx, 3),
            'flag': flag,                          # <- αμετάβλητο
            'discrimination_index': disc,          # <- ΝΕΟ
            'discrimination_flag': disc_flag,      # <- ΝΕΟ
        })

    analysis.sort(key=lambda a: a['success_rate'])
    return {'course': course.name, 'questions_analyzed': len(analysis), 'questions': analysis}



MIN_RESPONSES_FOR_DISCRIMINATION = 5
def compute_discrimination_index(question):
    """
    Δείκτης διάκρισης μιας ερώτησης, ως point-biserial correlation.

    Συσχετίζει το "απάντησε σωστά;" (1/0) με τη συνολική βαθμολογία (score)
    του τεστ στο οποίο ανήκε η κάθε απάντηση.
      θετικός & υψηλός  -> καλή ερώτηση (οι δυνατοί τη βρίσκουν, οι αδύναμοι όχι)
      κοντά στο 0       -> δεν διακρίνει
      αρνητικός         -> προβληματική ερώτηση
    Επιστρέφει None όταν δεν υπάρχουν αρκετά/κατάλληλα δεδομένα.
    """
    # 1. Ζεύγη (is_correct, score) μόνο από ΟΛΟΚΛΗΡΩΜΕΝΕΣ προσπάθειες με βαθμό.
    rows = list(
        Answer.objects
        .filter(
            question=question,
            attempt__result__isnull=False,
            attempt__result__score__isnull=False,
        )
        .values_list('is_correct', 'attempt__result__score')
    )

    n = len(rows)
    if n < MIN_RESPONSES_FOR_DISCRIMINATION:
        return None

    correct_scores = [s for (c, s) in rows if c]
    wrong_scores   = [s for (c, s) in rows if not c]
    all_scores     = [s for (c, s) in rows]

    n1 = len(correct_scores)
    # Αν όλοι σωστά ή όλοι λάθος, δεν υπάρχει διάκριση προς μέτρηση.
    if n1 == 0 or n1 == n:
        return None

    p = n1 / n   # ποσοστό επιτυχίας

    # 2. Μέσος όρος & πληθυσμιακή τυπική απόκλιση ΟΛΩΝ των βαθμών.
    mean_all = sum(all_scores) / n
    variance = sum((s - mean_all) ** 2 for s in all_scores) / n
    sd = math.sqrt(variance)
    if sd == 0:            # όλοι πήραν τον ίδιο βαθμό -> αδύνατο να μετρηθεί
        return None

    # 3. Ο τύπος του point-biserial.
    mean_correct = sum(correct_scores) / len(correct_scores)
    mean_wrong   = sum(wrong_scores) / len(wrong_scores)
    r_pb = ((mean_correct - mean_wrong) / sd) * math.sqrt(p * (1 - p))

    return round(r_pb, 3)

