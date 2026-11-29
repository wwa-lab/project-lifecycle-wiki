"""Generate clearly fictional M1 sample inputs (.msg via pure-Python MS-CFB v3 writer, .pdf via reportlab).

All generated content is strictly FAKE DATA POC (`Example Corp`, `@example.com`,
fictional systems `OPG` / `NBS` / `ACL`, synthetic IDs).
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import struct
import sys
from pathlib import Path

import extract_msg
import pypdf
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / ".tmp-samples"
RAW_DIR = REPO_ROOT / "raw"

SECTOR_SIZE = 512
MINI_SECTOR_SIZE = 64
MINI_STREAM_CUTOFF = 4096
FREESECT = 0xFFFFFFFF
ENDOFCHAIN = 0xFFFFFFFE
FATSECT = 0xFFFFFFFD
NOSTREAM = 0xFFFFFFFF


def datetime_to_filetime(value: dt.datetime) -> int:
    """Convert a UTC-aware or naive datetime to Windows 100-ns FILETIME since 1601-01-01."""
    if value.tzinfo is None:
        utc_dt = value.replace(tzinfo=dt.timezone.utc)
    else:
        utc_dt = value.astimezone(dt.timezone.utc)
    epoch = dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc)
    delta = utc_dt - epoch
    return int(delta.total_seconds() * 10_000_000)


def cfb_name_key(name: str) -> tuple[int, str]:
    """MS-CFB directory entry sort key: shorter length first, then uppercase codepoint."""
    return (len(name), name.upper())


def pack_dir_entry(
    name: str,
    obj_type: int,
    color: int,
    left_id: int,
    right_id: int,
    child_id: int,
    start_sector: int,
    stream_size: int,
) -> bytes:
    encoded_name = name.encode("utf-16-le") + b"\x00\x00"
    if len(encoded_name) > 64:
        raise ValueError(f"CFB entry name too long: {name!r}")
    name_field = encoded_name.ljust(64, b"\x00")
    name_len = len(encoded_name)
    return struct.pack(
        "<64sHBBIII16sIQQIQ",
        name_field,
        name_len,
        obj_type,
        color,
        left_id,
        right_id,
        child_id,
        b"\x00" * 16,
        0,
        0,
        0,
        start_sector,
        stream_size,
    )


def build_cfb_v3(streams: dict[str, bytes]) -> bytes:
    """Build a valid MS-CFB v3 (512-byte sector) binary image from top-level streams."""
    sorted_names = sorted(streams.keys(), key=cfb_name_key)

    # Separate mini-stream (< 4096 bytes) vs regular-sector streams (>= 4096 bytes).
    mini_chunks: list[bytes] = []
    mini_fat: list[int] = []
    regular_chunks: list[bytes] = []
    fat: list[int] = []

    def alloc_regular_chain(data: bytes) -> tuple[int, int]:
        if not data:
            return ENDOFCHAIN, 0
        start = len(fat)
        num_sectors = math.ceil(len(data) / SECTOR_SIZE)
        padded = data.ljust(num_sectors * SECTOR_SIZE, b"\x00")
        for i in range(num_sectors):
            regular_chunks.append(padded[i * SECTOR_SIZE : (i + 1) * SECTOR_SIZE])
            fat.append(start + i + 1 if i + 1 < num_sectors else ENDOFCHAIN)
        return start, len(data)

    def alloc_mini_chain(data: bytes) -> tuple[int, int]:
        if not data:
            return ENDOFCHAIN, 0
        start = len(mini_fat)
        num_mini = math.ceil(len(data) / MINI_SECTOR_SIZE)
        padded = data.ljust(num_mini * MINI_SECTOR_SIZE, b"\x00")
        for i in range(num_mini):
            mini_chunks.append(padded[i * MINI_SECTOR_SIZE : (i + 1) * MINI_SECTOR_SIZE])
            mini_fat.append(start + i + 1 if i + 1 < num_mini else ENDOFCHAIN)
        return start, len(data)

    stream_meta: dict[str, tuple[int, int]] = {}
    for name in sorted_names:
        payload = streams[name]
        if len(payload) < MINI_STREAM_CUTOFF:
            stream_meta[name] = alloc_mini_chain(payload)
        else:
            stream_meta[name] = alloc_regular_chain(payload)

    # Allocate the mini-stream container in regular sectors (if non-empty).
    mini_stream_blob = b"".join(mini_chunks)
    if mini_stream_blob:
        mini_stream_start, mini_stream_size = alloc_regular_chain(mini_stream_blob)
    else:
        mini_stream_start, mini_stream_size = ENDOFCHAIN, 0

    # Allocate MiniFAT sectors in regular sectors (if non-empty).
    if mini_fat:
        minifat_entries_per_sector = SECTOR_SIZE // 4
        minifat_sectors = math.ceil(len(mini_fat) / minifat_entries_per_sector)
        padded_minifat = mini_fat + [FREESECT] * (minifat_sectors * minifat_entries_per_sector - len(mini_fat))
        minifat_bytes = struct.pack(f"<{len(padded_minifat)}I", *padded_minifat)
        minifat_start, _ = alloc_regular_chain(minifat_bytes)
    else:
        minifat_start = ENDOFCHAIN
        minifat_sectors = 0

    # Build balanced BST indices for sorted stream entries (directory index 1..N).
    n = len(sorted_names)
    tree_links: dict[int, tuple[int, int]] = {}

    def build_bst(lo: int, hi: int) -> int:
        if lo > hi:
            return NOSTREAM
        mid = (lo + hi) // 2
        left_idx = build_bst(lo, mid - 1)
        right_idx = build_bst(mid + 1, hi)
        tree_links[mid + 1] = (left_idx, right_idx)
        return mid + 1

    root_child_id = build_bst(0, n - 1)

    dir_entries: list[bytes] = [
        pack_dir_entry(
            name="Root Entry",
            obj_type=5,
            color=1,
            left_id=NOSTREAM,
            right_id=NOSTREAM,
            child_id=root_child_id,
            start_sector=mini_stream_start,
            stream_size=mini_stream_size,
        )
    ]
    for idx, name in enumerate(sorted_names, start=1):
        left_id, right_id = tree_links[idx]
        s_start, s_size = stream_meta[name]
        dir_entries.append(
            pack_dir_entry(
                name=name,
                obj_type=2,
                color=1,
                left_id=left_id,
                right_id=right_id,
                child_id=NOSTREAM,
                start_sector=s_start,
                stream_size=s_size,
            )
        )

    # Pad directory entries to a multiple of 4 (4 x 128B = 512B sector).
    while len(dir_entries) % 4 != 0:
        dir_entries.append(b"\x00" * 128)
    dir_blob = b"".join(dir_entries)
    dir_start, _ = alloc_regular_chain(dir_blob)

    # Compute FAT sector count iteratively (since FAT itself occupies sectors in the FAT!).
    entries_per_fat = SECTOR_SIZE // 4
    num_data_sectors = len(fat)
    num_fat_sectors = 1
    while True:
        total_sectors = num_data_sectors + num_fat_sectors
        needed = math.ceil(total_sectors / entries_per_fat)
        if needed == num_fat_sectors:
            break
        num_fat_sectors = needed

    if num_fat_sectors > 109:
        raise ValueError("Sample .msg exceeds single-header DIFAT capacity (> 109 FAT sectors)")

    fat_sector_ids = [len(fat) + i for i in range(num_fat_sectors)]
    full_fat = fat + [FATSECT] * num_fat_sectors
    total_fat_slots = num_fat_sectors * entries_per_fat
    full_fat.extend([FREESECT] * (total_fat_slots - len(full_fat)))
    fat_bytes = struct.pack(f"<{len(full_fat)}I", *full_fat)

    difat = fat_sector_ids + [FREESECT] * (109 - num_fat_sectors)
    header = struct.pack(
        "<8s16sHHHHH6sIIIIIIIII109I",
        b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1",
        b"\x00" * 16,
        0x003E,
        0x0003,
        0xFFFE,
        9,
        6,
        b"\x00" * 6,
        0,
        num_fat_sectors,
        dir_start,
        0,
        MINI_STREAM_CUTOFF,
        minifat_start,
        minifat_sectors,
        ENDOFCHAIN,
        0,
        *difat,
    )
    assert len(header) == SECTOR_SIZE

    return header + b"".join(regular_chunks) + fat_bytes


def build_msg_bytes(
    subject: str,
    sender_name: str,
    sender_email: str,
    body: str,
    sent_dt: dt.datetime,
) -> bytes:
    """Build an Outlook .msg compound document with required MAPI streams."""
    string_props: dict[int, str] = {
        0x001A: "IPM.Note",
        0x0037: subject,
        0x0C1A: sender_name,
        0x0C1F: sender_email,
        0x5D01: sender_email,
        0x1000: body,
    }

    streams: dict[str, bytes] = {}
    prop_entries: list[bytes] = []

    filetime = datetime_to_filetime(sent_dt)
    # Fixed-length properties: (ptype: uint16, pid: uint16, flags: uint32, value: uint64)
    fixed_props = [
        (0x0040, 0x0039, 0x00000006, filetime),     # PR_CLIENT_SUBMIT_TIME
        (0x0040, 0x0E06, 0x00000006, filetime),     # PR_MESSAGE_DELIVERY_TIME
        (0x0003, 0x0E07, 0x00000006, 0x00000001),   # PR_MESSAGE_FLAGS (MSGFLAG_READ)
        (0x0003, 0x340D, 0x00000006, 0x00040000),   # PR_STORE_SUPPORT_MASK (STORE_UNICODE_OK)
    ]
    for ptype, pid, flags, val in fixed_props:
        prop_entries.append(struct.pack("<HHIQ", ptype, pid, flags, val))

    for pid, text in string_props.items():
        raw_utf16 = text.encode("utf-16-le")
        stream_name = f"__substg1.0_{pid:04X}001F"
        streams[stream_name] = raw_utf16
        # Variable-length string prop entry: type=0x001F, pid, flags=6, size=len+2 (incl. NUL), reserved=0
        prop_entries.append(struct.pack("<HHIII", 0x001F, pid, 0x00000006, len(raw_utf16) + 2, 0))

    # Message __properties_version1.0 header is 32 bytes (<8x4I8x)
    prop_header = b"\x00" * 32
    streams["__properties_version1.0"] = prop_header + b"".join(prop_entries)

    return build_cfb_v3(streams)


def write_pdf(path: Path, lines: list[str]) -> None:
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(lines[0] if lines else path.stem)
    y = 790
    for line in lines:
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in line)
        c.setFont("STSong-Light" if has_cjk else "Helvetica", 10.5)
        c.drawString(50, y, line)
        y -= 18
        if y < 60:
            c.showPage()
            y = 790
    c.save()


def generate_samples(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    # 1. .msg FF sample (NBS, P2, recurring semaphore lock)
    msg1_path = out_dir / "2026-11-24-ff-nbs-semaphore-recurrence.msg"
    msg1_subject = "[FF Reviewed][P2][NBS] EOD-BATCH-09 Semaphore Lock Recurrence (INC-DEMO-4210)"
    msg1_body = "\n".join(
        [
            "[FAKE DATA POC - Platform Support Reviewed Firefighting Summary]",
            "",
            "Incident ID: INC-DEMO-4210",
            "System: Nimbus Batch Scheduler (NBS)",
            "Severity: P2",
            "Date: 2026-11-24",
            "TTR: 45 min",
            "Owner: Sam Sample (sam.sample@example.com)",
            "",
            "Symptom:",
            "Batch job EOD-BATCH-09 stalled in WAITING_LOCK on nbs-ctrl-02.internal.example",
            "after EOD-PREP-04 terminated early during overnight run.",
            "",
            "Root cause: NBS EOD job chain blocked by stale semaphore lock token",
            "",
            "Resolution:",
            "1. Verified via nbs_ctrl.semaphore_locks_ro that owner process had exited.",
            "2. Released stale lock LOCK_NBS_EOD_LEDGER_09 per RB-0002 and re-triggered batch.",
        ]
    )
    msg1_bytes = build_msg_bytes(
        subject=msg1_subject,
        sender_name="Sam Sample",
        sender_email="sam.sample@example.com",
        body=msg1_body,
        sent_dt=dt.datetime(2026, 11, 24, 10, 30, tzinfo=dt.timezone.utc),
    )
    msg1_path.write_bytes(msg1_bytes)
    created.append(msg1_path)

    # 2. .msg Query sample (ACL statement export delay — avoid FF/Incident keywords!)
    msg2_path = out_dir / "2026-11-25-query-acl-statement-delay.msg"
    msg2_subject = "[Business Query][ACL] Customer Daily Statement Export Delayed (QRY-DEMO-5102)"
    msg2_body = "\n".join(
        [
            "[FAKE DATA POC - Production Business Query]",
            "",
            "Query ID: QRY-DEMO-5102",
            "System: Atlas Customer Ledger (ACL)",
            "Date: 2026-11-25",
            "Account Sample: ACCT-DEMO-2098",
            "Reporter: Morgan Mock (morgan.mock@example.com)",
            "",
            "Question:",
            "Operations reports that daily customer statement export jobs targeting",
            "acl-read-02.internal.example are delayed by 25 minutes during intraday bulk posting.",
            "Please advise read-only checks to confirm replica lag and ledger watermark status.",
        ]
    )
    msg2_bytes = build_msg_bytes(
        subject=msg2_subject,
        sender_name="Morgan Mock",
        sender_email="morgan.mock@example.com",
        body=msg2_body,
        sent_dt=dt.datetime(2026, 11, 25, 8, 15, tzinfo=dt.timezone.utc),
    )
    msg2_path.write_bytes(msg2_bytes)
    created.append(msg2_path)

    # 3. .pdf FF sample (OPG, P3, DNS cache + Chinese line)
    pdf1_path = out_dir / "2026-11-26-ff-opg-dns-cache-incident.pdf"
    pdf1_lines = [
        "Subject: [FF Reviewed][P3][OPG] Internal DNS Cache Stale Endpoint Incident (INC-DEMO-4235)",
        "From: Alex Example <alex.example@example.com>",
        "Date: 2026-11-26",
        "",
        "[FAKE DATA POC - Firefighting Summary PDF]",
        "Incident ID: INC-DEMO-4235",
        "System: Orion Payments Gateway (OPG)",
        "Severity: P3",
        "Duration / Time to Resolve: 1.5 hours",
        "",
        "Symptom:",
        "opg-worker-01.internal.example routed webhook callbacks to retired sandbox IP",
        "after scheduled internal endpoint rotation, causing 12 minutes of HTTP 502 alerts.",
        "",
        "Root cause: Stale internal DNS cache TTL on opg-worker-01.internal.example after endpoint rotation",
        "",
        "中文摘要：OPG 节点本地 DNS 缓存未及时刷新，人工确认后重启本地解析缓存并恢复回调（虚构演示数据）。",
        "",
        "Resolution:",
        "Flushed worker DNS cache and verified synthetic probe TXN-EXAMPLE-93102.",
    ]
    write_pdf(pdf1_path, pdf1_lines)
    created.append(pdf1_path)

    # 4. .pdf Query sample (OPG refund status + Chinese line — avoid FF/Incident keywords!)
    pdf2_path = out_dir / "2026-11-27-query-opg-refund-status.pdf"
    pdf2_lines = [
        "Subject: [Business Query][OPG] Merchant Refund Batch Status Pending Check (QRY-DEMO-5119)",
        "From: Taylor Test <taylor.test@example.com>",
        "Date: 2026-11-27",
        "",
        "[FAKE DATA POC - Business Query PDF]",
        "Query ID: QRY-DEMO-5119",
        "System: Orion Payments Gateway (OPG)",
        "Reference: REF-DEMO-7741 / ACCT-DEMO-3310",
        "",
        "Question:",
        "Merchant operations asks why refund batch REF-DEMO-7741 submitted at 14:05 remains",
        "in PENDING_SETTLEMENT status on opg-worker-01.internal.example.",
        "",
        "中文说明：商户运营咨询退款批次 REF-DEMO-7741 仍显示待清结算状态，请提供只读核查 SQL（虚构演示数据）。",
        "",
        "Requested action:",
        "Provide read-only SQL / CLI queries for operator execution to inspect refund queue state.",
    ]
    write_pdf(pdf2_path, pdf2_lines)
    created.append(pdf2_path)

    # Round-trip verify .msg files through extract_msg and .pdf through pypdf.
    expected_msg = [
        (msg1_path, msg1_subject, "sam.sample@example.com", "EOD-BATCH-09", "2026-11-24"),
        (msg2_path, msg2_subject, "morgan.mock@example.com", "QRY-DEMO-5102", "2026-11-25"),
    ]
    for path, exp_subj, exp_email, exp_token, exp_date in expected_msg:
        msg = extract_msg.openMsg(str(path))
        try:
            assert msg.subject == exp_subj, f"{path.name}: subject mismatch {msg.subject!r}"
            assert exp_token in (msg.body or ""), f"{path.name}: body missing {exp_token!r}"
            assert exp_email in (msg.sender or ""), f"{path.name}: sender mismatch {msg.sender!r}"
            assert msg.date is not None and msg.date.date().isoformat() == exp_date, (
                f"{path.name}: date mismatch {msg.date!r}"
            )
        finally:
            msg.close()

    for path, cjk_marker in [(pdf1_path, "中文摘要"), (pdf2_path, "中文说明")]:
        reader = pypdf.PdfReader(str(path))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
        assert cjk_marker in text, f"{path.name}: missing CJK text {cjk_marker!r} in extracted PDF"

    return created


def check_raw_clashes(out_dir: Path, force: bool) -> bool:
    """Warn and block writing to inbox/ if target filenames already exist in raw/."""
    sample_names = [
        "2026-11-24-ff-nbs-semaphore-recurrence.msg",
        "2026-11-25-query-acl-statement-delay.msg",
        "2026-11-26-ff-opg-dns-cache-incident.pdf",
        "2026-11-27-query-opg-refund-status.pdf",
    ]
    clashes = [name for name in sample_names if (RAW_DIR / name).exists()]
    if clashes and out_dir.resolve() == (REPO_ROOT / "inbox").resolve() and not force:
        print(
            "WARNING: Refusing to write sample files into inbox/ because raw/ already contains:\n  - "
            + "\n  - ".join(clashes)
            + "\nUse the default .tmp-samples/ output dir or pass --force if you really intend to write into inbox/.",
            file=sys.stderr,
        )
        return False
    if clashes:
        print(
            "NOTE: raw/ already archives these sample filenames (ingest into raw/ would fail on name clash): "
            + ", ".join(clashes),
            file=sys.stderr,
        )
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate fake .msg and .pdf samples for M1.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory for generated samples (default: .tmp-samples/)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow writing into inbox/ even when matching filenames already exist in raw/",
    )
    args = parser.parse_args()
    if not check_raw_clashes(args.out, force=args.force):
        return 1
    created = generate_samples(args.out)
    for path in created:
        print(f"Created & verified sample: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
