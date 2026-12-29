"""Contrast and narrow-screen rules of the dashboard stylesheet."""

import re
from pathlib import Path

import pytest

STYLESHEET = Path(__file__).resolve().parents[2] / "src/apps/core/static/core/css/style.css"


def declarations(selector):
    """Return the declarations of the first rule with exactly this selector."""
    css = re.sub(r"/\*.*?\*/", "", STYLESHEET.read_text(), flags=re.DOTALL)
    body = re.search(rf"(?:^|}})\s*{re.escape(selector)}\s*{{([^}}]*)}}", css).group(1)
    return {
        name.strip(): value.strip() for name, value in (line.split(":", 1) for line in body.split(";") if ":" in line)
    }


def color(selector, name):
    value = declarations(selector)[name]
    variable = re.fullmatch(r"var\((--[\w-]+)\)", value)
    return declarations(":root")[variable.group(1)] if variable else value


def luminance(value):
    channels = [int(value[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


@pytest.mark.parametrize("selector", [".home-header p", ".service-filter-hint", ".no-services", ".no-services a"])
def test_text_on_the_page_background_meets_wcag_aa(selector):
    text, background = luminance(color(selector, "color")), luminance(color("body", "background-color"))

    assert (max(text, background) + 0.05) / (min(text, background) + 0.05) >= 4.5


def test_navigation_wraps_as_a_whole_instead_of_squeezing_its_labels():
    assert declarations(".navbar .container")["flex-wrap"] == "wrap"
    assert declarations(".navbar .container")["gap"].split()[-1] != "0"
    assert declarations(".nav-links")["white-space"] == "nowrap"
