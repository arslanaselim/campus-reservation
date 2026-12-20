#!/usr/bin/env bash
set -euo pipefail
# cd = change directory; betik kendi konumundan çalışır. Girdi yolları korunur.
PROJE_DIZINI="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="$PROJE_DIZINI${PYTHONPATH:+:$PYTHONPATH}"
if [ -z "${PYTHON_BIN:-}" ]; then
    if python3 --version >/dev/null 2>&1; then
        PYTHON_BIN=python3
    else
        PYTHON_BIN=python
    fi
fi
if [ "$#" -eq 0 ]; then
    exec "$PYTHON_BIN" -m kampus.gui
else
    exec "$PYTHON_BIN" -m kampus.cli "$@"
fi
