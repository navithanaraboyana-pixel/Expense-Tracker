from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from expenses.models import Category


class Budget(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    month = models.DateField(help_text="Use the first day of the budget month.")
    monthly_limit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-month", "category__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "category", "month"],
                name="unique_monthly_budget_per_category",
            ),
            models.CheckConstraint(
                condition=Q(monthly_limit__gt=0),
                name="budget_limit_must_be_positive",
            ),
        ]

    def __str__(self):
        return f"{self.category.name} budget for {self.month:%Y-%m}"
