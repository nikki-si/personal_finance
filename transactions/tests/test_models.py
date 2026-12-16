from decimal import Decimal

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db.models import ProtectedError
from django.utils import timezone

from transactions.models import Transaction


def test_expense_and_relations(expense, owner, category):
    assert expense.pk
    assert expense.owner == owner
    assert expense.category == category
    assert expense.amount == Decimal("125.50")
    assert owner.transactions.get() == expense
    assert category.transactions.get() == expense
    assert str(expense) == "Продукты: 125.50 руб."


def test_archive_keeps_record_out_of_active_queryset(expense):
    expense.archive()
    expense.refresh_from_db()
    assert expense.is_archived
    assert Transaction.objects.archived().get() == expense
    assert not Transaction.objects.active().exists()


def test_queryset_scopes_owner_and_date(expense, other_owner, make_expense, owner):
    make_expense(owner=other_owner)
    assert Transaction.objects.for_owner(owner).created_on(timezone.localdate()).get() == expense
    assert not Transaction.objects.for_owner(AnonymousUser()).exists()


@pytest.mark.parametrize("relation", ["category", "owner"])
def test_expense_links_protect_related_records(expense, relation):
    with pytest.raises(ProtectedError):
        getattr(expense, relation).delete()
