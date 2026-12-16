from django.db import migrations


def move_user_content_type(apps, schema_editor):
    content_types = apps.get_model("contenttypes", "ContentType").objects.using(
        schema_editor.connection.alias
    )
    if not content_types.filter(app_label="users", model="user").exists():
        content_types.filter(app_label="auth", model="user").update(app_label="users")


def restore_user_content_type(apps, schema_editor):
    content_types = apps.get_model("contenttypes", "ContentType").objects.using(
        schema_editor.connection.alias
    )
    if not content_types.filter(app_label="auth", model="user").exists():
        content_types.filter(app_label="users", model="user").update(app_label="auth")


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(move_user_content_type, restore_user_content_type),
    ]
