/* =========================================================
   Main App — SPA Router & Page Renderers
   ========================================================= */

// ── Toast notifications ──
function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

// ── Utility helpers ──
function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function formatDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) +
    ' ' + d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}

function getInitials(name) {
  return (name || 'U').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);
}

function severityBadge(s) {
  return `<span class="badge badge-${s}">${s.toUpperCase()}</span>`;
}

function statusBadge(s) {
  return `<span class="badge badge-${s}">${s}</span>`;
}

// ── SPA Router ──
// Route map uses string names to avoid ReferenceError
// (pages.js functions aren't defined yet when app.js runs)
const routeMap = {
  '/login': 'renderLogin',
  '/register': 'renderRegister',
  '/dashboard': 'renderDashboard',
  '/files': 'renderFiles',
  '/keys': 'renderKeys',
  '/monitoring': 'renderMonitoring',
  '/alerts': 'renderAlerts',
  '/admin': 'renderAdmin',
};

function navigate(hash) {
  window.location.hash = hash;
}

function getRoute() {
  return window.location.hash.slice(1) || '/login';
}

function router() {
  const route = getRoute();

  // Redirect to login if not authenticated
  if (!API.isAuthenticated() && route !== '/login' && route !== '/register') {
    navigate('/login');
    return;
  }

  // Redirect to dashboard if already authenticated and on login/register
  if (API.isAuthenticated() && (route === '/login' || route === '/register')) {
    navigate('/dashboard');
    return;
  }

  const fnName = routeMap[route];
  if (fnName && typeof window[fnName] === 'function') {
    window[fnName]();
  } else {
    navigate('/dashboard');
  }
}

window.addEventListener('hashchange', router);

// ── Sidebar Builder ──
function buildAppShell(activePage, content) {
  const user = API.getUser();
  const isAdmin = user && user.role === 'admin';
  const app = document.getElementById('app');

  app.innerHTML = `
    <aside class="sidebar" id="sidebar">
      <div class="sidebar-header">
        <div class="sidebar-logo">
          <div class="logo-icon">🔐</div>
          <div class="logo-text">SecureVault<span>AI Cloud Storage</span></div>
        </div>
      </div>
      <nav class="sidebar-nav">
        <div class="nav-section">
          <div class="nav-section-label">Main</div>
          <button class="nav-item ${activePage === 'dashboard' ? 'active' : ''}" onclick="navigate('/dashboard')">
            <span class="nav-icon">📊</span> Dashboard
          </button>
          <button class="nav-item ${activePage === 'files' ? 'active' : ''}" onclick="navigate('/files')">
            <span class="nav-icon">📁</span> Files
          </button>
          <button class="nav-item ${activePage === 'keys' ? 'active' : ''}" onclick="navigate('/keys')">
            <span class="nav-icon">🔑</span> Encryption Keys
          </button>
        </div>
        <div class="nav-section">
          <div class="nav-section-label">Security</div>
          <button class="nav-item ${activePage === 'monitoring' ? 'active' : ''}" onclick="navigate('/monitoring')">
            <span class="nav-icon">📡</span> Monitoring
          </button>
          <button class="nav-item ${activePage === 'alerts' ? 'active' : ''}" onclick="navigate('/alerts')">
            <span class="nav-icon">🚨</span> Alerts
            <span class="nav-badge" id="alert-badge" style="display:none"></span>
          </button>
          ${isAdmin ? `
          <button class="nav-item ${activePage === 'admin' ? 'active' : ''}" onclick="navigate('/admin')">
            <span class="nav-icon">⚙️</span> Admin Panel
          </button>` : ''}
        </div>
      </nav>
      <div class="sidebar-footer">
        <div class="user-info">
          <div class="user-avatar">${getInitials(user?.name)}</div>
          <div class="user-details">
            <div class="user-name">${user?.name || 'User'}</div>
            <div class="user-role">${user?.role || 'user'}</div>
          </div>
        </div>
        <button class="nav-item mt-1" onclick="handleLogout()" style="color: var(--critical);">
          <span class="nav-icon">🚪</span> Logout
        </button>
      </div>
    </aside>
    <main class="main-content">
      <header class="topbar">
        <div class="flex" style="align-items:center;gap:12px;">
          <button class="mobile-toggle" onclick="document.getElementById('sidebar').classList.toggle('open')">☰</button>
          <h1 class="topbar-title">${activePage.charAt(0).toUpperCase() + activePage.slice(1)}</h1>
        </div>
        <div class="topbar-actions">
          <span class="text-sm text-muted">${user?.email || ''}</span>
        </div>
      </header>
      <div class="page-content" id="page-content">
        ${content}
      </div>
    </main>
  `;

  // Load alert count for badge
  loadAlertBadge();
}

async function loadAlertBadge() {
  const res = await API.getAlerts('active');
  if (res.data && res.data.alerts) {
    const count = res.data.alerts.length;
    const badge = document.getElementById('alert-badge');
    if (badge && count > 0) {
      badge.textContent = count;
      badge.style.display = 'inline';
    }
  }
}

async function handleLogout() {
  await API.logout();
  API.clearAuth();
  navigate('/login');
  showToast('Logged out successfully', 'success');
}

/* =================================================================
   PAGE: Login
   ================================================================= */
function renderLogin() {
  const app = document.getElementById('app');
  app.innerHTML = `
    <div class="auth-container">
      <div class="auth-card">
        <div class="auth-header">
          <div class="auth-logo">🔐</div>
          <h1>Welcome Back</h1>
          <p>Sign in to SecureVault Cloud Storage</p>
        </div>
        <form id="login-form">
          <div class="form-group">
            <label class="form-label">Email Address</label>
            <input type="email" class="form-input" id="login-email" placeholder="you@example.com" required>
          </div>
          <div class="form-group">
            <label class="form-label">Password</label>
            <input type="password" class="form-input" id="login-password" placeholder="Enter your password" required>
          </div>
          <div id="login-error" style="color:var(--critical);font-size:13px;margin-bottom:12px;display:none;"></div>
          <button type="submit" class="btn btn-primary btn-block btn-lg" id="login-btn">Sign In</button>
        </form>
        <p style="text-align:center;margin-top:20px;font-size:14px;color:var(--text-muted);">
          Don't have an account? <a href="#/register">Create one</a>
        </p>
      </div>
    </div>
  `;

  document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('login-btn');
    const errEl = document.getElementById('login-error');
    btn.disabled = true;
    btn.textContent = 'Signing in...';
    errEl.style.display = 'none';

    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;

    const res = await API.login(email, password);
    if (res.error) {
      errEl.textContent = res.error;
      errEl.style.display = 'block';
      btn.disabled = false;
      btn.textContent = 'Sign In';
    } else {
      API.setToken(res.data.token);
      API.setUser(res.data.user);
      showToast('Welcome back!', 'success');
      navigate('/dashboard');
    }
  });
}

/* =================================================================
   PAGE: Register
   ================================================================= */
function renderRegister() {
  const app = document.getElementById('app');
  app.innerHTML = `
    <div class="auth-container">
      <div class="auth-card">
        <div class="auth-header">
          <div class="auth-logo">🔐</div>
          <h1>Create Account</h1>
          <p>Join SecureVault Cloud Storage</p>
        </div>
        <form id="register-form">
          <div class="form-group">
            <label class="form-label">Full Name</label>
            <input type="text" class="form-input" id="reg-name" placeholder="John Doe" required>
          </div>
          <div class="form-group">
            <label class="form-label">Email Address</label>
            <input type="email" class="form-input" id="reg-email" placeholder="you@example.com" required>
          </div>
          <div class="form-group">
            <label class="form-label">Password</label>
            <input type="password" class="form-input" id="reg-password" placeholder="Min. 6 characters" required minlength="6">
          </div>
          <div id="reg-error" style="color:var(--critical);font-size:13px;margin-bottom:12px;display:none;"></div>
          <button type="submit" class="btn btn-primary btn-block btn-lg" id="reg-btn">Create Account</button>
        </form>
        <p style="text-align:center;margin-top:20px;font-size:14px;color:var(--text-muted);">
          Already have an account? <a href="#/login">Sign in</a>
        </p>
      </div>
    </div>
  `;

  document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('reg-btn');
    const errEl = document.getElementById('reg-error');
    btn.disabled = true;
    btn.textContent = 'Creating account...';
    errEl.style.display = 'none';

    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;

    const res = await API.register(name, email, password);
    if (res.error) {
      errEl.textContent = res.error;
      errEl.style.display = 'block';
      btn.disabled = false;
      btn.textContent = 'Create Account';
    } else {
      API.setToken(res.data.token);
      API.setUser(res.data.user);
      showToast('Account created successfully!', 'success');
      navigate('/dashboard');
    }
  });
}

/* =================================================================
   PAGE: Dashboard
   ================================================================= */
async function renderDashboard() {
  buildAppShell('dashboard', '<div class="loading-overlay"><div class="spinner"></div><p>Loading dashboard...</p></div>');

  const res = await API.getDashboard();
  if (res.error) {
    document.getElementById('page-content').innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><h3>Error loading dashboard</h3><p>${res.error}</p></div>`;
    return;
  }

  const d = res.data;
  const user = API.getUser();
  const isAdmin = user && user.role === 'admin';

  document.getElementById('page-content').innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon files">📁</div>
        <div class="stat-info">
          <div class="stat-value">${d.file_count}</div>
          <div class="stat-label">Encrypted Files</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon keys">🔑</div>
        <div class="stat-info">
          <div class="stat-value">${d.key_count}</div>
          <div class="stat-label">Active Keys</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon alerts">🚨</div>
        <div class="stat-info">
          <div class="stat-value">${d.alert_count}</div>
          <div class="stat-label">Active Alerts</div>
        </div>
      </div>
      ${isAdmin ? `
      <div class="stat-card">
        <div class="stat-icon users">👥</div>
        <div class="stat-info">
          <div class="stat-value">${d.user_count}</div>
          <div class="stat-label">Total Users</div>
        </div>
      </div>` : ''}
      <div class="stat-card">
        <div class="stat-icon events">📡</div>
        <div class="stat-info">
          <div class="stat-value">${d.total_events}</div>
          <div class="stat-label">Total Events</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon anomaly">⚠️</div>
        <div class="stat-info">
          <div class="stat-value">${d.anomaly_rate}%</div>
          <div class="stat-label">Anomaly Rate</div>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Anomaly Detection Status</h3>
        </div>
        <div style="display:flex;align-items:center;gap:24px;">
          <div class="anomaly-gauge" style="--gauge-pct: ${Math.min(d.anomaly_rate * 5, 100)}%">
            <span class="gauge-value">${d.anomaly_rate}%</span>
          </div>
          <div>
            <div style="margin-bottom:12px;">
              <div class="text-sm text-muted">Total Events Analyzed</div>
              <div style="font-size:20px;font-weight:600;">${d.total_events}</div>
            </div>
            <div>
              <div class="text-sm text-muted">Anomalies Detected</div>
              <div style="font-size:20px;font-weight:600;color:var(--critical);">${d.anomalous_events}</div>
            </div>
          </div>
        </div>
        <div class="progress-bar mt-2">
          <div class="progress-fill" style="width: ${100 - d.anomaly_rate}%"></div>
        </div>
        <div class="text-sm text-muted mt-1">System Health: ${d.anomaly_rate < 5 ? 'Excellent' : d.anomaly_rate < 15 ? 'Good' : 'Attention Required'}</div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Recent Activity</h3>
          <button class="btn btn-ghost btn-sm" onclick="navigate('/monitoring')">View All</button>
        </div>
        ${d.recent_activity && d.recent_activity.length > 0 ? `
        <div style="max-height:300px;overflow-y:auto;">
          ${d.recent_activity.map(a => `
            <div style="display:flex;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--border);">
              <span style="font-size:16px;">${a.action === 'login' ? '🔓' : a.action === 'upload' ? '📤' : a.action === 'download' ? '📥' : a.action === 'key_access' ? '🔑' : a.action === 'failed_login' ? '❌' : '📋'}</span>
              <div style="flex:1;min-width:0;">
                <div class="text-sm" style="font-weight:500;">${a.action.replace('_', ' ')}</div>
                <div class="text-sm text-muted">${formatDate(a.timestamp)}</div>
              </div>
              ${a.is_anomalous ? '<span class="badge badge-anomalous">Anomaly</span>' : '<span class="badge badge-normal">Normal</span>'}
            </div>
          `).join('')}
        </div>` : '<div class="empty-state"><p>No recent activity</p></div>'}
      </div>
    </div>

    <div class="card mt-3">
      <div class="card-header">
        <h3 class="card-title">Quick Actions</h3>
      </div>
      <div class="flex gap-2 flex-wrap">
        <button class="btn btn-primary" onclick="navigate('/files')">📁 Upload Files</button>
        <button class="btn btn-secondary" onclick="navigate('/keys')">🔑 Manage Keys</button>
        <button class="btn btn-secondary" onclick="navigate('/monitoring')">📡 View Monitoring</button>
        ${isAdmin ? `<button class="btn btn-secondary" onclick="navigate('/admin')">⚙️ Admin Panel</button>` : ''}

      </div >
    </div >
  `;
}
