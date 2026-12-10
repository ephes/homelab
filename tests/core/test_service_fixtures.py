import json

from django.core.management import call_command

from apps.core.models import Service


def test_portable_fixture_updates_by_name_and_creates_missing_services(tmp_path):
    source = Service.objects.create(name="Storage", description="From export", logo_file="services/logos/storage.svg")
    Service.objects.create(name="Monitoring")
    fixture = tmp_path / "services.json"
    call_command("dumpdata", "core.service", use_natural_primary_keys=True, output=str(fixture))
    assert all("pk" not in row for row in json.loads(fixture.read_text()))

    Service.objects.all().delete()
    unrelated = Service.objects.create(pk=source.pk, name="Calendar")
    existing = Service.objects.create(name="Storage", description="Old")
    call_command("loaddata", fixture)
    existing.refresh_from_db()
    unrelated.refresh_from_db()
    assert existing.description == "From export"
    assert existing.logo_file.name == "services/logos/storage.svg"
    assert unrelated.name == "Calendar"
    assert list(Service.objects.values_list("name", flat=True)) == ["Calendar", "Monitoring", "Storage"]


def test_legacy_fixture_loads_with_explicit_primary_key(tmp_path):
    source = Service.objects.create(name="Storage")
    fixture = tmp_path / "legacy.json"
    call_command("dumpdata", "core.service", output=str(fixture))
    Service.objects.all().delete()
    call_command("loaddata", fixture)
    assert Service.objects.get(name="Storage").pk == source.pk
