use pyo3::{exceptions::PyValueError, prelude::*, types::PyDict};

/// (total_bytes, used_bytes)
#[pyfunction]
fn memory() -> (u64, u64) {
    let m = system_engine::memory();
    (m.total_bytes, m.used_bytes)
}

#[pyfunction]
#[pyo3(signature = (sample_ms = 200))]
fn snapshot(py: Python<'_>, sample_ms: u64) -> PyResult<Bound<'_, PyDict>> {
    // Release the GIL while sampling so other Python threads keep running.
    let cpu = py
        .detach(|| system_engine::cpu_percent(sample_ms))
        .map_err(|e| PyValueError::new_err(e.to_string()))?;
    let m = system_engine::memory();
    let out = PyDict::new(py);
    out.set_item("cpu_percent", cpu)?;
    out.set_item("total_bytes", m.total_bytes)?;
    out.set_item("used_bytes", m.used_bytes)?;
    Ok(out)
}

#[pymodule]
fn draevik_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(memory, m)?)?;
    m.add_function(wrap_pyfunction!(snapshot, m)?)?;
    Ok(())
}
