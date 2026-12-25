# Contributing

1. Run linter & formatter:
   ```bash
   ruff check src tests
   ruff format --check src tests
   ```
2. Run verification tests and refresh generated reports:
   ```bash
   pytest
   python -m annot_ops.cli --tasks 500 --seed 42
   ```
