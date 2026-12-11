export function formatRialInput(inputId, tomanOutputId) {
    const input = document.getElementById(inputId);
    const tomanOutput = document.getElementById(tomanOutputId);

    input.addEventListener('input', () => {
        let value = input.value.replace(/,/g, '').replace(/\D/g, '');
        if (!value) {
            input.value = '';
            tomanOutput.innerText = '';
            return;
        }

        input.value = value.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        tomanOutput.innerText = (parseInt(value) / 10).toLocaleString() + ' تومان';
    });
}
