"""
Tests for core app views.
"""

import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.core.models import Service


@pytest.mark.django_db
class TestHomeView:
    """Test the home view."""

    def test_home_view_status_code(self, client):
        """Test that home view returns 200 status code."""
        url = reverse("core:home")
        response = client.get(url)
        assert response.status_code == 200

    def test_home_view_uses_correct_template(self, client):
        """Test that home view uses the correct template."""
        url = reverse("core:home")
        response = client.get(url)
        assert "core/home.html" in [t.name for t in response.templates]

    def test_home_view_displays_services(self, client, service):
        """Test that home view displays active services."""
        url = reverse("core:home")
        response = client.get(url)
        assert service.name in response.content.decode()
        assert service.description in response.content.decode()

    def test_home_view_filters_inactive_services(self, client, service):
        """Test that home view only shows active services."""
        # Make service inactive
        service.is_active = False
        service.save()

        url = reverse("core:home")
        response = client.get(url)
        assert service.name not in response.content.decode()

    def test_home_view_shows_no_services_message(self, client):
        """Test that home view shows message when no services exist."""
        url = reverse("core:home")
        response = client.get(url)
        assert "Noch keine Dienste eingetragen" in response.content.decode()

    def test_home_view_displays_service_with_logo(self, client):
        """Test that home view displays service with custom logo."""
        svg_content = b'<svg xmlns="http://www.w3.org/2000/svg"><circle cx="50" cy="50" r="40"/></svg>'
        logo_file = SimpleUploadedFile("test_logo.svg", svg_content, content_type="image/svg+xml")

        service = Service.objects.create(
            name="Logo Service", description="Service with logo", logo_file=logo_file, is_active=True
        )

        url = reverse("core:home")
        response = client.get(url)
        content = response.content.decode()

        # Check that the service is displayed
        assert "Logo Service" in content
        assert "Service with logo" in content

        # Check that logo image tag is present
        assert '<img src="' in content
        # The logo sits next to a heading with the same name, so it is decorative.
        assert 'alt=""' in content
        assert 'alt="Logo Service logo"' not in content
        assert 'class="service-logo"' in content

        # Clean up
        service.logo_file.delete()
        service.delete()

    def test_home_view_displays_service_with_icon_fallback(self, client):
        """Test that home view displays Font Awesome icon when no logo is present."""
        service = Service.objects.create(
            name="Icon Service", description="Service with icon", icon="fas fa-rocket", is_active=True
        )

        url = reverse("core:home")
        response = client.get(url)
        content = response.content.decode()

        # Check that the service is displayed
        assert "Icon Service" in content

        # Check that Font Awesome icon is used
        assert '<i class="fas fa-rocket" aria-hidden="true"></i>' in content

        # No image tag should be present
        assert 'alt="Icon Service logo"' not in content

        service.delete()

    def test_home_view_displays_default_icon(self, client):
        """Test that home view displays default icon when no logo or icon is set."""
        service = Service.objects.create(
            name="Default Service", description="Service with default icon", is_active=True
        )

        url = reverse("core:home")
        response = client.get(url)
        content = response.content.decode()

        # Check that default server icon is used
        assert '<i class="fas fa-server" aria-hidden="true"></i>' in content

        service.delete()


def rendered_groups(client):
    """Return [(heading, [tile names])] in page order."""
    page = BeautifulSoup(client.get(reverse("core:home")).content, "html.parser")
    return [
        (
            section.select_one(".service-group-title").get_text(strip=True),
            [name.get_text(strip=True) for name in section.select(".service-name")],
        )
        for section in page.select("#services-grid > section.service-group")
    ]


@pytest.mark.django_db
def test_home_view_groups_tiles_by_category_in_order_of_their_first_tile(client):
    Service.objects.create(name="Grafana", category="Operations", order=3)
    Service.objects.create(name="Home Assistant", category="Home", order=1)
    Service.objects.create(name="Owner tile", order=0)
    Service.objects.create(name="Nyxmon", category="Operations", order=2)
    Service.objects.create(name="Paperless", category="Home", order=4)
    Service.objects.create(name="Explicit other", category="Sonstiges", order=5)
    Service.objects.create(name="Blank", category="  ", order=6)
    Service.objects.create(name="Retired", category="Retired group", is_active=False)

    assert rendered_groups(client) == [
        ("Home", ["Home Assistant", "Paperless"]),
        ("Operations", ["Nyxmon", "Grafana"]),
        ("Sonstiges", ["Owner tile", "Explicit other", "Blank"]),
    ]


@pytest.mark.django_db
def test_each_group_section_is_labelled_by_its_own_heading(client):
    Service.objects.create(name="Grafana", category="Operations", order=1)
    Service.objects.create(name="Jellyfin", category="Media <Games>", order=2)

    page = BeautifulSoup(client.get(reverse("core:home")).content, "html.parser")
    sections = page.select("section.service-group")

    assert [page.find(id=s["aria-labelledby"]).get_text() for s in sections] == ["Operations", "Media <Games>"]
    assert len({s["aria-labelledby"] for s in sections}) == 2


@pytest.fixture
def page_cache(settings):
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "connection-info-test",
        }
    }
    settings.MIDDLEWARE = [
        "django.middleware.cache.UpdateCacheMiddleware",
        *settings.MIDDLEWARE,
        "django.middleware.cache.FetchFromCacheMiddleware",
    ]


@pytest.mark.django_db
class TestConnectionInfoView:
    """The connection-info page derives the client address from the proxy-appended XFF entry."""

    url = "/connection-info/"

    def get(self, client, xff=None, remote_addr="127.0.0.1"):
        extra = {"REMOTE_ADDR": remote_addr}
        if xff is not None:
            extra["HTTP_X_FORWARDED_FOR"] = xff
        return client.get(self.url, **extra)

    def test_connection_info_is_private_and_fresh_with_page_cache(self, client, page_cache):
        first = self.get(client, xff="192.0.2.10")
        second = self.get(client, xff="192.0.2.20")

        assert first.status_code == second.status_code == 200
        assert b"192.0.2.10" in first.content
        assert b"192.0.2.20" in second.content
        assert b"192.0.2.10" not in second.content
        for response in (first, second):
            directives = {part.strip() for part in response["Cache-Control"].split(",")}
            assert {"private", "no-store"} <= directives

        dashboard = client.get(reverse("core:home"))
        assert dashboard.status_code == 200
        assert "private" not in dashboard.get("Cache-Control", "")
        assert "no-store" not in dashboard.get("Cache-Control", "")

    def test_url_resolves(self):
        assert reverse("core:connection-info") == self.url

    def test_uses_rightmost_forwarded_entry(self, client):
        # A client-supplied Tailscale address on the left must not win over the proxy-appended one.
        response = self.get(client, xff="100.100.1.1, 8.8.4.4")
        assert response.status_code == 200
        assert response.context["client_ip"] == "8.8.4.4"
        assert response.context["is_tailscale"] is False
        assert response.context["is_local"] is False

    def test_long_forwarded_chain_is_truncated_without_changing_classification(self, client):
        forwarded_for = "198.51.100.42, " * 1000 + "100.119.21.5"
        response = self.get(client, xff=forwarded_for)

        assert response.status_code == 200
        assert response.context["client_ip"] == "100.119.21.5"
        assert response.context["is_tailscale"] is True
        assert response.context["is_local"] is False
        preview = "…" + forwarded_for[-255:]
        assert response.context["forwarded_for"] == preview
        assert preview.encode() in response.content

    def test_spoofed_local_address_is_ignored(self, client):
        response = self.get(client, xff="192.168.178.10,8.8.4.4")
        assert response.context["client_ip"] == "8.8.4.4"
        assert response.context["is_local"] is False

    def test_tailscale_badge_from_proxy_entry(self, client):
        response = self.get(client, xff="100.119.21.5")
        assert response.context["client_ip"] == "100.119.21.5"
        assert response.context["is_tailscale"] is True

    @pytest.mark.parametrize(
        ("address", "is_tailscale", "is_local"),
        [
            ("fd7a:115c:a1e0::42", True, False),
            ("::ffff:100.100.1.42", True, False),
            ("fd50:3e45:c454::42", False, True),
        ],
    )
    def test_classifies_ipv6_and_mapped_addresses(self, client, address, is_tailscale, is_local):
        forwarded_for = f"192.0.2.10, {address}"
        response = self.get(client, xff=forwarded_for)

        assert response.status_code == 200
        assert response.context["is_tailscale"] is is_tailscale
        assert response.context["is_local"] is is_local
        assert response.context["forwarded_for"] == forwarded_for

    def test_local_badge_from_proxy_entry(self, client):
        response = self.get(client, xff="8.8.8.8, 192.168.178.20")
        assert response.context["is_local"] is True
        assert response.context["is_tailscale"] is False

    def test_ipv6_entry(self, client):
        response = self.get(client, xff="2001:db8::1")
        assert response.context["client_ip"] == "2001:db8::1"

    def test_falls_back_to_remote_addr_without_header(self, client):
        response = self.get(client, remote_addr="100.101.102.103")
        assert response.context["client_ip"] == "100.101.102.103"
        assert response.context["is_tailscale"] is True

    @pytest.mark.parametrize("xff", ["", " ", "1.2.3.4, ", "100.64.0.1, not-an-ip"])
    def test_falls_back_to_remote_addr_for_unusable_last_entry(self, client, xff):
        response = self.get(client, xff=xff, remote_addr="9.9.9.9")
        assert response.context["client_ip"] == "9.9.9.9"
        assert response.context["is_tailscale"] is False

    def test_raw_header_is_still_shown_for_debugging(self, client):
        response = self.get(client, xff="100.100.1.1, 8.8.4.4")
        assert response.context["forwarded_for"] == "100.100.1.1, 8.8.4.4"


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["core:home", "core:connection-info"])
def test_pages_load_no_assets_from_other_hosts(client, url_name):
    """The dashboard must be complete without internet access, and no CDN can restyle it."""
    page = BeautifulSoup(client.get(reverse(url_name)).content, "html.parser")

    urls = [tag["href"] for tag in page.select("link[href]")]
    urls += [tag["src"] for tag in page.select("script[src], img[src]")]
    assert urls
    for url in urls:
        assert url.startswith("/") and not url.startswith("//"), url
        if url.startswith(settings.STATIC_URL):
            assert finders.find(url.removeprefix(settings.STATIC_URL)), url


def test_shipped_icon_font_covers_every_icon_in_use():
    """Icons in the templates and the built-in tiles need their class, their font and the license next to them."""
    app = Path(apps.get_app_config("core").path)
    stylesheet = Path(finders.find("core/vendor/fontawesome-6.4.0/css/all.min.css"))
    css = stylesheet.read_text()
    fonts = {"fas": "fa-solid-900.woff2", "fab": "fa-brands-400.woff2"}

    sources = [*app.glob("templates/**/*.html"), *app.glob("management/commands/*.py"), *app.glob("migrations/*.py")]
    icons = {icon for path in sources for icon in re.findall(r"\b(fa[a-z]) (fa-[a-z0-9-]+)", path.read_text())}
    assert {style for style, _ in icons} == set(fonts)
    for _, name in icons:
        assert re.search(rf"\.{name}:before\b", css), name

    for font in fonts.values():
        assert f"url(../webfonts/{font})" in css
        assert (stylesheet.parent.parent / "webfonts" / font).read_bytes()[:4] == b"wOF2"
    assert "SIL OFL 1.1" in (stylesheet.parent.parent / "LICENSE.txt").read_text()


@pytest.mark.django_db
def test_connection_info_page_is_accessible(client):
    page = BeautifulSoup(client.get(reverse("core:connection-info")).content, "html.parser")

    row_headers = page.select(".connection-table tbody tr > :first-child")
    assert [cell.name for cell in row_headers] == ["th"] * 6
    assert all(cell.get("scope") == "row" for cell in row_headers)
    assert not page.select("main [style]")
    for icon in page.select("nav i.fas, main i.fas"):
        assert icon.get("aria-hidden") == "true", icon

    current = page.select('nav [aria-current="page"]')
    assert [link["href"] for link in current] == [reverse("core:connection-info")]

    skip_link = page.select_one("body > a.skip-link")
    assert skip_link is page.body.find(True), "the skip link must be the first focusable element"
    target = page.select_one(skip_link["href"])
    assert target.name == "main"
    assert target["tabindex"] == "-1", "the skip link target must be able to take focus"


@pytest.mark.django_db
def test_navigation_marks_home_as_current_page_and_logout_has_no_inline_style(admin_client):
    page = BeautifulSoup(admin_client.get(reverse("core:home")).content, "html.parser")

    assert [link["href"] for link in page.select('nav [aria-current="page"]')] == [reverse("core:home")]
    assert page.select_one("#logout-form button")
    assert not page.select("nav [style]")
