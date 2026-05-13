import { useEffect, useRef, useState } from 'react';
import { clientApi } from '../api';

/* ── Storage Usage Bar ── */
function StorageBar({ label, used, max, pct, warning, critical }) {
  const color = critical ? '#ef4444' : warning ? '#f59e0b' : '#10b981';
  return (
    <div style={{ flex: 1 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 4 }}>
        <span style={{ fontWeight: 600, color: '#374151' }}>{label}</span>
        <span style={{ color: '#6b7280' }}>{used} / {max || '∞'}</span>
      </div>
      <div style={{ height: 8, background: '#e5e7eb', borderRadius: 4 }}>
        <div style={{ height: '100%', width: `${Math.min(pct || 0, 100)}%`, background: color, borderRadius: 4, transition: 'width 0.5s' }} />
      </div>
    </div>
  );
}

/* ── Photo Card ── */
function PhotoCard({ photo, selected, onToggle, onDelete, baseUrl }) {
  const src = photo.photo_path ? (photo.photo_path.startsWith('http') ? photo.photo_path : `${baseUrl || ''}${photo.photo_path}`) : '';
  const [imgErr, setImgErr] = useState(false);

  return (
    <div
      onClick={() => onToggle(photo.photo_id)}
      style={{
        position: 'relative', borderRadius: 8, overflow: 'hidden',
        border: selected ? '3px solid #c85a40' : '2px solid transparent',
        cursor: 'pointer', aspectRatio: '1', background: '#f3f4f6',
        boxShadow: selected ? '0 0 0 2px #c85a40' : 'none',
        transition: 'box-shadow 0.15s',
      }}>
      {imgErr ? (
        <div style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#9ca3af', fontSize: 32 }}>📷</div>
      ) : (
        <img src={src} alt="" onError={() => setImgErr(true)}
          style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
      )}
      {selected && (
        <div style={{ position: 'absolute', top: 5, right: 5, width: 22, height: 22, borderRadius: '50%', background: '#c85a40', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 700 }}>✓</div>
      )}
      <button
        onClick={e => { e.stopPropagation(); onDelete(photo.photo_id); }}
        style={{ position: 'absolute', bottom: 4, right: 4, background: 'rgba(239,68,68,0.9)', border: 'none', borderRadius: 5, color: '#fff', cursor: 'pointer', fontSize: 11, padding: '2px 6px' }}
        title="Delete">🗑</button>
    </div>
  );
}

const PAGE_SIZE = 30;

export default function PhotosPage({ event, onBack }) {
  const [tab, setTab] = useState('event'); // 'event' | 'common'
  const [categories, setCategories] = useState([]);
  const [photosByCategory, setPhotosByCategory] = useState({});
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState(new Set());
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [storage, setStorage] = useState(null);
  const [toast, setToast] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null); // null | 'selected' | photoId
  const fileRef = useRef();

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  };

  const evntId = event?.evnt_id;

  /* ── Load storage ── */
  useEffect(() => {
    clientApi.getStorageUsage().then(res => {
      if (res.status === 'success') setStorage(res);
    }).catch(() => {});
  }, []);

  /* ── Load categories + photos ── */
  const loadPhotos = async () => {
    if (!evntId) return;
    setLoading(true);
    try {
      const isCommon = tab === 'common';
      const res = await clientApi.listEventPhotos({
        evntId,
        commonOnly: isCommon,
        page: 1,
        pageSize: PAGE_SIZE,
      });
      const photos = res.data || [];

      // Group by category
      const grouped = {};
      photos.forEach(p => {
        const cat = p.category_name || 'Uncategorized';
        if (!grouped[cat]) grouped[cat] = [];
        grouped[cat].push(p);
      });
      setPhotosByCategory(grouped);
    } catch (e) {
      showToast(e.message || 'Failed to load photos', 'error');
    }
    setLoading(false);
  };

  useEffect(() => { loadPhotos(); }, [evntId, tab]);

  /* ── Toggle select ── */
  const toggleSelect = (id) => {
    setSelected(s => {
      const n = new Set(s);
      n.has(id) ? n.delete(id) : n.add(id);
      return n;
    });
  };

  const selectAll = () => {
    const allIds = Object.values(photosByCategory).flat().map(p => p.photo_id);
    setSelected(new Set(allIds));
  };

  const clearSelection = () => setSelected(new Set());

  /* ── Upload ── */
  const handleUpload = async (files) => {
    if (!files || !files.length) return;
    const imageFiles = Array.from(files).filter(f => f.type.startsWith('image/'));
    if (!imageFiles.length) { showToast('Only image files allowed', 'error'); return; }

    setUploading(true);
    setUploadProgress(0);

    let uploaded = 0;
    const batchSize = 5;
    const total = imageFiles.length;

    for (let i = 0; i < total; i += batchSize) {
      const batch = imageFiles.slice(i, i + batchSize);
      const fd = new FormData();
      fd.append('evnt_id', evntId);
      fd.append('is_common', tab === 'common' ? '1' : '0');
      batch.forEach(f => fd.append('photos', f));

      try {
        await clientApi.uploadEventPhotos(fd);
        uploaded += batch.length;
        setUploadProgress(Math.round((uploaded / total) * 100));
      } catch (e) {
        showToast(`Upload error: ${e.message}`, 'error');
        break;
      }
    }

    setUploading(false);
    if (fileRef.current) fileRef.current.value = '';
    showToast(`Uploaded ${uploaded} photo${uploaded !== 1 ? 's' : ''}`);
    loadPhotos();
    clientApi.getStorageUsage().then(res => { if (res.status === 'success') setStorage(res); }).catch(() => {});
  };

  /* ── Delete ── */
  const handleDeleteSelected = async () => {
    if (!selected.size) return;
    try {
      const res = await clientApi.deletePhotos({ photo_ids: Array.from(selected) });
      if (res.status === 'success') {
        showToast(`Deleted ${selected.size} photo${selected.size !== 1 ? 's' : ''}`);
        setSelected(new Set());
        loadPhotos();
      } else showToast(res.message || 'Delete failed', 'error');
    } catch (e) { showToast(e.message || 'Delete failed', 'error'); }
    setDeleteConfirm(null);
  };

  const handleDeleteOne = async (photoId) => {
    try {
      const res = await clientApi.deletePhotos({ photo_ids: [photoId] });
      if (res.status === 'success') { showToast('Photo deleted'); loadPhotos(); }
      else showToast(res.message || 'Delete failed', 'error');
    } catch (e) { showToast(e.message || 'Delete failed', 'error'); }
    setDeleteConfirm(null);
  };

  const totalPhotos = Object.values(photosByCategory).reduce((a, b) => a + b.length, 0);

  return (
    <div style={{ padding: '0 0 32px' }}>
      {/* Toast */}
      {toast && (
        <div style={{ position: 'fixed', top: 20, right: 24, zIndex: 9999, background: toast.type === 'error' ? '#ef4444' : '#10b981', color: '#fff', padding: '12px 20px', borderRadius: 10, fontWeight: 600, fontSize: 14, boxShadow: '0 4px 20px rgba(0,0,0,0.2)' }}>
          {toast.msg}
        </div>
      )}

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16, flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <button onClick={onBack} style={{ background: '#f3f4f6', border: 'none', borderRadius: 8, padding: '7px 14px', cursor: 'pointer', fontWeight: 600, fontSize: 13 }}>← Back</button>
          <div>
            <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700 }}>Photos</h2>
            {event && <div style={{ fontSize: 12, color: '#9ca3af' }}>Photos › {event.evnt_name}</div>}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {selected.size > 0 && (
            <>
              <button onClick={() => setDeleteConfirm('selected')} style={{ background: '#ef4444', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 14px', fontWeight: 600, fontSize: 13, cursor: 'pointer' }}>
                🗑 Delete {selected.size} Selected
              </button>
              <button onClick={clearSelection} style={{ background: '#f3f4f6', border: 'none', borderRadius: 8, padding: '8px 14px', fontWeight: 600, fontSize: 13, cursor: 'pointer' }}>✕ Clear</button>
            </>
          )}
          {selected.size === 0 && totalPhotos > 0 && (
            <button onClick={selectAll} style={{ background: '#f3f4f6', border: 'none', borderRadius: 8, padding: '8px 14px', fontWeight: 600, fontSize: 13, cursor: 'pointer' }}>Select All</button>
          )}
          <label style={{ background: '#c85a40', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 14px', fontWeight: 600, fontSize: 13, cursor: 'pointer' }}>
            + Upload
            <input ref={fileRef} type="file" accept="image/*" multiple style={{ display: 'none' }}
              onChange={e => handleUpload(e.target.files)} />
          </label>
          <button onClick={loadPhotos} style={{ background: '#1f2937', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 14px', fontWeight: 600, fontSize: 13, cursor: 'pointer' }}>↻ Refresh</button>
        </div>
      </div>

      {/* Storage Usage */}
      {storage && (storage.max_storage_gb || storage.max_photos) && (
        <div style={{ background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10, padding: '14px 18px', marginBottom: 16, display: 'flex', gap: 24, flexWrap: 'wrap' }}>
          {storage.max_storage_gb && (
            <StorageBar label="Storage" used={`${parseFloat(storage.used_storage_gb || 0).toFixed(2)}GB`} max={`${storage.max_storage_gb}GB`} pct={storage.storage_percentage} warning={storage.is_storage_warning} critical={storage.is_storage_full} />
          )}
          {storage.max_photos && (
            <StorageBar label="Photos" used={storage.used_photos || 0} max={storage.max_photos} pct={storage.photo_percentage} warning={storage.is_photo_warning} critical={storage.is_photo_limit_reached} />
          )}
        </div>
      )}

      {/* Upload progress */}
      {uploading && (
        <div style={{ background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10, padding: '14px 18px', marginBottom: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13 }}>
            <span>Uploading…</span><span>{uploadProgress}%</span>
          </div>
          <div style={{ height: 8, background: '#e5e7eb', borderRadius: 4 }}>
            <div style={{ height: '100%', width: `${uploadProgress}%`, background: '#c85a40', borderRadius: 4, transition: 'width 0.3s' }} />
          </div>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 2, marginBottom: 16 }}>
        {[['event', 'Event Photos'], ['common', 'Common Photos']].map(([key, label]) => (
          <button key={key} onClick={() => { setTab(key); setSelected(new Set()); }}
            style={{ padding: '9px 20px', border: 'none', borderRadius: '8px 8px 0 0', fontWeight: 600, fontSize: 13, cursor: 'pointer', background: tab === key ? '#c85a40' : '#f3f4f6', color: tab === key ? '#fff' : '#374151' }}>
            {label}
          </button>
        ))}
      </div>

      {/* Photos Grid */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#9ca3af' }}>Loading photos…</div>
      ) : totalPhotos === 0 ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#9ca3af', background: '#fafafa', borderRadius: 12 }}>No photos found. Upload some above.</div>
      ) : (
        Object.entries(photosByCategory).map(([cat, photos]) => (
          <div key={cat} style={{ marginBottom: 28 }}>
            <div style={{ fontWeight: 700, fontSize: 13, color: '#6b7280', letterSpacing: 1, textTransform: 'uppercase', marginBottom: 12, paddingBottom: 6, borderBottom: '1px solid #e5e7eb' }}>
              {cat} ({photos.length})
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: 8 }}>
              {photos.map(photo => (
                <PhotoCard key={photo.photo_id} photo={photo} selected={selected.has(photo.photo_id)}
                  onToggle={toggleSelect}
                  onDelete={id => setDeleteConfirm({ type: 'one', id })} />
              ))}
            </div>
          </div>
        ))
      )}

      {/* Delete confirmation */}
      {deleteConfirm && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ background: '#fff', borderRadius: 12, padding: 28, maxWidth: 380, width: '90%', textAlign: 'center' }}>
            <div style={{ fontSize: 40, marginBottom: 12 }}>🗑</div>
            <h3 style={{ margin: '0 0 8px' }}>Delete Photos?</h3>
            <p style={{ color: '#6b7280', margin: '0 0 20px' }}>
              {deleteConfirm === 'selected' ? `Delete ${selected.size} selected photo${selected.size !== 1 ? 's' : ''}?` : 'Delete this photo?'}
            </p>
            <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
              <button onClick={() => setDeleteConfirm(null)} style={{ background: '#f3f4f6', border: 'none', borderRadius: 8, padding: '8px 16px', fontWeight: 600, cursor: 'pointer' }}>Cancel</button>
              <button onClick={() => {
                if (deleteConfirm === 'selected') handleDeleteSelected();
                else handleDeleteOne(deleteConfirm.id);
              }} style={{ background: '#ef4444', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 16px', fontWeight: 600, cursor: 'pointer' }}>Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
