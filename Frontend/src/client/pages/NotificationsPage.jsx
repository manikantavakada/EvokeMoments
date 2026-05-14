import { useEffect, useState } from 'react';
import PageHeader from '../../admin/components/PageHeader';
import { clientApi } from '../api';

function formatDateTime(value) {
  if (!value) return '-';

  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value));
}

function formatLabel(value) {
  return String(value || '-')
    .replaceAll('_', ' ')
    .toLowerCase()
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export default function NotificationsPage() {
  const [state, setState] = useState({
    loading: true,
    marking: false,
    error: '',
    stats: null,
    notifications: [],
    unreadCount: 0,
  });

  const loadNotifications = async (preserve = false) => {
    setState((current) => ({
      ...current,
      loading: !preserve,
      error: '',
    }));

    try {
      const [statsResponse, listResponse] = await Promise.all([
        clientApi.getNotificationStats(),
        clientApi.getNotifications({ limit: 25, offset: 0 }),
      ]);

      setState((current) => ({
        ...current,
        loading: false,
        marking: false,
        error: '',
        stats: statsResponse?.data || null,
        notifications: listResponse?.data || [],
        unreadCount: listResponse?.unread_count || 0,
      }));
    } catch (error) {
      setState((current) => ({
        ...current,
        loading: false,
        marking: false,
        error: error.message || 'Unable to load notifications.',
      }));
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const handleMarkAllRead = async () => {
    setState((current) => ({ ...current, marking: true, error: '' }));

    try {
      await clientApi.markAllNotificationsRead();
      await loadNotifications(true);
    } catch (error) {
      setState((current) => ({
        ...current,
        marking: false,
        error: error.message || 'Unable to update notifications.',
      }));
    }
  };

  const stats = state.stats || {};
  const recent = stats.recent || state.notifications;

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Tenant Messages"
        title="Notifications"
        description="This React page reads the tenant notification feed, unread totals, and recent alert activity from the backend."
        actions={
          <button
            type="button"
            className="primary-button subtle"
            onClick={handleMarkAllRead}
            disabled={state.loading || state.marking || state.unreadCount === 0}
          >
            {state.marking ? 'Updating...' : 'Mark All Read'}
          </button>
        }
      />

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <div className="tenant-summary-grid">
        <article>
          <span>Total notifications</span>
          <strong>{state.loading ? '...' : stats.total ?? state.notifications.length}</strong>
        </article>
        <article>
          <span>Unread</span>
          <strong>{state.loading ? '...' : state.unreadCount}</strong>
        </article>
        <article>
          <span>High priority</span>
          <strong>{state.loading ? '...' : stats.by_priority?.HIGH || 0}</strong>
        </article>
        <article>
          <span>System alerts</span>
          <strong>{state.loading ? '...' : stats.by_type?.SYSTEM || 0}</strong>
        </article>
      </div>

      <section className="table-shell admin-reveal">
        <div className="table-core">
          <div className="table-topline">
            <div>
              <div className="page-eyebrow">Recent Feed</div>
              <h3>Latest notifications</h3>
              <p>Recent alert history from the same backend notifications module.</p>
            </div>
          </div>

          <div className="notification-list">
            {recent.length ? (
              recent.map((notification) => (
                <article className="notification-row" key={notification.notif_id}>
                  <div className="notification-copy">
                    <div className="notification-meta">
                      <span>{formatLabel(notification.notif_type)}</span>
                      <span>{formatLabel(notification.notif_priority)}</span>
                      <span>{formatLabel(notification.notif_status)}</span>
                    </div>
                    <strong>{notification.notif_title || 'Notification'}</strong>
                    <p>{notification.notif_message || '-'}</p>
                  </div>
                  <div className="notification-side">
                    <span>{formatDateTime(notification.notif_created_at)}</span>
                    {notification.notif_action_url ? (
                      <a href={notification.notif_action_url}>Open</a>
                    ) : null}
                  </div>
                </article>
              ))
            ) : (
              <div className="table-state">
                {state.loading ? 'Loading notifications...' : 'No notifications available.'}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
