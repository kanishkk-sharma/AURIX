# AURIX 0.1
Text chat only. Voice, memory, automation, desktop and Android are planned, not built.

## Setup (Windows PowerShell, in the AURIX folder)
    powershell -ExecutionPolicy Bypass -File scripts\check_env.ps1
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt
    copy backend\.env.example backend\.env
    notepad backend\.env      # paste your OpenAI API key
    cd backend
    ..\.venv\Scripts\python -m pytest -q
    ..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

## Chat (second PowerShell window)
    $r = Invoke-RestMethod http://127.0.0.1:8000/chat -Method Post -ContentType application/json -Body (@{message="Hello AURIX"} | ConvertTo-Json)
    $r.reply
Send `session_id=$r.session_id` in the next body to continue. Browser test page: http://127.0.0.1:8000/docs
