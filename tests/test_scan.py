import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude/skills/abap-s4-readiness/scripts"))
from scan import RULES, scan  # noqa: E402


def rules(source):
    return [f["rule"] for f in scan(source)]


def sample(name):
    source = (ROOT / "samples" / f"{name}.abap").read_text(encoding="utf-8")
    return sorted((f["line"], f["rule"]) for f in scan(source))


class Samples(unittest.TestCase):
    def test_delivery_status(self):
        self.assertEqual(sample("z_delivery_status"),
                         [(28, "HANA-03"), (35, "HANA-02"), (35, "SD-02"), (41, "HANA-01")])

    def test_order_conditions(self):
        self.assertEqual(sample("z_order_conditions"),
                         [(7, "SYN-01"), (17, "HANA-04"), (21, "HANA-04"), (21, "SD-01")])

    def test_goods_movements(self):
        self.assertEqual(sample("z_goods_movements"),
                         [(7, "MAT-01"), (7, "SYN-01"), (16, "MM-01"), (22, "HANA-01"),
                          (29, "BP-01"), (29, "SEC-01")])

    def test_shipment_monitor(self):
        self.assertEqual(sample("z_shipment_monitor"),
                         [(7, "SD-04"), (20, "HANA-04"), (20, "HANA-06"), (20, "TM-01"),
                          (25, "HANA-02"), (25, "HANA-04"), (25, "TM-01"),
                          (29, "HANA-02"), (32, "HANA-02"), (32, "SD-06")])

    def test_stock_transfer_upload(self):
        self.assertEqual(sample("z_stock_transfer_upload"),
                         [(14, "SEC-03"), (18, "API-01"), (25, "SYN-01"), (27, "SEC-01"), (27, "TX-01"),
                          (28, "DB-02"), (28, "HANA-08"), (29, "HANA-07"), (30, "SYN-01")])

    def test_modern_example_is_clean(self):
        self.assertEqual(sample("z_modern_example"), [])


# One minimal statement per rule: (code that must be reported, similar code that must not).
CASES = {
    "SD-01": ("SELECT kschl FROM konv INTO TABLE lt.", "SELECT kschl FROM prcd_elements INTO TABLE lt."),
    "SD-02": ("SELECT SINGLE gbstk FROM vbuk INTO x.", "SELECT SINGLE gbstk FROM vbak INTO x."),
    "SD-03": ("SELECT SINGLE klimk FROM knkk INTO x.", "SELECT SINGLE name1 FROM kna1 INTO x."),
    "SD-04": ("DATA lv_vbtyp TYPE c LENGTH 1.", "DATA lv_vbtyp TYPE vbak-vbtyp."),
    "SD-05": ("SELECT vbeln FROM vapma INTO TABLE lt.", "SELECT vbeln FROM vbap INTO TABLE lt."),
    "SD-06": ("SELECT kschl FROM nast INTO TABLE lt.", "WRITE 'FROM nast'."),
    "MM-01": ("SELECT a~mblnr FROM mkpf AS a JOIN mseg AS b ON a~mblnr = b~mblnr INTO TABLE lt.",
              "SELECT mblnr FROM matdoc INTO TABLE lt."),
    "FI-01": ("SELECT belnr FROM bsid INTO TABLE lt.", "SELECT belnr FROM acdoca INTO TABLE lt."),
    "FI-02": ("SELECT anln1 FROM anlc INTO TABLE lt.", "SELECT anln1 FROM anla INTO TABLE lt."),
    "CO-01": ("SELECT wkgbtr FROM coep INTO TABLE lt.", "SELECT kostl FROM csks INTO TABLE lt."),
    "TM-01": ("SELECT tknum FROM vttk INTO TABLE lt.", "SELECT vbeln FROM likp INTO TABLE lt."),
    "WM-01": ("SELECT tanum FROM ltak INTO TABLE lt.", "SELECT vbeln FROM lips INTO TABLE lt."),
    "MAT-01": ("DATA lv_matnr(18) TYPE c.", "DATA lv_matnr TYPE matnr."),
    "DB-01": ("UPDATE mseg SET sgtxt = 'x' WHERE mblnr = '1'.", "UPDATE zmseg SET sgtxt = 'x'."),
    "DB-02": ("DELETE FROM vbak WHERE vbeln = '1'.", "DELETE FROM zvbak WHERE vbeln = '1'."),
    "BP-01": ("CALL FUNCTION 'BAPI_VENDOR_CREATE'.", "CALL FUNCTION 'BAPI_VENDOR_GETDETAIL'."),
    "TX-01": ("CALL TRANSACTION 'ME21' WITH AUTHORITY-CHECK.", "CALL TRANSACTION 'ME21N' WITH AUTHORITY-CHECK."),
    "API-01": ("CALL FUNCTION 'WS_DOWNLOAD'.", "CALL FUNCTION 'POPUP_TO_CONFIRM'."),
    "API-02": ("CALL FUNCTION 'RFC_READ_TABLE'.", "CALL FUNCTION 'RFC_PING'."),
    "HANA-01": ("SELECT a FROM t INTO TABLE lt. DELETE ADJACENT DUPLICATES FROM lt.",
                "SELECT a FROM t INTO TABLE lt. SORT lt BY a. DELETE ADJACENT DUPLICATES FROM lt."),
    "HANA-02": ("DO 3 TIMES. SELECT SINGLE a FROM t INTO x. ENDDO.", "DO 3 TIMES. x = 1. ENDDO. SELECT SINGLE a FROM t INTO x."),
    "HANA-03": ("SELECT a FROM t FOR ALL ENTRIES IN lt WHERE a = lt-a INTO TABLE lr.",
                "CHECK lt IS NOT INITIAL. SELECT a FROM t FOR ALL ENTRIES IN lt WHERE a = lt-a INTO TABLE lr."),
    "HANA-04": ("SELECT * FROM t INTO TABLE lt.", "SELECT COUNT( * ) FROM t INTO x."),
    "HANA-05": ("EXEC SQL.", "WRITE 'EXEC SQL'."),
    "HANA-06": ("SELECT a FROM t INTO TABLE lt UP TO 10 ROWS.", "SELECT a FROM t ORDER BY a INTO TABLE @lt UP TO 10 ROWS."),
    "HANA-07": ("DO 3 TIMES. COMMIT WORK. ENDDO.", "DO 3 TIMES. x = 1. ENDDO. COMMIT WORK."),
    "HANA-08": ("DO 3 TIMES. INSERT INTO zlog VALUES ls. ENDDO.", "DO 3 TIMES. INSERT ls INTO TABLE lt. ENDDO."),
    "SEC-01": ("CALL TRANSACTION 'VA03'.", "CALL TRANSACTION 'VA03' WITH AUTHORITY-CHECK."),
    "SEC-02": ("SELECT a FROM (lv_table) INTO TABLE lt.", "SELECT a FROM t WHERE ( a = 1 ) INTO TABLE lt."),
    "SEC-03": ("IF sy-uname = 'ADMIN'. ENDIF.", "ls_log-user = sy-uname."),
    "SEC-04": ("SELECT a FROM t CLIENT SPECIFIED INTO TABLE lt.", "SELECT a FROM t INTO TABLE lt."),
    "SYN-01": ("DATA lt TYPE TABLE OF t WITH HEADER LINE.", "DATA lt TYPE TABLE OF t."),
    "CLEAN-01": ("SELECT vbeln FROM vbak INTO TABLE lt.", "SELECT SalesDocument FROM I_SalesDocument INTO TABLE lt."),
}


class EveryRule(unittest.TestCase):
    def test_all_rules_have_a_case(self):
        self.assertEqual(set(CASES), set(RULES))

    def test_cases(self):
        for rule, (bad, good) in CASES.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, [f["rule"] for f in scan(bad, clean_core=True)])
                self.assertNotIn(rule, [f["rule"] for f in scan(good, clean_core=True)])


class Details(unittest.TestCase):
    def test_clean_core_is_optional(self):
        self.assertEqual(rules("SELECT vbeln FROM vbak INTO TABLE lt."), [])

    def test_comments_and_literals_are_ignored(self):
        self.assertEqual(rules("* SELECT * FROM konv.\nWRITE 'a. SELECT * FROM konv'. \" MOVE a TO b."), [])

    def test_for_all_entries_guards(self):
        fae = "SELECT a FROM t FOR ALL ENTRIES IN lt WHERE a = lt-a INTO TABLE lr."
        fill = "SELECT a FROM u INTO TABLE lt."
        safe = ["IF NOT lt[] IS INITIAL. {} ENDIF.", "IF lines( lt ) > 0. {} ENDIF.",
                "IF lt IS INITIAL. RETURN. ENDIF. {}", "IF lt IS INITIAL. x = 1. ELSE. {} ENDIF.",
                fill + " IF sy-subrc = 0. {} ENDIF.", fill + " IF sy-subrc <> 0. RETURN. ENDIF. {}",
                "WHILE lt IS NOT INITIAL. {} ENDWHILE.", "CHECK: x = 1, line_exists( lt[ a = 1 ] ). {}"]
        unsafe = ["IF lt IS NOT INITIAL. x = 1. ENDIF. {}", "IF lt IS INITIAL. {} ENDIF.",
                  "WHILE lt IS NOT INITIAL. x = 1. ENDWHILE. {}", "CHECK NOT line_exists( lt[ a = 1 ] ). {}",
                  "IF lt IS NOT INITIAL OR x = 1. {} ENDIF.", "CHECK lt IS NOT INITIAL. " + fill + " {}",
                  "FORM a. CHECK lt IS NOT INITIAL. ENDFORM. FORM b. {} ENDFORM."]
        for code in safe:
            with self.subTest(safe=code):
                self.assertNotIn("HANA-03", rules(code.format(fae)))
        for code in unsafe:
            with self.subTest(unsafe=code):
                self.assertIn("HANA-03", rules(code.format(fae)))

    def test_extract_field_groups_are_not_database_writes(self):
        self.assertEqual(rules("INSERT knvv-kunnr INTO header."), [])

    def test_variable_named_select(self):
        self.assertEqual(rules("DO 3 TIMES. select = select->next( ). ENDDO."), [])

    def test_count_with_limit_needs_no_order(self):
        self.assertEqual(rules("SELECT COUNT( * ) FROM t INTO @x UP TO 10 ROWS."), [])

    def test_dynamic_write_and_generated_code(self):
        self.assertEqual(rules("DELETE FROM (lv_table)."), ["SEC-02"])
        self.assertEqual(rules("GENERATE SUBROUTINE POOL lt_code NAME lv_name."), ["SEC-02"])

    def test_delete_in_loop(self):
        self.assertEqual(rules("DO 3 TIMES. DELETE FROM zlog WHERE id = 1. ENDDO."), ["HANA-08"])

    def test_generated_table_maintenance_is_skipped(self):
        self.assertEqual(rules("SELECT * FROM zconf WHERE (vim_wheretab). ENDSELECT."), [])

    def test_sort_makes_binary_search_safe(self):
        code = "SELECT a FROM t INTO TABLE lt. {} READ TABLE lt INTO ls WITH KEY a = 1 BINARY SEARCH."
        self.assertEqual(rules(code.format("")), ["HANA-01"])
        self.assertEqual(rules(code.format("SORT lt BY a.")), [])

    def test_select_endselect_counts_as_loop(self):
        code = "SELECT a FROM t INTO x. SELECT SINGLE b FROM u INTO y WHERE a = x. ENDSELECT. SELECT SINGLE b FROM u INTO y."
        self.assertEqual(rules(code), ["HANA-02"])

    def test_direct_write(self):
        self.assertEqual(rules("UPDATE mseg SET sgtxt = 'x' WHERE mblnr = '1'."), ["DB-01"])


if __name__ == "__main__":
    unittest.main()
