from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from finance_site.mixins import DataMixin

from .forms import TransactionFilterForm, TransactionForm
from .models import Category, Transaction


class TransactionListView(DataMixin, ListView):
    model = Transaction
    title_page = "Транзакции"
    paginate_by = DataMixin.paginate_by
    sort_fields = {
        "date": "-created_at",
        "amount": "-amount",
        "category": "category__name",
    }

    def get_queryset(self):
        self.filters = TransactionFilterForm(self.request.GET)
        self.filters.is_valid()
        filters = self.filters.cleaned_data
        queryset = Transaction.objects.active().select_related("category")

        if query := filters.get("q"):
            queryset = queryset.filter(
                Q(description__icontains=query) | Q(category__name__icontains=query)
            )
        if category := filters.get("category"):
            queryset = queryset.filter(category_id=category)
        if date := filters.get("date"):
            queryset = queryset.created_on(date)

        ordering = self.sort_fields.get(filters.get("sort"), self.sort_fields["date"])
        return queryset.order_by(ordering, "pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            filters=self.filters,
            categories=Category.objects.all(),
            q=self.filters.cleaned_data.get("q", ""),
            selected_category=self.filters.cleaned_data.get("category"),
            selected_date=self.request.GET.get("date", ""),
            sort=self.filters.cleaned_data.get("sort") or "date",
            total_count=context["paginator"].count,
        )
        return context


class TransactionDetailView(DataMixin, DetailView):
    queryset = Transaction.objects.active().select_related("category")
    title_page = "Транзакция"

    def get_title(self):
        return f"{self.title_page} №{self.object.pk}"


class TransactionCreateView(DataMixin, CreateView):
    form_class = TransactionForm
    template_name = "transactions/transaction_form.html"
    title_page = "Новая транзакция"
    success_url = reverse_lazy("transactions:list")


class TransactionUpdateView(DataMixin, UpdateView):
    queryset = Transaction.objects.active()
    form_class = TransactionForm
    template_name = "transactions/transaction_form.html"
    title_page = "Редактирование транзакции"

    def get_title(self):
        return f"{self.title_page} №{self.object.pk}"

    def get_success_url(self):
        return reverse("transactions:detail", args=[self.object.pk])


@require_http_methods(["GET", "HEAD", "POST"])
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction.objects.active(), pk=pk)
    if request.method == "POST":
        transaction.archive()
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"transaction": transaction},
    )


def transaction_by_category(request):
    category_name = request.GET.get("category", "").strip()
    transactions = Transaction.objects.none()
    if category_name:
        transactions = (
            Transaction.objects.active().select_related("category")
            .filter(category__name__iexact=category_name)
            .order_by("-amount")
        )
    return render(
        request,
        "transactions/transaction_by_category.html",
        {"transactions": transactions, "category": category_name},
    )


def transaction_over(request):
    amount = request.GET.get("amount", "").strip()
    transactions = Transaction.objects.none()
    error = None
    if amount:
        try:
            amount_value = float(amount)
        except ValueError:
            error = "Введите корректное число."
        else:
            transactions = (
                Transaction.objects.active().select_related("category")
                .filter(amount__gt=amount_value)
                .order_by("-amount")
            )
    return render(
        request,
        "transactions/transaction_over.html",
        {"transactions": transactions, "amount": amount, "error": error},
    )


def transaction_top(request):
    transactions = (
        Transaction.objects.active().select_related("category")
        .order_by("-amount")[:5]
    )
    return render(
        request, "transactions/transaction_top.html", {"transactions": transactions}
    )


def statistics_view(request):
    summary = Transaction.objects.active().aggregate(
        total_count=Count("id"),
        total_amount=Sum("amount"),
        avg_amount=Avg("amount"),
        min_amount=Min("amount"),
        max_amount=Max("amount"),
    )
    # Суммы по категориям через annotate
    categories = Category.objects.annotate(
        total=Sum("transactions__amount", filter=Q(transactions__is_archived=False)),
        count=Count("transactions", filter=Q(transactions__is_archived=False)),
    ).order_by("-total")

    return render(
        request,
        "stats/statistics.html",
        {"summary": summary, "categories": categories},
    )


def expensive_categories(request):
    categories = (
        Category.objects.annotate(
            total=Sum("transactions__amount", filter=Q(transactions__is_archived=False))
        )
        .filter(total__gt=500)
        .order_by("-total")
    )
    return render(
        request,
        "stats/expensive_categories.html",
        {"categories": categories},
    )
