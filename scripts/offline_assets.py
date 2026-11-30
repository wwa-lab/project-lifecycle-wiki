"""Rewrite and verify that the built site does not fetch external runtime assets."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse
import re

# Public CDNs Material may try to fetch at runtime (dynamic script loader).
CDN_URL_REWRITES = (
    (
        "https://unpkg.com/resize-observer-polyfill",
        "assets/javascripts/resize-observer-polyfill.js",
    ),
    (
        "https://unpkg.com/mermaid@11/dist/mermaid.min.js",
        "assets/javascripts/mermaid-stub.js",
    ),
)

# Hosts that must not appear as fetchable asset URLs (or leftover loader strings).
FORBIDDEN_CDN_HOSTS = (
    "unpkg.com",
    "cdn.jsdelivr.net",
    "jsdelivr.net",
    "cdnjs.cloudflare.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "polyfill.io",
    "cdnjs.cloudflare.com",
    "www.googletagmanager.com",
    "www.google-analytics.com",
    "google-analytics.com",
    "www.google.com",
)

ASSET_TAGS = {
    "script": ("src",),
    "link": ("href",),
    "img": ("src",),
    "source": ("src",),
    "iframe": ("src",),
    "video": ("src", "poster"),
    "audio": ("src",),
    "embed": ("src",),
    "track": ("src",),
    "object": ("data",),
}

CSS_URL_RE = re.compile(
    r"""(?:@import\s+|url\(\s*)(?P<quote>['"]?)(?P<url>.*?)(?P=quote)\s*\)?""",
    re.IGNORECASE | re.DOTALL,
)
# Narrower url() / @import matcher that stops at ) or quote.
CSS_ASSET_RE = re.compile(
    r"""(?x)
    (?:
        @import\s+(?:url\(\s*)?['"](?P<imp>[^'"]+)['"]
        |
        url\(\s*['"]?(?P<url>[^'")\s]+)['"]?\s*\)
    )
    """,
    re.IGNORECASE,
)


def site_prefix(site_url: str) -> str:
    path = urlparse((site_url or "").strip()).path or "/"
    if not path.startswith("/"):
        path = "/" + path
    return path.rstrip("/")


def is_allowed_url(url: str, *, site_url: str, page_url: str | None = None) -> bool:
    raw = (url or "").strip()
    if not raw or raw.startswith("#") or raw.startswith("data:") or raw.startswith("blob:"):
        return True
    if raw.startswith("javascript:") or raw.startswith("mailto:") or raw.startswith("tel:"):
        return True
    if raw.startswith("//"):
        raw = "https:" + raw
    base = (page_url or site_url or "https://localhost/").rstrip("/") + "/"
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        # relative or root-path — same site
        return True
    parsed = urlparse(urljoin(base, raw))
    if parsed.scheme not in {"http", "https"}:
        return True
    allowed = urlparse((site_url or "").strip() or "https://wwa-lab.github.io/project-lifecycle-wiki/")
    if parsed.netloc != allowed.netloc:
        return False
    allowed_path = (allowed.path or "/").rstrip("/") or ""
    got = parsed.path or "/"
    if not allowed_path:
        return True
    return got == allowed_path or got.startswith(allowed_path + "/")


def rewrite_site_cdn_urls(site_dir: Path, site_url: str) -> list[str]:
    """Replace known Material CDN loader URLs with same-site vendored paths."""
    prefix = site_prefix(site_url)
    changed: list[str] = []
    for path in sorted(site_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".js", ".css", ".html", ".map"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        new = text
        for remote, local in CDN_URL_REWRITES:
            local_url = f"{prefix}/{local}" if prefix else f"/{local}"
            if remote in new:
                new = new.replace(remote, local_url)
            proto_rel = remote.replace("https:", "", 1)
            if proto_rel.startswith("//") and proto_rel in new:
                new = new.replace(proto_rel, local_url)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed.append(path.relative_to(site_dir).as_posix())
    return changed


class _AssetParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.assets: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        keys = ASSET_TAGS.get(tag)
        if not keys:
            return
        data = {k: v for k, v in attrs if v is not None}
        for key in keys:
            val = data.get(key)
            if val:
                self.assets.append((f"{tag}[{key}]", val))
        style = data.get("style")
        if style:
            for match in CSS_ASSET_RE.finditer(style):
                url = match.group("imp") or match.group("url")
                if url:
                    self.assets.append((f"{tag}[style]", url))


def iter_css_assets(text: str) -> list[str]:
    urls: list[str] = []
    for match in CSS_ASSET_RE.finditer(text):
        url = match.group("imp") or match.group("url")
        if url:
            urls.append(url)
    return urls


def _page_url(site_url: str, rel: Path) -> str:
    base = (site_url or "").rstrip("/") + "/"
    return urljoin(base, rel.as_posix())


def find_external_assets(site_dir: Path, site_url: str) -> list[str]:
    """Return human-readable findings for disallowed external asset URLs."""
    errors: list[str] = []
    if not site_dir.is_dir():
        return [f"missing site directory: {site_dir}"]

    for path in sorted(site_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(site_dir)
        suffix = path.suffix.lower()
        if suffix in {".html", ".htm"}:
            parser = _AssetParser()
            parser.feed(path.read_text(encoding="utf-8", errors="replace"))
            page = _page_url(site_url, rel)
            for where, url in parser.assets:
                if not is_allowed_url(url, site_url=site_url, page_url=page):
                    errors.append(f"{rel.as_posix()}: {where} -> {url}")
        elif suffix == ".css":
            text = path.read_text(encoding="utf-8", errors="replace")
            page = _page_url(site_url, rel)
            for url in iter_css_assets(text):
                if not is_allowed_url(url, site_url=site_url, page_url=page):
                    errors.append(f"{rel.as_posix()}: css url() -> {url}")
        if suffix in {".html", ".htm", ".js", ".css"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            for host in FORBIDDEN_CDN_HOSTS:
                if host in text:
                    # data: and already-rewritten same-site paths are fine;
                    # leftover CDN hostnames in loaders or tags are not.
                    errors.append(f"{rel.as_posix()}: contains CDN hostname {host}")
                    break
    return errors


def check_offline_assets(site_dir: Path, site_url: str) -> list[str]:
    return find_external_assets(site_dir, site_url)
