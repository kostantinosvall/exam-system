import random
from exams.models import Question, Test, TestQuestion



DIFFICULTY_RANGES = {
    'easy':   (0, 50),
    'medium': (50, 70),
    'hard':   (70, 100),
}


class TestGenerationError(Exception):
    """Πετιέται όταν είναι αδύνατο να παραχθεί τεστ με τα δοσμένα κριτήρια."""
    pass


def generate_test(course, difficulty_level, instructor=None,
                  num_questions=10, minutes_per_question=2,
                  candidate_pool_size=4):

    
    if difficulty_level not in DIFFICULTY_RANGES:
        raise TestGenerationError(f'Άγνωστο επίπεδο: {difficulty_level}')
    low, high = DIFFICULTY_RANGES[difficulty_level]

    pool = list(Question.objects.filter(course=course))

    if len(pool) < num_questions:
        raise TestGenerationError(
            f'Χρειάζονται {num_questions} ερωτήσεις, υπάρχουν {len(pool)}.'
        )
    variety_warning = None
    if len(pool) < num_questions * 2:
        variety_warning = (
            f'Η τράπεζα έχει {len(pool)} ερωτήσεις για τεστ {num_questions}. '
            f'Για ουσιαστική ποικιλία, προσθέστε περισσότερες (ιδανικά '
            f'{num_questions * 3}+).'
        )

    by_diff = sorted(pool, key=lambda q: q.difficulty)
    min_possible = sum(q.difficulty for q in by_diff[:num_questions])
    max_possible = sum(q.difficulty for q in by_diff[-num_questions:])
    if high < min_possible or low > max_possible:
        raise TestGenerationError(
            f'Αδύνατη δυσκολία {low}-{high}. Εφικτό εύρος αθροίσματος: '
            f'{min_possible:.1f}-{max_possible:.1f}.'
        )

    target_sum = (low + high) / 2
    selected = None
    final_sum = 0

    for attempt in range(20):
        available = pool[:]          
        random.shuffle(available)  
        chosen = []
        current_sum = 0

        for _ in range(num_questions):
            remaining = num_questions - len(chosen)
            ideal_next = (target_sum - current_sum) / remaining
            available.sort(key=lambda q: abs(q.difficulty - ideal_next))
            k = min(candidate_pool_size, len(available))
            best = random.choice(available[:k])
            chosen.append(best)
            current_sum += best.difficulty
            available.remove(best)

        if low <= current_sum <= high:   
            selected = chosen
            final_sum = current_sum
            break

    if selected is None:
        raise TestGenerationError(
            f'Δεν βρέθηκε έγκυρος συνδυασμός για δυσκολία {low}-{high} '
            f'μετά από πολλές προσπάθειες.'
        )

    test = Test.objects.create(
        title=f'{course.name} - {difficulty_level} (τυχαίο)',
        test_type='auto',
        instructor=instructor,
        course=course,
        difficulty_level=difficulty_level,
        target_difficulty=final_sum,
        total_questions=num_questions,
        minutes_per_question=minutes_per_question,
    )
    for position, question in enumerate(selected, start=1):
        TestQuestion.objects.create(test=test, question=question, position=position)

    return test, variety_warning