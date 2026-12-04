"""
make_figures.py
---------------
Δημιουργεί τα Σχήματα 6.1, 6.2 και 6.3 από τα αποτελέσματα των πειραμάτων.
Πρέπει να έχουν τρέξει πρώτα τα exp_6_2_generator.py και exp_6_3_statistics.py.

Χρειάζεται τη βιβλιοθήκη matplotlib:
    pip install matplotlib

Εκτέλεση (από τον φάκελο tools/):
    python make_figures.py

Τα σχήματα αποθηκεύονται στον φάκελο results/ ως PNG.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                     'axes.spines.top': False, 'axes.spines.right': False})
BLUE, ORANGE, RED = '#3b5bdb', '#d9480f', '#c92a2a'

gen = json.load(open('results/generator.json', encoding='utf-8'))
stats = json.load(open('results/statistics.json', encoding='utf-8'))

# ---- Σχήμα 6.1: επίδραση του k ----
ks = [int(k) for k in gen['k_study']]
ov = [gen['k_study'][str(k)]['mean_overlap_pct'] for k in ks]
sd = [gen['k_study'][str(k)]['sd'] for k in ks]
fig, ax = plt.subplots(figsize=(6.2, 3.2))
ax.plot(ks, ov, 'o-', color=BLUE)
ax.set_xscale('log', base=2)
ax.set_xticks(ks)
ax.set_xticklabels(ks)
ax.set_xlabel('Μέγεθος δεξαμενής υποψηφίων k')
ax.set_ylabel('Μέση επικάλυψη ζευγών (%)', color=BLUE)
ax.set_ylim(0, 100)
for k, o in zip(ks, ov):
    ax.annotate(f'{o:.0f}%', (k, o), textcoords='offset points', xytext=(0, 7),
                ha='center', fontsize=8.5, color=BLUE)
ax2 = ax.twinx()
ax2.plot(ks, sd, 's--', color=ORANGE)
ax2.set_ylabel('Τυπ. απόκλιση αθροίσματος', color=ORANGE)
ax2.set_ylim(0, 1.2)
ax2.spines['top'].set_visible(False)
fig.tight_layout()
fig.savefig('results/sxima_6_1_k.png', dpi=220)
plt.close(fig)

# ---- Σχήμα 6.2: δηλωμένη έναντι παρατηρούμενης δυσκολίας ----
items = [it for it in stats['items'] if it['n_answers'] >= 5]
fig, ax = plt.subplots(figsize=(5.6, 3.4))
normal = [it for it in items if not it['wrong_key']]
wrong = [it for it in items if it['wrong_key']]
ax.scatter([it['declared_difficulty'] for it in normal], [it['p_observed'] for it in normal],
           s=22, color=BLUE, alpha=.8, label='Κανονικές ερωτήσεις')
ax.scatter([it['declared_difficulty'] for it in wrong], [it['p_observed'] for it in wrong],
           s=46, marker='x', color=RED, label='Λάθος κλειδί')
ax.axhline(0.9, ls=':', color='#888')
ax.axhline(0.2, ls=':', color='#888')
ax.text(9.6, 0.91, 'πολύ εύκολη', fontsize=8, color='#666', ha='right', va='bottom')
ax.text(9.6, 0.21, 'πολύ δύσκολη', fontsize=8, color='#666', ha='right', va='bottom')
ax.set_xlabel('Δηλωμένη δυσκολία (0–10)')
ax.set_ylabel('Παρατηρούμενος δείκτης p')
ax.set_xlim(0, 10)
ax.set_ylim(0, 1.05)
ax.legend(fontsize=8.5, loc='lower left', frameon=False)
fig.tight_layout()
fig.savefig('results/sxima_6_2_dyskolia.png', dpi=220)
plt.close(fig)

# ---- Σχήμα 6.3: δείκτης διάκρισης όπως υπολογίζεται έναντι διορθωμένου ----
fig, ax = plt.subplots(figsize=(5.6, 3.6))
for it in stats['items']:
    if it['r_pb'] is None:
        continue
    w = it['wrong_key']
    ax.scatter(it['r_pb'], it['r_pb_corrected'], s=46 if w else 20, marker='x' if w else 'o',
               color=RED if w else BLUE, alpha=.85)
ax.plot([-0.4, 0.9], [-0.4, 0.9], color='#999', lw=.8)
ax.axhline(0, color='#444', lw=.6)
ax.axvline(0, color='#444', lw=.6)
ax.set_xlabel('Δείκτης διάκρισης όπως υπολογίζεται (r_pb)')
ax.set_ylabel('Διορθωμένος δείκτης (χωρίς την ερώτηση)')
ax.set_xlim(-0.4, 0.9)
ax.set_ylim(-0.4, 0.9)
ax.scatter([], [], marker='x', color=RED, label='Λάθος κλειδί')
ax.scatter([], [], color=BLUE, s=20, label='Κανονικές ερωτήσεις')
ax.legend(fontsize=8.5, frameon=False, loc='upper left')
fig.tight_layout()
fig.savefig('results/sxima_6_3_diakrisi.png', dpi=220)
plt.close(fig)

print('Αποθηκεύτηκαν: results/sxima_6_1_k.png, results/sxima_6_2_dyskolia.png, '
      'results/sxima_6_3_diakrisi.png')
