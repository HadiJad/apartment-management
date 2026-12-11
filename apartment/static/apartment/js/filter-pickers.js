/* ============================================================
   باز کردن date picker / month picker در ردیف فیلتر جدول‌ها
   ------------------------------------------------------------
   - فارسی: تقویم جلالی با persianDatepicker
   - انگلیسی: i18n.js ورودی‌ها را به date / month بومی تبدیل می‌کند.
   ============================================================ */
(function () {
    'use strict';

    function init() {
        if (!window.jQuery) return;
        if (window.AP_I18N && !window.AP_I18N.isFa) return;

        $('.table-filter-row input[data-date-input]').each(function () {
            var $input = $(this);
            if ($input.data('datepicker')) return;
            $input.persianDatepicker({
                format: 'YYYY/MM/DD',
                autoClose: true,
                initialValue: !!$input.val(),
                initialValueType: 'persian',
                observer: true,
                timePicker: { enabled: false },
                toolbox: { submitButton: { enabled: false } }
            });
        });

        $('.table-filter-row input[data-month-input]').each(function () {
            var $input = $(this);
            if ($input.data('datepicker')) return;
            $input.persianDatepicker({
                format: 'YYYY/MM',
                viewMode: 'month',
                onlySelectOnDate: false,
                autoClose: true,
                initialValue: !!$input.val(),
                initialValueType: 'persian',
                observer: true,
                timePicker: { enabled: false },
                toolbox: { submitButton: { enabled: false } }
            });
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
