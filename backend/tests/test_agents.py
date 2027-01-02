import json

import pytest

from app.tools import registry


def plan(*steps):
    return json.dumps({"steps": [{"tool": t, "arguments": a} for t, a in steps]})


@pytest.fixture(autouse=True)
def fake_tools(monkeypatch):
    registry.STOP.clear()
    ran = []
    for name, outcome in [("set_volume", "ok"), ("take_screenshot", "Failed: no screen")]:
        model, _, text = registry.TOOLS[name]
        monkeypatch.setitem(registry.TOOLS, name,
                            (model, lambda a, n=name, o=outcome: ran.append(n) or o, text))
    yield ran
    registry.STOP.clear()


def test_stops_at_first_failure(fake_tools):
    vol = ("set_volume", {"percent": 10})
    out = registry.execute("run_plan", plan(vol, ("take_screenshot", {}), vol))
    assert out.startswith("Plan finished: 1 of 3")
    assert fake_tools == ["set_volume", "take_screenshot"]


def test_bad_step_rejects_whole_plan(fake_tools):
    bad = plan(("set_volume", {"percent": 10}), ("run_shell", {}))
    assert not registry.needs_confirmation("run_plan", bad)
    assert registry.execute("run_plan", bad).startswith("Failed")
    assert fake_tools == []


def test_combine_and_emergency_stop(fake_tools):
    call = ("set_volume", '{"percent": 10}')
    name, args = registry.combine([call, call])
    assert name == "run_plan"
    registry.STOP.set()
    assert "0 of 2" in registry.execute(name, args)
    assert fake_tools == []
