import React, { useEffect, useRef } from 'react';

const PHOTOS = [
  'https://lh3.googleusercontent.com/aida-public/AB6AXuA_Qp8_5_cvlDMb1DAnRkXAUPrG5vdw8FmWTlFKEwe17z6ZUaC2XMfJz_TXrACN0jGFQRtcwNOVXu4PW0eq5HhvJq14OFnzAwU5V7b82MgO0u-0ByISx0foMXv4XZJgbkicZ69hfrUw2eBRpHNw4fw8XoKjnKbnyUzx_CiwAc2vSX3F2QXyzWK9wOuwZNNgxYdESFi6lo1v6-7duZ_Y-ipqTosJ7Azm4xjNayLb1uzETXuVbdWtqaK7xSIft21b-R8sNkgwbPEB9fo',
  'https://lh3.googleusercontent.com/aida-public/AB6AXuBdBcLUKjrTKdMBKKifwRN1VkmeQmfbBHR7JZmAaGex7I6ZH0dLv79jJCewebqxhT8dY-suBAhbk34_fKVHBUV5NzxOcM8_Sfz83a_6771kTDlRpY-pnGSOFpFZzhe3pqnEqogHuePJKeeu3XOXU67Lii18hHZrLzlUKz6vs7psEi6zfWYc0XRB4K-1VVzdy7FF8TUlPWDbJ6WQ9ow540yv065eaHc0gamitvWxxpNZKMRgz7JV-jTLmXK2viR4ZjUiTdEWTzfdWCM',
  'https://lh3.googleusercontent.com/aida-public/AB6AXuABml3Ma22NrmsmpVkqud1xoEgXRCmAT6rrwlQmBUxWsxSzT435pHld7m1tSzyVQFtrzTuX40T_YiCJcbeX_Xluznj0z1VfPEARwSpQYv7eBFU2CKzduuUipG1-rlxallT-F8i7YncjNO7cwavb-EbhoBbdviSj7U8bba4gNyNJ0XNIRbm79D-gPYndb-BfBg6M6ePRnlU-3-Gs-qQXTHewnBzd_-famH6XO66z8FUGjmf1y5Z6fnbFeGk5gUeN5xA2xgATMeAtZ5I',
];

const PhoneMockup = () => (
  <div style={{ width: 270, height: 560, background: '#111', borderRadius: 36, padding: 11, position: 'relative', boxShadow: '0 32px 80px rgba(0,0,0,0.22)' }}>
    <div style={{ width: '100%', height: '100%', background: '#fff', borderRadius: 26, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
      {/* Status bar */}
      <div style={{ height: 26, background: '#F9F9F9', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 18px', fontSize: 9, fontWeight: 700, color: '#111', flexShrink: 0 }}>
        <span>9:41</span>
        <div style={{ width: 72, height: 13, background: '#111', borderRadius: 9 }}/>
        <span style={{ letterSpacing: '.04em' }}>···</span>
      </div>

      {/* App header */}
      <div style={{ padding: '12px 16px 10px', borderBottom: '1px solid #F0F0F0', flexShrink: 0 }}>
        <div style={{ fontFamily: 'Cormorant Garamond,serif', fontSize: 16, fontWeight: 600, letterSpacing: '.1em', color: '#111' }}>EVOKE</div>
        <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase', color: '#C85A40', marginTop: 2 }}>Your Photos Ready</div>
      </div>

      {/* Guest profile row */}
      <div style={{ padding: '10px 16px', background: '#F9F9F9', borderBottom: '1px solid #F0F0F0', display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
        <div style={{ width: 36, height: 36, borderRadius: '50%', overflow: 'hidden', border: '2px solid #C85A40', flexShrink: 0 }}>
          <img src={PHOTOS[0]} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover' }}/>
        </div>
        <div>
          <div style={{ fontSize: 10, fontWeight: 700, color: '#111', letterSpacing: '.05em' }}>Priya Sharma</div>
          <div style={{ fontSize: 9, color: '#888', marginTop: 1 }}>47 photos matched</div>
        </div>
        <div style={{ marginLeft: 'auto', width: 7, height: 7, background: '#4CAF50', borderRadius: '50%' }}/>
      </div>

      {/* Photo grid with real images */}
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 2, padding: 2, overflow: 'hidden' }}>
        {[...PHOTOS, ...PHOTOS, ...PHOTOS].map((src, i) => (
          <div key={i} style={{ aspectRatio: 1, overflow: 'hidden' }}>
            <img src={src} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}/>
          </div>
        ))}
      </div>

      {/* Download bar */}
      <div style={{ padding: '10px 14px', borderTop: '1px solid #F0F0F0', flexShrink: 0 }}>
        <div style={{ background: '#111', color: '#fff', textAlign: 'center', padding: 10, fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', cursor: 'pointer' }}>
          Download All 47
        </div>
      </div>
    </div>
  </div>
);

export default function Hero() {
  const refs = {
    ey: useRef(), h1: useRef(), bd: useRef(), ac: useRef(), ph: useRef(),
  };

  useEffect(() => {
    const delays = [
      [refs.ey, 100], [refs.h1, 260], [refs.bd, 440], [refs.ac, 580], [refs.ph, 320],
    ];
    delays.forEach(([ref, delay]) => {
      setTimeout(() => { if (ref.current) ref.current.classList.add('in'); }, delay);
    });
  }, []);

  return (
    <section className="hero" id="hero">
      {/* Left */}
      <div className="hero-lhs">
        <div ref={refs.ey} className="eyebrow vis-fade">AI-Powered Photo Delivery</div>
        <h1 ref={refs.h1} className="hero-h1 vis-fade">
          Every Guest.<br />Every Photo.<br /><em>Instantly.</em>
        </h1>
        <p ref={refs.bd} className="hero-body vis-fade">
          Evoke Moments uses facial recognition to deliver personalised wedding photo galleries
          to every guest the moment they scan a QR code. No sorting. No searching. Just memories.
        </p>
        <div ref={refs.ac} className="hero-actions vis-fade">
          <a href="#/auth/signup" className="hero-btn-p">Start Free Trial</a>
          <a href="#pricing" className="btn-o">View Pricing</a>
        </div>
      </div>

      {/* Right — Phone */}
      <div ref={refs.ph} className="hero-rhs vis-fade">
        <PhoneMockup />
      </div>
    </section>
  );
}
