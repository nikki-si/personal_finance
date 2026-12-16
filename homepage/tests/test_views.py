from django.urls import resolve, reverse

from homepage.views import HomeView


def test_home_uses_template_view(client):
    url = reverse("homepage:index")
    assert url == "/"
    assert resolve(url).func.view_class is HomeView
    response = client.get(url)
    assert response.status_code == 200
    assert response.context["title"] == "Главная"
    assert "homepage/index.html" in [template.name for template in response.templates]


def test_custom_404(client, settings):
    settings.DEBUG = False
    response = client.get("/does-not-exist/")
    assert response.status_code == 404
    assert "404.html" in [template.name for template in response.templates]
