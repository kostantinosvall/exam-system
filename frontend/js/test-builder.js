// =====================================================================
//  TEST BUILDER — Δημιουργία χειροκίνητου τεστ
// =====================================================================

if (guardPage('teacher')) {
  initTopbar();
  init();
}

// ---- STATE ----
let allQuestions = [];   // όλες οι ερωτήσεις του επιλεγμένου μαθήματος
let selectedIds = [];    // ids επιλεγμένων, ΣΕ ΣΕΙΡΑ (η σειρά του array = η σειρά του τεστ)
let currentTestCourse = null;

async function init() {
  await loadCourseDropdown();
  document.getElementById('tb-course').addEventListener('change', onCourseChange);
  document.getElementById('create-test-btn').addEventListener('click', createTest);
  await loadMyTests();
}

// ---------------------------------------------------------------------
//  ΦΟΡΤΩΣΗ ΜΑΘΗΜΑΤΩΝ
// ---------------------------------------------------------------------
async function loadCourseDropdown() {
  const select = document.getElementById('tb-course');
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

async function onCourseChange(e) {
  const courseName = e.target.value;
  selectedIds = [];   // μηδένισε επιλογές όταν αλλάζει μάθημα

  if (!courseName) {
    allQuestions = [];
    render();
    return;
  }

  try {
    allQuestions = await apiGet('/questions/mine/?course=' + encodeURIComponent(courseName));
    render();
  } catch (err) {
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  RENDER — ξαναζωγραφίζει και τις δύο λίστες από το state
// ---------------------------------------------------------------------
function render() {
  renderAvailable();
  renderSelected();
  updateSummary();
}

function renderAvailable() {
  const box = document.getElementById('available-box');

  // Διαθέσιμες = όσες ΔΕΝ είναι ήδη επιλεγμένες
  const available = allQuestions.filter(q => !selectedIds.includes(q.id));

  if (available.length === 0) {
    box.innerHTML = '<p class="muted" style="padding:8px;">Καμία διαθέσιμη ερώτηση.</p>';
    return;
  }

  box.innerHTML = '';
  for (const q of available) {
    const div = document.createElement('div');
    div.className = 'q-item';
    div.innerHTML = `
      <span class="q-diff">${q.difficulty}</span>
      <span class="q-text">${escapeHtml(q.text)}</span>
      <button class="mini mini-add">+</button>
    `;
    div.querySelector('.mini-add').addEventListener('click', () => addToSelected(q.id));
    box.appendChild(div);
  }
}

function renderSelected() {
  const box = document.getElementById('selected-box');

  if (selectedIds.length === 0) {
    box.innerHTML = '<p class="muted" style="padding:8px;">Καμία επιλογή ακόμα.</p>';
    return;
  }

  box.innerHTML = '';
  selectedIds.forEach((id, index) => {
    const q = allQuestions.find(q => q.id === id);
    if (!q) return;

    const div = document.createElement('div');
    div.className = 'q-item';
    div.innerHTML = `
      <span class="q-pos">${index + 1}.</span>
      <span class="q-text">${escapeHtml(q.text)}</span>
      <span class="q-diff">${q.difficulty}</span>
      <button class="mini mini-up"   ${index === 0 ? 'disabled' : ''}>↑</button>
      <button class="mini mini-down" ${index === selectedIds.length - 1 ? 'disabled' : ''}>↓</button>
      <button class="mini mini-remove">×</button>
    `;
    div.querySelector('.mini-up').addEventListener('click', () => moveUp(index));
    div.querySelector('.mini-down').addEventListener('click', () => moveDown(index));
    div.querySelector('.mini-remove').addEventListener('click', () => removeFromSelected(id));
    box.appendChild(div);
  });
}

function updateSummary() {
  const minutes = parseFloat(document.getElementById('tb-minutes').value) || 0;
  const total = selectedIds.length;
  document.getElementById('summary').textContent =
    `Σύνολο: ${total} ${total === 1 ? 'ερώτηση' : 'ερωτήσεις'} · ${(total * minutes)} λεπτά`;
}

// ---------------------------------------------------------------------
//  ΕΝΕΡΓΕΙΕΣ ΣΤΟ STATE
// ---------------------------------------------------------------------
function addToSelected(id) {
  selectedIds.push(id);        // στο ΤΕΛΟΣ (γίνεται η επόμενη στη σειρά)
  render();
}

function removeFromSelected(id) {
  selectedIds = selectedIds.filter(x => x !== id);
  render();
}

function moveUp(index) {
  if (index === 0) return;
  // swap με το προηγούμενο
  [selectedIds[index - 1], selectedIds[index]] = [selectedIds[index], selectedIds[index - 1]];
  render();
}

function moveDown(index) {
  if (index === selectedIds.length - 1) return;
  // swap με το επόμενο
  [selectedIds[index + 1], selectedIds[index]] = [selectedIds[index], selectedIds[index + 1]];
  render();
}

// ---------------------------------------------------------------------
//  ΔΗΜΙΟΥΡΓΙΑ ΤΕΣΤ
// ---------------------------------------------------------------------
async function createTest() {
  const btn = document.getElementById('create-test-btn');
  const courseName = document.getElementById('tb-course').value;
  const title = document.getElementById('tb-title').value.trim();
  const minutes = parseFloat(document.getElementById('tb-minutes').value);

  if (!courseName) { showMsg('Επιλέξτε μάθημα.', 'error'); return; }
  if (!title) { showMsg('Δώστε τίτλο στο τεστ.', 'error'); return; }
  if (selectedIds.length === 0) { showMsg('Επιλέξτε τουλάχιστον μία ερώτηση.', 'error'); return; }

  btn.disabled = true;
  btn.textContent = 'Δημιουργία...';
  try {
    const result = await apiPost('/tests/create-manual/', {
      title: title,
      course: courseName,
      question_ids: selectedIds,          // <- Η ΣΕΙΡΑ διατηρείται
      minutes_per_question: minutes,
    });

    showMsg(
      `Το τεστ "${result.title}" δημιουργήθηκε: ${result.total_questions} ερωτήσεις, ${result.total_time_minutes} λεπτά.`,
      'success'
    );
    

    // Καθάρισε για επόμενο τεστ
    selectedIds = [];
    document.getElementById('tb-title').value = '';
    render();
     // ανανέωσε τη λίστα "Τα Τεστ μου"
    currentTestCourse = null;
    await loadMyTests();
  } catch (err) {
    showMsg(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Δημιουργία Τεστ';
  }
}

// ---------------------------------------------------------------------
//  ΤΑ ΤΕΣΤ ΜΟΥ — folders ανά μάθημα
// ---------------------------------------------------------------------
async function loadMyTests() {
  if (currentTestCourse) {
    await loadCourseTests(currentTestCourse);
    return;
  }

  const container = document.getElementById('my-tests');
  try {
    const summary = await apiGet('/tests/summary/');

    if (summary.length === 0) {
      container.innerHTML = '<p class="muted">Δεν έχετε δημιουργήσει τεστ ακόμα.</p>';
      return;
    }

    let html = '<div class="folder-list">';
    for (const item of summary) {
      html += `
        <div class="folder" onclick="openTestCourse('${escapeAttr(item.course)}')">
          <span class="folder-icon">📋</span>
          <span class="folder-name">${escapeHtml(item.course)}</span>
          <span class="folder-count">${item.count}</span>
        </div>`;
    }
    html += '</div>';
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = '';
    showTestsMsg(err.message, 'error');
  }
}

function openTestCourse(courseName) {
  currentTestCourse = courseName;
  loadCourseTests(courseName);
}

function backToTestCourses() {
  currentTestCourse = null;
  loadMyTests();
}

async function loadCourseTests(courseName) {
  const container = document.getElementById('my-tests');
  try {
    const tests = await apiGet('/tests/mine/?course=' + encodeURIComponent(courseName));

    let html = `
      <div class="row" style="margin-bottom: 16px;">
        <button class="btn btn-sm btn-secondary" onclick="backToTestCourses()">← Πίσω στα μαθήματα</button>
        <strong style="margin-left: 8px;">${escapeHtml(courseName)}</strong>
      </div>`;

    if (tests.length === 0) {
      html += '<p class="muted">Δεν υπάρχουν τεστ σε αυτό το μάθημα.</p>';
      container.innerHTML = html;
      return;
    }

    html += '<table><thead><tr>' +
      '<th>Τίτλος</th><th>Τύπος</th><th>Ερωτήσεις</th><th>Χρόνος</th><th>Δυσκολία</th><th></th>' +
      '</tr></thead><tbody>';

    for (const t of tests) {
      const type = t.test_type === 'manual' ? 'Χειροκίνητο' : 'Αυτόματο';
      const diff = t.target_difficulty != null ? t.target_difficulty.toFixed(1) : '—';
      html += `<tr>
        <td>${escapeHtml(t.title)}</td>
        <td>${type}</td>
        <td>${t.total_questions}</td>
        <td>${t.total_time_minutes} λεπτά</td>
        <td>${diff}</td>
         <td>
          <button class="btn btn-sm btn-secondary" onclick="copyTestLink(${t.test_id})">Αντιγραφή Link</button>
          <button class="btn btn-sm btn-danger" onclick="deleteTest(${t.test_id})">Διαγραφή</button>
        </td>
      </tr>`;
    }
    html += '</tbody></table>';
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = '';
    showTestsMsg(err.message, 'error');
  }
}

async function deleteTest(id) {
  if (!confirm('Διαγραφή αυτού του τεστ;')) return;
  try {
    await apiDelete('/tests/' + id + '/delete/');
    await loadMyTests();
  } catch (err) {
    showTestsMsg(err.message, 'error');
  }
}

function showTestsMsg(text, type) {
  const box = document.getElementById('tests-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function showMsg(text, type) {
  const box = document.getElementById('builder-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}
function escapeAttr(str) {
  return String(str).replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

// Ενημέρωσε το summary όταν αλλάζουν τα λεπτά
document.addEventListener('input', (e) => {
  if (e.target.id === 'tb-minutes') updateSummary();
});

function copyTestLink(testId) {
  const url = window.location.origin + '/take.html?test=' + testId;

  navigator.clipboard.writeText(url)
    .then(() => {
      showTestsMsg('Ο σύνδεσμος αντιγράφηκε: ' + url, 'success');
    })
    .catch(() => {
      // Fallback αν δεν επιτρέπεται η αντιγραφή
      prompt('Αντιγράψτε τον σύνδεσμο:', url);
    });
}