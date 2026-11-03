const API_URL = 'http://localhost:8000/api';

/* ============ Διαχείριση Token ============ */

function saveAuth(token, role, username) {
  localStorage.setItem('token', token);
  localStorage.setItem('role', role);
  localStorage.setItem('username', username);
}

function getToken() {
  return localStorage.getItem('token');
}

function getRole() {
  return localStorage.getItem('role');
}

function getUsername() {
  return localStorage.getItem('username');
}

function isLoggedIn() {
  return !!localStorage.getItem('token');
}

function logout() {
  localStorage.removeItem('token');
  localStorage.removeItem('role');
  localStorage.removeItem('username');
  window.location.href = 'login.html';
}

/* ============ Κεντρικό API call ============ */

async function api(endpoint, options = {}) {
  const token = getToken();

  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  // ==> ΕΔΩ ΣΤΕΛΝΕΤΑΙ ΤΟ AUTHENTICATION <==
  if (token) {
    headers['Authorization'] = 'Bearer ' + token;
  }

  let response;
  try {
    response = await fetch(API_URL + endpoint, { ...options, headers });
  } catch (networkError) {
    throw new Error('Δεν είναι δυνατή η σύνδεση με τον server.');
  }

  // 204 = No Content (καμία απάντηση σώματος)
  if (response.status === 204) return null;

  const data = await response.json().catch(() => ({}));

  // Ληγμένο / άκυρο token -> αυτόματο logout
  if (response.status === 401 || response.status === 403) {
    const detail = data.detail || '';
    if (detail.includes('token') || detail.includes('credentials')) {
      logout();
      throw new Error('Η συνεδρία έληξε.');
    }
    throw new Error(data.error || data.detail || 'Δεν έχετε δικαίωμα.');
  }

  if (!response.ok) {
    throw new Error(data.error || data.detail || 'Κάτι πήγε στραβά.');
  }

  return data;
}

/* ============ Βοηθητικά shortcuts ============ */

function apiGet(endpoint) {
  return api(endpoint, { method: 'GET' });
}

function apiPost(endpoint, body) {
  return api(endpoint, { method: 'POST', body: JSON.stringify(body) });
}

function apiPut(endpoint, body) {
  return api(endpoint, { method: 'PUT', body: JSON.stringify(body) });
}

function apiDelete(endpoint) {
  return api(endpoint, { method: 'DELETE' });
}