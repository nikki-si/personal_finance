from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("", views.TransactionListView.as_view(), name="list"),
    path("create/", views.TransactionCreateView.as_view(), name="create"),
    path("by-category/", views.transaction_by_category, name="by_category"),
    path("over/", views.transaction_over, name="over"),
    path("top/", views.transaction_top, name="top"),
    path("<int:pk>/", views.TransactionDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.TransactionUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.transaction_delete, name="delete"),
]
