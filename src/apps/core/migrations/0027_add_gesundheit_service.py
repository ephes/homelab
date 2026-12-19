"""Add the private dashboard link without changing an existing tile."""

from django.db import migrations

GESUNDHEIT = {
    "name": "Gesundheit",
    "description": "Personal health dashboard (sign-in required)",
    "url": "https://gesundheit.home.xn--wersdrfer-47a.de/",
    "icon": "fas fa-heart-pulse",
    "order": 46,
    "category": "Home & Documents",
}


def add_gesundheit(apps, schema_editor):
    Service = apps.get_model("core", "Service")
    Service.objects.using(schema_editor.connection.alias).get_or_create(name=GESUNDHEIT["name"], defaults=GESUNDHEIT)


class Migration(migrations.Migration):
    dependencies = [("core", "0026_assign_seed_service_categories")]
    operations = [migrations.RunPython(add_gesundheit, migrations.RunPython.noop)]
