param([switch]$Voice, [switch]$Dashboard, [switch]$Phone)
$root = Split-Path $PSScriptRoot -Parent
$py = "..\.venv\Scripts\python.exe"
function Open-Window($dir, $cmd) {
    Start-Process powershell -WorkingDirectory (Join-Path $root $dir) -ArgumentList "-NoExit", "-Command", $cmd
}
Open-Window "backend" "$py -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
if ($Phone) { Open-Window "backend" "$py -m uvicorn app.mobile:app --host 127.0.0.1 --port 8001" }
if ($Voice) { Start-Sleep 4; Open-Window "backend" "$py -m app.voice.client" }
if ($Dashboard) { Open-Window "desktop" "npm run dev" }
