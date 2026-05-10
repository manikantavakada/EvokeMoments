import React, { useState, useEffect, useRef } from 'react';

/* ── Sample photo URLs (wedding / event shots) ── */
const PHOTOS = [
  'https://lh3.googleusercontent.com/aida-public/AB6AXuA_Qp8_5_cvlDMb1DAnRkXAUPrG5vdw8FmWTlFKEwe17z6ZUaC2XMfJz_TXrACN0jGFQRtcwNOVXu4PW0eq5HhvJq14OFnzAwU5V7b82MgO0u-0ByISx0foMXv4XZJgbkicZ69hfrUw2eBRpHNw4fw8XoKjnKbnyUzx_CiwAc2vSX3F2QXyzWK9wOuwZNNgxYdESFi6lo1v6-7duZ_Y-ipqTosJ7Azm4xjNayLb1uzETXuVbdWtqaK7xSIft21b-R8sNkgwbPEB9fo',
  'https://lh3.googleusercontent.com/aida-public/AB6AXuBdBcLUKjrTKdMBKKifwRN1VkmeQmfbBHR7JZmAaGex7I6ZH0dLv79jJCewebqxhT8dY-suBAhbk34_fKVHBUV5NzxOcM8_Sfz83a_6771kTDlRpY-pnGSOFpFZzhe3pqnEqogHuePJKeeu3XOXU67Lii18hHZrLzlUKz6vs7psEi6zfWYc0XRB4K-1VVzdy7FF8TUlPWDbJ6WQ9ow540yv065eaHc0gamitvWxxpNZKMRgz7JV-jTLmXK2viR4ZjUiTdEWTzfdWCM',
  'https://lh3.googleusercontent.com/aida-public/AB6AXuABml3Ma22NrmsmpVkqud1xoEgXRCmAT6rrwlQmBUxWsxSzT435pHld7m1tSzyVQFtrzTuX40T_YiCJcbeX_Xluznj0z1VfPEARwSpQYv7eBFU2CKzduuUipG1-rlxallT-F8i7YncjNO7cwavb-EbhoBbdviSj7U8bba4gNyNJ0XNIRbm79D-gPYndb-BfBg6M6ePRnlU-3-Gs-qQXTHewnBzd_-famH6XO66z8FUGjmf1y5Z6fnbFeGk5gUeN5xA2xgATMeAtZ5I',
];

/* ── Viz 0: Photo grid upload with progress ── */
const Viz0 = () => (
  <div style={{ width: 340 }}>
    <div style={{ border: '2px solid #111', background: '#fff', overflow: 'hidden' }}>
      {/* Header bar */}
      <div style={{ padding: '16px 20px', borderBottom: '1px solid #EBEBEB', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 13, fontWeight: 600, letterSpacing: '.1em', color: '#111' }}>
          GALLERY UPLOAD
        </div>
        <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', color: '#C85A40' }}>
          Processing…
        </div>
      </div>

      {/* Overall progress bar */}
      <div style={{ padding: '10px 20px', borderBottom: '1px solid #EBEBEB', background: '#F9F9F9' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 9, fontWeight: 700, letterSpacing: '.08em', color: '#888', marginBottom: 6 }}>
          <span>2,847 photos uploading</span><span>91%</span>
        </div>
        <div style={{ height: 3, background: '#E2E2E2', borderRadius: 2 }}>
          <div style={{ height: '100%', width: '91%', background: '#C85A40', borderRadius: 2 }} />
        </div>
      </div>

      {/* Photo grid — 3×3 */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 2, padding: 2 }}>
        {[...PHOTOS, ...PHOTOS, ...PHOTOS].map((src, i) => (
          <div key={i} style={{ position: 'relative', aspectRatio: 1, overflow: 'hidden' }}>
            <img
              src={src}
              alt=""
              style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block', filter: i >= 6 ? 'brightness(0.5)' : 'none', transition: 'filter .3s' }}
            />
            {/* Overlay for "uploading" photos */}
            {i >= 6 && (
              <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <div style={{ width: 18, height: 18, border: '2px solid #C85A40', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
              </div>
            )}
            {/* Checkmark for done photos */}
            {i < 6 && (
              <div style={{ position: 'absolute', top: 4, right: 4, width: 16, height: 16, background: '#C85A40', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <svg width="8" height="8" viewBox="0 0 8 8"><polyline points="1,4 3,6 7,2" stroke="#fff" strokeWidth="1.5" fill="none" strokeLinecap="round"/></svg>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Stats footer */}
      <div style={{ padding: '14px 20px', borderTop: '1px solid #EBEBEB', display: 'flex', gap: 28, background: '#F9F9F9' }}>
        <div>
          <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 28, fontWeight: 600, color: '#111', lineHeight: 1 }}>2,847</div>
          <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: '#888', marginTop: 3 }}>Photos</div>
        </div>
        <div>
          <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 28, fontWeight: 600, color: '#C85A40', lineHeight: 1 }}>91%</div>
          <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: '#888', marginTop: 3 }}>Processed</div>
        </div>
        <div>
          <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 28, fontWeight: 600, color: '#111', lineHeight: 1 }}>3</div>
          <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: '#888', marginTop: 3 }}>Uploading</div>
        </div>
      </div>
    </div>
  </div>
);

/* ── Viz 1: QR Scan ── */
const Viz1 = () => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 28 }}>
    <div style={{ border: '1px solid #E0E0E0', background: '#fff', padding: 28, textAlign: 'center' }}>
      <svg width="108" height="108" viewBox="0 0 108 108" style={{ display: 'block', margin: '0 auto 14px' }}>
        <rect x="0" y="0" width="36" height="36" fill="none" stroke="#111" strokeWidth="3"/>
        <rect x="6" y="6" width="24" height="24" fill="#111"/>
        <rect x="72" y="0" width="36" height="36" fill="none" stroke="#111" strokeWidth="3"/>
        <rect x="78" y="6" width="24" height="24" fill="#111"/>
        <rect x="0" y="72" width="36" height="36" fill="none" stroke="#111" strokeWidth="3"/>
        <rect x="6" y="78" width="24" height="24" fill="#111"/>
        <rect x="42" y="0" width="6" height="6" fill="#111"/>
        <rect x="48" y="6" width="6" height="6" fill="#111"/>
        <rect x="54" y="0" width="6" height="6" fill="#111"/>
        <rect x="60" y="6" width="6" height="6" fill="#111"/>
        <rect x="42" y="18" width="6" height="6" fill="#111"/>
        <rect x="54" y="18" width="6" height="6" fill="#111"/>
        <rect x="42" y="42" width="6" height="6" fill="#111"/>
        <rect x="54" y="42" width="6" height="6" fill="#111"/>
        <rect x="60" y="48" width="6" height="6" fill="#111"/>
        <rect x="48" y="60" width="6" height="6" fill="#111"/>
        <rect x="66" y="54" width="6" height="6" fill="#111"/>
        <rect x="78" y="60" width="6" height="6" fill="#111"/>
        <rect x="90" y="54" width="6" height="6" fill="#111"/>
      </svg>
      <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 13, fontWeight: 600, letterSpacing: '.08em', color: '#111', marginBottom: 4 }}>
        Sharma — Mehta Wedding
      </div>
      <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: '#888' }}>
        Scan for Your Photos
      </div>
    </div>
    <div style={{ fontSize: 20, color: '#C85A40', fontWeight: 700 }}>→</div>
    <div style={{ width: 110, height: 190, background: '#111', borderRadius: 18, padding: 6, flexShrink: 0 }}>
      <div style={{ width: '100%', height: '100%', background: '#F9F9F9', borderRadius: 13, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: 10, gap: 10 }}>
        <div style={{ width: 52, height: 52, background: '#E0D4CE', borderRadius: '50%', border: '2px solid #C85A40' }}/>
        <div style={{ width: 70, height: 7, background: '#E0E0E0', borderRadius: 2 }}/>
        <div style={{ width: 52, height: 5, background: '#EBEBEB', borderRadius: 2 }}/>
        <div style={{ background: '#C85A40', color: '#fff', fontSize: 7, fontWeight: 700, padding: '5px 9px', letterSpacing: '.12em', fontFamily: 'Syne,sans-serif' }}>
          TAKE SELFIE
        </div>
      </div>
    </div>
  </div>
);

/* ── Viz 2: Instant Match with real photos ── */
const Viz2 = () => (
  <div style={{ width: 340 }}>
    <div style={{ display: 'flex', gap: 20, alignItems: 'flex-start' }}>
      {/* Scan face */}
      <div style={{ flexShrink: 0 }}>
        <div style={{ width: 88, height: 108, background: '#E8DEDA', border: '2px solid #C85A40', position: 'relative', overflow: 'hidden' }}>
          <div style={{ position: 'absolute', left: 0, right: 0, height: 2, background: '#C85A40', top: 0, animation: 'scanLine 2.2s ease-in-out infinite' }}/>
          {[[22,28,0],[60,28,.2],[15,52,.1],[44,60,.3],[68,52,.15]].map(([l,t,d]) => (
            <div key={`${l}${t}`} style={{ position: 'absolute', left: l, top: t, width: 5, height: 5, background: '#C85A40', borderRadius: '50%', animation: `dotPulse 1.4s ease infinite ${d}s` }}/>
          ))}
        </div>
        <div style={{ fontSize: 8, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', color: '#C85A40', marginTop: 7, textAlign: 'center' }}>Matched</div>
      </div>

      {/* Photo results grid with real images */}
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: '#888', marginBottom: 10 }}>
          47 Photos Found
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 3, marginBottom: 10 }}>
          {[...PHOTOS, ...PHOTOS, ...PHOTOS].map((src, i) => (
            <div key={i} style={{ aspectRatio: 1, overflow: 'hidden', borderRadius: 2, animation: `cardPop .35s ease ${i * 0.06}s both` }}>
              <img src={src} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}/>
            </div>
          ))}
        </div>
        <div style={{ background: '#111', color: '#fff', textAlign: 'center', padding: 9, fontSize: 8.5, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', fontFamily: 'Syne,sans-serif', cursor: 'pointer' }}>
          Download All
        </div>
      </div>
    </div>
    <div style={{ marginTop: 18, paddingTop: 16, borderTop: '1px solid #EBEBEB', display: 'flex', gap: 20 }}>
      <div style={{ fontSize: 9, fontWeight: 600, color: '#888', letterSpacing: '.06em' }}>Processing time</div>
      <div style={{ fontSize: 9, fontWeight: 700, color: '#C85A40', letterSpacing: '.06em' }}>3.2s</div>
    </div>
  </div>
);

/* ── Steps data ── */
const STEPS = [
  { num: '01', title: 'Photographer Uploads', desc: 'After the event, upload your entire gallery. Our system processes thousands of photos in minutes — no tagging, no manual sorting required.', detail: 'Supports RAW, JPEG, PNG — batch up to 10,000 photos', Viz: Viz0 },
  { num: '02', title: 'Guest Scans QR', desc: 'A single QR code. Guests scan it from the welcome table, the invitation, or any print material. No app download. No account needed.', detail: 'Works on any smartphone browser — available in 12 languages', Viz: Viz1 },
  { num: '03', title: 'Instant Match', desc: 'Guests take one selfie. Our AI cross-references it against the entire gallery and delivers their personal album within seconds.', detail: '98.7% match accuracy — average delivery 3.2 seconds', Viz: Viz2 },
];

export default function HowItWorks() {
  const [active, setActive] = useState(0);
  const outerRef = useRef(null);

  useEffect(() => {
    const handleScroll = () => {
      if (!outerRef.current) return;
      const rect = outerRef.current.getBoundingClientRect();
      const scrolled = -rect.top;
      const avail = outerRef.current.offsetHeight - window.innerHeight;
      if (avail > 0 && scrolled > 0) {
        const p = Math.min(1, scrolled / avail);
        const n = p < 0.30 ? 0 : p < 0.60 ? 1 : 2;
        setActive(n);
      }
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const ActiveViz = STEPS[active].Viz;

  return (
    <div className="hiw-outer" id="how-it-works" ref={outerRef}>
      <div className="hiw-sticky">
        {/* Left — Steps */}
        <div className="hiw-lhs">
          <div className="hiw-eyebrow">How It Works</div>
          {STEPS.map((step, i) => (
            <div key={i} className={`step-row ${active === i ? 'on' : 'off'}`} onClick={() => setActive(i)}>
              <div className="step-num">{step.num}</div>
              <div className="step-title">{step.title}</div>
              <div className="step-desc">{step.desc}</div>
              {active === i && <div className="step-detail">{step.detail}</div>}
            </div>
          ))}
        </div>

        {/* Right — Visualisation */}
        <div className="hiw-rhs">
          <ActiveViz />
        </div>
      </div>
    </div>
  );
}
