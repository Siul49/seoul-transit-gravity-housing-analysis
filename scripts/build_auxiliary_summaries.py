from __future__ import annotations

import csv
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_EDU = ROOT / "data" / "raw" / "education" / "sbiz_store_20260331.zip"
RAW_RAIL = ROOT / "data" / "raw" / "transport" / "kric_urban_rail_station_20260228.xlsx"
OUT_DIR = ROOT / "data" / "processed"

SEOUL = "\uc11c\uc6b8"
GYEONGGI = "\uacbd\uae30"
EDU = "\uad50\uc721"
ACADEMY = "\ud559\uc6d0"


def build_education_counts() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    target_member_indexes = {
        "gyeonggi": 1,
        "seoul": 8,
    }
    rows = []
    with zipfile.ZipFile(RAW_EDU) as zf:
        names = zf.namelist()
        for scope, idx in target_member_indexes.items():
            member = names[idx]
            counts: dict[tuple[str, str], dict[str, int]] = defaultdict(
                lambda: {"total_store_count": 0, "education_count": 0, "academy_like_count": 0}
            )
            with zf.open(member) as f:
                for chunk in pd.read_csv(f, encoding="utf-8", chunksize=100_000):
                    # Column positions are used to keep this script robust to Korean source encodings.
                    large = chunk.iloc[:, 4].astype(str)
                    middle = chunk.iloc[:, 6].astype(str)
                    small = chunk.iloc[:, 8].astype(str)
                    sgg_code = chunk.iloc[:, 13].astype(str)
                    sgg_name = chunk.iloc[:, 14].astype(str)
                    edu_mask = large.str.contains(EDU, na=False) | middle.str.contains(EDU, na=False)
                    academy_mask = small.str.contains(ACADEMY, na=False) | middle.str.contains(ACADEMY, na=False)

                    tmp = pd.DataFrame(
                        {
                            "sgg_code": sgg_code,
                            "sgg_name": sgg_name,
                            "education": edu_mask.astype(int),
                            "academy_like": academy_mask.astype(int),
                        }
                    )
                    grouped = tmp.groupby(["sgg_code", "sgg_name"], dropna=False).agg(
                        total_store_count=("sgg_code", "size"),
                        education_count=("education", "sum"),
                        academy_like_count=("academy_like", "sum"),
                    )
                    for (code, name), row in grouped.iterrows():
                        key = (code, name)
                        counts[key]["total_store_count"] += int(row["total_store_count"])
                        counts[key]["education_count"] += int(row["education_count"])
                        counts[key]["academy_like_count"] += int(row["academy_like_count"])

            for (code, name), values in sorted(counts.items()):
                rows.append(
                    {
                        "scope": scope,
                        "sgg_code": code,
                        "sgg_name": name,
                        **values,
                    }
                )

    out = OUT_DIR / "education_service_counts_202603.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "scope",
                "sgg_code",
                "sgg_name",
                "total_store_count",
                "education_count",
                "academy_like_count",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


def build_transport_counts() -> None:
    df = pd.read_excel(RAW_RAIL, sheet_name=0)
    station = df.iloc[:, 1].astype(str)
    line = df.iloc[:, 3].astype(str)
    lat = df.iloc[:, 9]
    lon = df.iloc[:, 10]
    address = df.iloc[:, 12].astype(str)
    city = address.map(
        lambda x: "seoul" if x.startswith(SEOUL) or x.startswith("\uc11c\uc6b8\uc2dc") else (
            "gyeonggi" if x.startswith(GYEONGGI) else "other"
        )
    )

    base = pd.DataFrame(
        {
            "city": city,
            "station_name": station,
            "line_name": line,
            "lat": lat,
            "lon": lon,
            "address": address,
        }
    )
    base = base[base["city"].isin(["seoul", "gyeonggi"])].copy()

    grouped = (
        base.groupby(["city", "station_name"], dropna=False)
        .agg(
            line_count=("line_name", lambda s: len(set(s.dropna()))),
            lines=("line_name", lambda s: ";".join(sorted(set(s.dropna())))),
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            address_sample=("address", "first"),
        )
        .reset_index()
        .sort_values(["city", "station_name"])
    )
    out = OUT_DIR / "transport_station_line_counts.csv"
    grouped.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"wrote {out} ({len(grouped)} rows)")


def main() -> None:
    build_education_counts()
    build_transport_counts()


if __name__ == "__main__":
    main()
