// =====================================================================
//  ΙΣΤΟΡΙΚΟ ΠΡΟΣΠΑΘΕΙΩΝ ΜΑΘΗΤΗ
// =====================================================================

if (guardPage('student')) {
  initTopbar();
  loadHistory();
}

async function loadHistory() {
  const container = document.getElementById('history-content');
  try {
    const attempts = await apiGet('/attempts/mine/');

    if (attempts.length === 0) {
      container.innerHTML = '<p class="muted">Δεν έχετε ολοκληρώσει τεστ ακόμα.</p>';
      return;
    }

    let html = '<table><thead><tr>' +
      '<th>Τεστ</th><th>Μάθημα</th><th>Ημερομηνία</th><th>Βαθμός</th>' +
      '</tr></thead><tbody>';

    for (const a of attempts) {
      const date = new Date(a.finished_at).toLocaleString('el-GR', {
        day: '2-digit', month: '2-digit', year: 'numeric',
        hour: '2-digit', minute: '2-digit',
      });
      const score = a.score != null ? Math.round(a.score) + '%' : '—';

      html += `<tr>
        <td>${escapeHtml(a.test_title)}</td>
        <td>${escapeHtml(a.course)}</td>
        <td>${date}</td>
        <td><strong>${score}</strong></td>
      </tr>`;
    }
    html += '</tbody></table>';
    container.innerHTML = html;
  } catch (err) {
    container.innerHTML = '';
    const box = document.getElementById('history-msg');
    box.textContent = err.message;
    box.className = 'msg msg-error';
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}