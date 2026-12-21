# ABAP S/4HANA Readiness Assistant

A [Claude Code](https://claude.com/claude-code) skill that reviews custom ABAP for S/4HANA
readiness. It finds the lines that can break or return wrong results after a conversion,
explains why, and proposes modern ABAP.

## How it works

1. **Scan:** a small offline Python script finds candidates using 14 rules: replaced tables such as
   `KONV` and `VBUK`, 18-character material numbers, missing sort order, selects in loops and more.
2. **Review:** Claude reads each candidate in context, drops false positives and looks for
   problems a pattern scan cannot see.
3. **Report:** line, severity, reason, proposed code, and what to verify in the system.

## Example

`z_delivery_status.abap` reads the delivery status from `VBUK`, which S/4HANA no longer fills
for new documents. The program still runs, but lists completed deliveries as open.
See the [full report](reports/z_delivery_status.md).

## Use it

Open this folder in Claude Code and ask:

```
Check samples/z_delivery_status.abap for S/4HANA readiness
```

To use it elsewhere, copy `.claude/skills/abap-s4-readiness` into that project's `.claude/skills`.
The scanner also runs alone, with Python 3.9+ and no packages:

```
python .claude/skills/abap-s4-readiness/scripts/scan.py samples/*.abap
python -m unittest discover -s tests
```

## Limits

- The scanner is heuristic. It complements ATC and the SAP simplification list; it does not replace them.
- Proposed code has not been run in an SAP system. Check it before use.
- The review step sends source code to the AI provider. Only use code you are allowed to share.
- All samples were written for this repository. They contain no client or SAP code.

Built with Claude Code. Not affiliated with or endorsed by SAP.
