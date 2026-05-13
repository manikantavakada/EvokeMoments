import React, { startTransition, useEffect, useState } from 'react';
import './index.css';
import './admin/admin.css';
import Navbar from './components/Navbar';
import Hero from './components/Hero';
import HowItWorks from './components/HowItWorks';
import AISection from './components/AISection';
import Pricing from './components/Pricing';
import Footer from './components/Footer';
import AdminApp from './admin/AdminApp';
import ClientApp from './client/ClientApp';
import PublicAuthPage from './auth/PublicAuthPage';

function MarketingSite() {
  return (
    <>
      <Navbar />
      <Hero />

      <HowItWorks />
      <AISection />
      <Pricing />
      <Footer />
    </>
  );
}

export default function App() {
  const [locationState, setLocationState] = useState(() => ({
    pathname: window.location.pathname.toLowerCase(),
    hash: window.location.hash.toLowerCase(),
  }));

  useEffect(() => {
    const syncLocation = () => {
      startTransition(() => {
        setLocationState({
          pathname: window.location.pathname.toLowerCase(),
          hash: window.location.hash.toLowerCase(),
        });
      });
    };

    window.addEventListener('hashchange', syncLocation);
    window.addEventListener('popstate', syncLocation);

    return () => {
      window.removeEventListener('hashchange', syncLocation);
      window.removeEventListener('popstate', syncLocation);
    };
  }, []);

  const { pathname, hash } = locationState;

  const showAdmin =
    pathname.includes('/mainadmin') || hash.startsWith('#/admin');
  const showClient =
    pathname.includes('/clientadmin') || hash.startsWith('#/client');
  const showPublicAuth =
    pathname.includes('/auth') || hash.startsWith('#/auth');

  const initialAuthMode = hash.includes('/signup') ? 'signup' : 'login';

  if (showAdmin) return <AdminApp />;
  if (showClient) return <ClientApp />;
  if (showPublicAuth) return <PublicAuthPage initialMode={initialAuthMode} />;

  return <MarketingSite />;
}
