import React from 'react';

export default function Footer() {
  return (
    <footer className="em-footer">
      <div className="footer-in">
        <div className="footer-grid">
          <div>
            <div className="footer-logo">EVOKE MOMENTS</div>
            <p className="footer-tag">AI-powered photo delivery for wedding photographers who value their guests' experience.</p>
          </div>
          <div>
            <div className="footer-col-ttl">Product</div>
            {['Features','Pricing','Integrations','Changelog'].map(l=>(
              <a key={l} href="#" className="footer-lnk">{l}</a>
            ))}
          </div>
          <div>
            <div className="footer-col-ttl">Company</div>
            {['About','Blog','Careers','Press'].map(l=>(
              <a key={l} href="#" className="footer-lnk">{l}</a>
            ))}
          </div>
          <div>
            <div className="footer-col-ttl">Support</div>
            {['Documentation','Contact','Privacy Policy','Terms'].map(l=>(
              <a key={l} href="#" className="footer-lnk">{l}</a>
            ))}
          </div>
        </div>
        <div className="footer-btm">
          <span className="footer-copy">© 2024 Evoke Moments. All rights reserved.</span>
          <span className="footer-copy">Made in India</span>
        </div>
      </div>
    </footer>
  );
}
