import { useEffect, useState } from 'react';
import DataTable from '../../admin/components/DataTable';
import FilterBar from '../../admin/components/FilterBar';
import PageHeader from '../../admin/components/PageHeader';
import { buildTablePayload, clientApi } from '../api';

const columns = ['pcat_id', 'pcat_name', 'pcat_created_at'];

const filterFields = [
  { key: 'pcat_name', label: 'Category name', placeholder: 'Search by category name' },
];

export default function MasterEntryPage() {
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
      .getPhotoCategoriesTable(
        buildTablePayload({
          start: (page - 1) * 10,
          length: 10,
          orderColumn: 2,
          orderDir: 'desc',
          columns,
          search: {
            pcat_name: filters.pcat_name,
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
          error: error.message || 'Unable to load master entries.',
        });
      });

    return () => {
      active = false;
    };
  }, [filters, page]);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Shared Masters"
        title="Master Entry"
        description="React view of backend photo category masters used across tenant photo workflows."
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
        title="Photo categories"
        subtitle="Live category master data from the backend."
        columns={[
          { key: 'pcat_id', label: 'ID' },
          { key: 'pcat_name', label: 'Category Name' },
          { key: 'pcat_lupdated', label: 'Last Updated By' },
          { key: 'pcat_created_at', label: 'Created At' },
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
