"""Build the matched-relay panel from the SAUCIS manuscript (Figure 4)."""

import argparse
from pathlib import Path

import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas


W = 474
INK, MUTED = map(HexColor, ("#152D3C", "#495E6C"))
BLUE, TEAL, RUST = map(HexColor, ("#355F8A", "#006F68", "#A24227"))
LIGHT = HexColor("#F1F5F7")


def text(c, x, y, value, size=10, *, bold=False, color=INK, align="left"):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    method = {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align]
    method(x, y, str(value))


def box(c, x, y, w, h, fill, radius=0):
    c.setFillColor(fill)
    c.setStrokeColor(fill)
    c.setLineWidth(0.7)
    c.roundRect(x, y, w, h, radius, stroke=0, fill=1)


def paired(predictions, output):
    c = Canvas(str(output), pagesize=(W, 149), invariant=True)
    c.setTitle("Matched relay comparison")
    wide = predictions.pivot(index="run", columns="condition", values="alarm")
    conditions = ["Direct path", "Benign relay", "Packet-dropping relay"]
    pairs = wide[conditions[:2]].dropna().astype(bool)
    triplets = wide[conditions].dropna().astype(bool)
    for y, x, title, rows, labels in [
        (87, 14, f"A  |  {len(pairs)} matched pairs", pairs, conditions[:2]),
        (87, 249, f"B  |  {len(triplets)} matched triplets", triplets, conditions),
    ]:
        text(c, x, 128, title, 10.5, bold=True)
        text(c, x + 98, 108, "0%", 8, color=MUTED, align="center")
        text(c, x + 155, 108, "100%", 8, color=MUTED, align="center")
        text(c, x + 216, 108, "Alarms / runs", 8, color=MUTED, align="right")
        for index, label in enumerate(labels):
            pos = y - 33 * index
            count = int(rows[label].sum())
            pct = count / len(rows)
            color = [BLUE, TEAL, RUST][index]
            text(c, x, pos - 4, label, 9.5)
            box(c, x + 98, pos - 3, 57, 7, LIGHT, radius=2)
            box(c, x + 98, pos - 3, 57 * pct, 7, color, radius=2)
            text(c, x + 216, pos - 4, f"{count}/{len(rows)}", 10, bold=True, align="right")
    c.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True, help="Run-level predictions CSV")
    parser.add_argument("--out", type=Path, required=True, help="Output PDF")
    args = parser.parse_args()

    predictions = pd.read_csv(args.predictions)
    if not pd.api.types.is_bool_dtype(predictions["alarm"]):
        raise ValueError("Expected a True/False alarm column in the predictions CSV")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    paired(predictions, args.out)


if __name__ == "__main__":
    main()
