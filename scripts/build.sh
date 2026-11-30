#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RUN_SITE_BUILD=1
if [[ "${1:-}" == "--no-site-build" ]]; then
  RUN_SITE_BUILD=0
elif [[ $# -gt 0 ]]; then
  echo "ERROR: unknown option: $1" >&2
  exit 2
fi

.venv/bin/python scripts/check_dlp.py

echo "[1/7] Generating weekly status report..."
.venv/bin/python scripts/weekly_report.py --only-if-empty

echo "[2/7] Generating process-record pages and validating front matter..."
.venv/bin/python scripts/build_process_log.py
.venv/bin/python scripts/validate_frontmatter.py

echo "[3/7] Building portal pages..."
.venv/bin/python scripts/build_portal.py

echo "[4/7] Syncing navigation and maintenance index..."
.venv/bin/python scripts/sync_nav.py

echo "[5/7] Building MI dashboard..."
.venv/bin/python scripts/build_mi.py

if [[ $RUN_SITE_BUILD -eq 1 ]]; then
  echo "[6/7] Building static site (strict)..."
  .venv/bin/mkdocs build --strict
  echo "[7/7] Verifying built site output & evidence parity..."
  .venv/bin/python scripts/dev/verify_build_output.py --site site --data data --wiki wiki
else
  echo "[6/7] Skipping standalone mkdocs build (--no-site-build)."
  echo "[7/7] Skipping verify_build_output.py (--no-site-build)."
fi

echo "Build pipeline completed successfully."
