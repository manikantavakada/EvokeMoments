import React, { useEffect, useRef, useState } from 'react';

const FaceSVG = ({ animated }) => (
  <svg width="320" height="400" viewBox="0 0 320 400" fill="none">
    <ellipse cx="160" cy="170" rx="100" ry="130" stroke="#2A2A2A" strokeWidth="1" strokeDasharray="5 5"/>
    <line x1="130" y1="296" x2="120" y2="345" stroke="#2A2A2A" strokeWidth="1"/>
    <line x1="190" y1="296" x2="200" y2="345" stroke="#2A2A2A" strokeWidth="1"/>
    <g style={{opacity: animated ? 1 : 0, transition:'opacity .7s'}}>
      <circle cx="120" cy="148" r="5" fill="#C85A40"/>
      <circle cx="120" cy="148" r="11" fill="none" stroke="#C85A40" strokeWidth="1" opacity=".4"/>
      <circle cx="200" cy="148" r="5" fill="#C85A40"/>
      <circle cx="200" cy="148" r="11" fill="none" stroke="#C85A40" strokeWidth="1" opacity=".4"/>
      <circle cx="160" cy="182" r="4" fill="#C85A40"/>
      <circle cx="145" cy="210" r="4" fill="#C85A40"/>
      <circle cx="175" cy="210" r="4" fill="#C85A40"/>
      <circle cx="96" cy="168" r="3" fill="#C85A40"/>
      <circle cx="224" cy="168" r="3" fill="#C85A40"/>
      <circle cx="160" cy="82" r="4" fill="#C85A40"/>
      <line x1="120" y1="148" x2="200" y2="148" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
      <line x1="120" y1="148" x2="160" y2="182" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
      <line x1="200" y1="148" x2="160" y2="182" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
      <line x1="145" y1="210" x2="175" y2="210" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
      <line x1="160" y1="82" x2="120" y2="148" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
      <line x1="160" y1="82" x2="200" y2="148" stroke="#C85A40" strokeWidth=".6" opacity=".3"/>
    </g>
    <g style={{opacity: animated ? 1 : 0, transition:'opacity .6s .8s'}}>
      <rect x="262" y="90" width="46" height="58" fill="#1A1A1A" stroke="#333" strokeWidth="1"/>
      <rect x="268" y="60" width="42" height="52" fill="#222" stroke="#333" strokeWidth="1"/>
      <rect x="274" y="32" width="38" height="48" fill="#1E1E1E" stroke="#333" strokeWidth="1"/>
    </g>
    <text x="160" y="382" textAnchor="middle" fill="#444" fontSize="10" fontFamily="'Syne',sans-serif" fontWeight="700" letterSpacing="2"
      style={{opacity: animated ? 1 : 0, transition:'opacity .5s 1.4s'}}>
      128 VECTORS ANALYZED
    </text>
  </svg>
);

export default function AISection() {
  const [animated, setAnimated] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const check = () => {
      if (!ref.current || animated) return;
      const r = ref.current.getBoundingClientRect();
      if (r.top < window.innerHeight * 0.68) setAnimated(true);
    };
    window.addEventListener('scroll', check, { passive: true });
    check();
    return () => window.removeEventListener('scroll', check);
  }, [animated]);

  return (
    <section className="ai-sec" id="technology" ref={ref}>
      <div className="ai-in">
        <div>
          <div className="ai-eyebrow">The Technology</div>
          <h2 className="ai-h2">Recognition that<br />understands <em>faces,<br />not files.</em></h2>
          <p className="ai-body">
            Our multi-vector facial recognition engine doesn't just match pixels. It analyzes
            facial geometry across 128 distinct data points — handling everything from poor
            lighting to motion blur to sunglasses.
          </p>
          <p className="ai-body">
            The result is match accuracy unmatched in the wedding photography space, even in
            challenging outdoor and reception conditions.
          </p>
          <div className="ai-feats">
            {['128-Point Analysis','Low-Light Optimized','Crowd-Scale Processing','Privacy-First Storage'].map(f => (
              <div key={f} className="ai-feat">{f}</div>
            ))}
          </div>
        </div>
        <div style={{display:'flex',alignItems:'center',justifyContent:'center'}}>
          <FaceSVG animated={animated} />
        </div>
      </div>
    </section>
  );
}
