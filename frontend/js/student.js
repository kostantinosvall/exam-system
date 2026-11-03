// =====================================================================
//  ΠΙΝΑΚΑΣ ΜΑΘΗΤΗ — Επιλογή Τεστ
// =====================================================================

if (guardPage('student')) {
  initTopbar();
  init();
}

async function init() {
  await loadCourses();
  document.getElementById('student-course').addEventListener('change', onCourseChange);
  document.getElementById('start-random-btn').addEventListener('click', startRandomTest);
}

async function loadCourses() {
  const select = document.getElementById('student-course');
  try {
    const courses = await apiGet('/courses/');
    for (const c of courses) {
      const opt = document.createElement('option');
      opt.value = c.name;
      opt.textContent = c.name;
      select.appendChild(opt);
    }
  } catch (err) {
    showMsg(err.message, 'error');
  }
}

// Όταν επιλέγεται μάθημα -> δείξε τις επιλογές & φόρτωσε τα τεστ καθηγητή
async function onCourseChange(e) {
  const courseName = e.target.value;
  const area = document.getElementById('options-area');

  if (!courseName) {
    area.classList.add('hidden');
    return;
  }

  area.classList.remove('hidden');
  await loadTeacherTests(courseName);
}

// ---------------------------------------------------------------------
//  ΤΥΧΑΙΟ ΤΕΣΤ
// ---------------------------------------------------------------------
async function startRandomTest() {
  const btn = document.getElementById('start-random-btn');
  const courseName = document.getElementById('student-course').value;
  const difficulty = document.querySelector('input[name="difficulty"]:checked').value;

  if (!courseName) { showMsg('Επιλέξτε μάθημα.', 'error'); return; }

  btn.disabled = true;
  btn.textContent = 'Δημιουργία...';
  try {
    // 1. Ζήτα από τον αλγόριθμο να φτιάξει τεστ
    const test = await apiPost('/tests/generate/', {
      course: courseName,
      difficulty_level: difficulty,
    });

    // 2. Ξεκίνα αμέσως το τεστ (δημιουργεί Attempt)
    await startAttempt(test.test_id);

  } catch (err) {
    showMsg(err.message, 'error');
    btn.disabled = false;
    btn.textContent = 'Δημιουργία & Έναρξη';
  }
}

// ---------------------------------------------------------------------
//  ΤΕΣΤ ΚΑΘΗΓΗΤΗ
// ---------------------------------------------------------------------
async function loadTeacherTests(courseName) {
  const container = document.getElementById('teacher-tests');
  try {
    const data = await apiGet('/tests/available/?course=' + encodeURIComponent(courseName));

    if (data.teacher_tests.length === 0) {
      container.innerHTML = '<p class="muted">Δεν υπάρχουν τεστ καθηγητή για αυτό το μάθημα.</p>';
      return;
    }

    container.innerHTML = '';
    for (const t of data.teacher_tests) {
      const div = document.createElement('div');
      div.className = 'q-item';
      div.style.marginBottom = '10px';
      div.innerHTML = `
        <div style="flex:1;">
          <strong>${escapeHtml(t.title)}</strong><br>
          <span class="muted">${t.total_questions} ερωτήσεις · ${t.total_time_minutes} λεπτά</span>
        </div>
        <button class="btn btn-sm start-teacher-test">Έναρξη</button>
      `;
      div.querySelector('.start-teacher-test').addEventListener('click', () => startAttempt(t.test_id));
      container.appendChild(div);
    }
  } catch (err) {
    container.innerHTML = '';
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  ΚΟΙΝΗ: Ξεκίνα προσπάθεια -> ανακατεύθυνση στη σελίδα εκτέλεσης
// ---------------------------------------------------------------------
async function startAttempt(testId) {
  try {
    const data = await apiPost('/tests/' + testId + '/start/', {});
    // Πήγαινε στη σελίδα εκτέλεσης με το attempt_id
    window.location.href = 'test-take.html?attempt=' + data.attempt_id;
  } catch (err) {
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function showMsg(text, type) {
  const box = document.getElementById('student-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}