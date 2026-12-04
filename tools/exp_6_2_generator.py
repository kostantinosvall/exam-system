"""
exp_6_2_generator.py
--------------------
Πειράματα για τον αλγόριθμο παραγωγής (ενότητες 6.2.1 έως 6.2.4).

Παράγει τα δεδομένα των Πινάκων 6.2, 6.3, 6.4, 6.5, 6.6 και του Σχήματος 6.1.
Χρησιμοποιεί σταθερό σπόρο (2026), οπότε κάθε εκτέλεση δίνει ακριβώς
τα ίδια νούμερα.

Εκτέλεση (από τον φάκελο tools/):
    python exp_6_2_generator.py

Αποτελέσματα: τυπώνονται στην οθόνη και αποθηκεύονται στο
results/generator.json.
"""
import itertools
import json
import os
import random
import statistics as st

from common import (DIFFICULTY_RANGES, Q, TestGenerationError, bank_a, bank_b,
                    generate, level_label)

SEED = 2026
RUNS = 100                      # εκτελέσεις ανά τράπεζα και επίπεδο
K_VALUES = [1, 2, 4, 8, 16]     # τιμές του k για την ενότητα 6.2.3
LEVELS = ['easy', 'medium', 'hard']


def overlap(a, b):
    """Ποσοστό κοινών ερωτήσεων μεταξύ δύο διαγωνισμάτων 10 ερωτήσεων."""
    return len(set(a) & set(b)) / 10


def run_case(bank, level, k=4):
    lo, hi = DIFFICULTY_RANGES[level]
    sums, sets, attempts, within_sd = [], [], [], []
    used = set()
    dmin, dmax = float('inf'), float('-inf')
    for _ in range(RUNS):
        chosen, total, _ = generate(bank, level, candidate_pool_size=k,
                                    attempts_log=attempts)
        ids = tuple(sorted(q.id for q in chosen))
        diffs = [q.difficulty for q in chosen]
        sums.append(total)
        sets.append(ids)
        used |= set(ids)
        within_sd.append(st.pstdev(diffs))
        dmin, dmax = min(dmin, min(diffs)), max(dmax, max(diffs))
    pairs = list(itertools.combinations(range(RUNS), 2))
    return {
        'in_band': sum(lo <= s <= hi for s in sums),
        'mean': round(st.mean(sums), 2),
        'sd': round(st.pstdev(sums), 2),
        'min': min(sums), 'max': max(sums),
        'first_try': sum(a == 1 for a in attempts),
        'max_attempts': max(attempts),
        'distinct_sets': len(set(sets)),
        'mean_overlap_pct': round(100 * st.mean(overlap(sets[i], sets[j]) for i, j in pairs), 1),
        'pairs': len(pairs),
        'questions_used': len(used),
        'difficulty_range_used': [dmin, dmax],
        'within_test_sd': round(st.mean(within_sd), 2),
    }


def edge_case(pool, level):
    try:
        _, total, warning = generate(pool, level)
        return f'Παραγωγή, άθροισμα {total}' + (', με προειδοποίηση ποικιλίας' if warning else '')
    except TestGenerationError as e:
        return f'Απόρριψη: {e}'


def main():
    random.seed(SEED)
    banks = {'A': bank_a(), 'B': bank_b()}   # η Β πρέπει να φτιάχνεται αμέσως μετά τον σπόρο
    out = {'seed': SEED, 'runs_per_case': RUNS, 'cases': {}, 'k_study': {}}

    # 6.2.1 – 6.2.2: 2 τράπεζες × 3 επίπεδα × 100 εκτελέσεις = 600
    for name, bank in banks.items():
        for level in LEVELS:
            out['cases'][f'{name}_{level}'] = run_case(bank, level)

    # 6.2.3: επίδραση του k (τράπεζα Β, μεσαίο)
    for k in K_VALUES:
        out['k_study'][str(k)] = run_case(banks['B'], 'medium', k=k)

    # 6.2.4: οριακές συνθήκες
    out['edge_cases'] = {
        'Κενή τράπεζα': edge_case([], 'medium'),
        'Δύσκολο από 15 ερωτήσεις δυσκολίας 1': edge_case([Q(i, 1) for i in range(15)], 'hard'),
        'Άγνωστο επίπεδο': edge_case(banks['A'], 'extreme'),
        'Μεσαίο από 12 ερωτήσεις δυσκολίας 6': edge_case([Q(i, 6) for i in range(12)], 'medium'),
    }

    os.makedirs('results', exist_ok=True)
    with open('results/generator.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # ---- Εκτύπωση στη μορφή των πινάκων του κεφαλαίου ----
    print(f'Σπόρος {SEED}, {RUNS} εκτελέσεις ανά περίπτωση, σύνολο {RUNS * 6}\n')
    print('Πίνακας 6.2 – Ζώνη δυσκολίας (k = 4)')
    print('Τράπεζα  Επίπεδο   Εντός   Μέσο    ΤΑ     Ελάχ.–Μέγ.  1η προσπάθεια')
    for key, r in out['cases'].items():
        b, lvl = key.split('_')
        print(f'{b:8} {level_label(lvl):9} {r["in_band"]:>3}/{RUNS}  {r["mean"]:6.2f} {r["sd"]:5.2f}  '
              f'{r["min"]}–{r["max"]}    {r["first_try"]}/{RUNS}')
    print('\nΠίνακας 6.3 – Ποικιλία (k = 4)')
    for key, r in out['cases'].items():
        b, lvl = key.split('_')
        print(f'{b:8} {level_label(lvl):9} διακριτά {r["distinct_sets"]:>3}/{RUNS}   '
              f'επικάλυψη {r["mean_overlap_pct"]}% ({r["pairs"]} ζεύγη)')
    print('\nΠίνακας 6.4 – Κάλυψη τράπεζας Β (k = 4)')
    for lvl in LEVELS:
        r = out['cases'][f'B_{lvl}']
        lo, hi = r['difficulty_range_used']
        print(f'{level_label(lvl):9} ερωτήσεις {r["questions_used"]:>3}/100   εύρος {lo}–{hi}   '
              f'ΤΑ μέσα στο διαγώνισμα {r["within_test_sd"]}')
    print('\nΠίνακας 6.5 – Επίδραση του k (τράπεζα Β, μεσαίο)')
    for k, r in out['k_study'].items():
        print(f'k={k:>2}  εντός {r["in_band"]}/{RUNS}  μέσο {r["mean"]:.2f}  ΤΑ {r["sd"]:.2f}  '
              f'διακριτά {r["distinct_sets"]}  επικάλυψη {r["mean_overlap_pct"]}%  '
              f'ερωτήσεις {r["questions_used"]}')
    print('\nΠίνακας 6.6 – Οριακές συνθήκες')
    for cond, res in out['edge_cases'].items():
        print(f'  {cond}: {res}')
    print('\nΑποθηκεύτηκε: results/generator.json')


if __name__ == '__main__':
    main()
