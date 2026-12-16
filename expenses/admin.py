from django.contrib import admin

from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "category_type", "user", "created_at")
    list_filter = ("category_type",)
    search_fields = ("name", "user__username")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "transaction_type",
        "category",
        "amount",
        "transaction_date",
    )
    list_filter = ("transaction_type", "transaction_date", "category")
    search_fields = ("title", "notes", "user__username")
    date_hierarchy = "transaction_date"
