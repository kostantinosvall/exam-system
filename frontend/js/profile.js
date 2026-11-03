// =====================================================================
//  ΠΡΟΦΙΛ ΧΡΗΣΤΗ — αλλαγή στοιχείων
// =====================================================================

// null = αρκεί να είναι συνδεδεμένος (οποιοσδήποτε ρόλος)
if (guardPage(null)) {
  initTopbar();
  buildNav();
  loadProfile();
}

// Το μενού αλλάζει ανάλογα με τον ρόλο
function buildNav() {
  const nav = document.getElementById('dynamic-nav');
  const role = getRole();

  if (role === 'teacher') {
    nav.innerHTML = `
      <a href="teacher.html">Ερωτήσεις</a>
      <a href="test-builder.html">Δημιουργία Τεστ</a>
      <a href="stats.html">Στατιστικά</a>`;
  } else {
    nav.innerHTML = `
      <a href="student.html">Τεστ</a>
      <a href="student-history.html">Ιστορικό</a>`;
  }
}

// ---------------------------------------------------------------------
//  ΦΟΡΤΩΣΗ ΤΡΕΧΟΝΤΩΝ ΣΤΟΙΧΕΙΩΝ
// ---------------------------------------------------------------------
async function loadProfile() {
  try {
    const me = await apiGet('/profile/');

    document.getElementById('p-username').value = me.username;
    document.getElementById('p-email').value = me.email;
    document.getElementById('p-role').value =
      me.role === 'teacher' ? 'Καθηγητής' :
      me.role === 'student' ? 'Μαθητής' : 'Διαχειριστής';

    document.getElementById('loading').classList.add('hidden');
    document.getElementById('profile-form').classList.remove('hidden');

    document.getElementById('save-profile-btn')
            .addEventListener('click', saveProfile);
  } catch (err) {
    document.getElementById('loading').textContent = '';
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  ΑΠΟΘΗΚΕΥΣΗ
// ---------------------------------------------------------------------
async function saveProfile() {
  const btn = document.getElementById('save-profile-btn');

  const username = document.getElementById('p-username').value.trim();
  const email = document.getElementById('p-email').value.trim();
  const currentPass = document.getElementById('p-current-pass').value;
  const newPass = document.getElementById('p-new-pass').value;
  const confirmPass = document.getElementById('p-confirm-pass').value;

  // Έλεγχοι πριν το στείλουμε
  if (!username) { showMsg('Το όνομα χρήστη είναι υποχρεωτικό.', 'error'); return; }
  if (!email) { showMsg('Το email είναι υποχρεωτικό.', 'error'); return; }

  if (newPass || confirmPass) {
    if (newPass !== confirmPass) {
      showMsg('Οι νέοι κωδικοί δεν ταιριάζουν.', 'error');
      return;
    }
    if (!currentPass) {
      showMsg('Δώστε τον τρέχοντα κωδικό για να τον αλλάξετε.', 'error');
      return;
    }
  }

  btn.disabled = true;
  btn.textContent = 'Αποθήκευση...';
  try {
    const result = await apiPut('/profile/', {
      username: username,
      email: email,
      current_password: currentPass,
      new_password: newPass,
    });

    // ΣΗΜΑΝΤΙΚΟ: ενημέρωσε το localStorage με το νέο username
    localStorage.setItem('username', result.username);
    initTopbar();   // ξαναγέμισε την μπάρα με το νέο όνομα

    // Καθάρισε τα πεδία κωδικού
    document.getElementById('p-current-pass').value = '';
    document.getElementById('p-new-pass').value = '';
    document.getElementById('p-confirm-pass').value = '';

    showMsg(result.message, 'success');
  } catch (err) {
    showMsg(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Αποθήκευση Αλλαγών';
  }
}

// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function showMsg(text, type) {
  const box = document.getElementById('profile-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}