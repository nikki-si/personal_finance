from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms import ProfileForm, RegistrationForm


class RegistrationView(CreateView):
    form_class = RegistrationForm
    template_name = "users/form.html"
    extra_context = {"title": "Регистрация", "submit_label": "Создать аккаунт"}
    success_url = reverse_lazy("users:registration_done")


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/form.html"
    extra_context = {"title": "Мой профиль", "submit_label": "Сохранить изменения"}
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user
