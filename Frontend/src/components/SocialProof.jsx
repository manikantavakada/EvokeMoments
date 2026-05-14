import React from 'react';

const WEDDING_IMG = 'https://lh3.googleusercontent.com/aida-public/AB6AXuA_Qp8_5_cvlDMb1DAnRkXAUPrG5vdw8FmWTlFKEwe17z6ZUaC2XMfJz_TXrACN0jGFQRtcwNOVXu4PW0eq5HhvJq14OFnzAwU5V7b82MgO0u-0ByISx0foMXv4XZJgbkicZ69hfrUw2eBRpHNw4fw8XoKjnKbnyUzx_CiwAc2vSX3F2QXyzWK9wOuwZNNgxYdESFi6lo1v6-7duZ_Y-ipqTosJ7Azm4xjNayLb1uzETXuVbdWtqaK7xSIft21b-R8sNkgwbPEB9fo';
const MARATHON_IMG = 'https://lh3.googleusercontent.com/aida-public/AB6AXuBdBcLUKjrTKdMBKKifwRN1VkmeQmfbBHR7JZmAaGex7I6ZH0dLv79jJCewebqxhT8dY-suBAhbk34_fKVHBUV5NzxOcM8_Sfz83a_6771kTDlRpY-pnGSOFpFZzhe3pqnEqogHuePJKeeu3XOXU67Lii18hHZrLzlUKz6vs7psEi6zfWYc0XRB4K-1VVzdy7FF8TUlPWDbJ6WQ9ow540yv065eaHc0gamitvWxxpNZKMRgz7JV-jTLmXK2viR4ZjUiTdEWTzfdWCM';

const events = [
  { icon: 'favorite', label: 'Weddings', color: '#C17A5A', bg: '#FBF0EA', desc: 'Deliver every guest their cherished moments instantly.' },
  { icon: 'directions_run', label: 'Marathons', color: '#8B6914', bg: '#F3EDE3', desc: 'Match runners across thousands of action shots.' },
  { icon: 'school', label: 'Convocations', color: '#5C7A5C', bg: '#EBF3EB', desc: 'Graduates receive their photos before leaving the stage.' },
  { icon: 'business_center', label: 'Corporate', color: '#1C1917', bg: '#F0EDEA', desc: 'High-speed photo delivery for conferences and summits.' },
  { icon: 'celebration', label: 'Parties', color: '#C17A5A', bg: '#FBF0EA', desc: 'Instant galleries for birthdays and social events.' },
  { icon: 'groups', label: 'Social Clubs', color: '#5C7A5C', bg: '#EBF3EB', desc: 'Simplified sharing for group meetups and activities.' },
];

const testimonials = [
  {
    quote: 'Our guests were receiving their wedding photos before the reception was even over. The whole experience felt like pure magic.',
    name: 'Priya & Arjun Sharma',
    role: 'Couple — Jaipur Wedding',
    img: WEDDING_IMG,
  },
  {
    quote: 'As a photographer, this completely changed my workflow. I upload once and hundreds of guests instantly get their own private gallery.',
    name: 'Rohit Menon',
    role: 'Wedding Photographer, Chennai',
    img: MARATHON_IMG,
  },
  {
    quote: 'The accuracy is remarkable. Even in low-light reception photos, every guest found all their pictures without any issues.',
    name: 'Sneha Patel',
    role: 'Event Manager, Mumbai',
    img: WEDDING_IMG,
  },
];

const stats = [
  { num: '2M+', label: 'Photos Delivered' },
  { num: '12K+', label: 'Events Hosted' },
  { num: '98.7%', label: 'AI Accuracy' },
  { num: '120x', label: 'Avg. Social Reach' },
];

export default function SocialProof() {
  return (
    <>
      {/* Brand Band */}
      <div className="brand-band">
        <div className="container">
          <p className="brand-band-label">Trusted by event organizers across India</p>
          <div className="brand-band-inner">
            {['TECHCONF', 'VOGUE GALA', 'IRONMAN INDIA', 'GLOBAL SUMMIT', 'TEDx'].map(b => (
              <span key={b}>{b}</span>
            ))}
          </div>
        </div>
      </div>

      {/* Event Types */}
      <section className="section" id="gallery" style={{ background: '#F8F5F0' }}>
        <div className="container">
          <div className="section-heading">
            <span className="tag">
              <span className="material-symbols-outlined">event</span>
              Event Types
            </span>
            <h2>Works for Every Celebration</h2>
            <div className="divider" />
            <p>From intimate weddings to massive marathons — Evoke Moments scales effortlessly.</p>
          </div>
          <div className="events-grid">
            {events.map((ev, i) => (
              <div key={i} className="card event-card">
                <div className="event-icon" style={{ background: ev.bg }}>
                  <span className="material-symbols-outlined fill-icon" style={{ color: ev.color }}>{ev.icon}</span>
                </div>
                <h3>{ev.label}</h3>
                <p>{ev.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stats */}
      <div className="stats-section">
        <div className="container">
          <div className="stats-grid">
            {stats.map((s, i) => (
              <div key={i}>
                <div className="stat-num">{s.num}</div>
                <div className="stat-label">{s.label}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Testimonials */}
      <section className="section" style={{ background: '#fff' }}>
        <div className="container">
          <div className="section-heading">
            <span className="tag">
              <span className="material-symbols-outlined">format_quote</span>
              Testimonials
            </span>
            <h2>Loved by Couples &amp; Photographers</h2>
            <div className="divider" />
          </div>
          <div className="testimonials-grid">
            {testimonials.map((t, i) => (
              <div key={i} className="card testimonial-card">
                <div className="testimonial-stars">
                  {[1,2,3,4,5].map(s => (
                    <span key={s} className="material-symbols-outlined fill-icon">star</span>
                  ))}
                </div>
                <p className="testimonial-quote">"{t.quote}"</p>
                <div className="testimonial-author">
                  <div className="author-avatar">
                    <img src={t.img} alt={t.name} />
                  </div>
                  <div>
                    <div className="author-name">{t.name}</div>
                    <div className="author-role">{t.role}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
