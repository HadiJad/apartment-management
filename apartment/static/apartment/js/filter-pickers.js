/* ============================================================
   باز کردن date picker / month picker در ردیف فیلتر جدول‌ها
   ------------------------------------------------------------
   - فارسی: تقویم جلالی با persianDatepicker
   - انگلیسی: تاریخ‌ها با input type=date بومی (i18n.js) و
     انتخاب سال/ماه با همان کتابخانه در حالت میلادی نمایش داده می‌شود
     تا در همه مرورگرها (حتی مرورگرهایی که type=month را پشتیبانی
     نمی‌کنند) پیکر سال/ماه باز شود.
   ============================================================ */
(function () {
    'use strict';

    function init() {
        if (!window.jQuery || !window.jQuery.fn.persianDatepicker) return;

        var isFa = !window.AP_I18N || window.AP_I18N.isFa;

        // پس از انتخاب تاریخ، کتابخانه فقط مقدار input را تغییر می‌دهد و
        // رویداد change را منتشر نمی‌کند؛ بنابراین فیلتر جدول اعمال نمی‌شد.
        // اینجا به‌صورت دستی رویداد change را ارسال می‌کنیم.
        function notifyChange($input) {
            $input.trigger('change');
        }

        if (isFa) {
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
                    toolbox: { submitButton: { enabled: false } },
                    onSelect: function () { notifyChange($input); }
                });
            });
        }

        $('.table-filter-row input[data-month-input]').each(function () {
            var $input = $(this);
            if ($input.data('datepicker')) return;

            var options = {
                format: 'YYYY/MM',
                viewMode: 'month',
                // فقط سال و ماه انتخاب شود و نمای روز نمایش داده نشود
                dayPicker: { enabled: false },
                onlySelectOnDate: false,
                autoClose: true,
                initialValue: !!$input.val(),
                observer: true,
                timePicker: { enabled: false },
                toolbox: { submitButton: { enabled: false } },
                onSelect: function () { notifyChange($input); }
            };

            if (isFa) {
                options.initialValueType = 'persian';
            } else {
                // پیکر میلادی فقط سال و ماه
                options.calendarType = 'gregorian';
                options.calendar = { gregorian: { locale: 'en' } };
                options.persianDigit = false;
                options.initialValueType = 'gregorian';
            }

            $input.persianDatepicker(options);
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
