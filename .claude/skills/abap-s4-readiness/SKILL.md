---
name: abap-s4-readiness
description: Review custom ABAP code for SAP S/4HANA readiness. Use when asked to check, migrate or modernise ABAP reports, classes or function modules for S/4HANA or HANA.
---

# ABAP S/4HANA readiness review

1. **Check the source may be shared.** Reviewing a file sends its content to the
   AI provider. If it looks like client or SAP-delivered code, stop and ask the
   user to confirm they are allowed to use it here.
2. **Scan:** run `python scripts/scan.py --json <files>` (path relative to this skill).
   Add `--clean-core` when the user asks about clean core, ABAP Cloud or released APIs.
3. **Confirm each candidate** by reading the surrounding code. Drop false
   positives and say why. Then look for what a pattern scan cannot see, such as
   a dependency on row order across routines.
4. **Look up the fix** in `references/rules.md`, and released CDS views in `references/successors.json`. If a replacement is not listed
   there, say that it must be checked in the SAP simplification list. Do not
   guess table, field or CDS view names.
5. **Write the report** in the format below. Do not change the source unless asked.

## Report format

- Summary: number of confirmed findings by severity, and what to fix first
- Findings table: line, severity, rule, problem and why it matters
- Proposed code for every High and Medium finding
- Dropped candidates, with the reason
- What to verify in the system: syntax check, ATC, and a test comparing old and new results

Never describe proposed code as tested: it has not run in an SAP system.
