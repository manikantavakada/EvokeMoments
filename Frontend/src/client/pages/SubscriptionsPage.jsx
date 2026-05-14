import { useEffect, useState } from 'react';
import DataTable from '../../admin/components/DataTable';
import PageHeader from '../../admin/components/PageHeader';
import StatusPill from '../../admin/components/StatusPill';
import { buildTablePayload, clientApi } from '../api';

const columns = ['id'];

export default function SubscriptionsPage() {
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
      .getSubscriptionsTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 0,
          orderDir: 'desc',
          columns,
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
  }, [page]);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Billing"
        title="Tenant subscriptions"
        description="See your actual subscription records, packages, renewal status, and payment history from the existing backend."
      />

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <DataTable
        title="Subscription history"
        subtitle="Live subscription records for this tenant."
        columns={[
          { key: 'id', label: 'ID' },
          {
            key: 'package.pckg_name',
            label: 'Package',
            render: (row) => row.package?.pckg_name || '-',
          },
          {
            key: 'amount',
            label: 'Amount',
            render: (row) => row.payment?.amount || '-',
          },
          {
            key: 'created_at',
            label: 'Created',
            render: (row) => row.created_at || '-',
          },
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
