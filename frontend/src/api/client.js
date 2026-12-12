const TOKEN_KEY = 'campuspulse_token';
const USER_KEY = 'campuspulse_user';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api${path}`, {
    ...options,
    headers,
  });

  const isJson = response.headers.get('content-type')?.includes('application/json');
  const data = isJson ? await response.json() : null;

  if (!response.ok) {
    let message = 'Request failed. Please try again.';
    if (data?.detail) {
      if (typeof data.detail === 'string') {
        message = data.detail;
      } else if (Array.isArray(data.detail)) {
        message = data.detail.map((item) => item.msg || JSON.stringify(item)).join(', ');
      }
    }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }

  return data;
}

export const api = {
  registerStudent(payload) {
    return request('/auth/student/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  login(payload, portal) {
    const query = portal ? `?portal=${encodeURIComponent(portal)}` : '';
    return request(`/auth/login${query}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getMe() {
    return request('/auth/me');
  },

  getDepartments() {
    return request('/departments');
  },

  submitComplaint(complaint_text, preferred_department = null) {
    return request('/student/complaints', {
      method: 'POST',
      body: JSON.stringify({
        complaint_text,
        preferred_department: preferred_department || null,
      }),
    });
  },

  getStudentComplaints() {
    return request('/student/complaints');
  },

  getAvailableCounsellingSlots() {
    return request('/student/counselling/slots');
  },

  bookCounsellingSlot(complaintCode, slotId) {
    return request(`/student/complaints/${encodeURIComponent(complaintCode)}/book-slot`, {
      method: 'POST',
      body: JSON.stringify({ slot_id: slotId }),
    });
  },

  requestFollowUp(complaintCode, note = null) {
    return request(`/student/complaints/${encodeURIComponent(complaintCode)}/follow-up`, {
      method: 'POST',
      body: JSON.stringify({ note }),
    });
  },

  getDepartmentComplaints({ status, search } = {}) {
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    if (search) params.set('search', search);
    const qs = params.toString();
    return request(`/department/complaints${qs ? `?${qs}` : ''}`);
  },

  updateDepartmentStatus(complaintCode, payload) {
    return request(`/department/complaints/${encodeURIComponent(complaintCode)}/status`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  assignCounsellor(complaintCode, payload) {
    return request(`/department/complaints/${encodeURIComponent(complaintCode)}/assign-counsellor`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  getDepartmentCounsellingSlots() {
    return request('/department/counselling/slots');
  },

  createCounsellingSlot(payload) {
    return request('/department/counselling/slots', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  deleteCounsellingSlot(slotId) {
    return request(`/department/counselling/slots/${slotId}`, {
      method: 'DELETE',
    });
  },

  completeCounsellingSession(slotId, payload) {
    return request(`/department/counselling/slots/${slotId}/complete`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  getAdminStats() {
    return request('/admin/stats');
  },

  getAdminComplaints({ department_id, status, search } = {}) {
    const params = new URLSearchParams();
    if (department_id) params.set('department_id', String(department_id));
    if (status) params.set('status', status);
    if (search) params.set('search', search);
    const qs = params.toString();
    return request(`/admin/complaints${qs ? `?${qs}` : ''}`);
  },

  reassignComplaint(complaintCode, payload) {
    return request(`/admin/complaints/${encodeURIComponent(complaintCode)}/reassign`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  adminUpdateStatus(complaintCode, payload) {
    return request(`/admin/complaints/${encodeURIComponent(complaintCode)}/status`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },
};
