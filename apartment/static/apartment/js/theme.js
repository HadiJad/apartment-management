/* ============================================================
   Apartment Management — Theme Toggle (Dark / Light)
   ============================================================ */
(function () {
    'use strict';

    var STORAGE_KEY = 'apartment-theme';
    var root = document.documentElement;

    function getSavedTheme() {
        try {
            var saved = localStorage.getItem(STORAGE_KEY);
            if (saved === 'light' || saved === 'dark') {
                return saved;
            }
        } catch (error) {
            /* localStorage در دسترس نیست */
        }
        return 'dark';
    }

    function updateButtons(theme) {
        var buttons = document.querySelectorAll('[data-theme-toggle]');
        for (var i = 0; i < buttons.length; i += 1) {
            var button = buttons[i];
            var icon = button.querySelector('i');
            if (icon) {
                icon.className = theme === 'light'
                    ? 'fas fa-moon'
                    : 'fas fa-sun';
            }
            var label = theme === 'light'
                ? 'فعال‌سازی حالت تاریک'
                : 'فعال‌سازی حالت روشن';
            button.setAttribute('title', label);
            button.setAttribute('aria-label', label);
        }
    }

    function applyTheme(theme) {
        if (theme !== 'light' && theme !== 'dark') {
            theme = 'dark';
        }
        root.setAttribute('data-theme', theme);
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (error) {
            /* نادیده گرفتن خطای ذخیره‌سازی */
        }
        updateButtons(theme);
    }

    window.ApartmentTheme = {
        apply: applyTheme,
        toggle: function () {
            applyTheme(
                root.getAttribute('data-theme') === 'light'
                    ? 'dark'
                    : 'light'
            );
        },
        current: function () {
            return root.getAttribute('data-theme') || 'dark';
        }
    };

    /* اعمال زودهنگام تم برای جلوگیری از پرش رنگ */
    applyTheme(getSavedTheme());

    document.addEventListener('DOMContentLoaded', function () {
        updateButtons(root.getAttribute('data-theme') || 'dark');

        var buttons = document.querySelectorAll('[data-theme-toggle]');
        for (var i = 0; i < buttons.length; i += 1) {
            buttons[i].addEventListener('click', function (event) {
                event.preventDefault();
                window.ApartmentTheme.toggle();
            });
        }
    });
})();
