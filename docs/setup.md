# Setup and troubleshooting
Do these in order and stop at the first failure.
1. Core: create .venv, install backend/requirements.txt and requirements-voice.txt, fill backend/.env, run pytest in backend.
2. Server: scripts\start.ps1, then open http://127.0.0.1:8000/docs and chat.
3. Voice: scripts\start.ps1 -Voice
4. Dashboard: in desktop run npm install and npm run build, then start.ps1 -Dashboard
5. Phone: see README "Phone access" and android/README.md, then start.ps1 -Phone

Scripts blocked: powershell -ExecutionPolicy Bypass -File scripts\start.ps1
"No module named app": run from the backend folder.
Port in use: close the earlier server window.
401 on the phone: the token differs from AURIX_MOBILE_TOKEN; restart the phone server after editing .env.
Backup: .\.venv\Scripts\python scripts\backup.py save (backups are unencrypted)
