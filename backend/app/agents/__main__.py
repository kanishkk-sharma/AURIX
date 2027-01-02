"""Show recent plans: python -m app.agents"""
import json
import sys

from ..tools import registry

sys.stdout.reconfigure(encoding="utf-8")
path = registry.DATA / "plans.jsonl"
for line in path.read_text(encoding="utf-8").splitlines()[-10:] if path.exists() else []:
    record = json.loads(line)
    print(record["time"], record["summary"], *record["steps"], sep="\n  ")
