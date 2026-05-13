import { startTransition, useEffect, useState } from 'react';

function parseHashRoute() {
  const hash = window.location.hash || '#/admin/dashboard';

  if (!hash.startsWith('#/admin')) {
    return { section: 'dashboard' };
  }

  const parts = hash.replace('#/', '').split('/');
  return { section: parts[1] || 'dashboard' };
}

export function useHashRoute() {
  const [route, setRoute] = useState(parseHashRoute);

  useEffect(() => {
    const onHashChange = () => {
      startTransition(() => {
        setRoute(parseHashRoute());
      });
    };

    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const navigate = (section) => {
    window.location.hash = `#/admin/${section}`;
  };

  return { route, navigate };
}
