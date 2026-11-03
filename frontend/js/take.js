// =====================================================================
//  ΕΚΚΙΝΗΣΗ ΤΕΣΤ ΑΠΟ ΚΟΙΝΟΠΟΙΗΜΕΝΟ LINK
// =====================================================================

let testId = null;

if (guardPage('student')) {
  initTopbar();
  loadTestInfo();
}


async function loadTestInfo() {
  const params = new URLSearchParams(window.location.search);
  testId = params.get('test');

  const box = document.getElementById('take-content');

  if (!testId) {
    box.innerHTML = `
      <div class="msg msg-error">Μη έγκυρος σύνδεσμος τεστ.</div>
      <a href="student.html" class="btn">Επιστροφή</a>`;
    return;
  }

  try {
    const info = await apiGet('/tests/' + testId + '/info/');

    // Ειδοποίηση αν έχει ημιτελή ή ολοκληρωμένη προσπάθεια
    let notice = '';
    if (info.has_open_attempt) {
      notice = '<div class="msg msg-warning">Έχετε ημιτελή προσπάθεια σε αυτό το τεστ. Θα συνεχίσετε από εκεί που σταματήσατε.</div>';
    } else if (info.completed_attempts > 0) {
      notice = `<div class="msg msg-warning">Έχετε ήδη δώσει αυτό το τεστ ${info.completed_attempts} ${info.completed_attempts === 1 ? 'φορά' : 'φορές'}.</div>`;
    }

    box.innerHTML = `
      ${notice}
      <h2>${escapeHtml(info.title)}</h2>
      <p class="muted" style="margin-bottom:20px;">${escapeHtml(info.course)}</p>

      <div class="stat-grid">
        <div class="stat-box">
          <div class="value">${info.total_questions}</div>
          <div class="label">Ερωτήσεις</div>
        </div>
        <div class="stat-box">
          <div class="value">${info.total_time_minutes}</div>
          <div class="label">Λεπτά</div>
        </div>
      </div>

      <div class="msg msg-warning" style="margin-top:16px;">
        Μόλις ξεκινήσετε, ο χρόνος μετρά αντίστροφα και δεν σταματά.
      </div>

      <button class="btn btn-full mt" id="begin-btn">Έναρξη Τεστ</button>
      <div class="center mt">
        <a href="student.html" class="muted">Ακύρωση</a>
      </div>
    `;

    document.getElementById('begin-btn').addEventListener('click', beginTest);

  } catch (err) {
    box.innerHTML = `
      <div class="msg msg-error">${err.message}</div>
      <a href="student.html" class="btn">Επιστροφή</a>`;
  }
}

async function beginTest() {
  const btn = document.getElementById('begin-btn');
  btn.disabled = true;
  btn.textContent = 'Έναρξη...';
  try {
    const data = await apiPost('/tests/' + testId + '/start/', {});
    window.location.href = 'test-take.html?attempt=' + data.attempt_id;
  } catch (err) {
    btn.disabled = false;
    btn.textContent = 'Έναρξη Τεστ';
    alert(err.message);
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}