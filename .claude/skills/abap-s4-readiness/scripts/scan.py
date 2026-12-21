"""Find S/4HANA readiness candidates in ABAP source files.

Usage: python scan.py [--json] FILE [FILE ...]
Heuristic and offline: every hit is a candidate to confirm, not a verdict.
"""
import json
import re
import sys
from pathlib import Path

RULES = {
    "SD-01": ("High", "KONV is not filled for new pricing documents; read PRCD_ELEMENTS"),
    "SD-02": ("High", "VBUK/VBUP are not filled for new documents; status fields moved to the document tables"),
    "SD-03": ("High", "Classic SD credit management (KNKK) is replaced by SAP Credit Management"),
    "MM-01": ("Medium", "MSEG/MKPF reads go through compatibility views; data lives in MATDOC"),
    "FI-01": ("Medium", "Index/totals table is a compatibility view in S/4HANA; data comes from ACDOCA/BSEG"),
    "DB-01": ("High", "Direct write to a table that is replaced in S/4HANA"),
    "BP-01": ("High", "Customer/vendor transaction is replaced by Business Partner (BP)"),
    "MAT-01": ("High", "Material number hard-coded to 18 characters; MATNR can be 40"),
    "HANA-01": ("High", "Relies on row order, but the SELECT has no ORDER BY and there is no SORT"),
    "HANA-02": ("Medium", "SELECT inside a loop"),
    "HANA-03": ("High", "FOR ALL ENTRIES without a check that the driver table is filled"),
    "HANA-04": ("Low", "SELECT * reads every column"),
    "HANA-05": ("Medium", "Native SQL or database hint"),
    "SYN-01": ("Low", "Obsolete syntax"),
}
READ_TABLES = {
    "KONV": "SD-01", "VBUK": "SD-02", "VBUP": "SD-02", "KNKK": "SD-03",
    "MSEG": "MM-01", "MKPF": "MM-01",
    **dict.fromkeys("BSIS BSAS BSID BSAD BSIK BSAK GLT0 FAGLFLEXT".split(), "FI-01"),
}
OLD_TCODES = "XD01 XD02 XK01 XK02 FD01 FD02 FK01 FK02 VD01 VD02 MK01 MK02".split()


def statements(source):
    """Yield (line, statement) with comments removed and whitespace collapsed."""
    text, start, quote = "", None, None
    for number, line in enumerate(source.splitlines(), 1):
        if line.startswith("*"):
            continue
        for char in line:
            if quote:
                quote = None if char == quote else quote
            elif char == '"':
                break
            elif char in "'`|":
                quote = char
            elif char == ".":
                if text.strip():
                    yield start, " ".join(text.split())
                text, start = "", None
                continue
            if start is None and not char.isspace():
                start = number
            text += char
        text += " "
        quote = None  # ABAP literals do not span lines


def scan(source):
    stmts = [(line, s, s.upper()) for line, s in statements(source)]
    findings = []

    # Pair each ENDSELECT with the SELECT that opened it.
    open_selects, loop_selects = [], set()
    for i, (_, _, up) in enumerate(stmts):
        if re.match(r"SELECT\s(?!SINGLE\b)", up) and not re.search(r"\b(INTO|APPENDING)\b.*\bTABLE\b", up):
            open_selects.append(i)
        elif up == "ENDSELECT" and open_selects:
            loop_selects.add(open_selects.pop())

    depth, unordered, checked = 0, set(), set()
    for i, (line, text, up) in enumerate(stmts):
        def hit(rule):
            severity, message = RULES[rule]
            findings.append({"line": line, "rule": rule, "severity": severity,
                             "message": message, "code": text})

        checked |= set(re.findall(r"([\w@<>]+)(?:\[\])? IS NOT INITIAL", up))
        checked |= set(re.findall(r"LINES\( ([\w<>]+) \)", up))

        if re.match(r"SELECT\s", up):
            for table in dict.fromkeys(re.findall(r"\b(?:FROM|JOIN) (\w+)", up)):
                if table in READ_TABLES:
                    hit(READ_TABLES[table])
            if depth:
                hit("HANA-02")
            if re.match(r"SELECT (SINGLE )?\*", up):
                hit("HANA-04")
            driver = re.search(r"FOR ALL ENTRIES IN @?([\w<>]+)", up)
            if driver and driver[1] not in checked:
                hit("HANA-03")
            target = re.search(r"\b(?:INTO|APPENDING)\b.*?\bTABLE @?(?:DATA\()?([\w<>]+)", up)
            if target:
                (unordered.discard if "ORDER BY" in up else unordered.add)(target[1])

        write = re.match(r"(?:INSERT(?: INTO)?|UPDATE|MODIFY|DELETE(?: FROM)?) (\w+)", up)
        if write and write[1] in READ_TABLES:
            hit("DB-01")

        sort = re.match(r"SORT ([\w<>]+)", up)
        if sort:
            unordered.discard(sort[1])
        ordered_use = (re.match(r"READ TABLE ([\w<>]+).*BINARY SEARCH", up)
                       or re.match(r"DELETE ADJACENT DUPLICATES FROM ([\w<>]+)", up))
        if ordered_use and ordered_use[1] in unordered:
            hit("HANA-01")

        if re.search(r"(CALL TRANSACTION|TCODE\s*=?) '(%s)'" % "|".join(OLD_TCODES), up):
            hit("BP-01")
        if re.search(r"MATNR\w*(\(18\)| TYPE C LENGTH 18)", up):
            hit("MAT-01")
        if up.startswith("EXEC SQL") or "%_HINTS" in up:
            hit("HANA-05")
        if re.search(r"\bOCCURS \d|WITH HEADER LINE", up) or re.match(r"(TABLES:? |MOVE |CALL METHOD )", up):
            hit("SYN-01")

        if re.match(r"(LOOP AT|DO\b|WHILE )", up) or i in loop_selects:
            depth += 1
        elif re.match(r"(ENDLOOP|ENDDO|ENDWHILE|ENDSELECT)$", up):
            depth = max(0, depth - 1)
    return findings


def main(argv):
    as_json = "--json" in argv
    paths = [a for a in argv if a != "--json"]
    if not paths:
        print(__doc__, file=sys.stderr)
        return 2
    results = {p: scan(Path(p).read_text(encoding="utf-8-sig")) for p in paths}
    if as_json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for path, findings in results.items():
            print(f"{path}: {len(findings)} candidate(s)")
            for f in findings:
                print(f"  L{f['line']:<4} {f['severity']:<6} {f['rule']:<8} {f['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
