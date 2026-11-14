import axios from 'axios';

export const getApiErrorMessage = (error, fallback = 'Something went wrong. Please try again.') => {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail || error?.response?.data?.error || error?.response?.data?.message;
  if (status === 401) return 'Your session expired. Please sign in again.';
  if (status === 403) return 'This account does not have access to this workspace.';
  if (status === 503) return 'Service temporarily unavailable. Please try again.';
  if (status === 404) return 'This record could not be found. It may have changed or been removed.';
  if (status === 409) return 'This conflicts with another record. Review the details and try again.';
  if (status === 429) return 'Too many requests. Wait a moment and try again.';
  if (status >= 500) return 'The server could not complete the request. Please try again.';
  if (!error?.response) return 'Cannot reach the server. Check your connection and retry.';
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return fallback;
};

// Single Axios instance communicating with the single FastAPI backend
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 15000,
});

// Dynamic token getter function injected by AuthContext / Clerk
let authTokenGetter = null;

export const setAuthTokenGetter = (getter) => {
  authTokenGetter = getter;
};

// Request interceptor: dynamically attaches fresh Clerk session token
api.interceptors.request.use(
  async (config) => {
    try {
      if (authTokenGetter) {
        const token = await authTokenGetter(false);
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
        if (!request._clerkTokenRefreshAttempted && authTokenGetter) {
          request._clerkTokenRefreshAttempted = true;
          try {
            const freshToken = await authTokenGetter(true);
            if (freshToken) {
              request.headers = request.headers || {};
              request.headers.Authorization = `Bearer ${freshToken}`;
              return api.request(request);
            }
          } catch { /* The user-facing auth boundary reports the final 401. */ }
        }
        // Token expired or invalid session
        if (
          typeof window !== 'undefined' &&
          !window.location.pathname.startsWith('/login') &&
          !window.location.pathname.startsWith('/register') &&
          !window.location.pathname.startsWith('/sign-in') &&
          !window.location.pathname.startsWith('/sign-up')
        ) {
          window.location.assign('/login');
        }
      }
    }
    return Promise.reject(error);
  }
);

// Unified service API contracts
export const authService = {
  getProfile: async (selectedRole) => {
    const headers = selectedRole ? { 'X-DentCare-Selected-Role': selectedRole } : undefined;
    const res = await api.get('/auth/me', { headers });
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
    const res = await api.get('/appointments/dentists');
    return res.data;
  },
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
  }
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
  updateUserRole: async (id, role) => {
    const res = await api.put(`/admin/users/${id}/role`, { role });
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
  inviteUser: async (data) => {
    const res = await api.post('/admin/users/invitations', data);
    return res.data;
  },
  getUserStats: async () => {
    const res = await api.get('/admin/user-stats');
    return res.data;
  }
};

export const aiService = {
  analyzeSymptoms: async (data) => {
    const res = await api.post('/ai/analyze-symptoms', data);
    return res.data;
  },
  interpretXRay: async (data) => {
    const res = await api.post('/ai/interpret-xray', data);
    return res.data;
  },
  sendReminder: async (data) => {
    const res = await api.post('/ai/send-reminder', data);
    return res.data;
  }
};

export default api;
