from pathlib import Path
from datetime import datetime
from ..security.prefs import allowed

NOTES = Path.home() / "Documents" / "AURIX"

def run_plan(steps, execute, ask, stopped, report, notes: Path = NOTES) -> str:
    last = ""
    for n, step in enumerate(steps, 1):
        if stopped():
            return f"Stopped before step {n}."
        tool, arg = step["tool"], step["arg"]
        report(f"Step {n}/{len(steps)}: {tool} {arg}")
        try:
            if tool == "ask":
                try:
                    last = ask(arg)
                except Exception:
                    if stopped():
                        return f"Stopped at step {n}."
                    report("  retrying once")
                    last = ask(arg)
                report(last)
            elif tool == "save_note":
                if not allowed("save_note"):
                    raise PermissionError(tool)
                notes.mkdir(parents=True, exist_ok=True)
                path = notes / f"{arg}-{datetime.now():%Y%m%d-%H%M%S}.txt"
                with path.open("x", encoding="utf-8") as f:
                    f.write(last)
                report(f"  saved {path}")
            else:
                report("  " + execute(tool, arg))
        except Exception as e:
            return f"Step {n} failed ({type(e).__name__}). Remaining steps were not run."
    return f"Done. {len(steps)} steps completed."
