# Windows automation (0.5)
Tools: open_app, close_app, open_website, set_volume, take_screenshot,
system_status, find_files, create_folder, run_script. Everything except
system_status needs a Y key press.

- File search and new folders: Documents and Downloads only. No delete tool.
- Scripts: only .ps1 files you put in approved_scripts/. Read each one first;
  it runs with your Windows permissions. No arguments are passed.
- File paths and script output are shown locally, not sent to the AI.
- Log: data/actions.log. Emergency stop: POST /automation/stop.
