function guardPage(requiredRole) {
  // 1. Δεν είναι συνδεδεμένος -> έξω
  if (!isLoggedIn()) {
    sessionStorage.setItem('returnTo', window.location.href);   // <-- ΝΕΟ
    window.location.href = 'login.html';
    return false;
  }

  // 2. Λάθος ρόλος -> στείλ' τον στη ΔΙΚΗ ΤΟΥ σελίδα
  if (requiredRole && getRole() !== requiredRole) {
    window.location.href = getRole() === 'teacher' ? 'teacher.html' : 'student.html';
    return false;
  }

  return true;
}

/** Γεμίζει την μπάρα με το όνομα χρήστη και συνδέει το logout */
function initTopbar() {
  const userSpan = document.getElementById('current-user');
  if (userSpan) {
    userSpan.textContent = getUsername() + ' (' + getRole() + ')';
  }
  const logoutBtn = document.getElementById('logout-btn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', logout);
  }
}

function requireAuth(requiredRole) {
  if (!isLoggedIn()) {
    sessionStorage.setItem('returnTo', window.location.href);
    window.location.replace('login.html');
    return false;
  }
  if (requiredRole && getRole() !== requiredRole) {
    window.location.replace(getRole() === 'teacher' ? 'teacher.html' : 'student.html');
    return false;
  }
  return true;
}