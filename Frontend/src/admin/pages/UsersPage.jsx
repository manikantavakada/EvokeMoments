import { useEffect, useState } from 'react';
import { adminApi, buildTablePayload } from '../api';
import DataTable from '../components/DataTable';
import FilterBar from '../components/FilterBar';
import PageHeader from '../components/PageHeader';
import StatusPill from '../components/StatusPill';

const columns = ['id', 'created_at', 'updated_at'];

const filterFields = [
  { key: 'id', label: 'User email', placeholder: 'Search by email' },
  { key: 'created_at', label: 'Created after', type: 'date' },
  { key: 'updated_at', label: 'Created before', type: 'date' },
];

export default function UsersPage() {
  const [filters, setFilters] = useState({});
  const [page, setPage] = useState(1);
  const [state, setState] = useState({
    loading: true,
    rows: [],
    total: 0,
    error: '',
  });

  useEffect(() => {
    let active = true;

    setState((current) => ({ ...current, loading: true, error: '' }));

    adminApi
      .getUsersTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 0,
          orderDir: 'asc',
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

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Admin Access"
        title="User management with better visibility"
        description="Review main admin accounts, activity, and menu access density through the same backend user-management APIs."
      />

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <FilterBar
        fields={filterFields}
        values={filters}
        onChange={(key, value) => {
          setPage(1);
          setFilters((current) => ({ ...current, [key]: value }));
        }}
        onReset={() => {
          setPage(1);
          setFilters({});
        }}
      />

      <DataTable
        title="Admin users"
        subtitle="Permission coverage and recent login activity."
        columns={[
          {
            key: 'user.email',
            label: 'Email',
            render: (row) => row.user?.email || '-',
          },
          {
            key: 'is_superuser',
            label: 'Role',
            render: (row) => (
              <StatusPill value={row.is_superuser ? 'ACTIVE' : 'NA'} />
            ),
          },
          {
            key: 'enabled_opts',
            label: 'Enabled Options',
            render: (row) => `${row.enabled_opts || 0} / ${row.total_opts || 0}`,
          },
          {
            key: 'user.last_login',
            label: 'Last Login',
            render: (row) => row.user?.last_login || '-',
          },
          {
            key: 'created_at',
            label: 'Created',
            render: (row) => row.created_at || '-',
          },
        ]}
        rows={state.rows}
        loading={state.loading}
        pagination={{
          page,
          totalPages: Math.max(1, Math.ceil(state.total / 10)),
        }}
        onPageChange={setPage}
      />
    </div>
  );
}
