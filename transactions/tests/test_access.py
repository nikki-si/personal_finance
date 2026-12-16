import pytest
from django.urls import reverse


def test_only_own_active_expenses_in_list(owner_client, expense, make_expense, other_owner):
    make_expense(owner=other_owner)
    make_expense(is_archived=True)
    make_expense(owner=None)
    response = owner_client.get(reverse("transactions:list"), {"sort": "amount"})
    assert list(response.context["page_obj"]) == [expense]


@pytest.mark.parametrize(("route", "verb"), [
    ("detail", "get"), ("update", "get"), ("update", "post"),
    ("delete", "get"), ("delete", "post"),
])
def test_foreign_expense_is_inaccessible(owner_client, make_expense, other_owner, route, verb):
    foreign = make_expense(owner=other_owner)
    response = getattr(owner_client, verb)(reverse(f"transactions:{route}", args=[foreign.pk]))
    assert response.status_code == 404
    foreign.refresh_from_db()
    assert not foreign.is_archived
    assert foreign.owner == other_owner


def test_foreign_receipt_cannot_be_read(owner_client, make_expense, other_owner, receipt_file):
    foreign = make_expense(owner=other_owner, receipt=receipt_file)
    assert owner_client.get(foreign.receipt.url).status_code == 404


def test_archived_receipt_cannot_be_read(owner_client, make_expense, receipt_file):
    expense = make_expense(receipt=receipt_file, is_archived=True)
    assert owner_client.get(expense.receipt.url).status_code == 404


def test_own_expense_can_be_viewed_and_archived(owner_client, expense):
    url = reverse("transactions:delete", args=[expense.pk])
    assert owner_client.post(url).status_code == 302
    expense.refresh_from_db()
    assert expense.is_archived
    assert owner_client.get(reverse("transactions:detail", args=[expense.pk])).status_code == 404
