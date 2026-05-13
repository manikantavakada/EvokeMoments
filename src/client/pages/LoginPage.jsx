import { useState } from 'react';
import { clientApi, encryptPassword } from '../api';

export default function LoginPage({ onLogin }) {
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
      const response = await clientApi.login({
        username: form.username,
        password: encryptedPassword,
      });

      if (response?.status === 'error') {
        setError(response.message || 'Login failed');
        return;
      }

      onLogin(response);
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
          <div className="page-eyebrow">Evoke Moments Client Console</div>
          <h1>Welcome back.</h1>
          <p>
            Sign in to manage events, users, subscriptions, and photo delivery
            from your studio dashboard.
          </p>

          <form className="login-form" onSubmit={handleSubmit}>
            <label>
              <span>Email or username</span>
              <input
                type="text"
                value={form.username}
                onChange={(event) => updateField('username', event.target.value)}
                placeholder="studio@evokemoments.com"
                autoComplete="username"
                required
              />
            </label>
            <label>
              <span>Password</span>
              <input
                type="password"
                value={form.password}
                onChange={(event) => updateField('password', event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
                required
              />
            </label>

            {error ? <div className="error-banner">{error}</div> : null}

            <button type="submit" className="primary-button wide" disabled={loading}>
              {loading ? 'Signing In...' : 'Sign In'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
