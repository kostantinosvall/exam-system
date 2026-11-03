// =====================================================================
//  ΠΙΝΑΚΑΣ ΚΑΘΗΓΗΤΗ — Διαχείριση Ερωτήσεων
// =====================================================================

// ---- Είσοδος: φρουρός ρόλου + αρχικοποίηση ----
if (guardPage('teacher')) {
  initTopbar();
  init();
}

// Θυμάται ποιο μάθημα βλέπουμε τώρα (null = λίστα folders)
let currentCourse = null;
let editingId = null; 
 

async function init() {
  await loadCourses();
  addOptionRow();          // ξεκίνα με 2 κενές επιλογές
  addOptionRow();
  setupEventListeners();
  await loadMyQuestions();
}

// ---------------------------------------------------------------------
//  ΜΑΘΗΜΑΤΑ (dropdown της φόρμας)
// ---------------------------------------------------------------------
async function loadCourses() {
  const select = document.getElementById('course-select');
  const previous = select.value;   // κράτα την τρέχουσα επιλογή
  try {
    const courses = await apiGet('/courses/');
    select.innerHTML = '<option value="">— Επιλέξτε μάθημα —</option>';
    for (const c of courses) {
      const opt = document.createElement('option');
      opt.value = c.name;
      opt.textContent = c.name;
      select.appendChild(opt);
    }
    const newOpt = document.createElement('option');
    newOpt.value = '__new__';
    newOpt.textContent = '+ Νέο μάθημα...';
    select.appendChild(newOpt);

    if (previous && previous !== '__new__') select.value = previous;
  } catch (err) {
    showFormMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  ΔΥΝΑΜΙΚΕΣ ΕΠΙΛΟΓΕΣ
// ---------------------------------------------------------------------
function addOptionRow(text = '', isCorrect = false) {
  const list = document.getElementById('options-list');

  const row = document.createElement('div');
  row.className = 'option-row row';
  row.style.marginBottom = '8px';

  row.innerHTML = `
    <input type="radio" name="correct-option" ${isCorrect ? 'checked' : ''}
           style="width: auto; margin: 0;">
    <input type="text" class="option-text" placeholder="Κείμενο επιλογής"
           value="${text}" style="margin: 0; flex: 1;">
    <button type="button" class="btn btn-sm btn-danger remove-option">×</button>
  `;

  list.appendChild(row);

  row.querySelector('.remove-option').addEventListener('click', () => {
    if (list.children.length > 2) {
      row.remove();
    } else {
      showFormMsg('Χρειάζονται τουλάχιστον 2 επιλογές.', 'warning');
    }
  });
}

function setupTrueFalse() {
  const list = document.getElementById('options-list');
  list.innerHTML = '';
  addOptionRow('Σωστό', true);
  addOptionRow('Λάθος', false);
}

// ---------------------------------------------------------------------
//  EVENT LISTENERS
// ---------------------------------------------------------------------
function setupEventListeners() {
  document.getElementById('add-option-btn').addEventListener('click', () => {
    addOptionRow();
  });

  document.getElementById('course-select').addEventListener('change', (e) => {
    const wrap = document.getElementById('new-course-wrap');
    if (e.target.value === '__new__') {
      wrap.classList.remove('hidden');
    } else {
      wrap.classList.add('hidden');
    }
  });

  document.querySelectorAll('input[name="qtype"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
      const addBtn = document.getElementById('add-option-btn');
      if (e.target.value === 'true_false') {
        setupTrueFalse();
        addBtn.classList.add('hidden');
      } else {
        const list = document.getElementById('options-list');
        list.innerHTML = '';
        addOptionRow();
        addOptionRow();
        addBtn.classList.remove('hidden');
      }
    });
  });

  document.getElementById('save-question-btn').addEventListener('click', saveQuestion);
}

// ---------------------------------------------------------------------
//  ΑΠΟΘΗΚΕΥΣΗ ΕΡΩΤΗΣΗΣ
// ---------------------------------------------------------------------
async function saveQuestion() {
  const btn = document.getElementById('save-question-btn');

  // 1. Μάθημα (υπάρχον ή νέο)
  const courseSelect = document.getElementById('course-select');
  let courseName = courseSelect.value;
  if (courseName === '__new__') {
    courseName = document.getElementById('new-course-name').value.trim();
  }
  if (!courseName) {
    showFormMsg('Επιλέξτε ή γράψτε ένα μάθημα.', 'error');
    return;
  }

  // 2. Εκφώνηση
  const text = document.getElementById('q-text').value.trim();
  if (!text) {
    showFormMsg('Γράψτε την εκφώνηση.', 'error');
    return;
  }

  // 3. Τύπος & δυσκολία
  const questionType = document.querySelector('input[name="qtype"]:checked').value;
  const difficulty = parseFloat(document.getElementById('q-difficulty').value);

  // 4. Επιλογές (αγνόησε κενές)
  const rows = document.querySelectorAll('.option-row');
  const options = [];
  let hasCorrect = false;
  for (const row of rows) {
    const optText = row.querySelector('.option-text').value.trim();
    const isCorrect = row.querySelector('input[type="radio"]').checked;
    if (optText === '') continue;
    options.push({ text: optText, is_correct: isCorrect });
    if (isCorrect) hasCorrect = true;
  }

  // 5. Έλεγχοι
  if (options.length < 2) {
    showFormMsg('Χρειάζονται τουλάχιστον 2 συμπληρωμένες επιλογές.', 'error');
    return;
  }
  if (!hasCorrect) {
    showFormMsg('Επιλέξτε ποια απάντηση είναι η σωστή.', 'error');
    return;
  }

   // 6. Αποστολή — POST (νέα) ή PUT (επεξεργασία)
  btn.disabled = true;
  btn.textContent = editingId ? 'Ενημέρωση...' : 'Αποθήκευση...';
  try {
    const payload = {
      text: text,
      difficulty: difficulty,
      question_type: questionType,
      course: courseName,
      options: options,
      tags: [],
    };

    if (editingId) {
      await apiPut('/questions/' + editingId + '/update/', payload);
      showFormMsg('Η ερώτηση ενημερώθηκε.', 'success');
    } else {
      await apiPost('/questions/create/', payload);
      showFormMsg('Η ερώτηση αποθηκεύτηκε.', 'success');
    }

    // Καθάρισε την κατάσταση edit
    editingId = null;
    const banner = document.getElementById('edit-banner');
    if (banner) banner.classList.add('hidden');

    resetForm();
    await loadCourses();
    currentCourse = null;
    await loadMyQuestions();
  } catch (err) {
    showFormMsg(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = editingId ? 'Ενημέρωση Ερώτησης' : 'Αποθήκευση Ερώτησης';
  }
}

// ---------------------------------------------------------------------
//  ΟΙ ΕΡΩΤΗΣΕΙΣ ΜΟΥ — προβολή folders μαθημάτων
// ---------------------------------------------------------------------
async function loadMyQuestions() {
  // Αν είμαστε "μέσα" σε μάθημα, δείξε τις ερωτήσεις του
  if (currentCourse) {
    await loadCourseQuestions(currentCourse);
    return;
  }

  // Αλλιώς, δείξε τα folders
  const container = document.getElementById('my-questions');
  try {
    const summary = await apiGet('/questions/summary/');

    if (summary.length === 0) {
      container.innerHTML = '<p class="muted">Δεν έχετε προσθέσει ερωτήσεις ακόμα.</p>';
      return;
    }

    let html = '<div class="folder-list">';
    for (const item of summary) {
      html += `
        <div class="folder" onclick="openCourse('${escapeAttr(item.course)}')">
          <span class="folder-icon">📁</span>
          <span class="folder-name">${escapeHtml(item.course)}</span>
          <span class="folder-count">${item.count}</span>
        </div>`;
    }
    html += '</div>';
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = '';
    showQuestionsMsg(err.message, 'error');
  }
}

// Άνοιγμα ενός "folder" μαθήματος
function openCourse(courseName) {
  currentCourse = courseName;
  loadCourseQuestions(courseName);
}

// Επιστροφή στη λίστα folders
function backToCourses() {
  currentCourse = null;
  loadMyQuestions();
}

// Ερωτήσεις ενός μαθήματος (ταξινομημένες από το backend)
async function loadCourseQuestions(courseName) {
  const container = document.getElementById('my-questions');
  try {
    const questions = await apiGet('/questions/mine/?course=' + encodeURIComponent(courseName));

    let html = `
      <div class="row" style="margin-bottom: 16px;">
        <button class="btn btn-sm btn-secondary" onclick="backToCourses()">← Πίσω στα μαθήματα</button>
        <strong style="margin-left: 8px;">${escapeHtml(courseName)}</strong>
      </div>`;

    if (questions.length === 0) {
      html += '<p class="muted">Δεν υπάρχουν ερωτήσεις σε αυτό το μάθημα.</p>';
      container.innerHTML = html;
      return;
    }

    html += '<table><thead><tr>' +
      '<th>Δυσκολία</th><th>Εκφώνηση</th><th>Τύπος</th><th></th>' +
      '</tr></thead><tbody>';

    for (const q of questions) {
      html += `<tr>
        <td>${q.difficulty}</td>
        <td>${escapeHtml(q.text)}</td>
        <td>${q.question_type === 'true_false' ? 'Σ/Λ' : 'Πολλαπλής επιλογής'}</td>
         <td>
          <button class="btn btn-sm btn-secondary" onclick="startEdit(${q.id})">Επεξεργασία</button>
          <button class="btn btn-sm btn-danger" onclick="deleteQuestion(${q.id})">Διαγραφή</button>
        </td>
      </tr>`;
    }
    html += '</tbody></table>';
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = '';
    showQuestionsMsg(err.message, 'error');
  }
}

async function deleteQuestion(id) {
  if (!confirm('Διαγραφή αυτής της ερώτησης;')) return;
  try {
    await apiDelete(`/questions/${id}/delete/`);
    await loadMyQuestions();   // ξαναφορτώνει το τρέχον view (folder ή λίστα)
  } catch (err) {
    showQuestionsMsg(err.message, 'error');   // π.χ. 409 (σε τεστ)
  }
}

// ---------------------------------------------------------------------
//  ΕΠΕΞΕΡΓΑΣΙΑ ΕΡΩΤΗΣΗΣ
// ---------------------------------------------------------------------
async function startEdit(id) {
  try {
    const q = await apiGet('/questions/' + id + '/');

    editingId = id;   // μπαίνουμε σε "λειτουργία επεξεργασίας"

    // 1. Προγέμισε το μάθημα
    const courseSelect = document.getElementById('course-select');
    courseSelect.value = q.course || '';
    document.getElementById('new-course-wrap').classList.add('hidden');

    // 2. Εκφώνηση & δυσκολία
    document.getElementById('q-text').value = q.text;
    document.getElementById('q-difficulty').value = q.difficulty;

    // 3. Τύπος
    const typeRadio = document.querySelector(`input[name="qtype"][value="${q.question_type}"]`);
    if (typeRadio) typeRadio.checked = true;

    // 4. Προγέμισε τις επιλογές
    const list = document.getElementById('options-list');
    list.innerHTML = '';
    for (const opt of q.options) {
      addOptionRow(opt.text, opt.is_correct);
    }

    // Αν είναι true/false, κρύψε το κουμπί προσθήκης
    const addBtn = document.getElementById('add-option-btn');
    if (q.question_type === 'true_false') {
      addBtn.classList.add('hidden');
    } else {
      addBtn.classList.remove('hidden');
    }

    // 5. Άλλαξε το κουμπί σε "Ενημέρωση" και δείξε ακύρωση
    enterEditUI(q.text);

    // 6. Κύλισε πάνω στη φόρμα ώστε να τη δει
    document.querySelector('.card').scrollIntoView({ behavior: 'smooth' });

  } catch (err) {
    showQuestionsMsg(err.message, 'error');
  }
}

function enterEditUI(questionText) {
  const saveBtn = document.getElementById('save-question-btn');
  saveBtn.textContent = 'Ενημέρωση Ερώτησης';

  // Δείξε ένδειξη ότι επεξεργαζόμαστε + κουμπί ακύρωσης
  let banner = document.getElementById('edit-banner');
  if (!banner) {
    banner = document.createElement('div');
    banner.id = 'edit-banner';
    banner.className = 'msg msg-warning';
    const card = document.querySelector('.card');
    card.insertBefore(banner, card.firstChild.nextSibling);
  }
  banner.innerHTML = `
    Επεξεργασία ερώτησης
    <button class="btn btn-sm btn-secondary" onclick="cancelEdit()" style="margin-left:12px;">Ακύρωση</button>
  `;
  banner.classList.remove('hidden');
}

function cancelEdit() {
  editingId = null;
  resetForm();
  const banner = document.getElementById('edit-banner');
  if (banner) banner.classList.add('hidden');
  document.getElementById('save-question-btn').textContent = 'Αποθήκευση Ερώτησης';
}


// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function resetForm() {
  document.getElementById('q-text').value = '';
  document.getElementById('q-difficulty').value = '5';
  document.getElementById('options-list').innerHTML = '';
  addOptionRow();
  addOptionRow();
  document.querySelector('input[name="qtype"][value="mcq"]').checked = true;
  document.getElementById('add-option-btn').classList.remove('hidden');
  document.getElementById('new-course-wrap').classList.add('hidden');
}

function showFormMsg(text, type) {
  const box = document.getElementById('form-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

function showQuestionsMsg(text, type) {
  const box = document.getElementById('questions-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

// Ασφάλεια: μετατρέπει < > & σε ακίνδυνο κείμενο (αποτροπή XSS)
function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Για ασφαλή χρήση μέσα σε onclick="...('εδώ')"
function escapeAttr(str) {
  return String(str).replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

