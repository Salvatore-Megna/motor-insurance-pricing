"""Verify the publication tables, numerical examples and both language editions."""
from csv import DictReader
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

from src.mtpl.portfolio import portfolio_report, read_rows, interval
from tools import bundle, figure

ROOT = Path(__file__).resolve().parents[1]


class Portfolio(unittest.TestCase):
    def test_error_distribution(self):
        rows = read_rows("renewals.csv")
        stats = portfolio_report()
        self.assertEqual(stats["closest_to_zero"], 11)
        self.assertEqual(round(stats["median_abs_pct"], 2), 13.39)
        self.assertEqual(round(float(rows[10]["balance_pct"]), 2), 0.20)

    def test_determinate_sign(self):
        stats = portfolio_report()
        self.assertEqual(stats["determinate_with_total"], 46)
        self.assertEqual(stats["determinate_with_age"], 49)
        self.assertEqual(stats["resolved_by_age"], [1, 36, 49])
        self.assertEqual(stats["still_uncertain"], [11])

    def test_endpoints(self):
        first, closest, largest = read_rows("examples.csv")
        self.assertEqual(interval(first, "age"), (-80112, -61879))
        self.assertEqual(interval(closest, "age"), (-131927, 170873))
        self.assertEqual(interval(closest, "total"), (-171738, 210684))
        self.assertEqual(interval(first, "total"), (-164755, 22765))
        for row in (first, closest):
            centre = int(row["net_eur"])
            for cap in range(11):
                lo, hi = interval(row, "total", cap)
                a, b = interval(row, "age", cap)
                self.assertTrue(lo <= a <= centre <= b <= hi)
            self.assertEqual(interval(row, "total", 0), (centre, centre))
        with self.assertRaises(ValueError):
            interval(largest, "age")
        with self.assertRaises(ValueError):
            interval(first, "age", 11)

    def test_available_subtotals(self):
        first, closest, largest = read_rows("examples.csv")
        self.assertEqual([r["test"] for r in (first, closest, largest)], ["1", "11", "33"])
        for field in ("over_groups", "under_groups", "over_eur", "under_eur", "absolute_sum_pct"):
            self.assertEqual(first[field], "")
        self.assertEqual(largest["under_eur"], "0")
        self.assertEqual(closest["absolute_sum_pct"], "31.7")
        for r in (closest, largest):
            self.assertEqual(int(r["net_eur"]), int(r["over_eur"]) + int(r["under_eur"]))
            self.assertEqual(int(r["over_groups"]) + int(r["under_groups"]), 12)
            self.assertNotIn("1", (r["over_groups"], r["under_groups"]))


class Assets(unittest.TestCase):
    def test_totals_and_graphics(self):
        totals = figure.read_totals(figure.SOURCE)
        self.assertEqual(totals, figure.Totals(1575266, -1555793, 19473, 10, 2))
        for lang in ("it", "en"):
            svg = (ROOT / f"assets/preview-{lang}.svg").read_bytes()
            self.assertEqual(svg, figure.figure(totals, lang == "en").encode())
            self.assertEqual(len(ElementTree.fromstring(svg).findall(".//{*}rect")), 5)

    def test_csv_only_dashboard(self):
        for lang in ("it", "en"):
            content = (ROOT / f"docs/{lang}/index.html").read_bytes()
            bundle.validate(content)
            block, = re.findall(rb'<script id="data" type="application/json">(.*?)</script>', content, re.S)
            tab = json.loads(block)
            self.assertEqual(set(tab), {"paired", "renewals", "examples"})
            for name in tab:
                with (ROOT / f"data/{name}.csv").open(encoding="ascii", newline="") as src:
                    expected = [{k: float(v) if v else None for k, v in row.items()}
                                for row in DictReader(src)]
                self.assertEqual(tab[name], expected)

    def test_html_round_trip(self):
        with TemporaryDirectory() as work:
            for lang in ("it", "en"):
                raw = (ROOT / f"docs/{lang}/index.html").read_bytes()
                parts = Path(work) / lang
                bundle.split(raw, parts)
                self.assertEqual(bundle.assemble(parts), raw)
                (parts / "aggregates.json").write_text("{}", encoding="ascii")
                with self.assertRaises(ValueError):
                    bundle.assemble(parts)
