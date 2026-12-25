"""Render the two README figures from the published Test 11 totals, using no external packages."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/examples.csv"


@dataclass(frozen=True)
class Totals:
    positive: int
    negative: int
    net: int
    positive_count: int
    negative_count: int


def read_totals(path: Path) -> Totals:
    with path.open(encoding="ascii", newline="") as stream:
        cases = [row for row in csv.DictReader(stream) if row["test"] == "11"]
    if len(cases) != 1:
        raise ValueError("Expected one Test 11 record")
    totals = Totals(*(int(cases[0][field]) for field in
                      ("over_eur", "under_eur", "net_eur", "over_groups", "under_groups")))
    if not (totals.positive_count + totals.negative_count == 12
            and min(totals.positive_count, totals.negative_count) >= 2
            and totals.positive > 0 > totals.negative
            and totals.positive + totals.negative == totals.net):
        raise ValueError("Inconsistent Test 11 totals")
    return totals


def money(n: int, en: bool) -> str:
    sign = "−" if n < 0 else "+" if n > 0 else ""
    digits = f"{abs(n):,.0f}"
    return sign + ("€" + digits if en else digits.replace(",", ".") + " €")


def figure(totals: Totals, en: bool) -> str:
    """Compare magnitudes on the same zero-based scale."""
    def tr(it: str, english: str) -> str:
        return english if en else it

    title = tr("Test 11 · Costo previsto meno costo registrato", "Test 11 · Forecast minus recorded claims costs")
    desc = tr("Le due barre usano la stessa scala.",
              "The bars share a scale.")
    navy, blue, muted = "#194570", "#005FAE", "#41596A"
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="384" viewBox="0 0 920 384" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title><desc id="description">{escape(desc)}</desc>',
        '<rect width="920" height="384" fill="#fff"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, label, size, colour, weight=400, align="start"):
        items.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{colour}">{escape(label)}</text>')

    text(28, 49, title, 32, navy, 700)
    for i, (amount, count, name, colour) in enumerate((
        (totals.positive, totals.positive_count, tr("Sovrastime", "Overestimates"), blue),
        (totals.negative, totals.negative_count, tr("Sottostime", "Underestimates"), "#629ECB"),
    )):
        label = f"{name} · {count} " + tr("gruppi", "groups")
        y = 109 + i * 101
        text(28, y, label, 30, muted)
        text(892, y, money(amount, en), 34, navy, 700, "end")
        # Use the same €1.6m reference length for both bars and both languages.
        width = abs(amount) * 864 / 1_600_000
        items.append(f'<rect x="28" y="{y+14}" width="864" height="40" fill="#EBF3FA"/>')
        items.append(f'<rect x="28" y="{y+14}" width="{width:.4f}" height="40" fill="{colour}"/>')
    items.append('<path d="M28 302H892" stroke="#B5D9F0" stroke-width="2"/>')
    text(28, 355, tr("Saldo dei 12 gruppi", "Net error across 12 groups"), 32, navy, 700)
    text(892, 355, money(totals.net, en), 40, blue, 700, "end")
    items.append('</g></svg>')
    return "\n".join(items) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=SOURCE)
    parser.add_argument("--out", type=Path, default=ROOT / "assets")
    parser.add_argument("--check", action="store_true", help="Compare instead of writing")
    args = parser.parse_args()
    totals = read_totals(args.csv)
    for lang in ("it", "en"):
        raw = figure(totals, lang == "en").encode("utf-8")
        target = args.out / f"preview-{lang}.svg"
        if args.check:
            if target.read_bytes() != raw:
                raise ValueError(f"{target.name} differs from the CSV-derived chart")
        else:
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(raw)
    print(f"Test 11 net error {totals.net:+,} EUR")


if __name__ == "__main__":
    main()
