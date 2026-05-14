import { useEffect, useState } from 'react';
import { adminApi, encryptPassword } from '../admin/api';
import { clientApi } from '../clientApi';

function loadRazorpayScript() {
  if (window.Razorpay) {
    return Promise.resolve();
  }

  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.async = true;
    script.onload = resolve;
    script.onerror = () => reject(new Error('Unable to load Razorpay checkout'));
    document.body.appendChild(script);
  });
}

function getStepIndex(step) {
  switch (step) {
    case 'otp':
      return 2;
    case 'profile':
      return 3;
    case 'payment':
    case 'success':
      return 4;
    case 'email':
    default:
      return 1;
  }
}

export default function PublicAuthPage({ initialMode }) {
  const [mode, setMode] = useState(initialMode);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [signup, setSignup] = useState({
    step: 'email',
    email: '',
    otp: '',
    signupId: '',
    phone: '',
    companyName: '',
    subdomain: '',
    packages: [],
    selectedPackageId: '',
    gateways: [],
    selectedGateway: '',
    paymentSuccess: null,
  });

  useEffect(() => {
    setMode(initialMode);
    setError('');
    setNotice('');
  }, [initialMode]);

  useEffect(() => {
    if (initialMode !== 'signup') {
      return;
    }

    const savedEmail = sessionStorage.getItem('signup_email') || '';
    const savedSignupId = sessionStorage.getItem('signup_id') || '';
    const savedPackageId = sessionStorage.getItem('public_selectedPackageId') || '';
    const hasToken = Boolean(sessionStorage.getItem('clientAuthToken'));

    if (!savedEmail) {
      return;
    }

    setSignup((current) => ({
      ...current,
      email: savedEmail,
      signupId: savedSignupId,
      selectedPackageId: savedPackageId,
      step: hasToken ? 'profile' : current.step,
    }));

    if (hasToken) {
      clientApi
        .getPackages()
        .then((response) => {
          setSignup((current) => ({
            ...current,
            packages: response.data || [],
          }));
        })
        .catch(() => {});
    }
  }, [initialMode]);

  const switchMode = (nextMode) => {
    window.location.hash = `#/auth/${nextMode}`;
  };

  const updateLoginField = (key, value) => {
    setLoginForm((current) => ({ ...current, [key]: value }));
  };

  const updateSignupField = (key, value) => {
    setSignup((current) => ({ ...current, [key]: value }));
  };

  const handleLogin = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    setNotice('');

    try {
      const password = await encryptPassword(loginForm.password);
      const response = await adminApi.login({
        username: loginForm.email,
        password,
      });

      if (response?.status === 'error') {
        throw new Error(response.message || 'Login failed');
      }

      const redirectUrl = response?.redirect_url;
      if (redirectUrl) {
        try {
          const target = new URL(redirectUrl);
          const current = new URL(window.location.href);
          // If the redirect goes to a different port (e.g. Django :8001),
          // rewrite it to the current origin's port (e.g. Vite :5173)
          // so the session cookie that was just set is actually sent on the next request.
          if (target.port !== current.port) {
            // Build the tenant-specific URL on the current dev server
            // e.g. nimaisoft.127.0.0.1.nip.io:5173/static/react/#/client/dashboard
            const isClientAdmin = target.pathname.includes('/clientadmin/');
            const rewritten = new URL(window.location.href);
            rewritten.hostname = target.hostname; // keep the subdomain
            rewritten.pathname = '/static/react/';
            rewritten.hash = isClientAdmin ? '#/client/dashboard' : '#/admin/dashboard';
            window.location.assign(rewritten.href);
          } else {
            window.location.assign(redirectUrl);
          }
        } catch (_) {
          window.location.assign(redirectUrl);
        }
      } else {
        window.location.assign('/mainadmin/dashboard/');
      }
    } catch (err) {
      setError(err.message || 'Unable to sign in');
    } finally {
      setBusy(false);
    }
  };

  const handleSendOtp = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    setNotice('');

    try {
      const response = await clientApi.sendOtp(signup.email);
      if (response?.status !== 'success') {
        throw new Error(response?.message || 'Unable to send OTP');
      }

      sessionStorage.setItem('signup_email', signup.email);
      if (response?.data?.signup_id) {
        sessionStorage.setItem('signup_id', String(response.data.signup_id));
      }

      setSignup((current) => ({
        ...current,
        step: 'otp',
        signupId: String(response?.data?.signup_id || current.signupId || ''),
      }));
      setNotice(`OTP sent to ${signup.email}`);
    } catch (err) {
      setError(err.message || 'Unable to send OTP');
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyOtp = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    setNotice('');

    try {
      const response = await clientApi.verifyOtp(signup.email, signup.otp);
      if (response?.status !== 'success') {
        throw new Error(response?.message || 'OTP verification failed');
      }

      const payload = response.data || {};
      clientApi.setToken(payload.access);
      sessionStorage.setItem('signup_id', String(payload.signup_id));
      sessionStorage.setItem('signup_email', payload.email || signup.email);

      const packagesResponse = await clientApi.getPackages();
      const packages = packagesResponse.data || [];

      setSignup((current) => ({
        ...current,
        step: 'profile',
        signupId: String(payload.signup_id),
        packages,
        selectedPackageId:
          current.selectedPackageId ||
          sessionStorage.getItem('public_selectedPackageId') ||
          String(packages[0]?.pckg_id || ''),
      }));
      setNotice('Email verified. Complete your studio details.');
    } catch (err) {
      setError(err.message || 'Unable to verify OTP');
    } finally {
      setBusy(false);
    }
  };

  const handleProfileSubmit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    setNotice('');

    try {
      if (!signup.selectedPackageId) {
        throw new Error('Select a package to continue');
      }

      const response = await clientApi.tenantSignup({
        email: signup.email,
        phone: signup.phone,
        company_name: signup.companyName,
        subdomain: signup.subdomain,
      });

      if (response?.status !== 'success') {
        throw new Error(response?.message || 'Unable to save studio details');
      }

      const gatewaysResponse = await clientApi.getActivePaymentGateways();
      const gateways = gatewaysResponse.data || [];

      if (!gateways.length) {
        throw new Error('No active payment gateway found');
      }

      sessionStorage.setItem('public_selectedPackageId', String(signup.selectedPackageId));
      setSignup((current) => ({
        ...current,
        step: 'payment',
        signupId: String(response?.data?.signup_id || current.signupId),
        gateways,
        selectedGateway: current.selectedGateway || gateways[0]?.gateway_code || '',
      }));
      setNotice('Studio details saved. Complete payment to create your account.');
    } catch (err) {
      setError(err.message || 'Unable to save studio details');
    } finally {
      setBusy(false);
    }
  };

  const handlePayment = async () => {
    setBusy(true);
    setError('');
    setNotice('');

    try {
      if (!signup.selectedGateway) {
        throw new Error('Select a payment gateway');
      }

      const response = await clientApi.createPaymentOrder({
        signup_id: signup.signupId,
        gateway: signup.selectedGateway,
        package_id: signup.selectedPackageId,
      });

      if (response?.status !== 'success') {
        throw new Error(response?.message || 'Unable to start payment');
      }

      const paymentData = response.data || {};

      if (signup.selectedGateway === 'RAZORPAY') {
        await loadRazorpayScript();

        const result = await new Promise((resolve, reject) => {
          const razorpay = new window.Razorpay({
            key: paymentData.public_key,
            amount: Number(paymentData.amount) * 100,
            currency: paymentData.currency,
            order_id: paymentData.order_id,
            name: signup.companyName || 'Evoke Moments',
            description: 'Studio onboarding',
            prefill: {
              email: signup.email,
              contact: signup.phone,
            },
            handler: (gatewayPayload) => resolve(gatewayPayload),
            modal: {
              ondismiss: () => reject(new Error('Payment was cancelled')),
            },
            theme: {
              color: '#c85a40',
            },
          });

          razorpay.open();
        });

        const verifyResponse = await clientApi.verifyPayment({
          payment_id: paymentData.payment_id,
          gateway: signup.selectedGateway,
          gateway_payload: JSON.stringify(result),
        });

        if (verifyResponse?.status !== 'success') {
          throw new Error(verifyResponse?.message || 'Payment verification failed');
        }

        clientApi.clearToken();
        sessionStorage.removeItem('public_selectedPackageId');
        setSignup((current) => ({
          ...current,
          step: 'success',
          paymentSuccess: verifyResponse.data || {},
        }));
        setNotice('Payment completed. Credentials will be emailed after tenant provisioning finishes.');
        return;
      }

      if (paymentData.redirect_url) {
        window.location.assign(paymentData.redirect_url);
        return;
      }

      throw new Error('Selected payment gateway is not configured for this frontend yet');
    } catch (err) {
      setError(err.message || 'Unable to complete payment');
    } finally {
      setBusy(false);
    }
  };

  const selectedPackage = signup.packages.find(
    (entry) => String(entry.pckg_id) === String(signup.selectedPackageId)
  );

  const renderLogin = () => (
    <form className="public-auth-form" onSubmit={handleLogin}>
      <label>
        <span>Email</span>
        <input
          type="email"
          value={loginForm.email}
          onChange={(event) => updateLoginField('email', event.target.value)}
          placeholder="studio@company.com"
          autoComplete="username"
          required
        />
      </label>
      <label>
        <span>Password</span>
        <input
          type="password"
          value={loginForm.password}
          onChange={(event) => updateLoginField('password', event.target.value)}
          placeholder="Enter your password"
          autoComplete="current-password"
          required
        />
      </label>
      <button type="submit" className="public-auth-primary" disabled={busy}>
        {busy ? 'Signing in...' : 'Sign In'}
      </button>
    </form>
  );

  const renderSignup = () => {
    if (signup.step === 'email') {
      return (
        <form className="public-auth-form" onSubmit={handleSendOtp}>
          <label>
            <span>Work email</span>
            <input
              type="email"
              value={signup.email}
              onChange={(event) => updateSignupField('email', event.target.value)}
              placeholder="studio@company.com"
              required
            />
          </label>
          <button type="submit" className="public-auth-primary" disabled={busy}>
            {busy ? 'Sending OTP...' : 'Continue'}
          </button>
        </form>
      );
    }

    if (signup.step === 'otp') {
      return (
        <form className="public-auth-form" onSubmit={handleVerifyOtp}>
          <label>
            <span>Verification code</span>
            <input
              type="text"
              value={signup.otp}
              onChange={(event) => updateSignupField('otp', event.target.value.replace(/\D/g, ''))}
              placeholder="6 digit OTP"
              maxLength={6}
              required
            />
          </label>
          <button type="submit" className="public-auth-primary" disabled={busy}>
            {busy ? 'Verifying...' : 'Verify OTP'}
          </button>
        </form>
      );
    }

    if (signup.step === 'profile') {
      return (
        <form className="public-auth-form public-auth-grid" onSubmit={handleProfileSubmit}>
          <label className="public-auth-span-2">
            <span>Verified email</span>
            <input type="email" value={signup.email} readOnly />
          </label>
          <label>
            <span>Phone</span>
            <input
              type="tel"
              value={signup.phone}
              onChange={(event) => updateSignupField('phone', event.target.value)}
              placeholder="+91 9876543210"
              required
            />
          </label>
          <label>
            <span>Studio name</span>
            <input
              type="text"
              value={signup.companyName}
              onChange={(event) => updateSignupField('companyName', event.target.value)}
              placeholder="Evoke Weddings"
              required
            />
          </label>
          <label className="public-auth-span-2">
            <span>Subdomain</span>
            <div className="public-auth-domain">
              <input
                type="text"
                value={signup.subdomain}
                onChange={(event) => updateSignupField('subdomain', event.target.value.toLowerCase())}
                placeholder="evoke-demo"
                required
              />
              <small>.{import.meta.env.DEV ? '127.0.0.1.nip.io:8001' : 'your workspace domain'}</small>
            </div>
          </label>
          <div className="public-package-picker public-auth-span-2">
            <span>Choose plan</span>
            <div className="public-package-list">
              {signup.packages.map((entry) => (
                <button
                  key={entry.pckg_id}
                  type="button"
                  className={`public-package-card${
                    String(entry.pckg_id) === String(signup.selectedPackageId) ? ' active' : ''
                  }`}
                  onClick={() => updateSignupField('selectedPackageId', String(entry.pckg_id))}
                >
                  <strong>{entry.pckg_name}</strong>
                  <small>{entry.pckg_currency} {entry.pckg_price}</small>
                </button>
              ))}
            </div>
          </div>
          <button type="submit" className="public-auth-primary public-auth-span-2" disabled={busy}>
            {busy ? 'Saving...' : 'Continue to Payment'}
          </button>
        </form>
      );
    }

    if (signup.step === 'payment') {
      return (
        <div className="public-auth-form">
          <div className="public-payment-summary">
            <strong>{selectedPackage?.pckg_name || 'Selected plan'}</strong>
            <small>
              {selectedPackage?.pckg_currency} {selectedPackage?.pckg_price}
            </small>
          </div>
          <div className="public-package-picker">
            <span>Choose payment gateway</span>
            <div className="public-package-list">
              {signup.gateways.map((gateway) => (
                <button
                  key={gateway.gateway_code}
                  type="button"
                  className={`public-package-card${
                    gateway.gateway_code === signup.selectedGateway ? ' active' : ''
                  }`}
                  onClick={() => updateSignupField('selectedGateway', gateway.gateway_code)}
                >
                  <strong>{gateway.gateway_name}</strong>
                  <small>{gateway.gateway_code}</small>
                </button>
              ))}
            </div>
          </div>
          <button type="button" className="public-auth-primary" onClick={handlePayment} disabled={busy}>
            {busy ? 'Preparing payment...' : 'Pay and Create Account'}
          </button>
        </div>
      );
    }

    return (
      <div className="public-auth-success">
        <h3>Account creation is in progress</h3>
        <p>
          Payment succeeded for signup ID <strong>{signup.paymentSuccess?.signup_id}</strong>.
          The backend is provisioning the tenant and will email the generated login credentials to <strong>{signup.email}</strong>.
        </p>
        <button type="button" className="public-auth-primary" onClick={() => switchMode('login')}>
          Go to Sign In
        </button>
      </div>
    );
  };

  return (
    <div className="public-auth-scene">
      <div className="public-auth-shell">
        <aside className="public-auth-aside">
          <a href="/" className="public-auth-brand">Evoke Moments</a>
          <div className="public-auth-kicker">Single access flow</div>
          <h1>{mode === 'login' ? 'Sign in to your workspace.' : 'Create your studio account.'}</h1>
          <p>
            One React entry point for both signup and login. Existing Django APIs still handle authentication,
            tenant creation, payment, and dashboard data.
          </p>
          {mode === 'signup' ? (
            <div className="public-auth-steps">
              <span className={getStepIndex(signup.step) >= 1 ? 'active' : ''}>Email</span>
              <span className={getStepIndex(signup.step) >= 2 ? 'active' : ''}>OTP</span>
              <span className={getStepIndex(signup.step) >= 3 ? 'active' : ''}>Studio</span>
              <span className={getStepIndex(signup.step) >= 4 ? 'active' : ''}>Payment</span>
            </div>
          ) : null}
        </aside>

        <section className="public-auth-panel">
          <div className="public-auth-tabs">
            <button
              type="button"
              className={mode === 'login' ? 'active' : ''}
              onClick={() => switchMode('login')}
            >
              Sign In
            </button>
            <button
              type="button"
              className={mode === 'signup' ? 'active' : ''}
              onClick={() => switchMode('signup')}
            >
              Create Account
            </button>
          </div>

          {error ? <div className="error-banner">{error}</div> : null}
          {notice ? <div className="public-auth-notice">{notice}</div> : null}

          {mode === 'login' ? renderLogin() : renderSignup()}
        </section>
      </div>
    </div>
  );
}
