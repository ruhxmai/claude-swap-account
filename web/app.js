const REFRESH_INTERVAL_MS = 20000;

const accountsList = document.getElementById('accountsList');
const statusText = document.getElementById('statusText');
const errorBox = document.getElementById('errorBox');
const errorText = document.getElementById('errorText');
const instancesBox = document.getElementById('instancesBox');
const refreshBtn = document.getElementById('refreshBtn');
const toast = document.getElementById('toast');
const mascotCelebrate = document.getElementById('mascotCelebrate');
const mascotGlow = document.getElementById('mascotGlow');

let refreshTimer = null;

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.classList.toggle('error', isError);
  toast.classList.remove('hidden');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toast.classList.add('hidden'), 3200);
}

function celebrateSwitch() {
  mascotCelebrate.classList.add('show');
  mascotGlow.classList.add('show');
  clearTimeout(celebrateSwitch._t);
  celebrateSwitch._t = setTimeout(() => {
    mascotCelebrate.classList.remove('show');
    mascotGlow.classList.remove('show');
  }, 3600);
}

function gaugeLevel(pct) {
  if (pct >= 90) return 'danger';
  if (pct >= 60) return 'warn';
  return 'ok';
}

function renderGauge(usage, key, label) {
  const data = usage[key];
  const pct = data ? data.pct : 0;
  const level = gaugeLevel(pct);
  const totalSegs = 24;
  const filledSegs = Math.round((pct / 100) * totalSegs);

  let segsHtml = '';
  for (let i = 0; i < totalSegs; i++) {
    const filled = i < filledSegs;
    segsHtml += `<div class="gauge-seg ${filled ? `filled ${level}` : ''}"></div>`;
  }

  const resetHtml = data
    ? `<div class="usage-reset">сброс через ${escapeHtml(data.in)} (${escapeHtml(data.resetsAt)})</div>`
    : '';

  return `
    <div class="usage-row">
      <span class="usage-label">${label}</span>
      <div class="gauge">${segsHtml}</div>
      <span class="usage-pct ${level}">${pct}%</span>
    </div>
    ${resetHtml}
  `;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str ?? '';
  return div.innerHTML;
}

function renderAccountCard(account) {
  const active = account.active;
  return `
    <div class="card ${active ? 'active' : ''}">
      <div class="card-head">
        <span class="card-email">${escapeHtml(account.email)}</span>
        ${active ? '<span class="badge">active</span>' : ''}
      </div>
      <div class="card-org">${escapeHtml(account.org)}</div>

      <div class="usage">
        ${renderGauge(account.usage, 'fiveHour', '5h')}
        ${renderGauge(account.usage, 'sevenDay', '7d')}
      </div>

      <div class="card-actions">
        <button class="btn primary" data-action="switch" data-email="${escapeHtml(account.email)}" ${active ? 'disabled' : ''}>
          ${active ? 'уже активен' : 'переключиться'}
        </button>
        <button class="btn ghost" data-action="run" data-email="${escapeHtml(account.email)}">
          терминал
        </button>
      </div>
    </div>
  `;
}

function renderInstances(instances) {
  if (!instances || instances.length === 0) {
    instancesBox.innerHTML = '';
    return;
  }
  const rows = instances.map(inst => `
    <div class="instance-row">
      <span class="instance-dot">●</span>
      <span class="instance-app">${escapeHtml(inst.app)}</span>
      <span class="instance-path" title="${escapeHtml(inst.path)}">${escapeHtml(inst.path)}</span>
      <span class="instance-info">(${escapeHtml(inst.info)})</span>
    </div>
  `).join('');

  instancesBox.innerHTML = `
    <div class="instances-title">running instances</div>
    ${rows}
  `;
}

async function refresh({ silent = false } = {}) {
  if (!silent) {
    refreshBtn.classList.add('spinning');
  }

  try {
    const data = await eel.get_accounts()();

    if (!data.ok) {
      errorText.textContent = data.error || 'неизвестная ошибка';
      errorBox.classList.remove('hidden');
      statusText.innerHTML = `<span style="color:var(--danger)">не удалось получить данные</span>`;
      return;
    }

    errorBox.classList.add('hidden');

    if (!data.accounts.length) {
      accountsList.innerHTML = `
        <div class="empty">
          <img src="assets/dino-peek.png" alt="" />
          <div>Аккаунты не найдены.<br/>Добавьте через <code>cswap --add-account</code></div>
        </div>
      `;
      statusText.textContent = 'нет аккаунтов';
      renderInstances([]);
      return;
    }

    accountsList.innerHTML = data.accounts.map(renderAccountCard).join('');

    const activeAcc = data.accounts.find(a => a.active);
    statusText.innerHTML = activeAcc
      ? `активен: <span class="active-email">${escapeHtml(activeAcc.email)}</span>`
      : 'нет активного аккаунта';

    renderInstances(data.instances);

    bindCardButtons();
  } catch (e) {
    errorText.textContent = String(e);
    errorBox.classList.remove('hidden');
  } finally {
    refreshBtn.classList.remove('spinning');
    scheduleRefresh();
  }
}

function scheduleRefresh() {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => refresh({ silent: true }), REFRESH_INTERVAL_MS);
}

function bindCardButtons() {
  accountsList.querySelectorAll('[data-action="switch"]').forEach(btn => {
    btn.addEventListener('click', () => handleSwitch(btn.dataset.email, btn));
  });
  accountsList.querySelectorAll('[data-action="run"]').forEach(btn => {
    btn.addEventListener('click', () => handleRun(btn.dataset.email, btn));
  });
}

async function handleSwitch(email, btn) {
  btn.disabled = true;
  btn.textContent = 'переключаю…';
  try {
    const res = await eel.switch_account(email)();
    if (res.ok) {
      showToast(`Переключено на ${email}. Переоткройте вкладку Claude Code в VS Code.`);
      celebrateSwitch();
    } else {
      showToast(res.message || 'Не удалось переключить аккаунт', true);
    }
  } catch (e) {
    showToast(String(e), true);
  } finally {
    refresh();
  }
}

async function handleRun(email, btn) {
  const original = btn.textContent;
  btn.textContent = 'запускаю…';
  btn.disabled = true;
  try {
    const res = await eel.run_in_terminal(email)();
    if (!res.ok) {
      showToast(res.error || 'Не удалось открыть терминал', true);
    }
  } catch (e) {
    showToast(String(e), true);
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
}

refreshBtn.addEventListener('click', () => refresh());

refresh();
