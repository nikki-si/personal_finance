from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название категории")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]


class TransactionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_archived=False)

    def archived(self):
        return self.filter(is_archived=True)

    def for_owner(self, user):
        if not user.is_authenticated:
            return self.none()
        return self.filter(owner=user)

    def created_on(self, date):
        return self.filter(created_at__date=date)


class Transaction(models.Model):
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Сумма"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name="Категория",
    )
    description = models.CharField(
        max_length=200, blank=True, verbose_name="Описание"
    )
    receipt = models.ImageField(
        upload_to="receipts/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name="Чек (изображение)",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name="Владелец",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False, verbose_name="В архиве")

    objects = TransactionQuerySet.as_manager()

    def archive(self):
        self.is_archived = True
        self.save(update_fields=["is_archived"])

    def __str__(self):
        return f"{self.category.name}: {self.amount} руб."

    class Meta:
        verbose_name = "Транзакция"
        verbose_name_plural = "Транзакции"
        ordering = ["-created_at"]
        permissions = [("archive_transaction", "Может архивировать расходы в админ-панели")]
