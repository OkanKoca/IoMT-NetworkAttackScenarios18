"""Verify the frozen v1.1 CSV inputs and optionally compare recomputed outputs."""

import argparse
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path


HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent / "day9-20072026-release" / "release"
EXPECTED = HERE / "expected"
OUTPUTS = {
    "paired_relay_predictions.csv": {"intensity", "delivery_ratio"},
    "paired_relay_rates.csv": {"alarm_rate"},
    "paired_relay_contrasts.csv": {"difference_percentage_points"},
}


def verify_checksums(root):
    checksums = root / "SHA256SUMS"
    if not checksums.is_file():
        return
    for line in checksums.read_text(encoding="ascii").splitlines():
        digest, filename = line.split("  ", maxsplit=1)
        if sha256((root / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Archive checksum mismatch for {filename}")
    print("Archive SHA-256 checks passed")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)


def verify_inputs():
    manifest = json.loads((RELEASE / "MANIFEST_v1.1.json").read_text(encoding="utf-8"))
    for table in ("dataset", "probes"):
        entry = manifest[table]
        path = RELEASE / entry["file"]
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"Release checksum mismatch for {path.name}")
        _, rows = read_csv(path)
        if len(rows) != entry["rows"]:
            raise ValueError(f"Unexpected row count in {path.name}: {len(rows)}")
        print(f"Verified {path.name} ({len(rows)} rows)")


def verify_outputs(directory):
    for filename, float_fields in OUTPUTS.items():
        expected_fields, expected = read_csv(EXPECTED / filename)
        fields, actual = read_csv(directory / filename)
        if fields != expected_fields or len(actual) != len(expected):
            raise ValueError(f"CSV header or row count differs for {filename}")
        for number, (row, reference) in enumerate(zip(actual, expected), start=2):
            for field in fields:
                left, right = row[field], reference[field]
                if left == right:
                    continue
                if field in float_fields and left and right:
                    if isclose(float(left), float(right), rel_tol=1e-12, abs_tol=1e-12):
                        continue
                raise ValueError(f"{filename}:{number} {field}: expected {right!r}, found {left!r}")
        print(f"Matched {filename} ({len(actual)} rows)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs", type=Path, help="Directory containing recomputed CSVs")
    args = parser.parse_args()

    verify_checksums(HERE.parent.parent)
    verify_inputs()
    if args.outputs is not None:
        verify_outputs(args.outputs)


if __name__ == "__main__":
    main()
