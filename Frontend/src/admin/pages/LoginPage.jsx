import { useState } from 'react';
import { adminApi, encryptPassword } from '../api';

export default function LoginPage({ onLogin, onGoToRegister }) {
  const [form, setForm] = useState({ username: '', password: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const updateField = (key, value) => {
    setForm((current) => ({ ...current, [key]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      const encryptedPassword = await encryptPassword(form.password);
      const response = await adminApi.login({
        username: form.username,
        password: encryptedPassword,
      });

      if (response?.status === 'error') {
        setError(response.message || 'Login failed');
      } else {
        onLogin(response);
      }
    } catch (err) {
      setError(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-scene">
      <div className="login-shell admin-reveal">
        <div className="login-core">
          <div className="page-eyebrow">Evoke Moments Console</div>
          <h1>Welcome back.</h1>
          <p>
            Sign in to manage platform operations from the admin dashboard.
          </p>

          <form className="login-form" onSubmit={handleSubmit}>
            <label>
              <span>Email or username</span>
              <input
                id="login-username"
                type="text"
                value={form.username}
                onChange={(event) => updateField('username', event.target.value)}
                placeholder="admin@evokemoments.com"
                autoComplete="username"
                required
              />
            </label>
            <label>
              <span>Password</span>
              <input
                id="login-password"
                type="password"
                value={form.password}
                onChange={(event) => updateField('password', event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
                required
              />
            </label>
            {error ? <div className="error-banner">{error}</div> : null}
            <button type="submit" id="login-submit" className="primary-button wide" disabled={loading}>
              {loading ? 'Signing In...' : 'Sign In'}
            </button>
          </form>

          <p style={{ marginTop: '1.5rem', textAlign: 'center', fontSize: '0.875rem', opacity: 0.7 }}>
            Don't have an account?{' '}
            <button
              type="button"
              onClick={onGoToRegister}
              style={{ background: 'none', border: 'none', color: 'inherit', textDecoration: 'underline', cursor: 'pointer', fontSize: 'inherit' }}
            >
              Create Account
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
