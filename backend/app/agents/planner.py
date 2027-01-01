"""Turns a goal into a validated plan. The backend never executes it."""
import json, re
from ..tools.router import APPS, SITES

FREE = r"[^\r\n]{1,300}"
TOOLS = {
    "app": "|".join(APPS), "site": "|".join(SITES), "search": FREE, "find": r"[\w .-]{1,80}",
    "folder": r"[\w -]{1,50}", "volume": "up|down|mute|unmute", "screenshot": "",
    "ask": FREE, "save_note": r"[\w -]{1,50}",
}
PROMPT = f"""Plan the user's goal using only these tools, each arg matching its regex: {json.dumps(TOOLS)}
ask = write or answer something; save_note = save the latest ask result under that file name;
search = open a web search in the browser (you cannot read the results).
Reply with only a JSON list of at most 6 objects with keys "tool" and "arg".
If the goal cannot be done with these tools, reply []."""

def validate(raw: str) -> list[dict]:
    try:
        steps = json.loads(re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip())
        assert isinstance(steps, list) and len(steps) <= 6
        have_text = False
        for s in steps:
            assert set(s) == {"tool", "arg"} and re.fullmatch(TOOLS[s["tool"]], s["arg"])
            assert s["tool"] != "save_note" or have_text
            have_text = have_text or s["tool"] == "ask"
        return steps
    except (ValueError, KeyError, TypeError, AssertionError):
        raise ValueError("The model returned an unsafe or unreadable plan.")
