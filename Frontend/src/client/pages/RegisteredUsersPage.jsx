import { useEffect, useState } from 'react';
import DataTable from '../../admin/components/DataTable';
import FilterBar from '../../admin/components/FilterBar';
import PageHeader from '../../admin/components/PageHeader';
import { buildTablePayload, clientApi } from '../api';

const columns = ['email', 'first_name', 'last_name', 'phone', 'from_date', 'to_date', 'status'];

const filterFields = [
  { key: 'email', label: 'Email', placeholder: 'Search by email' },
  { key: 'first_name', label: 'First name', placeholder: 'Search by first name' },
  { key: 'last_name', label: 'Last name', placeholder: 'Search by last name' },
  {
    key: 'status',
    label: 'Status',
    type: 'select',
    options: [
      { label: 'Active', value: 'active' },
      { label: 'Inactive', value: 'inactive' },
    ],
  },
  { key: 'from_date', label: 'Joined after', type: 'date' },
  { key: 'to_date', label: 'Joined before', type: 'date' },
];

export default function RegisteredUsersPage() {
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
      .getRegisteredUsersTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 5,
          orderDir: 'desc',
          columns,
          search: {
            email: filters.email,
            first_name: filters.first_name,
            last_name: filters.last_name,
            phone: filters.phone,
            from_date: filters.from_date,
            to_date: filters.to_date,
            status: filters.status,
          },
        })
      )
      .then((response) => {
        if (!active) return;

        setState({
          loading: false,
          rows: response.data || [],
          total: response.recordsFiltered || 0,
          error: '',
        });
      })
      .catch((error) => {
        if (!active) return;

        setState({
          loading: false,
          rows: [],
          total: 0,
          error: error.message || 'Unable to load registered users.',
        });
      });

    return () => {
      active = false;
    };
  }, [filters, page]);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Event Guests"
        title="Registered users"
        description="This React page reads the same tenant guest user records already maintained in the backend."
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
        title="Registered event users"
        subtitle="Live guest registrations from the tenant schema."
        columns={[
          { key: 'email', label: 'Email', render: (row) => row.email || '-' },
          { key: 'first_name', label: 'First Name', render: (row) => row.first_name || '-' },
          { key: 'last_name', label: 'Last Name', render: (row) => row.last_name || '-' },
          { key: 'phone', label: 'Phone', render: (row) => row.phone || '-' },
          {
            key: 'is_active',
            label: 'Status',
            render: (row) => (row.is_active ? 'Active' : 'Inactive'),
          },
          { key: 'date_joined', label: 'Joined', render: (row) => row.date_joined || '-' },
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
