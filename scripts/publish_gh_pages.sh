#!/usr/bin/env bash
# publish_gh_pages.sh — push a pre-built site/ to <remote>/gh-pages using git plumbing only.
#
# Never switches branches, never checks out gh-pages, and never writes the
# source worktree or the repository .git/index. A temporary GIT_INDEX_FILE
# in a mktemp directory is used instead (cleaned up on EXIT).
#
# Usage:
#   bash scripts/publish_gh_pages.sh --dry-run   # default: fetch, write-tree, compare, no push
#   bash scripts/publish_gh_pages.sh --publish   # also commit-tree and force-with-lease push
#
# Options:
#   --repo DIR         content repository (default: cwd)
#   --site DIR         built site directory (default: <repo>/site)
#   --remote NAME      git remote (default: origin)
#   --branch NAME      target branch (default: gh-pages)
#   --source-sha SHA   included in the commit message (default: repo HEAD short sha)
#   --dry-run          do not create a commit or push (default)
#   --publish          create a commit and push with --force-with-lease
set -euo pipefail

REPO=""
SITE=""
REMOTE="origin"
BRANCH="gh-pages"
SOURCE_SHA=""
DRY_RUN=1
PUBLISH_REQUESTED=0
EXPLICIT_DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO="${2:?--repo needs a directory}"; shift 2 ;;
    --site) SITE="${2:?--site needs a directory}"; shift 2 ;;
    --remote) REMOTE="${2:?--remote needs a name}"; shift 2 ;;
    --branch) BRANCH="${2:?--branch needs a name}"; shift 2 ;;
    --source-sha) SOURCE_SHA="${2:?--source-sha needs a value}"; shift 2 ;;
    --dry-run) EXPLICIT_DRY_RUN=1; shift ;;
    --publish) PUBLISH_REQUESTED=1; shift ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    *) echo "ERROR: unknown option: $1" >&2; exit 2 ;;
  esac
done

if [[ $EXPLICIT_DRY_RUN -eq 1 && $PUBLISH_REQUESTED -eq 1 ]]; then
  echo "ERROR: --dry-run and --publish cannot be combined" >&2
  exit 2
fi
if [[ $EXPLICIT_DRY_RUN -eq 0 && $PUBLISH_REQUESTED -eq 1 ]]; then
  DRY_RUN=0
fi

ts() { date '+%Y-%m-%d %H:%M:%S'; }
fail() { echo "[$(ts)] ✗ gh-pages publish failed / FAILED: $*" >&2; exit 1; }

if [[ -z "$REPO" ]]; then
  REPO="$(pwd)"
fi
REPO="$(cd "$REPO" && pwd)"
[[ -d "$REPO/.git" || -f "$REPO/.git" ]] || fail "not a git repository: $REPO"

if [[ -z "$SITE" ]]; then
  SITE="$REPO/site"
fi
[[ -d "$SITE" ]] || fail "site directory not found: $SITE"
SITE="$(cd "$SITE" && pwd)"

if ! git -C "$REPO" remote get-url "$REMOTE" >/dev/null 2>&1; then
  fail "git remote '$REMOTE' is not configured"
fi

if [[ -z "$SOURCE_SHA" ]]; then
  SOURCE_SHA="$(git -C "$REPO" rev-parse --short=7 HEAD 2>/dev/null || true)"
  [[ -n "$SOURCE_SHA" ]] || fail "repository has no commits yet (HEAD is unborn)"
fi

INDEX_DIR="$(mktemp -d "${TMPDIR:-/tmp}/prod-kb-gh-pages.XXXXXX")"
INDEX_FILE="$INDEX_DIR/index"
cleanup() { rm -rf "$INDEX_DIR"; }
trap cleanup EXIT

REAL_INDEX="$(git -C "$REPO" rev-parse --path-format=absolute --git-path index 2>/dev/null || true)"
if [[ -z "$REAL_INDEX" ]]; then
  REAL_INDEX="$(git -C "$REPO" rev-parse --git-path index)"
  if [[ "$REAL_INDEX" != /* ]]; then
    REAL_INDEX="$REPO/$REAL_INDEX"
  fi
fi
if [[ "$INDEX_FILE" == "$REAL_INDEX" ]]; then
  fail "temp GIT_INDEX_FILE resolved to the real index; aborting"
fi

with_index() {
  GIT_INDEX_FILE="$INDEX_FILE" git -C "$REPO" --work-tree="$SITE" "$@"
}

# mkdocs build does not write this marker; mkdocs gh-deploy used to. GitHub Pages needs it.
if [[ -e "$SITE/.nojekyll" && ! -f "$SITE/.nojekyll" ]]; then
  fail ".nojekyll must be a regular file, not a symlink or directory"
fi
if [[ ! -f "$SITE/.nojekyll" ]]; then
  : > "$SITE/.nojekyll"
fi

echo "[$(ts)] Fetching $REMOTE $BRANCH (tracking only; worktree and .git/index unchanged)..."
FETCH_ERR="$INDEX_DIR/fetch.err"
FETCH_OUT="$INDEX_DIR/fetch.out"
set +e
git -C "$REPO" fetch "$REMOTE" "$BRANCH" >"$FETCH_OUT" 2>"$FETCH_ERR"
FETCH_STATUS=$?
set -e
if [[ -s "$FETCH_OUT" ]]; then
  cat "$FETCH_OUT"
fi
PARENT=""
if [[ $FETCH_STATUS -ne 0 ]]; then
  if grep -qiE "couldn't find remote ref|unknown revision|does not exist|couldn't find remote|no such ref" "$FETCH_ERR"; then
    echo "[$(ts)] Remote branch $REMOTE/$BRANCH does not exist yet (first publish)."
    PARENT=""
  else
    cat "$FETCH_ERR" >&2
    fail "git fetch $REMOTE $BRANCH failed"
  fi
else
  PARENT="$(git -C "$REPO" rev-parse --verify "refs/remotes/${REMOTE}/${BRANCH}^{commit}")"
  echo "[$(ts)] Parent $REMOTE/$BRANCH = $PARENT"
fi

# Full snapshot of site/ into the temporary index (not merged against the parent tree).
with_index add -A

missing=()
for req in .nojekyll index.html sitemap.xml; do
  if ! GIT_INDEX_FILE="$INDEX_FILE" git -C "$REPO" ls-files --error-unmatch -- "$req" >/dev/null 2>&1; then
    missing+=("$req")
  fi
done
if [[ ${#missing[@]} -gt 0 ]]; then
  fail "required file(s) missing from site tree: ${missing[*]}"
fi

symlinks=()
while IFS=$'\t' read -r meta path; do
  [[ -n "${path:-}" ]] || continue
  mode="${meta%% *}"
  if [[ "$mode" == "120000" ]]; then
    symlinks+=("$path")
  fi
done < <(GIT_INDEX_FILE="$INDEX_FILE" git -C "$REPO" ls-files --stage)
if [[ ${#symlinks[@]} -gt 0 ]]; then
  fail "symlinks are not allowed in site/ (mode 120000): ${symlinks[*]}"
fi

TREE="$(GIT_INDEX_FILE="$INDEX_FILE" git -C "$REPO" write-tree)"
echo "[$(ts)] site/ tree = $TREE"

if [[ -n "$PARENT" ]]; then
  PARENT_TREE="$(git -C "$REPO" rev-parse "${PARENT}^{tree}")"
  if [[ "$TREE" == "$PARENT_TREE" ]]; then
    echo "[$(ts)] 树与 ${REMOTE}/${BRANCH} 相同，跳过推送 / SKIP: site tree identical to ${PARENT}^{tree} ($TREE); nothing to publish."
    exit 0
  fi
  echo "[$(ts)] Tree differs from ${PARENT}^{tree} ($PARENT_TREE)."
fi

MSG="Publish site from ${SOURCE_SHA} via scripts/publish.sh"
if [[ $DRY_RUN -eq 1 ]]; then
  if [[ -n "$PARENT" ]]; then
    echo "[$(ts)] DRY-RUN: would commit-tree and push --force-with-lease=refs/heads/${BRANCH}:${PARENT} ${REMOTE} <new-commit>:refs/heads/${BRANCH}"
    echo "         message: $MSG"
    echo "         parent:  $PARENT"
    echo "         tree:    $TREE"
  else
    echo "[$(ts)] DRY-RUN: would create first ${BRANCH} commit and push --force-with-lease=refs/heads/${BRANCH}: ${REMOTE} <new-commit>:refs/heads/${BRANCH} (ref must not already exist)"
    echo "         message: $MSG"
    echo "         tree:    $TREE"
  fi
  echo "[$(ts)] ✓ gh-pages 演练完成，未推送 / DONE (dry-run, not pushed)"
  exit 0
fi

# Test-only hook (scripts/dev/test_publish_plumbing.py): after PARENT is resolved
# and the skip/identical check has passed, before commit-tree/push.
if [[ -n "${PRODKB_PUBLISH_BEFORE_PUSH_HOOK:-}" ]]; then
  bash "$PRODKB_PUBLISH_BEFORE_PUSH_HOOK" || fail "before-push test hook failed"
fi

if [[ -n "$PARENT" ]]; then
  COMMIT="$(git -C "$REPO" commit-tree "$TREE" -p "$PARENT" -m "$MSG")"
  LEASE_SPEC="refs/heads/${BRANCH}:${PARENT}"
else
  COMMIT="$(git -C "$REPO" commit-tree "$TREE" -m "$MSG")"
  LEASE_SPEC="refs/heads/${BRANCH}:"
fi
echo "[$(ts)] Created commit $COMMIT ($MSG)"

PUSH_ERR="$INDEX_DIR/push.err"
PUSH_OUT="$INDEX_DIR/push.out"
set +e
git -C "$REPO" push --force-with-lease="$LEASE_SPEC" "$REMOTE" "${COMMIT}:refs/heads/${BRANCH}" >"$PUSH_OUT" 2>"$PUSH_ERR"
PUSH_STATUS=$?
set -e
if [[ -s "$PUSH_OUT" ]]; then
  cat "$PUSH_OUT"
fi
if [[ $PUSH_STATUS -ne 0 ]]; then
  if [[ -s "$PUSH_ERR" ]]; then
    cat "$PUSH_ERR" >&2
  fi
  if grep -qiE 'stale info|cannot lock ref|failed to push|lease|not what we expected|expected commit' "$PUSH_ERR"; then
    fail "${REMOTE}/${BRANCH} moved (force-with-lease rejected against ${LEASE_SPEC}). Refusing to overwrite. Fetch and retry."
  fi
  fail "git push --force-with-lease=${LEASE_SPEC} ${REMOTE} ${COMMIT}:refs/heads/${BRANCH} failed"
fi

echo
echo "[$(ts)] ✓ 已发布 ${COMMIT} 到 ${REMOTE}/${BRANCH} / DONE (published ${COMMIT})"
