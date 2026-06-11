from __future__ import annotations

import csv
import math
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
RAW_TX = ROOT / "data" / "raw" / "real_transaction"
OUT = ROOT / "outputs" / "eda"
FIG = OUT / "figures"
TABLE = OUT / "tables"
FONT = Path("C:/Windows/Fonts/malgun.ttf")
BOLD = Path("C:/Windows/Fonts/malgunbd.ttf")

START_MONTH = "2015-01"
END_MONTH = "2025-12"
MONTHS = pd.period_range(START_MONTH, END_MONTH, freq="M")
LOW_VOLUME_THRESHOLD = 5


@dataclass
class GroupSpec:
    group_id: str
    display_name: str
    scope: str
    level: str
    kind: str
    region_name: str
    sgg_name: str
    dong_patterns: tuple[str, ...] = ()
    manual_line_count: int | None = None


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else FONT), size)


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(text: str, width: int = 38) -> str:
    return "\n".join(textwrap.wrap(str(text), width=width, break_long_words=False))


def save_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    out_file: Path,
    *,
    y_label: str = "",
    color_col: str | None = None,
    percent: bool = False,
    invert_y: bool = False,
    max_items: int | None = None,
) -> None:
    plot_df = df.copy()
    if max_items:
        plot_df = plot_df.head(max_items)
    if invert_y:
        plot_df = plot_df.sort_values(y_col, ascending=True)
    w, h = 1600, 950
    margin_l, margin_r, margin_t, margin_b = 260, 80, 110, 220
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f_title, f_axis, f_small = font(34, True), font(21), font(18)
    draw.text((margin_l, 35), title, font=f_title, fill=(25, 25, 25))
    vals = pd.to_numeric(plot_df[y_col], errors="coerce").fillna(0).to_numpy(float)
    labels = plot_df[x_col].astype(str).tolist()
    y_min = min(0, float(np.nanmin(vals))) if len(vals) else 0
    y_max = float(np.nanmax(vals)) if len(vals) else 1
    if y_max == y_min:
        y_max = y_min + 1
    if y_min < 0:
        y_min *= 1.08
    y_max *= 1.08
    chart_w = w - margin_l - margin_r
    chart_h = h - margin_t - margin_b
    zero_y = margin_t + chart_h - (0 - y_min) / (y_max - y_min) * chart_h
    draw.line((margin_l, margin_t, margin_l, margin_t + chart_h), fill=(80, 80, 80), width=2)
    draw.line((margin_l, zero_y, margin_l + chart_w, zero_y), fill=(120, 120, 120), width=2)
    for i in range(6):
        v = y_min + (y_max - y_min) * i / 5
        y = margin_t + chart_h - (v - y_min) / (y_max - y_min) * chart_h
        draw.line((margin_l, y, margin_l + chart_w, y), fill=(235, 235, 235), width=1)
        label = f"{v:.0%}" if percent else f"{v:,.0f}"
        draw.text((margin_l - 105, y - 12), label, font=f_small, fill=(90, 90, 90))
    if y_label:
        draw.text((35, margin_t + 10), y_label, font=f_axis, fill=(60, 60, 60))
    n = max(1, len(vals))
    gap = 8
    bw = max(10, (chart_w - gap * (n + 1)) / n)
    palette = {
        "서울": (42, 111, 219),
        "경기": (30, 150, 95),
        "교통 후보": (229, 132, 44),
        "상위": (124, 79, 195),
        "중위": (42, 111, 219),
        "하위": (30, 150, 95),
    }
    for idx, (label, val) in enumerate(zip(labels, vals)):
        x0 = margin_l + gap + idx * (bw + gap)
        y_val = margin_t + chart_h - (val - y_min) / (y_max - y_min) * chart_h
        y0, y1 = min(y_val, zero_y), max(y_val, zero_y)
        color = (71, 123, 210)
        if color_col and color_col in plot_df:
            color = palette.get(str(plot_df.iloc[idx][color_col]), color)
        draw.rounded_rectangle((x0, y0, x0 + bw, y1), radius=5, fill=color)
        val_label = f"{val:.1%}" if percent else f"{val:,.1f}"
        tw, _ = text_size(draw, val_label, f_small)
        draw.text((x0 + bw / 2 - tw / 2, y0 - 28), val_label, font=f_small, fill=(40, 40, 40))
        rotated = Image.new("RGBA", (220, 80), (255, 255, 255, 0))
        rd = ImageDraw.Draw(rotated)
        rd.text((0, 0), label[:18], font=f_small, fill=(50, 50, 50))
        rotated = rotated.rotate(55, expand=True)
        img.paste(rotated, (int(x0 - 25), margin_t + chart_h + 12), rotated)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_line_chart(
    data: pd.DataFrame,
    title: str,
    out_file: Path,
    *,
    y_label: str = "가격지수",
    max_series: int = 10,
) -> None:
    df = data.copy()
    if df.shape[1] > max_series:
        df = df.iloc[:, :max_series]
    w, h = 1700, 950
    margin_l, margin_r, margin_t, margin_b = 120, 360, 110, 90
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f_title, f_axis, f_small = font(34, True), font(20), font(17)
    draw.text((margin_l, 35), title, font=f_title, fill=(25, 25, 25))
    vals = df.to_numpy(float)
    y_min = float(np.nanpercentile(vals, 2))
    y_max = float(np.nanpercentile(vals, 98))
    if not math.isfinite(y_min) or not math.isfinite(y_max) or y_min == y_max:
        y_min, y_max = 80, 220
    pad = (y_max - y_min) * 0.12
    y_min, y_max = y_min - pad, y_max + pad
    chart_w = w - margin_l - margin_r
    chart_h = h - margin_t - margin_b
    draw.rectangle((margin_l, margin_t, margin_l + chart_w, margin_t + chart_h), outline=(90, 90, 90), width=2)
    for i in range(6):
        v = y_min + (y_max - y_min) * i / 5
        y = margin_t + chart_h - (v - y_min) / (y_max - y_min) * chart_h
        draw.line((margin_l, y, margin_l + chart_w, y), fill=(235, 235, 235), width=1)
        draw.text((20, y - 12), f"{v:,.0f}", font=f_small, fill=(90, 90, 90))
    draw.text((20, margin_t - 40), y_label, font=f_axis, fill=(60, 60, 60))
    colors = [
        (42, 111, 219), (229, 132, 44), (30, 150, 95), (190, 67, 67),
        (124, 79, 195), (51, 160, 170), (95, 95, 95), (217, 85, 146),
        (120, 142, 34), (80, 120, 200),
    ]
    n = len(df.index)
    for idx, col in enumerate(df.columns):
        series = pd.to_numeric(df[col], errors="coerce")
        pts = []
        for i, v in enumerate(series):
            if pd.isna(v):
                pts.append(None)
            else:
                x = margin_l + (i / max(1, n - 1)) * chart_w
                y = margin_t + chart_h - (float(v) - y_min) / (y_max - y_min) * chart_h
                pts.append((x, y))
        color = colors[idx % len(colors)]
        segment = []
        for pt in pts:
            if pt is None:
                if len(segment) >= 2:
                    draw.line(segment, fill=color, width=4)
                segment = []
            else:
                segment.append(pt)
        if len(segment) >= 2:
            draw.line(segment, fill=color, width=4)
        lx = margin_l + chart_w + 35
        ly = margin_t + idx * 38
        draw.line((lx, ly + 10, lx + 35, ly + 10), fill=color, width=5)
        draw.text((lx + 45, ly), str(col), font=f_small, fill=(40, 40, 40))
    for year in range(2015, 2026, 2):
        period = pd.Period(f"{year}-01", freq="M")
        if period in df.index:
            i = df.index.get_loc(period)
            x = margin_l + (i / max(1, n - 1)) * chart_w
            draw.line((x, margin_t + chart_h, x, margin_t + chart_h + 8), fill=(80, 80, 80), width=2)
            draw.text((x - 25, margin_t + chart_h + 18), str(year), font=f_small, fill=(80, 80, 80))
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_box_range_chart(df: pd.DataFrame, title: str, out_file: Path) -> None:
    plot_df = df.copy().sort_values("median_price_latest", ascending=True)
    w, h = 1600, max(850, 75 * len(plot_df) + 160)
    margin_l, margin_r, margin_t, margin_b = 260, 80, 100, 70
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f_title, f_axis, f_small = font(32, True), font(19), font(17)
    draw.text((margin_l, 35), title, font=f_title, fill=(25, 25, 25))
    vals = plot_df[["p05", "p95"]].to_numpy(float)
    x_min = float(np.nanmin(vals)) * 0.92
    x_max = float(np.nanmax(vals)) * 1.08
    chart_w = w - margin_l - margin_r
    row_h = (h - margin_t - margin_b) / len(plot_df)
    for i in range(6):
        v = x_min + (x_max - x_min) * i / 5
        x = margin_l + (v - x_min) / (x_max - x_min) * chart_w
        draw.line((x, margin_t, x, h - margin_b), fill=(235, 235, 235), width=1)
        draw.text((x - 35, h - margin_b + 18), f"{v:,.0f}", font=f_small, fill=(90, 90, 90))
    draw.text((margin_l, h - 35), "만원/㎡", font=f_axis, fill=(70, 70, 70))
    for i, row in enumerate(plot_df.itertuples()):
        y = margin_t + i * row_h + row_h / 2
        draw.text((30, y - 14), row.display_name[:16], font=f_small, fill=(35, 35, 35))
        def sx(v: float) -> float:
            return margin_l + (v - x_min) / (x_max - x_min) * chart_w
        draw.line((sx(row.p05), y, sx(row.p95), y), fill=(150, 150, 150), width=3)
        draw.rectangle((sx(row.q25), y - 14, sx(row.q75), y + 14), fill=(182, 211, 245), outline=(42, 111, 219), width=2)
        draw.line((sx(row.median_price_all), y - 18, sx(row.median_price_all), y + 18), fill=(25, 75, 160), width=4)
        draw.ellipse((sx(row.mean_price_all) - 5, y - 5, sx(row.mean_price_all) + 5, y + 5), fill=(225, 90, 70))
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_heatmap(df: pd.DataFrame, title: str, out_file: Path) -> None:
    rows = df["display_name"].tolist()
    cols = ["corr_seoul_upper", "corr_gyeonggi_upper"]
    labels = ["서울 상위 연동성", "경기 상위 연동성"]
    w, h = 1100, max(850, 48 * len(rows) + 180)
    margin_l, margin_t = 300, 115
    cell_w, cell_h = 300, 42
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f_title, f_head, f_small = font(32, True), font(20, True), font(17)
    draw.text((margin_l, 35), title, font=f_title, fill=(25, 25, 25))
    for j, label in enumerate(labels):
        draw.text((margin_l + j * cell_w + 60, margin_t - 38), label, font=f_head, fill=(40, 40, 40))
    for i, row_name in enumerate(rows):
        y = margin_t + i * cell_h
        draw.text((25, y + 10), row_name[:20], font=f_small, fill=(40, 40, 40))
        for j, col in enumerate(cols):
            val = df.iloc[i][col]
            if pd.isna(val):
                color = (230, 230, 230)
                txt = "-"
            else:
                norm = max(0, min(1, (float(val) + 0.3) / 1.3))
                color = (int(245 - 170 * norm), int(245 - 95 * norm), int(245 - 25 * norm))
                txt = f"{val:.2f}"
            x = margin_l + j * cell_w
            draw.rectangle((x, y, x + cell_w - 6, y + cell_h - 5), fill=color, outline=(255, 255, 255))
            tw, th = text_size(draw, txt, f_small)
            draw.text((x + cell_w / 2 - tw / 2, y + cell_h / 2 - th / 2), txt, font=f_small, fill=(20, 20, 20))
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def find_header_skip(path: Path) -> int:
    with path.open("r", encoding="cp949", errors="replace") as f:
        for i, line in enumerate(f):
            if line.startswith('"NO"') or line.startswith("NO,"):
                return i
    raise ValueError(f"header not found: {path}")


def clean_amount(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.replace('"', "", regex=False), errors="coerce")


def parse_address_parts(addr: str) -> tuple[str, str, str]:
    parts = str(addr).split()
    if len(parts) < 3:
        return "", "", ""
    sido = parts[0]
    if sido == "서울특별시":
        return sido, parts[1], parts[2]
    if sido == "경기도":
        if len(parts) >= 4 and parts[2].endswith("구"):
            return sido, f"{parts[1]} {parts[2]}", parts[3]
        return sido, parts[1], parts[2]
    return sido, parts[1], parts[2] if len(parts) > 2 else ""


def load_specs() -> list[GroupSpec]:
    specs: list[GroupSpec] = []
    with (ROOT / "data" / "candidate_regions.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            specs.append(
                GroupSpec(
                    group_id=f"region_{row['region_name']}",
                    display_name=row["region_name"],
                    scope=row["scope"],
                    level=row["level"],
                    kind="기본 후보",
                    region_name=row["region_name"],
                    sgg_name=row["region_name"],
                )
            )
    transport_map = {
        "한강로동 일대": ("용산구", ("한강로1가", "한강로2가", "한강로3가", "동자동"), 6),
        "행당동 일대": ("성동구", ("행당동",), 4),
        "청량리동 일대": ("동대문구", ("청량리동",), 4),
        "공덕동 일대": ("마포구", ("공덕동",), 4),
        "당산동 일대": ("영등포구", ("당산동",), 2),
    }
    for name, (sgg, dongs, line_count) in transport_map.items():
        specs.append(
            GroupSpec(
                group_id=f"transport_{name}",
                display_name=name,
                scope="교통 후보",
                level="교통 후보",
                kind="교통 후보",
                region_name=name,
                sgg_name=sgg,
                dong_patterns=dongs,
                manual_line_count=line_count,
            )
        )
    return specs


def assign_groups(chunk: pd.DataFrame, specs: list[GroupSpec]) -> pd.DataFrame:
    rows = []
    parsed = chunk["시군구"].map(parse_address_parts)
    chunk = chunk.copy()
    chunk["sido"] = [x[0] for x in parsed]
    chunk["sgg"] = [x[1] for x in parsed]
    chunk["dong"] = [x[2] for x in parsed]
    for spec in specs:
        if spec.kind == "기본 후보":
            mask = chunk["sgg"].eq(spec.sgg_name)
        else:
            mask = chunk["sgg"].eq(spec.sgg_name) & chunk["dong"].isin(spec.dong_patterns)
        if mask.any():
            sub = chunk.loc[mask].copy()
            sub["group_id"] = spec.group_id
            sub["display_name"] = spec.display_name
            sub["scope"] = spec.scope
            sub["level"] = spec.level
            sub["kind"] = spec.kind
            rows.append(sub)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)


def load_candidate_transactions(specs: list[GroupSpec]) -> pd.DataFrame:
    parts = []
    cols = ["시군구", "전용면적(㎡)", "계약년월", "거래금액(만원)", "층", "건축년도", "해제사유발생일"]
    for path in sorted(RAW_TX.glob("molit_apt_trade_*.csv")):
        if "_check" in path.name:
            continue
        skip = find_header_skip(path)
        df = pd.read_csv(path, encoding="cp949", skiprows=skip, usecols=cols, dtype=str)
        df = df[df["해제사유발생일"].fillna("-").eq("-")].copy()
        df["area_m2"] = pd.to_numeric(df["전용면적(㎡)"], errors="coerce")
        df["deal_amount_10k"] = clean_amount(df["거래금액(만원)"])
        df["floor"] = pd.to_numeric(df["층"], errors="coerce")
        df["build_year"] = pd.to_numeric(df["건축년도"], errors="coerce")
        df["deal_ym"] = df["계약년월"].astype(str).str[:6]
        df["month"] = pd.PeriodIndex(pd.to_datetime(df["deal_ym"], format="%Y%m", errors="coerce"), freq="M")
        df["deal_year"] = df["month"].dt.year
        df["age"] = df["deal_year"] - df["build_year"]
        df["price_per_m2"] = df["deal_amount_10k"] / df["area_m2"]
        df = df.replace([np.inf, -np.inf], np.nan)
        df = df.dropna(subset=["month", "price_per_m2", "area_m2"])
        sub = assign_groups(df, specs)
        if not sub.empty:
            parts.append(sub[["group_id", "display_name", "scope", "level", "kind", "month", "price_per_m2", "area_m2", "floor", "age", "시군구"]])
    if not parts:
        raise RuntimeError("No candidate transactions found")
    return pd.concat(parts, ignore_index=True)


def make_monthly(tx: pd.DataFrame) -> pd.DataFrame:
    monthly = (
        tx.groupby(["group_id", "display_name", "scope", "level", "kind", "month"])
        .agg(
            tx_count=("price_per_m2", "size"),
            median_price=("price_per_m2", "median"),
            mean_price=("price_per_m2", "mean"),
        )
        .reset_index()
    )
    frames = []
    for keys, g in monthly.groupby(["group_id", "display_name", "scope", "level", "kind"]):
        g = g.set_index("month").reindex(MONTHS)
        group_id, display_name, scope, level, kind = keys
        g["group_id"] = group_id
        g["display_name"] = display_name
        g["scope"] = scope
        g["level"] = level
        g["kind"] = kind
        g["tx_count"] = g["tx_count"].fillna(0)
        g["median_price_raw"] = g["median_price"]
        g["median_price"] = g["median_price"].interpolate(limit=3, limit_direction="both")
        first_valid = g["median_price"].dropna()
        base = first_valid.iloc[0] if len(first_valid) else np.nan
        g["price_index"] = g["median_price"] / base * 100
        frames.append(g.reset_index(names="month"))
    return pd.concat(frames, ignore_index=True)


def max_drawdown_and_recovery(series: pd.Series) -> tuple[float, str, str, int | None]:
    s = series.dropna().astype(float)
    if s.empty:
        return np.nan, "", "", None
    running_max = s.cummax()
    dd = s / running_max - 1
    trough = dd.idxmin()
    drawdown = float(dd.loc[trough])
    peak = s.loc[:trough].idxmax()
    peak_val = s.loc[peak]
    after = s.loc[trough:]
    recovered = after[after >= peak_val]
    if len(recovered):
        rec_month = recovered.index[0]
        recovery_months = (rec_month.year - trough.year) * 12 + (rec_month.month - trough.month)
    else:
        recovery_months = None
    return drawdown * 100, str(peak), str(trough), recovery_months


def minmax_score(s: pd.Series, reverse: bool = False) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce").astype(float)
    if x.notna().sum() <= 1 or x.max() == x.min():
        score = pd.Series(50.0, index=s.index)
    else:
        score = (x - x.min()) / (x.max() - x.min()) * 100
    if reverse:
        score = 100 - score
    return score.fillna(0)


def build_metrics(tx: pd.DataFrame, monthly: pd.DataFrame, specs: list[GroupSpec]) -> pd.DataFrame:
    metric_rows = []
    all_tx = tx.groupby("group_id")
    transport_lines = {s.group_id: s.manual_line_count for s in specs if s.manual_line_count is not None}
    transport_counts = pd.read_csv(ROOT / "data" / "processed" / "transport_station_line_counts.csv")
    for gid, g in monthly.groupby("group_id"):
        meta = g.iloc[0]
        raw = all_tx.get_group(gid)
        q1, med, q3 = raw["price_per_m2"].quantile([0.25, 0.5, 0.75])
        p05, p95 = raw["price_per_m2"].quantile([0.05, 0.95])
        iqr = q3 - q1
        out_rate = ((raw["price_per_m2"] < q1 - 1.5 * iqr) | (raw["price_per_m2"] > q3 + 1.5 * iqr)).mean()
        valid_counts = g["tx_count"]
        latest_price = g.dropna(subset=["median_price"]).iloc[-1]["median_price"]
        cumulative = g.dropna(subset=["price_index"]).iloc[-1]["price_index"] - 100
        drawdown, peak_month, trough_month, recovery = max_drawdown_and_recovery(g.set_index("month")["price_index"])
        if meta["kind"] == "교통 후보":
            line_raw = transport_lines.get(gid, 0)
        else:
            sgg = str(meta["display_name"])
            station_sgg = transport_counts["address_sample"].astype(str).str.contains(sgg, regex=False, na=False)
            sub_station = transport_counts[station_sgg]
            line_raw = float(sub_station["line_count"].sum() + (pd.to_numeric(sub_station["line_count"], errors="coerce") >= 2).sum() * 2)
        metric_rows.append(
            {
                "group_id": gid,
                "display_name": meta["display_name"],
                "scope": meta["scope"],
                "level": meta["level"],
                "kind": meta["kind"],
                "total_tx_count": int(raw.shape[0]),
                "median_monthly_count": float(valid_counts.median()),
                "min_monthly_count": float(valid_counts.min()),
                "low_volume_months": int((valid_counts < LOW_VOLUME_THRESHOLD).sum()),
                "low_volume_rate": float((valid_counts < LOW_VOLUME_THRESHOLD).mean()),
                "missing_price_months": int(g["median_price_raw"].isna().sum()),
                "median_price_latest": float(latest_price),
                "mean_price_all": float(raw["price_per_m2"].mean()),
                "median_price_all": float(med),
                "mean_median_gap_pct": float((raw["price_per_m2"].mean() / med - 1) * 100),
                "outlier_rate": float(out_rate * 100),
                "p05": float(p05),
                "q25": float(q1),
                "q75": float(q3),
                "p95": float(p95),
                "cumulative_return_pct": float(cumulative),
                "max_drawdown_pct": float(drawdown),
                "peak_month": peak_month,
                "trough_month": trough_month,
                "recovery_months": recovery,
                "transport_raw_score": float(line_raw),
            }
        )
    metrics = pd.DataFrame(metric_rows)
    idx = monthly.pivot(index="month", columns="display_name", values="price_index")
    returns = idx.pct_change(fill_method=None)
    seoul_upper = returns[[c for c in ["강남구", "서초구"] if c in returns.columns]].mean(axis=1)
    gyeonggi_upper = returns[[c for c in ["과천시", "성남시 분당구"] if c in returns.columns]].mean(axis=1)
    corr_s, corr_g = [], []
    for name in metrics["display_name"]:
        r = returns[name]
        corr_s.append(float(r.corr(seoul_upper)) if r.notna().sum() > 5 else np.nan)
        corr_g.append(float(r.corr(gyeonggi_upper)) if r.notna().sum() > 5 else np.nan)
    metrics["corr_seoul_upper"] = corr_s
    metrics["corr_gyeonggi_upper"] = corr_g
    origin_names = ["시흥시", "안산시 단원구", "안산시 상록구"]
    origin_price = metrics.loc[metrics["display_name"].isin(origin_names), "median_price_latest"].mean()
    metrics["entry_gap_vs_origin_pct"] = (metrics["median_price_latest"] / origin_price - 1) * 100
    metrics["entry_score"] = minmax_score(metrics["median_price_latest"], reverse=True)
    metrics["growth_score"] = minmax_score(metrics["cumulative_return_pct"])
    metrics["defense_score"] = minmax_score(metrics["max_drawdown_pct"].abs(), reverse=True)
    rec = metrics["recovery_months"].astype("float")
    rec_filled = rec.fillna(rec.max(skipna=True) + 12)
    metrics["recovery_score"] = minmax_score(rec_filled, reverse=True)
    metrics["linkage_score"] = minmax_score(metrics[["corr_seoul_upper", "corr_gyeonggi_upper"]].max(axis=1))
    metrics["stability_score"] = (100 * (1 - metrics["low_volume_rate"])).clip(0, 100)
    metrics["transport_score"] = minmax_score(metrics["transport_raw_score"])
    score_cols = ["entry_score", "growth_score", "defense_score", "recovery_score", "linkage_score", "stability_score", "transport_score"]
    metrics["final_score"] = metrics[score_cols].mean(axis=1)
    metrics["volume_judgement"] = np.where(metrics["low_volume_rate"] <= 0.10, "충분", np.where(metrics["low_volume_rate"] <= 0.25, "주의", "부족"))
    metrics["index_stability"] = np.where(metrics["low_volume_rate"] <= 0.10, "안정", np.where(metrics["low_volume_rate"] <= 0.25, "보통", "불안정"))
    return metrics.sort_values("final_score", ascending=False)


def save_tables(tx: pd.DataFrame, monthly: pd.DataFrame, metrics: pd.DataFrame) -> None:
    TABLE.mkdir(parents=True, exist_ok=True)
    tx_summary = tx.groupby(["kind", "display_name"]).size().reset_index(name="tx_count")
    tx_summary.to_csv(TABLE / "transaction_count_by_candidate.csv", index=False, encoding="utf-8-sig")
    monthly.to_csv(TABLE / "monthly_price_index_candidates.csv", index=False, encoding="utf-8-sig")
    metrics.to_csv(TABLE / "eda_metrics_by_candidate.csv", index=False, encoding="utf-8-sig")
    metrics.sort_values("final_score", ascending=False).to_csv(TABLE / "final_route_ranking.csv", index=False, encoding="utf-8-sig")


def create_figures(monthly: pd.DataFrame, metrics: pd.DataFrame) -> dict[str, Path]:
    FIG.mkdir(parents=True, exist_ok=True)
    figs: dict[str, Path] = {}
    m_base = metrics[metrics["kind"].eq("기본 후보")].copy()
    m_transport = metrics[metrics["kind"].eq("교통 후보")].copy()
    figs["volume"] = FIG / "01_volume_median_monthly_count.png"
    save_bar_chart(m_base.sort_values("median_monthly_count", ascending=False), "display_name", "median_monthly_count", "후보 지역별 월별 거래량 중앙값", figs["volume"], y_label="건/월", color_col="scope")
    figs["low_volume"] = FIG / "02_low_volume_rate.png"
    save_bar_chart(metrics.sort_values("low_volume_rate", ascending=False), "display_name", "low_volume_rate", "월 거래량 5건 미만 비율", figs["low_volume"], y_label="비율", color_col="kind", percent=True)
    figs["box"] = FIG / "03_price_distribution_range.png"
    save_box_range_chart(m_base, "후보 지역별 ㎡당 가격 분포: 5~95%, IQR, 중앙값", figs["box"])
    figs["gap"] = FIG / "04_mean_median_gap.png"
    save_bar_chart(metrics.sort_values("mean_median_gap_pct", ascending=False), "display_name", "mean_median_gap_pct", "평균-중앙값 괴리율", figs["gap"], y_label="%", color_col="kind")
    pivot = monthly.pivot(index="month", columns="display_name", values="price_index")
    seoul_cols = [n for n in ["강남구", "서초구", "영등포구", "동작구", "마포구", "노원구", "도봉구", "금천구"] if n in pivot.columns]
    gyeonggi_cols = [n for n in ["과천시", "성남시 분당구", "광명시", "안양시 동안구", "안양시 만안구", "하남시", "시흥시", "안산시 단원구", "안산시 상록구"] if n in pivot.columns]
    transport_cols = [n for n in m_transport["display_name"] if n in pivot.columns]
    figs["index_seoul"] = FIG / "05_price_index_seoul.png"
    save_line_chart(pivot[seoul_cols], "서울 후보 지역 월별 ㎡당 가격지수", figs["index_seoul"])
    figs["index_gyeonggi"] = FIG / "06_price_index_gyeonggi.png"
    save_line_chart(pivot[gyeonggi_cols], "경기 후보 지역 월별 ㎡당 가격지수", figs["index_gyeonggi"])
    figs["index_transport"] = FIG / "07_price_index_transport_candidates.png"
    save_line_chart(pivot[transport_cols], "교통 우수 후보군 월별 ㎡당 가격지수", figs["index_transport"])
    figs["growth"] = FIG / "08_cumulative_return.png"
    save_bar_chart(metrics.sort_values("cumulative_return_pct", ascending=False), "display_name", "cumulative_return_pct", "2015~2025 누적 가격지수 상승률", figs["growth"], y_label="%", color_col="kind")
    figs["drawdown"] = FIG / "09_max_drawdown.png"
    save_bar_chart(metrics.sort_values("max_drawdown_pct"), "display_name", "max_drawdown_pct", "최대 고점 대비 하락률", figs["drawdown"], y_label="%", color_col="kind")
    rec_df = metrics.copy()
    rec_df["recovery_plot"] = rec_df["recovery_months"].fillna(rec_df["recovery_months"].max(skipna=True) + 12)
    figs["recovery"] = FIG / "10_recovery_months.png"
    save_bar_chart(rec_df.sort_values("recovery_plot"), "display_name", "recovery_plot", "저점 이후 이전 고점 회복 소요 기간", figs["recovery"], y_label="개월", color_col="kind")
    figs["corr"] = FIG / "11_upper_correlation_heatmap.png"
    save_heatmap(metrics.sort_values("corr_seoul_upper", ascending=False), "상급지 월간 수익률 연동성", figs["corr"])
    figs["transport_score"] = FIG / "12_transport_candidate_score.png"
    save_bar_chart(m_transport.sort_values("final_score", ascending=False), "display_name", "final_score", "교통 우수 후보군 상급지 이동 적합성 점수", figs["transport_score"], y_label="점", color_col="kind")
    figs["ranking"] = FIG / "13_final_route_ranking.png"
    save_bar_chart(metrics.sort_values("final_score", ascending=False), "display_name", "final_score", "상급지 이동 적합성 최종 순위", figs["ranking"], y_label="점", color_col="kind", max_items=15)
    return figs


def add_table(doc: Document, df: pd.DataFrame, columns: list[tuple[str, str]], max_rows: int | None = None) -> None:
    view = df.copy()
    if max_rows:
        view = view.head(max_rows)
    table = doc.add_table(rows=1, cols=len(columns))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, (_, label) in enumerate(columns):
        hdr[i].text = label
    for _, row in view.iterrows():
        cells = table.add_row().cells
        for i, (col, _) in enumerate(columns):
            val = row[col]
            if pd.isna(val):
                txt = "미회복" if col == "recovery_months" else "-"
            elif col == "recovery_months" and str(val).strip() == "":
                txt = "미회복"
            elif isinstance(val, float):
                txt = f"{val:,.1f}"
            else:
                txt = str(val)
            cells[i].text = txt


def add_picture(doc: Document, path: Path, caption: str) -> None:
    doc.add_picture(str(path), width=Inches(6.4))
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(9)


def write_report(metrics: pd.DataFrame, figs: dict[str, Path]) -> Path:
    doc = Document()
    styles = doc.styles
    styles["Normal"].font.name = "Malgun Gothic"
    styles["Normal"].font.size = Pt(10.5)
    title = doc.add_heading("수도권 상급지 이동 루트 EDA 보고서", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("분석 목적: 자본 제약이 있는 가구가 경기 하위권 또는 수도권 저가 지역에서 출발해 상급지로 이동할 때, 어떤 지역이 중간 기착지로 설명될 수 있는지 탐색한다.")
    doc.add_paragraph("자료: 국토교통부 실거래가공개시스템 서울·경기 아파트 매매 실거래가 2015~2025년, 레일포털 도시철도역사정보, 소상공인시장진흥공단 상가(상권)정보.")
    doc.add_paragraph("처리 기준: 해제 거래는 제외했고, 가격은 거래금액(만원)을 전용면적(㎡)으로 나눈 ㎡당 실거래가를 사용했다. 월별 가격지수는 각 후보의 첫 유효 월 중앙값을 100으로 두었다.")

    doc.add_heading("핵심 결론", level=1)
    top = metrics.sort_values("final_score", ascending=False).head(5)
    enough = metrics[metrics["volume_judgement"].eq("충분")].shape[0]
    doc.add_paragraph(f"1. 기본 구/시군구 후보는 대부분 월별 거래량이 충분하다. 전체 {metrics.shape[0]}개 후보 중 {enough}개가 월 거래량 기준 안정권으로 분류되었다.")
    doc.add_paragraph("2. ㎡당 가격은 고가 거래와 면적 구성 차이의 영향을 크게 받으므로 평균보다 중앙값 기반 가격지수를 쓰는 편이 안전하다.")
    doc.add_paragraph("3. 동 단위 교통 후보군은 구 단위보다 거래량 변동성이 커서 보조 분석으로 두는 것이 적절하다.")
    doc.add_paragraph("4. 최종 순위는 가격 수준이 높은 지역 순위가 아니라 진입 가능성, 상승력, 방어력, 회복 속도, 상급지 연동성, 거래 안정성, 교통 접근성을 합친 상대 점수다.")
    doc.add_paragraph("상급지 이동 적합성 상위 후보:")
    add_table(doc, top, [("display_name", "후보"), ("kind", "유형"), ("final_score", "점수"), ("entry_gap_vs_origin_pct", "출발지 대비 가격격차%"), ("cumulative_return_pct", "누적상승%"), ("max_drawdown_pct", "최대하락%")])
    add_picture(doc, figs["ranking"], "그림 1. 상급지 이동 적합성 최종 순위")

    doc.add_heading("1. 후보 지역별 거래량이 충분한가?", level=1)
    doc.add_paragraph("구/시군구 단위 후보는 월별 거래량 중앙값이 대체로 충분했다. 반면 동 단위 교통 후보군은 일부 월에 거래량이 5건 미만으로 떨어져 가격지수 해석 시 주의가 필요하다.")
    volume_cols = [("display_name", "후보"), ("kind", "유형"), ("total_tx_count", "총거래"), ("median_monthly_count", "월중앙값"), ("low_volume_rate", "저거래월비율"), ("volume_judgement", "판정")]
    add_table(doc, metrics.sort_values(["kind", "median_monthly_count"], ascending=[True, False]), volume_cols, max_rows=24)
    add_picture(doc, figs["volume"], "그림 2. 기본 후보 지역의 월별 거래량 중앙값")
    add_picture(doc, figs["low_volume"], "그림 3. 월 거래량 5건 미만 비율")

    doc.add_heading("2. 평균이 아니라 중앙값을 써야 할 정도로 이상치가 큰가?", level=1)
    doc.add_paragraph("지역별 가격 분포는 오른쪽 꼬리가 긴 편이다. 특히 고가 지역과 재건축·신축 거래가 섞인 지역에서는 평균이 중앙값보다 높아지는 경향이 나타난다. 따라서 월별 평균보다 월별 중앙값을 가격지수의 기본값으로 두는 것이 적절하다.")
    outlier_cols = [("display_name", "후보"), ("mean_median_gap_pct", "평균-중앙값 괴리%"), ("outlier_rate", "IQR 이상치%"), ("median_price_all", "중앙값 만원/㎡"), ("mean_price_all", "평균 만원/㎡")]
    add_table(doc, metrics.sort_values("mean_median_gap_pct", ascending=False), outlier_cols, max_rows=15)
    add_picture(doc, figs["box"], "그림 4. ㎡당 가격 분포: 5~95%, IQR, 중앙값")
    add_picture(doc, figs["gap"], "그림 5. 평균-중앙값 괴리율")

    doc.add_heading("3. 월별 가격지수가 안정적으로 계산되는가?", level=1)
    doc.add_paragraph("기본 후보 지역은 월별 가격지수가 비교적 안정적으로 계산된다. 교통 후보군은 동 단위라 가격지수의 월별 흔들림이 크며, 분석에서는 구 단위 결과를 중심으로 보고 동 단위는 보조 근거로 활용하는 것이 안전하다.")
    idx_cols = [("display_name", "후보"), ("kind", "유형"), ("missing_price_months", "원자료 결측월"), ("low_volume_rate", "저거래월비율"), ("index_stability", "가격지수 안정성")]
    add_table(doc, metrics.sort_values("low_volume_rate", ascending=False), idx_cols, max_rows=24)
    add_picture(doc, figs["index_seoul"], "그림 6. 서울 후보 지역 월별 가격지수")
    add_picture(doc, figs["index_gyeonggi"], "그림 7. 경기 후보 지역 월별 가격지수")
    add_picture(doc, figs["index_transport"], "그림 8. 교통 우수 후보군 월별 가격지수")

    doc.add_heading("4. 가격 상승력, 하락 방어력, 회복 속도는 지역별로 차이가 있는가?", level=1)
    doc.add_paragraph("상승률만 보면 저가 출발 지역이나 특정 개발 후보지가 강하게 보일 수 있다. 그러나 하락 방어력과 회복 속도를 함께 보면 상급지 이동 루트로서의 안정성 차이가 드러난다.")
    perf_cols = [("display_name", "후보"), ("cumulative_return_pct", "누적상승%"), ("max_drawdown_pct", "최대하락%"), ("peak_month", "고점"), ("trough_month", "저점"), ("recovery_months", "회복개월")]
    add_table(doc, metrics.sort_values("cumulative_return_pct", ascending=False), perf_cols, max_rows=24)
    add_picture(doc, figs["growth"], "그림 9. 후보별 누적 가격지수 상승률")
    add_picture(doc, figs["drawdown"], "그림 10. 후보별 최대 고점 대비 하락률")
    add_picture(doc, figs["recovery"], "그림 11. 저점 이후 이전 고점 회복 소요 기간")

    doc.add_heading("5. 서울 상위 또는 경기 상위 지역과 가격 흐름이 비슷한 지역은 어디인가?", level=1)
    doc.add_paragraph("상급지 연동성은 월간 가격지수 변화율의 상관계수로 보았다. 서울 상위 기준은 강남구·서초구 평균, 경기 상위 기준은 과천시·성남시 분당구 평균으로 설정했다.")
    corr_cols = [("display_name", "후보"), ("corr_seoul_upper", "서울상위 연동성"), ("corr_gyeonggi_upper", "경기상위 연동성"), ("linkage_score", "연동성 점수")]
    add_table(doc, metrics.sort_values("linkage_score", ascending=False), corr_cols, max_rows=24)
    add_picture(doc, figs["corr"], "그림 12. 상급지 월간 수익률 연동성")

    doc.add_heading("6. 교통 우수 후보군이 실제 가격 흐름에서도 중간 기착지로 설명될 수 있는가?", level=1)
    doc.add_paragraph("교통 우수 후보군은 교통 접근성 면에서는 강점이 있지만, 동 단위 거래량 부족과 높은 가격 진입장벽을 함께 고려해야 한다. 따라서 '교통이 좋다'만으로 결론을 내리기보다 최종 점수에서 진입 가능성, 거래 안정성, 하락 방어력을 함께 반영했다.")
    transport = metrics[metrics["kind"].eq("교통 후보")].sort_values("final_score", ascending=False)
    trans_cols = [("display_name", "교통 후보"), ("median_monthly_count", "월거래중앙값"), ("entry_gap_vs_origin_pct", "가격격차%"), ("cumulative_return_pct", "누적상승%"), ("max_drawdown_pct", "최대하락%"), ("corr_seoul_upper", "서울상위연동"), ("final_score", "최종점수")]
    add_table(doc, transport, trans_cols)
    add_picture(doc, figs["transport_score"], "그림 13. 교통 우수 후보군 상급지 이동 적합성 점수")

    doc.add_heading("방법론과 한계", level=1)
    doc.add_paragraph("상급지 이동 적합성 점수는 각 지표를 0~100점으로 표준화한 뒤 단순 평균했다. 이는 발표용 해석 가능성을 우선한 방식이며, 실제 의사결정에서는 가중치 민감도 분석이 추가되어야 한다.")
    doc.add_paragraph("교통 후보군은 동 단위 분석이므로 구 단위 후보보다 거래량이 적다. 따라서 본 보고서에서는 교통 후보군을 독립 결론이 아니라 중간 기착지 가능성을 탐색하는 보조 분석으로 해석한다.")
    doc.add_paragraph("본 분석은 과거 실거래가 기반 EDA이며 미래 가격 상승을 보장하지 않는다.")

    out_docx = OUT / "수도권_상급지_이동_루트_EDA_보고서.docx"
    doc.save(out_docx)
    return out_docx


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    specs = load_specs()
    tx = load_candidate_transactions(specs)
    monthly = make_monthly(tx)
    metrics = build_metrics(tx, monthly, specs)
    save_tables(tx, monthly, metrics)
    figs = create_figures(monthly, metrics)
    report = write_report(metrics, figs)
    print(f"transactions: {len(tx):,}")
    print(f"monthly rows: {len(monthly):,}")
    print(f"metrics rows: {len(metrics):,}")
    print(f"report: {report}")


if __name__ == "__main__":
    main()
