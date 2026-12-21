import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude/skills/abap-s4-readiness/scripts"))
from scan import scan  # noqa: E402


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
                         [(7, "MAT-01"), (7, "SYN-01"), (16, "MM-01"), (22, "HANA-01"), (29, "BP-01")])

    def test_modern_example_is_clean(self):
        self.assertEqual(sample("z_modern_example"), [])


class Details(unittest.TestCase):
    def test_comments_and_literals_are_ignored(self):
        self.assertEqual(rules("* SELECT * FROM konv.\nWRITE 'a. SELECT * FROM konv'. \" MOVE a TO b."), [])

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
