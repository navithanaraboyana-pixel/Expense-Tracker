from django import forms

from .models import Category, Transaction


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "category_type", "color"]
        widgets = {
            "color": forms.TextInput(attrs={"type": "color"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        category_type = cleaned_data.get("category_type")
        if self.user is not None and name and category_type:
            duplicate = Category.objects.filter(
                user=self.user,
                name__iexact=name,
                category_type=category_type,
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error(
                    "name",
                    "You already have a category with this name and type.",
                )
        if (
            self.instance.pk
            and category_type
            and category_type != self.instance.category_type
            and self.instance.transactions.exists()
        ):
            self.add_error(
                "category_type",
                "A category used by transactions cannot change type.",
            )
        return cleaned_data


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = [
            "transaction_type",
            "category",
            "title",
            "amount",
            "transaction_date",
            "notes",
        ]
        widgets = {
            "transaction_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["category"].queryset = Category.objects.filter(user=user)

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        transaction_type = cleaned_data.get("transaction_type")
        if (
            category is not None
            and transaction_type is not None
            and category.category_type != transaction_type
        ):
            self.add_error(
                "category",
                "Choose a category whose type matches the transaction type.",
            )
        return cleaned_data