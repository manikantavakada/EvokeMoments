import JSEncrypt from 'jsencrypt';

// RSA public key from backend (apps/utility/utility.py)
const RSA_PUBLIC_KEY = `-----BEGIN PUBLIC KEY-----
MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC9ITaISnuVTdhWW0008bVKqwMF
EkxBB4dA0svzCuQMmRXCZ9EFP8PL4VVqsju3lNdcpgRa8MzwCPRJ932+M7d6WNPz
fHoF/nK85//sVQdHCj0rF5PDfvTGOnDeYvN/cdI/cnqQCsSb5ThqO/lr5w+hPuPq
ri1okYc3yE2cWaYHSQIDAQAB
-----END PUBLIC KEY-----`;

export async function encryptPassword(plaintext) {
  try {
    const encrypt = new JSEncrypt();
    encrypt.setPublicKey(RSA_PUBLIC_KEY);
    const encrypted = encrypt.encrypt(plaintext);
    if (!encrypted) throw new Error('JSEncrypt failed to encrypt');
    return encrypted;
  } catch (err) {
    console.warn('RSA encryption failed, sending plain text:', err.message);
    return plaintext;
  }
}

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

  if (options.body && !headers.has('Content-Type')) {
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

export const adminApi = {
  getProfileDetails() {
    return apiRequest('/api/v1/backendadmin/get-profile-details/');
  },

  login(credentials) {
    return apiRequest('/api/v1/backendadmin/login/', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  },

  logout() {
    return apiRequest('/api/v1/backendadmin/logout/', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  },

  register(data) {
    return apiRequest('/api/v1/backendadmin/register/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  getDashboardCounts() {
    return apiRequest('/api/v1/dashboard/get-dashboard-counts/');
  },

  getAccountsTable(payload) {
    return apiRequest('/api/v1/tanents/accounts_tabledata/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getTenantSignupDetails(tenantId) {
    return apiRequest(
      `/api/v1/tanents/get_tenant_signup_details/?tenant=${tenantId}`
    );
  },

  getTenantSubscriptions(tenantId, payload) {
    return apiRequest(`/api/v1/tanents/tenant-subscriptions/?tenant=${tenantId}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getPackagesTable(payload) {
    return apiRequest('/api/v1/packages/packages-table-data/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getSignupLeadsTable(payload) {
    return apiRequest('/api/v1/packages/tanent-signup-leads-table-data/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getUsersTable(payload) {
    return apiRequest('/api/v1/adminusers/main-admin-users/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};
