"""Draw absolute portfolio errors for the 50 tests of calibrated Gradient Boosting."""
import argparse
import csv
from html import escape
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, BLUE = "#172634", "#506374", "#13549a"


def read_errors():
    with (ROOT / "data" / "renewals.csv").open(encoding="utf-8-sig", newline="") as stream:
        values = sorted((abs(float(r["balance_pct"])), int(r["test"])) for r in csv.DictReader(stream))
    if sorted(test for _, test in values) != list(range(1, 51)):
        raise ValueError("Expected one entry for each of the 50 tests")
    if not all(0 <= error <= 175 for error, _ in values):
        raise ValueError("Value outside the published figure's axis limits")
    return values


def chart(lang, values):
    it = lang == "it"

    def pct(number):
        label = f"{number:.2f}%"
        return label.replace(".", ",") if it else label

    low, first = values[0]
    high, last = values[-1]
    mid = median(error for error, _ in values)
    title = (f"Il test {first} ha lo scarto più basso sul costo dei sinistri" if it else
             f"Test {first} comes closest to recorded claims costs")
    subtitle = ("Gradient Boosting con calibrazione globale  ·  Scarto percentuale assoluto in 50 test"
                if it else "Globally calibrated Gradient Boosting  ·  Absolute percentage error across 50 tests")
    desc = (f"Scarti sul costo dei sinistri in ordine crescente, dal {pct(low)} del test {first} "
            f"al {pct(high)} del test {last}. Mediana {pct(mid)}." if it else
            f"Errors relative to recorded claims costs, ranked from {pct(low)} in Test {first} "
            f"to {pct(high)} in Test {last}. Median {pct(mid)}.")
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="414" viewBox="0 0 960 414" '
        f'xml:lang="{lang}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
        '<rect width="960" height="414" fill="#ffffff"/>',
        '<g font-family="Arial, Helvetica, Liberation Sans, sans-serif">',
    ]

    def text(x, y, value, size=20, weight=400, color=INK, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(value)}</text>')

    text(24, 43, title, 30, 700)
    text(24, 78, subtitle, color=MUTED)

    def scale(error):
        return round(342 - error * 1.36, 3)

    for tick in (0, 40, 80, 120, 160):
        y = scale(tick)
        text(79, y + 6, f"{tick}%", 18, color=MUTED, anchor="end")
        stroke = "#9cabb7" if tick == 0 else "#d7e1ea"
        svg.append(f'<path d="M92 {y}H936" stroke="{stroke}"/>')
    for i, (err, test) in enumerate(values):
        x, y = 110 + i * 16.5, scale(err)
        special = test in (first, last)
        r, color = (6, BLUE) if special else (4, "#387bb6")
        svg.append(f'<path d="M{x} 342V{y}" stroke="#94b7d6" stroke-width="2.5"/>')
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}">'
                   f'<title>Test {test} · {pct(err)}</title></circle>')

    y = scale(mid)
    svg.append(f'<path d="M92 {y}H936" stroke="{INK}" stroke-width="1.7" stroke-dasharray="6 5"/>')
    text(109, round(y - 16, 2), ("Mediana " if it else "Median ") + pct(mid), 20, 700)
    svg.append(f'<path d="M883 106H918.5V{scale(high) - 7}" stroke="{BLUE}" stroke-width="1.6" fill="none"/>')
    text(873, 113, f"Test {last}  ·  {pct(high)}", 20, 700, BLUE, "end")
    svg.append(f'<path d="M110 {scale(low) + 8}V368" stroke="{BLUE}" stroke-width="1.6"/>')
    text(110, 393, f"Test {first}  ·  {pct(low)}", 20, 700, BLUE, "middle")
    text(936, 393, "Test ordinati per scarto crescente" if it else
         "Tests ranked from smallest to largest error", 19, color=MUTED, anchor="end")
    return ("\n".join(svg + ["</g>", "</svg>"]) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare both SVGs without writing files")
    args = parser.parse_args()
    values = read_errors()
    for lang in ("en", "it"):
        path = ROOT / "assets" / f"study-{lang}.svg"
        content = chart(lang, values)
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"Missing or outdated figure: {path.name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)


if __name__ == "__main__":
    main()
