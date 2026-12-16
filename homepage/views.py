from django.shortcuts import render
from django.views.generic import TemplateView

from finance_site.mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Главная"


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
