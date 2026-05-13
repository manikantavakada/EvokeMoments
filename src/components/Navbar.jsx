import React, { useState, useEffect } from 'react';

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const links = [
    { label: 'Product', href: '#' },
    { label: 'Pricing', href: '#pricing' },
    { label: 'Studios', href: '#' },
    { label: 'About', href: '#' },
  ];
  return (
    <>
      <nav className="em-nav">
        <div className="nav-in">
          <a href="/" className="logo">EVOKE MOMENTS</a>
          <div className="nav-links">
            {links.map(l => <a key={l.label} href={l.href} className="nav-link">{l.label}</a>)}
          </div>
          <div className="nav-actions">
            <a href="#/auth/login" className="btn-ghost">Sign In</a>
            <a href="#/auth/signup" className="btn-p">Get Started</a>
            <button className="nav-hamburger" onClick={() => setMenuOpen(o => !o)} aria-label="Menu">
              {menuOpen ? '✕' : '☰'}
            </button>
          </div>
        </div>
      </nav>
      <div className={`mobile-menu-panel${menuOpen ? ' open' : ''}`}>
        {links.map(l => <a key={l.label} href={l.href} className="nav-link" onClick={() => setMenuOpen(false)}>{l.label}</a>)}
        <a href="#/auth/login" className="btn-ghost" onClick={() => setMenuOpen(false)}>Sign In</a>
        <a href="#/auth/signup" className="btn-p" onClick={() => setMenuOpen(false)}>Get Started</a>
      </div>
    </>
  );
}
