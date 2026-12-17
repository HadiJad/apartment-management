/* Service worker for Apartment Management PWA */
const CACHE_NAME = 'apartment-pwa-v1';
const OFFLINE_URL = '/static/apartment/offline.html';
const PRECACHE_URLS = [
    OFFLINE_URL,
    '/static/apartment/css/bootstrap.min.css',
    '/static/apartment/css/theme.css',
    '/static/apartment/js/bootstrap.bundle.min.js',
    '/static/apartment/js/theme.js',
    '/static/persian-timepicker/persian-timepicker.css',
    '/static/persian-timepicker/persian-timepicker.js'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return Promise.all(
                PRECACHE_URLS.map((url) =>
                    cache.add(new Request(url, { cache: 'reload' })).catch(() => null)
                )
            );
        }).then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(
                keys
                    .filter((key) => key.startsWith('apartment-pwa-') && key !== CACHE_NAME)
                    .map((key) => caches.delete(key))
            )
        ).then(() => self.clients.claim())
    );
});

self.addEventListener('message', (event) => {
    if (event.data === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});

self.addEventListener('fetch', (event) => {
    const request = event.request;
    if (request.method !== 'GET') {
        return;
    }

    const url = new URL(request.url);
    if (url.origin !== self.location.origin) {
        return;
    }

    // Never cache uploaded/private media or AJAX/API responses.
    if (url.pathname.startsWith('/media/') || url.pathname.startsWith('/admin/')) {
        return;
    }

    // Page navigations: always prefer fresh content, fall back to offline page.
    if (request.mode === 'navigate') {
        event.respondWith(
            fetch(request).catch(() =>
                caches.match(OFFLINE_URL).then((cached) =>
                    cached || new Response('Offline', {
                        status: 503,
                        headers: { 'Content-Type': 'text/plain; charset=utf-8' }
                    })
                )
            )
        );
        return;
    }

    // Only static assets are cached (cache-first with background refresh).
    if (url.pathname.startsWith('/static/')) {
        event.respondWith(
            caches.match(request).then((cached) => {
                const networkFetch = fetch(request)
                    .then((response) => {
                        if (response && response.ok && response.type === 'basic') {
                            const copy = response.clone();
                            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
                        }
                        return response;
                    })
                    .catch(() => cached);
                return cached || networkFetch;
            })
        );
    }
});
