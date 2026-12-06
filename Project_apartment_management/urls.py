"""
URL configuration for Project_apartment_management.
"""

from django.contrib import admin
from django.urls import include, path, re_path

from apartment.views import protected_media

urlpatterns = [
    path('admin/', admin.site.urls),
    # Private uploaded files (receipts / attachments) - login protected.
    re_path(r'^media/(?P<path>.*)$', protected_media, name='protected_media'),
    path('', include('apartment.urls')),
]
