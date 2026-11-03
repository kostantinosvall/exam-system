import math
from django.utils import timezone
from exams.models import Answer, Result, Option, QuestionStatistics, Attempt
from django.db import transaction


class ScoringError(Exception):
    
    pass


def is_answer_correct(question, selected_option_id):
    
    if selected_option_id is None:
        return False, None
    try:
        option = Option.objects.get(id=selected_option_id, question=question)
    except Option.DoesNotExist:
        raise ScoringError(
            f'Η επιλογή {selected_option_id} δεν ανήκει στην ερώτηση {question.id}.'
        )
    return option.is_correct, option


def calculate_standard_error(correct_count, total_count):
    
    if total_count == 0:
        return None
    p = correct_count / total_count
    return math.sqrt(p * (1 - p) / total_count)

@transaction.atomic
def score_attempt(attempt, answers_data):
    

    attempt = Attempt.objects.select_for_update().get(id=attempt.id)
    if attempt.finished_at is not None:
        raise ScoringError('Αυτή η προσπάθεια έχει ήδη υποβληθεί.')

    test = attempt.test

    # 1. Χρονικό όριο: το ΕΠΙΒΑΛΛΕΙ ο server, όχι ο client
    now = timezone.now()
    elapsed_minutes = (now - attempt.started_at).total_seconds() / 60
    allowed_minutes = test.total_time_minutes()
    time_expired = elapsed_minutes > (allowed_minutes + 0.5)   # 30s ανοχή δικτύου

    # 2. Οι ερωτήσεις του τεστ (η μόνη έγκυρη λίστα)
    test_questions = {tq.question.id: tq.question for tq in test.test_questions.all()}

    # 3. Χαρτογράφησε τις απαντήσεις που ήρθαν
    submitted = {a.get('question_id'): a for a in answers_data}

    correct_count = 0

    for question_id, question in test_questions.items():
        answer_data = submitted.get(question_id)

        if answer_data is None or time_expired:
            
            selected_option = None
            correct = False
            response_time = None
        else:
            selected_option_id = answer_data.get('selected_option_id')
            correct, selected_option = is_answer_correct(question, selected_option_id)
            response_time = answer_data.get('response_time')

        if correct:
            correct_count += 1

        Answer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=selected_option,
            response_time=response_time,
            is_correct=correct,
        )
        update_question_statistics(question, correct)

    # 4. Βαθμός & standard error
    total = len(test_questions)
    score = (correct_count / total) * 100 if total else 0
    se = calculate_standard_error(correct_count, total)

    # 5. Κλείσε την προσπάθεια
    attempt.finished_at = now
    attempt.save()

    result = Result.objects.create(
        attempt=attempt,
        score=round(score, 2),
        standard_error=round(se, 4) if se is not None else None,
    )

    return result, {
        'correct_count': correct_count,
        'total_questions': total,
        'time_expired': time_expired,
        'elapsed_minutes': round(elapsed_minutes, 2),
    }


def update_question_statistics(question, was_correct):
    """Ενημερώνει τους μετρητές στατιστικών της ερώτησης."""
    stats, _ = QuestionStatistics.objects.get_or_create(question=question)
    stats.total_answers += 1
    if was_correct:
        stats.correct_answers += 1
    stats.difficulty_index = stats.correct_answers / stats.total_answers
    stats.save()