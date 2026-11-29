#!/usr/bin/env bash
# publish.sh — one-shot "sync": ingest inbox/ → weekly_report → sync_nav → validate_frontmatter
#              → build_mi → mkdocs build --strict → (explicit --publish only) mkdocs gh-deploy.
#
# Usage:
#   bash scripts/publish.sh               # dry-run by default (never pushes or moves inbox/)
#   bash scripts/publish.sh --dry-run     # explicit dry-run (never pushes or moves inbox/)
#   bash scripts/publish.sh --publish     # live ingest + build + deploy to gh-pages (requires remote + HEAD commit)
#   bash scripts/publish.sh --remote NAME # remote to deploy to (default: origin)
#
# Dry-run is ALWAYS the default. Remote push requires --publish (or PRODKB_CONFIRM_PUBLISH=yes),
# an existing git remote, and at least one git commit (HEAD). The script never adds a remote.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DRY_RUN=1
PUBLISH_REQUESTED=0
EXPLICIT_DRY_RUN=0
REMOTE="origin"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) EXPLICIT_DRY_RUN=1; shift ;;
    --publish) PUBLISH_REQUESTED=1; shift ;;
    --remote) REMOTE="${2:?--remote needs a name}"; shift 2 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "ERROR: unknown option: $1" >&2; exit 2 ;;
  esac
done

if [[ $EXPLICIT_DRY_RUN -eq 0 && ( $PUBLISH_REQUESTED -eq 1 || "${PRODKB_CONFIRM_PUBLISH:-}" == "yes" ) ]]; then
  DRY_RUN=0
fi

ts() { date '+%Y-%m-%d %H:%M:%S'; }
step() { echo; echo "[$(ts)] ==> $*"; }
fail() { echo; echo "[$(ts)] ✗ 同步失败 / FAILED: $*" >&2; exit 1; }

# Single-run lock with PID tracking for stale-lock recovery.
LOCK_DIR="$ROOT_DIR/.publish.lock"
PID_FILE="$LOCK_DIR/pid"
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  stale_pid=""
  if [[ -f "$PID_FILE" ]]; then
    stale_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  fi
  if [[ "$stale_pid" =~ ^[0-9]+$ ]] && ! kill -0 "$stale_pid" 2>/dev/null; then
    echo "[$(ts)] Recovering stale lock from dead PID $stale_pid ($LOCK_DIR)."
    rm -f "$PID_FILE" 2>/dev/null || true
    rmdir "$LOCK_DIR" 2>/dev/null || true
    mkdir "$LOCK_DIR" 2>/dev/null || fail "failed to acquire lock after stale cleanup ($LOCK_DIR)"
  else
    fail "another publish is already running (PID ${stale_pid:-unknown}; remove $LOCK_DIR if stale)"
  fi
fi
printf '%s\n' "$$" > "$PID_FILE"
trap 'rm -f "$PID_FILE" 2>/dev/null || true; rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT

PY="$ROOT_DIR/.venv/bin/python"
MKDOCS="$ROOT_DIR/.venv/bin/mkdocs"
[[ -x "$PY" && -x "$MKDOCS" ]] || fail "project .venv missing; run: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"

if [[ $DRY_RUN -eq 0 ]]; then
  if ! git remote get-url "$REMOTE" >/dev/null 2>&1; then
    fail "Publish refused: git remote '$REMOTE' is not configured (run dry-run without --publish, or configure a remote first)."
  fi
  if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
    fail "Publish refused: repository has no commits yet (HEAD is unborn). Commit your changes before publishing."
  fi
  echo "[$(ts)] Mode: PUBLISH — will ingest inbox/, run build pipeline, and deploy site/ to '$REMOTE' gh-pages."
else
  echo "[$(ts)] Mode: DRY-RUN (default) — preview inbox/, build everything, push nothing."
fi

step "1/3 Ingest new files in inbox/"
shopt -s nullglob
pending=()
for f in inbox/*; do
  [[ -f "$f" ]] || continue
  case "$(basename "$f")" in .gitkeep|.DS_Store) continue ;; esac
  pending+=("$f")
done
if [[ ${#pending[@]} -eq 0 ]]; then
  echo "inbox/ is empty — nothing to ingest."
else
  echo "Found ${#pending[@]} file(s): ${pending[*]}"
  if [[ $DRY_RUN -eq 1 ]]; then
    echo "DRY-RUN: previewing ingest_email.py --all --dry-run (inbox/ files will NOT be moved and raw/ will NOT be modified)."
    "$PY" scripts/ingest_email.py --all --dry-run || fail "ingest_email.py --all --dry-run"
  else
    "$PY" scripts/ingest_email.py --all || fail "ingest_email.py --all"
  fi
fi

step "2/3 weekly_report → sync_nav → validate_frontmatter → build_mi → mkdocs build --strict (scripts/build.sh)"
if [[ $DRY_RUN -eq 1 ]]; then
  NO_MKDOCS_2_WARNING=1 bash scripts/build.sh || fail "build.sh (validation or strict build)"
else
  # Skip standalone mkdocs build here because gh-deploy --clean --strict runs the single strict build right below.
  NO_MKDOCS_2_WARNING=1 bash scripts/build.sh --no-site-build || fail "build.sh --no-site-build (validation)"
fi

step "3/3 Publish"
if [[ $DRY_RUN -eq 1 ]]; then
  echo "DRY-RUN: skipped 'mkdocs gh-deploy'. Built site is in: $ROOT_DIR/site"
  echo "         To publish later: add the company remote, commit changes, then run: bash scripts/publish.sh --publish"
  echo
  echo "[$(ts)] ✓ 同步完成（演练模式，未推送） / DONE (dry-run)"
  exit 0
fi

if [[ -n "$(git status --porcelain wiki/ mkdocs.yml 2>/dev/null || true)" ]]; then
  echo "[$(ts)] NOTE: Uncommitted changes exist in wiki/ or mkdocs.yml; {sha} reflects HEAD rather than working tree."
fi

# gh-deploy runs one clean strict build into site/, commits it to gh-pages, and pushes that branch.
NO_MKDOCS_2_WARNING=1 "$MKDOCS" gh-deploy --clean --strict --remote-name "$REMOTE" --remote-branch gh-pages \
  --message "Publish site from {sha} (MkDocs {version}) via scripts/publish.sh" \
  || fail "mkdocs gh-deploy"
echo
echo "[$(ts)] ✓ 同步完成，已发布到 $REMOTE/gh-pages / DONE (published)"
