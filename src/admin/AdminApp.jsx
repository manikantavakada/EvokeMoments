import { useEffect, useMemo, useState } from 'react';
import { ADMIN_NAV_ITEMS } from './adminData';
import { adminApi } from './api';
import { useConsoleRoute } from '../console/useConsoleRoute';
import DashboardPage from './pages/DashboardPage';
import AccountsPage from './pages/AccountsPage';
import PackagesPage from './pages/PackagesPage';
import SignupLeadsPage from './pages/SignupLeadsPage';
import UsersPage from './pages/UsersPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';

function shouldUseBackendRedirect(redirectUrl) {
  if (!redirectUrl) return false;

  try {
    const target = new URL(redirectUrl, window.location.origin);
    return target.origin !== window.location.origin;
  } catch {
    return false;
  }
}

function handleBackendRedirect(redirectUrl) {
  if (window.location.port === '5173') {
    // Rewrite the redirect to stay on the Vite dev server for hot reloading
    const target = new URL(redirectUrl);
    target.port = '5173';
    target.pathname = '/static/react/';
    
    // Convert backend path to React hash route
    const pathSection = redirectUrl.includes('/clientadmin/') ? 'clientadmin' : 'mainadmin';
    target.hash = `#/${pathSection}/dashboard`;
    
    window.location.assign(target.href);
  } else {
    window.location.assign(redirectUrl);
  }
}

function AdminWorkspace({ section, onNavigate, onLogout }) {
  const title = useMemo(
    () => ADMIN_NAV_ITEMS.find((item) => item.key === section),
    [section]
  );

  const renderPage = () => {
    switch (section) {
      case 'accounts':
        return <AccountsPage />;
      case 'packages':
        return <PackagesPage />;
      case 'signupleads':
        return <SignupLeadsPage />;
      case 'users':
        return <UsersPage />;
      case 'dashboard':
      default:
        return <DashboardPage />;
    }
  };

  return (
    <div className="admin-scene">
      <div className="admin-noise" />
      <aside className="admin-sidebar">
        <div className="brand-shell">
          <div className="brand-core">
            <div className="brand-mark">EM</div>
            <div>
              <strong>Evoke Moments</strong>
              <span>Platform Admin</span>
            </div>
          </div>
        </div>

        <nav className="admin-nav">
          {ADMIN_NAV_ITEMS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`nav-item${item.key === section ? ' active' : ''}`}
              onClick={() => onNavigate(item.key)}
            >
              <span>{item.label}</span>
              <small>{item.description}</small>
            </button>
          ))}
        </nav>

        <div className="sidebar-note">
          <span>Current section</span>
          <strong>{title?.label || 'Dashboard'}</strong>
          <p>{title?.description}</p>
        </div>
      </aside>

      <main className="admin-main">
        <header className="topbar">
          <div>
            <div className="page-eyebrow">React Admin</div>
            <h2>{title?.label || 'Dashboard'}</h2>
          </div>
          <div className="topbar-actions">
            <a className="ghost-button" href="/">
              Marketing Site
            </a>
            <button
              className="ghost-button"
              onClick={onLogout}
              style={{ cursor: 'pointer' }}
            >
              Logout
            </button>
          </div>
        </header>

        <div className="admin-content">{renderPage()}</div>
      </main>
    </div>
  );
}

export default function AdminApp() {
  const { route, navigate } = useConsoleRoute('admin');
  const [sessionState, setSessionState] = useState({
    loading: true,
    authenticated: false,
  });

  useEffect(() => {
    let active = true;

    adminApi
      .getProfileDetails()
      .then((response) => {
        if (!active) return;
        const authenticated = Boolean(response?.id && response?.email);
        setSessionState({ loading: false, authenticated });
        if (route.section === 'login' || route.section === 'register') {
          if (authenticated) {
            navigate('dashboard');
          }
        }
      })
      .catch(() => {
        if (!active) return;
        setSessionState({ loading: false, authenticated: false });
      });

    return () => { active = false; };
  }, []);

  const handleLogout = async () => {
    try {
      await adminApi.logout();
    } catch (_) {}
    setSessionState({ loading: false, authenticated: false });
    window.location.assign('/mainadmin/');
  };

  if (sessionState.loading) {
    return (
      <div className="login-scene">
        <div className="login-shell admin-reveal">
          <div className="login-core">
            <div className="page-eyebrow">Preparing Workspace</div>
            <h1>Checking your session...</h1>
            <p>Please wait a moment.</p>
          </div>
        </div>
      </div>
    );
  }

  if (route.section === 'register') {
    return (
      <RegisterPage
        onRegistered={() => {
          setSessionState({ loading: false, authenticated: true });
          navigate('dashboard');
        }}
        onGoToLogin={() => navigate('login')}
      />
    );
  }

  if (!sessionState.authenticated || route.section === 'login') {
    return (
        <LoginPage
        onLogin={(response) => {
          setSessionState({ loading: false, authenticated: true });
          if (shouldUseBackendRedirect(response?.redirect_url)) {
            handleBackendRedirect(response.redirect_url);
            return;
          }
          navigate('dashboard');
        }}
        onGoToRegister={() => navigate('register')}
      />
    );
  }

  return (
    <AdminWorkspace
      section={route.section}
      onNavigate={navigate}
      onLogout={handleLogout}
    />
  );
}
