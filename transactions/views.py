from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from finance_site.mixins import DataMixin

from .forms import TransactionFilterForm, TransactionForm
from .models import Category, Transaction


class OwnedTransactionsMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().active().for_owner(self.request.user)


class TransactionListView(DataMixin, OwnedTransactionsMixin, ListView):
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
        queryset = super().get_queryset().select_related("category")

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


class TransactionDetailView(DataMixin, OwnedTransactionsMixin, DetailView):
    queryset = Transaction.objects.select_related("category")
    title_page = "Транзакция"

    def get_title(self):
        return f"{self.title_page} №{self.object.pk}"


class TransactionCreateView(DataMixin, LoginRequiredMixin, CreateView):
    form_class = TransactionForm
    template_name = "transactions/transaction_form.html"
    title_page = "Новая транзакция"
    success_url = reverse_lazy("transactions:list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class TransactionUpdateView(DataMixin, OwnedTransactionsMixin, UpdateView):
    model = Transaction
    form_class = TransactionForm
    template_name = "transactions/transaction_form.html"
    title_page = "Редактирование транзакции"

    def get_title(self):
        return f"{self.title_page} №{self.object.pk}"

    def get_success_url(self):
        return reverse("transactions:detail", args=[self.object.pk])


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction.objects.active().for_owner(request.user), pk=pk)
    if request.method == "POST":
        transaction.archive()
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"transaction": transaction},
    )


@never_cache
@login_required
@require_safe
def transaction_receipt(request, receipt_path):
    queryset = Transaction.objects.active().for_owner(request.user)
    transaction = queryset.filter(receipt=receipt_path).first()
    if transaction is None:
        raise Http404
    try:
        receipt = transaction.receipt.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    return FileResponse(receipt)


def transaction_by_category(request):
    category_name = request.GET.get("category", "").strip()
    transactions = Transaction.objects.none()
    if category_name:
        transactions = (
            Transaction.objects.active().for_owner(request.user).select_related("category")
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
            amount_value = Decimal(amount)
            if not amount_value.is_finite():
                raise InvalidOperation
        except InvalidOperation:
            error = "Введите корректное число."
        else:
            transactions = (
                Transaction.objects.active().for_owner(request.user).select_related("category")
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
        Transaction.objects.active().for_owner(request.user).select_related("category")
        .order_by("-amount")[:5]
    )
    return render(
        request, "transactions/transaction_top.html", {"transactions": transactions}
    )


def statistics_view(request):
    summary = Transaction.objects.active().for_owner(request.user).aggregate(
        total_count=Count("id"),
        total_amount=Sum("amount"),
        avg_amount=Avg("amount"),
        min_amount=Min("amount"),
        max_amount=Max("amount"),
    )
    categories = category_totals(request.user)

    return render(
        request,
        "stats/statistics.html",
        {"summary": summary, "categories": categories},
    )


def category_totals(user):
    categories = Category.objects.all()
    if user.is_authenticated:
        categories = categories.filter(
            transactions__owner=user,
            transactions__is_archived=False,
        )
    else:
        categories = categories.none()
    return categories.annotate(
        total=Sum("transactions__amount"),
        count=Count("transactions"),
    ).order_by("-total", "pk")


def expensive_categories(request):
    categories = category_totals(request.user).filter(total__gt=500)
    return render(
        request,
        "stats/expensive_categories.html",
        {"categories": categories},
    )
