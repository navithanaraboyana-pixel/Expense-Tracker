from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, Transaction


class ExpenseCrudTests(TestCase):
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

    def test_category_create_update_and_delete(self):
        response = self.client.post(
            reverse("expenses:category_create"),
            {"name": "Travel", "category_type": "expense", "color": "#123456"},
        )
        self.assertRedirects(response, reverse("expenses:category_list"))
        category = Category.objects.get(user=self.user, name="Travel")

        response = self.client.post(
            reverse("expenses:category_update", args=[category.pk]),
            {"name": "Trips", "category_type": "expense", "color": "#123456"},
        )
        self.assertRedirects(response, reverse("expenses:category_list"))
        category.refresh_from_db()
        self.assertEqual(category.name, "Trips")

        response = self.client.post(
            reverse("expenses:category_delete", args=[category.pk])
        )
        self.assertRedirects(response, reverse("expenses:category_list"))
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_transaction_create_update_list_and_delete(self):
        data = {
            "transaction_type": "expense",
            "category": self.category.pk,
            "title": "Lunch",
            "amount": "12.50",
            "transaction_date": "2026-12-15",
            "notes": "Work lunch",
        }
        response = self.client.post(reverse("expenses:transaction_create"), data)
        self.assertRedirects(response, reverse("expenses:transaction_list"))
        transaction = Transaction.objects.get(user=self.user, title="Lunch")

        list_response = self.client.get(reverse("expenses:transaction_list"))
        self.assertContains(list_response, "Lunch")

        data["title"] = "Dinner"
        response = self.client.post(
            reverse("expenses:transaction_update", args=[transaction.pk]),
            data,
        )
        self.assertRedirects(response, reverse("expenses:transaction_list"))
        transaction.refresh_from_db()
        self.assertEqual(transaction.title, "Dinner")

        response = self.client.post(
            reverse("expenses:transaction_delete", args=[transaction.pk])
        )
        self.assertRedirects(response, reverse("expenses:transaction_list"))
        self.assertFalse(Transaction.objects.filter(pk=transaction.pk).exists())

    def test_users_cannot_access_another_users_transaction(self):
        transaction = Transaction.objects.create(
            user=self.other_user,
            category=Category.objects.create(
                user=self.other_user,
                name="Other food",
                category_type="expense",
            ),
            transaction_type="expense",
            title="Private",
            amount="20.00",
            transaction_date="2026-12-15",
        )
        response = self.client.get(
            reverse("expenses:transaction_update", args=[transaction.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_transaction_category_must_match_type(self):
        response = self.client.post(
            reverse("expenses:transaction_create"),
            {
                "transaction_type": "income",
                "category": self.category.pk,
                "title": "Incorrect category",
                "amount": "5.00",
                "transaction_date": "2026-12-15",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Transaction.objects.filter(title="Incorrect category").exists()
        )

    def test_category_in_use_is_not_deleted(self):
        Transaction.objects.create(
            user=self.user,
            category=self.category,
            transaction_type="expense",
            title="Groceries",
            amount="25.00",
            transaction_date="2026-12-15",
        )
        response = self.client.post(
            reverse("expenses:category_delete", args=[self.category.pk])
        )
        self.assertRedirects(response, reverse("expenses:category_list"))
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
