from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "outputs" / "eda" / "tables"
OUT_DIR = ROOT / "outputs" / "share_package" / "chart_images_readable"
FONT = Path("C:/Windows/Fonts/malgun.ttf")
BOLD = Path("C:/Windows/Fonts/malgunbd.ttf")

INK = (28, 33, 38)
MUTED = (98, 104, 110)
GRID = (226, 230, 235)
BG = (255, 255, 255)
BLUE = (35, 104, 190)
GREEN = (42, 145, 101)
ORANGE = (226, 126, 42)
RED = (196, 77, 67)
PURPLE = (118, 80, 176)
TEAL = (50, 145, 158)

SCOPE_COLORS = {
    "서울": BLUE,
    "경기": GREEN,
    "교통 후보": ORANGE,
    "기본 후보": BLUE,
}

LINE_COLORS = [BLUE, ORANGE, GREEN, RED, PURPLE, TEAL, (92, 92, 92), (206, 82, 142), (125, 142, 43), (76, 126, 205)]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else FONT), size)


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), str(text), font=fnt)
    return box[2] - box[0], box[3] - box[1]


def fmt_value(v: float, kind: str) -> str:
    if pd.isna(v):
        return "-"
    if kind == "fraction":
        return f"{v * 100:.1f}%"
    if kind == "pct":
        return f"{v:.1f}%"
    if kind == "count":
        return f"{v:,.0f}건"
    if kind == "month":
        return f"{v:,.0f}개월"
    if kind == "score":
        return f"{v:.1f}점"
    if kind == "price":
        return f"{v:,.0f}만원/㎡"
    return f"{v:,.1f}"


def draw_title(draw: ImageDraw.ImageDraw, title: str, subtitle: str | None, w: int) -> None:
    draw.text((80, 42), title, font=font(44, True), fill=INK)
    if subtitle:
        draw.text((80, 98), subtitle, font=font(24), fill=MUTED)
    draw.line((80, 135, w - 80, 135), fill=(210, 216, 223), width=2)


def color_for(row: pd.Series, color_col: str | None) -> tuple[int, int, int]:
    if color_col and color_col in row:
        return SCOPE_COLORS.get(str(row[color_col]), BLUE)
    return BLUE


def save_horizontal_bar(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    out_file: Path,
    *,
    subtitle: str | None = None,
    value_kind: str = "number",
    color_col: str | None = "scope",
    max_items: int | None = None,
    x_min: float | None = None,
    x_max: float | None = None,
    note_smaller_is_better: bool = False,
    value_label_col: str | None = None,
) -> None:
    plot_df = df.copy()
    if max_items is not None:
        plot_df = plot_df.head(max_items)
    plot_df[value_col] = pd.to_numeric(plot_df[value_col], errors="coerce")
    vals = plot_df[value_col].fillna(0).to_numpy(float)
    n = len(plot_df)

    w = 2200
    row_h = 68
    h = 190 + n * row_h + 90
    margin_l, margin_r, margin_t, margin_b = 470, 210, 180, 70
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_title(draw, title, subtitle, w)

    if len(vals) == 0:
        img.save(out_file, quality=95)
        return
    min_v = float(np.nanmin(vals))
    max_v = float(np.nanmax(vals))
    if x_min is None:
        x_min = min(0, min_v)
    if x_max is None:
        x_max = max(0, max_v)
    force_zero_left = x_min == 0 and min_v >= 0
    force_zero_right = x_max == 0 and max_v <= 0
    if x_min == x_max:
        x_max = x_min + 1
    span = x_max - x_min
    if not force_zero_left:
        x_min -= span * 0.04
    if not force_zero_right:
        x_max += span * 0.08
    chart_w = w - margin_l - margin_r

    def sx(v: float) -> float:
        return margin_l + (v - x_min) / (x_max - x_min) * chart_w

    zero_x = sx(0)
    tick_font = font(20)
    for i in range(6):
        v = x_min + (x_max - x_min) * i / 5
        x = sx(v)
        draw.line((x, margin_t - 20, x, h - margin_b), fill=GRID, width=1)
        tick = fmt_value(v, value_kind).replace("건", "").replace("개월", "").replace("점", "")
        tw, _ = text_size(draw, tick, tick_font)
        draw.text((x - tw / 2, h - margin_b + 18), tick, font=tick_font, fill=MUTED)
    draw.line((zero_x, margin_t - 25, zero_x, h - margin_b), fill=(112, 119, 128), width=2)

    label_font = font(27, True)
    value_font = font(24, True)
    for i, (_, row) in enumerate(plot_df.iterrows()):
        y = margin_t + i * row_h
        label = str(row[label_col])
        draw.text((80, y + 13), label, font=label_font, fill=INK)
        val = float(row[value_col]) if pd.notna(row[value_col]) else 0.0
        x0, x1 = zero_x, sx(val)
        bar_l, bar_r = min(x0, x1), max(x0, x1)
        color = color_for(row, color_col)
        draw.rounded_rectangle((bar_l, y + 14, bar_r, y + 47), radius=9, fill=color)
        value_label = str(row[value_label_col]) if value_label_col else fmt_value(val, value_kind)
        tw, th = text_size(draw, value_label, value_font)
        if val >= 0:
            tx = min(bar_r + 16, w - margin_r - tw)
        else:
            tx = max(bar_l - tw - 16, margin_l)
        draw.text((tx, y + 17), value_label, font=value_font, fill=INK)
        draw.line((80, y + row_h - 3, w - 80, y + row_h - 3), fill=(242, 244, 247), width=1)

    if note_smaller_is_better:
        draw.text((w - 600, 98), "낮을수록 방어력 우수", font=font(23, True), fill=RED)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_line_chart(data: pd.DataFrame, title: str, out_file: Path, *, subtitle: str | None = None, max_series: int = 10) -> None:
    df = data.copy()
    if df.shape[1] > max_series:
        df = df.iloc[:, :max_series]
    w, h = 2400, 1400
    margin_l, margin_r, margin_t, margin_b = 170, 470, 190, 140
    chart_w = w - margin_l - margin_r
    chart_h = h - margin_t - margin_b
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_title(draw, title, subtitle or "첫 유효 월 중앙값 = 100, 월별 ㎡당 중앙값 기준", w)

    vals = df.to_numpy(float)
    finite = vals[np.isfinite(vals)]
    y_min, y_max = (80, 220) if len(finite) == 0 else (float(np.nanmin(finite)), float(np.nanmax(finite)))
    y_min = min(y_min, 100)
    y_max = max(y_max, 100)
    pad = (y_max - y_min) * 0.1 or 20
    y_min, y_max = y_min - pad, y_max + pad

    def sx(i: int) -> float:
        return margin_l + (i / max(1, len(df.index) - 1)) * chart_w

    def sy(v: float) -> float:
        return margin_t + chart_h - (v - y_min) / (y_max - y_min) * chart_h

    axis_font = font(24)
    small_font = font(22)
    for i in range(6):
        v = y_min + (y_max - y_min) * i / 5
        y = sy(v)
        draw.line((margin_l, y, margin_l + chart_w, y), fill=GRID, width=1)
        label = f"{v:.0f}"
        tw, _ = text_size(draw, label, axis_font)
        draw.text((margin_l - tw - 18, y - 14), label, font=axis_font, fill=MUTED)
    baseline_y = sy(100)
    draw.line((margin_l, baseline_y, margin_l + chart_w, baseline_y), fill=(110, 118, 128), width=3)
    draw.rectangle((margin_l, margin_t, margin_l + chart_w, margin_t + chart_h), outline=(118, 126, 136), width=2)

    for year in range(2015, 2026):
        period = pd.Period(f"{year}-01", freq="M")
        if period in df.index:
            idx = df.index.get_loc(period)
            x = sx(idx)
            if year % 2 == 1:
                draw.line((x, margin_t, x, margin_t + chart_h), fill=(242, 244, 247), width=1)
                draw.text((x - 30, margin_t + chart_h + 28), str(year), font=axis_font, fill=MUTED)

    for idx, col in enumerate(df.columns):
        series = pd.to_numeric(df[col], errors="coerce")
        color = LINE_COLORS[idx % len(LINE_COLORS)]
        segment: list[tuple[float, float]] = []
        for i, v in enumerate(series):
            if pd.isna(v):
                if len(segment) >= 2:
                    draw.line(segment, fill=color, width=5, joint="curve")
                segment = []
            else:
                segment.append((sx(i), sy(float(v))))
        if len(segment) >= 2:
            draw.line(segment, fill=color, width=5, joint="curve")

        last_valid = series.dropna()
        last_label = "" if last_valid.empty else f" {last_valid.iloc[-1]:.0f}"
        lx, ly = margin_l + chart_w + 55, margin_t + idx * 50
        draw.line((lx, ly + 15, lx + 42, ly + 15), fill=color, width=7)
        draw.text((lx + 58, ly), f"{col}{last_label}", font=small_font, fill=INK)

    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_distribution_chart(df: pd.DataFrame, title: str, out_file: Path) -> None:
    plot_df = df.copy().sort_values("median_price_latest", ascending=True)
    w = 2200
    row_h = 72
    h = 190 + len(plot_df) * row_h + 115
    margin_l, margin_r, margin_t, margin_b = 420, 220, 190, 95
    chart_w = w - margin_l - margin_r
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_title(draw, title, "5~95% 범위, IQR, 중앙값과 평균을 함께 표시", w)
    x_min = float(np.nanmin(plot_df["p05"])) * 0.92
    x_max = float(np.nanmax(plot_df["p95"])) * 1.08

    def sx(v: float) -> float:
        return margin_l + (v - x_min) / (x_max - x_min) * chart_w

    axis_font = font(22)
    for i in range(6):
        v = x_min + (x_max - x_min) * i / 5
        x = sx(v)
        draw.line((x, margin_t - 15, x, h - margin_b), fill=GRID, width=1)
        tick = f"{v:,.0f}"
        tw, _ = text_size(draw, tick, axis_font)
        draw.text((x - tw / 2, h - margin_b + 22), tick, font=axis_font, fill=MUTED)
    draw.text((margin_l, h - 45), "만원/㎡", font=font(24, True), fill=MUTED)

    label_font = font(27, True)
    value_font = font(23, True)
    for i, row in enumerate(plot_df.itertuples()):
        y = margin_t + i * row_h + row_h / 2
        draw.text((80, y - 18), row.display_name, font=label_font, fill=INK)
        draw.line((sx(row.p05), y, sx(row.p95), y), fill=(156, 162, 170), width=4)
        draw.rounded_rectangle((sx(row.q25), y - 18, sx(row.q75), y + 18), radius=6, fill=(196, 220, 250), outline=BLUE, width=3)
        draw.line((sx(row.median_price_all), y - 24, sx(row.median_price_all), y + 24), fill=BLUE, width=6)
        draw.ellipse((sx(row.mean_price_all) - 7, y - 7, sx(row.mean_price_all) + 7, y + 7), fill=ORANGE)
        draw.text((w - margin_r + 10, y - 16), fmt_value(row.median_price_latest, "price"), font=value_font, fill=INK)

    legend_y = 98
    draw.rectangle((w - 760, legend_y, w - 730, legend_y + 18), fill=(196, 220, 250), outline=BLUE)
    draw.text((w - 720, legend_y - 4), "IQR", font=font(21), fill=MUTED)
    draw.line((w - 640, legend_y + 9, w - 600, legend_y + 9), fill=BLUE, width=5)
    draw.text((w - 590, legend_y - 4), "중앙값", font=font(21), fill=MUTED)
    draw.ellipse((w - 480, legend_y + 2, w - 466, legend_y + 16), fill=ORANGE)
    draw.text((w - 455, legend_y - 4), "평균", font=font(21), fill=MUTED)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_heatmap(df: pd.DataFrame, title: str, out_file: Path) -> None:
    rows = df["display_name"].tolist()
    cols = ["corr_seoul_upper", "corr_gyeonggi_upper"]
    labels = ["서울 상위", "경기 상위"]
    w = 1700
    row_h = 62
    h = 190 + len(rows) * row_h + 80
    margin_l, margin_t = 440, 190
    cell_w, cell_h = 430, 50
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw_title(draw, title, "월간 가격지수 수익률 기준 상관계수", w)
    for j, label in enumerate(labels):
        x = margin_l + j * cell_w
        draw.text((x + 120, margin_t - 50), label, font=font(28, True), fill=INK)
    label_font = font(27, True)
    cell_font = font(26, True)
    for i, row_name in enumerate(rows):
        y = margin_t + i * row_h
        draw.text((80, y + 10), row_name, font=label_font, fill=INK)
        for j, col in enumerate(cols):
            val = pd.to_numeric(df.iloc[i][col], errors="coerce")
            if pd.isna(val):
                color = (232, 235, 238)
                txt = "-"
            else:
                norm = max(0, min(1, (float(val) + 0.3) / 1.3))
                color = (int(246 - 178 * norm), int(247 - 100 * norm), int(248 - 35 * norm))
                txt = f"{val:.2f}"
            x = margin_l + j * cell_w
            draw.rounded_rectangle((x, y, x + cell_w - 12, y + cell_h), radius=8, fill=color)
            tw, th = text_size(draw, txt, cell_font)
            draw.text((x + (cell_w - 12) / 2 - tw / 2, y + cell_h / 2 - th / 2), txt, font=cell_font, fill=INK)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, quality=95)


def save_contact_sheet(paths: list[Path], out_file: Path) -> None:
    thumb_w, thumb_h = 640, 420
    cols = 2
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + 58)), BG)
    draw = ImageDraw.Draw(sheet)
    f = font(22)
    for i, path in enumerate(paths):
        img = Image.open(path).convert("RGB")
        img.thumbnail((thumb_w - 24, thumb_h - 24))
        x = (i % cols) * thumb_w + 12
        y = (i // cols) * (thumb_h + 58) + 12
        sheet.paste(img, (x + (thumb_w - 24 - img.width) // 2, y))
        draw.text((x, y + thumb_h + 8), path.name, font=f, fill=INK)
    sheet.save(out_file, quality=95)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics = pd.read_csv(TABLE_DIR / "eda_metrics_by_candidate.csv", encoding="utf-8-sig")
    monthly = pd.read_csv(TABLE_DIR / "monthly_price_index_candidates.csv", encoding="utf-8-sig")
    text_cols = {"group_id", "display_name", "scope", "level", "kind", "peak_month", "trough_month", "volume_judgement", "index_stability"}
    for col in metrics.columns:
        if col not in text_cols:
            metrics[col] = pd.to_numeric(metrics[col], errors="coerce")
    monthly["month"] = pd.PeriodIndex(monthly["month"], freq="M")
    pivot = monthly.pivot(index="month", columns="display_name", values="price_index")

    outputs: list[Path] = []
    m_base = metrics[metrics["kind"].eq("기본 후보")].copy()
    m_transport = metrics[metrics["kind"].eq("교통 후보")].copy()

    def add(name: str) -> Path:
        path = OUT_DIR / name
        outputs.append(path)
        return path

    save_horizontal_bar(m_base.sort_values("median_monthly_count", ascending=False), "display_name", "median_monthly_count", "후보 지역별 월별 거래량 중앙값", add("01_volume_median_monthly_count_readable.png"), subtitle="구/시군구 기본 후보 기준, 높을수록 월별 지수 안정성 우수", value_kind="count", color_col="scope")
    save_horizontal_bar(metrics.sort_values("low_volume_rate", ascending=False), "display_name", "low_volume_rate", "월 거래량 5건 미만 비율", add("02_low_volume_rate_readable.png"), subtitle="거래량 부족 위험 점검, 낮을수록 안정적", value_kind="fraction", color_col="kind")
    save_distribution_chart(m_base, "후보 지역별 ㎡당 가격 분포", add("03_price_distribution_range_readable.png"))
    save_horizontal_bar(metrics.sort_values("mean_median_gap_pct", ascending=False), "display_name", "mean_median_gap_pct", "평균-중앙값 괴리율", add("04_mean_median_gap_readable.png"), subtitle="값이 클수록 고가 거래·이상치 영향 가능성이 큼", value_kind="pct", color_col="kind")

    seoul_cols = [n for n in ["강남구", "서초구", "영등포구", "동작구", "마포구", "노원구", "도봉구", "금천구"] if n in pivot.columns]
    gyeonggi_cols = [n for n in ["과천시", "성남시 분당구", "광명시", "안양시 동안구", "안양시 만안구", "하남시", "시흥시", "안산시 단원구", "안산시 상록구"] if n in pivot.columns]
    transport_cols = [n for n in m_transport["display_name"] if n in pivot.columns]
    save_line_chart(pivot[seoul_cols], "서울 후보 지역 월별 ㎡당 가격지수", add("05_price_index_seoul_readable.png"))
    save_line_chart(pivot[gyeonggi_cols], "경기 후보 지역 월별 ㎡당 가격지수", add("06_price_index_gyeonggi_readable.png"))
    save_line_chart(pivot[transport_cols], "교통 우수 후보군 월별 ㎡당 가격지수", add("07_price_index_transport_candidates_readable.png"), max_series=6)

    save_horizontal_bar(metrics.sort_values("cumulative_return_pct", ascending=False), "display_name", "cumulative_return_pct", "2015~2025 누적 가격지수 상승률", add("08_cumulative_return_readable.png"), subtitle="첫 유효 월 가격지수 100 대비 변화", value_kind="pct", color_col="kind")
    save_horizontal_bar(metrics.sort_values("max_drawdown_pct", ascending=False), "display_name", "max_drawdown_pct", "최대 고점 대비 하락률", add("09_max_drawdown_readable.png"), subtitle="고점 이후 최저점까지의 하락률, 0에 가까울수록 방어력 우수", value_kind="pct", color_col="kind", note_smaller_is_better=True)
    rec_df = metrics.copy()
    recovery_placeholder = rec_df["recovery_months"].max(skipna=True) + 12
    rec_df["recovery_plot"] = rec_df["recovery_months"].fillna(recovery_placeholder)
    rec_df["recovery_label"] = rec_df["recovery_months"].map(lambda v: "미회복" if pd.isna(v) else f"{int(v):,}개월")
    save_horizontal_bar(
        rec_df.sort_values("recovery_plot", ascending=True),
        "display_name",
        "recovery_plot",
        "저점 이후 이전 고점 회복 소요 기간",
        add("10_recovery_months_readable.png"),
        subtitle="미회복 지역은 실제 회복기간이 아니라 관측 종료 시점까지 이전 고점을 회복하지 못한 지역",
        value_kind="month",
        color_col="kind",
        value_label_col="recovery_label",
    )
    save_heatmap(metrics.sort_values("corr_seoul_upper", ascending=False), "상급지 월간 수익률 연동성", add("11_upper_correlation_heatmap_readable.png"))
    save_horizontal_bar(m_transport.sort_values("final_score", ascending=False), "display_name", "final_score", "교통 우수 후보군 상급지 이동 적합성 점수", add("12_transport_candidate_score_readable.png"), subtitle="진입 가능성·상승력·방어력·회복력·연동성·거래 안정성·교통 점수 합산", value_kind="score", color_col="kind")
    save_horizontal_bar(metrics.sort_values("final_score", ascending=False), "display_name", "final_score", "상급지 이동 적합성 최종 순위 Top 15", add("13_final_route_ranking_readable.png"), subtitle="가격이 비싼 순위가 아니라 이동 루트 후보 적합성 점수", value_kind="score", color_col="kind", max_items=15)

    save_contact_sheet(outputs, OUT_DIR / "00_readable_charts_contact_sheet.png")
    report = OUT_DIR / "CHART_READABILITY_CHECK.md"
    report.write_text(
        "# 도표 가독성 점검 및 재생성 메모\n\n"
        "## 점검 결과\n\n"
        "- 기존 도표는 한글 폰트가 깨지지는 않았지만, 후보가 많은 막대그래프에서 x축 라벨이 회전되어 발표 화면에서 읽기 어려웠다.\n"
        "- 일부 도표는 값 라벨과 후보명이 작아 PPT에 삽입하면 해석 부담이 컸다.\n"
        "- 선그래프는 계열이 많아 과밀했으나, 캔버스와 범례를 키우면 발표 보조자료로 사용할 수 있는 수준이었다.\n\n"
        "## 개선 방식\n\n"
        "- 후보가 많은 막대그래프는 모두 가로 막대로 재생성했다.\n"
        "- 제목, 축, 값 라벨, 후보명을 키웠고 값 단위(%, 점, 개월, 건)를 명시했다.\n"
        "- 선그래프는 2400x1400 해상도로 확대하고 범례에 마지막 가격지수 값을 함께 표시했다.\n"
        "- 가격 분포와 상관관계 히트맵은 행 높이를 키워 후보명이 잘리지 않도록 수정했다.\n\n"
        "- 회복 소요 기간 도표의 표시용 대체값은 `45개월` 대신 `미회복`으로 라벨링했다.\n\n"
        "## 사용 권장\n\n"
        "- 발표 PPT에는 `_readable.png` 버전을 우선 사용한다.\n"
        "- 기존 `chart_images` 폴더는 원본 보존용이고, 이 폴더는 발표용 개선판이다.\n",
        encoding="utf-8",
    )
    print(f"created {len(outputs)} readable charts in {OUT_DIR}")


if __name__ == "__main__":
    main()
