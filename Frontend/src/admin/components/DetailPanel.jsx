import StatusPill from './StatusPill';

export default function DetailPanel({
  title,
  subtitle,
  open,
  onClose,
  children,
}) {
  if (!open) {
    return null;
  }

  return (
    <div className="detail-overlay" onClick={onClose}>
      <aside className="detail-panel" onClick={(event) => event.stopPropagation()}>
        <div className="detail-header">
          <div>
            <div className="page-eyebrow">Focused View</div>
            <h2>{title}</h2>
            <p>{subtitle}</p>
          </div>
          <button type="button" className="ghost-button" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="detail-body">{children}</div>
      </aside>
    </div>
  );
}

export function DetailList({ items }) {
  return (
    <div className="detail-grid">
      {items.map((item) => (
        <div key={item.label} className="detail-card">
          <span>{item.label}</span>
          {item.status ? (
            <StatusPill value={item.value} />
          ) : (
            <strong>{item.value || '-'}</strong>
          )}
        </div>
      ))}
    </div>
  );
}
