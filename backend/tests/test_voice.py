from app.voice.logic import Endpointer, is_exit, pick_voice, speakable


def test_voice_follows_script():
    assert pick_voice("Hello", "female") == "en-IN-NeerjaNeural"
    assert pick_voice("नमस्ते friend", "male") == "hi-IN-MadhurNeural"


def test_speakable_and_exit():
    assert speakable("**Hi** there 😀") == "Hi there"
    assert is_exit("Stop listening.") and is_exit("बंद करो।")
    assert not is_exit("don't stop")


def test_endpointer():
    e = Endpointer(0.5, silence_ms=90)
    assert not any(e.feed(i, 0.0) for i in range(20))
    assert not e.started
    assert not any(e.feed(i, 1.0) for i in range(5))
    assert [e.feed(i, 0.0) for i in range(3)] == [False, False, True]
