import React from 'react';

const plans = [
  {
    label: 'Starter',
    price: '₹5,000',
    period: 'per event',
    desc: 'Perfect for small weddings and private celebrations.',
    features: ['Up to 5,000 photos processed','QR code active for 30 days','Standard match speed','Guest download portal'],
    cta: 'Get Started', ctaCls: 'card-cta',
    featured: false, badge: null,
  },
  {
    label: 'Wedding Pro',
    price: '₹10,000',
    period: 'per event',
    desc: 'Ideal for large weddings and high-volume events.',
    features: ['Up to 15,000 photos processed','QR code active for 90 days','High-priority AI processing','Custom studio branding','Analytics dashboard'],
    cta: 'Choose Pro', ctaCls: 'card-cta prim',
    featured: true, badge: { label: 'Most Popular', cls: 'badge-tag' },
  },
  {
    label: 'Studio Scale',
    price: 'Custom',
    period: 'contact us',
    desc: 'For agencies and large studios running multiple events.',
    features: ['Unlimited photo processing','Multiple team member logins','Custom domain mapping','Lead generation data exports','Priority support channel'],
    cta: 'Contact Sales', ctaCls: 'card-cta',
    featured: false, badge: { label: 'Best Value', cls: 'badge-tag acc' },
  },
];

export default function Pricing() {
  return (
    <section className="pricing-sec" id="pricing">
      <div className="pricing-in">
        <div className="pricing-head">
          <div className="pricing-eyebrow">Pricing</div>
          <h2 className="pricing-h2">Built for every<br />scale of studio.</h2>
        </div>
        <div className="cards">
          {plans.map((plan, i) => (
            <div key={i} className={`card${plan.featured ? ' feat' : ''}`}>
              <div className="card-badge">
                <span>{plan.label}</span>
                {plan.badge && <span className={plan.badge.cls}>{plan.badge.label}</span>}
              </div>
              <div className="card-price">{plan.price}</div>
              <div className="card-period">{plan.period}</div>
              <p className="card-desc">{plan.desc}</p>
              <ul className="feat-list">
                {plan.features.map(f => <li key={f} className="feat-item">{f}</li>)}
              </ul>
              <a href="#/auth/signup" className={plan.ctaCls}>{plan.cta}</a>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
