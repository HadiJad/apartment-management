from django import forms


class PersianTimeWidget(forms.TextInput):
    """
    Read-only text input that opens the Persian 24-hour time picker.
    Stores/receives plain "HH:MM" (24h) — identical to Django TimeField default.
    """
    template_name = "django/forms/widgets/text.html"

    def __init__(self, attrs=None):
        base = {"class": "js-persian-time", "readonly": True,
                "placeholder": "انتخاب ساعت", "dir": "ltr"}
        if attrs:
            base.update(attrs)
        super().__init__(base)

    @property
    def media(self):
        return forms.Media(
            css={"all": ("persian-timepicker/persian-timepicker.css",)},
            js=("persian-timepicker/persian-timepicker.js",),
        )
