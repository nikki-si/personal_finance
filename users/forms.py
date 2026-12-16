from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

from .models import User


class StyledFieldsMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class EmailValidationMixin:
    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Этот адрес электронной почты уже используется.")
        return email


class RegistrationForm(StyledFieldsMixin, EmailValidationMixin, UserCreationForm):
    email = forms.EmailField(label="Электронная почта")
    first_name = forms.CharField(label="Имя", max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "email")


class ProfileForm(StyledFieldsMixin, EmailValidationMixin, forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")


class LoginForm(StyledFieldsMixin, AuthenticationForm):
    pass


class ChangePasswordForm(StyledFieldsMixin, PasswordChangeForm):
    pass


class ResetPasswordForm(StyledFieldsMixin, PasswordResetForm):
    pass


class NewPasswordForm(StyledFieldsMixin, SetPasswordForm):
    pass
