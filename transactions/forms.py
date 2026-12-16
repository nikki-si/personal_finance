from django import forms

from .models import Transaction


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("amount", "category", "description", "receipt")
        widgets = {
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0.01"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "receipt": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }
        labels = {
            "amount": "Сумма (руб.)",
            "category": "Категория",
            "description": "Описание",
            "receipt": "Чек (изображение)",
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Сумма должна быть больше нуля.")
        return amount


class TransactionFilterForm(forms.Form):
    q = forms.CharField(required=False)
    category = forms.IntegerField(required=False, min_value=1)
    date = forms.DateField(required=False, input_formats=["%Y-%m-%d"])
    sort = forms.CharField(required=False)
