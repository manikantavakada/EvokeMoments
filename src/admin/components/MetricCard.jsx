export default function MetricCard({ eyebrow, value, label, detail }) {
  return (
    <article className="metric-shell admin-reveal">
      <div className="metric-core">
        <div className="metric-eyebrow">{eyebrow}</div>
        <div className="metric-value">{value}</div>
        <h3>{label}</h3>
        <p>{detail}</p>
      </div>
    </article>
  );
}
