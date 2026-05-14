import { useEffect, useState } from 'react';
import DataTable from '../../admin/components/DataTable';
import FilterBar from '../../admin/components/FilterBar';
import PageHeader from '../../admin/components/PageHeader';
import { buildTablePayload, clientApi } from '../api';

const columns = ['profile__email', 'from_date', 'to_date'];

const filterFields = [
  { key: 'profile__email', label: 'User email', placeholder: 'Search by email' },
  { key: 'created_at', label: 'Created after', type: 'date' },
  { key: 'created_to', label: 'Created before', type: 'date' },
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

    clientApi
      .getUsersTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 0,
          orderDir: 'asc',
          columns,
          search: {
            profile__email: filters.profile__email,
            from_date: filters.created_at,
            to_date: filters.created_to,
          },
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
      .catch((error) => {
        if (!active) {
          return;
        }

        setState({
          loading: false,
          rows: [],
          total: 0,
          error: error.message,
        });
      });

    return () => {
      active = false;
    };
  }, [filters, page]);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Tenant Access"
        title="Client admin users"
        description="Review the real tenant users already managed in Django, including login activity and enabled menu permissions."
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
        title="Tenant users"
        subtitle="Live tenant user records without dummy placeholders."
        columns={[
          {
            key: 'user.email',
            label: 'Email',
            render: (row) => row.user?.email || '-',
          },
          {
            key: 'enabled_opts',
            label: 'Menu Access',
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
