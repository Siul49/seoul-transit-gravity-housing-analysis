from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "real_transaction"
OUT = ROOT / "data" / "collection_manifest.csv"


def count_csv_rows(path: Path) -> int:
    # MOLIT CSV files contain several disclaimer lines before the actual header.
    # Counting all non-empty lines is enough for collection integrity checks.
    count = 0
    with path.open("r", encoding="cp949", errors="replace", newline="") as f:
        for row in f:
            if row.strip():
                count += 1
    return count


def main() -> None:
    rows = []
    pattern = re.compile(r"molit_apt_trade_(seoul|gyeonggi)_(\d{4})\.csv$")
    for csv_file in sorted(RAW.glob("molit_apt_trade_*_*.csv")):
        match = pattern.match(csv_file.name)
        if not match:
            continue
        scope, year = match.groups()
        check_file = csv_file.with_name(csv_file.stem + "_check.json")
        expected_count = ""
        if check_file.exists():
            expected_count = json.loads(check_file.read_text(encoding="utf-8")).get("cnt", "")
        rows.append(
            {
                "source": "MOLIT real transaction CSV",
                "scope": scope,
                "year": year,
                "file": csv_file.as_posix(),
                "bytes": csv_file.stat().st_size,
                "non_empty_lines": count_csv_rows(csv_file),
                "expected_trade_count": expected_count,
                "check_file": check_file.as_posix() if check_file.exists() else "",
            }
        )

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source",
                "scope",
                "year",
                "file",
                "bytes",
                "non_empty_lines",
                "expected_trade_count",
                "check_file",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
