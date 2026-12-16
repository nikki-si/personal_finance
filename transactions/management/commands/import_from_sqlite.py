import sqlite3
from contextlib import closing
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from transactions.models import Category, Transaction

SOURCE_DB = Path("data/finance.sqlite")


class Command(BaseCommand):
    help = "Импортирует данные из data/finance.sqlite для выбранного пользователя."

    def add_arguments(self, parser):
        parser.add_argument("--owner", required=True, help="Логин владельца расходов.")

    @transaction.atomic
    def handle(self, *args, **options):
        if not SOURCE_DB.is_file():
            raise CommandError(f"Нет файла {SOURCE_DB}")

        users = get_user_model()
        try:
            owner = users.objects.get(username=options["owner"])
        except users.DoesNotExist as error:
            raise CommandError("Пользователь с таким логином не найден.") from error

        with closing(sqlite3.connect(SOURCE_DB)) as connection:
            connection.row_factory = sqlite3.Row
            categories = connection.execute("SELECT id, name FROM categories").fetchall()
            rows = connection.execute(
                "SELECT id, amount, category_id, description FROM transactions"
            ).fetchall()

        collisions = Transaction.objects.filter(
            pk__in=[row["id"] for row in rows], owner__isnull=False
        ).exclude(owner=owner)
        if collisions.exists():
            raise CommandError("В исходных данных есть идентификаторы чужих расходов.")

        for row in categories:
            Category.objects.update_or_create(pk=row["id"], defaults={"name": row["name"]})

        for row in rows:
            Transaction.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "amount": row["amount"],
                    "category_id": row["category_id"],
                    "description": row["description"] or "",
                    "owner": owner,
                },
            )

        self.stdout.write(f"Категорий: {len(categories)}")
        self.stdout.write(f"Транзакций: {len(rows)}")
        self.stdout.write(self.style.SUCCESS("Импорт завершён"))
