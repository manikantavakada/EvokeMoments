import StatusPill from './StatusPill';

function renderCell(row, column) {
  if (column.render) {
    return column.render(row);
  }

  if (column.type === 'status') {
    return <StatusPill value={row[column.key]} />;
  }

  const value = column.key
    .split('.')
    .reduce((acc, part) => (acc ? acc[part] : undefined), row);

  return value ?? '-';
}

export default function DataTable({
  title,
  subtitle,
  columns,
  rows,
  loading,
  pagination,
  onPageChange,
  emptyText = 'No records found.',
}) {
  return (
    <section className="table-shell admin-reveal">
      <div className="table-core">
        <div className="table-topline">
          <div>
            <h2>{title}</h2>
            <p>{subtitle}</p>
          </div>
          {pagination ? (
            <div className="table-pager">
              <button
                type="button"
                className="ghost-button"
                disabled={pagination.page === 1 || loading}
                onClick={() => onPageChange(pagination.page - 1)}
              >
                Previous
              </button>
              <span>
                Page {pagination.page} of {pagination.totalPages}
              </span>
              <button
                type="button"
                className="primary-button subtle"
                disabled={
                  pagination.page >= pagination.totalPages || loading
                }
                onClick={() => onPageChange(pagination.page + 1)}
              >
                Next
              </button>
            </div>
          ) : null}
        </div>

        <div className="table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column.key}>{column.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={columns.length}>
                    <div className="table-state">Loading data...</div>
                  </td>
                </tr>
              ) : rows.length ? (
                rows.map((row, index) => (
                  <tr
                    key={
                      row.id ||
                      row.evnt_id ||
                      row.photo_id ||
                      row.pcat_id ||
                      row.notif_id ||
                      row.pckg_id ||
                      row.created_at ||
                      index
                    }
                  >
                    {columns.map((column) => (
                      <td key={column.key}>{renderCell(row, column)}</td>
                    ))}
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={columns.length}>
                    <div className="table-state">{emptyText}</div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
