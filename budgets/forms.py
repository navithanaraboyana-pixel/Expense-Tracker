from django import forms

from expenses.models import Category

from .models import Budget


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["category", "month", "monthly_limit"]
        widgets = {
            "month": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["category"].queryset = Category.objects.filter(
                user=user,
                category_type="expense",
            )

    def clean_month(self):
        month = self.cleaned_data["month"]
        if month.day != 1:
            raise forms.ValidationError(
                "Enter the first day of the month (for example, 2026-12-01)."
            )
        return month

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        month = cleaned_data.get("month")
        if category is not None and category.category_type != "expense":
            self.add_error("category", "Budgets can only use expense categories.")
        if self.user is not None and category is not None and month is not None:
            duplicate = Budget.objects.filter(
                user=self.user,
                category=category,
                month=month,
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error(
                    "month",
                    "A budget already exists for this category and month.",
                )
        return cleaned_data