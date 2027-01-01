# Wake word (0.4)
From backend/, with the server running:  python -m app.voice.wake

States: SLEEPING, LISTENING, THINKING, SPEAKING, MUTED. m = mute, q = quit.

Engines (backend/.env, VOICE_WAKE_ENGINE):
- whisper (default): transcribes short utterances locally with a small model.
- openwakeword: `pip install -r requirements-wake.txt`. Default model is
  hey_jarvis, for testing only. Set VOICE_OWW_MODEL to your own .onnx.
  The pretrained models are licensed for non-commercial use.
Audio heard while sleeping stays on the laptop and is not saved.
