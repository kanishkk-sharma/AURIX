//! System monitoring. Pure Rust, no Python knowledge.
use std::{thread, time::Duration};
use sysinfo::System;

pub const MIN_SAMPLE_MS: u64 = 200;
pub const MAX_SAMPLE_MS: u64 = 5000;

#[derive(Debug, thiserror::Error)]
pub enum SystemError {
    #[error("sample_ms must be between {MIN_SAMPLE_MS} and {MAX_SAMPLE_MS}, got {0}")]
    InvalidSample(u64),
}

#[derive(Debug, Clone, Copy)]
pub struct Memory {
    pub total_bytes: u64,
    pub used_bytes: u64,
}

pub fn memory() -> Memory {
    let mut sys = System::new();
    sys.refresh_memory();
    Memory { total_bytes: sys.total_memory(), used_bytes: sys.used_memory() }
}

/// Average CPU load over `sample_ms`. Blocks for that long.
pub fn cpu_percent(sample_ms: u64) -> Result<f32, SystemError> {
    if !(MIN_SAMPLE_MS..=MAX_SAMPLE_MS).contains(&sample_ms) {
        return Err(SystemError::InvalidSample(sample_ms));
    }
    let mut sys = System::new();
    sys.refresh_cpu_usage();
    thread::sleep(Duration::from_millis(sample_ms));
    sys.refresh_cpu_usage();
    Ok(sys.global_cpu_usage())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn memory_is_sane() {
        let m = memory();
        assert!(m.total_bytes > 0 && m.used_bytes <= m.total_bytes);
    }

    #[test]
    fn cpu_in_range() {
        let v = cpu_percent(MIN_SAMPLE_MS).unwrap();
        assert!((0.0..=100.0).contains(&v));
    }

    #[test]
    fn rejects_bad_sample() {
        assert!(cpu_percent(0).is_err());
        assert!(cpu_percent(MAX_SAMPLE_MS + 1).is_err());
    }
}
