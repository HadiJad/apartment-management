from django.conf import settings


def building(request):
    """Expose configurable building information to every template."""

    return {
        "building_name": settings.BUILDING_NAME,
        "building_card_number": settings.BUILDING_CARD_NUMBER,
        "building_card_owner": settings.BUILDING_CARD_OWNER,
    }
