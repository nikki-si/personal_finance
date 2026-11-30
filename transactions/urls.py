from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("", views.transaction_list, name="list"),
    path("create/", views.transaction_create, name="create"),
    path("by-category/", views.transaction_by_category, name="by_category"),
    path("over/", views.transaction_over, name="over"),
    path("top/", views.transaction_top, name="top"),
    path("<int:pk>/", views.transaction_detail, name="detail"),
    path("<int:pk>/edit/", views.transaction_update, name="update"),
    path("<int:pk>/delete/", views.transaction_delete, name="delete"),
]
