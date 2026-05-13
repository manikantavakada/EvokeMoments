import { useEffect, useState } from 'react';
import { adminApi, buildTablePayload } from '../api';
import DataTable from '../components/DataTable';
import FilterBar from '../components/FilterBar';
import PageHeader from '../components/PageHeader';
import StatusPill from '../components/StatusPill';

const columns = [
  'pckg_name',
  'pckg_price',
  'pcgl_max_events',
  'pcgl_validity_months',
  'pcgl_max_storage_gb',
  'pcgl_max_photos',
  'pcgl_max_users_per_event',
  'created_at',
  'updated_at',
  'pckg_currency',
  'pckg_status',
];

const filterFields = [
  { key: 'pckg_name', label: 'Package', placeholder: 'Wedding Pro' },
  { key: 'pckg_price', label: 'Min price', placeholder: '5000', type: 'number' },
  {
    key: 'pckg_currency',
    label: 'Currency',
    type: 'select',
    options: [{ value: 'INR', label: 'INR' }],
  },
  {
    key: 'pckg_status',
    label: 'Status',
    type: 'select',
    options: [
      { value: 'AC', label: 'Active' },
      { value: 'NA', label: 'Inactive' },
      { value: 'DL', label: 'Deleted' },
    ],
  },
];

function getLimit(pkg, key) {
  return pkg.limits?.[0]?.[key] ?? '-';
}

export default function PackagesPage() {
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
      .getPackagesTable(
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

  const totalPages = Math.max(1, Math.ceil(state.total / 10));

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Package Catalog"
        title="Subscription plans with cleaner readability"
        description="Browse package economics, limits, and availability using the existing package management APIs."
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
        title="Packages"
        subtitle="Readable limits, pricing, and status without the old template clutter."
        columns={[
          { key: 'pckg_name', label: 'Package' },
          { key: 'pckg_price', label: 'Price' },
          {
            key: 'max_events',
            label: 'Events',
            render: (row) => getLimit(row, 'pcgl_max_events'),
          },
          {
            key: 'validity',
            label: 'Validity',
            render: (row) => `${getLimit(row, 'pcgl_validity_months')} months`,
          },
          {
            key: 'storage',
            label: 'Storage',
            render: (row) => `${getLimit(row, 'pcgl_max_storage_gb')} GB`,
          },
          {
            key: 'photos',
            label: 'Photos',
            render: (row) => getLimit(row, 'pcgl_max_photos'),
          },
          {
            key: 'admins',
            label: 'Admin Seats',
            render: (row) => getLimit(row, 'pcgl_max_admin_users'),
          },
          {
            key: 'features',
            label: 'Features',
            render: (row) => row.features?.length || 0,
          },
          {
            key: 'pckg_status',
            label: 'Status',
            render: (row) => <StatusPill value={row.pckg_status} />,
          },
        ]}
        rows={state.rows}
        loading={state.loading}
        pagination={{ page, totalPages }}
        onPageChange={setPage}
      />
    </div>
  );
}
