import { useEffect, useState } from 'react';
import { adminApi } from '../api';
import MetricCard from '../components/MetricCard';
import PageHeader from '../components/PageHeader';

function currency(amount) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(amount || 0));
}

export default function DashboardPage() {
  const [state, setState] = useState({
    loading: true,
    data: null,
    error: '',
  });

  useEffect(() => {
    let active = true;

    adminApi
      .getDashboardCounts()
      .then((response) => {
        if (!active) {
          return;
        }
        setState({ loading: false, data: response.data, error: '' });
      })
      .catch((err) => {
        if (!active) {
          return;
        }
        setState({ loading: false, data: null, error: err.message });
      });

    return () => {
      active = false;
    };
  }, []);

  const data = state.data;

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Command Center"
        title="Main admin overview"
        description="A polished snapshot of tenants, subscriptions, revenue, and platform operations using your existing Django dashboard data."
      />

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <div className="bento-grid">
        <MetricCard
          eyebrow="Tenants"
          value={state.loading ? '...' : data?.tenants_count || 0}
          label="Registered tenant organizations"
          detail="Tracks every active company account provisioned in the platform."
        />
        <MetricCard
          eyebrow="Users"
          value={state.loading ? '...' : data?.users?.global || 0}
          label="Global users in public schema"
          detail="Shared users authenticated in the central platform context."
        />
        <MetricCard
          eyebrow="Subscriptions"
          value={state.loading ? '...' : data?.subscriptions?.active || 0}
          label="Active subscription footprint"
          detail="Live tenant subscriptions currently serving production traffic."
        />
        <MetricCard
          eyebrow="Revenue"
          value={state.loading ? '...' : currency(data?.revenue?.total)}
          label="Successful payment volume"
          detail="Total successful collections reported from current gateway records."
        />
      </div>

      <section className="spotlight-shell admin-reveal">
        <div className="spotlight-core">
          <div className="spotlight-copy">
            <div className="page-eyebrow">Signals</div>
            <h2>What matters right now</h2>
            <p>
              Keep an eye on conversion rate, signup backlog, and admin density
              per tenant to understand whether growth is healthy or becoming
              operationally expensive.
            </p>
          </div>
          <div className="spotlight-metrics">
            <div className="spotlight-stat">
              <span>Conversion Rate</span>
              <strong>{state.loading ? '...' : `${data?.conversion_rate || 0}%`}</strong>
            </div>
            <div className="spotlight-stat">
              <span>Avg Admins / Tenant</span>
              <strong>{state.loading ? '...' : data?.users?.avg_admin_per_tenant || 0}</strong>
            </div>
            <div className="spotlight-stat">
              <span>Pending Payments</span>
              <strong>{state.loading ? '...' : data?.payments?.pending || 0}</strong>
            </div>
            <div className="spotlight-stat">
              <span>Active Gateways</span>
              <strong>{state.loading ? '...' : data?.system?.active_payment_gateways || 0}</strong>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
