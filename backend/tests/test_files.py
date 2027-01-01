import pytest

from app.tools import registry


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "DATA", tmp_path / "data")
    monkeypatch.setattr(registry, "SCRIPTS", tmp_path / "scripts")
    monkeypatch.setattr(registry, "roots", lambda: {"documents": tmp_path, "downloads": tmp_path})


def test_create_and_find(tmp_path):
    ok = registry.execute("create_folder", '{"parent": "documents", "name": "Projects"}')
    assert ok.startswith("Folder created") and (tmp_path / "Projects").is_dir()
    (tmp_path / "Projects" / "Resume.txt").write_text("x")
    assert "Resume.txt" in registry.execute("find_files", '{"text": "resume"}')


@pytest.mark.parametrize("tool,args", [
    ("create_folder", '{"parent": "documents", "name": "..\\\\evil"}'),
    ("run_script", '{"name": "..\\\\x"}'),
])
def test_rejects_escapes(tool, args):
    assert registry.execute(tool, args).startswith("Failed")
