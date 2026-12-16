from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from transactions.views import transaction_receipt

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("media/<path:receipt_path>", transaction_receipt, name="receipt"),
    path("", include("homepage.urls")),
    path("transactions/", include("transactions.urls")),
    path("stats/", include("stats.urls")),
]

handler404 = "homepage.views.page_not_found"

if settings.DEBUG:
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]
