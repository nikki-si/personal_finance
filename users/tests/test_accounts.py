import re
from email import policy
from email.parser import BytesParser

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse


def test_custom_user_hashes_password(owner, password):
    assert owner._meta.label == "users.User"
    assert owner.password != password
    assert owner.check_password(password)


def test_registration_creates_user_and_shows_success(client, db, django_user_model, password):
    response = client.post(reverse("users:register"), {
        "username": "new_user",
        "first_name": "Анна",
        "email": "New@example.test",
        "password1": password,
        "password2": password,
    })
    assert response.status_code == 302, response.context
    assert response.url == reverse("users:registration_done")
    assert client.get(response.url).status_code == 200
    user = django_user_model.objects.get(username="new_user")
    assert user.first_name == "Анна"
    assert user.email == "new@example.test"
    assert user.check_password(password)


def test_registration_rejects_duplicate_email(client, owner, password):
    response = client.post(reverse("users:register"), {
        "username": "new_user",
        "first_name": "Анна",
        "email": owner.email.upper(),
        "password1": password,
        "password2": password,
    })
    assert response.status_code == 200
    assert "email" in response.context["form"].errors


def test_login_logout_and_navigation(client, owner, password):
    home = reverse("homepage:index")
    login = reverse("users:login")
    logout = reverse("users:logout")
    assert "Регистрация" in client.get(home).text
    response = client.post(login, {"username": owner.username, "password": password, "next": home})
    assert response.url == home
    assert "Профиль (owner)" in client.get(home).text
    assert client.get(logout).status_code == 405
    assert client.post(logout).url == home
    assert "_auth_user_id" not in client.session
    assert "Регистрация" in client.get(home).text


def test_bad_password_does_not_log_in(client, owner):
    response = client.post(reverse("users:login"), {
        "username": owner.username, "password": "wrong-pass"
    })
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    assert "_auth_user_id" not in client.session


def test_profile_requires_login_and_keeps_username(client, db, owner):
    url = reverse("users:profile")
    assert client.get(url).status_code == 302
    client.force_login(owner)
    assert "username" not in client.get(url).context["form"].fields
    response = client.post(url, {
        "first_name": "Анна", "last_name": "Демо", "email": "new@example.test",
        "username": "edited",
    })
    assert response.url == url
    owner.refresh_from_db()
    assert owner.username == "owner"
    assert owner.get_full_name() == "Анна Демо"
    assert owner.email == "new@example.test"


def test_change_password_keeps_session(owner_client, owner, password):
    replacement = "Stronger-changed-97!"
    response = owner_client.post(reverse("users:password_change"), {
        "old_password": password,
        "new_password1": replacement,
        "new_password2": replacement,
    })
    assert response.url == reverse("users:password_change_done")
    owner.refresh_from_db()
    assert owner.check_password(replacement)
    assert owner_client.get(reverse("users:profile")).status_code == 200


def test_password_reset_email_and_single_use_token(client, owner, settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    settings.EMAIL_FILE_PATH = tmp_path / "emails"
    response = client.post(reverse("users:password_reset"), {"email": owner.email})
    assert response.url == reverse("users:password_reset_done")
    message_file, = settings.EMAIL_FILE_PATH.iterdir()
    message = BytesParser(policy=policy.default).parsebytes(
        message_file.read_bytes().split(b"\n" + b"-" * 79)[0]
    )
    assert message["To"] == owner.email
    text = message.get_content()
    token_url = re.search(r"http://testserver(/users/password/reset/\S+)", text).group(1)
    token_response = client.get(token_url)
    confirm_url = token_response.url
    assert "set-password" in confirm_url
    assert client.get(confirm_url).context["validlink"]
    response = client.post(confirm_url, {
        "new_password1": "A-recovered-example-78!", "new_password2": "A-recovered-example-78!",
    })
    assert response.url == reverse("users:password_reset_complete")
    owner.refresh_from_db()
    assert owner.check_password("A-recovered-example-78!")
    assert not client.get(token_url, follow=True).context["validlink"]


def test_group_permission_is_applied_and_revoked(owner_client, owner):
    permission = "transactions.archive_transaction"
    assert not owner.has_perm(permission)
    call_command("setup_finance_manager", username=owner.username)
    group = Group.objects.get(name="Менеджеры расходов")
    assert set(group.permissions.values_list("codename", flat=True)) == {
        "archive_transaction", "change_transaction", "view_transaction",
    }
    home = reverse("homepage:index")
    assert "Менеджер" in owner_client.get(home).text
    owner.groups.remove(group)
    assert "Менеджер" not in owner_client.get(home).text
