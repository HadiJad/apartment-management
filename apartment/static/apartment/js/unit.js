// static/apartment/js/unit.js

export function autoFillCard(selectId, inputId) {
    const unitSelect = document.getElementById(selectId);
    const cardInput = document.getElementById(inputId);

    if (!unitSelect || !cardInput) return;

    function fetchCardNumber() {
        const unitId = unitSelect.value;
        
        // اگر گزینه‌ای انتخاب نشده بود، فیلد کارت را خالی کن
        if (!unitId) {
            cardInput.value = '';
            return;
        }

        // ارسال درخواست به مسیری که در urls.py تعریف کردی
        fetch(`/ajax/unit-card/${unitId}/`)
            .then(response => {
                if (!response.ok) throw new Error('خطا در دریافت اطلاعات دیتابیس');
                return response.json();
            })
            .then(data => {
                // قرار دادن شماره کارت در اینپوت مربوطه
                cardInput.value = data.card_number ? data.card_number : '';
            })
            .catch(error => {
                console.error('Error:', error);
                cardInput.value = '';
            });
    }

    // گوش دادن به تغییرات منوی کشویی واحد مربوطه
    unitSelect.addEventListener('change', fetchCardNumber);

    // اگر از قبل مقداری انتخاب شده بود (مثلاً برای کاربر عادی) همان لحظه اجرا شود
    if (unitSelect.value) {
        fetchCardNumber();
    }
}
