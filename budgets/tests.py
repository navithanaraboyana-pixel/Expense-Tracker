from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from expenses.models import Category

from .models import Budget


class BudgetCrudTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="alice",
            password="test-password-123",
        )
        self.other_user = user_model.objects.create_user(
            username="bob",
            password="test-password-123",
        )
        self.client.force_login(self.user)
        self.category = Category.objects.create(
            user=self.user,
            name="Food",
            category_type="expense",
        )

    def test_budget_create_update_list_and_delete(self):
        data = {
            "category": self.category.pk,
            "month": "2026-12-01",
            "monthly_limit": "400.00",
        }
        response = self.client.post(reverse("budgets:budget_create"), data)
        self.assertRedirects(response, reverse("budgets:budget_list"))
        budget = Budget.objects.get(user=self.user, category=self.category)

        list_response = self.client.get(reverse("budgets:budget_list"))
        self.assertContains(list_response, "Food")

        data["monthly_limit"] = "450.00"
        response = self.client.post(
            reverse("budgets:budget_update", args=[budget.pk]),
            data,
        )
        self.assertRedirects(response, reverse("budgets:budget_list"))
        budget.refresh_from_db()
        self.assertEqual(budget.monthly_limit, 450)

        response = self.client.post(
            reverse("budgets:budget_delete", args=[budget.pk])
        )
        self.assertRedirects(response, reverse("budgets:budget_list"))
        self.assertFalse(Budget.objects.filter(pk=budget.pk).exists())

    def test_users_cannot_access_another_users_budget(self):
        other_category = Category.objects.create(
            user=self.other_user,
            name="Other food",
            category_type="expense",
        )
        budget = Budget.objects.create(
            user=self.other_user,
            category=other_category,
            month=date(2026, 12, 1),
            monthly_limit="100.00",
        )
        response = self.client.get(
            reverse("budgets:budget_update", args=[budget.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_budget_requires_first_day_of_month(self):
        response = self.client.post(
            reverse("budgets:budget_create"),
            {
                "category": self.category.pk,
                "month": "2026-12-15",
                "monthly_limit": "400.00",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Budget.objects.filter(user=self.user).exists())
