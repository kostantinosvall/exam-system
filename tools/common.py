"""
common.py
---------
Κοινός κώδικας για τα πειράματα του Κεφαλαίου 6.

Περιέχει:
  * generate():  αντίγραφο της λογικής του exams/services/test_generator.py
                 (generate_test), χωρίς το ORM. Η επιλογή ερωτήσεων, οι έλεγχοι
                 και η χρήση της random είναι ίδιες γραμμή προς γραμμή. Η μόνη
                 διαφορά είναι ότι οι ερωτήσεις δίνονται ως λίστα αντικειμένων
                 στη μνήμη αντί να ανακτώνται από τη βάση, και ότι δεν
                 αποθηκεύεται Test στη βάση.
  * discrimination(): αντίγραφο της λογικής του compute_discrimination_index
                 του exams/services/statistics.py.
  * standard_error(): αντίγραφο του calculate_standard_error του
                 exams/services/scoring.py.
  * bank_a(), bank_b(): οι δύο τράπεζες δοκιμής της ενότητας 6.1.1.

Αν αλλάξει ο κώδικας της εφαρμογής (π.χ. το k ή ο δείκτης διάκρισης),
πρέπει να αλλάξει και εδώ, ώστε τα πειράματα να αφορούν τον ίδιο κώδικα.
"""
import math
import random

DIFFICULTY_RANGES = {
    'easy':   (0, 50),
    'medium': (50, 70),
    'hard':   (70, 100),
}


class TestGenerationError(Exception):
    pass


class Q:
    """Ελάχιστη αναπαράσταση ερώτησης: αναγνωριστικό και δυσκολία."""
    __slots__ = ('id', 'difficulty')

    def __init__(self, qid, difficulty):
        self.id = qid
        self.difficulty = difficulty


def generate(pool, difficulty_level, num_questions=10,
             candidate_pool_size=4, attempts_log=None):
    """Αντίγραφο του generate_test. Επιστρέφει (ερωτήσεις, άθροισμα, προειδοποίηση).

    Αν δοθεί attempts_log (λίστα), προστίθεται σε αυτήν σε ποια από τις
    20 προσπάθειες βρέθηκε η λύση (1 = πρώτη).
    """
    if difficulty_level not in DIFFICULTY_RANGES:
        raise TestGenerationError(f'Άγνωστο επίπεδο: {difficulty_level}')
    low, high = DIFFICULTY_RANGES[difficulty_level]

    if len(pool) < num_questions:
        raise TestGenerationError(
            f'Χρειάζονται {num_questions} ερωτήσεις, υπάρχουν {len(pool)}.')
    variety_warning = len(pool) < num_questions * 2

    by_diff = sorted(pool, key=lambda q: q.difficulty)
    min_possible = sum(q.difficulty for q in by_diff[:num_questions])
    max_possible = sum(q.difficulty for q in by_diff[-num_questions:])
    if high < min_possible or low > max_possible:
        raise TestGenerationError(
            f'Αδύνατη δυσκολία {low}-{high}. Εφικτό εύρος αθροίσματος: '
            f'{min_possible:.1f}-{max_possible:.1f}.')

    target_sum = (low + high) / 2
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
            if attempts_log is not None:
                attempts_log.append(attempt + 1)
            return chosen, current_sum, variety_warning

    raise TestGenerationError(
        f'Δεν βρέθηκε έγκυρος συνδυασμός για δυσκολία {low}-{high}.')


def standard_error(correct_count, total_count):
    """Αντίγραφο του calculate_standard_error."""
    if total_count == 0:
        return None
    p = correct_count / total_count
    return math.sqrt(p * (1 - p) / total_count)


MIN_RESPONSES_FOR_DISCRIMINATION = 5


def discrimination(rows):
    """Αντίγραφο του compute_discrimination_index.

    rows: λίστα από (is_correct, score) για μία ερώτηση.
    """
    n = len(rows)
    if n < MIN_RESPONSES_FOR_DISCRIMINATION:
        return None
    correct_scores = [s for (c, s) in rows if c]
    wrong_scores = [s for (c, s) in rows if not c]
    all_scores = [s for (c, s) in rows]
    n1 = len(correct_scores)
    if n1 == 0 or n1 == n:
        return None
    p = n1 / n
    mean_all = sum(all_scores) / n
    variance = sum((s - mean_all) ** 2 for s in all_scores) / n
    sd = math.sqrt(variance)
    if sd == 0:
        return None
    mean_correct = sum(correct_scores) / len(correct_scores)
    mean_wrong = sum(wrong_scores) / len(wrong_scores)
    r_pb = ((mean_correct - mean_wrong) / sd) * math.sqrt(p * (1 - p))
    return round(r_pb, 3)


def discrimination_corrected(rows, num_questions=10):
    """Διορθωμένος δείκτης (corrected item-total): ο βαθμός υπολογίζεται
    χωρίς την ίδια την ερώτηση, δηλαδή αφαιρούνται 100/m μονάδες όταν η
    απάντηση ήταν σωστή."""
    w = 100 / num_questions
    return discrimination([(c, s - w * c) for (c, s) in rows])


def bank_a():
    """Τράπεζα Α: η τράπεζα του tests.py (30 ερωτήσεις, δυσκολίες 1..10 × 3)."""
    return [Q(i, 1 + (i % 10)) for i in range(30)]


def bank_b():
    """Τράπεζα Β: 100 ερωτήσεις, δυσκολίες 0..10 με βήμα 0,5, τυχαία.

    ΠΡΟΣΟΧΗ: καταναλώνει τυχαίους αριθμούς, οπότε πρέπει να καλείται αμέσως
    μετά το random.seed(...) για να είναι η τράπεζα πάντα ίδια.
    """
    return [Q(i, random.choice([x / 2 for x in range(0, 21)])) for i in range(100)]


def level_label(level):
    return {'easy': 'Εύκολο', 'medium': 'Μεσαίο', 'hard': 'Δύσκολο'}[level]
