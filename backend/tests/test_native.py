import pytest

import draevik_native
from app.system import system_snapshot


def test_snapshot():
    s = system_snapshot()
    assert 0 <= s.cpu_percent <= 100
    assert 0 < s.used_bytes <= s.total_bytes


def test_memory():
    total, used = draevik_native.memory()
    assert 0 < used <= total


@pytest.mark.parametrize(
    "bad,error", [(0, ValueError), (10**6, ValueError), (-1, OverflowError), ("x", TypeError)]
)
def test_invalid_input(bad, error):
    with pytest.raises(error):
        draevik_native.snapshot(bad)
