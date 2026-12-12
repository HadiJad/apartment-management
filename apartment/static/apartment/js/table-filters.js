/* ============================================================
   Table column filters (Excel-like)
   ------------------------------------------------------------
   هر کنترل فیلتر با data-filter="name" به ستون مربوط وصل می‌شود.
   مقدار هر سلول در ردیف با data-filter-<name> قرار می‌گیرد.

   انواع مقایسه:
   - text   : جستجوی متنی (پیش‌فرض)
   - digits : مقایسه عددی/رقمی بدون جداکننده
   - date   : مقایسه تاریخ (نمایش شمسی یا ISO)
   - time   : مقایسه ساعت (HH:MM:SS)
   - select : تطابق کامل مقدار
   ============================================================ */
(function () {
    'use strict';

    function toLatinDigits(value) {
        return String(value || '')
            .replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); })
            .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); });
    }

    function normalizeText(value) {
        return toLatinDigits(value).toLowerCase().replace(/\s+/g, ' ').trim();
    }

    function normalizeDigits(value) {
        return toLatinDigits(value).replace(/[^0-9]/g, '');
    }

    function rowValue(row, name) {
        return row.getAttribute('data-filter-' + name) || '';
    }

    function matches(row, control) {
        var name = control.getAttribute('data-filter');
        var raw = control.value;
        if (!name || !raw) return true;

        var mode = control.getAttribute('data-match') || 'text';

        if (mode === 'digits') {
            return normalizeDigits(rowValue(row, name)).indexOf(normalizeDigits(raw)) !== -1;
        }
        if (mode === 'date') {
            var wanted = normalizeDigits(raw);
            var display = normalizeDigits(rowValue(row, name));
            var iso = normalizeDigits(rowValue(row, name + '-iso'));
            return display.indexOf(wanted) !== -1 || iso.indexOf(wanted) !== -1;
        }
        if (mode === 'time') {
            return normalizeDigits(rowValue(row, name)).indexOf(normalizeDigits(raw)) !== -1;
        }
        if (mode === 'select') {
            return rowValue(row, name) === raw;
        }
        return normalizeText(rowValue(row, name)).indexOf(normalizeText(raw)) !== -1;
    }

    window.initTableFilters = function (options) {
        options = options || {};
        var table = document.querySelector(options.table || '.filterable-table');
        if (!table) return null;

        var rows = Array.prototype.slice.call(
            table.querySelectorAll('tbody tr[data-filter-row]')
        );
        var controls = Array.prototype.slice.call(
            table.querySelectorAll('.table-filter-control')
        );
        var emptyRow = options.empty ? document.querySelector(options.empty) : null;

        function apply() {
            var visible = 0;
            rows.forEach(function (row) {
                var show = true;
                for (var i = 0; i < controls.length; i += 1) {
                    if (!matches(row, controls[i])) {
                        show = false;
                        break;
                    }
                }
                row.style.display = show ? '' : 'none';
                if (show) visible += 1;
            });
            if (emptyRow) {
                emptyRow.style.display = (visible === 0 && rows.length > 0) ? '' : 'none';
            }
        }

        controls.forEach(function (control) {
            // date / time / month pickerهای فارسی معمولاً فقط رویداد jQuery
            // «change» را منتشر می‌کنند، بنابراین علاوه بر رویدادهای بومی
            // از jQuery هم استفاده می‌کنیم تا فیلتر بلافاصله اعمال شود.
            if (window.jQuery) {
                window.jQuery(control).on('change input', apply);
            }
            if (control.tagName === 'SELECT') {
                control.addEventListener('change', apply);
            } else {
                control.addEventListener('input', apply);
                control.addEventListener('change', apply);
            }
        });

        var clearButton = table.querySelector('.table-filter-clear');
        if (clearButton) {
            clearButton.addEventListener('click', function () {
                controls.forEach(function (control) {
                    // پاک کردن مقدار داخلی date/month picker در صورت وجود
                    if (window.jQuery) {
                        try {
                            var picker = window.jQuery(control).data('datepicker');
                            if (picker && typeof picker.setValue === 'function') {
                                picker.setValue('');
                            }
                        } catch (error) { /* نادیده گرفتن */ }
                    }
                    control.value = '';
                });
                apply();
            });
        }

        return { apply: apply, clear: function () {
            controls.forEach(function (control) {
                if (window.jQuery) {
                    try {
                        var picker = window.jQuery(control).data('datepicker');
                        if (picker && typeof picker.setValue === 'function') {
                            picker.setValue('');
                        }
                    } catch (error) { /* نادیده گرفتن */ }
                }
                control.value = '';
            });
            apply();
        } };
    };
})();
