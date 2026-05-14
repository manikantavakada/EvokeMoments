import { useEffect, useState } from 'react';
import { adminApi, buildTablePayload } from '../api';
import DataTable from '../components/DataTable';
import DetailPanel, { DetailList } from '../components/DetailPanel';
import FilterBar from '../components/FilterBar';
import PageHeader from '../components/PageHeader';
import StatusPill from '../components/StatusPill';

const columns = ['id', 'domain', 'created_at', 'updated_at'];

const filterFields = [
  { key: 'id', label: 'Domain ID', placeholder: 'Search by ID' },
  { key: 'domain', label: 'Domain name', placeholder: 'studio.evokemoments.in' },
  { key: 'created_at', label: 'Created after', type: 'date' },
  { key: 'updated_at', label: 'Created before', type: 'date' },
];

export default function AccountsPage() {
  const [filters, setFilters] = useState({});
  const [page, setPage] = useState(1);
  const [state, setState] = useState({
    loading: true,
    rows: [],
    total: 0,
    error: '',
  });
  const [detail, setDetail] = useState({
    open: false,
    account: null,
    signup: null,
    subscriptions: [],
    loading: false,
  });

  useEffect(() => {
    let active = true;

    setState((current) => ({ ...current, loading: true, error: '' }));

    adminApi
      .getAccountsTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 0,
          orderDir: 'desc',
          columns,
          search: filters,
        })
      )
      .then((response) => {
        if (!active) {
          return;
        }
        setState({
          loading: false,
          rows: response.data || [],
          total: response.recordsFiltered || 0,
          error: '',
        });
      })
      .catch((err) => {
        if (!active) {
          return;
        }
        setState({
          loading: false,
          rows: [],
          total: 0,
          error: err.message,
        });
      });

    return () => {
      active = false;
    };
  }, [filters, page]);

  const handleFilterChange = (key, value) => {
    setPage(1);
    setFilters((current) => ({ ...current, [key]: value }));
  };

  const handleReset = () => {
    setPage(1);
    setFilters({});
  };

  const openDetail = async (row) => {
    setDetail({
      open: true,
      account: row,
      signup: null,
      subscriptions: [],
      loading: true,
    });

    try {
      const [signup, subscriptions] = await Promise.all([
        adminApi.getTenantSignupDetails(row.tenant?.id),
        adminApi.getTenantSubscriptions(
          row.tenant?.id,
          buildTablePayload({
            start: 0,
            length: 20,
            orderColumn: 0,
            orderDir: 'desc',
            columns: ['id'],
          })
        ),
      ]);

      setDetail({
        open: true,
        account: row,
        signup: signup.data || null,
        subscriptions: subscriptions.data || [],
        loading: false,
      });
    } catch (err) {
      setDetail({
        open: true,
        account: row,
        signup: null,
        subscriptions: [],
        loading: false,
      });
    }
  };

  const totalPages = Math.max(1, Math.ceil(state.total / 10));

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Tenant Accounts"
        title="Domains, schemas, and lifecycle context"
        description="Review every tenant domain in the public schema and drill into signup metadata and subscription history."
      />

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <FilterBar
        fields={filterFields}
        values={filters}
        onChange={handleFilterChange}
        onReset={handleReset}
      />

      <DataTable
        title="Tenant directory"
        subtitle="Click any row to inspect signup context and package history."
        columns={[
          { key: 'id', label: 'ID' },
          { key: 'domain', label: 'Domain' },
          { key: 'tenant.schema_name', label: 'Schema' },
          { key: 'created_at', label: 'Created' },
          { key: 'updated_at', label: 'Updated' },
          {
            key: 'actions',
            label: 'Inspect',
            render: (row) => (
              <button
                type="button"
                className="table-link"
                onClick={() => openDetail(row)}
              >
                Open
              </button>
            ),
          },
        ]}
        rows={state.rows}
        loading={state.loading}
        pagination={{ page, totalPages }}
        onPageChange={setPage}
      />

      <DetailPanel
        open={detail.open}
        onClose={() => setDetail((current) => ({ ...current, open: false }))}
        title={detail.account?.domain || 'Tenant account'}
        subtitle={detail.account?.tenant?.schema_name || 'Tenant detail'}
      >
        {detail.loading ? (
          <div className="table-state">Loading tenant detail...</div>
        ) : (
          <>
            <DetailList
              items={[
                { label: 'Company', value: detail.signup?.company_name },
                { label: 'Signup email', value: detail.signup?.email },
                { label: 'Phone', value: detail.signup?.phone },
                { label: 'Subdomain', value: detail.signup?.subdomain },
                { label: 'Signup status', value: detail.signup?.status, status: true },
                { label: 'Tenant schema', value: detail.account?.tenant?.schema_name },
              ]}
            />

            <div className="inline-section">
              <h3>Subscription history</h3>
              <div className="subscription-list">
                {detail.subscriptions.length ? (
                  detail.subscriptions.map((subscription) => (
                    <div
                      key={subscription.id}
                      className="subscription-card"
                    >
                      <div>
                        <strong>
                          {subscription.package?.pckg_name || 'Package'}
                        </strong>
                        <span>{subscription.created_at || '-'}</span>
                      </div>
                      <StatusPill value={subscription.status} />
                    </div>
                  ))
                ) : (
                  <div className="table-state">
                    No subscriptions returned for this tenant.
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </DetailPanel>
    </div>
  );
}
