import pytest

from app.tools import registry


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    """Tests must never touch the real memory database or action log."""
    monkeypatch.setattr(registry, "DATA", tmp_path / "data")
