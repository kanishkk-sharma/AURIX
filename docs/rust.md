# Rust integration (0.2)
`app/system.py -> draevik_native (python_bridge, PyO3) -> system_engine (pure Rust)`

Build, with the venv active, from the project root:

    python -m pip install "maturin>=1.9.4,<2"
    maturin develop --release -m rust\crates\python_bridge\Cargo.toml

Test:

    cargo test --manifest-path rust\Cargo.toml -p system_engine
    cd backend; python -m pytest; cd ..
    python scripts\benchmark.py

Rebuild after changing Rust code.
