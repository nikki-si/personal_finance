from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from transactions.models import Category, Transaction


@pytest.fixture
def password():
    return "A-strong-example-24!"


@pytest.fixture
def owner(db, django_user_model, password):
    return django_user_model.objects.create_user("owner", "owner@example.test", password)


@pytest.fixture
def other_owner(db, django_user_model, password):
    return django_user_model.objects.create_user("other", "other@example.test", password)


@pytest.fixture
def category(db):
    return Category.objects.create(name="Продукты")


@pytest.fixture
def make_expense(owner, category):
    def create(**fields):
        defaults = {
            "owner": owner,
            "category": category,
            "amount": Decimal("125.50"),
            "description": "Еженедельная покупка",
        }
        defaults.update(fields)
        return Transaction.objects.create(**defaults)

    return create


@pytest.fixture
def expense(make_expense):
    return make_expense()


@pytest.fixture
def owner_client(client, owner):
    client.force_login(owner)
    return client


@pytest.fixture
def receipt_file(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    image = BytesIO()
    Image.new("RGB", (4, 4), "white").save(image, format="PNG")
    return SimpleUploadedFile("receipt.png", image.getvalue(), content_type="image/png")
