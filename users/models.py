from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    # Use the same schema as Django's auth.User for existing local databases.
    id = models.AutoField(primary_key=True)

    def __str__(self):
        return self.get_full_name() or self.username

    class Meta:
        db_table = "auth_user"
        swappable = "AUTH_USER_MODEL"
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
