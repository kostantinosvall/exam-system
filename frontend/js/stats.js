// =====================================================================
//  ΣΤΑΤΙΣΤΙΚΑ ΚΑΘΗΓΗΤΗ
// =====================================================================

if (guardPage('teacher')) {
  initTopbar();
  init();
}

// Κρατάμε αναφορές στα charts για να τα καταστρέφουμε πριν ξαναχτίσουμε
let distributionChart = null;

async function init() {
  await loadCourseDropdown();
  document.getElementById('stats-course').addEventListener('change', onCourseChange);
  document.getElementById('test-select').addEventListener('change', onTestChange);
}

async function loadCourseDropdown() {
  const select = document.getElementById('stats-course');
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

// Όταν αλλάζει μάθημα -> φόρτωσε όλες τις ενότητες
async function onCourseChange(e) {
  const courseName = e.target.value;
  if (!courseName) {
    hideAllCards();
    return;
  }
  await loadComparison(courseName);
  await loadTestDropdown(courseName);
  await loadQuestionAnalysis(courseName);
}

function hideAllCards() {
  document.getElementById('comparison-card').classList.add('hidden');
  document.getElementById('test-detail-card').classList.add('hidden');
  document.getElementById('questions-analysis-card').classList.add('hidden');
}

// ---------------------------------------------------------------------
//  1. ΣΥΓΚΡΙΣΗ ΤΕΣΤ
// ---------------------------------------------------------------------
async function loadComparison(courseName) {
  const card = document.getElementById('comparison-card');
  const content = document.getElementById('comparison-content');
  card.classList.remove('hidden');

  try {
    const data = await apiGet('/stats/course/?course=' + encodeURIComponent(courseName));

    if (data.tests.length === 0) {
      content.innerHTML = '<p class="muted">Κανένα τεστ δεν έχει δοθεί ακόμα σε αυτό το μάθημα.</p>';
      return;
    }

    let html = '<table><thead><tr>' +
      '<th>Τεστ</th><th>Τύπος</th><th>Προσπάθειες</th><th>Μέσος Όρος</th><th>Διακύμανση</th>' +
      '</tr></thead><tbody>';
    for (const t of data.tests) {
      html += `<tr>
        <td>${escapeHtml(t.title)}</td>
        <td>${t.test_type === 'manual' ? 'Χειροκίνητο' : 'Αυτόματο'}</td>
        <td>${t.attempts}</td>
        <td>${t.average_score}</td>
        <td>${t.variance}</td>
      </tr>`;
    }
    html += '</tbody></table>';
    content.innerHTML = html;
  } catch (err) {
    content.innerHTML = '';
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  2. ΑΝΑΛΥΣΗ ΕΝΟΣ ΤΕΣΤ (με ιστόγραμμα)
// ---------------------------------------------------------------------
async function loadTestDropdown(courseName) {
  const card = document.getElementById('test-detail-card');
  const select = document.getElementById('test-select');
  card.classList.remove('hidden');

  // Καθάρισε προηγούμενες επιλογές + το περιεχόμενο
  select.innerHTML = '<option value="">— Επιλέξτε τεστ —</option>';
  document.getElementById('test-detail-content').innerHTML = '';

  try {
    // Χρησιμοποιούμε το endpoint σύγκρισης για να πάρουμε τη λίστα τεστ
    const data = await apiGet('/stats/course/?course=' + encodeURIComponent(courseName));
    for (const t of data.tests) {
      const opt = document.createElement('option');
      opt.value = t.test_id;
      opt.textContent = t.title;
      select.appendChild(opt);
    }
  } catch (err) {
    showMsg(err.message, 'error');
  }
}

async function onTestChange(e) {
  const testId = e.target.value;
  const content = document.getElementById('test-detail-content');

  if (!testId) {
    content.innerHTML = '';
    return;
  }

  try {
    const stats = await apiGet('/stats/test/' + testId + '/');

    if (stats.attempts_count === 0) {
      content.innerHTML = '<p class="muted">' + (stats.message || 'Καμία προσπάθεια.') + '</p>';
      return;
    }

    // Κουτάκια με τα βασικά μέτρα
    content.innerHTML = `
      <div class="stat-grid">
        <div class="stat-box"><div class="value">${stats.average_score}</div><div class="label">Μέσος Όρος</div></div>
        <div class="stat-box"><div class="value">${stats.std_deviation}</div><div class="label">Τυπική Απόκλιση</div></div>
        <div class="stat-box"><div class="value">${stats.variance}</div><div class="label">Διακύμανση</div></div>
        <div class="stat-box"><div class="value">${stats.highest_score}</div><div class="label">Υψηλότερος</div></div>
        <div class="stat-box"><div class="value">${stats.lowest_score}</div><div class="label">Χαμηλότερος</div></div>
        <div class="stat-box"><div class="value">${stats.attempts_count}</div><div class="label">Προσπάθειες</div></div>
      </div>
      <div class="chart-wrap"><canvas id="dist-chart"></canvas></div>
    `;

    drawDistribution(stats.distribution);
  } catch (err) {
    content.innerHTML = '';
    showMsg(err.message, 'error');
  }
}

// Το ΙΣΤΟΓΡΑΜΜΑ κατανομής βαθμών
function drawDistribution(distribution) {
  const canvas = document.getElementById('dist-chart');

  // Κατέστρεψε το παλιό chart αν υπάρχει
  if (distributionChart) {
    distributionChart.destroy();
  }

  distributionChart = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: distribution.map(d => d.range),
      datasets: [{
        label: 'Αριθμός μαθητών',
        data: distribution.map(d => d.count),
        backgroundColor: '#2c5f8a',
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        title: { display: true, text: 'Κατανομή Βαθμολογιών' },
      },
      scales: {
        y: { beginAtZero: true, ticks: { stepSize: 1 }, title: { display: true, text: 'Μαθητές' } },
        x: { title: { display: true, text: 'Εύρος βαθμού' } },
      },
    },
  });
}

// ---------------------------------------------------------------------
//  3. ΑΝΑΛΥΣΗ ΕΡΩΤΗΣΕΩΝ
// ---------------------------------------------------------------------
async function loadQuestionAnalysis(courseName) {
  const card = document.getElementById('questions-analysis-card');
  const content = document.getElementById('questions-analysis-content');
  card.classList.remove('hidden');

  try {
    const data = await apiGet('/stats/questions/?course=' + encodeURIComponent(courseName));

    if (data.questions.length === 0) {
      content.innerHTML = '<p class="muted">Καμία ερώτηση δεν έχει απαντηθεί ακόμα.</p>';
      return;
    }

     let html = '<table><thead><tr>' +
      '<th>Ερώτηση</th><th>Δηλ. Δυσκολία</th><th>Απαντήθηκε</th>' +
      '<th>Επιτυχία</th><th>Αξιολόγηση</th><th>Διάκριση</th>' +   // ← Σημείο 1: νέα στήλη
      '</tr></thead><tbody>';

    for (const q of data.questions) {
      const flagClass = q.flag === 'πολύ εύκολη' ? 'flag-easy'
                      : q.flag === 'πολύ δύσκολη' ? 'flag-hard'
                      : 'flag-good';

      // ← Σημείο 2: κείμενο διάκρισης (— αν δεν υπάρχουν αρκετά δεδομένα)
      const discText = q.discrimination_index === null
        ? '—'
        : q.discrimination_index.toFixed(2) + ' (' + q.discrimination_flag + ')';

      html += `<tr>
        <td>${escapeHtml(q.text)}</td>
        <td>${q.assigned_difficulty}</td>
        <td>${q.times_answered} φορές</td>
        <td>${(q.success_rate * 100).toFixed(0)}%</td>
        <td><span class="flag ${flagClass}">${q.flag}</span></td>
        <td>${discText}</td>
      </tr>`;
    }
    html += '</tbody></table>';
    content.innerHTML = html;
  } catch (err) {
    content.innerHTML = '';
    showMsg(err.message, 'error');
  }
}

// ---------------------------------------------------------------------
//  ΒΟΗΘΗΤΙΚΑ
// ---------------------------------------------------------------------
function showMsg(text, type) {
  const box = document.getElementById('stats-msg');
  box.textContent = text;
  box.className = 'msg msg-' + type;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}