"""Add the link to the private application tool without changing an existing tile."""

from django.db import migrations

BEWERBUNGEN = {
    "name": "Bewerbungen",
    "description": "Applications for freelance projects (sign-in required)",
    "url": "https://bewerbung.home.xn--wersdrfer-47a.de/",
    "icon": "fas fa-briefcase",
    "order": 47,
    "category": "Home & Documents",
}


def add_bewerbungen(apps, schema_editor):
    Service = apps.get_model("core", "Service")
    Service.objects.using(schema_editor.connection.alias).get_or_create(name=BEWERBUNGEN["name"], defaults=BEWERBUNGEN)


class Migration(migrations.Migration):
    dependencies = [("core", "0027_add_gesundheit_service")]
    operations = [migrations.RunPython(add_bewerbungen, migrations.RunPython.noop)]
