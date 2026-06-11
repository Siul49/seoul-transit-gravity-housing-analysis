from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".codex_pip"))

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "presentation"
FIG_DIR = ROOT / "outputs" / "eda" / "figures"
TABLE_DIR = ROOT / "outputs" / "eda" / "tables"
PPTX_PATH = OUT_DIR / "수도권_상급지_이동_루트_EDA_발표초안.pptx"

FONT = "Malgun Gothic"
BG = RGBColor(248, 249, 251)
INK = RGBColor(31, 41, 55)
MUTED = RGBColor(91, 104, 124)
BLUE = RGBColor(50, 97, 199)
ORANGE = RGBColor(232, 132, 39)
LINE = RGBColor(220, 225, 232)
WHITE = RGBColor(255, 255, 255)


def set_run(run, size=18, bold=False, color=INK):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_textbox(slide, x, y, w, h, text="", size=18, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_run(run, size=size, bold=bold, color=color)
    return box


def add_title(slide, title, subtitle=None, kicker=None):
    if kicker:
        add_textbox(slide, 0.7, 0.42, 11.9, 0.3, kicker, size=11, bold=True, color=BLUE)
    add_textbox(slide, 0.7, 0.72, 11.9, 0.7, title, size=28, bold=True, color=INK)
    if subtitle:
        add_textbox(slide, 0.72, 1.37, 11.5, 0.42, subtitle, size=13, color=MUTED)


def add_bullets(slide, x, y, w, h, bullets, size=15, color=INK, line_spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.space_after = Pt(6)
        p.line_spacing = line_spacing
        for run in p.runs:
            set_run(run, size=size, color=color)
    return box


def add_card(slide, x, y, w, h, title, body, accent=BLUE):
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = WHITE
    shape.line.color.rgb = LINE
    shape.line.width = Pt(1)
    add_textbox(slide, x + 0.22, y + 0.18, w - 0.44, 0.35, title, size=14, bold=True, color=accent)
    add_textbox(slide, x + 0.22, y + 0.58, w - 0.44, h - 0.72, body, size=12.5, color=INK)
    return shape


def add_picture(slide, path, x, y, w, h=None):
    kwargs = {"width": Inches(w)}
    if h is not None:
        kwargs["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kwargs)


def add_table(slide, x, y, w, h, rows, cols, data, col_widths=None, font_size=10.5):
    table_shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = table_shape.table
    if col_widths:
        for i, width in enumerate(col_widths):
            table.columns[i].width = Inches(width)
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.text = str(data[r][c])
            fill = cell.fill
            fill.solid()
            fill.fore_color.rgb = RGBColor(239, 243, 250) if r == 0 else WHITE
            cell.text_frame.word_wrap = True
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if r == 0 or c != 0 else PP_ALIGN.LEFT
                for run in p.runs:
                    set_run(run, size=font_size, bold=(r == 0), color=INK)
    return table_shape


def add_footer(slide, page):
    add_textbox(slide, 0.72, 7.1, 9.5, 0.22, "국토교통부 실거래가 2015~2025 · 서울/경기 아파트 매매 · ㎡당 실거래가 중앙값 기준", size=8.5, color=MUTED)
    add_textbox(slide, 12.2, 7.1, 0.5, 0.22, str(page), size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)


def blank_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    return slide


def format_pct(value):
    try:
        return f"{float(value):.1f}"
    except Exception:
        return str(value)


def make_deck():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ranking = pd.read_csv(TABLE_DIR / "final_route_ranking.csv", encoding="utf-8")
    metrics = pd.read_csv(TABLE_DIR / "eda_metrics_by_candidate.csv", encoding="utf-8")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides = []

    s = blank_slide(prs)
    add_textbox(s, 0.75, 0.65, 11.8, 0.35, "EDA 발표 초안", size=13, bold=True, color=BLUE)
    add_textbox(s, 0.75, 1.25, 11.8, 1.4, "자본 제약 하에서의\n수도권 상급지 이동 루트 분석", size=34, bold=True)
    add_textbox(s, 0.78, 3.0, 9.8, 0.55, "서울·경기 아파트 실거래가 기반 가격 흐름, 위험, 연동성, 교통 후보 평가", size=17, color=MUTED)
    add_card(s, 0.78, 4.25, 3.7, 1.35, "데이터", "2015~2025 서울·경기 아파트 매매 실거래가\n총 653,261건 분석", BLUE)
    add_card(s, 4.75, 4.25, 3.7, 1.35, "핵심 질문", "단번에 강남으로 갈 수 없다면\n어디를 중간 기착지로 볼 수 있는가", ORANGE)
    add_card(s, 8.72, 4.25, 3.7, 1.35, "산출물", "거래량·가격지수·상승력·방어력·회복·연동성·교통 점수", BLUE)
    add_footer(s, 1)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "문제의식", "상급지는 목표지일 수 있지만, 대부분의 가구에게는 한 번에 도달하기 어렵다.", "01")
    add_bullets(s, 0.85, 2.0, 5.5, 3.6, [
        "기존 질문: 강남권이 여전히 우위인가?",
        "축소 질문: 자본 제약이 있다면 어떤 지역을 거쳐 이동할 수 있는가?",
        "따라서 가격 수준만이 아니라 진입 가능성과 위험을 함께 봐야 한다.",
        "결론은 투자 추천이 아니라 데이터상 상대적 이동 후보의 비교다.",
    ], size=17)
    add_card(s, 7.0, 2.0, 5.0, 2.6, "발표의 관점", "“비싼 지역 순위”가 아니라\n“다음 이동 단계로 설명 가능한 지역 순위”를 만든다.", ORANGE)
    add_footer(s, 2)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "EDA가 답할 질문", "분석은 여섯 개 질문에 답하는 방식으로 구성했다.", "02")
    qs = [
        "1. 후보 지역별 거래량이 충분한가?",
        "2. 평균이 아니라 중앙값을 써야 할 정도로 이상치가 큰가?",
        "3. 월별 가격지수가 안정적으로 계산되는가?",
        "4. 상승력·하락 방어력·회복 속도는 차이가 있는가?",
        "5. 서울/경기 상위 지역과 흐름이 비슷한 지역은 어디인가?",
        "6. 교통 우수 후보군이 중간 기착지로 설명되는가?",
    ]
    for i, q in enumerate(qs):
        x = 0.85 + (i % 2) * 6.0
        y = 2.0 + (i // 2) * 1.25
        add_card(s, x, y, 5.55, 0.95, f"Q{i+1}", q[3:], BLUE if i < 3 else ORANGE)
    add_footer(s, 3)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "데이터와 분석 대상", "구/시군구 단위 기본 후보와 동 단위 교통 후보를 분리했다.", "03")
    add_bullets(s, 0.85, 1.95, 5.7, 3.2, [
        "가격 데이터: 국토교통부 실거래가공개시스템 서울·경기 아파트 매매",
        "기간: 2015~2025년",
        "가격 변수: 거래금액(만원) / 전용면적(㎡)",
        "해제 거래 제외, 월별 중앙값 기반 가격지수 생성",
        "기본 후보는 구/시군구 단위, 교통 후보는 동 단위 보조 분석",
    ], size=15.5)
    table_data = [
        ["구분", "역할", "예시"],
        ["서울 상·중·하", "목표지와 중간 기착지 비교", "강남구, 마포구, 노원구 등"],
        ["경기 상·중·하", "출발지와 대체 이동지 비교", "분당구, 과천시, 시흥시 등"],
        ["교통 후보", "교통 우수 동 단위 보조 검증", "공덕동, 행당동, 한강로동 등"],
    ]
    add_table(s, 6.9, 2.05, 5.55, 2.0, 4, 3, table_data, [1.25, 2.0, 2.3], font_size=10.5)
    add_footer(s, 4)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "분석 설계", "가격 수준, 성장성, 위험, 연동성, 교통을 하나의 점수로 묶었다.", "04")
    add_card(s, 0.85, 1.95, 3.8, 1.25, "가격지수", "각 후보의 첫 유효 월 중앙값을 100으로 두고 월별 변화를 비교", BLUE)
    add_card(s, 4.95, 1.95, 3.8, 1.25, "위험 지표", "고점 대비 최대 하락률과 저점 이후 고점 회복 기간 계산", ORANGE)
    add_card(s, 9.05, 1.95, 3.45, 1.25, "연동성", "서울 상위·경기 상위 월간 수익률과 상관계수 계산", BLUE)
    score_data = [
        ["점수 구성", "해석"],
        ["진입 가능성", "출발지 대비 가격 격차가 작을수록 높음"],
        ["가격 상승력", "가격지수 누적 상승률"],
        ["하락 방어력", "최대 하락폭이 작을수록 높음"],
        ["회복 속도", "회복 기간이 짧을수록 높음"],
        ["상급지 연동성", "서울/경기 상위 지역과의 동조성"],
        ["거래 안정성", "월별 거래량과 결측 안정성"],
        ["교통 접근성", "환승·노선 접근성 보조 점수"],
    ]
    add_table(s, 1.15, 3.65, 11.05, 2.65, 8, 2, score_data, [2.4, 8.65], font_size=10.5)
    add_footer(s, 5)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q1. 거래량은 충분한가?", "구/시군구 단위는 안정적이고, 동 단위 교통 후보는 보조 분석으로 보는 것이 안전하다.", "05")
    add_picture(s, FIG_DIR / "01_volume_median_monthly_count.png", 0.7, 1.75, 5.9)
    add_picture(s, FIG_DIR / "02_low_volume_rate.png", 6.75, 1.75, 5.9)
    add_bullets(s, 0.9, 6.25, 11.7, 0.6, [
        "핵심 해석: 기본 후보 대부분은 월별 거래량이 충분하지만, 청량리동·당산동 등 일부 동 단위 후보는 가격지수 변동성에 주의가 필요하다."
    ], size=12.5, color=MUTED)
    add_footer(s, 6)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q2. 왜 중앙값인가?", "고가 거래와 면적 구성 차이가 평균을 흔들 수 있어 중앙값이 더 안전하다.", "06")
    add_picture(s, FIG_DIR / "03_price_distribution_range.png", 0.65, 1.72, 6.0)
    add_picture(s, FIG_DIR / "04_mean_median_gap.png", 6.75, 1.72, 5.9)
    add_bullets(s, 0.9, 6.23, 11.7, 0.6, [
        "핵심 해석: 서초구, 한강로동 일대, 마포구 등에서 평균-중앙값 괴리가 나타나므로 월별 가격 흐름은 중앙값 기반으로 제시한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 7)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q3. 월별 가격지수는 안정적인가?", "서울과 경기 기본 후보는 안정적으로 비교 가능하고, 동 단위 후보는 별도 주의가 필요하다.", "07")
    add_picture(s, FIG_DIR / "05_price_index_seoul.png", 0.7, 1.72, 5.9)
    add_picture(s, FIG_DIR / "06_price_index_gyeonggi.png", 6.75, 1.72, 5.9)
    add_bullets(s, 0.9, 6.23, 11.7, 0.6, [
        "핵심 해석: 가격 수준 차이를 제거하고 흐름을 비교하기 위해 가격지수를 사용한다. 낮은 가격에서 출발한 지역은 상승률이 크게 보일 수 있어 위험 지표와 함께 해석한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 8)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q4-1. 가격 상승력은 어디가 강한가?", "상승률만 보면 저가 출발 지역과 개발·교통 후보가 강하게 보일 수 있다.", "08")
    add_picture(s, FIG_DIR / "08_cumulative_return.png", 0.78, 1.55, 11.7)
    add_bullets(s, 0.9, 6.25, 11.7, 0.6, [
        "핵심 해석: 상승력은 중요하지만 단독 결론으로 쓰면 위험하다. 진입 가능성, 하락 방어력, 회복 속도와 함께 보아야 한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 9)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q4-2. 하락 방어력과 회복 속도", "상급지 이동 후보는 많이 오르는 것만큼 덜 흔들리고 회복하는 능력도 중요하다.", "09")
    add_picture(s, FIG_DIR / "09_max_drawdown.png", 0.7, 1.72, 5.9)
    add_picture(s, FIG_DIR / "10_recovery_months.png", 6.75, 1.72, 5.9)
    add_bullets(s, 0.9, 6.23, 11.7, 0.6, [
        "핵심 해석: 일부 지역은 누적 상승률이 높아도 하락폭과 미회복 여부가 부담으로 남는다. 이동 루트 판단에는 위험 조정 관점이 필요하다."
    ], size=12.5, color=MUTED)
    add_footer(s, 10)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q5. 상위 지역과 흐름이 비슷한 곳", "서울 상위 기준과 경기 상위 기준을 분리해 연동성을 확인했다.", "10")
    add_picture(s, FIG_DIR / "11_upper_correlation_heatmap.png", 0.88, 1.55, 11.3)
    add_bullets(s, 0.9, 6.25, 11.7, 0.6, [
        "핵심 해석: 과천시는 경기 상위 기준과의 연동성이 강하고, 서초구·강남구는 서울 상위 기준의 기준점 역할을 한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 11)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "Q6. 교통 후보군은 중간 기착지인가?", "교통 우수성이 곧바로 좋은 이동 후보라는 뜻은 아니다.", "11")
    add_picture(s, FIG_DIR / "07_price_index_transport_candidates.png", 0.7, 1.72, 5.9)
    add_picture(s, FIG_DIR / "12_transport_candidate_score.png", 6.75, 1.72, 5.9)
    add_bullets(s, 0.9, 6.23, 11.7, 0.6, [
        "핵심 해석: 공덕동·행당동 일대는 교통 후보 중 상대적으로 설명력이 있지만, 동 단위 거래량과 진입 가격 부담을 함께 고려해야 한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 12)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "최종 결과: 상급지 이동 적합성 순위", "비싼 지역 순위가 아니라, 이동 루트 관점의 종합 점수다.", "12")
    add_picture(s, FIG_DIR / "13_final_route_ranking.png", 0.7, 1.55, 7.1)
    top = ranking.head(6)
    table_rows = [["후보", "유형", "점수", "진입격차%", "누적상승%", "최대하락%"]]
    for _, row in top.iterrows():
        table_rows.append([
            row["display_name"],
            row["kind"].replace(" 후보", ""),
            f"{float(row['final_score']):.1f}",
            format_pct(row["entry_gap_vs_origin_pct"]),
            format_pct(row["cumulative_return_pct"]),
            format_pct(row["max_drawdown_pct"]),
        ])
    add_table(s, 8.25, 1.78, 4.65, 2.6, len(table_rows), 6, table_rows, [1.05, 0.65, 0.55, 0.8, 0.8, 0.8], font_size=8.5)
    add_bullets(s, 8.3, 4.75, 4.35, 1.15, [
        "마포구: 서울 중간 기착지 후보로 해석 가능",
        "성남시 분당구·과천시: 경기 상위 목표지 성격",
        "시흥시·안산시: 진입 가능성은 높지만 상급지 연동성은 별도 검토 필요",
    ], size=11.5)
    add_footer(s, 13)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "지역 유형화", "최종 점수만 제시하지 않고, 이동 루트에서의 역할로 해석한다.", "13")
    type_data = [
        ["유형", "해석", "대표 후보"],
        ["최종 목표지형", "가격 수준과 위계가 높지만 진입 장벽도 높음", "강남구, 서초구, 과천시, 분당구"],
        ["중간 기착지형", "진입 가능성과 상급지 접근성이 균형적", "마포구, 공덕동 일대, 광명시"],
        ["성장 후보형", "상승력은 크지만 변동성과 하락 위험 확인 필요", "행당동 일대, 한강로동 일대"],
        ["출발·저가권형", "진입은 쉽지만 상급지 발판성은 추가 검증 필요", "시흥시, 안산시"],
    ]
    add_table(s, 0.9, 1.95, 11.55, 3.0, len(type_data), 3, type_data, [1.8, 6.4, 3.35], font_size=11)
    add_card(s, 1.05, 5.35, 11.25, 0.85, "발표 문장", "상급지 이동은 “가장 많이 오른 지역”을 찾는 문제가 아니라, 진입 가능성과 위험을 감당하면서 상위 시장 흐름에 연결되는 지역을 찾는 문제다.", ORANGE)
    add_footer(s, 14)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "모델링 계획 1: 기본 통제 모델", "단순 평균 비교가 아니라 주택 특성과 시장 시점을 통제한다.", "14")
    add_card(s, 0.9, 1.75, 5.4, 1.55, "모델 식", "log(㎡당 실거래가) = 지역 계층 + 전용면적 + 층 + 건축연한 + 거래월 고정효과", BLUE)
    add_bullets(s, 0.95, 3.75, 5.3, 1.9, [
        "목적: 지역별 가격 차이가 단순 주택 구성 차이 때문인지 확인",
        "전용면적: 대형·소형 평형 구성 차이 통제",
        "층: 저층·고층 프리미엄 차이 통제",
        "건축연한: 신축·구축 효과 통제",
        "거래월 고정효과: 금리·정책·시장 사이클 같은 공통 충격 통제",
    ], size=13.5)
    add_card(s, 7.0, 1.75, 5.25, 3.8, "이 모델로 확인할 질문", "주택 자체 특성과 거래 시점을 통제한 뒤에도 서울 상위, 경기 상위, 중간 기착지 후보 간 가격 차이가 남는가?\n\n남는다면 지역 계층이나 입지 위계가 단순한 거래 구성 차이 이상으로 작동한다고 해석할 수 있다.", ORANGE)
    add_footer(s, 14)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "모델링 계획 2: 문헌 기반 확장 모델", "교통 접근성과 교육환경을 추가해 설명력을 보강한다.", "15")
    add_card(s, 0.9, 1.75, 5.4, 1.55, "확장 모델 식", "log(㎡당 실거래가) = 기본 통제 변수 + 교통 접근성 + 교육환경 + 지역 계층", BLUE)
    table_data = [
        ["변수", "포함 이유", "자료/대리변수"],
        ["교통 접근성", "직주근접성과 중심지 접근성 반영", "환승역·노선 수, 교통 후보군"],
        ["교육환경", "주거 선호와 학군 수요 반영", "교육서비스업/학원 proxy"],
        ["거래월 고정효과", "시장 전체 충격 통제", "거래연월 더미"],
        ["건축연한·층·면적", "주택 자체 특성 통제", "실거래가 원자료"],
    ]
    add_table(s, 0.95, 3.65, 11.45, 2.35, len(table_data), 3, table_data, [1.55, 5.15, 4.75], font_size=10.5)
    add_bullets(s, 0.95, 6.25, 11.35, 0.45, [
        "핵심 비교: 교통·교육 변수를 추가했을 때 지역 계층 효과가 줄어드는지, 또는 여전히 남는지 확인한다."
    ], size=12.5, color=MUTED)
    add_footer(s, 15)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "모델링 계획 3: EDA 순위 검증", "최종 순위가 특정 가중치에만 의존하지 않는지 확인한다.", "16")
    add_card(s, 0.9, 1.75, 3.55, 1.45, "민감도 분석", "진입 가능성, 상승력, 방어력, 연동성 가중치를 바꿔도 상위 후보가 유지되는지 확인", BLUE)
    add_card(s, 4.9, 1.75, 3.55, 1.45, "유형 분류", "최종 목표지형, 중간 기착지형, 성장 후보형, 출발·저가권형으로 해석", ORANGE)
    add_card(s, 8.9, 1.75, 3.55, 1.45, "모델-EDA 비교", "회귀 결과의 지역 효과와 EDA 점수 순위가 크게 충돌하는지 점검", BLUE)
    add_bullets(s, 1.0, 3.9, 11.1, 1.6, [
        "발표에서는 EDA 결과를 먼저 제시하고, 모델링은 그 결과를 검증·보강하는 단계로 설명한다.",
        "예상 산출물: 기본 모델 회귀표, 확장 모델 회귀표, 가중치 민감도 표, 최종 지역 유형 분류표",
        "해석 기준: 특정 지역을 추천하는 것이 아니라 “중간 기착지로 설명 가능한 정도”를 비교한다.",
    ], size=15)
    add_footer(s, 16)
    slides.append(s)

    s = blank_slide(prs)
    add_title(s, "결론과 다음 단계", "EDA 결과는 모델링과 민감도 분석으로 이어져야 한다.", "17")
    add_bullets(s, 0.9, 1.9, 5.8, 3.7, [
        "구/시군구 기본 후보는 거래량이 충분해 월별 가격지수 비교가 가능하다.",
        "평균보다 중앙값 기반 지표가 가격 흐름을 안정적으로 설명한다.",
        "상승률만으로는 부족하며 하락 방어력과 회복 속도를 함께 봐야 한다.",
        "교통 후보는 강점이 있지만 동 단위 거래량과 높은 진입 가격을 주의해야 한다.",
    ], size=15.5)
    add_card(s, 7.15, 1.95, 5.1, 1.25, "한계", "과거 실거래가 기반 EDA이므로 미래 수익률을 보장하지 않는다. 점수 가중치는 발표용 단순 평균이다.", ORANGE)
    add_card(s, 7.15, 3.55, 5.1, 1.25, "다음 단계", "가중치 민감도 분석, 기본 통제 회귀모델, 교통·교육 변수 확장 모델로 설명력을 보강한다.", BLUE)
    add_footer(s, 17)
    slides.append(s)

    prs.save(PPTX_PATH)
    return PPTX_PATH


if __name__ == "__main__":
    path = make_deck()
    print(path)
