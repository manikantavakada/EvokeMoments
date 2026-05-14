export default function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="page-head admin-reveal">
      <div>
        <div className="page-eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions ? <div className="page-actions">{actions}</div> : null}
    </div>
  );
}
