function initJalaliDate(elementSelector) {
    /* در حالت زبان انگلیسی، تقویم میلادی و input type=date استفاده می‌شود */
    if (document.documentElement.getAttribute('data-active-language') !== 'fa') {
        return;
    }

    var $element = $(elementSelector);
    if ($element.length === 0) return;

    var existingValue = $element.val() ? $element.val().trim() : "";

    if (existingValue !== "") {
        // --- EDIT OR FILTER PAGE LOGIC (Existing Value Present) ---
        try {
            var table = { "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9" };
            var cleanValue = existingValue.replace(/[۰-۹]/g, function (d) { return table[d]; }).replace(/-/g, '/');
            
            var dateParts = cleanValue.split('/');
            var year = parseInt(dateParts[0], 10);
            var month = parseInt(dateParts[1], 10);
            var day = parseInt(dateParts[2], 10);

            var pDate = new persianDate([year, month, day]);

            $element.persianDatepicker({
                format: 'YYYY/MM/DD',
                autoClose: true,
                initialValue: true,
                initialValueType: 'persian',
                observer: true,
                timePicker: { enabled: false },
                toolbox: { submitButton: { enabled: false } }
            });

            if ($element.data('datepicker')) {
                $element.data('datepicker').setDate(pDate.valueOf());
            }
        } catch (e) {
            console.error("Error parsing Jalali date string:", e);
            $element.persianDatepicker({
                format: 'YYYY/MM/DD',
                autoClose: true,
                initialValue: false,
                observer: true,
                timePicker: { enabled: false },
                toolbox: { submitButton: { enabled: false } }
            });
            $element.val(existingValue);
        }
    } else {
        // --- CREATE PAGE LOGIC (Set Today Automatically only if empty) ---
        var todayJalali = new persianDate().format('YYYY/MM/DD');
        $element.val(todayJalali);

        $element.persianDatepicker({
            format: 'YYYY/MM/DD',
            autoClose: true,
            initialValue: true,
            initialValueType: 'jalali',
            observer: true,
            timePicker: { enabled: false },
            toolbox: { submitButton: { enabled: false } }
        });
    }
}
