# DRAEVIK 0.1

Text chat backend. Voice, memory, automation, UI and Android are planned, not built.

## Architecture
`client -> FastAPI (app/main.py) -> AIProvider (app/ai/provider.py) -> model API`
Config: app/config.py. Personality: app/ai/personality.py. Rust workspace: rust/ (no crates yet).

## Setup (PowerShell, from the DRAEVIK folder)
    winget install Python.Python.3.12 Git.Git Rustlang.Rustup
    # reopen PowerShell. Rust also needs Visual Studio C++ Build Tools from 0.2.
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt
    Copy-Item backend\.env.example backend\.env
    notepad backend\.env     # add OPENAI_API_KEY and OPENAI_MODEL

The API is paid per use, billed separately from ChatGPT. Create a key at
platform.openai.com and set a spending limit.

## Test and run
    cd backend
    ..\.venv\Scripts\python -m pytest
    ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

In a second PowerShell window:

    Invoke-RestMethod http://127.0.0.1:8000/health
    $r = Invoke-RestMethod http://127.0.0.1:8000/chat -Method Post -ContentType "application/json" -Body '{"message":"Hello DRAEVIK"}'
    $r.reply
    $body = @{ message = "What did I just say?"; session_id = $r.session_id } | ConvertTo-Json
    (Invoke-RestMethod http://127.0.0.1:8000/chat -Method Post -ContentType "application/json" -Body $body).reply

Interactive docs: http://127.0.0.1:8000/docs

## Git (first milestone)
    git init
    git add .
    git commit -m "DRAEVIK 0.1 foundation"

## Limitations
No authentication: keep it bound to 127.0.0.1. History is lost on restart.
Only OpenAI-compatible providers so far.
