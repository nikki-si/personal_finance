from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Category, Transaction


class TransactionInline(admin.TabularInline):
    model = Transaction
    fields = ("amount", "description", "created_at")
    extra = 0
    can_delete = False
    readonly_fields = ("created_at",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "transactions_count")
    search_fields = ("name",)
    inlines = (TransactionInline,)

    @admin.display(description="Транзакций")
    def transactions_count(self, obj):
        return obj.transactions.count()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "amount", "category", "description", "created_at")
    list_display_links = ("id",)
    list_editable = ("amount",)
    readonly_fields = ("id", "created_at")
    list_filter = ("category", "created_at", "is_archived")
    search_fields = ("description", "category__name")
    list_select_related = ("category",)
    date_hierarchy = "created_at"
    list_per_page = 20
    actions = ("mark_description_empty",)

    @admin.action(description="Очистить описание у выбранных")
    def mark_description_empty(self, request, queryset):
        updated = queryset.update(description="")
        self.message_user(
            request,
            f"Очищено описаний: {updated}.",
            messages.SUCCESS,
        )


@admin.display(description="Транзакций")
def transactions_count(self, obj):
    return format_html('<b>{}</b>', obj.transactions.count())
