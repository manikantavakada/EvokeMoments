importScripts('https://www.gstatic.com/firebasejs/10.7.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/10.7.0/firebase-messaging-compat.js');

firebase.initializeApp({
  apiKey: "AIzaSyC4akgwDZ4MX_Jw145T_0J9efSPYHOyicA",
  authDomain: "evomoments-frame.firebaseapp.com",
  projectId: "evomoments-frame",
  storageBucket: "evomoments-frame.firebasestorage.app",
  messagingSenderId: "259751908945",
  appId: "1:259751908945:web:11a1c6e110abbab5270a70"
});

const messaging = firebase.messaging();

messaging.onBackgroundMessage(function(payload) {
  console.log('[firebase-messaging-sw.js] Background message received:', payload);

  const data = payload.data || {};

  const notificationTitle = data.title || 'Notification';
  const notificationOptions = {
    body: data.body || '',
    icon: data.icon || '/icon-192x192.png',  // ← your fallback icon path
    image: data.image || undefined,          // ← Hero image!
    badge: data.badge || undefined,          // ← Small badge
    data: {
      click_action: data.click_action || data.action_url || '/',
      action_url: data.action_url || data.click_action || '/'
    }
  };

  return self.registration.showNotification(notificationTitle, notificationOptions);
});

self.addEventListener('notificationclick', function(event) {
  console.log('[firebase-messaging-sw.js] Notification click received:', event);

  event.notification.close();

  let urlToOpen = '/';  // fallback to home

  const notificationData = event.notification.data || {};
  urlToOpen = notificationData.action_url || notificationData.click_action || urlToOpen;

  // Make absolute if relative
  if (urlToOpen.startsWith('/')) {
    urlToOpen = new URL(urlToOpen, self.location.origin).href;
  }

  console.log('[firebase-messaging-sw.js] Opening:', urlToOpen);

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true })
      .then(function(clientList) {
        // Focus existing tab if possible
        for (let client of clientList) {
          if ('focus' in client) {
            client.focus();
            if ('navigate' in client) {
              return client.navigate(urlToOpen);
            }
            return Promise.resolve();
          }
        }
        // Open new tab/window
        if (clients.openWindow) {
          return clients.openWindow(urlToOpen);
        }
      })
      .catch(err => console.error('[firebase-messaging-sw.js] Click error:', err))
  );
});

self.addEventListener('install', event => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(clients.claim()));