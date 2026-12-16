from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import ProtectedError
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import CategoryForm, TransactionForm
from .models import Category, Transaction


class UserOwnedQuerySetMixin:
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class TransactionListView(LoginRequiredMixin, ListView):
    model = Transaction
    template_name = "expenses/transaction_list.html"
    context_object_name = "transactions"
    paginate_by = 20

    def get_queryset(self):
        queryset = Transaction.objects.filter(
            user=self.request.user
        ).select_related("category")
        transaction_type = self.request.GET.get("type")
        category_id = self.request.GET.get("category")
        search = self.request.GET.get("q", "").strip()
        if transaction_type in {"income", "expense"}:
            queryset = queryset.filter(transaction_type=transaction_type)
        if category_id and category_id.isdigit():
            queryset = queryset.filter(category_id=category_id)
        if search:
            queryset = queryset.filter(title__icontains=search)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(user=self.request.user)
        return context


class TransactionFormMixin:
    form_class = TransactionForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("expenses:transaction_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        transaction_type = self.request.GET.get("type")
        if transaction_type in {"income", "expense"}:
            initial["transaction_type"] = transaction_type
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Transaction saved.")
        return super().form_valid(form)


class TransactionCreateView(LoginRequiredMixin, TransactionFormMixin, CreateView):
    pass


class TransactionUpdateView(
    LoginRequiredMixin,
    UserOwnedQuerySetMixin,
    TransactionFormMixin,
    UpdateView,
):
    model = Transaction


class TransactionDeleteView(LoginRequiredMixin, UserOwnedQuerySetMixin, DeleteView):
    model = Transaction
    template_name = "expenses/confirm_delete.html"
    success_url = reverse_lazy("expenses:transaction_list")

    def form_valid(self, form):
        messages.success(self.request, "Transaction deleted.")
        return super().form_valid(form)


class CategoryListView(LoginRequiredMixin, ListView):
    model = Category
    template_name = "expenses/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)


class CategoryFormMixin:
    form_class = CategoryForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("expenses:category_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Category saved.")
        return super().form_valid(form)


class CategoryCreateView(LoginRequiredMixin, CategoryFormMixin, CreateView):
    pass


class CategoryUpdateView(
    LoginRequiredMixin,
    UserOwnedQuerySetMixin,
    CategoryFormMixin,
    UpdateView,
):
    model = Category


class CategoryDeleteView(LoginRequiredMixin, UserOwnedQuerySetMixin, DeleteView):
    model = Category
    template_name = "expenses/confirm_delete.html"
    success_url = reverse_lazy("expenses:category_list")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "This category is used by transactions and cannot be deleted.",
            )
            return HttpResponseRedirect(self.get_success_url())
        messages.success(self.request, "Category deleted.")
        return response
