from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import BudgetForm
from .models import Budget


class UserOwnedQuerySetMixin:
    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class BudgetListView(LoginRequiredMixin, ListView):
    model = Budget
    template_name = "budgets/budget_list.html"
    context_object_name = "budgets"

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user).select_related(
            "category"
        )


class BudgetFormMixin:
    form_class = BudgetForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("budgets:budget_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Budget saved.")
        return super().form_valid(form)


class BudgetCreateView(LoginRequiredMixin, BudgetFormMixin, CreateView):
    pass


class BudgetUpdateView(
    LoginRequiredMixin,
    UserOwnedQuerySetMixin,
    BudgetFormMixin,
    UpdateView,
):
    model = Budget


class BudgetDeleteView(LoginRequiredMixin, UserOwnedQuerySetMixin, DeleteView):
    model = Budget
    template_name = "expenses/confirm_delete.html"
    success_url = reverse_lazy("budgets:budget_list")

    def form_valid(self, form):
        messages.success(self.request, "Budget deleted.")
        return super().form_valid(form)
