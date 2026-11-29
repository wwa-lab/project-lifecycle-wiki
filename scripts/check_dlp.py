"""Check author-controlled inputs and isolate original files from deployment artifacts."""
import argparse
import hashlib
import ipaddress
from pathlib import Path
import re
import os
import sys

from _frontmatter import REPO_ROOT

PRIVATE_DIRS = {"inbox", "raw"}
MAIL_FORMATS = {".eml", ".msg", ".pdf"}
TEXT_FORMATS = {".md", ".yaml", ".yml", ".txt", ".html", ".css", ".json", ".js", ".svg"}
KEY = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|\b(?:AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[\w]{32,}|sk-[\w-]{20,}|AIza[\w-]{35}|xox[baprs]-[\w-]{16,})")
ASSIGNED_SECRET = re.compile(
    r"""(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret)\s*["']?\s*[:=]\s*["']?[a-z0-9_+/=-]{20,}"""
)
HOST = r"(?:[a-z0-9-]+\.)+[a-z]{2,63}"
ADDRESSED = re.compile(rf"(?:[\w.+-]+@|https?://)({HOST})\b", re.I)
BARE = re.compile(r"\b((?:[a-z0-9-]+\.)+(?:com|org|net|io|dev|cloud|internal|local|corp|biz|cn|co|gov|edu|bank|uk|de|jp|info|xyz|lan|intranet))\b(?!\.[a-z])", re.I)
V4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
V6 = re.compile(r"(?<![\w:])(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![\w:])", re.I)


def findings(text):
    # Generated charts use the SVG namespace as an identifier.
    text = text.replace('"http://www.w3.org/2000/svg"', '""')
    if KEY.search(text) or ASSIGNED_SECRET.search(text):
        yield "credential signature"
    for pattern in (ADDRESSED, BARE):
        for match in pattern.finditer(text):
            host = match[1].lower()
            if host != "example.com" and not host.endswith((".example", ".example.com", ".invalid", ".test")):
                yield "non-fictional hostname"
                break
    for pattern in (V4, V6):
        for match in pattern.finditer(text):
            try:
                ip = ipaddress.ip_address(match[0])
            except ValueError:
                continue
            if not ip.is_loopback:
                yield "IP address"
                break


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def inspect(root, site=None):
    if site is not None and not site.is_dir():
        yield site, "missing site directory"
        return
    private_files = [p for folder in PRIVATE_DIRS for p in (root / folder).rglob("*")
                     if p.is_file() and p.name not in {".gitkeep", ".DS_Store"}]
    private_hashes = {digest(p) for p in private_files}
    for folder in ([site] if site else [root / "wiki", root / "data"]):
        for p in folder.rglob("*"):
            rel = p.relative_to(folder)
            if p.is_symlink() or PRIVATE_DIRS.intersection(part.lower() for part in rel.parts):
                yield rel, "private path or symlink"
            elif p.is_file():
                if p.name == ".DS_Store":
                    continue
                if p.suffix.lower() in MAIL_FORMATS or digest(p) in private_hashes:
                    yield rel, "original or processing file"
                elif site and p.suffix.lower() in {".html", ".json", ".xml", ".txt"}:
                    content = p.read_text(encoding="utf-8")
                    # Packed SVG path coordinates can resemble dotted IPv4 addresses.
                    content = re.sub(r'\bd="[Mm][0-9MmZzLlHhVvCcSsQqTtAaEe., +\-]*"', '', content)
                    for prefix in ("http://www.w3.org/2000/svg", "http://www.sitemaps.org/schemas/",
                                   "http://www.w3.org/1999/xhtml",
                                   "https://squidfunk.github.io/mkdocs-material/",
                                   "https://wwa-lab.github.io/project-lifecycle-wiki/"):
                        content = content.replace(prefix, "/")
                    deploy_url = os.environ.get("PRODKB_SITE_URL", "").strip().rstrip("/")
                    if deploy_url:
                        content = content.replace(deploy_url + "/", "/")
                    for reason in findings(content):
                        yield rel, reason
                elif not site:
                    if p.suffix.lower() not in TEXT_FORMATS:
                        yield rel, "unsupported author input"
                    else:
                        for reason in findings(p.name + "\n" + p.read_text(encoding="utf-8")):
                            yield rel, reason
    if not site:
        from ingest_email import extract_source
        for p in private_files:
            content = p.read_bytes().decode("utf-8", errors="ignore")
            if p.suffix.lower() in MAIL_FORMATS:
                try:
                    mail = extract_source(p)
                except Exception:
                    yield p.relative_to(root), "unreadable intake"
                    continue
                content = "\n".join([mail.subject, mail.sender, mail.body, *mail.attachments,
                                     content if p.suffix.lower() == ".eml" else ""])
            for reason in findings(p.name + "\n" + content):
                yield p.relative_to(root), reason


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path)
    args = parser.parse_args()
    errors = list(inspect(REPO_ROOT, args.site))
    for path, reason in errors:
        print(f"DLP blocked {path}: {reason}", file=sys.stderr)
    sys.exit(bool(errors))
