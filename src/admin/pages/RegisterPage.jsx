import { useState } from 'react';
import { adminApi, encryptPassword } from '../api';

export default function RegisterPage({ onRegistered, onGoToLogin }) {
  const [form, setForm] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    firstName: '',
    lastName: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const updateField = (key, value) => {
    setForm((current) => ({ ...current, [key]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');

    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }

    setLoading(true);
    try {
      const encryptedPassword = await encryptPassword(form.password);
      const response = await adminApi.register({
        email: form.email,
        first_name: form.firstName,
        last_name: form.lastName,
        password: encryptedPassword,
      });

      if (response?.status === 'error') {
        setError(response.message || 'Registration failed.');
      } else {
        setSuccess('Account created successfully! Signing you in...');
        // Auto-login after register
        try {
          const loginResp = await adminApi.login({
            username: form.email,
            password: encryptedPassword,
          });
          if (loginResp?.status !== 'error') {
            onRegistered(loginResp);
            return;
          }
        } catch (_) {}
        // Fallback: go to login
        onGoToLogin();
      }
    } catch (err) {
      setError(err.message || 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-scene">
      <div className="login-shell admin-reveal">
        <div className="login-core">
          <div className="page-eyebrow">Evoke Moments Console</div>
          <h1>Create your account.</h1>
          <p>
            Set up your admin account to manage the platform.
          </p>

          <form className="login-form" onSubmit={handleSubmit}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <label>
                <span>First Name</span>
                <input
                  id="reg-firstname"
                  type="text"
                  value={form.firstName}
                  onChange={(e) => updateField('firstName', e.target.value)}
                  placeholder="John"
                  required
                />
              </label>
              <label>
                <span>Last Name</span>
                <input
                  id="reg-lastname"
                  type="text"
                  value={form.lastName}
                  onChange={(e) => updateField('lastName', e.target.value)}
                  placeholder="Doe"
                  required
                />
              </label>
            </div>
            <label>
              <span>Email Address</span>
              <input
                id="reg-email"
                type="email"
                value={form.email}
                onChange={(e) => updateField('email', e.target.value)}
                placeholder="admin@evokemoments.com"
                autoComplete="email"
                required
              />
            </label>
            <label>
              <span>Password</span>
              <input
                id="reg-password"
                type="password"
                value={form.password}
                onChange={(e) => updateField('password', e.target.value)}
                placeholder="At least 8 characters"
                autoComplete="new-password"
                required
              />
            </label>
            <label>
              <span>Confirm Password</span>
              <input
                id="reg-confirm-password"
                type="password"
                value={form.confirmPassword}
                onChange={(e) => updateField('confirmPassword', e.target.value)}
                placeholder="Repeat your password"
                autoComplete="new-password"
                required
              />
            </label>

            {error ? <div className="error-banner">{error}</div> : null}
            {success ? <div className="error-banner" style={{ background: 'rgba(0,200,100,0.12)', borderColor: 'rgba(0,200,100,0.3)', color: '#00c864' }}>{success}</div> : null}

            <button type="submit" id="reg-submit" className="primary-button wide" disabled={loading}>
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          <p style={{ marginTop: '1.5rem', textAlign: 'center', fontSize: '0.875rem', opacity: 0.7 }}>
            Already have an account?{' '}
            <button
              type="button"
              onClick={onGoToLogin}
              style={{ background: 'none', border: 'none', color: 'inherit', textDecoration: 'underline', cursor: 'pointer', fontSize: 'inherit' }}
            >
              Sign In
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
