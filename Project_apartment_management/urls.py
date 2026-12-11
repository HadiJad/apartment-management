"""
URL configuration for Project_apartment_management project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve as media_serve


urlpatterns = [
    path('admin/', admin.site.urls),

    # تغییر زبان از طریق فرم‌های سراسری (Farsi / English)
    path('i18n/', include('django.conf.urls.i18n')),

    path('', include('apartment.urls')),

    # سرو فایل‌های رسانه در حالت اجرای واقعی (gunicorn/whitenoise)
    re_path(
        r'^media/(?P<path>.*)$',
        media_serve,
        {'document_root': settings.MEDIA_ROOT},
    ),
]

# فایل‌های رسانه (تصاویر رسیدها، فاکتورها و ...) در حالت توسعه
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
