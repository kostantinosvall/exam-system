// =====================================================================
//  ΕΚΤΕΛΕΣΗ ΤΕΣΤ — με countdown timer
// =====================================================================

if (!guardPage('student')) {
  throw new Error('stop');   // ο φρουρός θα κάνει redirect
}
initTopbar();

// ---- STATE ----
let attemptId = null;
let questions = [];              // οι ερωτήσεις του τεστ
let currentIndex = 0;            // ποια ερώτηση βλέπουμε
let answers = {};                // { questionId: selectedOptionId }
let questionStartTime = {};      // { questionId: timestamp που ξεκίνησε να τη βλέπει }
let responseTimes = {};          // { questionId: συνολικά δευτερόλεπτα }

let timerInterval = null;
let secondsLeft = 0;
let submitted = false;

// ---- Είσοδος ----
init();

async function init() {
  // Πάρε το attempt_id από το URL: test-take.html?attempt=5
  const params = new URLSearchParams(window.location.search);
  attemptId = params.get('attempt');

  if (!attemptId) {
    alert('Δεν βρέθηκε προσπάθεια.');
    window.location.href = 'student.html';
    return;
  }

  await loadAttempt();
}

// ---------------------------------------------------------------------
//  ΦΟΡΤΩΣΗ — δεν υπάρχει "load attempt" endpoint, οπότε ξανα-ξεκινάμε
// ---------------------------------------------------------------------
async function loadAttempt() {
  // Το start_test επιστρέφει την ΥΠΑΡΧΟΥΣΑ προσπάθεια αν είναι ανοιχτή
  // (θυμήσου το refresh-protection της Μέρας 11).
  // Αλλά εδώ έχουμε ήδη attempt_id. Χρειαζόμαστε τις ερωτήσεις.
  // Λύση: το start_test χρειάζεται test_id, όχι attempt_id.
  // Γι' αυτό φτιάχνουμε μικρό endpoint που δίνει τις ερωτήσεις μιας προσπάθειας.

  try {
    const data = await apiGet('/attempts/' + attemptId + '/questions/');

    document.getElementById('test-title').textContent = data.title;
    questions = data.questions;
    secondsLeft = Math.round(data.seconds_left);

    document.getElementById('loading').classList.add('hidden');
    document.getElementById('test-area').classList.remove('hidden');

    startTimer();
    renderProgressDots();
    showQuestion(0);
  } catch (err) {
    document.getElementById('loading').innerHTML =
      '<div class="msg msg-error">' + err.message + '</div>';
  }
}

// ---------------------------------------------------------------------
//  TIMER — το πιο κρίσιμο κομμάτι
// ---------------------------------------------------------------------
function startTimer() {
  updateTimerDisplay();

  timerInterval = setInterval(() => {
    secondsLeft--;
    updateTimerDisplay();

    if (secondsLeft <= 0) {
      clearInterval(timerInterval);
      autoSubmit();
    }
  }, 1000);   // τρέχει κάθε 1000ms = 1 δευτερόλεπτο
}

function updateTimerDisplay() {
  const timer = document.getElementById('timer');
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;
  timer.textContent = mins + ':' + String(secs).padStart(2, '0');

  // Χρωματικές προειδοποιήσεις
  timer.className = 'timer';
  if (secondsLeft <= 30) {
    timer.classList.add('danger');
  } else if (secondsLeft <= 120) {
    timer.classList.add('warning');
  }
}

// ---------------------------------------------------------------------
//  ΕΜΦΑΝΙΣΗ ΕΡΩΤΗΣΗΣ
// ---------------------------------------------------------------------
function showQuestion(index) {
  // Πρώτα, κατέγραψε τον χρόνο που πέρασε στην ΠΡΟΗΓΟΥΜΕΝΗ ερώτηση
  recordTimeSpent();

  currentIndex = index;
  const q = questions[index];

  // Ξεκίνα το χρονόμετρο για ΑΥΤΗ την ερώτηση
  questionStartTime[q.id] = Date.now();

  document.getElementById('q-counter').textContent =
    'Ερώτηση ' + (index + 1) + ' από ' + questions.length;

  let html = '<div class="q-prompt">' + escapeHtml(q.text) + '</div>';
  for (const opt of q.options) {
    const isSelected = answers[q.id] === opt.id;
    html += `
      <label class="answer-option ${isSelected ? 'selected' : ''}">
        <input type="radio" name="q${q.id}" value="${opt.id}" ${isSelected ? 'checked' : ''}>
        ${escapeHtml(opt.text)}
      </label>`;
  }
  document.getElementById('question-box').innerHTML = html;

  // Σύνδεσε τα radio: όταν επιλέγει, αποθήκευσε την απάντηση
  document.querySelectorAll(`input[name="q${q.id}"]`).forEach(radio => {
    radio.addEventListener('change', () => {
      answers[q.id] = parseInt(radio.value);
      renderProgressDots();
      updateProgressText();
      // ενημέρωσε το highlight
      document.querySelectorAll('.answer-option').forEach(l => l.classList.remove('selected'));
      radio.closest('.answer-option').classList.add('selected');
    });
  });

  // Κουμπιά πλοήγησης
  document.getElementById('prev-btn').disabled = (index === 0);
  document.getElementById('next-btn').disabled = (index === questions.length - 1);

  renderProgressDots();
  updateProgressText();
}

// Καταγραφή χρόνου στην τρέχουσα ερώτηση (πριν αλλάξουμε)
function recordTimeSpent() {
  const q = questions[currentIndex];
  if (q && questionStartTime[q.id]) {
    const elapsed = (Date.now() - questionStartTime[q.id]) / 1000;   // σε δευτερόλεπτα
    responseTimes[q.id] = (responseTimes[q.id] || 0) + elapsed;      // πρόσθεσε (αν ξαναγυρίσει)
  }
}

// ---------------------------------------------------------------------
//  ΠΛΟΗΓΗΣΗ & ΠΡΟΟΔΟΣ
// ---------------------------------------------------------------------
document.getElementById('prev-btn').addEventListener('click', () => {
  if (currentIndex > 0) showQuestion(currentIndex - 1);
});
document.getElementById('next-btn').addEventListener('click', () => {
  if (currentIndex < questions.length - 1) showQuestion(currentIndex + 1);
});

function renderProgressDots() {
  const container = document.getElementById('progress-dots');
  container.innerHTML = '';
  questions.forEach((q, i) => {
    const dot = document.createElement('div');
    dot.className = 'dot';
    if (answers[q.id] !== undefined) dot.classList.add('answered');
    if (i === currentIndex) dot.classList.add('current');
    dot.textContent = i + 1;
    dot.addEventListener('click', () => showQuestion(i));
    container.appendChild(dot);
  });
}

function updateProgressText() {
  const answered = Object.keys(answers).length;
  document.getElementById('progress-text').textContent =
    answered + ' από ' + questions.length + ' απαντημένες';
}

// ---------------------------------------------------------------------
//  ΥΠΟΒΟΛΗ
// ---------------------------------------------------------------------
document.getElementById('submit-btn').addEventListener('click', () => {
  const answered = Object.keys(answers).length;
  const total = questions.length;
  let msg = 'Υποβολή τεστ;';
  if (answered < total) {
    msg = `Έχετε απαντήσει ${answered} από ${total}. Οι υπόλοιπες θα μετρήσουν λάθος. Υποβολή;`;
  }
  if (confirm(msg)) doSubmit();
});

function autoSubmit() {
  alert('Ο χρόνος τελείωσε. Το τεστ υποβάλλεται αυτόματα.');
  doSubmit();
}

async function doSubmit() {
  if (submitted) return;     // αποφυγή διπλής υποβολής
  submitted = true;

  recordTimeSpent();                    // κατέγραψε χρόνο τρέχουσας ερώτησης
  if (timerInterval) clearInterval(timerInterval);   // σταμάτα τον timer

  // Χτίσε το payload που περιμένει το submit_test (Μέρα 12)
  const answersData = questions.map(q => ({
    question_id: q.id,
    selected_option_id: answers[q.id] || null,
    response_time: responseTimes[q.id] ? Math.round(responseTimes[q.id] * 10) / 10 : null,
  }));

  try {
    const result = await apiPost('/attempts/' + attemptId + '/submit/', {
      answers: answersData,
    });

    // Αποθήκευσε το αποτέλεσμα και πήγαινε στη σελίδα αποτελεσμάτων (Μέρα 5)
    sessionStorage.setItem('lastResult', JSON.stringify(result));
    window.location.href = 'result.html?attempt=' + attemptId;
  } catch (err) {
    alert('Σφάλμα υποβολής: ' + err.message);
    submitted = false;   // επίτρεψε νέα προσπάθεια υποβολής
  }
}

// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Προειδοποίηση αν προσπαθήσει να φύγει με ανοιχτό τεστ
window.addEventListener('beforeunload', (e) => {
  if (!submitted) {
    e.preventDefault();
    e.returnValue = '';
  }
});