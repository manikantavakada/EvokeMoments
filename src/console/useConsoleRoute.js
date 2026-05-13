import { startTransition, useEffect, useState } from 'react';

function getBasePath(scope) {
  return scope === 'client' ? '/clientadmin/' : '/mainadmin/';
}

function getHashPrefix(scope) {
  return scope === 'client' ? '#/client' : '#/admin';
}

function getDefaultSection(scope) {
  return 'dashboard';
}

function getLoginPath(scope) {
  return getBasePath(scope);
}

function normalizePathname(pathname) {
  return pathname.endsWith('/') ? pathname : `${pathname}/`;
}

function parsePathSection(scope) {
  const pathname = normalizePathname(window.location.pathname.toLowerCase());
  const basePath = getBasePath(scope);

  if (!pathname.includes(basePath)) {
    return null;
  }

  const section = pathname.split(basePath)[1].split('/')[0];
  return section || 'login';
}

function parseHashSection(scope) {
  const prefix = getHashPrefix(scope);
  const hash = window.location.hash.toLowerCase();

  if (!hash.startsWith(prefix)) {
    return null;
  }

  const section = hash.replace('#/', '').split('/')[1];
  return section || getDefaultSection(scope);
}

function parseRoute(scope) {
  const pathSection = parsePathSection(scope);

  return {
    section: parseHashSection(scope) ?? pathSection ?? 'login',
  };
}

export function useConsoleRoute(scope) {
  const [route, setRoute] = useState(() => parseRoute(scope));

  useEffect(() => {
    const syncRoute = () => {
      startTransition(() => {
        setRoute(parseRoute(scope));
      });
    };

    window.addEventListener('hashchange', syncRoute);
    window.addEventListener('popstate', syncRoute);

    return () => {
      window.removeEventListener('hashchange', syncRoute);
      window.removeEventListener('popstate', syncRoute);
    };
  }, [scope]);

  const navigate = (section) => {
    const currentPathname = window.location.pathname;
    const isViteDev = currentPathname.startsWith('/static/react');

    if (isViteDev) {
      // On Vite dev server: only update the hash, keep pathname as /static/react/
      // This avoids Vite 404s when navigating to /clientadmin/registeredusers/ etc.
      const hashPrefix = getHashPrefix(scope); // e.g. #/client or #/admin
      const newHash =
        section === 'login'
          ? `${hashPrefix}/login`
          : `${hashPrefix}/${section}`;
      window.location.hash = newHash;
      startTransition(() => {
        setRoute(parseRoute(scope));
      });
    } else {
      // On Django backend: use pathname-based navigation (original behaviour)
      const currentHash = window.location.hash;
      const targetPath =
        section === 'login'
          ? getLoginPath(scope)
          : `${getBasePath(scope)}${section}/`;

      window.history.pushState({}, '', `${targetPath}${currentHash}`);
      startTransition(() => {
        setRoute(parseRoute(scope));
      });
    }
  };

  return { route, navigate };
}
