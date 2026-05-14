import { useEffect, useMemo, useState } from 'react';
import { useConsoleRoute } from '../console/useConsoleRoute';
import { clientApi } from './api';
import { CLIENT_NAV_ITEMS } from './clientData';
import DashboardPage from './pages/DashboardPage';
import EventsPage from './pages/EventsPage';
import LoginPage from './pages/LoginPage';
import MasterEntryPage from './pages/MasterEntryPage';
import NotificationsPage from './pages/NotificationsPage';
import PhotosPage from './pages/PhotosPage';
import RegisteredUsersPage from './pages/RegisteredUsersPage';
import SubscriptionsPage from './pages/SubscriptionsPage';
import UsersPage from './pages/UsersPage';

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

function ClientWorkspace({ section, onNavigate, onLogout, profile }) {
  const [selectedEvent, setSelectedEvent] = useState(null);

  const title = useMemo(
    () => CLIENT_NAV_ITEMS.find((item) => item.key === section)?.label || 'Dashboard',
    [section]
  );

  // When Events page clicks "View Photos" for an event
  const handleNavigateToPhotos = (event) => {
    setSelectedEvent(event);
    onNavigate('photos');
  };

  // Clear selected event when navigating away from photos
  const handleNavigate = (key) => {
    if (key !== 'photos') setSelectedEvent(null);
    onNavigate(key);
  };

  const renderPage = () => {
    switch (section) {
      case 'users':
        return <UsersPage />;
      case 'events':
        return <EventsPage onNavigateToPhotos={handleNavigateToPhotos} />;
      case 'photos':
        return <PhotosPage event={selectedEvent} onBack={() => handleNavigate('events')} />;
      case 'photo_categories':
        return <MasterEntryPage />;
      case 'registeredusers':
        return <RegisteredUsersPage />;
      case 'notifications':
        return <NotificationsPage />;
      case 'subscriptions':
        return <SubscriptionsPage />;
      case 'dashboard':
      default:
        return <DashboardPage onNavigate={handleNavigate} />;
    }
  };

  return (
    <div className="client-console">
      <aside className="client-sidebar">
        <div className="client-sidebar-brand">
          <div className="client-sidebar-logo">EM</div>
          <div>
            <strong>Evoke Moments</strong>
            <span>Client Dashboard</span>
          </div>
        </div>

        <nav className="client-sidebar-nav">
          {CLIENT_NAV_ITEMS.map((item) => (
            item.type === 'href' ? (
              <a key={item.key} className="client-sidebar-link" href={item.href}>
                <span>{item.label}</span>
              </a>
            ) : (
              <button
                key={item.key}
                type="button"
                className={`client-sidebar-link${item.key === section ? ' active' : ''}`}
                onClick={() => handleNavigate(item.key)}
              >
                <span>{item.label}</span>
              </button>
            )
          ))}
        </nav>

        <div className="client-sidebar-footer">
          <span>Powered By</span>
          <strong>Evoke Moments</strong>
        </div>
      </aside>

      <main className="client-main">
        <header className="client-header">
          <div className="client-header-brand">
            <div className="client-header-title">{title}</div>
          </div>
          <div className="client-header-actions">
            <div className="client-header-user">{profile?.email || 'Client user'}</div>
          </div>
        </header>

        <div className="client-content">{renderPage()}</div>
      </main>
    </div>
  );
}

export default function ClientApp() {
  const { route, navigate } = useConsoleRoute('client');
  const [sessionState, setSessionState] = useState({
    loading: true,
    authenticated: false,
    profile: null,
  });

  useEffect(() => {
    let active = true;

    clientApi
      .getProfileDetails()
      .then((response) => {
        if (!active) return;
        const authenticated = Boolean(response?.id && response?.email);
        setSessionState({ loading: false, authenticated, profile: response || null });
        if (authenticated && route.section === 'login') {
          navigate('dashboard');
        }
      })
      .catch(() => {
        if (!active) return;
        setSessionState({ loading: false, authenticated: false, profile: null });
      });

    return () => {
      active = false;
    };
  }, []);

  const handleLogout = async () => {
    try {
      await clientApi.logout();
    } catch (_) {}

    setSessionState({ loading: false, authenticated: false, profile: null });
    window.location.assign('/clientadmin/');
  };

  if (sessionState.loading) {
    return (
      <div className="login-scene">
        <div className="login-shell admin-reveal">
          <div className="login-core">
            <div className="page-eyebrow">Preparing Workspace</div>
            <h1>Checking your tenant session...</h1>
            <p>Please wait a moment.</p>
          </div>
        </div>
      </div>
    );
  }

  if (!sessionState.authenticated || route.section === 'login') {
    return (
        <LoginPage
          onLogin={(response) => {
          setSessionState({
            loading: false,
            authenticated: true,
            profile: response?.user || null,
          });
          if (shouldUseBackendRedirect(response?.redirect_url)) {
            handleBackendRedirect(response.redirect_url);
            return;
          }
          navigate('dashboard');
        }}
      />
    );
  }

  return (
    <ClientWorkspace
      section={route.section}
      onNavigate={navigate}
      onLogout={handleLogout}
      profile={sessionState.profile}
    />
  );
}
