from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from transactions.models import Transaction


class Command(BaseCommand):
    help = "Назначает владельца старым расходам, у которых его ещё нет."

    def add_arguments(self, parser):
        parser.add_argument("username", help="Логин владельца.")

    def handle(self, *args, **options):
        users = get_user_model()
        try:
            owner = users.objects.get(username=options["username"])
        except users.DoesNotExist as error:
            raise CommandError("Пользователь с таким логином не найден.") from error

        count = Transaction.objects.filter(owner__isnull=True).update(owner=owner)
        self.stdout.write(self.style.SUCCESS(f"Назначен владелец: {count} записей."))
