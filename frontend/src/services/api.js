import axios from 'axios';

export const getApiErrorMessage = (error, fallback = 'Something went wrong. Please try again.') => {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail || error?.response?.data?.error || error?.response?.data?.message;
  if (status === 401) return 'Your session expired. Please sign in again.';
  if (status === 403) return 'This account does not have access to this workspace.';
  if (status === 503) return typeof detail === 'string' && /database|mongodb/i.test(detail)
    ? 'The database is temporarily unavailable. Please retry.'
    : 'Service temporarily unavailable. Please try again.';
  if (status === 404) return 'This record could not be found. It may have changed or been removed.';
  if (status === 409) {
    const requestUrl = String(error?.config?.url || '');
    if (/\/auth\/(?:me|sync)(?:\?|$)/.test(requestUrl) && typeof detail === 'string' && detail.trim()) return detail;
    return 'This conflicts with another record. Review the details and try again.';
  }
  if (status === 429) return 'Too many requests. Wait a moment and try again.';
  if (status >= 500) return 'The server could not complete the request. Please try again.';
  if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') return 'The request took too long. Please try again.';
  if (!error?.response) return 'Cannot reach the server. Check your connection and retry.';
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return fallback;
};

// Use the same-origin API route in development and when a local URL was left in
// deployment settings. A browser visiting Vercel cannot reach the developer's
// localhost; Vercel routes /api to the backend service.
const configuredApiUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL;
export const resolveApiBaseUrl = (configuredUrl, isDevelopment) => {
  const isLocalUrl = /^https?:\/\/(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:\/|$)/i
    .test(String(configuredUrl || '').trim());
  return isDevelopment || isLocalUrl ? '/api' : (configuredUrl || '/api');
};
const apiBaseUrl = resolveApiBaseUrl(configuredApiUrl, import.meta.env.DEV);

// Single Axios instance communicating with the single FastAPI backend
const api = axios.create({
  baseURL: apiBaseUrl,
  timeout: 30000,
  withCredentials: true,
});

// Dynamic token getter function injected by AuthContext / Clerk
let authTokenGetter = null;
const AUTH_TOKEN_TIMEOUT_MS = 5000;

export const withAuthTimeout = (getToken, timeoutMs = AUTH_TOKEN_TIMEOUT_MS) => {
  let timeoutId;
  const timeout = new Promise((_, reject) => {
    timeoutId = window.setTimeout(() => {
      const error = new Error('Authentication token request timed out.');
      error.code = 'ETIMEDOUT';
      reject(error);
    }, timeoutMs);
  });
  return Promise.race([Promise.resolve().then(getToken), timeout]).finally(() => {
    window.clearTimeout(timeoutId);
  });
};

export const setAuthTokenGetter = (getter) => {
  authTokenGetter = getter;
};

// Request interceptor: dynamically attaches fresh Clerk session token
api.interceptors.request.use(
  async (config) => {
    config.headers = config.headers || {};
    config.headers['X-DentCare-Request'] = '1';
    try {
      const isStaffLogin = String(config.url || '').includes('/auth/staff/login');
      if (!isStaffLogin && authTokenGetter) {
        const token = await withAuthTimeout(() => authTokenGetter(false));
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
      }
    } catch { /* The response interceptor handles expired sessions. */ }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handles 401 (re-auth) and 403 (access denied) in one place
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response) {
      const { status } = error.response;
      if (status === 401) {
        const request = error.config || {};
        const isStaffLogin = String(request.url || '').includes('/auth/staff/login');
        if (!isStaffLogin && !request._clerkTokenRefreshAttempted && authTokenGetter) {
          request._clerkTokenRefreshAttempted = true;
          try {
            const freshToken = await withAuthTimeout(() => authTokenGetter(true));
            if (freshToken) {
              request.headers = request.headers || {};
              request.headers.Authorization = `Bearer ${freshToken}`;
              return api.request(request);
            }
          } catch { /* The user-facing auth boundary reports the final 401. */ }
        }
      }
    }
    return Promise.reject(error);
  }
);

// Unified service API contracts
export const authService = {
  loginStaff: async (email, password) => {
    const res = await api.post('/auth/staff/login', { email, password }, { timeout: 30000 });
    return res.data;
  },
  getProfile: async (selectedRole) => {
    const headers = selectedRole ? { 'X-DentCare-Selected-Role': selectedRole } : undefined;
    const res = await api.get('/auth/me', { headers, timeout: 12000 });
    return res.data;
  },
  syncUser: async (metadata = {}) => {
    const res = await api.post('/auth/sync', metadata);
    return res.data;
  },
  updateProfile: async (data) => {
    const res = await api.put('/auth/profile', data);
    return res.data;
  },
  logout: async () => {
    const res = await api.post('/auth/logout', {}, { timeout: 1200 });
    return res.data;
  }
};

export const patientService = {
  getMe: async () => (await api.get('/patients/me')).data,
  updateMedicalHistory: async (data) => (await api.put('/patients/me/medical-history', data)).data,
  updateEmergencyContact: async (data) => (await api.put('/patients/me/emergency-contact', data)).data,
  getAll: async (params) => {
    const res = await api.get('/patients', { params });
    return res.data;
  },
  getById: async (id) => {
    const res = await api.get(`/patients/${id}`);
    return res.data;
  },
  create: async (data) => {
    const res = await api.post('/patients', data);
    return res.data;
  },
  update: async (id, data) => {
    const res = await api.put(`/patients/${id}`, data);
    return res.data;
  },
  delete: async (id) => {
    const res = await api.delete(`/patients/${id}`);
    return res.data;
  },
  getHistory: async (id) => {
    const res = await api.get(`/patients/${id}/history`);
    return res.data;
  }
};

export const appointmentService = {
  getAll: async (params) => {
    const res = await api.get('/appointments', { params });
    return res.data;
  },
  getDentists: async () => {
    const res = await api.get('/appointments/dentists', { params: { page: 1, limit: 100 } });
    return res.data;
  },
  getAvailability: async (date, dentistId, duration = 30) => (await api.get('/appointments/availability', { params: { date, dentistId: dentistId || undefined, duration } })).data,
  getById: async (id) => {
    const res = await api.get(`/appointments/${id}`);
    return res.data;
  },
  create: async (data) => {
    const res = await api.post('/appointments', data);
    return res.data;
  },
  update: async (id, data) => {
    const res = await api.put(`/appointments/${id}`, data);
    return res.data;
  },
  delete: async (id) => {
    const res = await api.delete(`/appointments/${id}`);
    return res.data;
  },
  updateStatus: async (id, status) => {
    const res = await api.put(`/appointments/${id}/status`, { status });
    return res.data;
  },
  cancelMine: async (id) => {
    const res = await api.put(`/appointments/${id}/cancel`);
    return res.data;
  },
  rescheduleMine: async (id, data) => (await api.put(`/appointments/${id}/reschedule`, data)).data,
  setCheckIn: async (id, status) => (await api.put(`/appointments/${id}/check-in`, { status })).data,
  updateMyAvailability: async (availability) => (await api.put('/appointments/my-availability', { availability })).data,
};

export const clinicService = {
  getServices: async () => (await api.get('/services')).data,
};

export const notificationService = {
  getAll: async (params) => (await api.get('/notifications', { params })).data,
  markRead: async (id) => (await api.put(`/notifications/${id}/read`)).data,
  markAllRead: async () => (await api.put('/notifications/read-all')).data,
};

export const treatmentService = {
  getAll: async (params) => {
    const res = await api.get('/treatments', { params });
    return res.data;
  },
  getById: async (id) => {
    const res = await api.get(`/treatments/${id}`);
    return res.data;
  },
  getByPatient: async (patientId) => {
    const res = await api.get(`/treatments/patient/${patientId}`);
    return res.data;
  },
  create: async (data) => {
    const res = await api.post('/treatments', data);
    return res.data;
  },
  update: async (id, data) => {
    const res = await api.put(`/treatments/${id}`, data);
    return res.data;
  }
};

export const xrayService = {
  getAll: async (params) => {
    const res = await api.get('/xrays', { params });
    return res.data;
  },
  getById: async (id) => {
    const res = await api.get(`/xrays/${id}`);
    return res.data;
  },
  upload: async (formData, onProgress) => {
    const res = await api.post('/xrays/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (event) => {
        if (event.total) onProgress?.(Math.round((event.loaded * 100) / event.total));
      },
    });
    return res.data;
  },
  delete: async (id) => {
    const res = await api.delete(`/xrays/${id}`);
    return res.data;
  },
  getByPatient: async (patientId) => {
    const res = await api.get(`/xrays/patient/${patientId}`);
    return res.data;
  },
  getFile: async (id) => {
    const res = await api.get(`/xrays/${id}/file`, { responseType: 'blob' });
    return res.data;
  }
};

export const dashboardService = {
  getStats: async () => {
    const res = await api.get('/dashboard/stats');
    return res.data;
  },
  getRecentAppointments: async () => {
    const res = await api.get('/dashboard/recent-appointments');
    return res.data;
  },
  getTreatmentTrends: async () => {
    const res = await api.get('/dashboard/treatment-trends');
    return res.data;
  },
  getAppointmentsByStatus: async () => {
    const res = await api.get('/dashboard/appointments-by-status');
    return res.data;
  },
  getRevenueTrends: async () => {
    const res = await api.get('/dashboard/revenue-trends');
    return res.data;
  }
};

export const invoiceService = {
  getAll: async (params) => (await api.get('/invoices', { params })).data,
  getById: async (id) => (await api.get(`/invoices/${id}`)).data,
  create: async (data) => (await api.post('/invoices', data)).data,
  recordPayment: async (id, data) => (await api.post(`/invoices/${id}/payments`, data)).data,
};

export const auditService = {
  getAll: async (params) => (await api.get('/admin/audit-log', { params })).data,
};

export const adminService = {
  getUsers: async (params) => {
    const res = await api.get('/admin/users', { params });
    return res.data;
  },
  deleteUser: async (id) => {
    const res = await api.delete(`/admin/users/${id}`);
    return res.data;
  },
  setUserStatus: async (id, isActive) => {
    const res = await api.put(`/admin/users/${id}/status`, { isActive });
    return res.data;
  },
  getUserStats: async () => {
    const res = await api.get('/admin/user-stats');
    return res.data;
  },
  updateStaffProfile: async (id, data) => (await api.put(`/admin/users/${id}/profile`, data)).data,
  resetStaffPassword: async (id) => (await api.post(`/admin/users/${id}/reset-password`)).data,
  getServices: async (params) => (await api.get('/admin/services', { params })).data,
  createService: async (data) => (await api.post('/admin/services', data)).data,
  updateService: async (id, data) => (await api.put(`/admin/services/${id}`, data)).data,
  archiveService: async (id) => (await api.delete(`/admin/services/${id}`)).data,
  getClinicSettings: async () => (await api.get('/admin/clinic-settings')).data,
  saveClinicSettings: async (data) => (await api.put('/admin/clinic-settings', data)).data,
  exportCsv: async (kind) => (await api.get(`/admin/exports/${kind}.csv`, { responseType: 'blob' })).data,
};

export const aiService = {
  analyzeSymptoms: async (data) => {
    const res = await api.post('/ai/analyze-symptoms', data, { timeout: 30000 });
    return res.data;
  },
  interpretXRay: async (file, { teethNumbers, clinicalNotes }) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('teeth_numbers', teethNumbers || '');
    formData.append('clinical_notes', clinicalNotes || '');
    const res = await api.post('/ai/interpret-xray', formData, { timeout: 48000 });
    return res.data;
  },
  sendReminder: async (data) => {
    const res = await api.post('/ai/send-reminder', data);
    return res.data;
  }
};

export default api;
