#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
npm run typecheck
npm run build
python3 scripts/build_docs.py
python3 scripts/package.py
