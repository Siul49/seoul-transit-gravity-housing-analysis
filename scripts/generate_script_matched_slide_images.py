from __future__ import annotations

import csv
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "presentation" / "script_matched_slide_images"
FONT_DIR = ROOT / "outputs" / "presentation" / "assets" / "fonts"

W, H = 3840, 2160

BG = (248, 250, 252)
INK = (28, 38, 54)
MUTED = (102, 116, 139)
FAINT = (226, 232, 240)
PANEL = (239, 244, 250)
WHITE = (255, 255, 255)
BLUE = (36, 87, 214)
TEAL = (58, 166, 161)
ORANGE = (242, 106, 46)
CORAL = (239, 77, 62)
OLIVE = (133, 152, 88)
NAVY = (17, 31, 49)
GOLD = (214, 161, 29)
SLATE = (148, 163, 184)


def font(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont:
    candidates = {
        "regular": ["Pretendard-Regular.otf", "malgun.ttf"],
        "medium": ["Pretendard-Medium.otf", "malgun.ttf"],
        "semibold": ["Pretendard-SemiBold.otf", "malgunbd.ttf"],
        "bold": ["Pretendard-Bold.otf", "malgunbd.ttf"],
    }
    for name in candidates.get(weight, candidates["regular"]):
        path = FONT_DIR / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
        win_path = Path("C:/Windows/Fonts") / name
        if win_path.exists():
            return ImageFont.truetype(str(win_path), size)
    return ImageFont.load_default()


F = {
    "tiny": font(31, "regular"),
    "caption": font(37, "regular"),
    "body": font(48, "regular"),
    "body_m": font(48, "medium"),
    "body_b": font(48, "semibold"),
    "lead": font(58, "medium"),
    "h3": font(64, "semibold"),
    "h2": font(82, "bold"),
    "title": font(94, "bold"),
    "hero": font(114, "bold"),
    "num": font(128, "bold"),
    "formula": font(158, "bold"),
}

LEFT_SECTION_TITLE = font(76, "semibold")
LEFT_SECTION_BODY = font(56, "regular")
LEFT_BULLET_LABEL = font(54, "semibold")
LEFT_BULLET_BODY = font(50, "regular")


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in str(text).split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if text_size(draw, candidate, fnt)[0] <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
            if text_size(draw, word, fnt)[0] <= max_width:
                current = word
            else:
                current = ""
                chunk = ""
                for ch in word:
                    candidate_chunk = chunk + ch
                    if text_size(draw, candidate_chunk, fnt)[0] <= max_width:
                        chunk = candidate_chunk
                    else:
                        if chunk:
                            lines.append(chunk)
                        chunk = ch
                current = chunk
        if current:
            lines.append(current)
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int] = INK,
    max_width: int = 1000,
    line_gap: int = 12,
) -> int:
    x, y = xy
    line_h = text_size(draw, "가", fnt)[1] + line_gap
    for line in wrap_text(draw, text, fnt, max_width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_h
    return y


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int = 28, fill=WHITE, outline=FAINT, width: int = 3) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def base(slide_no: int, title: str, subtitle: str | None = None) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Subtle reference-grid rhythm from the Stitch pages.
    for x in range(320, W, 430):
        draw.line((x, 120, x + 120, H - 150), fill=(234, 238, 244), width=2)

    draw.text((W - 360, 160), f"SLIDE {slide_no:02d}", font=F["body_b"], fill=MUTED)
    draw.line((W - 360, 220, W - 165, 220), fill=MUTED, width=3)
    draw.text((160, 190), title, font=F["title"], fill=INK)
    if subtitle:
        draw.text((164, 310), subtitle, font=F["caption"], fill=MUTED)
    return img, draw


def two_col_base(slide_no: int, title: str, subtitle: str | None = None, panel_title: str | None = None):
    img, draw = base(slide_no, title, subtitle)
    draw.line((1820, 390, 1820, H - 220), fill=FAINT, width=2)
    panel = (1940, 390, 3680, 1940)
    rounded(draw, panel, radius=42, fill=PANEL, outline=None, width=0)
    if panel_title:
        draw.text((2000, 455), panel_title, font=F["body_b"], fill=MUTED)
    return img, draw, panel


def footer(draw: ImageDraw.ImageDraw, text: str, color=MUTED) -> None:
    draw.line((160, H - 175, 3680, H - 175), fill=(232, 238, 245), width=2)
    draw.text((160, H - 130), text, font=F["tiny"], fill=color)


def section(draw: ImageDraw.ImageDraw, x: int, y: int, title: str, body: str, accent=INK, width: int = 1450) -> int:
    draw.text((x, y), title, font=LEFT_SECTION_TITLE, fill=accent)
    y += 94
    return draw_wrapped(draw, (x, y), body, LEFT_SECTION_BODY, INK, width, line_gap=18) + 62


def bullet_block(draw: ImageDraw.ImageDraw, x: int, y: int, items: list[tuple[str, str]], width: int = 1460) -> int:
    for label, body in items:
        draw.ellipse((x, y + 18, x + 15, y + 33), fill=BLUE)
        draw.text((x + 34, y), label, font=LEFT_BULLET_LABEL, fill=INK)
        y += 64
        y = draw_wrapped(draw, (x + 34, y), body, LEFT_BULLET_BODY, INK, width - 34, line_gap=14) + 54
    return y


def metric_card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], label: str, value: str, note: str, color=BLUE) -> None:
    rounded(draw, box, radius=24, fill=WHITE, outline=FAINT, width=3)
    x1, y1, x2, _ = box
    draw.text((x1 + 38, y1 + 34), label, font=F["caption"], fill=color)
    draw.text((x1 + 38, y1 + 92), value, font=F["h2"], fill=INK)
    draw_wrapped(draw, (x1 + 38, y1 + 188), note, F["caption"], MUTED, x2 - x1 - 76, line_gap=8)


def inner_box(panel: tuple[int, int, int, int], pad: int = 72) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = panel
    return (x1 + pad, y1 + 150, x2 - pad, y2 - pad)


def hbar_chart(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    labels: list[str],
    values: list[float],
    value_fmt,
    colors: list[tuple[int, int, int]] | None = None,
    max_value: float | None = None,
    zero_line: bool = False,
) -> None:
    x1, y1, x2, y2 = box
    rounded(draw, box, radius=28, fill=WHITE, outline=FAINT, width=3)
    left = x1 + 290
    right = x2 - 140
    top = y1 + 92
    row_h = (y2 - y1 - 160) / len(labels)
    if max_value is None:
        max_value = max(abs(v) for v in values) * 1.08
    min_value = min(0, min(values)) if zero_line else 0
    span = max_value - min_value
    zero_x = left + int((0 - min_value) / span * (right - left))
    if zero_line:
        draw.line((zero_x, top - 20, zero_x, y2 - 72), fill=MUTED, width=3)
    for i, (label, value) in enumerate(zip(labels, values)):
        y = int(top + i * row_h + row_h * 0.18)
        bar_h = int(row_h * 0.54)
        draw.text((x1 + 50, y + 4), label, font=F["caption"], fill=INK)
        if zero_line:
            end_x = left + int((value - min_value) / span * (right - left))
            bx1, bx2 = sorted((zero_x, end_x))
        else:
            bx1 = left
            bx2 = left + int(value / span * (right - left))
        color = colors[i] if colors else BLUE
        draw.rounded_rectangle((bx1, y, bx2, y + bar_h), radius=6, fill=color)
        if value >= 0:
            tx = bx2 + 22
        else:
            tx = max(left + 12, bx1 + 16)
        draw.text((tx, y + 1), value_fmt(value), font=F["caption"], fill=color if i == 0 else INK)
    for gx in range(5):
        x = left + int(gx / 4 * (right - left))
        draw.line((x, y1 + 72, x, y2 - 72), fill=(236, 240, 246), width=1)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def paste_fit(img: Image.Image, path: Path, box: tuple[int, int, int, int], bg=WHITE) -> None:
    draw = ImageDraw.Draw(img)
    rounded(draw, box, radius=28, fill=bg, outline=FAINT, width=3)
    with Image.open(path) as src:
        src = src.convert("RGB")
        x1, y1, x2, y2 = box
        pad = 42
        max_w, max_h = x2 - x1 - pad * 2, y2 - y1 - pad * 2
        src.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        px = x1 + (x2 - x1 - src.width) // 2
        py = y1 + (y2 - y1 - src.height) // 2
        img.paste(src, (px, py))


def quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    low = math.floor(pos)
    high = math.ceil(pos)
    if low == high:
        return ordered[low]
    return ordered[low] * (high - pos) + ordered[high] * (pos - low)


def regional_access_price_summary() -> list[dict[str, float | int | str]]:
    rows = load_csv(ROOT / "docs" / "images" / "2_scatter_relationship" / "source_data.csv")
    groups: dict[str, dict[str, list[float]]] = {}
    for row in rows:
        region = row["mapped_region"]
        groups.setdefault(region, {"log_acc": [], "log_price": [], "price_per_m2": []})
        groups[region]["log_acc"].append(float(row["log_acc"]))
        groups[region]["log_price"].append(float(row["log_price"]))
        groups[region]["price_per_m2"].append(float(row["price_per_m2"]))

    summary: list[dict[str, float | int | str]] = []
    for region, values in groups.items():
        summary.append(
            {
                "region": region,
                "log_acc": quantile(values["log_acc"], 0.5),
                "log_price": quantile(values["log_price"], 0.5),
                "q1": quantile(values["log_price"], 0.25),
                "q3": quantile(values["log_price"], 0.75),
                "price_m2": quantile(values["price_per_m2"], 0.5),
                "n": len(values["log_price"]),
            }
        )
    return sorted(summary, key=lambda item: float(item["log_acc"]))


def correlation(points: list[dict[str, float | int | str]], x_key: str, y_key: str) -> float:
    xs = [float(p[x_key]) for p in points]
    ys = [float(p[y_key]) for p in points]
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    cov = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
    x_var = sum((x - x_mean) ** 2 for x in xs)
    y_var = sum((y - y_mean) ** 2 for y in ys)
    return cov / math.sqrt(x_var * y_var)


def linear_fit(points: list[dict[str, float | int | str]], x_key: str, y_key: str) -> tuple[float, float]:
    xs = [float(p[x_key]) for p in points]
    ys = [float(p[y_key]) for p in points]
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / sum((x - x_mean) ** 2 for x in xs)
    intercept = y_mean - slope * x_mean
    return slope, intercept


def draw_slide_07_chart(img: Image.Image, box: tuple[int, int, int, int]) -> None:
    draw = ImageDraw.Draw(img)
    rounded(draw, box, radius=28, fill=WHITE, outline=FAINT, width=3)
    x1, y1, x2, y2 = box

    data = regional_access_price_summary()
    row_count = sum(int(item["n"]) for item in data)
    r_value = correlation(data, "log_acc", "log_price")
    slope, intercept = linear_fit(data, "log_acc", "log_price")

    draw.text((x1 + 64, y1 + 54), "지역별 접근성 중앙값과 가격 중앙값", font=F["body_b"], fill=INK)
    draw.text(
        (x1 + 64, y1 + 112),
        f"분석용 표본 {row_count:,}건을 8개 지역으로 요약, 세로선은 가격 IQR",
        font=F["caption"],
        fill=MUTED,
    )

    plot = (x1 + 190, y1 + 255, x2 - 120, y2 - 210)
    px1, py1, px2, py2 = plot
    x_min = min(float(item["log_acc"]) for item in data) - 0.22
    x_max = max(float(item["log_acc"]) for item in data) + 0.24
    y_min = min(float(item["q1"]) for item in data) - 0.22
    y_max = max(float(item["q3"]) for item in data) + 0.20

    def sx(value: float) -> int:
        return int(px1 + (value - x_min) / (x_max - x_min) * (px2 - px1))

    def sy(value: float) -> int:
        return int(py2 - (value - y_min) / (y_max - y_min) * (py2 - py1))

    for tick in [5.6, 6.0, 6.4, 6.8, 7.2, 7.6]:
        y = sy(tick)
        draw.line((px1, y, px2, y), fill=(231, 236, 244), width=2)
        draw.text((px1 - 22, y), f"{tick:.1f}", font=F["tiny"], fill=MUTED, anchor="rm")
    for tick in [7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5]:
        x = sx(tick)
        draw.line((x, py1, x, py2), fill=(237, 241, 247), width=2)
        draw.text((x, py2 + 30), f"{tick:.1f}", font=F["tiny"], fill=MUTED, anchor="mt")

    draw.line((px1, py1, px1, py2), fill=(199, 208, 222), width=3)
    draw.line((px1, py2, px2, py2), fill=(199, 208, 222), width=3)
    draw.text((px1, py2 + 82), "직주근접 가치 점수(Log)", font=F["caption"], fill=MUTED)
    draw.text((px1 - 76, py1 - 56), "가격 수준(Log)", font=F["caption"], fill=MUTED)

    tx1, tx2 = x_min + 0.1, x_max - 0.1
    draw.line((sx(tx1), sy(slope * tx1 + intercept), sx(tx2), sy(slope * tx2 + intercept)), fill=CORAL, width=7)

    colors = {
        "강남구": CORAL,
        "서초구": ORANGE,
        "마포구": BLUE,
        "영등포구": BLUE,
        "성남시 분당구": TEAL,
    }
    label_offsets = {
        "강남구": (-140, -66),
        "서초구": (-132, 38),
        "마포구": (-112, -72),
        "영등포구": (-154, 42),
        "성남시 분당구": (32, -76),
        "안양시 동안구": (34, 42),
        "노원구": (34, -68),
        "안산시 상록구": (30, 42),
    }

    for item in data:
        region = str(item["region"])
        x = sx(float(item["log_acc"]))
        y = sy(float(item["log_price"]))
        low = sy(float(item["q1"]))
        high = sy(float(item["q3"]))
        color = colors.get(region, SLATE)
        radius = min(34, max(22, int(14 + math.sqrt(int(item["n"])) * 0.17)))
        draw.line((x, high, x, low), fill=(182, 192, 207), width=7)
        draw.line((x - 20, high, x + 20, high), fill=(182, 192, 207), width=5)
        draw.line((x - 20, low, x + 20, low), fill=(182, 192, 207), width=5)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color, outline=WHITE, width=5)
        ox, oy = label_offsets.get(region, (26, -42))
        label_x = x + ox
        label_y = y + oy
        draw.rounded_rectangle((label_x - 18, label_y - 12, label_x + text_size(draw, region, F["tiny"])[0] + 18, label_y + 36), radius=10, fill=WHITE, outline=(224, 230, 238), width=2)
        draw.text((label_x, label_y), region, font=F["tiny"], fill=INK)

    callout = (x2 - 585, y1 + 55, x2 - 72, y1 + 180)
    draw.rounded_rectangle(callout, radius=18, fill=(248, 250, 252), outline=(222, 229, 238), width=2)
    draw.text((callout[0] + 28, callout[1] + 25), f"지역 중앙값 상관 r = {r_value:.2f}", font=F["caption"], fill=CORAL)
    draw.text((callout[0] + 28, callout[1] + 72), "우상향 관계를 요약치에서도 확인", font=F["tiny"], fill=MUTED)

    draw.text(
        (x1 + 64, y2 - 92),
        "Source: docs/images/2_scatter_relationship/source_data.csv · 점 크기: 지역별 거래 표본 수",
        font=F["tiny"],
        fill=MUTED,
    )


def draw_network(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    rounded(draw, box, radius=28, fill=(17, 29, 45), outline=None, width=0)
    rng = random.Random(42)
    pts = [(rng.randint(x1 + 90, x2 - 90), rng.randint(y1 + 90, y2 - 160)) for _ in range(44)]
    for i, (x, y) in enumerate(pts):
        near = sorted(pts, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)[1:3]
        for nx, ny in near:
            if rng.random() < 0.66:
                draw.line((x, y, nx, ny), fill=(25, 95, 139), width=3)
    for i, (x, y) in enumerate(pts):
        c = BLUE if i % 7 else TEAL
        if i in (7, 18, 29, 38):
            c = GOLD
        r = rng.randint(9, 22)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=c)
    for x, y, label in [(x1 + 930, y1 + 530, "GBD"), (x1 + 1170, y1 + 430, "YBD"), (x1 + 760, y1 + 770, "CBD"), (x1 + 1230, y1 + 890, "BBD")]:
        draw.ellipse((x - 32, y - 32, x + 32, y + 32), fill=GOLD, outline=WHITE, width=5)
        draw.text((x + 45, y - 28), label, font=F["caption"], fill=WHITE)
    draw.text((x1 + 70, y2 - 105), "Transit Gravity Visualization", font=F["h3"], fill=WHITE)
    draw.text((x1 + 70, y2 - 52), "SEOUL ACCESSIBILITY MAP", font=F["caption"], fill=SLATE)


def slide_01() -> None:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    for x in range(320, W, 430):
        draw.line((x, 120, x + 120, H - 150), fill=(234, 238, 244), width=2)
    draw.text((W - 360, 160), "SLIDE 01", font=F["body_b"], fill=MUTED)
    draw.line((W - 360, 220, W - 165, 220), fill=MUTED, width=3)
    draw.text((W // 2, 840), "수도권 집값을 결정하는\n진짜 엔진은 어디인가?", font=F["hero"], fill=INK, anchor="mm", align="center", spacing=18)
    draw.text((W // 2, 1130), "주요 일자리 접근성이 이끄는 아파트 가격 흐름 분석", font=F["lead"], fill=MUTED, anchor="mm")
    draw.line((W // 2 - 420, 1280, W // 2 + 420, 1280), fill=FAINT, width=4)
    draw.text((W // 2, 1395), "김경수, 정규호", font=F["body"], fill=INK, anchor="mm")
    img.save(OUT_DIR / "slide_01_title.png")


def slide_02_core_question_legacy() -> None:
    img, draw, panel = two_col_base(
        2,
        "핵심 질문은 ‘직주근접’이 가격을 얼마나 설명하는가다",
        "발표는 수식이 아니라 데이터가 결론으로 이어지는 경로를 보여준다.",
        "ANALYSIS ROADMAP",
    )
    y = 455
    y = section(draw, 160, y, "질문", "수도권 집값의 공간적 격차를 만드는 핵심 동력은 무엇인가?", BLUE)
    y = section(draw, 160, y, "가설", "주요 업무지구에 더 빠르게 닿는 주거지는 상승장에서는 더 비싸고, 하락장에서는 덜 무너진다.", TEAL)
    section(draw, 160, y, "검증", "70만 건 실거래가와 출퇴근 소요시간, 근로소득 통계를 결합해 OLS와 MDD 회귀로 확인한다.", ORANGE)
    x1, y1, x2, y2 = inner_box(panel)
    cards = [
        ("DATA", "706,069건", "정제된 아파트 실거래가"),
        ("ACCESS", "A_i", "일자리 질량 / 통근 소요시간"),
        ("MODEL", "OLS + MDD", "가격 격차와 하락 방어력 검증"),
        ("INSIGHT", "51.8%", "통근 가치만으로 설명되는 가격 격차"),
    ]
    cx, cy = x1, y1 + 80
    for i, (label, value, note) in enumerate(cards):
        bx = cx + (i % 2) * 760
        by = cy + (i // 2) * 440
        metric_card(draw, (bx, by, bx + 690, by + 320), label, value, note, [BLUE, OLIVE, TEAL, CORAL][i])
        if i in (0, 2):
            draw.line((bx + 690, by + 160, bx + 760, by + 160), fill=FAINT, width=4)
        if i == 0:
            draw.line((bx + 345, by + 320, bx + 345, by + 440), fill=FAINT, width=4)
    footer(draw, "다음 장에서는 직주근접을 계량화하기 위한 중력 모형을 먼저 정의한다.")
    img.save(OUT_DIR / "slide_02_core_question.png")


def slide_02() -> None:
    img, draw, panel = two_col_base(
        2,
        "실증 가설은 가격 견인력과 하락 방어력으로 나뉜다",
        "접근성 지수는 설명용 장식이 아니라 상승장과 침체기에서 각각 검증할 핵심 변수다.",
        "EMPIRICAL HYPOTHESES",
    )
    y = 455
    y = section(
        draw,
        160,
        y,
        "공간적 응용",
        "물리적 중력 법칙을 차용해 일자리 소득 규모에는 비례하고 통근 시간에는 반비례하는 접근성 공식을 설계했다.",
        BLUE,
    )
    y = section(
        draw,
        160,
        y,
        "가설 1 | 상승기 가격",
        "일자리 접근성(Aᵢ)이 높을수록 동일 조건 아파트 대비 평당 거래 가격이 유의미하게 높을 것이다.",
        TEAL,
    )
    section(
        draw,
        160,
        y,
        "가설 2 | 하락기 MDD",
        "시장 침체기에는 접근성이 좋은 지역일수록 가격 하방 지지력이 작동해 자산 낙폭을 유의미하게 완화할 것이다.",
        ORANGE,
    )

    x1, y1, x2, y2 = inner_box(panel)
    rounded(draw, (x1 + 70, y1 + 90, x2 - 70, y1 + 430), radius=30, fill=WHITE, outline=FAINT, width=3)
    draw.text((x1 + 130, y1 + 145), "접근성 지수 설계", font=F["caption"], fill=MUTED)
    draw.text((x1 + 130, y1 + 240), "Aᵢ = Σ Mⱼ / Tᵢⱼ", font=font(112, "bold"), fill=INK)
    draw.text((x1 + 130, y1 + 360), "일자리 질량은 크게, 통근 시간은 작게 반영한다", font=F["caption"], fill=MUTED)

    cards = [
        (
            "OLS",
            "상승기 가격 견인력",
            "통제 변수 이후에도 접근성 계수가 양(+)이고 유의하면 가격 프리미엄 가설을 지지한다.",
            TEAL,
        ),
        (
            "MDD",
            "하락기 자산 방어력",
            "침체기 낙폭이 작아지는 방향이면 접근성이 가격 하방 지지력으로 작동한다고 해석한다.",
            ORANGE,
        ),
    ]
    for i, (tag, title, body, color) in enumerate(cards):
        by = y1 + 560 + i * 360
        rounded(draw, (x1 + 70, by, x2 - 70, by + 270), radius=30, fill=WHITE, outline=FAINT, width=3)
        draw.rounded_rectangle((x1 + 120, by + 58, x1 + 250, by + 132), radius=16, fill=color)
        draw.text((x1 + 185, by + 96), tag, font=F["body_b"], fill=WHITE, anchor="mm")
        draw.text((x1 + 300, by + 54), title, font=F["h3"], fill=INK)
        draw_wrapped(draw, (x1 + 300, by + 145), body, F["body"], MUTED, x2 - x1 - 470, line_gap=14)

    footer(draw, "이 두 가설을 기준으로 접근성 지수를 만들고, 이후 OLS와 MDD로 각각 검증한다.")
    img.save(OUT_DIR / "slide_02_hypotheses.png")


def slide_03() -> None:
    img, draw, panel = two_col_base(
        3,
        "중력 모형은 일자리의 끌어당김을 수식화한다",
        "일자리의 규모가 클수록, 통근 시간이 짧을수록 주거지의 접근성은 커진다.",
        "ACCESSIBILITY FORMULA",
    )
    y = 455
    y = section(draw, 160, y, "뉴턴의 만유인력 법칙 응용", "두 물체 사이의 인력이 질량에 비례하고 거리의 제곱에 반비례하듯, 도시 공간에서는 일자리 질량과 통근 비용이 주거 가치의 방향을 만든다.", BLUE)
    bullet_block(
        draw,
        170,
        y,
        [
            ("목적지의 규모 Mⱼ", "일자리 수, 시설 면적, 소득 수준 등 목적지가 갖는 흡인력"),
            ("통행 비용 Tᵢⱼ", "출발지 i에서 목적지 j까지 이동하는 데 걸리는 실제 시간"),
            ("접근성 Aᵢ", "각 목적지의 흡인력을 통근시간으로 할인해 합산한 주거지별 점수"),
        ],
    )
    x1, y1, x2, y2 = inner_box(panel)
    draw.text((x1 + 270, y1 + 410), "A", font=F["formula"], fill=INK)
    draw.text((x1 + 395, y1 + 470), "i", font=F["h3"], fill=INK)
    draw.text((x1 + 480, y1 + 410), "=", font=F["formula"], fill=INK)
    draw.text((x1 + 625, y1 + 390), "Σ", font=font(210, "bold"), fill=OLIVE)
    draw.text((x1 + 850, y1 + 330), "M", font=F["formula"], fill=INK)
    draw.text((x1 + 1000, y1 + 390), "j", font=F["h3"], fill=INK)
    draw.line((x1 + 820, y1 + 505, x1 + 1055, y1 + 505), fill=INK, width=7)
    draw.text((x1 + 840, y1 + 535), "T", font=F["formula"], fill=INK)
    draw.text((x1 + 970, y1 + 595), "ij", font=F["h3"], fill=INK)
    draw.text((x1 + 1085, y1 + 490), "β", font=F["h2"], fill=INK)
    draw.text((x1 + 150, y1 + 845), "Aᵢ : i존의 접근성", font=F["body"], fill=INK)
    draw.text((x1 + 150, y1 + 935), "Mⱼ : j존의 일자리 가치 질량", font=F["body"], fill=INK)
    draw.text((x1 + 150, y1 + 1025), "Tᵢⱼ : i존에서 j존까지의 통행시간", font=F["body"], fill=INK)
    draw.text((x1 + 150, y1 + 1115), "β : 통행시간 마찰계수", font=F["body"], fill=INK)
    footer(draw, "이제 분자인 일자리 가치 질량을 국가 통계로 계산한다.")
    img.save(OUT_DIR / "slide_03_gravity_model.png")


def slide_04() -> None:
    img, draw, panel = two_col_base(
        4,
        "강남은 압도적인 일자리 가치 질량을 가진다",
        "원천징수지 기준 근로소득과 종사자 수를 결합해 4대 업무지구의 경제적 질량을 계산했다.",
        "JOB DISTRICT MASS",
    )
    y = 455
    y = section(draw, 160, y, "자료 출처", "국세청 원천징수지별 근로소득 통계와 통계청 지역별 고용조사 데이터를 결합했다.", BLUE)
    y = section(draw, 160, y, "가치 산정", "총 종사자 수 × 평균 총급여액 = 해당 지구의 경제적 가치 질량(Mⱼ)", TEAL)
    section(draw, 160, y, "핵심 발견", "GBD(강남)가 49.6조 원으로 가장 크고, YBD·CBD·BBD가 뒤따른다.", CORAL)
    rows = load_csv(ROOT / "docs" / "images" / "6_job_districts_value" / "job_districts_value.csv")
    labels = [r["District_Name"].replace(" (", "\n(") for r in rows]
    values = [float(r["Economic_Mass_Billion_Won"]) / 1000 for r in rows]
    colors = [OLIVE, BLUE, TEAL, SLATE]
    hbar_chart(draw, inner_box(panel), labels, values, lambda v: f"{v:.1f}조", colors, max_value=55)
    footer(draw, "일자리의 질량을 구했으므로, 다음에는 그 일자리까지 실제로 얼마나 걸리는지 계산한다.")
    img.save(OUT_DIR / "slide_04_job_mass.png")


def slide_05() -> None:
    img, draw, panel = two_col_base(
        5,
        "통근 시간은 직선거리가 아니라 네트워크 시간으로 계산했다",
        "실제 체감 가치는 역세권 여부보다 분 단위 소요시간에 가깝다.",
        "TRANSIT NETWORK DYNAMICS",
    )
    y = 455
    bullet_block(
        draw,
        170,
        y,
        [
            ("수도권 지하철 네트워크 구축", "700여 개 역사와 노선 링크 정보를 로컬 그래프로 구성"),
            ("환승·대기 패널티 반영", "도보 환승 통로 시간과 배차 간격에 따른 대기 시간을 동적으로 반영"),
            ("정밀 최단경로 산출", "다익스트라 알고리즘으로 각 주거지에서 4대 업무지구까지의 현실적 소요시간 계산"),
            ("분모 Tᵢⱼ 확정", "단순 거리 대신 출근자가 체감하는 시간 비용을 접근성 지수에 반영"),
        ],
        width=1450,
    )
    draw_network(draw, inner_box(panel))
    footer(draw, "일자리 질량과 통근시간을 결합하면 주거지역별 접근성 지수가 나온다.")
    img.save(OUT_DIR / "slide_05_transit_time.png")


def slide_06() -> None:
    img, draw, panel = two_col_base(
        6,
        "접근성 지수의 하락은 실제 평당가 하락과 같은 방향이다",
        "상급지·중급지·하급지 대표 입지를 비교하면 지수와 가격이 함께 낮아진다.",
        "ACCESSIBILITY SPECTRUM",
    )
    y = 455
    y = section(draw, 160, y, "3단계 스펙트럼", "서초 교대역, 안양 범계역, 안산 중앙역을 같은 기준으로 놓고 접근성 지수와 실제 평당가를 대비했다.", BLUE)
    section(draw, 160, y, "해석", "OLS를 돌리기 전에도 직주근접 점수의 방향성과 시장 가격의 방향성이 강하게 맞물린다.", TEAL)
    x1, y1, x2, y2 = inner_box(panel)
    items = [
        ("상급지", "서초구 교대역", 1607, "5,620만 원", OLIVE),
        ("중급지", "안양 동안구 범계역", 907, "2,341만 원", BLUE),
        ("하급지", "안산 단원구 중앙역", 507, "1,599만 원", ORANGE),
    ]
    max_score = 1700
    for i, (tier, name, score, price, color) in enumerate(items):
        yy = y1 + 120 + i * 370
        rounded(draw, (x1 + 60, yy, x2 - 60, yy + 250), radius=26, fill=WHITE, outline=FAINT, width=3)
        draw.text((x1 + 105, yy + 46), tier, font=F["caption"], fill=color)
        draw.text((x1 + 105, yy + 105), name, font=F["h3"], fill=INK)
        draw.text((x1 + 105, yy + 180), f"평당가 {price}", font=F["body"], fill=MUTED)
        bar_x = x1 + 730
        bar_right = x2 - 330
        value_x = x2 - 120
        bar_y = yy + 108
        draw.rounded_rectangle((bar_x, bar_y, bar_right, bar_y + 54), radius=10, fill=(232, 238, 245))
        draw.rounded_rectangle((bar_x, bar_y, bar_x + int((bar_right - bar_x) * score / max_score), bar_y + 54), radius=10, fill=color)
        draw.text((value_x, yy + 100), f"{score:,}점", font=F["body_b"], fill=color, anchor="ra")
    footer(draw, "이 정합성이 대표 사례에만 머무르는지, 수도권 전체 데이터로 확장해 확인한다.")
    img.save(OUT_DIR / "slide_06_access_price_spectrum.png")


def slide_07() -> None:
    img, draw, panel = two_col_base(
        7,
        "지역별 중앙값에서도 접근성과 가격은 같은 방향이다",
        "거래 단위 점을 모두 보여주기보다 지역별 중앙값과 가격 분포로 관계를 요약했다.",
        "ACCESSIBILITY INDEX VS PRICE",
    )
    y = 455
    y = section(draw, 160, y, "EDA 검증", "분석용 거래 표본을 지역별로 요약해 접근성 중앙값과 가격 중앙값의 방향을 확인했다.", BLUE)
    y = section(draw, 160, y, "핵심 관찰", "강남·서초는 오른쪽 위, 안산·안양은 왼쪽 아래에 놓이며 지역 위계가 분명하게 갈린다.", TEAL)
    section(draw, 160, y, "다음 판단", "변수 설계가 타당하므로 회귀분석에서 다른 조건을 통제한 뒤 순수한 기여도를 추정한다.", ORANGE)
    draw_slide_07_chart(img, inner_box(panel))
    footer(draw, "시각적 정합성을 확인했으므로, 모델에 넣을 데이터셋을 어떻게 정제했는지 공개한다.")
    img.save(OUT_DIR / "slide_07_eda_validation.png")


def slide_08() -> None:
    img, draw, panel = two_col_base(
        8,
        "회귀분석 전, 가격을 왜곡하는 거래를 제거했다",
        "전처리는 결론을 예쁘게 만들기 위한 작업이 아니라 종속변수의 신뢰도를 지키는 작업이다.",
        "DATA CLEANING PIPELINE",
    )
    y = 455
    section(draw, 160, y, "전처리 원칙", "해제 거래, 지하층, 극단 이상치, 비정형 단지명 문제를 순서대로 제거하거나 정형화했다.", BLUE)
    x1, y1, x2, y2 = inner_box(panel)
    steps = [
        ("01", "해제 거래 제거", "허위·취소 거래로 인한 시세 부풀리기 차단"),
        ("02", "지상층 필터링", "반지하·지하층 고유 결함에 따른 왜곡 제거"),
        ("03", "상하위 1% 이상치 제거", "펜트하우스 등 특수 거래의 회귀계수 편향 방지"),
        ("04", "브랜드 텍스트 정형화", "아파트명에서 1군 브랜드 여부를 더미 변수로 변환"),
    ]
    for i, (num, title, desc) in enumerate(steps):
        yy = y1 + 90 + i * 300
        rounded(draw, (x1 + 80, yy, x2 - 80, yy + 210), radius=24, fill=WHITE, outline=FAINT, width=3)
        draw.text((x1 + 125, yy + 58), num, font=F["h3"], fill=[BLUE, TEAL, ORANGE, OLIVE][i])
        draw.text((x1 + 255, yy + 48), title, font=F["h3"], fill=INK)
        draw_wrapped(draw, (x1 + 255, yy + 126), desc, F["body"], MUTED, x2 - x1 - 430, line_gap=10)
        if i < len(steps) - 1:
            draw.line((x1 + 820, yy + 210, x1 + 820, yy + 300), fill=FAINT, width=5)
    footer(draw, "정제 과정을 거친 뒤 최종 마스터 데이터셋의 형태를 확인한다.")
    img.save(OUT_DIR / "slide_08_cleaning_pipeline.png")


def slide_09() -> None:
    img, draw, panel = two_col_base(
        9,
        "데이터셋은 접근성 효과를 분리하도록 정리됐다",
        "가격, 입지, 단지 조건을 한 행에 묶어 회귀분석의 입력 단위로 만들었다.",
        "MASTER DATASET SPEC",
    )
    y = 455
    y = section(draw, 160, y, "데이터 형태", "정제된 아파트 실거래 706,069건과 12개 원천 피처를 같은 행 단위로 맞췄다.", BLUE)
    y = section(draw, 160, y, "모델 투입 의미", "면적·층수·브랜드·연식은 가격 예측용 장식이 아니라 외부 조건을 묶는 통제 장치다.", TEAL)
    section(draw, 160, y, "다음 연결", "로그 변환 후 OLS에서 접근성 계수만 분리해 읽을 수 있도록 준비한다.", ORANGE)
    x1, y1, x2, y2 = inner_box(panel)

    card_y = y1 + 54
    card_w = 468
    cards = [
        ("OBSERVATIONS", "706,069", "마스터 거래 표본", BLUE),
        ("COLUMNS", "12", "원천 피처 컬럼", TEAL),
        ("PERIOD", "2015-2025", "실거래 관측 구간", ORANGE),
    ]
    for i, (label, value, note, color) in enumerate(cards):
        bx = x1 + 60 + i * (card_w + 34)
        rounded(draw, (bx, card_y, bx + card_w, card_y + 230), radius=22, fill=WHITE, outline=FAINT, width=3)
        draw.text((bx + 36, card_y + 32), label, font=F["caption"], fill=color)
        value_font = font(70, "bold") if label == "PERIOD" else F["h2"]
        draw.text((bx + 36, card_y + 88), value, font=value_font, fill=INK)
        draw.text((bx + 36, card_y + 170), note, font=F["caption"], fill=MUTED)

    group_title_y = y1 + 345
    draw.text((x1 + 60, group_title_y), "OLS에 들어가는 변수 묶음", font=F["body_b"], fill=INK)
    groups = [
        ("종속 변수", "price_per_m2 → log_price", BLUE),
        ("핵심 변수", "accessibility_index → log_acc", TEAL),
        ("통제 변수", "area_m2 · floor · age · brand", ORANGE),
        ("위치·시점", "mapped_region · deal_ym", OLIVE),
    ]
    for i, (label, body, color) in enumerate(groups):
        gx = x1 + 60 + (i % 2) * 740
        gy = y1 + 425 + (i // 2) * 150
        rounded(draw, (gx, gy, gx + 700, gy + 118), radius=18, fill=WHITE, outline=FAINT, width=3)
        draw.rounded_rectangle((gx + 28, gy + 34, gx + 54, gy + 84), radius=7, fill=color)
        draw.text((gx + 82, gy + 25), label, font=F["caption"], fill=color)
        draw.text((gx + 82, gy + 70), body, font=F["caption"], fill=INK)

    draw.text((x1 + 60, y1 + 765), "샘플 레코드 구조", font=F["body_b"], fill=INK)
    headers = ["지역", "단지명", "통제 변수", "접근성"]
    rows = [
        ["서초구", "반포자이", "84.9㎡ · 15층 · 브랜드", "1,607"],
        ["안양 동안구", "은하한양", "84.8㎡ · 8층 · 일반", "907"],
        ["안산 상록구", "건건e-편한세상", "59.9㎡ · 2층 · 일반", "507"],
        ["노원구", "중계무지개", "49.5㎡ · 5층 · 일반", "725"],
    ]
    tx, ty = x1 + 60, y1 + 840
    col_w = [260, 420, 570, 225]
    for i, h in enumerate(headers):
        draw.rectangle((tx + sum(col_w[:i]), ty, tx + sum(col_w[: i + 1]), ty + 82), fill=(226, 232, 240))
        draw.text((tx + sum(col_w[:i]) + col_w[i] / 2, ty + 41), h, font=F["caption"], fill=INK, anchor="mm")
    for r, row in enumerate(rows):
        yy = ty + 82 + r * 112
        fill = WHITE if r % 2 == 0 else (245, 248, 252)
        for c, val in enumerate(row):
            xx = tx + sum(col_w[:c])
            draw.rectangle((xx, yy, xx + col_w[c], yy + 112), fill=fill, outline=FAINT, width=2)
            align = "lm" if c in (1, 2) else "mm"
            xpos = xx + 26 if c in (1, 2) else xx + col_w[c] / 2
            draw.text((xpos, yy + 56), val, font=F["caption"], fill=INK, anchor=align)

    footer(draw, "이제 이 데이터셋으로 왜 OLS를 선택했는지 설명한다.")
    img.save(OUT_DIR / "slide_09_master_dataset.png")


def slide_10() -> None:
    img, draw, panel = two_col_base(
        10,
        "OLS는 예측 경쟁이 아니라 순수 기여도 추정을 위한 선택이다",
        "다른 조건을 통제한 뒤 일자리 접근성이 가격을 몇 % 움직이는지만 분리한다.",
        "OLS MODEL DESIGN",
    )
    y = 455
    y = section(draw, 160, y, "분석 목표", "‘살기 좋다’의 총합을 예측하는 것이 아니라, 접근성 하나의 독립적인 가격 기여도를 추정한다.", BLUE)
    section(draw, 160, y, "통제 변수", "면적, 층수, 1군 브랜드, 연식, 거래월 등 가격에 개입하는 조건을 회귀식 안에서 묶어 둔다.", TEAL)
    x1, y1, x2, y2 = inner_box(panel)
    rounded(draw, (x1 + 80, y1 + 170, x2 - 80, y1 + 620), radius=32, fill=WHITE, outline=FAINT, width=3)
    eq_font = font(66, "bold")
    draw.text(
        ((x1 + x2) // 2, y1 + 365),
        "log(Price) = β₀ + β₁·log(Acc)\n+ Σ βₖ·Controlₖ + ε",
        font=eq_font,
        fill=INK,
        anchor="mm",
        align="center",
        spacing=28,
    )
    items = [
        ("β₁", "접근성의\n순수 탄력성", "모델에서 분리해 읽는 핵심 항목", BLUE),
        ("Controlₖ", "통제 변수", "면적·층수·브랜드·연식을 묶는 항목", TEAL),
        ("ε", "오차", "설명되지 않는 변동", ORANGE),
    ]
    for i, (k, v, note, color) in enumerate(items):
        bx1 = x1 + 80 + i * 490
        by1 = y1 + 760
        rounded(draw, (bx1, by1, bx1 + 420, by1 + 320), radius=22, fill=WHITE, outline=FAINT, width=3)
        draw.text((bx1 + 34, by1 + 32), k, font=F["caption"], fill=color)
        title_end = draw_wrapped(draw, (bx1 + 34, by1 + 94), v, F["body_b"], INK, 350, line_gap=8)
        draw_wrapped(draw, (bx1 + 34, title_end + 16), note, F["tiny"], MUTED, 350, line_gap=6)
    footer(draw, "회귀식이 안정적인지 먼저 VIF로 다중공선성을 점검한다.")
    img.save(OUT_DIR / "slide_10_ols_design.png")


def slide_11() -> None:
    img, draw, panel = two_col_base(
        11,
        "모든 변수의 VIF가 1.3 이하라 통계적으로 안정적이다",
        "핵심 변수와 통제 변수 사이의 정보 충돌이 거의 없음을 먼저 확인했다.",
        "VARIANCE INFLATION FACTOR",
    )
    y = 455
    y = section(draw, 160, y, "판정 기준", "VIF < 5.0이면 안정, VIF >= 10.0이면 공선성 왜곡이 심각하다고 본다.", BLUE)
    section(draw, 160, y, "검증 결과", "직주근접 점수 1.06, 면적 1.08, 층수 1.10, 브랜드 1.25, 연식 1.27로 모두 안전 구간이다.", TEAL)
    rows = load_csv(ROOT / "docs" / "images" / "3_vif_correlation" / "vif_values.csv")
    labels = [r["Variable"] for r in rows]
    values = [float(r["VIF"]) for r in rows]
    colors = [OLIVE if i == 0 else BLUE for i in range(len(rows))]
    hbar_chart(draw, inner_box(panel), labels, values, lambda v: f"{v:.2f}", colors, max_value=5.0)
    x1, y1, x2, y2 = inner_box(panel)
    threshold_x = x1 + 290 + int((x2 - 140 - (x1 + 290)) * 5.0 / 5.0)
    draw.line((threshold_x, y1 + 58, threshold_x, y2 - 60), fill=ORANGE, width=4)
    draw.text((threshold_x - 10, y1 + 22), "VIF 5.0 기준선", font=F["tiny"], fill=ORANGE, anchor="ra")
    footer(draw, "모델 안정성을 확인했으므로, 접근성이 가격 격차를 얼마나 설명하는지 본다.")
    img.save(OUT_DIR / "slide_11_vif.png")


def slide_12() -> None:
    img, draw, panel = two_col_base(
        12,
        "출퇴근 편의성만으로도 51.8%의 가격 격차가 설명된다",
        "면적·층수·브랜드·연식을 통제한 뒤에도 접근성 계수는 가장 강하게 남았다.",
        "OLS REGRESSION COEFFICIENTS",
    )
    metric_card(draw, (160, 455, 740, 760), "MODEL FIT", "57.79%", "R-squared", BLUE)
    metric_card(draw, (800, 455, 1380, 760), "KEY BETA", "+0.3630", "log_acc 계수", OLIVE)
    metric_card(draw, (160, 830, 740, 1135), "PRICE GAP", "51.8%", "서초-안산 간 순수 접근성 격차", CORAL)
    metric_card(draw, (800, 830, 1380, 1135), "VALUE", "5.18억", "안산 10억 기준 예측 격차", ORANGE)
    draw_wrapped(draw, (160, 1260), "해석: 실제 전체 가격 격차를 모두 설명하지는 않지만, 통근 접근성 하나만으로도 상당한 경제적 가치가 독립적으로 남는다.", F["body"], INK, 1450, line_gap=16)
    rows = load_csv(ROOT / "docs" / "images" / "4_ols_coefficients" / "ols_coefficients.csv")
    rows = [r for r in rows if r["Variable_Code"] in ["log_acc", "is_major_brand", "floor", "age", "area_m2"]]
    rows.sort(key=lambda r: abs(float(r["Coefficient"])), reverse=True)
    labels = [r["Variable_Name"].replace(" (핵심 변수)", "").replace(" (노후도)", "") for r in rows]
    values = [float(r["Coefficient"]) for r in rows]
    colors = [CORAL if r["Variable_Code"] == "log_acc" else SLATE for r in rows]
    hbar_chart(draw, inner_box(panel), labels, values, lambda v: f"{v:+.4f}", colors, max_value=0.40, zero_line=True)
    footer(draw, "상승기 가격 격차를 확인했으므로, 하락장에서도 방어력이 있는지 검증한다.")
    img.save(OUT_DIR / "slide_12_ols_result.png")


def slide_13() -> None:
    img, draw, panel = two_col_base(
        13,
        "하락장에서도 접근성은 자산의 안전판으로 작동했다",
        "침체기 최대낙폭(MDD)을 종속변수로 두고 접근성의 하방 지지력을 검증했다.",
        "MDD REGRESSION COEFFICIENTS",
    )
    metric_card(draw, (160, 455, 740, 760), "MODEL FIT", "12.41%", "MDD 모델 R-squared", BLUE)
    metric_card(draw, (800, 455, 1380, 760), "KEY BETA", "+0.0364", "하방 지지력 계수", OLIVE)
    metric_card(draw, (160, 830, 740, 1135), "DRAWDOWN", "4.19%p", "서초-안산 간 낙폭 완화", CORAL)
    metric_card(draw, (800, 830, 1380, 1135), "PROTECTION", "5,028만", "고점 12억 기준 자산 보호 규모", ORANGE)
    draw_wrapped(draw, (160, 1260), "해석: 교통과 일자리 접근성은 상승기의 추진체일 뿐 아니라, 하락기에는 가격 하방을 지지하는 안전판 역할도 한다.", F["body"], INK, 1450, line_gap=16)
    rows = load_csv(ROOT / "docs" / "images" / "7_mdd_coefficients" / "mdd_coefficients.csv")
    rows.sort(key=lambda r: abs(float(r["Coefficient"])), reverse=True)
    labels = [r["Variable_Name"].replace(" (하방 지지력)", "").replace(" 여부", "") for r in rows]
    values = [float(r["Coefficient"]) for r in rows]
    colors = [CORAL if r["Variable_Code"] == "log_acc" else SLATE for r in rows]
    hbar_chart(draw, inner_box(panel), labels, values, lambda v: f"{v:+.4f}", colors, max_value=0.045, zero_line=True)
    footer(draw, "다만 실제 시장 격차는 더 크므로, 남는 격차를 강남 고유 프리미엄으로 해석한다.")
    img.save(OUT_DIR / "slide_13_mdd_result.png")


def slide_14() -> None:
    img, draw, panel = two_col_base(
        14,
        "남는 격차는 강남 고유의 초과 프리미엄이다",
        "OLS가 설명한 접근성 가치 너머에는 교육·상권·희소성·안전자산 선호가 남아 있다.",
        "RESIDUAL PREMIUM",
    )
    y = 455
    y = section(draw, 160, y, "가격 격차", "접근성 가치는 51.8%의 격차를 설명하지만 실제 격차는 251.5%에 달한다.", BLUE)
    y = section(draw, 160, y, "하락 방어 격차", "접근성은 4.19%p의 낙폭 방어를 설명하지만 실제 낙폭 격차는 11.51%p다.", TEAL)
    section(draw, 160, y, "해석", "잔여 격차는 8학군, 학원가, 초고급 상권, 커뮤니티 희소성, 안전자산 선호 같은 대체 불가능한 프리미엄 영역이다.", ORANGE)
    x1, y1, x2, y2 = inner_box(panel)
    rounded(draw, (x1 + 80, y1 + 110, x2 - 80, y1 + 610), radius=28, fill=WHITE, outline=FAINT, width=3)
    rounded(draw, (x1 + 80, y1 + 760, x2 - 80, y1 + 1260), radius=28, fill=WHITE, outline=FAINT, width=3)
    comparisons = [
        (y1 + 180, "상승기 가격 격차", 51.8, 251.5, "%"),
        (y1 + 830, "하락기 낙폭 방어", 4.19, 11.51, "%p"),
    ]
    for yy, title, model, actual, unit in comparisons:
        card_left, card_right = x1 + 80, x2 - 80
        draw.text((card_left + 60, yy), title, font=F["h3"], fill=INK)
        base_y = yy + 140
        label_x = card_left + 60
        track_x = card_left + 390
        track_right = card_right - 215
        value_x = card_right - 45
        bar_w = track_right - track_x
        scale = max(model, actual)
        for i, (label, val, color) in enumerate([("OLS 접근성 설명", model, BLUE), ("실제 시장 격차", actual, CORAL)]):
            by = base_y + i * 120
            draw.text((label_x, by + 15), label, font=F["caption"], fill=INK)
            draw.rounded_rectangle((track_x, by, track_right, by + 60), radius=10, fill=(232, 238, 245))
            fill_right = track_x + int(bar_w * val / scale)
            draw.rounded_rectangle((track_x, by, fill_right, by + 60), radius=10, fill=color)
            draw.text((value_x, by + 8), f"{val:g}{unit}", font=F["caption"], fill=color, anchor="ra")
    footer(draw, "마지막으로 이 초과 프리미엄을 더 정교하게 분리하기 위한 후속 과제를 제시한다.")
    img.save(OUT_DIR / "slide_14_gangnam_premium.png")


def slide_15() -> None:
    img, draw, panel = two_col_base(
        15,
        "후속 연구는 공간적 자기상관을 분리하는 방향으로 이어진다",
        "이번 발표는 접근성 가치의 실증이고, 다음 단계는 잔여 프리미엄의 구조를 더 정밀하게 분해하는 것이다.",
        "NEXT RESEARCH PATH",
    )
    y = 455
    y = section(draw, 160, y, "현재 결론", "일자리 접근성은 수도권 집값의 가격 격차와 하락 방어력을 모두 설명하는 핵심 엔진이다.", BLUE)
    y = section(draw, 160, y, "남은 과제", "강남 고유 프리미엄과 인접 지역 간 가격 파급효과는 OLS만으로 완전히 분리하기 어렵다.", ORANGE)
    section(draw, 160, y, "확장 방향", "공간시차모형(SAR)과 지리적 가중 회귀(GWR)로 공간적 동조화와 지역별 계수 차이를 분석한다.", TEAL)
    x1, y1, x2, y2 = inner_box(panel)
    steps = [
        ("OLS", "접근성의 평균 효과 확인", BLUE),
        ("W", "공간 가중치 행렬 구축", OLIVE),
        ("SAR", "인접 지역 가격 파급 통제", ORANGE),
        ("GWR", "지역별 계수 차이 분해", TEAL),
    ]
    draw.text((x1 + 120, y1 + 180), "후속 분석 로드맵", font=F["h3"], fill=INK)
    draw.text((x1 + 120, y1 + 260), "잔여 프리미엄을 공간 구조로 다시 분해한다.", font=F["caption"], fill=MUTED)
    card_w, card_h, gap = 310, 360, 66
    start_x = x1 + 106
    card_y = y1 + 390
    for i, (label, desc, color) in enumerate(steps):
        bx = start_x + i * (card_w + gap)
        rounded(draw, (bx, card_y, bx + card_w, card_y + card_h), radius=28, fill=WHITE, outline=FAINT, width=3)
        cx = bx + card_w // 2
        cy = card_y + 120
        draw.ellipse((cx - 80, cy - 80, cx + 80, cy + 80), fill=WHITE, outline=color, width=6)
        draw.text((cx, cy - 2), label, font=F["h3"], fill=color, anchor="mm")
        draw.text((bx + 34, card_y + 225), f"{i + 1:02d}", font=F["caption"], fill=color)
        draw_wrapped(draw, (bx + 82, card_y + 220), desc, F["caption"], INK, card_w - 116, line_gap=8)
        if i < len(steps) - 1:
            ax1 = bx + card_w + 18
            ax2 = bx + card_w + gap - 18
            ay = card_y + card_h // 2
            draw.line((ax1, ay, ax2, ay), fill=FAINT, width=6)
            draw.polygon([(ax2, ay), (ax2 - 24, ay - 16), (ax2 - 24, ay + 16)], fill=FAINT)
    rounded(draw, (x1 + 110, y1 + 930, x2 - 110, y1 + 1225), radius=30, fill=WHITE, outline=FAINT, width=3)
    draw.text((x1 + 175, y1 + 990), "최종 메시지", font=F["caption"], fill=CORAL)
    draw_wrapped(
        draw,
        (x1 + 175, y1 + 1060),
        "교통과 일자리 접근성은 상승기에는 가격의 추진체, 하락기에는 자산의 안전판으로 작동한다.",
        F["body_b"],
        INK,
        x2 - x1 - 350,
        line_gap=14,
    )
    footer(draw, "발표를 마칩니다. 경청해 주셔서 감사합니다.", color=CORAL)
    img.save(OUT_DIR / "slide_15_closing.png")


def make_contact_sheet() -> None:
    files = sorted(OUT_DIR.glob("slide_*.png"))
    thumb_w, thumb_h = 720, 405
    cols = 3
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGB", (cols * thumb_w + 120, rows * (thumb_h + 92) + 90), (246, 248, 250))
    draw = ImageDraw.Draw(sheet)
    for idx, path in enumerate(files):
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            x = 40 + (idx % cols) * thumb_w
            y = 40 + (idx // cols) * (thumb_h + 92)
            sheet.paste(im, (x, y))
            draw.text((x, y + thumb_h + 18), path.stem.replace("_", " "), font=F["caption"], fill=INK)
    sheet.save(OUT_DIR / "00_contact_sheet.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("slide_*.png"):
        old.unlink()
    contact = OUT_DIR / "00_contact_sheet.png"
    if contact.exists():
        contact.unlink()
    for maker in [
        slide_01,
        slide_02,
        slide_03,
        slide_04,
        slide_05,
        slide_06,
        slide_07,
        slide_08,
        slide_09,
        slide_10,
        slide_11,
        slide_12,
        slide_13,
        slide_14,
        slide_15,
    ]:
        maker()
    make_contact_sheet()
    print(f"wrote {len(list(OUT_DIR.glob('slide_*.png')))} slides to {OUT_DIR}")


if __name__ == "__main__":
    main()
