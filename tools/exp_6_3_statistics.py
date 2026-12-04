"""
exp_6_3_statistics.py
---------------------
Πειράματα για τα στατιστικά μέτρα (ενότητα 6.3).

  * Πίνακας 6.8: τιμές του τυπικού σφάλματος (ακριβής υπολογισμός).
  * Ενότητες 6.3.2–6.3.4: προσομοίωση εξεταζομένων για τους δείκτες
    δυσκολίας και διάκρισης (Πίνακες 6.9, 6.10, Σχήματα 6.2, 6.3).

Μοντέλο προσομοίωσης:
  * 60 ερωτήσεις τεσσάρων επιλογών, δηλωμένη δυσκολία d από 1 έως 9 (βήμα 0,5).
  * «Πραγματική» δυσκολία IRT: b = (d − 5) / 2 + θόρυβος N(0, 0,6),
    ώστε να προσομοιώνεται η ανακρίβεια της εκτίμησης του διδάσκοντος.
  * Διακριτική ικανότητα a ~ U(0,6, 1,8), τυχαία επιτυχία c = 0,25.
  * Σε 3 τυχαίες ερωτήσεις το κλειδί είναι λάθος: P(σωστό) = 1 − P_3PL.
  * 400 εξεταζόμενοι με ικανότητα θ ~ N(0, 1). Ο καθένας ζητά διαγώνισμα
    τυχαίου επιπέδου, που παράγεται από τον αλγόριθμο, και απαντά κάθε
    ερώτηση με πιθανότητα P = c + (1 − c) / (1 + e^(−a(θ − b))).

Σταθερός σπόρος 7: κάθε εκτέλεση δίνει τα ίδια νούμερα.

Εκτέλεση (από τον φάκελο tools/):
    python exp_6_3_statistics.py
"""
import json
import math
import os
import random
import statistics as st

from common import Q, discrimination, discrimination_corrected, generate, standard_error

SEED = 7
N_QUESTIONS = 60
N_STUDENTS = 400
N_WRONG_KEY = 3


def band(r):
    if r is None:
        return 'Ανεπαρκή δεδομένα'
    if r < 0:
        return 'Αρνητική (< 0)'
    if r < 0.2:
        return 'Αδύναμη (0,00–0,19)'
    if r < 0.3:
        return 'Οριακή (0,20–0,29)'
    return 'Καλή (≥ 0,30)'


def main():
    out = {}

    # ---------------- Πίνακας 6.8: τυπικό σφάλμα ----------------
    se_rows = []
    for correct, total in [(0, 10), (5, 10), (8, 10), (10, 10), (10, 20), (25, 50)]:
        se = standard_error(correct, total)
        score = 100 * correct / total
        low = round(max(0, score - se * 100), 1)
        high = round(min(100, score + se * 100), 1)
        se_rows.append({'correct': correct, 'total': total, 'se': round(se, 4),
                        'range_shown': [low, high]})
    out['standard_error'] = se_rows

    # ---------------- Προσομοίωση εξεταζομένων ----------------
    random.seed(SEED)
    bank = []
    for i in range(N_QUESTIONS):
        d = random.choice([x / 2 for x in range(2, 19)])
        b = (d - 5) / 2 + random.gauss(0, 0.6)
        a = random.uniform(0.6, 1.8)
        bank.append({'q': Q(i, d), 'b': b, 'a': a, 'c': 0.25, 'wrong_key': False})
    for i in random.sample(range(N_QUESTIONS), N_WRONG_KEY):
        bank[i]['wrong_key'] = True

    by_id = {x['q'].id: x for x in bank}
    pool = [x['q'] for x in bank]
    answers = {i: [] for i in range(N_QUESTIONS)}       # (is_correct, score)

    for _ in range(N_STUDENTS):
        theta = random.gauss(0, 1)
        level = random.choice(['easy', 'medium', 'hard'])
        chosen, _, _ = generate(pool, level)
        responses = []
        for q in chosen:
            x = by_id[q.id]
            p = x['c'] + (1 - x['c']) / (1 + math.exp(-x['a'] * (theta - x['b'])))
            if x['wrong_key']:
                p = 1 - p
            responses.append((q.id, random.random() < p))
        score = 100 * sum(c for _, c in responses) / len(responses)
        for qid, c in responses:
            answers[qid].append((c, score))

    items = []
    for i in range(N_QUESTIONS):
        rows = answers[i]
        items.append({
            'id': i,
            'declared_difficulty': bank[i]['q'].difficulty,
            'wrong_key': bank[i]['wrong_key'],
            'n_answers': len(rows),
            'p_observed': round(sum(c for c, _ in rows) / len(rows), 3) if rows else None,
            'r_pb': discrimination(rows),
            'r_pb_corrected': discrimination_corrected(rows),
        })
    out['items'] = items

    analysed = [it for it in items if it['n_answers'] >= 5]
    xs = [it['declared_difficulty'] for it in analysed]
    ys = [it['p_observed'] for it in analysed]
    mx, my = st.mean(xs), st.mean(ys)
    pearson = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(
        sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))

    bands_now, bands_corr = {}, {}
    for it in items:
        bands_now[band(it['r_pb'])] = bands_now.get(band(it['r_pb']), 0) + 1
        bands_corr[band(it['r_pb_corrected'])] = bands_corr.get(band(it['r_pb_corrected']), 0) + 1
    both = [it for it in items if it['r_pb'] is not None]
    bias = st.mean(it['r_pb'] - it['r_pb_corrected'] for it in both)

    out['summary'] = {
        'questions': N_QUESTIONS, 'students': N_STUDENTS,
        'never_used': sum(1 for it in items if it['n_answers'] == 0),
        'fewer_than_5': sum(1 for it in items if 0 < it['n_answers'] < 5),
        'analysed': len(analysed),
        'max_answers_per_question': max(it['n_answers'] for it in items),
        'pearson_declared_vs_observed': round(pearson, 3),
        'very_easy_p_ge_0_9': sum(1 for y in ys if y >= 0.9),
        'very_hard_p_le_0_2': sum(1 for y in ys if y <= 0.2),
        'bands_as_implemented': bands_now,
        'bands_corrected': bands_corr,
        'mean_bias_r_pb_minus_corrected': round(bias, 3),
    }

    os.makedirs('results', exist_ok=True)
    with open('results/statistics.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # ---- Εκτύπωση ----
    print('Πίνακας 6.8 – Τυπικό σφάλμα')
    for r in se_rows:
        print(f'  {r["correct"]:>2}/{r["total"]:<3} SE = {r["se"]:.4f}   εύρος ±1 SE: '
              f'{r["range_shown"][0]}% – {r["range_shown"][1]}%')
    s = out['summary']
    print(f'\nΠροσομοίωση: {s["questions"]} ερωτήσεις, {s["students"]} εξεταζόμενοι, σπόρος {SEED}')
    print(f'  Ερωτήσεις που δεν εμφανίστηκαν ποτέ: {s["never_used"]}, '
          f'με < 5 απαντήσεις: {s["fewer_than_5"]}, αναλύθηκαν: {s["analysed"]}')
    print(f'  Pearson δηλωμένης–παρατηρούμενης δυσκολίας: {s["pearson_declared_vs_observed"]}')
    print(f'  Πολύ εύκολες (p ≥ 0,9): {s["very_easy_p_ge_0_9"]}, πολύ δύσκολες (p ≤ 0,2): {s["very_hard_p_le_0_2"]}')
    print(f'  Μέγιστο απαντήσεων ανά ερώτηση: {s["max_answers_per_question"]}')
    print('\nΠίνακας 6.9 – Ζώνες δείκτη διάκρισης')
    for name in ['Καλή (≥ 0,30)', 'Οριακή (0,20–0,29)', 'Αδύναμη (0,00–0,19)', 'Αρνητική (< 0)', 'Ανεπαρκή δεδομένα']:
        print(f'  {name:22} όπως υπολογίζεται: {s["bands_as_implemented"].get(name, 0):>3}   '
              f'διορθωμένος: {s["bands_corrected"].get(name, 0):>3}')
    print(f'  Μέση μεροληψία (r_pb − διορθωμένος): +{s["mean_bias_r_pb_minus_corrected"]}')
    print('\nΠίνακας 6.10 – Ερωτήσεις με λάθος κλειδί')
    for it in items:
        if it['wrong_key']:
            print(f'  δηλωμένη δυσκολία {it["declared_difficulty"]}: απαντήσεις {it["n_answers"]}, '
                  f'r_pb {it["r_pb"]}, διορθωμένος {it["r_pb_corrected"]}')
    print('\nΑποθηκεύτηκε: results/statistics.json')


if __name__ == '__main__':
    main()
