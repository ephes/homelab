"""Dashboard tile filter and accessible service links."""

import shutil
from html.parser import HTMLParser
from pathlib import Path

import pytest
from django.urls import reverse

from apps.core.models import Service
from tests.processes import run_child


class ServiceLinks(HTMLParser):
    """Collect each service link's attributes and the text a screen reader announces."""

    def __init__(self):
        super().__init__()
        self.links = []
        self._stack = []  # (tag, aria_hidden) for elements inside the current link

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "tile-link" in (attrs.get("class") or "").split():
            self.links.append({"attrs": attrs, "name": ""})
            self._stack = [("a", False)]
        elif self._stack:
            hidden = self._stack[-1][1] or attrs.get("aria-hidden") == "true"
            self._stack.append((tag, hidden))

    def handle_endtag(self, tag):
        if self._stack:
            self._stack.pop()

    def handle_data(self, data):
        if self._stack and not self._stack[-1][1]:
            self.links[-1]["name"] += data

    def names(self):
        return [" ".join(link["name"].split()) for link in self.links]


def home(client):
    return client.get(reverse("core:home")).content.decode()


@pytest.mark.django_db
def test_filter_is_rendered_hidden_until_the_script_reveals_it(client):
    Service.objects.create(name="Grafana", url="https://grafana.example.test/")

    content = home(client)

    assert '<div class="service-filter" lang="de" hidden>' in content
    assert 'aria-controls="services-grid"' in content
    assert '<div class="service-groups" id="services-grid" lang="de">' in content
    assert 'role="status"' in content
    assert "core/js/service-filter.js" in content


@pytest.mark.django_db
def test_filter_is_left_out_without_services(client):
    content = home(client)

    assert "service-filter" not in content
    assert "Noch keine Dienste eingetragen" in content


@pytest.mark.django_db
def test_each_service_link_has_a_unique_accessible_name_and_no_opener(client):
    Service.objects.create(name="Grafana", url="https://grafana.example.test/", order=1)
    Service.objects.create(name="Paperless", url="https://paperless.example.test/", order=2)
    Service.objects.create(name="No Link", order=3)

    content = home(client)
    parser = ServiceLinks()
    parser.feed(content)

    assert parser.names() == [
        "Grafana",
        "Paperless",
    ]
    for link in parser.links:
        assert link["attrs"]["target"] == "_blank"
        assert link["attrs"]["rel"] == "noopener noreferrer"
        assert link["attrs"]["aria-describedby"] == "new-tab-note"
    assert '<p id="new-tab-note" lang="de" hidden>Öffnet in einem neuen Tab.</p>' in content


def test_filter_script_behaviour():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is required to exercise the service filter script")
    version = run_child([node, "--version"]).stdout
    if int(version.lstrip("v").split(".")[0] or 0) < 18:
        pytest.skip("The service filter script test needs Node.js 18 or newer (node --test)")

    result = run_child([node, "--test", Path(__file__).with_name("test_service_filter_ui.cjs")])
    assert result.returncode == 0, result.stdout + result.stderr
