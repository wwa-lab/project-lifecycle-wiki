---
id: SKILL-0003
title: "research-digest"
nav_title: "research-digest"
nav_title_en: "research-digest"
type: skill
date: 2026-11-04
published: 2026-11-04
status: done
tags:
  - reuse
  - skill
scenarios:
  - research
---

# SKILL-0003: research-digest

> Fictional POC data (`Example Corp`). Agent skill contract for synthesizing system inventories, interface maps, and topic study notes without fabricating missing facts.

## 1. Trigger & Bound Repository Assets

- **Trigger:** When summarizing discovery materials under [FLOW-0001](FLOW-0001.md) into a project discovery report (`DSC-*`) or a topic-indexed learning note (`KN-*`).
- **Prompt snippet:** [PR-0003 (`Compare sources`)](PR-0003.md).
- **Topic & scenario registries:** `data/topics.yaml`, `data/scenarios.yaml`.
- **CLI scripts:** `scripts/promote_entry.py`, `scripts/validate_frontmatter.py`, `scripts/build.sh`.

## 2. Input / Output Contract

- **Inputs:** Two or more sanitized source notes (interface specs, batch schedules, system profiles) plus explicit `received` date.
- **Outputs:**
  - Either a project outcome (`type: report`, `project: <id>`, `stage: 02-discovery`, `uses: [FLOW-0001, SKILL-0003]`),
  - Or a learning note (`type: study | research-note | reference`, `topics: [...]` from `data/topics.yaml`, no `stage` required).
  - Reconciled comparison table listing agreements, discrepancies, and open questions for human owners.

## 3. Execution Steps

```bash
# 1. Draft the discovery report or learning note with draft: true, status: open
# 2. Verify topics/projects/uses via validator
.venv/bin/python scripts/validate_frontmatter.py

# 3. After human review, promote and rebuild
.venv/bin/python scripts/promote_entry.py DSC-0001 --project harbor-ledger --published 2026-11-10
bash scripts/build.sh
```

## 4. Guardrails

- Mark unresolved discrepancies explicitly as open questions — never guess missing hostnames, owners, or cutover rules.
- Use only fictional domains (`example.com`, `*.internal.example`) and synthetic IDs.

## 5. Confirmed Adoptions

- [DSC-0001](../projects/harbor-ledger/DSC-0001.md) (`harbor-ledger`) · [KN-0001](../learn/KN-0001.md) · [KN-0004](../learn/KN-0004.md)
