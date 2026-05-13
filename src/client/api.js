import JSEncrypt from 'jsencrypt';

const RSA_PUBLIC_KEY = `-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC9ITaISnuVTdhWW0008bVKqwMF
EkxBB4dA0svzCuQMmRXCZ9EFP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPz
fHoF/nK85//sVQdHCj0rF5PDfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPq
ri1okYc3yE2cWaYHSQIDAQAB
-----END PUBLIC KEY-----`;

const DEFAULT_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

function getCsrfToken() {
  const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
}

async function apiRequest(path, options = {}) {
  const url = path.startsWith('http') ? path : `${DEFAULT_BASE_URL}${path}`;
  const method = options.method || 'GET';
  const headers = new Headers(options.headers || {});

  if (!headers.has('Accept')) {
    headers.set('Accept', 'application/json');
  }

  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  if (method !== 'GET' && method !== 'HEAD') {
    const csrfToken = getCsrfToken();
    if (csrfToken) {
      headers.set('X-CSRFToken', csrfToken);
    }
  }

  const response = await fetch(url, {
    credentials: 'include',
    ...options,
    headers,
  });

  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message =
      typeof payload === 'object' && payload?.message
        ? payload.message
        : 'Request failed';
    throw new Error(message);
  }

  return payload;
}

export async function encryptPassword(plaintext) {
  try {
    const encrypt = new JSEncrypt();
    encrypt.setPublicKey(RSA_PUBLIC_KEY);
    const encrypted = encrypt.encrypt(plaintext);
    if (!encrypted) {
      throw new Error('JSEncrypt failed to encrypt');
    }
    return encrypted;
  } catch (error) {
    console.warn('RSA encryption failed, sending plain text:', error.message);
    return plaintext;
  }
}

export function buildTablePayload({
  start = 0,
  length = 10,
  orderColumn = 0,
  orderDir = 'desc',
  columns = [],
  search = {},
}) {
  const payload = {
    draw: 1,
    start,
    length,
    'order[0][column]': orderColumn,
    'order[0][dir]': orderDir,
  };

  columns.forEach((column, index) => {
    payload[`columns[${index}][data]`] = column;
    payload[`columns[${index}][search][value]`] = search[column] || '';
  });

  return payload;
}

function withQuery(path, params = {}) {
  const search = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') {
      return;
    }

    search.set(key, String(value));
  });

  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

export const clientApi = {
  getProfileDetails() {
    return apiRequest('/api/v1/clientadmin/get-profile-details/');
  },

  login(credentials) {
    return apiRequest('/api/v1/clientadmin/login/', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  },

  logout() {
    return apiRequest('/api/v1/clientadmin/logout/', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  getDashboardCounts(params = {}) {
    return apiRequest(
      withQuery('/api/v1/clientdashboard/get-dashboard-counts/', {
        from_date: params.fromDate,
        to_date: params.toDate,
      })
    );
  },

  getDashboardDetail(params = {}) {
    return apiRequest(
      withQuery('/api/v1/clientdashboard/get-dashboard-detail/', {
        from_date: params.fromDate,
        to_date: params.toDate,
        days: params.days,
      })
    );
  },

  refreshDashboard() {
    return apiRequest('/api/v1/clientdashboard/refresh-dashboard/', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  getUsersTable(payload) {
    return apiRequest('/api/v1/users/users-table-data/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // ── Events ───────────────────────────────────────────────────────────
  getEventsTable(payload) {
    return apiRequest('/api/v1/adminevents/events_tabledata/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getEventUsage() {
    return apiRequest('/api/v1/adminevents/get_event_usage/');
  },

  addEvent(formData) {
    return apiRequest('/api/v1/adminevents/add_event/', {
      method: 'POST',
      body: formData, // FormData – no Content-Type header, browser sets boundary
    });
  },

  updateEvent(formData) {
    return apiRequest('/api/v1/adminevents/update_event/', {
      method: 'POST',
      body: formData,
    });
  },

  deleteEvent(evntId) {
    const fd = new FormData();
    fd.append('evnt_id', evntId);
    return apiRequest('/api/v1/adminevents/delete_event/', {
      method: 'POST',
      body: fd,
    });
  },

  downloadEventsExcel(params = {}) {
    const query = new URLSearchParams();
    if (params.evnt_name) query.set('evnt_name', params.evnt_name);
    if (params.start_date) query.set('start_date', params.start_date);
    if (params.end_date) query.set('end_date', params.end_date);
    if (params.status) query.set('status', params.status);
    const url = `/api/v1/adminevents/events_excel/?${query.toString()}`;
    // Trigger browser download
    const a = document.createElement('a');
    a.href = url;
    a.download = '';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  },

  // ── Photos ────────────────────────────────────────────────────────────
  getPhotoCategoriesTable(payload) {
    return apiRequest('/api/v1/adminevents/photo_categories_tabledata/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getStorageUsage() {
    return apiRequest('/api/v1/adminevents/get_storage_usage/');
  },

  getEventCategories(evntId) {
    return apiRequest(withQuery('/api/v1/adminevents/get_event_categories/', { evnt_id: evntId }));
  },

  listEventPhotos(params = {}) {
    return apiRequest(
      withQuery('/api/v1/adminevents/list_event_photos/', {
        evnt_id: params.evntId,
        category: params.category,
        page: params.page,
        page_size: params.pageSize,
        common_only: params.commonOnly ? 1 : undefined,
      })
    );
  },

  presignPhotos(payload) {
    return apiRequest('/api/v1/adminevents/presign_event_photos/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  confirmPhotos(payload) {
    return apiRequest('/api/v1/adminevents/confirm_event_photos/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  deletePhotos(payload) {
    return apiRequest('/api/v1/adminevents/delete_event_photos/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  uploadEventPhotos(formData) {
    return apiRequest('/api/v1/adminevents/upload_event_photo/', {
      method: 'POST',
      body: formData,
    });
  },

  // ── Subscriptions ────────────────────────────────────────────────────
  getSubscriptionsTable(payload) {
    return apiRequest('/api/v1/subscriptions/tenant-subscription-tabledata/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // ── Registered Users ─────────────────────────────────────────────────
  getRegisteredUsersTable(payload) {
    return apiRequest('/api/v1/registeredeventusers/table-data/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // ── Notifications ─────────────────────────────────────────────────────
  getNotifications(params = {}) {
    return apiRequest(withQuery('/api/v1/get-notifications-list', params));
  },

  getNotificationStats() {
    return apiRequest('/api/v1/stats/');
  },

  markAllNotificationsRead() {
    return apiRequest('/api/v1/mark-all-read/', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  // ── Photo Categories (Master Entry) ──────────────────────────────────
  addPhotoCategory(formData) {
    return apiRequest('/api/v1/adminevents/add_photo_category/', {
      method: 'POST',
      body: formData,
    });
  },

  updatePhotoCategory(formData) {
    return apiRequest('/api/v1/adminevents/update_photo_category/', {
      method: 'POST',
      body: formData,
    });
  },

  deletePhotoCategory(catId) {
    const fd = new FormData();
    fd.append('cat_id', catId);
    return apiRequest('/api/v1/adminevents/delete_photo_category/', {
      method: 'POST',
      body: fd,
    });
  },
};

