export function autoFillCard(unitSelectId, cardInputId) {
    const unitSelect = document.getElementById(unitSelectId);
    const cardInput = document.getElementById(cardInputId);

    unitSelect.addEventListener('change', () => {
        const unitId = unitSelect.value;
        if (!unitId) return;

        fetch(`/ajax/unit-card/${unitId}/`)
            .then(res => res.json())
            .then(data => {
                cardInput.value = data.card_number || '';
            });
    });
}
