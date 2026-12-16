from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class FinanceUserAdmin(UserAdmin):
    list_display = ("id", "username", "first_name", "last_name", "email", "is_staff", "is_active")
    list_display_links = ("id", "username")
    ordering = ("username",)
    list_per_page = 20
