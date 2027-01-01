"""Typed Python interface to the Rust system engine."""
import draevik_native
from pydantic import BaseModel


class SystemSnapshot(BaseModel):
    cpu_percent: float
    total_bytes: int
    used_bytes: int


def system_snapshot(sample_ms: int = 200) -> SystemSnapshot:
    return SystemSnapshot(**draevik_native.snapshot(sample_ms))
