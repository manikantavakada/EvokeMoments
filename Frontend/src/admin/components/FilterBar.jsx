export default function FilterBar({ fields, values, onChange, onReset }) {
  return (
    <section className="filter-shell admin-reveal">
      <div className="filter-core">
        <div className="filter-grid">
          {fields.map((field) => (
            <label key={field.key} className="filter-field">
              <span>{field.label}</span>
              {field.type === 'select' ? (
                <select
                  value={values[field.key] || ''}
                  onChange={(event) => onChange(field.key, event.target.value)}
                >
                  <option value="">All</option>
                  {field.options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type={field.type || 'text'}
                  value={values[field.key] || ''}
                  placeholder={field.placeholder}
                  onChange={(event) => onChange(field.key, event.target.value)}
                />
              )}
            </label>
          ))}
        </div>
        <div className="filter-actions">
          <button type="button" className="ghost-button" onClick={onReset}>
            Clear Filters
          </button>
        </div>
      </div>
    </section>
  );
}
