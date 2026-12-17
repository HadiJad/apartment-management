(function () {
    'use strict';

    if (!('serviceWorker' in navigator)) {
        return;
    }

    window.addEventListener('load', function () {
        navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {
            // PWA is an enhancement; ignore registration failures (e.g. unsupported browser).
        });
    });
})();
