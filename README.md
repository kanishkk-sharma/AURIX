# AURIX 1.0 release candidate
Setup: docs/setup.md. What works and what is missing: docs/status.md.
Text and voice chat, wake word, Windows commands, personal memory. See the sections below.

## Run (from the AURIX folder; setup of .venv and backend\.env as in 0.1)
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt -r backend\requirements-voice.txt
Window 1:
    cd backend
    ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Window 2:
    cd backend
    ..\.venv\Scripts\python -m app.voice.client

Keys: Space talk / send / interrupt, C continuous mode, W wake word, M mute standby, Q quit.
Options: --speed 15, --volume -20, --language en|hi, --voice en-US-AriaNeural, --model base

## Tests
    cd backend
    ..\.venv\Scripts\python -m pytest -q

Privacy: speech is transcribed on the laptop. The transcript goes to OpenAI and reply text to Microsoft (Edge TTS).

## Wake word
Without backend/models/hey_aurix.onnx, the built-in "Hey Jarvis" is used for testing.
Put a trained "hey aurix" model at that path, or pass --wake-model. Tune with --threshold.

## Voice commands (English only)
open notepad/calculator/paint/file explorer; open youtube/google/github/gmail; search google for ...;
find file ...; create folder ...; volume up/down; mute; take a screenshot;
show network details / system information (press Y). Actions are logged in data/actions.log.

## Memory (text or voice)
remember that ...; what do you remember; edit memory 2 to ...; forget memory 2; clear history.
Stored unencrypted in data/aurix.db. Saved memories and relevant past messages are sent to OpenAI.
API: /memories and /history (see /docs).

## Research
research ...; news about ...; write a report on ...; summarize https://... (typed).
Uses OpenAI web search, which is billed. Reports are saved in data/reports.

## AI provider
Set AI_PROVIDER in backend/.env to gemini, ollama or openai, then restart the server.
Gemini free tier: Google may use and review your prompts. Research needs openai.

## Agent (voice client)
Say "agent ..." then press Y to approve the plan. Hold Ctrl+Alt+X to stop between steps.

## Desktop dashboard
Start the server, then: cd desktop; npm install; npm run dev; open http://127.0.0.1:5173

## Phone access
1. Put a random AURIX_MOBILE_TOKEN (32+ characters) in backend/.env:
   python -c "import secrets; print(secrets.token_urlsafe(32))"
2. In backend: python -m uvicorn app.mobile:app --host 127.0.0.1 --port 8001
3. Install Tailscale on laptop and phone (same account), then: tailscale serve 8001
Never serve port 8000, and never use "tailscale funnel".

Remote commands: tick "Allow commands from my phone" in the dashboard, then use the "Laptop command" switch in the app.
