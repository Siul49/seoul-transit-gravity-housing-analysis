from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".codex_pip"))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "presentation"
READABLE_FIG_DIR = ROOT / "outputs" / "share_package" / "chart_images_readable"
LEGACY_FIG_DIR = ROOT / "outputs" / "eda" / "figures"
PPTX_PATH = OUT_DIR / "수도권_상급지_이동_루트_EDA_최종발표자료.pptx"

FONT = "Malgun Gothic"
BG = RGBColor(244, 240, 232)
PAPER = RGBColor(255, 252, 246)
INK = RGBColor(27, 31, 42)
MUTED = RGBColor(99, 104, 116)
LINE = RGBColor(215, 212, 204)
BLUE = RGBColor(36, 87, 214)
ORANGE = RGBColor(242, 106, 46)
TEAL = RGBColor(58, 166, 161)
WHITE = RGBColor(255, 255, 255)


def set_run(run, size=16, bold=False, color=INK):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def box_text(slide, x, y, w, h, text, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    set_run(run, size, bold, color)
    return box


def bullets(slide, x, y, w, h, items, size=14, color=INK):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.space_after = Pt(5)
        for run in p.runs:
            set_run(run, size, False, color)
    return box


def rect(slide, x, y, w, h, fill=WHITE, line=LINE, radius=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x),
        Inches(y),
        Inches(w),
        Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(1)
    return shape


def card(slide, x, y, w, h, label, body, accent=BLUE):
    rect(slide, x, y, w, h, PAPER, LINE, radius=False)
    box_text(slide, x + 0.18, y + 0.15, w - 0.36, 0.28, label, 11, True, accent)
    box_text(slide, x + 0.18, y + 0.5, w - 0.36, h - 0.62, body, 12.5, False, INK)


def title(slide, no, title_text, subtitle):
    box_text(slide, 0.65, 0.35, 0.65, 0.28, f"{no:02d}", 10, True, ORANGE)
    box_text(slide, 0.65, 0.62, 11.9, 0.55, title_text, 28, True, INK)
    box_text(slide, 0.67, 1.2, 11.5, 0.33, subtitle, 12.5, False, MUTED)


def footer(slide):
    box_text(slide, 0.65, 7.12, 10.5, 0.2, "수도권 상급지 이동 후보 EDA · 실거래가 기반 문제 재정의", 8.5, False, MUTED)


def background(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    for x in [0.7, 2.0, 3.4, 5.0, 6.7, 8.2, 10.0, 11.7]:
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(0.2), Inches(x + 0.35), Inches(7.0))
        line.line.color.rgb = RGBColor(231, 226, 216)
        line.line.width = Pt(0.45)
    route = [(0.6, 6.35), (2.4, 5.75), (4.4, 6.1), (6.5, 5.45), (8.7, 5.8), (11.8, 5.15)]
    for (x1, y1), (x2, y2) in zip(route, route[1:]):
        conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        conn.line.color.rgb = BLUE
        conn.line.transparency = 60
        conn.line.width = Pt(1.2)
    for x, y in route:
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - 0.035), Inches(y - 0.035), Inches(0.07), Inches(0.07))
        dot.fill.solid()
        dot.fill.fore_color.rgb = ORANGE
        dot.line.color.rgb = ORANGE


def add_picture(slide, name, x, y, w, h=None):
    path = READABLE_FIG_DIR / name
    if not path.exists():
        path = LEGACY_FIG_DIR / name.replace("_readable", "")
    picture = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    if h is not None and picture.height > Inches(h):
        ratio = Inches(h) / picture.height
        picture.width = int(picture.width * ratio)
        picture.height = int(Inches(h))
    return picture


def table(slide, x, y, w, h, data, widths=None, size=10.5):
    rows = len(data)
    cols = len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    t = shape.table
    if widths:
        for i, width in enumerate(widths):
            t.columns[i].width = Inches(width)
    for r in range(rows):
        for c in range(cols):
            cell = t.cell(r, c)
            cell.text = str(data[r][c])
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(235, 240, 248) if r == 0 else PAPER
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if r == 0 or c != 0 else PP_ALIGN.LEFT
                for run in p.runs:
                    set_run(run, size, r == 0, INK)
    return shape


def new_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background(slide)
    return slide


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    s = new_slide(prs)
    box_text(s, 0.7, 0.62, 11.5, 0.28, "EDA 발표자료", 12, True, BLUE)
    box_text(s, 0.7, 1.18, 11.5, 1.2, "실거래가 데이터를 통해 재정의한\n수도권 상급지 이동 후보 분석", 34, True, INK)
    box_text(s, 0.72, 2.78, 8.8, 0.48, "데이터 상태를 먼저 진단하고, 분석 가능한 문제로 범위를 축소한 과정", 16, False, MUTED)
    card(s, 0.75, 4.2, 3.55, 1.1, "DATA", "2015~2025 서울·경기\n아파트 매매 653,261건", BLUE)
    card(s, 4.55, 4.2, 3.55, 1.1, "SHIFT", "구조적 요인 전체 분석에서\n상급지 이동 후보 탐색으로", ORANGE)
    card(s, 8.35, 4.2, 3.55, 1.1, "EDA", "거래량·중앙값·가격지수·위험·연동성 진단", TEAL)
    footer(s)

    s = new_slide(prs)
    title(s, 1, "원래 기획: 너무 넓은 구조적 요인 분석", "처음에는 수도권 집값 상승을 설명하는 거의 모든 요인을 포함하려 했다.")
    card(s, 0.8, 1.9, 5.3, 3.6, "원래 풀고 싶었던 질문", "개발 호재와 인프라를 통제해도 강남·서초 등 선도 입지는 여전히 우위인가?", BLUE)
    bullets(s, 6.75, 1.85, 5.55, 2.4, [
        "개발 호재, 교통, 생활 인프라, 복지, 교육, 입지 프리미엄을 모두 고려",
        "지역 수와 변수 수가 많아 한 학기 프로젝트로 무거움",
        "자료별 기준 시점과 정량화 방식이 달라 통합이 어려움",
    ], 15)
    card(s, 6.75, 4.6, 5.55, 0.85, "우리의 판단", "모든 요인을 억지로 넣기보다, 실제로 안정적으로 확보 가능한 데이터부터 확인해야 한다.", ORANGE)
    footer(s)

    s = new_slide(prs)
    title(s, 2, "데이터 확인 후 문제를 재정의했다", "실제 활용 가능한 변수는 실거래가 내부 변수와 일부 보조 변수로 좁혀졌다.")
    table(s, 0.8, 1.85, 11.8, 3.05, [
        ["구분", "원래 계획", "데이터 확인 후 판단"],
        ["가격", "지역별 가격 수준과 상승률", "실거래가 기반 ㎡당 가격과 월별 중앙값 가격지수 사용"],
        ["교통", "현재·예정 노선 전체 반영", "현재 접근성과 교통 후보군 중심 보조 분석"],
        ["생활/복지", "병원·공원·복지 예산 포함", "자료 통합 부담이 커 후순위 처리"],
        ["개발 호재", "재개발·GTX 등 포함", "기준 시점이 복잡해 해석 보조로 축소"],
    ], [1.4, 4.8, 5.6], 10.5)
    card(s, 1.0, 5.35, 11.4, 0.9, "수정된 질문", "자본 제약이 있는 가구가 상급지로 이동하려 할 때, 어떤 지역을 중간 기착지 후보로 볼 수 있는가?", ORANGE)
    footer(s)

    s = new_slide(prs)
    title(s, 3, "데이터 수집 기준", "핵심 원자료는 서울·경기 아파트 매매 실거래가이며, 후보 지역은 기본 후보와 교통 후보로 나눴다.")
    table(s, 0.85, 1.85, 5.6, 3.0, [
        ["항목", "내용"],
        ["기간", "2015년~2025년"],
        ["지역", "서울·경기"],
        ["거래 수", "653,261건"],
        ["후보", "총 22개"],
        ["단위", "구/시군구 중심, 동 단위 보조"],
    ], [1.7, 3.9], 12)
    table(s, 7.0, 1.85, 5.25, 3.0, [
        ["후보 구분", "역할"],
        ["기본 후보 17개", "월별 가격지수와 모델링 중심"],
        ["교통 후보 5개", "교통 우수 동 단위 보조 검증"],
        ["교육 proxy", "확장 모델 후보"],
        ["교통 자료", "접근성 설명 보조"],
    ], [1.85, 3.4], 11.2)
    card(s, 1.0, 5.35, 11.2, 0.8, "우리의 판단", "동 단위는 교통 허브를 설명하기 좋지만 거래량이 작을 수 있어, 처음부터 핵심 결론으로 쓰지 않았다.", TEAL)
    footer(s)

    s = new_slide(prs)
    title(s, 4, "전처리 기준", "거래 단위를 지역 비교가 가능한 ㎡당 가격과 월별 가격지수로 바꿨다.")
    steps = [
        ["1", "원자료 정리", "안내문 제외, 실제 거래 헤더부터 읽기"],
        ["2", "거래 정제", "해제 거래 제거, 숫자형 변환"],
        ["3", "파생 변수", "㎡당 실거래가, 거래월, 건축연한 생성"],
        ["4", "월별 집계", "후보별 거래량, 평균, 중앙값 계산"],
        ["5", "가격지수", "첫 유효 월 중앙값을 100으로 환산"],
    ]
    table(s, 0.8, 1.85, 11.8, 3.25, [["단계", "처리", "이유"]] + steps, [0.8, 2.5, 8.5], 11)
    card(s, 1.0, 5.55, 11.2, 0.85, "핵심 선택", "평균은 고가 거래와 면적 구성에 흔들릴 수 있어, 가격 흐름은 월별 중앙값 기반으로 제시했다.", ORANGE)
    footer(s)

    s = new_slide(prs)
    title(s, 5, "데이터 건강 상태", "데이터를 먼저 진단한 결과, 구/시군구는 안정적이고 동 단위 후보는 보조 분석이 적절했다.")
    add_picture(s, "01_volume_median_monthly_count_readable.png", 0.75, 1.72, 5.75, 3.9)
    add_picture(s, "04_mean_median_gap_readable.png", 6.8, 1.72, 5.65, 4.05)
    card(s, 0.95, 6.0, 11.35, 0.7, "진단 결과", "22개 후보 중 18개는 안정권. 평균-중앙값 괴리 최대 25.2%로, 중앙값 기반 가격지수가 더 적절하다.", BLUE)
    footer(s)

    s = new_slide(prs)
    title(s, 6, "EDA 수행 기준", "EDA는 결과를 확정하는 단계가 아니라, 분석 가능한 문제로 좁히는 검증 단계였다.")
    qs = [
        ("Q1", "거래량이 충분한가?", BLUE),
        ("Q2", "중앙값이 필요한가?", ORANGE),
        ("Q3", "가격지수가 안정적인가?", BLUE),
        ("Q4", "상승·하락·회복 차이가 있는가?", TEAL),
        ("Q5", "상위 지역과 연동되는가?", BLUE),
        ("Q6", "교통 후보가 기착지인가?", ORANGE),
    ]
    for i, (label, body, color) in enumerate(qs):
        x = 0.85 + (i % 3) * 4.1
        y = 1.85 + (i // 3) * 1.55
        card(s, x, y, 3.55, 1.1, label, body, color)
    card(s, 1.0, 5.5, 11.2, 0.8, "우리의 판단", "그래프는 많을수록 좋은 것이 아니라, 각 지표가 다음 모델링에 쓸 만큼 안정적인지 확인하기 위한 근거다.", TEAL)
    footer(s)

    s = new_slide(prs)
    title(s, 7, "주요 EDA 결과", "상승률만으로는 부족하고, 위험과 회복 속도를 함께 봐야 했다.")
    add_picture(s, "08_cumulative_return_readable.png", 0.65, 1.68, 4.0, 3.55)
    add_picture(s, "09_max_drawdown_readable.png", 4.75, 1.68, 4.0, 3.55)
    add_picture(s, "11_upper_correlation_heatmap_readable.png", 8.85, 1.68, 3.85, 3.65)
    card(s, 0.95, 5.85, 11.3, 0.82, "해석", "낮은 가격에서 출발한 지역은 상승률이 크게 보일 수 있다. 따라서 하락 방어력, 회복 속도, 상급지 연동성을 함께 봐야 한다.", ORANGE)
    footer(s)

    s = new_slide(prs)
    title(s, 8, "EDA 기반 초기 가설", "데이터 분포를 확인한 뒤, 다음 모델링에서 검증할 가설을 세웠다.")
    table(s, 0.85, 1.78, 11.75, 3.85, [
        ["가설", "EDA 근거", "모델링 검증"],
        ["중앙값 가격지수가 적합", "평균-중앙값 괴리 확인", "평균/중앙값 결과 비교"],
        ["거래 안정성이 우선 조건", "동 단위 후보 일부 불안정", "구/시군구 중심 모델"],
        ["위험 조정 지표가 중요", "상승률과 하락폭이 함께 나타남", "하락률·회복기간 반영"],
        ["교통은 보조 변수", "교통 후보도 진입 가격과 거래량 차이 존재", "교통 변수 추가 효과 확인"],
    ], [2.65, 4.5, 4.6], 10.5)
    card(s, 1.0, 5.95, 11.2, 0.7, "핵심", "EDA의 목적은 답을 확정하는 것이 아니라, 이후 모델링에서 검증할 가설을 만드는 것이다.", TEAL)
    footer(s)

    s = new_slide(prs)
    title(s, 9, "다음 단계: 모델링 계획", "EDA에서 관찰한 지역 차이가 통제 후에도 남는지 확인한다.")
    card(s, 0.85, 1.85, 5.65, 1.45, "기본 통제 모델", "log(㎡당 실거래가)\n= 지역 계층 + 전용면적 + 층 + 건축연한 + 거래월 고정효과", BLUE)
    card(s, 6.9, 1.85, 5.35, 1.45, "확장 모델", "기본 통제 변수\n+ 교통 접근성 + 교육환경", TEAL)
    bullets(s, 1.05, 4.05, 11.0, 1.45, [
        "지역 계층 효과가 주택 특성과 거래 시점을 통제한 뒤에도 남는가?",
        "교통 접근성과 교육환경을 추가했을 때 설명력이 개선되는가?",
        "모델 결과가 EDA에서 관찰한 후보 유형과 충돌하지 않는가?",
    ], 15)
    card(s, 1.0, 6.05, 11.2, 0.68, "발표 결론", "이번 단계의 성과는 특정 지역 추천이 아니라, 데이터 상태를 확인하고 분석 가능한 문제로 연구 질문을 재정의한 것이다.", ORANGE)
    footer(s)

    prs.save(PPTX_PATH)
    print(PPTX_PATH)


if __name__ == "__main__":
    build()
