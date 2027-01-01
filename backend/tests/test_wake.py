import pytest

from app.voice.wake_logic import match_wake


@pytest.mark.parametrize(
    "text", ["Hey DRAEVIK.", "Dravik", "Hi, Trevick!", "हे द्रेविक", "I am home."]
)
def test_wakes(text):
    assert match_wake(text) == ""


def test_keeps_request():
    assert match_wake("Hey DRAEVIK, tell me a joke.") == "tell me a joke"


@pytest.mark.parametrize("text", ["I drive to work", "hey there", "he said hey draevik", ""])
def test_ignores(text):
    assert match_wake(text) is None
