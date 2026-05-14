import { STATUS_COLORS } from '../adminData';

export default function StatusPill({ value }) {
  const tone = STATUS_COLORS[value] || 'default';

  return (
    <span className={`status-pill status-pill-${tone}`}>
      {String(value || 'Unknown').replaceAll('_', ' ')}
    </span>
  );
}
