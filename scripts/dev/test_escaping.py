"""Regression tests for HTML/Markdown escaping, fence safety, and auto-kind classification."""

from __future__ import annotations

import email.message
from html.parser import HTMLParser
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from _frontmatter import (  # noqa: E402
    escape_md_inline,
    escape_md_text,
    fenced_code_block,
    md_code_span,
    sanitize_title_text,
    strip_control_chars,
)
import build_portal  # noqa: E402
import close_runbook  # noqa: E402
import ingest_email  # noqa: E402
import validate_frontmatter  # noqa: E402

PYTHON = REPO_ROOT / ".venv" / "bin" / "python"
MKDOCS = REPO_ROOT / ".venv" / "bin" / "mkdocs"
INGEST_SCRIPT = SCRIPTS_DIR / "ingest_email.py"

MD_EXTENSIONS = [
    "tables",
    "admonition",
    "attr_list",
    "md_in_html",
    "toc",
    "pymdownx.details",
    "pymdownx.superfences",
]


def build_injection_eml(
    out_path: Path,
    subject: str,
    sender: str,
    body_text: str,
    attachment_name: str,
) -> None:
    msg = email.message.EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = "support-demo@example.com"
    msg["Date"] = "Fri, 27 Nov 2026 10:00:00 +0800"
    msg.set_content(body_text)
    msg.add_attachment(
        b"synthetic attachment payload\n",
        maintype="text",
        subtype="plain",
        filename=attachment_name,
    )
    out_path.write_bytes(msg.as_bytes())


def extract_dry_run_markdown(stdout: str) -> tuple[dict, str]:
    marker = "\n---\n[DRY-RUN SUMMARY]"
    assert marker in stdout, f"Missing dry-run summary marker in stdout:\n{stdout}"
    md_doc = stdout.split(marker, 1)[0]
    assert md_doc.startswith("---\n"), "Generated markdown missing YAML front matter opener"
    parts = md_doc.split("\n---\n", 1)
    assert len(parts) == 2, "Generated markdown missing YAML front matter closer"
    meta = yaml.safe_load(parts[0][4:])
    assert isinstance(meta, dict), "Front matter did not parse to a dict"
    return meta, parts[1]


def strip_fenced_and_inline_code(md_body: str) -> str:
    no_fences = re.sub(r"(?ms)^(`{3,})[^\n]*\n.*?\n\1\s*$", "", md_body)
    return re.sub(r"(`+)[^`]*\1", "", no_fences)


def test_helpers() -> None:
    # Pipe and newline escaping for tables
    raw = "foo | bar\nbaz <script>alert(1)</script> [x](http://evil.example)"
    cell = escape_md_inline(raw)
    assert "\n" not in cell
    assert "\\|" in cell
    assert "<script" not in cell
    assert "\\[x\\]" in cell

    # Multi-line text escaping preserves newlines
    multi = escape_md_text("line1 <img src=x>\nline2 [a](http://evil.example)")
    assert "\n" in multi
    assert "<img" not in multi
    assert "\\[a\\]" in multi

    # Backtick fence escalation
    block = fenced_code_block("hello\n```python\nprint(1)\n```\nworld", lang="text")
    assert block.startswith("````text\n") and block.endswith("\n````")

    # Code span escalation
    span = md_code_span("`backticks`")
    assert span.startswith("`` ") and span.endswith(" ``")

    # Control char and title angle-bracket sanitisation
    assert strip_control_chars("a\x00b\x7fc\x9fd\ne", preserve_newlines=False) == "abcd e"
    assert "\n" in strip_control_chars("a\x00\nb\x7f", preserve_newlines=True)
    cleaned_title = sanitize_title_text("[FF] OPG <script>alert(1)</script>\x7f | pipe")
    assert "<" not in cleaned_title and ">" not in cleaned_title and "\x7f" not in cleaned_title


class _SecurityHTMLChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.script_bodies: list[str] = []
        self.title_texts: list[str] = []
        self._in_script = False
        self._in_title = False
        self._cur_script: list[str] = []
        self._cur_title: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        self.tags.append((t, attr_map))
        if t == "script":
            self._in_script = True
            self._cur_script = []
        elif t == "title":
            self._in_title = True
            self._cur_title = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script" and self._in_script:
            self._in_script = False
            self.script_bodies.append("".join(self._cur_script))
        elif t == "title" and self._in_title:
            self._in_title = False
            self.title_texts.append("".join(self._cur_title))

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._cur_script.append(data)
        if self._in_title:
            self._cur_title.append(data)


def test_ingest_query_and_ff_escaping() -> None:
    malicious_subject = "[Business Query][OPG] <script>alert(1)</script> [x](http://evil.example) | pipe"
    malicious_sender = "Mallory <script>alert(2)</script> <mallory@example.com>"
    malicious_att = "evil<img src=x>|[a](http://evil.example).txt"
    malicious_body = "\n".join(
        [
            "Hi Team,",
            "",
            "Please check this OPG incident reference in our query:",
            '<img src="https://evil.example/x.png" onerror="alert(1)">',
            "<script>alert(3)</script>",
            "[phish](https://evil.example/phish)",
            "",
            "```text",
            "attempting to break out of triple-backtick fence",
            "```",
            "After fake fence <svg onload=alert(4)>",
        ]
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        eml_query = tmp / "2026-11-27-injection-query.eml"
        build_injection_eml(
            eml_query,
            subject=malicious_subject,
            sender=malicious_sender,
            body_text=malicious_body,
            attachment_name=malicious_att,
        )

        proc = subprocess.run(
            [str(PYTHON), str(INGEST_SCRIPT), str(eml_query), "--kind", "auto", "--dry-run"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"ingest_email.py failed:\n{proc.stderr}\n{proc.stdout}"
        meta, md_body = extract_dry_run_markdown(proc.stdout)

        # F-12 check: body mentioning "incident" in a [Business Query] must classify as runbook (query), not ff
        assert meta["type"] == "runbook", f"Expected type='runbook', got {meta['type']!r}"
        # R2-01 check: ingested title & nav_title strip angle brackets and control chars before truncation
        assert "<" not in meta["title"] and ">" not in meta["title"]
        assert "<" not in meta["nav_title"] and ">" not in meta["nav_title"]
        assert len(meta["nav_title"]) <= 24

        outside_code = strip_fenced_and_inline_code(md_body)
        for bad in ("<script", "<img", "<svg", "[x](http://evil.example)", "[phish](https://evil.example"):
            assert bad not in outside_code, f"Found unescaped {bad!r} outside code blocks/spans:\n{outside_code}"

        assert "````text\n" in md_body, "Expected 4-backtick fence because body contains ```"

        rendered_html = markdown.markdown(md_body, extensions=MD_EXTENSIONS)
        assert not re.search(r"<(?:script|img|svg)\b", rendered_html, re.IGNORECASE), (
            f"Raw dangerous HTML tag survived in rendered HTML:\n{rendered_html}"
        )
        assert "href=\"http://evil.example" not in rendered_html
        assert "href=\"https://evil.example" not in rendered_html

        # Test FF template with malicious Root cause
        eml_ff = tmp / "2026-11-27-injection-ff.eml"
        ff_body = "\n".join(
            [
                "System: OPG",
                "Severity: P2",
                "Root cause: <script>alert(9)</script> [bad](http://evil.example) | pipe",
                "Resolved in: 1.5 hours",
                "",
                '<img src="https://evil.example/ff.png">',
            ]
        )
        build_injection_eml(
            eml_ff,
            subject="[FF Reviewed][P2][OPG] <img src=x> Timeout | pipe",
            sender="Pat <script>alert(8)</script> <pat@example.com>",
            body_text=ff_body,
            attachment_name="ff_trace.txt",
        )
        proc_ff = subprocess.run(
            [str(PYTHON), str(INGEST_SCRIPT), str(eml_ff), "--kind", "auto", "--dry-run"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc_ff.returncode == 0, f"FF ingest failed:\n{proc_ff.stderr}"
        ff_meta, ff_md_body = extract_dry_run_markdown(proc_ff.stdout)
        assert ff_meta["type"] == "ff", f"Expected type='ff', got {ff_meta['type']!r}"
        ff_html = markdown.markdown(ff_md_body, extensions=MD_EXTENSIONS)
        assert not re.search(r"<(?:script|img|svg)\b", ff_html, re.IGNORECASE), (
            f"Raw HTML tag survived in FF HTML:\n{ff_html}"
        )
        assert "href=\"http://evil.example" not in ff_html

    # Unit check for auto-kind edge case: body mentions 'incident' without FF subject/header
    assert ingest_email.infer_kind("auto", "Customer payout question", "We saw an incident last week.") == "query"
    assert ingest_email.infer_kind("auto", "[FF Reviewed][P2][OPG] Timeout", "Root cause: pool") == "ff"
    assert ingest_email.infer_kind("auto", "[Business Query] OPG delay", "Incident ID mentioned in passing") == "query"

    # R2-01 / R2-05 / R2-10 validator checks on hostile title & source_file
    base_rec = {
        "id": "FF-2026-9001",
        "title": "Normal Title",
        "stage": "07-maintenance",
        "type": "ff",
        "system": "OPG",
        "date": "2026-11-27",
        "status": "open",
        "tags": ["ff", "opg"],
        "links": ["SYS-OPG"],
        "severity": "P3",
        "root_cause": "TBD",
        "time_to_resolve": 0.0,
        "recurrence": 1,
    }
    for bad_key, bad_val in (
        ("title", "OPG <script>alert(1)</script>"),
        ("nav_title", "<img src=x>"),
        ("nav_title_en", "</title><script>"),
        ("title", "Bad\x7fControl"),
    ):
        rec = dict(base_rec)
        rec[bad_key] = bad_val
        errs = validate_frontmatter.validate_record("wiki/07-maintenance/ff/FF-2026-9001.md", rec, {"OPG", "n/a"}, check_source_exists=False)
        assert errs, f"Validator failed to reject {bad_key}={bad_val!r}"

    esc_rec = dict(base_rec, source_format="manual", source_file="../../etc/passwd")
    errs = validate_frontmatter.validate_record("wiki/07-maintenance/ff/FF-2026-9001.md", esc_rec, {"OPG", "n/a"}, check_source_exists=False)
    assert any("escapes repository root" in e for e in errs), f"Expected repo-root escape error, got: {errs}"


def test_attr_list_and_extension_escaping() -> None:
    """R2-03: verify attr_list, heading #, admonition, details, superfences, and emphasis escapes."""
    payloads = [
        "{: autofocus tabindex=0 onfocus=alert(1) style=background:url(https://evil.example/beacon) }",
        "{.injected-cls onmouseover=alert(1)}",
        "*Admin*{: onmouseover=alert(1)}",
        "_User_{: onclick=alert(1)}",
        "## Fake Injected Heading",
        "!!! danger \"Injected\"\n    alert(1)",
        "??? danger \"Injected\"\n    alert(1)",
        "~~~text\nfake fence\n~~~",
        "Setext\n---",
        "Setext2\n===",
        "`inline` code",
    ]
    md_parts = [f"# RB-9999: {escape_md_inline(payloads[0])}", ""]
    md_parts.extend(["| Col |", "| --- |"])
    for p in payloads:
        md_parts.append(f"| {escape_md_inline(p)} |")
    md_parts.append("")
    for p in payloads:
        md_parts.append(escape_md_text(p))
        md_parts.append("")

    rendered = markdown.markdown("\n".join(md_parts), extensions=MD_EXTENSIONS)
    checker = _SecurityHTMLChecker()
    checker.feed(rendered)
    checker.close()
    for tag, attrs in checker.tags:
        for attr_name, attr_val in attrs.items():
            assert not attr_name.startswith("on"), f"Unexpected event handler {attr_name!r} on <{tag}>: {attrs}"
            assert attr_name not in {"autofocus", "style", "tabindex"}, (
                f"attr_list injected {attr_name!r} onto <{tag}>: {attrs}"
            )
            if attr_val:
                assert "injected-cls" not in attr_val, f"attr_list injected class onto <{tag}>: {attrs}"
        assert tag not in {"h2", "details", "pre", "code", "em"}, (
            f"Unexpected Markdown block/inline tag <{tag}> in rendered HTML:\n{rendered}"
        )
        if tag == "div" and "admonition" in (attrs.get("class") or ""):
            raise AssertionError(f"Admonition block injected in rendered HTML:\n{rendered}")


def test_close_runbook_fence_awareness() -> None:
    """R2-02: ensure close_runbook.update_section ignores ## headings inside ``` and ~~~ fences."""
    for fence_open, fence_close in (("````text", "````"), ("~~~~text", "~~~~")):
        body = (
            "# RB-9001: Test\n\n"
            "## Symptom / Business query\n\n"
            f"{fence_open}\n"
            "First line\n"
            "```text\n"
            "nested shorter fence\n"
            "```\n"
            "## Result fed back\n\n"
            "TODO (human)\n\n"
            "## Resolution\n"
            "<script>alert(1)</script>\n"
            '<img src="https://evil.example/pwn.png" onerror="alert(1)">\n'
            f"{fence_close}\n\n"
            "## Result fed back\n\n"
            "TODO (human): Paste sanitized read-only query outputs fed back by the operator.\n\n"
            "## Resolution\n\n"
            "TODO (human): Record final resolution steps via `scripts/close_runbook.py`.\n\n"
            "## Related\n\n"
            "- [SYS-OPG](../systems/opg.md)\n"
        )
        updated = close_runbook.update_section(body, "Result fed back", fenced_code_block("rows = 1", lang="text"))
        updated = close_runbook.update_section(updated, "Resolution", escape_md_text("Closed safely {: autofocus }"))

        # The fake headings inside the email fence must remain intact inside the outer fence
        assert "## Result fed back\n\nTODO (human)\n\n## Resolution\n<script>alert(1)</script>" in updated
        rendered = markdown.markdown(updated, extensions=MD_EXTENSIONS)
        assert not re.search(r"<(?:script|img|svg)\b", rendered, re.IGNORECASE), (
            f"Fence breakout leaked raw HTML tag:\n{rendered}"
        )
        checker = _SecurityHTMLChecker()
        checker.feed(rendered)
        checker.close()
        for tag, attrs in checker.tags:
            assert "autofocus" not in attrs, f"attr_list injected autofocus on <{tag}>: {attrs}"


def _assert_safe_built_html(html_path: Path, *, check_no_double_amp: bool = False) -> None:
    raw = html_path.read_text(encoding="utf-8")
    checker = _SecurityHTMLChecker()
    checker.feed(raw)
    checker.close()

    for body in checker.script_bodies:
        assert "alert(" not in body, f"XSS script body survived in {html_path}: {body!r}"
    for title_txt in checker.title_texts:
        assert not re.search(r"<\s*(?:script|img|iframe|svg)\b", title_txt, re.IGNORECASE), (
            f"Raw HTML tag in <title> of {html_path}: {title_txt!r}"
        )

    for tag, attrs in checker.tags:
        for k, v in attrs.items():
            assert not k.startswith("on"), f"Inline event handler {k!r} on <{tag}> in {html_path}: {attrs}"
            if k == "autofocus":
                raise AssertionError(f"Injected autofocus attribute on <{tag}> in {html_path}: {attrs}")
            if v and k != "title":
                v_low = v.lower()
                assert not v_low.lstrip().startswith("javascript:"), (
                    f"javascript: URI in {k} on <{tag}> in {html_path}: {v!r}"
                )
                assert "evil.example" not in v_low, (
                    f"External evil.example URL in {k} on <{tag}> in {html_path}: {v!r}"
                )
        if tag in {"img", "iframe", "svg"} and attrs.get("src") == "x":
            raise AssertionError(f"Injected <{tag} src=x> in {html_path}")

    if check_no_double_amp:
        assert "&amp;amp;" not in raw, f"Double-escaped ampersand found in {html_path}"


def test_mkdocs_build_xss_defense() -> None:
    """R2-01 build-level check: hostile subject ingested + raw hook fallback in strict MkDocs build."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_repo = Path(tmpdir) / "repo"
        tmp_repo.mkdir()
        shutil.copy2(REPO_ROOT / "mkdocs.yml", tmp_repo / "mkdocs.yml")
        shutil.copytree(REPO_ROOT / "data", tmp_repo / "data")
        shutil.copytree(REPO_ROOT / "scripts", tmp_repo / "scripts")
        shutil.copytree(REPO_ROOT / "wiki", tmp_repo / "wiki")
        shutil.copytree(REPO_ROOT / "raw", tmp_repo / "raw")
        (tmp_repo / "inbox").mkdir()

        hostile_subject = (
            "[FF] OPG <script>alert(1)</script> "
            '<img src=x onerror=alert(1)> '
            '<iframe src="javascript:alert(1)"></iframe> '
            "[click](javascript:alert(1)) "
            "[click](http://evil.example) | pipe {: autofocus onfocus=alert(1)}"
        )
        hostile_eml = tmp_repo / "inbox" / "2026-11-28-hostile-xss.eml"
        build_injection_eml(
            hostile_eml,
            subject=hostile_subject,
            sender='Attacker <script>alert(2)</script> <evil@example.com>',
            body_text="System: OPG\nSeverity: P2\nRoot cause: {: style=background:url(https://evil.example/rc) }\nResolved in: 1 hour\n\n<script>alert(3)</script>",
            attachment_name="att<svg onload=alert(4)>.txt",
        )

        env = dict(os.environ, NO_MKDOCS_2_WARNING="1")
        for cmd in (
            [str(PYTHON), "scripts/ingest_email.py", "--all"],
            [str(PYTHON), "scripts/validate_frontmatter.py"],
            [str(PYTHON), "scripts/build_portal.py"],
            [str(PYTHON), "scripts/sync_nav.py"],
            [str(PYTHON), "scripts/build_mi.py"],
            [str(MKDOCS), "build", "--strict"],
        ):
            r = subprocess.run(cmd, cwd=tmp_repo, env=env, capture_output=True, text=True, check=False)
            assert r.returncode == 0, f"{cmd} failed:\n{r.stdout}\n{r.stderr}"

        site_dir = tmp_repo / "site"
        # Draft gate check: drafts (FF-2026-0006, 0007, and newly ingested draft 0008) must NOT be built.
        for draft_ff in ("FF-2026-0006", "FF-2026-0007", "FF-2026-0008"):
            assert not (site_dir / "07-maintenance" / "ff" / draft_ff).exists(), f"Draft {draft_ff} leaked into EN site"
            assert not (site_dir / "zh" / "07-maintenance" / "ff" / draft_ff).exists(), f"Draft {draft_ff} leaked into ZH site"

        # Case A2: Promote newly ingested hostile FF-2026-0008 to published and verify full validator + portal + strict build stay XSS-safe.
        ingested_ff = tmp_repo / "wiki" / "07-maintenance" / "ff" / "FF-2026-0008.md"
        assert ingested_ff.is_file(), f"Expected ingested file {ingested_ff}"
        raw_text = ingested_ff.read_text(encoding="utf-8")
        fm_part, body_part = raw_text[4:].split("\n---\n", 1)
        ff_meta = yaml.safe_load(fm_part)
        ff_meta["status"] = "closed"
        ff_meta["tags"] = [t for t in (ff_meta.get("tags") or []) if str(t).lower() != "draft"]
        ff_meta["project"] = "beacon-ops"
        ff_meta["published"] = "2026-11-28"
        ingested_ff.write_text(
            "---\n" + yaml.safe_dump(ff_meta, allow_unicode=True, sort_keys=False).strip() + "\n---\n" + body_part,
            encoding="utf-8",
        )
        for cmd in (
            [str(PYTHON), "scripts/validate_frontmatter.py"],
            [str(PYTHON), "scripts/build_portal.py"],
            [str(PYTHON), "scripts/sync_nav.py"],
            [str(PYTHON), "scripts/build_mi.py"],
        ):
            r = subprocess.run(cmd, cwd=tmp_repo, env=env, capture_output=True, text=True, check=False)
            assert r.returncode == 0, f"Post-promotion {cmd} failed:\n{r.stdout}\n{r.stderr}"

        # Case B: defense-in-depth hook test with raw HTML injected directly into front matter + mkdocs.yml nav
        raw_ff_1 = tmp_repo / "wiki" / "07-maintenance" / "ff" / "FF-2026-9999.md"
        raw_ff_1.write_text(
            "---\n"
            "id: FF-2026-9999\n"
            'title: "OPG <script>alert(99)</script><img src=\\"https://evil.example/pwn.png\\" onerror=\\"alert(99)\\"><iframe src=\\"javascript:alert(99)\\"></iframe>"\n'
            'nav_title: "OPG <script>alert(99)</script>"\n'
            "project: beacon-ops\n"
            "stage: 07-maintenance\n"
            "type: ff\n"
            "system: OPG\n"
            "date: 2026-11-28\n"
            "published: 2026-11-28\n"
            "status: closed\n"
            "tags: [ff, opg]\n"
            "links: [SYS-OPG]\n"
            "severity: P3\n"
            'root_cause: "Hook test"\n'
            "time_to_resolve: 0.5\n"
            "recurrence: 1\n"
            "---\n\n"
            "# FF-2026-9999: Safe body\n",
            encoding="utf-8",
        )
        raw_ff_2 = tmp_repo / "wiki" / "07-maintenance" / "ff" / "FF-2026-9998.md"
        raw_ff_2.write_text(
            "# FF-2026-9998 &lt;script&gt;alert(98)&lt;/script&gt;\n\nBody without meta.title.\n",
            encoding="utf-8",
        )
        mkdocs_txt = (tmp_repo / "mkdocs.yml").read_text(encoding="utf-8")
        mkdocs_txt, n_sub = re.subn(
            r"^([ \t]*)- Firefighting \(FF\):\n",
            lambda m: (
                f"{m.group(1)}- Firefighting (FF):\n"
                f'{m.group(1)}    - "FF-2026-9999 <script>alert(99)</script>": 07-maintenance/ff/FF-2026-9999.md\n'
                f'{m.group(1)}    - "FF-2026-9998 <script>alert(98)</script>": 07-maintenance/ff/FF-2026-9998.md\n'
            ),
            mkdocs_txt,
            count=1,
            flags=re.MULTILINE,
        )
        assert n_sub == 1, "Failed to inject test FF nav items into mkdocs.yml"
        assert "FF-2026-9999" in mkdocs_txt
        (tmp_repo / "mkdocs.yml").write_text(mkdocs_txt, encoding="utf-8")

        build_res = subprocess.run(
            [str(MKDOCS), "build", "--strict"],
            cwd=tmp_repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert build_res.returncode == 0, f"mkdocs build --strict failed:\n{build_res.stdout}\n{build_res.stderr}"

        targets = [
            site_dir / "index.html",
            site_dir / "zh" / "index.html",
            site_dir / "projects" / "beacon-ops" / "index.html",
            site_dir / "zh" / "projects" / "beacon-ops" / "index.html",
            site_dir / "07-maintenance" / "index.html",
            site_dir / "zh" / "07-maintenance" / "index.html",
            site_dir / "07-maintenance" / "ff" / "FF-2026-9999" / "index.html",
            site_dir / "07-maintenance" / "ff" / "FF-2026-9998" / "index.html",
            site_dir / "zh" / "07-maintenance" / "ff" / "FF-2026-9999" / "index.html",
            site_dir / "zh" / "07-maintenance" / "ff" / "FF-2026-0008" / "index.html",
        ]
        # Published FFs: FF-2026-0001..0005, promoted 0008, plus injected 9998 & 9999
        published_ffs = sorted((site_dir / "07-maintenance" / "ff").glob("FF-2026-*/index.html"))
        assert len(published_ffs) == 8, f"Expected 8 published FF pages, got {published_ffs}"
        targets.extend(published_ffs)

        for html_file in targets:
            assert html_file.exists(), f"Missing built HTML file: {html_file}"
            _assert_safe_built_html(html_file, check_no_double_amp=True)


def test_build_portal_escaping() -> None:
    """Verify build_portal.py HTML-escapes hostile project names, artifact titles, and config labels."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        data_dir = tmp / "data"
        wiki_dir = tmp / "wiki"
        data_dir.mkdir()
        (wiki_dir / "reports").mkdir(parents=True)

        (data_dir / "projects.yaml").write_text(
            """defaults:
  weekly_report_project: evil-proj

projects:
  - id: evil-proj
    name_en: 'Evil <script>alert(1)</script> Project & "Quotes"'
    name_zh: '恶意 <img src=x onerror=alert(2)> 项目 & "引号"'
    current_stage: 03-build
    order: 1
""",
            encoding="utf-8",
        )
        (data_dir / "topics.yaml").write_text(
            """topics:
  - id: sec
    name_en: 'Topic <svg onload=alert(3)>'
    name_zh: '主题 <script>alert(4)</script>'
""",
            encoding="utf-8",
        )
        (data_dir / "scenarios.yaml").write_text(
            """scenarios:
  - id: release
    name_en: 'Scenario <img src=x onerror=alert(5)>'
    name_zh: '场景 <script>alert(6)</script>'
    sop: []
    skills: []
    prompts: []
    examples: []
""",
            encoding="utf-8",
        )
        (data_dir / "evidence.yaml").write_text("window:\n  start: 2026-11-01\n  end: 2026-11-30\n", encoding="utf-8")

        (wiki_dir / "reports" / "RPT-XSS.md").write_text(
            """---
id: RPT-XSS
title: '<script>alert(7)</script><img src="https://evil.example/x.png" onerror="alert(8)"> [click](http://evil.example)'
project: evil-proj
stage: 03-build
type: report
system: n/a
date: 2026-11-15
published: 2026-11-15
status: done
tags: [report]
links: [HUB-ROOT]
---

# RPT-XSS
""",
            encoding="utf-8",
        )

        build_portal.build_portal(wiki_dir=wiki_dir, data_dir=data_dir)
        for rel in (
            "index.md",
            "index.zh.md",
            "projects/evil-proj.md",
            "projects/evil-proj.zh.md",
        ):
            md_txt = (wiki_dir / rel).read_text(encoding="utf-8")
            md_body = md_txt.split("\n---\n", 1)[1]
            rendered = markdown.markdown(md_body, extensions=MD_EXTENSIONS)
            checker = _SecurityHTMLChecker()
            checker.feed(rendered)
            checker.close()
            assert not checker.script_bodies, f"Unescaped <script> in {rel}: {checker.script_bodies}"
            for tag, attrs in checker.tags:
                assert tag not in {"script", "img", "svg", "iframe"}, f"Forbidden <{tag}> in {rel}: {attrs}"
                for k in attrs:
                    assert not k.startswith("on"), f"Inline handler {k} in {rel}: {attrs}"
            assert "<script>" not in rendered and "<img " not in rendered and "<svg " not in rendered
            assert "&lt;script&gt;" in rendered or "&lt;img " in rendered


def main() -> int:
    test_helpers()
    test_ingest_query_and_ff_escaping()
    test_attr_list_and_extension_escaping()
    test_close_runbook_fence_awareness()
    test_mkdocs_build_xss_defense()
    test_build_portal_escaping()
    print(
        "PASS: test_escaping.py verified HTML/Markdown escaping, attr_list/fence safety, "
        "auto-kind classification, portal escaping, and strict MkDocs build XSS defense."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
