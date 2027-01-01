# Windows automation (0.5, first slice)
Tools (backend/app/tools/registry.py): open_app, open_website (https only),
set_volume, take_screenshot, system_status. Nothing else can be executed.
Log: data/actions.log. Screenshots: data/screenshots (not sent to the AI).
Emergency stop: POST /automation/stop (restart to re-enable), or
AUTOMATION_ENABLED=false in backend/.env.
