// =====================================================================
//  ΣΕΛΙΔΑ ΑΠΟΤΕΛΕΣΜΑΤΟΣ
// =====================================================================

if (guardPage('student')) {
  initTopbar();
  showResult();
}

function showResult() {
  // Το αποτέλεσμα αποθηκεύτηκε στο sessionStorage από τη σελίδα εκτέλεσης
  const raw = sessionStorage.getItem('lastResult');

  if (!raw) {
    document.getElementById('result-content').innerHTML =
      '<div class="card"><p class="muted">Δεν βρέθηκε αποτέλεσμα. Δείτε το ιστορικό σας.</p></div>';
    return;
  }

  const r = JSON.parse(raw);

  // Κατηγορία χρώματος ανάλογα με τον βαθμό
  let scoreClass = 'score-mid';
  if (r.score >= 70) scoreClass = 'score-high';
  else if (r.score < 50) scoreClass = 'score-low';

  // Το εύρος από το standard error (Μέρα 12)
  let rangeHtml = '';
  if (r.score_range) {
    rangeHtml = `
      <div class="score-range">
        <div>Εκτιμώμενο εύρος πραγματικής επίδοσης</div>
        <div class="range-val">${r.score_range.low}% – ${r.score_range.high}%</div>
        <div class="muted" style="margin-top:6px;">
          βάσει τυπικού σφάλματος (standard error: ${r.standard_error})
        </div>
      </div>`;
  }

  // Ένδειξη αν έληξε ο χρόνος
  let timeNote = '';
  if (r.time_expired) {
    timeNote = '<div class="msg msg-warning">Ο χρόνος έληξε — ορισμένες ερωτήσεις ίσως δεν καταγράφηκαν.</div>';
  }

  document.getElementById('result-content').innerHTML = `
    <div class="card">
      ${timeNote}
      <div class="score-hero">
        <div class="score-circle ${scoreClass}">${Math.round(r.score)}%</div>
        <div class="score-sub">${r.correct_count} από ${r.total_questions} σωστές</div>
      </div>
      ${rangeHtml}
      <p class="muted center">Χρόνος: ${r.elapsed_minutes} λεπτά</p>
    </div>
  `;

  // Καθάρισε το sessionStorage ώστε το refresh να μη δείχνει παλιό αποτέλεσμα
  sessionStorage.removeItem('lastResult');
}