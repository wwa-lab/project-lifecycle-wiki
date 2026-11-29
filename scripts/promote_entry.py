"""Promote a reviewed FF, report, learning entry or reusable asset in the local wiki."""
import argparse
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
import sys

from _frontmatter import WIKI_DIR, iter_wiki_markdown, parse_frontmatter
from _portal_config import DEFAULT_DATA_DIR
from _portal_model import DRAFT_TOKENS, LEARN_TYPES, REUSE_TYPES, is_published
from close_runbook import dump_frontmatter
from validate_frontmatter import validate_directory


def replace_text(path, content):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    staged = Path(tmp.name)
    staged.chmod(path.stat().st_mode)
    staged.replace(path)


def promote(entry_id, received, published, project=None, wiki=WIKI_DIR, data=DEFAULT_DATA_DIR, *, uses=()):
    matches = []
    for path in iter_wiki_markdown(wiki_dir=wiki):
        meta, body, err = parse_frontmatter(path)
        if not err and meta.get("id") == entry_id:
            matches.append((path, meta, body))
    if len(matches) != 1:
        raise ValueError("Expected exactly one primary page with the supplied ID")
    path, meta, body = matches[0]
    if meta.get("type") not in LEARN_TYPES | REUSE_TYPES | {"ff", "report"}:
        raise ValueError("Supported types are FF, report, learning items and reusable assets")
    if is_published(meta):
        raise ValueError("Entry is already confirmed")
    received = received or meta.get("received")
    if not received or date.fromisoformat(str(received)) > published:
        raise ValueError("Supply the actual --received date on or before publication")
    changes = dict(received=received, published=published,
                   status="closed" if meta["type"] == "ff" else "done")
    if uses:
        changes["uses"] = list(dict.fromkeys([*(meta.get("uses") or []), *uses]))
    if project:
        changes["project"] = project
    translation = path.with_suffix(".zh.md")
    pages = []
    if translation.is_file():
        local, local_body, err = parse_frontmatter(translation)
        if err:
            raise ValueError(err)
        pages.append((translation, local, local_body))
    pages.append((path, meta, body))
    originals = {}
    try:
        for target, fields, text in pages:
            for key, value in changes.items():
                if target == path or key in fields:
                    fields[key] = value
            fields.pop("draft", None)
            if "tags" in fields:
                fields["tags"] = [t for t in fields["tags"] if t.strip().lower() not in DRAFT_TOKENS]
            originals[target] = target.read_text(encoding="utf-8")
            replace_text(target, dump_frontmatter(fields) + "\n" + text)
        if validate_directory(wiki, data):
            raise ValueError("Validation failed. Original pages restored.")
    except BaseException:
        for target, original in originals.items():
            replace_text(target, original)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("--received", type=date.fromisoformat)
    parser.add_argument("--published", type=date.fromisoformat, default=date.today())
    parser.add_argument("--project")
    parser.add_argument("--uses", action="append", default=[], help="Add a reusable asset ID (repeatable)")
    args = parser.parse_args()
    try:
        promote(args.id, args.received, args.published, args.project, uses=args.uses)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
