# ABAP S/4HANA Readiness Assistant

[![tests](https://github.com/batuuzen/abap-s4-readiness/actions/workflows/tests.yml/badge.svg)](https://github.com/batuuzen/abap-s4-readiness/actions/workflows/tests.yml)

A [Claude Code](https://claude.com/claude-code) skill that reviews custom ABAP for S/4HANA
readiness. It finds the lines that can break or return wrong results after a conversion,
explains why, and proposes modern ABAP.

## How it works

1. **Scan:** a small offline Python script finds candidates with 33 rules.
2. **Review:** Claude reads each candidate in context, drops false positives and looks for
   problems a pattern scan cannot see.
3. **Report:** line, severity, reason, proposed code, and what to verify in the system.

## What it checks

| Area | Rules | Examples |
|---|---|---|
| Changed data model | 13 | `KONV`, `VBUK`, `MSEG`, asset and CO tables, 40-character `MATNR`, LE-TRA to SAP TM, LE-WM to SAP EWM |
| Writes, transactions, APIs | 6 | Direct writes to SAP tables, `XD01` to Business Partner, `MB1B` to `MIGO`, `RFC_READ_TABLE` |
| HANA behaviour | 8 | Missing sort order, unchecked `FOR ALL ENTRIES`, selects and commits in loops |
| Security | 4 | Missing authority check, dynamic SQL, hard-coded users |
| Modern ABAP | 2 | Obsolete syntax, released CDS successors for clean core |

All rules with their replacements: [rules.md](.claude/skills/abap-s4-readiness/references/rules.md)

## Example reports

| Program | What goes wrong |
|---|---|
| [z_delivery_status](reports/z_delivery_status.md) | Reads the status from `VBUK`, so completed deliveries are listed as open, without any error |
| [z_shipment_monitor](reports/z_shipment_monitor.md) | Built on classic shipments, which get no new data after a move to SAP TM |
| [z_stock_transfer_upload](reports/z_stock_transfer_upload.md) | Batch input for `MB1B` no longer posts, but the delivery is still changed |
| [z_order_conditions](reports/z_order_conditions.md) | Freight total from `KONV` misses new orders |
| [z_goods_movements](reports/z_goods_movements.md) | Cuts off long material numbers and loses quantities |

## Measured on real code

On 12 open-source projects it had never seen, **48 of 62 findings were correct (77%)**, not counting style rules.
On four comparable rules it found 32 of the 34 places reported by abaplint. Method, false alarms and gaps: [BENCHMARK.md](BENCHMARK.md)

## Use it

Open this folder in Claude Code and ask:

```
Check samples/z_delivery_status.abap for S/4HANA readiness
```

To use it elsewhere, copy `.claude/skills/abap-s4-readiness` into that project's `.claude/skills`.
The scanner also runs alone, with Python 3.10+ and no packages:

```
python .claude/skills/abap-s4-readiness/scripts/scan.py samples/z_delivery_status.abap
python .claude/skills/abap-s4-readiness/scripts/scan.py --clean-core samples/z_modern_example.abap
python -m unittest discover -s tests
```

Every rule has a test with code that must be reported and similar code that must not.

## Limits

- The scanner is heuristic. It complements ATC and the SAP simplification list; it does not replace them.
- Proposed code has not been run in an SAP system. Check it before use.
- The review step sends source code to the AI provider. Only use code you are allowed to share.
- All samples were written for this repository. They contain no client or SAP code.

## Sources

- CDS successors come from [SAP/abap-atc-cr-cv-s4hc](https://github.com/SAP/abap-atc-cr-cv-s4hc)
  (Apache-2.0), release S/4HANA 2023, reduced to common tables.
- Ideas for the sort order, `FOR ALL ENTRIES`, security and obsolete function rules came from
  [abaplint](https://github.com/abaplint/abaplint) (MIT). No code was copied. For full static analysis, use abaplint.

Built with Claude Code. Not affiliated with or endorsed by SAP.
