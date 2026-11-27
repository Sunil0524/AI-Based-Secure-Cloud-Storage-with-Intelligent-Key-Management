/* =================================================================
   PAGE: Files — Upload, List, Download, Delete
   ================================================================= */
async function renderFiles() {
  buildAppShell('files', '<div class="loading-overlay"><div class="spinner"></div><p>Loading files...</p></div>');

  const res = await API.getFiles();
  const files = res.data ? res.data.files : [];

  document.getElementById('page-content').innerHTML = `
    <div class="card mb-3">
      <div class="card-header">
        <h3 class="card-title">Upload File</h3>
        <span class="text-sm text-muted">Files are encrypted with AES-256-GCM</span>
      </div>
      <div class="upload-zone" id="upload-zone">
        <div class="upload-icon">📤</div>
        <h3>Drop files here or click to browse</h3>
        <p>Maximum file size: 50 MB • All files are encrypted before storage</p>
        <input type="file" id="file-input" style="display:none">
      </div>
      <div id="upload-progress" style="display:none;margin-top:16px;">
        <div class="flex-between mb-2">
          <span class="text-sm" id="upload-filename"></span>
          <span class="text-sm text-muted" id="upload-status">Encrypting...</span>
        </div>
        <div class="progress-bar">
          <div class="progress-fill" id="upload-fill" style="width:0%"></div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Your Files (${files.length})</h3>
      </div>
      ${files.length === 0 ? `
        <div class="empty-state">
          <div class="empty-icon">📂</div>
          <h3>No files yet</h3>
          <p>Upload your first file to get started. All files are encrypted with AES-256-GCM.</p>
        </div>
      ` : `
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>File Name</th>
                <th>Size</th>
                <th>Upload Date</th>
                <th>Encryption</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${files.map(f => `
                <tr>
                  <td>
                    <div style="display:flex;align-items:center;gap:10px;">
                      <span style="font-size:18px;">${getFileIcon(f.original_name)}</span>
                      <span style="font-weight:500;color:var(--text-primary);">${escapeHtml(f.original_name)}</span>
                    </div>
                  </td>
                  <td><span class="font-mono text-sm">${formatBytes(f.file_size)}</span></td>
                  <td class="text-sm">${formatDate(f.upload_date)}</td>
                  <td>${f.encryption_status ? '<span class="badge badge-active">🔒 AES-256</span>' : '<span class="badge badge-revoked">Unencrypted</span>'}</td>
                  <td>
                    <div style="display:flex;gap:6px;">
                      <button class="btn btn-secondary btn-sm" onclick="downloadFile(${f.id}, '${escapeHtml(f.original_name)}')">📥 Download</button>
                      <button class="btn btn-danger btn-sm" onclick="deleteFile(${f.id})">🗑️</button>
                    </div>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      `}
    </div>
  `;

  // Wire up upload zone
  const zone = document.getElementById('upload-zone');
  const input = document.getElementById('file-input');

  zone.addEventListener('click', () => input.click());
  zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.classList.add('dragover'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    zone.classList.remove('dragover');
    if (e.dataTransfer.files.length) handleUpload(e.dataTransfer.files[0]);
  });
  input.addEventListener('change', () => { if (input.files.length) handleUpload(input.files[0]); });
}

async function handleUpload(file) {
  const progress = document.getElementById('upload-progress');
  const filename = document.getElementById('upload-filename');
  const status = document.getElementById('upload-status');
  const fill = document.getElementById('upload-fill');

  progress.style.display = 'block';
  filename.textContent = file.name;
  status.textContent = 'Encrypting & uploading...';
  fill.style.width = '30%';

  const res = await API.uploadFile(file);
  if (res.error) {
    fill.style.width = '100%';
    fill.style.background = 'var(--critical)';
    status.textContent = res.error;
    showToast(res.error, 'error');
  } else {
    fill.style.width = '100%';
    status.textContent = 'Upload complete!';
    showToast('File encrypted and uploaded successfully!', 'success');
    setTimeout(() => renderFiles(), 1000);
  }
}

async function downloadFile(id, name) {
  showToast('Decrypting and downloading...', 'info');
  try {
    const response = await API.downloadFile(id);
    if (!response.ok) {
      const err = await response.json();
      showToast(err.error || 'Download failed', 'error');
      return;
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.click();
    URL.revokeObjectURL(url);
    showToast('File downloaded successfully', 'success');
  } catch (e) {
    showToast('Download failed', 'error');
  }
}

async function deleteFile(id) {
  if (!confirm('Are you sure? This will permanently delete the encrypted file.')) return;
  const res = await API.deleteFile(id);
  if (res.error) {
    showToast(res.error, 'error');
  } else {
    showToast('File deleted', 'success');
    renderFiles();
  }
}

function getFileIcon(name) {
  const ext = (name || '').split('.').pop().toLowerCase();
  const icons = { pdf: '📄', docx: '📝', doc: '📝', xlsx: '📊', xls: '📊', csv: '📊', png: '🖼️', jpg: '🖼️', jpeg: '🖼️', gif: '🖼️', mp4: '🎬', mp3: '🎵', zip: '📦', rar: '📦', sql: '🗃️', yaml: '⚙️', json: '⚙️', txt: '📃' };
  return icons[ext] || '📁';
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/* =================================================================
   PAGE: Encryption Keys
   ================================================================= */
async function renderKeys() {
  buildAppShell('keys', '<div class="loading-overlay"><div class="spinner"></div><p>Loading keys...</p></div>');

  const res = await API.getKeys();
  const keys = res.data ? res.data.keys : [];

  document.getElementById('page-content').innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon keys">🔑</div>
        <div class="stat-info">
          <div class="stat-value">${keys.filter(k => k.status === 'active').length}</div>
          <div class="stat-label">Active Keys</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--medium-bg);color:var(--medium);">🔄</div>
        <div class="stat-info">
          <div class="stat-value">${keys.filter(k => k.status === 'rotated').length}</div>
          <div class="stat-label">Rotated Keys</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--critical-bg);color:var(--critical);">🚫</div>
        <div class="stat-info">
          <div class="stat-value">${keys.filter(k => k.status === 'revoked').length}</div>
          <div class="stat-label">Revoked Keys</div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Encryption Keys</h3>
        <span class="text-sm text-muted">AES-256-GCM • Keys are encrypted at rest</span>
      </div>
      ${keys.length === 0 ? `
        <div class="empty-state">
          <div class="empty-icon">🔑</div>
          <h3>No keys yet</h3>
          <p>Keys are automatically generated when you upload files.</p>
        </div>
      ` : `
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Key ID</th>
                <th>Version</th>
                <th>Algorithm</th>
                <th>Status</th>
                <th>Created</th>
                <th>Expires</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${keys.map(k => `
                <tr>
                  <td><span class="font-mono">#${k.id}</span></td>
                  <td><span class="font-mono">v${k.key_version}</span></td>
                  <td><span class="badge badge-active">${k.algorithm}</span></td>
                  <td>${statusBadge(k.status)}</td>
                  <td class="text-sm">${formatDate(k.created_at)}</td>
                  <td class="text-sm">${formatDate(k.expiry_date)}</td>
                  <td>
                    <div style="display:flex;gap:6px;">
                      ${k.status === 'active' ? `<button class="btn btn-secondary btn-sm" onclick="rotateKeyAction(${k.id})">🔄 Rotate</button>` : ''}
                      <button class="btn btn-ghost btn-sm" onclick="viewKeyHistory(${k.id})">📜 History</button>
                    </div>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      `}
    </div>

    <div id="key-history-modal"></div>
  `;
}

async function rotateKeyAction(id) {
  if (!confirm('Rotate this key? All files using this key will be re-encrypted with a new key.')) return;
  showToast('Rotating key and re-encrypting files...', 'info');
  const res = await API.rotateKey(id);
  if (res.error) {
    showToast(res.error, 'error');
  } else {
    showToast('Key rotated successfully!', 'success');
    renderKeys();
  }
}

async function viewKeyHistory(id) {
  const res = await API.getKeyHistory(id);
  if (res.error) { showToast(res.error, 'error'); return; }
  const history = res.data.history;

  document.getElementById('key-history-modal').innerHTML = `
    <div class="modal-overlay" onclick="closeKeyHistory(event)">
      <div class="modal" onclick="event.stopPropagation()">
        <div class="modal-header">
          <h2>Key Version History</h2>
          <button class="modal-close" onclick="document.getElementById('key-history-modal').innerHTML=''">&times;</button>
        </div>
        <div style="max-height:400px;overflow-y:auto;">
          ${history.map((h, i) => `
            <div style="padding:12px;border-bottom:1px solid var(--border);${i===0?'background:var(--accent-glow);border-radius:var(--radius);':''}">
              <div class="flex-between">
                <span class="font-mono" style="font-weight:600;">v${h.key_version} ${i===0?'(Current)':''}</span>
                ${statusBadge(h.status)}
              </div>
              <div class="text-sm text-muted mt-1">Created: ${formatDate(h.created_at)}</div>
              ${h.previous_key_id ? `<div class="text-sm text-muted">Previous: Key #${h.previous_key_id}</div>` : ''}
            </div>
          `).join('')}
        </div>
      </div>
    </div>
  `;
}

function closeKeyHistory(e) {
  if (e.target.classList.contains('modal-overlay')) {
    document.getElementById('key-history-modal').innerHTML = '';
  }
}

/* =================================================================
   PAGE: Monitoring — Activity Logs & Anomaly Detection
   ================================================================= */
async function renderMonitoring() {
  buildAppShell('monitoring', '<div class="loading-overlay"><div class="spinner"></div><p>Loading monitoring data...</p></div>');

  const [actRes, anomRes] = await Promise.all([API.getActivity(), API.getAnomalies()]);
  const activity = actRes.data ? actRes.data.activity : [];
  const anomaly = anomRes.data || {};
  const user = API.getUser();
  const isAdmin = user && user.role === 'admin';

  document.getElementById('page-content').innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon events">📡</div>
        <div class="stat-info">
          <div class="stat-value">${anomaly.total_events || 0}</div>
          <div class="stat-label">Total Events</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon anomaly">⚠️</div>
        <div class="stat-info">
          <div class="stat-value">${anomaly.anomalous_events || 0}</div>
          <div class="stat-label">Anomalies Detected</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:rgba(131,56,236,0.12);color:var(--purple);">🧠</div>
        <div class="stat-info">
          <div class="stat-value">${anomaly.model_loaded ? 'Active' : 'Not Trained'}</div>
          <div class="stat-label">Isolation Forest Model</div>
        </div>
      </div>
    </div>

    ${isAdmin ? `
    <div class="card mb-3">
      <div class="card-header">
        <h3 class="card-title">AI Anomaly Detection Control</h3>
      </div>
      <p class="text-sm text-muted mb-2">Train or retrain the Isolation Forest model using collected activity data. The model analyzes access frequency, key usage, failed logins, unique IPs, and request rates.</p>
      <button class="btn btn-primary" id="train-btn" onclick="trainModel()">🧠 Train / Retrain Model</button>
      <div id="train-result" class="mt-2"></div>
    </div>` : ''}

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Activity Log</h3>
        <span class="text-sm text-muted">${activity.length} events</span>
      </div>
      ${activity.length === 0 ? `
        <div class="empty-state">
          <div class="empty-icon">📋</div>
          <h3>No activity recorded</h3>
          <p>Activity logs will appear here as you interact with the system.</p>
        </div>
      ` : `
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Action</th>
                <th>IP Address</th>
                <th>File Access</th>
                <th>Key Usage</th>
                <th>Anomaly Score</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              ${activity.slice(0, 100).map(a => `
                <tr style="${a.is_anomalous ? 'background:var(--critical-bg);' : ''}">
                  <td class="text-sm">${formatDate(a.timestamp)}</td>
                  <td style="font-weight:500;">${a.action.replace('_', ' ')}</td>
                  <td><span class="font-mono text-sm">${a.ip_address || '—'}</span></td>
                  <td class="text-sm">${a.file_access_count}</td>
                  <td class="text-sm">${a.key_usage_count}</td>
                  <td><span class="font-mono text-sm">${a.anomaly_score !== null ? a.anomaly_score.toFixed(4) : '—'}</span></td>
                  <td>${a.is_anomalous ? '<span class="badge badge-anomalous">⚠️ Anomaly</span>' : '<span class="badge badge-normal">✓ Normal</span>'}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      `}
    </div>
  `;
}

async function trainModel() {
  const btn = document.getElementById('train-btn');
  const result = document.getElementById('train-result');
  btn.disabled = true;
  btn.textContent = '🧠 Training model...';
  result.innerHTML = '<div class="text-sm text-muted">Training in progress...</div>';

  const res = await API.triggerAnalysis();
  btn.disabled = false;
  btn.textContent = '🧠 Train / Retrain Model';

  if (res.error) {
    result.innerHTML = `<div style="color:var(--critical);" class="text-sm">${res.error}</div>`;
    showToast(res.error, 'error');
  } else {
    const d = res.data;
    result.innerHTML = `
      <div class="card" style="background:var(--accent-glow);border-color:var(--accent);">
        <div style="font-weight:600;margin-bottom:8px;">✅ Training Complete</div>
        <div class="text-sm">Samples: ${d.samples} • Anomalies detected: ${d.anomalies_detected} • Contamination: ${d.contamination}</div>
      </div>
    `;
    showToast(`Model trained on ${d.samples} samples, ${d.anomalies_detected} anomalies detected`, 'success');
  }
}

/* =================================================================
   PAGE: Security Alerts
   ================================================================= */
async function renderAlerts() {
  buildAppShell('alerts', '<div class="loading-overlay"><div class="spinner"></div><p>Loading alerts...</p></div>');

  const res = await API.getAlerts();
  const alerts = res.data ? res.data.alerts : [];
  const user = API.getUser();
  const isAdmin = user && user.role === 'admin';

  document.getElementById('page-content').innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--critical-bg);color:var(--critical);">🔴</div>
        <div class="stat-info">
          <div class="stat-value">${alerts.filter(a => a.severity === 'critical').length}</div>
          <div class="stat-label">Critical</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--high-bg);color:var(--high);">🟠</div>
        <div class="stat-info">
          <div class="stat-value">${alerts.filter(a => a.severity === 'high').length}</div>
          <div class="stat-label">High</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--medium-bg);color:var(--medium);">🟡</div>
        <div class="stat-info">
          <div class="stat-value">${alerts.filter(a => a.severity === 'medium').length}</div>
          <div class="stat-label">Medium</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background:var(--low-bg);color:var(--low);">🟢</div>
        <div class="stat-info">
          <div class="stat-value">${alerts.filter(a => a.status === 'resolved').length}</div>
          <div class="stat-label">Resolved</div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Security Alerts</h3>
      </div>
      ${alerts.length === 0 ? `
        <div class="empty-state">
          <div class="empty-icon">✅</div>
          <h3>No security alerts</h3>
          <p>Your system is operating normally. Alerts will appear here when anomalous activity is detected.</p>
        </div>
      ` : `
        <div style="display:flex;flex-direction:column;gap:12px;">
          ${alerts.map(a => `
            <div class="card" style="border-left: 4px solid var(--${a.severity});">
              <div class="flex-between">
                <div style="display:flex;align-items:center;gap:12px;">
                  ${severityBadge(a.severity)}
                  ${statusBadge(a.status)}
                </div>
                <span class="text-sm text-muted">${formatDate(a.timestamp)}</span>
              </div>
              <p style="margin:12px 0;font-size:14px;">${escapeHtml(a.message)}</p>
              ${a.response_action ? `<div class="text-sm" style="color:var(--cyan);"><strong>Response:</strong> ${escapeHtml(a.response_action)}</div>` : ''}
              ${isAdmin && a.status === 'active' ? `
                <div style="margin-top:12px;display:flex;gap:8px;">
                  <button class="btn btn-secondary btn-sm" onclick="acknowledgeAlert(${a.id})">👁️ Acknowledge</button>
                  <button class="btn btn-primary btn-sm" onclick="resolveAlert(${a.id})">✅ Resolve</button>
                </div>
              ` : ''}
            </div>
          `).join('')}
        </div>
      `}
    </div>
  `;
}

async function acknowledgeAlert(id) {
  const res = await API.updateAlert(id, 'acknowledged');
  if (res.error) { showToast(res.error, 'error'); return; }
  showToast('Alert acknowledged', 'info');
  renderAlerts();
}

async function resolveAlert(id) {
  const res = await API.updateAlert(id, 'resolved');
  if (res.error) { showToast(res.error, 'error'); return; }
  showToast('Alert resolved', 'success');
  renderAlerts();
}

/* =================================================================
   PAGE: Admin Panel
   ================================================================= */
async function renderAdmin() {
  const user = API.getUser();
  if (!user || user.role !== 'admin') {
    navigate('/dashboard');
    return;
  }

  buildAppShell('admin', '<div class="loading-overlay"><div class="spinner"></div><p>Loading admin panel...</p></div>');

  const [usersRes, statsRes] = await Promise.all([API.getUsers(), API.getSystemStats()]);
  const users = usersRes.data ? usersRes.data.users : [];
  const stats = statsRes.data || {};

  document.getElementById('page-content').innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon users">👥</div>
        <div class="stat-info">
          <div class="stat-value">${stats.total_users || 0}</div>
          <div class="stat-label">Total Users</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon files">📁</div>
        <div class="stat-info">
          <div class="stat-value">${stats.total_files || 0}</div>
          <div class="stat-label">Total Files</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon keys">🔑</div>
        <div class="stat-info">
          <div class="stat-value">${stats.active_keys || 0} / ${stats.total_keys || 0}</div>
          <div class="stat-label">Active / Total Keys</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon anomaly">⚠️</div>
        <div class="stat-info">
          <div class="stat-value">${stats.anomalous_events || 0}</div>
          <div class="stat-label">Anomalous Events</div>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header"><h3 class="card-title">Key Statistics</h3></div>
        <div style="display:flex;flex-direction:column;gap:12px;">
          <div class="flex-between">
            <span class="text-sm">Active Keys</span>
            <span class="badge badge-active">${stats.active_keys || 0}</span>
          </div>
          <div class="flex-between">
            <span class="text-sm">Rotated Keys</span>
            <span class="badge badge-rotated">${stats.rotated_keys || 0}</span>
          </div>
          <div class="flex-between">
            <span class="text-sm">Revoked Keys</span>
            <span class="badge badge-revoked">${stats.revoked_keys || 0}</span>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-header"><h3 class="card-title">Alert Statistics</h3></div>
        <div style="display:flex;flex-direction:column;gap:12px;">
          <div class="flex-between">
            <span class="text-sm">Active Alerts</span>
            <span class="badge badge-critical">${stats.active_alerts || 0}</span>
          </div>
          <div class="flex-between">
            <span class="text-sm">Total Alerts</span>
            <span class="text-sm font-mono">${stats.total_alerts || 0}</span>
          </div>
          <div class="flex-between">
            <span class="text-sm">Total Events</span>
            <span class="text-sm font-mono">${stats.total_events || 0}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="card mt-3">
      <div class="card-header">
        <h3 class="card-title">User Management</h3>
      </div>
      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>User</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Joined</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${users.map(u => `
              <tr>
                <td>
                  <div style="display:flex;align-items:center;gap:10px;">
                    <div class="user-avatar" style="width:32px;height:32px;font-size:12px;">${getInitials(u.name)}</div>
                    <span style="font-weight:500;color:var(--text-primary);">${escapeHtml(u.name)}</span>
                  </div>
                </td>
                <td class="text-sm">${u.email}</td>
                <td><span class="badge ${u.role === 'admin' ? 'badge-acknowledged' : 'badge-normal'}">${u.role}</span></td>
                <td>${statusBadge(u.status)}</td>
                <td class="text-sm">${formatDate(u.created_at)}</td>
                <td>
                  ${u.role !== 'admin' ? `
                    <select onchange="changeUserStatus(${u.id}, this.value)" style="background:var(--bg-input);color:var(--text-primary);border:1px solid var(--border);border-radius:var(--radius-sm);padding:4px 8px;font-size:12px;">
                      <option value="active" ${u.status==='active'?'selected':''}>Active</option>
                      <option value="suspended" ${u.status==='suspended'?'selected':''}>Suspended</option>
                      <option value="revoked" ${u.status==='revoked'?'selected':''}>Revoked</option>
                    </select>
                  ` : '<span class="text-sm text-muted">—</span>'}
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function changeUserStatus(userId, status) {
  const res = await API.updateUserStatus(userId, status);
  if (res.error) {
    showToast(res.error, 'error');
    renderAdmin();
  } else {
    showToast(`User status updated to ${status}`, 'success');
  }
}

/* =================================================================
   INIT: Start the router after ALL scripts have loaded
   ================================================================= */
// This runs at the end of the LAST script file (pages.js),
// so all functions (renderLogin, renderFiles, etc.) are guaranteed to exist.
router();
