#!/bin/bash
# Re-run R1-R9 from the repo snapshot into results/ (R9 needs E05 outputs, so it skips here). Usage: ./run_all.sh
# To fold in cluster outputs instead: see merge_new.py (results go to results/merged/).
set -euo pipefail
cd "$(dirname "$0")"
uv run --no-project --with pandas --with numpy --with scipy --with pyarrow \
  python -c "import lib; lib.run_all(lib.default_data())"
