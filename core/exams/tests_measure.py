"""
tests_measure.py
----------------
Μετρήσεις πάνω στην ΠΡΑΓΜΑΤΙΚΗ εφαρμογή Django (βάση PostgreSQL).

ΠΩΣ ΤΡΕΧΕΙ: αντιγράψτε αυτό το αρχείο στον φάκελο core/exams/ και από τον
φάκελο core/ εκτελέστε:

    python manage.py test exams.tests_measure

Το Django δημιουργεί μια προσωρινή βάση δοκιμών (test_exam_system), τρέχει
τις μετρήσεις και τη διαγράφει στο τέλος. Τα δεδομένα της κανονικής βάσης
ΔΕΝ επηρεάζονται.

Τι μετρά:
  1. Πίνακας 6.1: εκδόσεις Django και PostgreSQL.
  2. Πίνακας 6.11: χρόνο απόκρισης (μέσο, μέγιστο) και πλήθος ερωτημάτων
     στη βάση για κάθε βασική λειτουργία του API, μέσω του δοκιμαστικού
     πελάτη του Django REST Framework. Ο χρόνος είναι ο χρόνος του
     διακομιστή, χωρίς καθυστέρηση δικτύου.
  3. Επιβεβαίωση ότι η ΠΡΑΓΜΑΤΙΚΗ συνάρτηση generate_test δίνει πάντα
     άθροισμα εντός ζώνης (100 εκτελέσεις ανά επίπεδο στις τράπεζες Α και Β).

Τα αποτελέσματα τυπώνονται και αποθηκεύονται στο tools/results/django_measure.json.
"""
import itertools
import json
import random
import statistics as st
import time
from pathlib import Path

import django
from django.conf import settings
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from exams.models import Course, Option, Question, User
from exams.services.test_generator import DIFFICULTY_RANGES, generate_test

N_QUESTIONS = 60      # μέγεθος τράπεζας για τις μετρήσεις του API
N_EXAMS = 30          # πλήρεις εξετάσεις (παραγωγή, έναρξη, ερωτήσεις, υποβολή)
N_STATS = 20          # επαναλήψεις για τα στατιστικά
N_LOGIN = 5           # επαναλήψεις για την είσοδο
N_GEN_RUNS = 100      # εκτελέσεις του πραγματικού generate_test ανά επίπεδο
COURSE = 'Μάθημα Μετρήσεων'


def _real_queries(ctx):
    """Αγνοεί τις εντολές SAVEPOINT/RELEASE που προσθέτει το περιβάλλον δοκιμών."""
    return [q for q in ctx.captured_queries
            if not q['sql'].upper().startswith(('SAVEPOINT', 'RELEASE SAVEPOINT', 'ROLLBACK TO SAVEPOINT'))]


class Measurements(TestCase):

    def setUp(self):
        self.results = {}

    # ------------------------------------------------------------------
    def timed(self, name, func):
        """Εκτελεί μία κλήση του API, καταγράφει χρόνο και πλήθος ερωτημάτων."""
        with CaptureQueriesContext(connection) as ctx:
            t0 = time.perf_counter()
            response = func()
            ms = (time.perf_counter() - t0) * 1000
        self.assertLess(response.status_code, 400, f'{name}: {response.status_code} {response.content[:300]}')
        r = self.results.setdefault(name, {'times_ms': [], 'queries': []})
        r['times_ms'].append(ms)
        r['queries'].append(len(_real_queries(ctx)))
        return response

    def login(self, client, username):
        resp = self.timed('Είσοδος χρήστη (POST login/)',
                          lambda: client.post('/api/login/', {'username': username, 'password': 'kodikos123'},
                                              format='json'))
        client.credentials(HTTP_AUTHORIZATION='Bearer ' + resp.data['token'])

    # ------------------------------------------------------------------
    def test_measurements(self):
        rng = random.Random(11)

        teacher = User(username='prof', email='prof@test.gr', role='teacher')
        teacher.set_password('kodikos123')
        teacher.save()
        student = User(username='foititis', email='foititis@test.gr', role='student')
        student.set_password('kodikos123')
        student.save()

        tclient, sclient = APIClient(), APIClient()
        for _ in range(N_LOGIN):
            self.login(tclient, 'prof')
        self.login(sclient, 'foititis')

        # --- Καταχώρηση τράπεζας μέσω του API ---
        for i in range(N_QUESTIONS):
            d = rng.choice([x / 2 for x in range(0, 21)])
            body = {'text': f'Ερώτηση {i}', 'difficulty': d, 'question_type': 'mcq', 'course': COURSE,
                    'options': [{'text': f'Επιλογή {j}', 'is_correct': j == 0} for j in range(4)]}
            self.timed('Καταχώρηση ερώτησης (POST questions/create/)',
                       lambda: tclient.post('/api/questions/create/', body, format='json'))

        # --- Πλήρεις εξετάσεις ---
        last_test = None
        for _ in range(N_EXAMS):
            level = rng.choice(['easy', 'medium', 'hard'])
            gen = self.timed('Αυτόματη παραγωγή (POST tests/generate/)',
                             lambda: sclient.post('/api/tests/generate/',
                                                  {'course': COURSE, 'difficulty_level': level}, format='json'))
            last_test = gen.data['test_id']
            start = self.timed('Έναρξη εξέτασης (POST tests/{id}/start/)',
                               lambda: sclient.post(f'/api/tests/{last_test}/start/', {}, format='json'))
            attempt = start.data['attempt_id']
            qs = self.timed('Ερωτήσεις εξέτασης (GET attempts/{id}/questions/)',
                            lambda: sclient.get(f'/api/attempts/{attempt}/questions/'))
            answers = [{'question_id': q['id'],
                        'selected_option_id': rng.choice(q['options'])['id'],
                        'response_time': round(rng.uniform(5, 90), 1)} for q in qs.data['questions']]
            self.timed('Υποβολή και βαθμολόγηση (POST attempts/{id}/submit/)',
                       lambda: sclient.post(f'/api/attempts/{attempt}/submit/', {'answers': answers},
                                            format='json'))

        # --- Στατιστικά ---
        for _ in range(N_STATS):
            self.timed('Στατιστικά διαγωνίσματος (GET stats/test/{id}/)',
                       lambda: tclient.get(f'/api/stats/test/{last_test}/'))
            self.timed('Ανάλυση θεμάτων (GET stats/questions/)',
                       lambda: tclient.get('/api/stats/questions/', {'course': COURSE}))

        # --- Επιβεβαίωση του πραγματικού generate_test ---
        verification = self.verify_real_generator()

        with connection.cursor() as cur:
            cur.execute('SELECT version()')
            pg_version = cur.fetchone()[0]

        summary = {name: {'calls': len(r['times_ms']),
                          'mean_ms': round(st.mean(r['times_ms']), 1),
                          'max_ms': round(max(r['times_ms']), 1),
                          'queries_min': min(r['queries']),
                          'queries_max': max(r['queries'])}
                   for name, r in self.results.items()}
        out = {'django': django.get_version(), 'postgresql': pg_version,
               'bank_size': N_QUESTIONS, 'api': summary, 'real_generator': verification}

        results_dir = Path(settings.BASE_DIR).parent / 'tools' / 'results'
        results_dir.mkdir(parents=True, exist_ok=True)
        with open(results_dir / 'django_measure.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)

        print('\n\nΠίνακας 6.1 – Λογισμικό')
        print(f'  Django {out["django"]}')
        print(f'  {pg_version}')
        print(f'\nΠίνακας 6.11 – Χρόνοι απόκρισης και ερωτήματα (τράπεζα {N_QUESTIONS} ερωτήσεων)')
        for name, s in summary.items():
            q = s['queries_min'] if s['queries_min'] == s['queries_max'] else f'{s["queries_min"]}–{s["queries_max"]}'
            print(f'  {name:55} κλήσεις {s["calls"]:>3}  μέσος {s["mean_ms"]:8.1f} ms  '
                  f'μέγιστος {s["max_ms"]:8.1f} ms  ερωτήματα {q}')
        print('\nΕπιβεβαίωση πραγματικού generate_test')
        for key, v in verification.items():
            print(f'  {key:10} εντός ζώνης {v["in_band"]}/{N_GEN_RUNS}  μέσο {v["mean"]}  '
                  f'διακριτά {v["distinct_sets"]}  επικάλυψη {v["mean_overlap_pct"]}%')
        print(f'\nΑποθηκεύτηκε: {results_dir / "django_measure.json"}\n')

    # ------------------------------------------------------------------
    def verify_real_generator(self):
        teacher = User.objects.get(username='prof')
        random.seed(2026)
        course_a = Course.objects.create(name='Τράπεζα Α')
        for i in range(30):
            Question.objects.create(text=f'Α{i}', difficulty=1 + (i % 10), course=course_a, created_by=teacher)
        course_b = Course.objects.create(name='Τράπεζα Β')
        for i in range(100):
            Question.objects.create(text=f'Β{i}', difficulty=random.choice([x / 2 for x in range(0, 21)]),
                                    course=course_b, created_by=teacher)
        out = {}
        for name, course in [('A', course_a), ('B', course_b)]:
            for level, (lo, hi) in DIFFICULTY_RANGES.items():
                sums, sets = [], []
                for _ in range(N_GEN_RUNS):
                    test, _ = generate_test(course, level)
                    ids = [tq.question_id for tq in test.test_questions.all()]
                    sums.append(sum(Question.objects.get(id=i).difficulty for i in ids))
                    sets.append(tuple(sorted(ids)))
                pairs = list(itertools.combinations(range(N_GEN_RUNS), 2))
                out[f'{name}_{level}'] = {
                    'in_band': sum(lo <= s <= hi for s in sums),
                    'mean': round(st.mean(sums), 2),
                    'distinct_sets': len(set(sets)),
                    'mean_overlap_pct': round(100 * st.mean(len(set(sets[i]) & set(sets[j])) / 10
                                                            for i, j in pairs), 1),
                }
        return out
