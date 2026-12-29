"""One synthetic project root for all tests that only read it."""

import pytest

from .isolation import make_project_root


@pytest.fixture(scope="session")
def shared_project_root(tmp_path_factory):
    """A source copy without dotenv. Tests that write into the root make their own."""
    root = make_project_root(tmp_path_factory.mktemp("shared"))
    before = {path: path.stat().st_mtime_ns for path in root.rglob("*") if path.is_file()}
    yield root
    after = {path: path.stat().st_mtime_ns for path in root.rglob("*") if path.is_file()}
    assert after == before, "a test wrote into the shared project root"
