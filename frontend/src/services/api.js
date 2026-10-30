import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('dentcare_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => Promise.reject(error));

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      if (typeof window !== 'undefined' && window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        localStorage.removeItem('dentcare_token');
        localStorage.removeItem('dentcare_user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authService = {
  login: async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    return res.data;
  },
  register: async (name, email, password, role) => {
    const res = await api.post('/auth/register', { name, email, password, role });
    return res.data;
  },
  getProfile: async () => {
    const res = await api.get('/auth/me');
    return res.data;
  },
  updateProfile: async (data) => {
    const res = await api.put('/auth/profile', data);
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
  upload: async (formData) => {
    const res = await api.post('/xrays/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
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
  }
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
