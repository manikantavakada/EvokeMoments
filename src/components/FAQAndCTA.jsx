import React, { useState } from 'react';

const faqs = [
  {
    q: 'Is facial recognition data secure?',
    a: 'Yes. All biometric data is AES-256 encrypted and used solely for matching within your specific event gallery. Face data is permanently deleted after the event period ends. We are fully GDPR and DPDPA compliant.',
  },
  {
    q: 'Does the guest need to download an app?',
    a: 'No app required. Guests scan the QR code with their phone camera, take a selfie in the browser, and their gallery appears instantly. Works on any smartphone.',
  },
  {
    q: 'How many photos can the photographer upload?',
    a: 'All plans support large uploads. Our Starter plan supports 2,000 photos, Wedding Pro supports 15,000, and Enterprise is fully unlimited. Our infrastructure scales without any performance loss.',
  },
  {
    q: 'Can guests download full-resolution images?',
    a: 'Yes. You control download options in your event settings — web-optimized previews, full-resolution downloads, or both. Watermark-free downloads are available on Wedding Pro and above.',
  },
  {
    q: 'How accurate is the face recognition?',
    a: 'Our AI achieves 98.7% accuracy across varied lighting conditions, angles, and facial expressions. We continuously improve our models using anonymized, consent-based data.',
  },
];

export default function FAQAndCTA() {
  const [openIdx, setOpenIdx] = useState(null);
  const signupUrl = '#/auth/signup';

  return (
    <>
      {/* FAQ */}
      <section className="section" style={{ background: '#fff' }}>
        <div className="container">
          <div className="section-heading">
            <span className="tag">
              <span className="material-symbols-outlined">help_outline</span>
              FAQ
            </span>
            <h2>Frequently Asked Questions</h2>
            <div className="divider" />
          </div>

          <div style={{ maxWidth: 720, margin: '0 auto' }}>
            <div className="faq-list">
              {faqs.map((faq, i) => (
                <div key={i} className="faq-item">
                  <button
                    className={`faq-btn${openIdx === i ? ' open' : ''}`}
                    onClick={() => setOpenIdx(openIdx === i ? null : i)}
                  >
                    <span>{faq.q}</span>
                    <span className="material-symbols-outlined">add</span>
                  </button>
                  {openIdx === i && (
                    <div className="faq-answer">{faq.a}</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="cta-section">
        <div className="container">
          <div className="cta-inner">
            <h2>Ready to Evoke Unforgettable Moments?</h2>
            <p>
              Join thousands of couples and photographers who use Evoke Moments
              to deliver wedding photos instantly after the celebration.
            </p>
            <div className="cta-actions">
              <a href={signupUrl} className="btn btn-lg" style={{ background: '#fff', color: '#8B6914', fontWeight: 700 }}>
                Create Your Event Free
              </a>
              <a href={signupUrl} className="btn btn-lg btn-outline" style={{ color: '#fff', borderColor: 'rgba(255,255,255,0.5)' }}>
                Talk to Our Team
              </a>
            </div>
            <p className="cta-note">No credit card required · Free 14-day trial · Cancel anytime</p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="footer">
        <div className="container">
          <div className="footer-grid">
            {/* Brand col */}
            <div>
              <div className="footer-logo-text">Evoke<span>Moments</span></div>
              <p className="footer-desc">
                AI-powered facial recognition for weddings and events. Deliver personal photo galleries instantly to every guest.
              </p>
              <div className="footer-socials">
                {['public', 'photo_camera', 'share', 'mail'].map(icon => (
                  <div key={icon} className="footer-social-btn">
                    <span className="material-symbols-outlined">{icon}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Product */}
            <div>
              <div className="footer-col-title">Product</div>
              <div className="footer-links">
                {['Features', 'How It Works', 'Pricing', 'Gallery', 'API Docs'].map(l => (
                  <a key={l} href="#">{l}</a>
                ))}
              </div>
            </div>

            {/* Company */}
            <div>
              <div className="footer-col-title">Company</div>
              <div className="footer-links">
                {['About Us', 'Blog', 'Careers', 'Contact', 'Privacy Policy'].map(l => (
                  <a key={l} href="#">{l}</a>
                ))}
              </div>
            </div>

            {/* Contact */}
            <div>
              <div className="footer-col-title">Contact</div>
              <div className="footer-links">
                <a href="mailto:hello@evokemoments.in">hello@evokemoments.in</a>
                <a href="tel:+919876543210">+91 98765 43210</a>
                <a href="#">Bengaluru, Karnataka, India</a>
              </div>
            </div>
          </div>

          <div className="footer-bottom">
            <p>© 2024 Evoke Moments AI Pvt Ltd. All rights reserved.</p>
            <div className="footer-bottom-links">
              <a href="#">Privacy Policy</a>
              <a href="#">Terms of Service</a>
              <a href="#">Cookie Policy</a>
            </div>
          </div>
        </div>
      </footer>
    </>
  );
}
