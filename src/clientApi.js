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

  const token = sessionStorage.getItem('clientAuthToken');
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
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

export const clientApi = {
  setToken(token) {
    if (token) {
      sessionStorage.setItem('clientAuthToken', token);
    } else {
      sessionStorage.removeItem('clientAuthToken');
    }
  },

  clearToken() {
    sessionStorage.removeItem('clientAuthToken');
  },

  sendOtp(email) {
    return apiRequest('/api/v1/frontendpackages/send-otp/', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  },

  verifyOtp(email, otp) {
    return apiRequest('/api/v1/frontendpackages/verify-otp/', {
      method: 'POST',
      body: JSON.stringify({ email, otp }),
    });
  },

  tenantSignup(data) {
    return apiRequest('/api/v1/frontendpackages/tenant-signup/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  getPackages() {
    return apiRequest('/api/v1/frontendpackages/get-package/');
  },

  getActivePaymentGateways() {
    return apiRequest('/api/v1/frontendpackages/get-active-payment-gateway/');
  },
  
  createPaymentOrder(data) {
    return apiRequest('/api/v1/frontendpackages/create-payment-order/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
  
  verifyPayment(data) {
    return apiRequest('/api/v1/frontendpackages/verify-payment/', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }
};
