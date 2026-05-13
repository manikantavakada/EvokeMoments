import { useEffect, useRef, useState } from 'react';
import { buildTablePayload, clientApi } from '../api';

/* ── helpers ── */
function fmt(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

function StatusBadge({ status }) {
  const map = { UP: ['#3b82f6', 'Upcoming'], OG: ['#f59e0b', 'Ongoing'], CP: ['#10b981', 'Completed'] };
  const [bg, label] = map[status] || ['#6b7280', status];
  return (
    <span style={{ background: bg, color: '#fff', borderRadius: 12, padding: '2px 10px', fontSize: 12, fontWeight: 600 }}>
      {label}
    </span>
  );
}

function Toggle({ checked, onChange }) {
  return (
    <label style={{ display: 'inline-flex', alignItems: 'center', cursor: 'pointer', userSelect: 'none' }}>
      <input type="checkbox" checked={checked} onChange={onChange} style={{ display: 'none' }} />
      <span style={{
        width: 40, height: 22, borderRadius: 11, background: checked ? '#c85a40' : '#d1d5db',
        position: 'relative', transition: 'background 0.2s', display: 'block',
      }}>
        <span style={{
          position: 'absolute', top: 3, left: checked ? 20 : 3,
          width: 16, height: 16, borderRadius: '50%', background: '#fff',
          transition: 'left 0.2s', boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
        }} />
      </span>
    </label>
  );
}

const PAGE_SIZE = 10;
const EMPTY_FORM = {
  evnt_id: '', evnt_name: '', evnt_status: 'UP', evnt_start: '', evnt_end: '',
  evnt_desc: '', photo_access_enabled: '0', photo_access_start: '', photo_access_end: '',
  evnt_banner: null, bannerPreview: null,
};

export default function EventsPage({ onNavigateToPhotos }) {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showSearch, setShowSearch] = useState(false);
  const [filters, setFilters] = useState({ evnt_name: '', evnt_start: '', evnt_end: '', evnt_status: '' });
  const [modal, setModal] = useState({ open: false, mode: 'add', form: EMPTY_FORM, busy: false, err: '' });
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [toast, setToast] = useState(null);

  const fileRef = useRef();

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  };

  const loadEvents = () => {
    setLoading(true);
    setError('');
    const columns = ['evnt_id', 'evnt_name', 'evnt_start', 'evnt_end', 'evnt_status'];
    clientApi.getEventsTable(
      buildTablePayload({
        start: (page - 1) * PAGE_SIZE,
        length: PAGE_SIZE,
        orderColumn: 0,
        orderDir: 'desc',
        columns,
        search: filters,
      })
    )
      .then(res => {
        setRows(res.data || []);
        setTotal(res.recordsFiltered || 0);
      })
      .catch(e => setError(e.message || 'Failed to load events'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { loadEvents(); }, [page, filters]);

  /* ── modal helpers ── */
  const openAdd = () => setModal({ open: true, mode: 'add', form: { ...EMPTY_FORM }, busy: false, err: '' });
  const openEdit = (row) => setModal({
    open: true, mode: 'edit', busy: false, err: '',
    form: {
      evnt_id: row.evnt_id, evnt_name: row.evnt_name, evnt_status: row.evnt_status,
      evnt_start: row.evnt_start ? row.evnt_start.split('T')[0] : '',
      evnt_end: row.evnt_end ? row.evnt_end.split('T')[0] : '',
      evnt_desc: row.evnt_desc || '',
      photo_access_enabled: row.photo_access_enabled ? '1' : '0',
      photo_access_start: row.photo_access_start ? row.photo_access_start.split('T')[0] : '',
      photo_access_end: row.photo_access_end ? row.photo_access_end.split('T')[0] : '',
      evnt_banner: null,
      bannerPreview: row.evnt_banner || null,
    },
  });
  const closeModal = () => setModal(m => ({ ...m, open: false }));
  const setField = (k, v) => setModal(m => ({ ...m, form: { ...m.form, [k]: v } }));

  const submitModal = async () => {
    const { form, mode } = modal;
    if (!form.evnt_name.trim()) { setModal(m => ({ ...m, err: 'Event name is required' })); return; }
    if (!form.evnt_start) { setModal(m => ({ ...m, err: 'Start date is required' })); return; }
    if (!form.evnt_end) { setModal(m => ({ ...m, err: 'End date is required' })); return; }

    const fd = new FormData();
    fd.append('evnt_name', form.evnt_name.trim());
    fd.append('evnt_status', form.evnt_status);
    fd.append('evnt_start', form.evnt_start);
    fd.append('evnt_end', form.evnt_end);
    fd.append('evnt_desc', form.evnt_desc || '');
    if (form.evnt_banner) fd.append('evnt_banner', form.evnt_banner);

    if (mode === 'edit') {
      fd.append('evnt_id', form.evnt_id);
      fd.append('photo_access_enabled', form.photo_access_enabled);
      if (form.photo_access_start) fd.append('photo_access_start', form.photo_access_start);
      if (form.photo_access_end) fd.append('photo_access_end', form.photo_access_end);
    }

    setModal(m => ({ ...m, busy: true, err: '' }));
    try {
      const res = await (mode === 'add' ? clientApi.addEvent(fd) : clientApi.updateEvent(fd));
      if (res.status === 'success') {
        closeModal();
        showToast(res.message || 'Saved');
        loadEvents();
      } else {
        setModal(m => ({ ...m, busy: false, err: res.message || 'Failed' }));
      }
    } catch (e) {
      setModal(m => ({ ...m, busy: false, err: e.message || 'Error' }));
    }
  };

  /* ── photo access toggle ── */
  const toggleAccess = async (row) => {
    const fd = new FormData();
    fd.append('evnt_id', row.evnt_id);
    fd.append('photo_access_enabled', row.photo_access_enabled ? '0' : '1');
    try {
      const res = await clientApi.updateEvent(fd);
      if (res.status === 'success') {
        setRows(r => r.map(x => x.evnt_id === row.evnt_id ? { ...x, photo_access_enabled: !x.photo_access_enabled } : x));
      } else showToast(res.message || 'Failed', 'error');
    } catch (e) { showToast(e.message || 'Error', 'error'); }
  };

  /* ── delete ── */
  const confirmDelete = async () => {
    try {
      const res = await clientApi.deleteEvent(deleteConfirm.evnt_id);
      if (res.status === 'success') { showToast('Event deleted'); loadEvents(); }
      else showToast(res.message || 'Failed', 'error');
    } catch (e) { showToast(e.message || 'Error', 'error'); }
    setDeleteConfirm(null);
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div style={{ padding: '0 0 32px' }}>
      {/* ── Toast ── */}
      {toast && (
        <div style={{
          position: 'fixed', top: 20, right: 24, zIndex: 9999,
          background: toast.type === 'error' ? '#ef4444' : '#10b981',
          color: '#fff', padding: '12px 20px', borderRadius: 10,
          fontWeight: 600, fontSize: 14, boxShadow: '0 4px 20px rgba(0,0,0,0.2)',
          animation: 'fadeIn 0.3s ease',
        }}>
          {toast.msg}
        </div>
      )}

      {/* ── Page Header ── */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700, color: '#111', margin: 0 }}>Events</h2>
        <div style={{ display: 'flex', gap: 8 }}>
          <button onClick={() => setShowSearch(s => !s)} style={btnStyle('#f3f4f6', '#374151')}>🔍 Search</button>
          <button onClick={openAdd} style={btnStyle('#c85a40', '#fff')}>+ Add Event</button>
          <button onClick={() => clientApi.downloadEventsExcel(filters)} style={btnStyle('#1f2937', '#fff')}>↓ Excel</button>
        </div>
      </div>

      {/* ── Search Bar ── */}
      {showSearch && (
        <div style={{ background: '#f9fafb', border: '1px solid #e5e7eb', borderRadius: 10, padding: 16, marginBottom: 16, display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <input placeholder="Event Name" value={filters.evnt_name} onChange={e => setFilters(f => ({ ...f, evnt_name: e.target.value }))} style={inputStyle} />
          <input type="date" value={filters.evnt_start} onChange={e => setFilters(f => ({ ...f, evnt_start: e.target.value }))} style={inputStyle} />
          <input type="date" value={filters.evnt_end} onChange={e => setFilters(f => ({ ...f, evnt_end: e.target.value }))} style={inputStyle} />
          <select value={filters.evnt_status} onChange={e => setFilters(f => ({ ...f, evnt_status: e.target.value }))} style={inputStyle}>
            <option value="">All Status</option>
            <option value="UP">Upcoming</option>
            <option value="OG">Ongoing</option>
            <option value="CP">Completed</option>
          </select>
          <button onClick={() => { setPage(1); loadEvents(); }} style={btnStyle('#c85a40', '#fff')}>Search</button>
          <button onClick={() => { setFilters({ evnt_name: '', evnt_start: '', evnt_end: '', evnt_status: '' }); setPage(1); }} style={btnStyle('#6b7280', '#fff')}>Clear</button>
        </div>
      )}

      {error && <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '10px 14px', borderRadius: 8, marginBottom: 12 }}>{error}</div>}

      {/* ── Table ── */}
      <div style={{ background: '#fff', border: '1px solid #e5e7eb', borderRadius: 12, overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 14 }}>
          <thead>
            <tr style={{ background: '#c85a40', color: '#fff' }}>
              {['S.No', 'Event Name', 'Start Date', 'End Date', 'Status', 'Photos', 'Photo Access', 'Actions'].map(h => (
                <th key={h} style={{ padding: '12px 14px', textAlign: 'left', fontWeight: 600, whiteSpace: 'nowrap' }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={8} style={{ textAlign: 'center', padding: 40, color: '#9ca3af' }}>Loading…</td></tr>
            ) : rows.length === 0 ? (
              <tr><td colSpan={8} style={{ textAlign: 'center', padding: 40, color: '#9ca3af' }}>No events found.</td></tr>
            ) : rows.map((row, i) => (
              <tr key={row.evnt_id} style={{ background: i % 2 === 0 ? '#fff' : '#fafafa', borderBottom: '1px solid #f3f4f6' }}>
                <td style={tdStyle}>{(page - 1) * PAGE_SIZE + i + 1}</td>
                <td style={{ ...tdStyle, fontWeight: 600, color: '#111' }}>{row.evnt_name}</td>
                <td style={tdStyle}>{fmt(row.evnt_start)}</td>
                <td style={tdStyle}>{fmt(row.evnt_end)}</td>
                <td style={tdStyle}><StatusBadge status={row.evnt_status} /></td>
                <td style={tdStyle}>
                  {row.photo_count != null ? (
                    <button onClick={() => onNavigateToPhotos && onNavigateToPhotos(row)}
                      style={{ background: 'none', border: 'none', color: '#c85a40', fontWeight: 600, cursor: 'pointer', fontSize: 14 }}>
                      📷 {row.photo_count}
                    </button>
                  ) : '—'}
                </td>
                <td style={tdStyle}><Toggle checked={!!row.photo_access_enabled} onChange={() => toggleAccess(row)} /></td>
                <td style={{ ...tdStyle, whiteSpace: 'nowrap' }}>
                  <button onClick={() => onNavigateToPhotos && onNavigateToPhotos(row)} title="View Photos" style={iconBtn}>📷</button>
                  <button onClick={() => openEdit(row)} title="Edit" style={iconBtn}>✏️</button>
                  <button onClick={() => setDeleteConfirm(row)} title="Delete" style={{ ...iconBtn, color: '#ef4444' }}>🗑</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ── Pagination ── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
        <span style={{ color: '#6b7280', fontSize: 13 }}>Showing {rows.length} of {total}</span>
        <div style={{ display: 'flex', gap: 6 }}>
          <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} style={pgBtn(page === 1)}>Prev</button>
          {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
            const p = Math.max(1, Math.min(page - 2, totalPages - 4)) + i;
            return (
              <button key={p} onClick={() => setPage(p)} style={pgBtn(false, page === p)}>{p}</button>
            );
          })}
          <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} style={pgBtn(page === totalPages)}>Next</button>
        </div>
      </div>

      {/* ── Add/Edit Modal ── */}
      {modal.open && (
        <div style={overlayStyle} onClick={e => { if (e.target === e.currentTarget) closeModal(); }}>
          <div style={{ background: '#fff', borderRadius: 14, width: '96%', maxWidth: 700, maxHeight: '92vh', overflow: 'auto', padding: 28, position: 'relative', boxShadow: '0 20px 60px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h3 style={{ margin: 0, fontSize: 18, fontWeight: 700 }}>{modal.mode === 'add' ? 'Add Event' : 'Edit Event'}</h3>
              <button onClick={closeModal} style={{ background: 'none', border: 'none', fontSize: 22, cursor: 'pointer', color: '#6b7280' }}>×</button>
            </div>

            {modal.err && <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '8px 12px', borderRadius: 8, marginBottom: 14, fontSize: 13 }}>{modal.err}</div>}

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <div style={fGroup}>
                <label style={labelStyle}>Event Name *</label>
                <input value={modal.form.evnt_name} onChange={e => setField('evnt_name', e.target.value)} style={inputStyle} placeholder="Event name" maxLength={255} />
              </div>
              <div style={fGroup}>
                <label style={labelStyle}>Status</label>
                <select value={modal.form.evnt_status} onChange={e => setField('evnt_status', e.target.value)} style={inputStyle}>
                  <option value="UP">Upcoming</option>
                  <option value="OG">Ongoing</option>
                  <option value="CP">Completed</option>
                </select>
              </div>
              <div style={fGroup}>
                <label style={labelStyle}>Start Date *</label>
                <input type="date" value={modal.form.evnt_start} onChange={e => setField('evnt_start', e.target.value)} style={inputStyle} />
              </div>
              <div style={fGroup}>
                <label style={labelStyle}>End Date *</label>
                <input type="date" value={modal.form.evnt_end} onChange={e => setField('evnt_end', e.target.value)} style={inputStyle} />
              </div>
              <div style={{ ...fGroup, gridColumn: '1 / -1' }}>
                <label style={labelStyle}>Description</label>
                <textarea value={modal.form.evnt_desc} onChange={e => setField('evnt_desc', e.target.value)} style={{ ...inputStyle, height: 70, resize: 'vertical' }} maxLength={500} placeholder="Event description (max 500 chars)" />
                <small style={{ color: '#9ca3af' }}>{(modal.form.evnt_desc || '').length}/500</small>
              </div>

              {/* Banner */}
              <div style={{ ...fGroup, gridColumn: '1 / -1' }}>
                <label style={labelStyle}>Banner Image</label>
                <input ref={fileRef} type="file" accept="image/*" onChange={e => {
                  const f = e.target.files[0]; if (!f) return;
                  if (f.size > 5 * 1024 * 1024) { alert('Max 5MB'); return; }
                  setField('evnt_banner', f);
                  const reader = new FileReader();
                  reader.onload = ev => setField('bannerPreview', ev.target.result);
                  reader.readAsDataURL(f);
                }} style={{ fontSize: 13 }} />
                <small style={{ color: '#9ca3af', display: 'block', marginTop: 4 }}>Max 5MB • 1920×1080px recommended</small>
                {modal.form.bannerPreview && (
                  <div style={{ marginTop: 8 }}>
                    <img src={modal.form.bannerPreview} alt="preview" style={{ maxWidth: 220, maxHeight: 100, borderRadius: 6, objectFit: 'cover' }} />
                    <button onClick={() => { setField('bannerPreview', null); setField('evnt_banner', null); if (fileRef.current) fileRef.current.value = ''; }}
                      style={{ marginLeft: 8, background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', fontSize: 12 }}>Remove</button>
                  </div>
                )}
              </div>

              {/* Photo Access – only on edit */}
              {modal.mode === 'edit' && (
                <div style={{ ...fGroup, gridColumn: '1 / -1', borderTop: '1px solid #e5e7eb', paddingTop: 14, marginTop: 4 }}>
                  <h4 style={{ margin: '0 0 12px', fontSize: 14, fontWeight: 700, color: '#374151' }}>Photo Access Settings</h4>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12 }}>
                    <div style={fGroup}>
                      <label style={labelStyle}>Enable Access</label>
                      <select value={modal.form.photo_access_enabled} onChange={e => setField('photo_access_enabled', e.target.value)} style={inputStyle}>
                        <option value="0">Disabled</option>
                        <option value="1">Enabled</option>
                      </select>
                    </div>
                    <div style={fGroup}>
                      <label style={labelStyle}>Access Start</label>
                      <input type="date" value={modal.form.photo_access_start} onChange={e => setField('photo_access_start', e.target.value)} style={inputStyle} />
                    </div>
                    <div style={fGroup}>
                      <label style={labelStyle}>Access End</label>
                      <input type="date" value={modal.form.photo_access_end} onChange={e => setField('photo_access_end', e.target.value)} style={inputStyle} />
                    </div>
                  </div>
                </div>
              )}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 20 }}>
              <button onClick={closeModal} style={btnStyle('#f3f4f6', '#374151')}>Cancel</button>
              <button onClick={submitModal} disabled={modal.busy} style={btnStyle('#c85a40', '#fff')}>
                {modal.busy ? 'Saving…' : 'Save Event'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Delete Confirm ── */}
      {deleteConfirm && (
        <div style={overlayStyle}>
          <div style={{ background: '#fff', borderRadius: 12, padding: 28, maxWidth: 400, width: '90%', textAlign: 'center', boxShadow: '0 10px 40px rgba(0,0,0,0.15)' }}>
            <div style={{ fontSize: 40, marginBottom: 12 }}>🗑</div>
            <h3 style={{ margin: '0 0 8px' }}>Delete Event?</h3>
            <p style={{ color: '#6b7280', margin: '0 0 20px' }}>"{deleteConfirm.evnt_name}" will be permanently deleted.</p>
            <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
              <button onClick={() => setDeleteConfirm(null)} style={btnStyle('#f3f4f6', '#374151')}>Cancel</button>
              <button onClick={confirmDelete} style={btnStyle('#ef4444', '#fff')}>Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/* ── micro styles ── */
const tdStyle = { padding: '11px 14px', color: '#374151' };
const iconBtn = { background: 'none', border: 'none', cursor: 'pointer', fontSize: 16, padding: '2px 5px' };
const inputStyle = { border: '1px solid #d1d5db', borderRadius: 7, padding: '8px 10px', fontSize: 13, width: '100%', outline: 'none', background: '#fff', boxSizing: 'border-box' };
const labelStyle = { fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 4, display: 'block' };
const fGroup = { display: 'flex', flexDirection: 'column' };
const overlayStyle = { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center' };
function btnStyle(bg, color) {
  return { background: bg, color, border: 'none', borderRadius: 8, padding: '8px 16px', fontWeight: 600, fontSize: 13, cursor: 'pointer', whiteSpace: 'nowrap' };
}
function pgBtn(disabled, active = false) {
  return { padding: '5px 11px', border: '1px solid #e5e7eb', borderRadius: 6, fontSize: 13, cursor: disabled ? 'not-allowed' : 'pointer', background: active ? '#c85a40' : '#fff', color: active ? '#fff' : disabled ? '#9ca3af' : '#374151', fontWeight: active ? 700 : 400 };
}
