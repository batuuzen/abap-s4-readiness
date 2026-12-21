"""Find S/4HANA readiness candidates in ABAP source files.

Usage: python scan.py [--json] [--clean-core] FILE [FILE ...]

--clean-core also lists reads of SAP tables that have a released CDS successor.
Heuristic and offline: every hit is a candidate to confirm, not a verdict.
"""
import json
import re
import sys
from pathlib import Path

RULES = {
    # Changed data model
    "SD-01": ("High", "KONV is not filled for new pricing documents; read PRCD_ELEMENTS"),
    "SD-02": ("High", "VBUK/VBUP are not filled for new documents; status fields moved to the document tables"),
    "SD-03": ("High", "Classic SD credit management is replaced by SAP Credit Management"),
    "SD-04": ("High", "Document category hard-coded to 1 character; VBTYP is longer in S/4HANA"),
    "SD-05": ("High", "SD document index table is no longer filled; read the document tables"),
    "SD-06": ("Medium", "NAST is not filled for documents that use the new output management"),
    "MM-01": ("Medium", "MSEG/MKPF reads go through compatibility views; data lives in MATDOC"),
    "FI-01": ("Medium", "Index/totals table is a compatibility view in S/4HANA; data comes from ACDOCA/BSEG"),
    "FI-02": ("Medium", "Classic asset accounting values come from ACDOCA in S/4HANA"),
    "CO-01": ("Medium", "Actual CO postings are stored in ACDOCA; check totals and line item reads"),
    "TM-01": ("Medium", "Classic shipment (LE-TRA) is compatibility scope only; the target is SAP TM"),
    "WM-01": ("Medium", "Classic warehouse management (LE-WM) is compatibility scope only; the target is SAP EWM"),
    "MAT-01": ("High", "Material number hard-coded to 18 characters; MATNR can be 40"),
    # Writes, transactions and APIs
    "DB-01": ("High", "Direct write to a table that is replaced in S/4HANA"),
    "DB-02": ("High", "Direct write to an SAP standard table; use a BAPI or released API"),
    "BP-01": ("High", "Customer/vendor maintenance is replaced by Business Partner (BP)"),
    "TX-01": ("High", "Transaction is replaced in S/4HANA"),
    "API-01": ("Low", "Obsolete function module"),
    "API-02": ("Medium", "RFC_READ_TABLE is not an SAP-supported API; use a released CDS view or OData service"),
    # HANA behaviour and performance
    "HANA-01": ("High", "Relies on row order, but the SELECT has no ORDER BY and there is no SORT"),
    "HANA-02": ("Medium", "SELECT inside a loop"),
    "HANA-03": ("High", "FOR ALL ENTRIES without a check that the driver table is filled"),
    "HANA-04": ("Low", "SELECT * reads every column"),
    "HANA-05": ("Medium", "Native SQL or database hint"),
    "HANA-06": ("Medium", "UP TO n ROWS without ORDER BY returns an arbitrary selection"),
    "HANA-07": ("Medium", "COMMIT WORK inside a loop"),
    "HANA-08": ("Medium", "Database write inside a loop"),
    # Security
    "SEC-01": ("Medium", "CALL TRANSACTION without an explicit authority check addition"),
    "SEC-02": ("Medium", "Dynamic table name or WHERE clause; check for SQL injection"),
    "SEC-03": ("Medium", "Logic depends on a hard-coded user name"),
    "SEC-04": ("Medium", "CLIENT SPECIFIED turns off automatic client handling"),
    # Modern ABAP
    "SYN-01": ("Low", "Obsolete syntax"),
    "CLEAN-01": ("Low", "Direct read of an SAP table that has a released CDS successor"),
}


def table_map(**groups):
    return {table: rule.replace("_", "-") for rule, names in groups.items() for table in names.split()}


REPLACED = table_map(
    SD_01="KONV",
    SD_02="VBUK VBUP",
    SD_03="KNKK S066 S067",
    SD_05="VAKPA VAPMA VLKPA VLPMA VRKPA VRPMA",
    MM_01="MSEG MKPF",
    FI_01="BSIS BSAS BSID BSAD BSIK BSAK GLT0 FAGLFLEXT",
    FI_02="ANLC ANEP ANEK ANEA ANLP",
    CO_01="COEP COSP COSS",
)
# Still filled when the classic component is in use, so a write is DB-02, not DB-01.
CLASSIC = table_map(SD_06="NAST", TM_01="VTTK VTTP VTTS VFKP", WM_01="LTAK LTAP LQUA LAGP")
READ_TABLES = {**REPLACED, **CLASSIC}

SUCCESSORS = json.loads(
    (Path(__file__).resolve().parents[1] / "references" / "successors.json").read_text(encoding="utf-8")
)["successors"]
STANDARD_TABLES = set(CLASSIC) | set(SUCCESSORS)

BP_TCODES = set("XD01 XD02 XK01 XK02 FD01 FD02 FK01 FK02 VD01 VD02 MK01 MK02".split())
BP_FUNCTIONS = set("BAPI_CUSTOMER_CREATEFROMDATA1 BAPI_VENDOR_CREATE SD_CUSTOMER_MAINTAIN_ALL".split())
TCODES = {
    **dict.fromkeys("MB01 MB1A MB1B MB1C MB11 MB31".split(), "MIGO"),
    "ME21": "ME21N", "ME22": "ME22N", "ME23": "ME23N",
    "ME51": "ME51N", "ME52": "ME52N", "ME53": "ME53N",
    "KA01": "FS00", "KA02": "FS00", "KA06": "FS00", "FD32": "UKM_BP",
}
FUNCTIONS = {
    **dict.fromkeys("WS_UPLOAD WS_DOWNLOAD UPLOAD DOWNLOAD GUI_UPLOAD GUI_DOWNLOAD F4_FILENAME".split(),
                    "CL_GUI_FRONTEND_SERVICES"),
    **dict.fromkeys("POPUP_TO_CONFIRM_STEP POPUP_TO_CONFIRM_WITH_MESSAGE POPUP_TO_DECIDE".split(),
                    "POPUP_TO_CONFIRM"),
    **dict.fromkeys("REUSE_ALV_GRID_DISPLAY REUSE_ALV_LIST_DISPLAY".split(), "CL_SALV_TABLE"),
    "GUID_CREATE": "CL_SYSTEM_UUID",
}
OBSOLETE = re.compile(
    r".*\b(OCCURS \d|WITH HEADER LINE)"
    r"|(TABLES:? |MOVE |CALL METHOD |COMPUTE |REFRESH |ON CHANGE OF |ADD .+ TO |SUBTRACT .+ FROM )"
)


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


def select_loops(stmts):
    """Return the indexes of SELECT statements that are closed by an ENDSELECT."""
    open_selects, loops = [], set()
    for i, (_, _, up) in enumerate(stmts):
        if re.match(r"SELECT\s(?!SINGLE\b)", up) and not re.search(r"\b(INTO|APPENDING)\b.*\bTABLE\b", up):
            open_selects.append(i)
        elif up == "ENDSELECT" and open_selects:
            loops.add(open_selects.pop())
    return loops


def scan(source, clean_core=False):
    stmts = [(line, s, s.upper()) for line, s in statements(source)]
    loop_selects = select_loops(stmts)
    findings = []
    depth, unordered, checked = 0, set(), set()

    for i, (line, text, up) in enumerate(stmts):
        def hit(rule, detail=""):
            severity, message = RULES[rule]
            findings.append({"line": line, "rule": rule, "severity": severity,
                             "message": message + (f": {detail}" if detail else ""), "code": text})

        checked |= set(re.findall(r"([\w@<>]+)(?:\[\])? IS NOT INITIAL", up))
        checked |= set(re.findall(r"LINES\( ([\w<>]+) \)", up))

        if re.match(r"SELECT\s", up):
            for table in dict.fromkeys(re.findall(r"\b(?:FROM|JOIN) (\w+)", up)):
                if table in READ_TABLES:
                    hit(READ_TABLES[table], table)
                if clean_core and table in SUCCESSORS:
                    hit("CLEAN-01", f"{table} -> {', '.join(SUCCESSORS[table])}")
            if depth:
                hit("HANA-02")
            if re.match(r"SELECT (SINGLE )?\*", up):
                hit("HANA-04")
            if re.search(r"UP TO (?!1 ROWS)\S+ ROWS", up) and "ORDER BY" not in up:
                hit("HANA-06")
            if re.search(r"FROM \(\w+\)|WHERE \(\s?\w+\s?\)", up):
                hit("SEC-02")
            driver = re.search(r"FOR ALL ENTRIES IN @?([\w<>]+)", up)
            if driver and driver[1] not in checked:
                hit("HANA-03")
            target = re.search(r"\b(?:INTO|APPENDING)\b.*?\bTABLE @?(?:DATA\()?([\w<>]+)", up)
            if target:
                (unordered.discard if "ORDER BY" in up else unordered.add)(target[1])

        write = re.match(r"(?:INSERT(?: INTO)?|UPDATE|MODIFY|DELETE(?: FROM)?) (\w+)", up)
        if write and write[1] in REPLACED:
            hit("DB-01", write[1])
        elif write and write[1] in STANDARD_TABLES:
            hit("DB-02", write[1])
        if depth and re.match(r"UPDATE \w+ (SET|FROM)\b|INSERT INTO (?!TABLE\b)\w+ VALUES", up):
            hit("HANA-08")
        if depth and up.startswith("COMMIT WORK"):
            hit("HANA-07")

        sort = re.match(r"SORT ([\w<>]+)", up)
        if sort:
            unordered.discard(sort[1])
        ordered_use = (re.match(r"READ TABLE ([\w<>]+).*BINARY SEARCH", up)
                       or re.match(r"DELETE ADJACENT DUPLICATES FROM ([\w<>]+)", up))
        if ordered_use and ordered_use[1] in unordered:
            hit("HANA-01")

        for tcode in re.findall(r"(?:CALL TRANSACTION|TCODE\s*=?) '(\w+)'", up):
            if tcode in BP_TCODES:
                hit("BP-01", tcode)
            elif tcode in TCODES:
                hit("TX-01", f"{tcode} -> {TCODES[tcode]}")
        if up.startswith("CALL TRANSACTION") and "AUTHORITY-CHECK" not in up:
            hit("SEC-01")
        function = re.match(r"CALL FUNCTION '(\w+)'", up)
        if function:
            name = function[1]
            if name in BP_FUNCTIONS:
                hit("BP-01", name)
            elif name == "RFC_READ_TABLE":
                hit("API-02")
            elif name in FUNCTIONS:
                hit("API-01", f"{name} -> {FUNCTIONS[name]}")

        if re.search(r"MATNR\w*(\(18\)| TYPE C LENGTH 18\b)", up):
            hit("MAT-01")
        if re.search(r"VBTYP\w*(\(1\)| TYPE C LENGTH 1\b)", up):
            hit("SD-04")
        if up.startswith("EXEC SQL") or "%_HINTS" in up:
            hit("HANA-05")
        if re.search(r"SY-UNAME (=|EQ|<>|NE) ['`]", up):
            hit("SEC-03")
        if "CLIENT SPECIFIED" in up:
            hit("SEC-04")
        if OBSOLETE.match(up):
            hit("SYN-01")

        if re.match(r"(LOOP AT|DO\b|WHILE )", up) or i in loop_selects:
            depth += 1
        elif re.match(r"(ENDLOOP|ENDDO|ENDWHILE|ENDSELECT)$", up):
            depth = max(0, depth - 1)
    return findings


def main(argv):
    paths = [a for a in argv if not a.startswith("--")]
    if not paths or set(argv) - set(paths) - {"--json", "--clean-core"}:
        print(__doc__, file=sys.stderr)
        return 2
    results = {p: scan(Path(p).read_text(encoding="utf-8-sig"), "--clean-core" in argv) for p in paths}
    if "--json" in argv:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for path, findings in results.items():
            print(f"{path}: {len(findings)} candidate(s)")
            for f in findings:
                print(f"  L{f['line']:<4} {f['severity']:<6} {f['rule']:<8} {f['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
