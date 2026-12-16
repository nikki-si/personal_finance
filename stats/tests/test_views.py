from decimal import Decimal

import pytest
from django.urls import reverse


def test_statistics_only_counts_own_active_entries(
    owner_client, expense, make_expense, other_owner
):
    make_expense(owner=other_owner, amount=7777)
    make_expense(is_archived=True, amount=3333)
    response = owner_client.get(reverse("stats:statistics"))
    assert response.status_code == 200
    assert response.context["summary"]["total_count"] == 1
    assert response.context["summary"]["total_amount"] == expense.amount
    category, = response.context["categories"]
    assert category.total == expense.amount
    assert category.count == 1


def test_expensive_categories_use_only_own_expenses(owner_client, make_expense, other_owner):
    foreign = make_expense(owner=other_owner, amount=2000)
    url = reverse("stats:expensive")
    assert not list(owner_client.get(url).context["categories"])
    make_expense(amount=625)
    category, = owner_client.get(url).context["categories"]
    assert category.pk == foreign.category_id
    assert category.total == Decimal("625")


@pytest.mark.parametrize("route", ["statistics", "expensive"])
def test_statistics_renders_for_guests_without_expense_data(client, expense, route):
    response = client.get(reverse(f"stats:{route}"))
    assert response.status_code == 200
    assert not list(response.context["categories"])


@pytest.mark.parametrize(("route", "params"), [
    ("top", {}), ("by_category", {"category": "Продукты"}), ("over", {"amount": "10"}),
])
def test_related_pages_keep_expenses_private(
    owner_client, expense, make_expense, other_owner, route, params
):
    make_expense(owner=other_owner, amount=2000)
    make_expense(is_archived=True, amount=3333)
    response = owner_client.get(reverse(f"transactions:{route}"), params)
    assert response.status_code == 200
    assert list(response.context["transactions"]) == [expense]
