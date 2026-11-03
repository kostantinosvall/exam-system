from django.test import TestCase
from exams.models import Course, Question, Option, User, Test, TestQuestion
from exams.services.test_generator import (
    generate_test, TestGenerationError, DIFFICULTY_RANGES
)
from exams.services.scoring import calculate_standard_error


class TestGeneratorTestCase(TestCase):

    def setUp(self):
        self.teacher = User.objects.create(
            username='prof_test', email='prof@test.com', role='teacher'
        )
        self.course = Course.objects.create(name='Δοκιμαστικό Μάθημα')

        
        for i in range(30):
            difficulty = 1 + (i % 10)      
            q = Question.objects.create(
                text=f'Ερώτηση {i}', difficulty=difficulty,
                question_type='mcq', course=self.course, created_by=self.teacher,
            )
            Option.objects.create(question=q, text='Σωστή', is_correct=True)
            Option.objects.create(question=q, text='Λάθος', is_correct=False)

    def test_generates_ten_questions(self):
        test, _ = generate_test(self.course, 'medium')
        self.assertEqual(test.test_questions.count(), 10)

    def test_difficulty_within_range_always(self):
        
        for level in ['easy', 'medium', 'hard']:
            low, high = DIFFICULTY_RANGES[level]
            for run in range(20):
                test, _ = generate_test(self.course, level)
                total = sum(
                    tq.question.difficulty for tq in test.test_questions.all()
                )
                self.assertGreaterEqual(
                    total, low,
                    f'{level} run {run}: άθροισμα {total} < {low}'
                )
                self.assertLessEqual(
                    total, high,
                    f'{level} run {run}: άθροισμα {total} > {high}'
                )

    def test_positions_are_sequential(self):
        test, _ = generate_test(self.course, 'medium')
        positions = [tq.position for tq in test.test_questions.all()]
        self.assertEqual(positions, list(range(1, 11)))

    def test_no_duplicate_questions(self):
        test, _ = generate_test(self.course, 'medium')
        ids = [tq.question.id for tq in test.test_questions.all()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_produces_variety(self):
        
        signatures = set()
        for _ in range(10):
            test, _ = generate_test(self.course, 'medium')
            ids = tuple(sorted(tq.question.id for tq in test.test_questions.all()))
            signatures.add(ids)
        self.assertGreater(
            len(signatures), 1,
            'Ο αλγόριθμος παρήγαγε πανομοιότυπα τεστ - δεν υπάρχει ποικιλία.'
        )

    def test_marks_test_as_auto(self):
        test, _ = generate_test(self.course, 'easy')
        self.assertEqual(test.test_type, 'auto')

    def test_fails_when_not_enough_questions(self):
        empty_course = Course.objects.create(name='Άδειο Μάθημα')
        with self.assertRaises(TestGenerationError):
            generate_test(empty_course, 'medium')

    def test_fails_when_difficulty_impossible(self):
        
        easy_course = Course.objects.create(name='Μόνο Εύκολες')
        for i in range(15):
            Question.objects.create(
                text=f'Εύκολη {i}', difficulty=1,
                course=easy_course, created_by=self.teacher,
            )
        with self.assertRaises(TestGenerationError):
            generate_test(easy_course, 'hard')   
    def test_warns_on_small_bank(self):
        small_course = Course.objects.create(name='Μικρή Τράπεζα')
        for i in range(12):
            Question.objects.create(
                text=f'Ερώτηση {i}', difficulty=6,
                course=small_course, created_by=self.teacher,
            )
        test, warning = generate_test(small_course, 'medium')
        self.assertIsNotNone(warning)


class ScoringTestCase(TestCase):

    def test_se_is_zero_when_all_correct(self):
        # p=1 -> p(1-p)=0 -> SE=0 (καμία αβεβαιότητα)
        self.assertEqual(calculate_standard_error(10, 10), 0)

    def test_se_is_zero_when_all_wrong(self):
        self.assertEqual(calculate_standard_error(0, 10), 0)

    def test_se_is_maximum_at_half(self):
        """Το SE μεγιστοποιείται στο p=0.5."""
        se_half = calculate_standard_error(5, 10)
        se_other = calculate_standard_error(8, 10)
        self.assertGreater(se_half, se_other)

    def test_se_decreases_with_more_questions(self):
        """Περισσότερες ερωτήσεις -> μικρότερο SE (πιο αξιόπιστη μέτρηση)."""
        se_small = calculate_standard_error(5, 10)     # 50% σε 10 ερωτήσεις
        se_large = calculate_standard_error(25, 50)    # 50% σε 50 ερωτήσεις
        self.assertLess(se_large, se_small)