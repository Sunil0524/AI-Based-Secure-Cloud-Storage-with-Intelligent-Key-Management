/* =========================================================
   API Service — handles all communication with Flask backend
   ========================================================= */

const API = {
  baseUrl: '/api',

  getToken() {
    return localStorage.getItem('token');
  },

  setToken(token) {
    localStorage.setItem('token', token);
  },

  setUser(user) {
    localStorage.setItem('user', JSON.stringify(user));
  },

  getUser() {
    const u = localStorage.getItem('user');
    return u ? JSON.parse(u) : null;
  },

  clearAuth() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  },

  isAuthenticated() {
    return !!this.getToken();
  },

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = { ...options.headers };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    // Don't set content-type for FormData (browser sets multipart boundary)
    if (!(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }

    try {
      const response = await fetch(url, { ...options, headers });
      const data = await response.json();

      if (response.status === 401) {
        this.clearAuth();
        if (window.location.hash !== '#/login') {
          window.location.hash = '#/login';
        }
        return { error: data.error || 'Session expired', status: 401 };
      }

      if (!response.ok) {
        return { error: data.error || 'Request failed', status: response.status };
      }

      return { data, status: response.status };
    } catch (err) {
      return { error: 'Network error. Please try again.', status: 0 };
    }
  },

  // ── Auth ──
  register(name, email, password) {
    return this.request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password }),
    });
  },

  login(email, password) {
    return this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  },

  getMe() {
    return this.request('/auth/me');
  },

  logout() {
    return this.request('/auth/logout', { method: 'POST' });
  },

  // ── Files ──
  getFiles() {
    return this.request('/files');
  },

  uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    return this.request('/files/upload', {
      method: 'POST',
      body: formData,
    });
  },

  downloadFile(id) {
    // Direct download via fetch with auth header
    const url = `${this.baseUrl}/files/${id}/download`;
    return fetch(url, {
      headers: { 'Authorization': `Bearer ${this.getToken()}` },
    });
  },

  deleteFile(id) {
    return this.request(`/files/${id}`, { method: 'DELETE' });
  },

  // ── Keys ──
  getKeys() {
    return this.request('/keys');
  },

  rotateKey(id) {
    return this.request(`/keys/${id}/rotate`, { method: 'POST' });
  },

  getKeyHistory(id) {
    return this.request(`/keys/${id}/history`);
  },

  // ── Monitoring ──
  getActivity() {
    return this.request('/monitoring/activity');
  },

  getAnomalies() {
    return this.request('/monitoring/anomalies');
  },

  triggerAnalysis() {
    return this.request('/monitoring/analyze', { method: 'POST' });
  },

  getDashboard() {
    return this.request('/monitoring/dashboard');
  },

  // ── Alerts ──
  getAlerts(status) {
    const qs = status ? `?status=${status}` : '';
    return this.request(`/alerts${qs}`);
  },

  updateAlert(id, status) {
    return this.request(`/alerts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  },

  // ── Admin ──
  getUsers() {
    return this.request('/admin/users');
  },

  updateUserStatus(id, status) {
    return this.request(`/admin/users/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  },

  getSystemStats() {
    return this.request('/admin/stats');
  },
};
