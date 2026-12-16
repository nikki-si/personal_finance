import re
from decimal import Decimal
from html import unescape
from urllib.parse import parse_qs, urlsplit

import pytest
from django.test import Client
from django.urls import resolve, reverse
from django.utils import timezone

from transactions.models import Transaction
from transactions.views import (
    TransactionCreateView,
    TransactionDetailView,
    TransactionListView,
    TransactionUpdateView,
)


@pytest.mark.parametrize(("name", "arg", "expected"), [
    ("list", None, TransactionListView),
    ("create", None, TransactionCreateView),
    ("detail", 1, TransactionDetailView),
    ("update", 1, TransactionUpdateView),
])
def test_transaction_routes(name, arg, expected):
    url = reverse(f"transactions:{name}", args=[arg] if arg else [])
    assert resolve(url).func.view_class is expected


def test_list_paginates_and_preserves_filters(owner_client, make_expense, category):
    for amount in range(1, 8):
        make_expense(amount=amount, description="Дом & сад")
    params = {
        "q": "Дом & сад",
        "category": category.pk,
        "sort": "amount",
        "date": timezone.localdate().isoformat(),
    }
    url = reverse("transactions:list")
    response = owner_client.get(url, params)
    assert response.status_code == 200
    assert response.context["total_count"] == 7
    assert response.context["is_paginated"]
    assert [expense.amount for expense in response.context["page_obj"]] == [7, 6, 5, 4, 3]
    next_href = re.search(r'class="page-link" href="([^"]+)">Вперёд', response.text).group(1)
    query = parse_qs(urlsplit(unescape(next_href)).query)
    assert query == {key: [str(value)] for key, value in {**params, "page": 2}.items()}
    response = owner_client.get(url, {**params, "page": 2})
    assert [expense.amount for expense in response.context["page_obj"]] == [2, 1]
    assert owner_client.get(url, {**params, "page": 3}).status_code == 404


def test_empty_list_is_a_successful_page(owner_client):
    response = owner_client.get(reverse("transactions:list"))
    assert response.status_code == 200
    assert response.context["total_count"] == 0
    assert "Транзакции не найдены." in response.text


def test_detail_and_404(owner_client, expense):
    detail = reverse("transactions:detail", args=[expense.pk])
    response = owner_client.get(detail)
    assert response.status_code == 200
    assert response.context["transaction"] == expense
    assert response.context["title"] == f"Транзакция №{expense.pk}"
    missing = reverse("transactions:detail", args=[expense.pk + 100])
    assert owner_client.get(missing).status_code == 404


def test_create_assigns_owner_and_saves_receipt(
    owner_client, owner, other_owner, category, receipt_file
):
    response = owner_client.post(reverse("transactions:create"), {
        "category": category.pk,
        "amount": "90.55",
        "receipt": receipt_file,
        "owner": other_owner.pk,
    })
    assert response.status_code == 302, response.context
    assert response.url == reverse("transactions:list")
    expense = Transaction.objects.get()
    assert expense.owner == owner
    assert expense.amount == Decimal("90.55")
    receipt_response = owner_client.get(expense.receipt.url)
    assert receipt_response.status_code == 200
    assert receipt_response["Content-Type"] == "image/png"
    assert "no-store" in receipt_response["Cache-Control"]
    assert b"".join(receipt_response.streaming_content).startswith(b"\x89PNG")


def test_update_and_server_error(owner_client, expense):
    url = reverse("transactions:update", args=[expense.pk])
    assert owner_client.get(url).context["form"].instance == expense
    invalid = owner_client.post(url, {"category": expense.category_id, "amount": "-1"})
    assert invalid.status_code == 200
    assert "amount" in invalid.context["form"].errors
    expense.refresh_from_db()
    assert expense.amount == Decimal("125.50")
    valid = owner_client.post(url, {"category": expense.category_id, "amount": "30.00"})
    assert valid.url == reverse("transactions:detail", args=[expense.pk])
    expense.refresh_from_db()
    assert expense.amount == Decimal("30.00")


def test_archive_requires_post_and_csrf(owner, expense):
    client = Client(enforce_csrf_checks=True)
    client.force_login(owner)
    url = reverse("transactions:delete", args=[expense.pk])
    assert client.get(url).status_code == 200
    assert Transaction.objects.active().get() == expense
    assert client.post(url).status_code == 403
    assert Transaction.objects.active().get() == expense
    token = client.cookies["csrftoken"].value
    assert client.post(url, {"csrfmiddlewaretoken": token}).status_code == 302
    assert Transaction.objects.archived().get() == expense


@pytest.mark.parametrize(("name", "args"), [
    ("list", []), ("create", []), ("detail", [1]), ("update", [1]), ("delete", [1]),
])
def test_guest_redirects_to_login(client, db, name, args):
    url = reverse(f"transactions:{name}", args=args)
    response = client.get(url)
    assert response.status_code == 302
    redirect = urlsplit(response.url)
    assert redirect.path == reverse("users:login")
    assert parse_qs(redirect.query) == {"next": [url]}


@pytest.mark.parametrize("amount", ["abc", "nan", "inf", "-Infinity"])
def test_invalid_amount_threshold_returns_form_error(owner_client, amount):
    response = owner_client.get(reverse("transactions:over"), {"amount": amount})
    assert response.status_code == 200
    assert response.context["error"] == "Введите корректное число."
