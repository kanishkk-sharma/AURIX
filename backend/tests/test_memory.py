import pytest

from app.tools import registry


def test_add_edit_delete_survive_reopen():
    i = registry.memory().add("likes short answers")
    assert registry.memory().update(i, "likes detailed answers")
    assert registry.memory().all() == [(i, "likes detailed answers")]
    assert registry.memory().delete(i) and registry.memory().all() == []


def test_history_search_and_secrets():
    store = registry.memory()
    store.log("user", "My project is DRAEVIK")
    store.log("user", "my password is hunter2")
    assert len(store.search_history("draevik")) == 1
    assert store.search_history("hunter2") == []
    with pytest.raises(ValueError):
        store.add("card 4111 1111 1111 1111")


def test_switched_off():
    registry.memory().set_enabled(False)
    assert registry.execute("remember", '{"text": "abc"}').startswith("Failed")
    assert registry.memory().all() == []
