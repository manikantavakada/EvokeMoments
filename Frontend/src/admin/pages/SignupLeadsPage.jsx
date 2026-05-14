import { useEffect, useState } from 'react';
import { adminApi, buildTablePayload } from '../api';
import DataTable from '../components/DataTable';
import FilterBar from '../components/FilterBar';
import PageHeader from '../components/PageHeader';
import StatusPill from '../components/StatusPill';

const columns = [
  'company_name',
  'subdomain',
  'phone',
  'email',
  'package',
  'created_at',
  'updated_at',
  'status',
];

const filterFields = [
  { key: 'company_name', label: 'Company', placeholder: 'Studio name' },
  { key: 'subdomain', label: 'Subdomain', placeholder: 'mystudio' },
  { key: 'phone', label: 'Phone', placeholder: 'Contact number' },
  { key: 'email', label: 'Email', placeholder: 'lead@email.com' },
  {
    key: 'status',
    label: 'Status',
    type: 'select',
    options: [
      { value: 'INITIATED', label: 'Initiated' },
      { value: 'PAYMENT_PENDING', label: 'Payment Pending' },
      { value: 'FAILED', label: 'Failed' },
      { value: 'EXPIRED', label: 'Expired' },
    ],
  },
];

export default function SignupLeadsPage() {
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
      .getSignupLeadsTable(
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

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Lead Monitoring"
        title="Signup pipeline with clearer operational signals"
        description="Track incomplete signups, pending payments, and failures in a layout that is easier to scan and act on."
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
        title="Signup leads"
        subtitle="Leads that are still in the pipeline or need attention."
        columns={[
          { key: 'company_name', label: 'Company' },
          { key: 'subdomain', label: 'Subdomain' },
          { key: 'phone', label: 'Phone' },
          { key: 'email', label: 'Email' },
          {
            key: 'package',
            label: 'Package',
            render: (row) => row.package?.pckg_name || '-',
          },
          { key: 'created_at', label: 'Created' },
          {
            key: 'status',
            label: 'Status',
            render: (row) => <StatusPill value={row.status} />,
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
