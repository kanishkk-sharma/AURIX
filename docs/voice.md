# Voice (0.3)
mic -> Faster-Whisper (local) -> /chat -> Edge TTS (online) -> speaker

With the server running, from backend/:

    python -m app.voice                  # push-to-talk
    python -m app.voice --continuous
    python -m app.voice --gender male --rate 10
    python -m sounddevice                # list devices for --mic N

Optional .env: VOICE_GENDER, VOICE_RATE, VOICE_VOLUME, VOICE_LANGUAGE,
VOICE_WHISPER_MODEL, VOICE_SILENCE_MS.
Privacy: audio is transcribed locally; text goes to the AI provider and reply
text goes to Microsoft for speech.
