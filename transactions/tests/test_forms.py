from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from transactions.forms import TransactionFilterForm, TransactionForm
from transactions.models import Transaction


@pytest.mark.parametrize("amount", ["0", "-1", "", "abc", "1.999", "123456789.00"])
def test_rejects_invalid_expense_amount(category, amount):
    form = TransactionForm({"category": category.pk, "amount": amount})
    assert not form.is_valid()
    assert "amount" in form.errors


def test_valid_form_can_be_saved_with_an_owner(category, owner):
    form = TransactionForm({"category": category.pk, "amount": "40.50"})
    assert form.is_valid(), form.errors
    form.instance.owner = owner
    result = form.save()
    assert result.amount == Decimal("40.50")
    assert result.owner == owner


def test_unchanged_expense_can_be_edited(expense):
    form = TransactionForm(
        {"category": expense.category_id, "amount": "125.50", "description": "Новое описание"},
        instance=expense,
    )
    assert form.is_valid(), form.errors
    assert form.save().pk == expense.pk
    assert Transaction.objects.count() == 1
    assert Transaction.objects.get().description == "Новое описание"


def test_invalid_receipt_is_rejected(category):
    error_file = SimpleUploadedFile("receipt.png", b"not an image", content_type="image/png")
    form = TransactionForm({"category": category.pk, "amount": "10.00"}, {"receipt": error_file})
    assert not form.is_valid()
    assert "receipt" in form.errors


def test_filter_form_checks_date():
    form = TransactionFilterForm({"date": "2026-02-31"})
    assert not form.is_valid()
    assert "date" in form.errors
