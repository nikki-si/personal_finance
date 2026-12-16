from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Создаёт группу менеджеров расходов и при необходимости добавляет пользователя."

    def add_arguments(self, parser):
        parser.add_argument("--username", help="Логин пользователя для добавления в группу.")

    @transaction.atomic
    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model

        codenames = ("view_transaction", "change_transaction", "archive_transaction")
        permissions = list(Permission.objects.filter(
            content_type__app_label="transactions",
            content_type__model="transaction",
            codename__in=codenames,
        ))
        if len(permissions) != len(codenames):
            raise CommandError("Сначала примените миграции.")

        group, _ = Group.objects.get_or_create(name="Менеджеры расходов")
        group.permissions.add(*permissions)
        if username := options["username"]:
            try:
                user = get_user_model().objects.get(username=username)
            except get_user_model().DoesNotExist as error:
                raise CommandError(f"Пользователь {username} не найден.") from error
            group.user_set.add(user)
        self.stdout.write(self.style.SUCCESS(group.name))
