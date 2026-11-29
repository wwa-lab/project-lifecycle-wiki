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

echo "[1/6] Generating weekly status report..."
.venv/bin/python scripts/weekly_report.py --only-if-empty

echo "[2/6] Validating front matter..."
.venv/bin/python scripts/validate_frontmatter.py

echo "[3/6] Building portal pages..."
.venv/bin/python scripts/build_portal.py

echo "[4/6] Syncing navigation and maintenance index..."
.venv/bin/python scripts/sync_nav.py

echo "[5/6] Building MI dashboard..."
.venv/bin/python scripts/build_mi.py

if [[ $RUN_SITE_BUILD -eq 1 ]]; then
  echo "[6/6] Building static site (strict)..."
  .venv/bin/mkdocs build --strict
else
  echo "[6/6] Skipping standalone mkdocs build (--no-site-build; gh-deploy --strict will build)."
fi

echo "Build pipeline completed successfully."
