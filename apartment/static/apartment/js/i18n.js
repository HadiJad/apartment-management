/* ============================================================
   Apartment Management — Language / Calendar bridge
   ------------------------------------------------------------
   - زبان فعال از data-active-language روی <html> خوانده می‌شود.
   - فارسی: تقویم جلالی + ارقام فارسی
   - انگلیسی: تقویم میلادی + ارقام لاتین + input type=date/time
   ============================================================ */
(function () {
    'use strict';

    var root = document.documentElement;
    var lang = (root.getAttribute('data-active-language') || 'fa').toLowerCase();
    var isFa = lang.indexOf('fa') === 0;

    function toEnDigits(value) {
        if (value === null || typeof value === 'undefined') return '';
        return String(value)
            .replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); })
            .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); });
    }

    function toFaDigits(value) {
        if (value === null || typeof value === 'undefined') return '';
        return String(value).replace(/[0-9]/g, function (d) {
            return '۰۱۲۳۴۵۶۷۸۹'[Number(d)];
        });
    }

    /* ---- تبدیل شمسی به میلادی ---- */
    function jalaliToGregorian(jy, jm, jd) {
        jy += 1595;
        var days = -355668 + (365 * jy) + (Math.floor(jy / 33) * 8) +
            Math.floor(((jy % 33) + 3) / 4) + jd +
            ((jm < 7) ? (jm - 1) * 31 : ((jm - 7) * 30 + 186));
        var gy = 400 * Math.floor(days / 146097);
        days %= 146097;
        if (days > 36524) {
            gy += 100 * Math.floor(--days / 36524);
            days %= 36524;
            if (days >= 365) days++;
        }
        gy += 4 * Math.floor(days / 1461);
        days %= 1461;
        if (days > 365) {
            gy += Math.floor((days - 1) / 365);
            days = (days - 1) % 365;
        }
        var gd = days + 1;
        var salA = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
        var gy2 = (gy <= 0) ? gy - 1 : gy;
        var leap = ((gy2 % 4 === 0 && gy2 % 100 !== 0) || gy2 % 400 === 0) ? 1 : 0;
        var gm = 0;
        for (var i = 1; i <= 12; i++) {
            if (gd <= salA[i] + ((i > 6) ? leap : 0)) { gm = i; break; }
        }
        if (!gm) gm = 12;
        var monthStart = salA[gm - 1] + ((gm > 6) ? leap : 0);
        var gyOut = gy2 + ((gm > 10) ? 1 : 0);
        var gdOut = gd - monthStart;
        return [gyOut, gm, gdOut];
    }

    /* ---- تبدیل میلادی به شمسی ---- */
    function gregorianToJalali(gy, gm, gd) {
        var gDaysInMonth = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
        var jDaysInMonth = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29];
        var gy2 = (gm > 2) ? (gy + 1) : gy;
        var days = 355666 + (365 * gy) + Math.floor((gy2 + 3) / 4) -
            Math.floor((gy2 + 99) / 100) + Math.floor((gy2 + 399) / 400) +
            gd + gDaysInMonth[gm - 1] - 1;
        var jy = -1595 + (33 * Math.floor(days / 12053));
        days %= 12053;
        jy += 4 * Math.floor(days / 1461);
        days %= 1461;
        if (days > 365) {
            jy += Math.floor((days - 1) / 365);
            days = (days - 1) % 365;
        }
        var jm, jd;
        if (days < 186) {
            jm = 1 + Math.floor(days / 31);
            jd = 1 + (days % 31);
        } else {
            jm = 7 + Math.floor((days - 186) / 30);
            jd = 1 + ((days - 186) % 30);
        }
        return [jy, jm, jd];
    }

    function pad2(value) {
        return String(value).length < 2 ? ('0' + value) : String(value);
    }

    function normalizeDateToISO(rawValue) {
        var value = toEnDigits(rawValue).trim().replace(/[.\/]/g, '-');
        if (!value) return '';
        var parts = value.split('-');
        if (parts.length !== 3) return '';
        var y = parseInt(parts[0], 10);
        var m = parseInt(parts[1], 10);
        var d = parseInt(parts[2], 10);
        if (isNaN(y) || isNaN(m) || isNaN(d)) return '';
        var g;
        if (y < 1700) {
            g = jalaliToGregorian(y, m, d);
        } else {
            g = [y, m, d];
        }
        return String(g[0]) + '-' + pad2(g[1]) + '-' + pad2(g[2]);
    }

    function normalizeDateToJalali(rawValue) {
        var value = toEnDigits(rawValue).trim().replace(/[.\/]/g, '-');
        if (!value) return '';
        var parts = value.split('-');
        if (parts.length !== 3) return '';
        var y = parseInt(parts[0], 10);
        var m = parseInt(parts[1], 10);
        var d = parseInt(parts[2], 10);
        if (isNaN(y) || isNaN(m) || isNaN(d)) return '';
        var j;
        if (y < 1700) {
            j = [y, m, d];
        } else {
            j = gregorianToJalali(y, m, d);
        }
        return String(j[0]) + '/' + pad2(j[1]) + '/' + pad2(j[2]);
    }

    /* در مرورگرهایی که پیکر بومی را با کلیک باز نمی‌کنند،
       showPicker را روی کلیک/فوکوس فراخوانی می‌کنیم. */
    function enableNativePicker(input) {
        if (input.dataset.nativePickerReady === '1') return;
        input.dataset.nativePickerReady = '1';
        function openPicker() {
            if (typeof input.showPicker !== 'function') return;
            try {
                input.showPicker();
            } catch (error) { /* نیاز به تعامل کاربر یا عدم پشتیبانی */ }
        }
        input.addEventListener('click', openPicker);
        input.addEventListener('focus', openPicker);
    }

    function prepareDateInputs() {
        if (isFa) return;
        var selector = 'input[type="text"][data-date-input], #jalaliDate, #startDate, #endDate';
        var inputs = document.querySelectorAll(selector);
        for (var i = 0; i < inputs.length; i += 1) {
            var input = inputs[i];
            if (input.dataset.i18nDateReady === '1') continue;
            input.dataset.i18nDateReady = '1';
            var current = input.value;
            var iso = normalizeDateToISO(current);
            input.setAttribute('type', 'date');
            input.removeAttribute('readonly');
            input.removeAttribute('placeholder');
            input.setAttribute('dir', 'ltr');
            enableNativePicker(input);
            if (iso) {
                input.value = iso;
            }
            // ذخیره مقدار فعلی برای استفاده در صورت بازگشت به فارسی
            input.dataset.gregorianValue = iso;
        }
    }

    function prepareTimeInputs() {
        if (isFa) return;
        var inputs = document.querySelectorAll('input.js-persian-time, input[type="text"][data-time-input]');
        for (var i = 0; i < inputs.length; i += 1) {
            var input = inputs[i];
            if (input.dataset.i18nTimeReady === '1') continue;
            input.dataset.i18nTimeReady = '1';
            var value = toEnDigits(input.value).trim();
            var match = value.match(/(\d{1,2})[:.](\d{1,2})/);
            input.setAttribute('type', 'time');
            input.removeAttribute('readonly');
            input.classList.remove('js-persian-time');
            input.setAttribute('dir', 'ltr');
            enableNativePicker(input);
            if (match) {
                input.value = pad2(parseInt(match[1], 10)) + ':' + pad2(parseInt(match[2], 10));
            }
        }
    }

    /* انتخاب سال/ماه در حالت انگلیسی توسط filter-pickers.js با
       persianDatepicker در تقویم میلادی انجام می‌شود؛ بنابراین اینجا
       ورودی را به input type=month بومی تبدیل نمی‌کنیم تا در همه
       مرورگرها پیکر سال/ماه نمایش داده شود. */

    /* ------------------------------------------------------------
       یکدست‌سازی ارقام و واحد پول در کل صفحه
       ------------------------------------------------------------
       فارسی: همه ارقام لاتین به فارسی و دلار/$ به ریال تبدیل می‌شود.
       انگلیسی: ارقام فارسی به لاتین تبدیل می‌شود (تبدیل ریال به $
       در en-translator.js انجام می‌شود).
       ------------------------------------------------------------ */
    var SKIP_TAGS = {
        SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, CODE: 1, PRE: 1, TEXTAREA: 1
    };

    function localizePlainText(value) {
        if (!value) return value;
        var updated = value;
        if (isFa) {
            updated = toFaDigits(updated)
                .replace(/دلار/g, 'ریال')
                .replace(/\$/g, 'ریال');
        } else {
            updated = toEnDigits(updated);
        }
        return updated;
    }

    function localizeTextNode(node) {
        var parent = node.parentNode;
        if (!parent || SKIP_TAGS[parent.nodeName]) return;
        if (parent.closest && parent.closest('[data-no-localize]')) return;
        var value = node.nodeValue;
        if (!value) return;
        var updated = localizePlainText(value);
        if (updated !== value) {
            node.nodeValue = updated;
        }
    }

    var LOCALIZE_ATTRS = ['placeholder', 'title', 'aria-label', 'data-original-title'];

    function localizeAttributes(element) {
        if (!element.getAttribute || SKIP_TAGS[element.nodeName]) return;
        if (element.closest && element.closest('[data-no-localize]')) return;
        for (var i = 0; i < LOCALIZE_ATTRS.length; i += 1) {
            var attr = LOCALIZE_ATTRS[i];
            var value = element.getAttribute(attr);
            if (!value) continue;
            var updated = localizePlainText(value);
            if (updated !== value) {
                element.setAttribute(attr, updated);
            }
        }
    }

    function localizeDom(root) {
        if (!root) return;
        if (root.nodeType === 3) {
            localizeTextNode(root);
            return;
        }
        if (root.nodeType !== 1 || SKIP_TAGS[root.nodeName]) return;
        localizeAttributes(root);
        var walker = document.createTreeWalker(
            root,
            NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT,
            null
        );
        var node = walker.nextNode();
        while (node) {
            if (node.nodeType === 3) {
                localizeTextNode(node);
            } else {
                localizeAttributes(node);
            }
            node = walker.nextNode();
        }
    }

    function watchDynamicContent() {
        if (!window.MutationObserver || !document.body) return;
        var observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (mutation) {
                if (mutation.type === 'childList') {
                    mutation.addedNodes.forEach(function (node) {
                        localizeDom(node);
                    });
                } else if (mutation.type === 'characterData') {
                    localizeTextNode(mutation.target);
                }
            });
        });
        observer.observe(document.body, {
            childList: true,
            subtree: true,
            characterData: true
        });
    }

    window.AP_I18N = {
        lang: lang,
        isFa: isFa,
        calendar: isFa ? 'jalali' : 'gregorian',
        toFaDigits: toFaDigits,
        toEnDigits: toEnDigits,
        localizePlainText: localizePlainText,
        localizeDom: localizeDom,
        normalizeDateToISO: normalizeDateToISO,
        normalizeDateToJalali: normalizeDateToJalali,
        jalaliToGregorian: jalaliToGregorian,
        gregorianToJalali: gregorianToJalali
    };

    function init() {
        prepareDateInputs();
        prepareTimeInputs();
        // بعد از آماده‌سازی اینپوت‌ها، متن‌های صفحه یکدست می‌شوند.
        localizeDom(document.body);
        watchDynamicContent();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
