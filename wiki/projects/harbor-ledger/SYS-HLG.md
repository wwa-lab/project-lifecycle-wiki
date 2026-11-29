---
id: SYS-HLG
title: Ledger API service
nav_title: "账本 API 服务"
nav_title_en: Ledger API service
project: harbor-ledger
stage: 03-build
type: system
system: HLG
date: 2026-11-25
received: 2026-11-18
published: 2026-11-25
uses:
  - SOP-0001
status: in-progress
tags:
  - system
  - ledger
  - harbor-ledger
links:
  - IDX-03-BUILD
  - DSC-0002
  - TSK-0021
---

# SYS-HLG: Ledger API service

> Fictional POC data (`Example Corp`) — core API service under build for **Harbor Ledger Migration**.

- **System Code:** `HLG`
- **Stage:** [03 Build](../../03-build/index.md)
- **Fictional Hosts:** `hlg-api-01.internal.example`, `hlg-db-01.internal.example`
- **Owner:** Jordan Demo (`jordan.demo@example.com`)
- **Received / Published:** `2026-11-18` / `2026-11-25`
- **Reused assets:** `SOP-0001`

## Human + Agent Collaboration

- **Workflow & assets used:** Followed [SOP-0001](../../reuse/SOP-0001.md) (email/system artifact intake & review workflow) with fictional hosts (`*.internal.example`) validated by front matter gates.
- **Reviewed & confirmed:** `Jordan Demo` verified system code `HLG`, interface handoff from [DSC-0002](DSC-0002.md), and build linkage to [TSK-0021](TSK-0021.md) (`2026-11-18` received → `2026-11-25` published).
