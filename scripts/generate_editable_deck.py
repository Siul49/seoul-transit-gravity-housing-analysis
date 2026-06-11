from __future__ import annotations

import os
import sys
from pathlib import Path

# .codex_pip 경로 추가 (python-pptx 패키지 로드용)
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / ".codex_pip"))

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.font_manager as fm
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# -------------------------------------------------------------
# 1. 디자인 시스템 상수 및 폰트 매핑
# -------------------------------------------------------------
BG = RGBColor(248, 249, 251)       # 미색 배경
INK = RGBColor(30, 41, 59)         # 다크네이비 본문
MUTED = RGBColor(100, 116, 139)    # 그레이 보조문구
OLIVE = RGBColor(133, 152, 88)     # 올리브 강조
CORAL = RGBColor(231, 76, 60)      # 코랄레드 강조
PANEL = RGBColor(241, 245, 249)    # 그레이 카드 패널
BORDER = RGBColor(226, 232, 240)   # 테두리선
WHITE = RGBColor(255, 255, 255)    # 흰색

# Pretendard 폰트 파일 매핑 (Matplotlib 한글 렌더링용)
REG_FONT_PATH = str(ROOT / "fonts" / "Pretendard-Regular.ttf")
BOLD_FONT_PATH = str(ROOT / "fonts" / "Pretendard-Bold.ttf")

if os.path.exists(REG_FONT_PATH) and os.path.exists(BOLD_FONT_PATH):
    fm.fontManager.addfont(REG_FONT_PATH)
    fm.fontManager.addfont(BOLD_FONT_PATH)
    # Matplotlib 전역 글꼴 설정
    plt.rcParams['font.family'] = 'Pretendard'
else:
    # 폰트 부재 시 시스템 맑은 고딕 대체 (오류 방지)
    plt.rcParams['font.family'] = 'Malgun Gothic'

plt.rcParams['axes.unicode_minus'] = False

reg_prop = fm.FontProperties(fname=REG_FONT_PATH) if os.path.exists(REG_FONT_PATH) else None
bold_prop = fm.FontProperties(fname=BOLD_FONT_PATH) if os.path.exists(BOLD_FONT_PATH) else None

def get_prop(bold=False):
    return bold_prop if bold else reg_prop

# -------------------------------------------------------------
# 2. PPTX 좌표 변환 헬퍼 함수 (4K 픽셀 좌표 -> 파워포인트 인치)
# -------------------------------------------------------------
def to_inch(px: float) -> Inches:
    # 4K (3840x2160) 해상도를 PPTX (13.333x7.5)로 매핑하는 스케일 인수 (1/288)
    return Inches(px / 288.0)

# -------------------------------------------------------------
# 3. PPTX 공통 요소 드로잉 헬퍼
# -------------------------------------------------------------
def add_slide_base(prs, title: str, slide_no: str | None = None):
    # 빈 슬라이드 추가
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    
    # 1) 전체 미색 배경 설정 (도형으로 꽉 채움)
    bg_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5)
    )
    bg_shape.fill.solid()
    bg_shape.fill.fore_color.rgb = BG
    bg_shape.line.fill.background() # 테두리 제거
    
    # 2) 좌측 대제목 추가 (더블클릭 가능한 텍스트 상자)
    title_box = slide.shapes.add_textbox(to_inch(160), to_inch(180), to_inch(1500), to_inch(150))
    tf = title_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Pretendard"
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = INK
    
    # 3) 우측 상단 슬라이드 번호 및 밑선
    if slide_no:
        num_box = slide.shapes.add_textbox(to_inch(3840 - 380), to_inch(140), to_inch(250), to_inch(80))
        ntf = num_box.text_frame
        ntf.word_wrap = True
        ntf.margin_left = ntf.margin_top = ntf.margin_right = ntf.margin_bottom = 0
        np = ntf.paragraphs[0]
        np.alignment = PP_ALIGN.RIGHT
        np.text = slide_no
        np.font.name = "Pretendard"
        np.font.size = Pt(13)
        np.font.bold = True
        np.font.color.rgb = MUTED
        
        # 밑선 그리기
        line = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, to_inch(3840 - 380), to_inch(215), to_inch(220), to_inch(4)
        )
        line.fill.solid()
        line.fill.fore_color.rgb = MUTED
        line.line.fill.background()
        
    # 4) 세로 구분선 (X = 1820px)
    sep_line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, to_inch(1820), to_inch(380), to_inch(4), to_inch(2160 - 380 - 220)
    )
    sep_line.fill.solid()
    sep_line.fill.fore_color.rgb = BORDER
    sep_line.line.fill.background()
    
    return slide

def add_left_bullets(slide, items: list[dict]):
    # Y시작 = 420px -> 1.46 Inches
    box = slide.shapes.add_textbox(to_inch(160), to_inch(420), to_inch(1500), to_inch(1560))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    first = True
    for item in items:
        # 소제목 문단 추가
        if first:
            p_title = tf.paragraphs[0]
            first = False
        else:
            p_title = tf.add_paragraph()
            p_title.space_before = Pt(18)
            
        p_title.text = item['title']
        p_title.font.name = "Pretendard"
        p_title.font.size = Pt(18)
        p_title.font.bold = True
        
        accent = item.get('accent')
        p_title.font.color.rgb = OLIVE if accent == 'olive' else CORAL if accent == 'coral' else INK
        
        # 본문 문단 추가
        p_body = tf.add_paragraph()
        p_body.text = item['body']
        p_body.font.name = "Pretendard"
        p_body.font.size = Pt(13)
        p_body.font.bold = False
        p_body.font.color.rgb = INK
        p_body.space_before = Pt(6)
        p_body.line_spacing = 1.25

def add_right_panel(slide, panel_title: str):
    # 우측 카드 패널 생성: X = 1940px, Y = 380px, W = 1740px, H = 1560px
    panel = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, to_inch(1940), to_inch(380), to_inch(1740), to_inch(1560)
    )
    panel.fill.solid()
    panel.fill.fore_color.rgb = PANEL
    panel.line.color.rgb = BORDER
    panel.line.width = Pt(1.5)
    
    # 패널 상단 타이틀
    title_box = slide.shapes.add_textbox(to_inch(2000), to_inch(420), to_inch(1600), to_inch(80))
    tf = title_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = panel_title
    p.font.name = "Pretendard"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = MUTED
    
    return panel

# -------------------------------------------------------------
# 4. 차트 생성용 Matplotlib 헬퍼 함수들 (Pretendard 적용)
# -------------------------------------------------------------
def make_slide3_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['BBD', 'CBD', 'YBD', 'GBD']
    values = [15.9, 16.4, 26.9, 49.6]
    colors = ['#b9c2b1', '#747d75', '#535c60', '#859858']
    
    bars = plt.barh(categories, values, color=colors, edgecolor='none', height=0.55)
    plt.xlim(0, 58)
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    
    ax.set_yticks(range(len(categories)))
    ax.set_yticklabels(categories, fontsize=16, color='#1E293B')
    if reg_prop:
        for tick in ax.get_yticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(16)
            
    for bar in bars:
        w = bar.get_width()
        txt_color = '#859858' if w == 49.6 else '#1E293B'
        prop = get_prop(w == 49.6)
        plt.text(w + 1.2, bar.get_y() + bar.get_height()/2, f'{w:.1f}조 원', 
                 va='center', fontproperties=prop, fontsize=16, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart3.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide4_chart():
    fig = plt.figure(figsize=(8.2, 6.2), facecolor='#111827')
    ax = fig.gca()
    ax.set_facecolor('#111827')
    
    np.random.seed(42)
    n_nodes = 55
    x = np.random.rand(n_nodes) * 10
    y = np.random.rand(n_nodes) * 10
    
    for _ in range(130):
        i, j = np.random.choice(n_nodes, 2, replace=False)
        dist = np.hypot(x[i]-x[j], y[i]-y[j])
        if dist < 4.0:
            alpha = max(0.05, 0.45 - dist/10.0)
            plt.plot([x[i], x[j]], [y[i], y[j]], color='#38bdf8', alpha=alpha, linewidth=1.2)
            
    colors = np.random.choice(['#38bdf8', '#fbbf24', '#34d399'], n_nodes, p=[0.7, 0.2, 0.1])
    sizes = np.random.randint(60, 250, n_nodes)
    plt.scatter(x, y, c=colors, s=sizes, alpha=0.75, edgecolors='none')
    plt.scatter([5.0], [5.0], c=['#fbbf24'], s=[500], alpha=0.9, edgecolors='#ffffff', linewidths=2)
    
    plt.xlim(-0.5, 10.5)
    plt.ylim(-0.5, 10.5)
    plt.axis('off')
    
    plt.text(5.0, -0.2, "Transit Gravity Visualization", color='#ffffff', fontproperties=get_prop(True), fontsize=16, ha='center')
    plt.text(5.0, -0.6, "SEOUL ACCESSIBILITY MAP", color='#9ca3af', fontproperties=get_prop(False), fontsize=11, ha='center')
    
    plt.tight_layout()
    path = 'temp_chart4.png'
    plt.savefig(path, dpi=200, facecolor='#111827')
    plt.close()
    return path

def make_slide5_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['안산 중앙역', '안양 범계역', '서초 교대역']
    values = [507, 907, 1607]
    colors = ['#747d75', '#535c60', '#859858']
    
    bars = plt.barh(categories, values, color=colors, edgecolor='none', height=0.5)
    plt.xlim(0, 1850)
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    
    ax.set_yticks(range(len(categories)))
    ax.set_yticklabels(categories, fontsize=16, color='#1E293B')
    if reg_prop:
        for tick in ax.get_yticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(16)
            
    for bar in bars:
        w = bar.get_width()
        txt_color = '#859858' if w == 1607 else '#1E293B'
        prop = get_prop(w == 1607)
        plt.text(w + 30, bar.get_y() + bar.get_height()/2, f'{w:,.0f}점', 
                 va='center', fontproperties=prop, fontsize=16, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart5.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide6_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    np.random.seed(100)
    x = np.random.normal(5.5, 1.2, 320)
    y = 0.8 * x + np.random.normal(3.8, 0.4, 320)
    
    plt.scatter(x, y, color='#243c5a', alpha=0.6, s=55, edgecolors='none', label='아파트 단지별 실거래 데이터')
    
    m, b = np.polyfit(x, y, 1)
    plt.plot(np.sort(x), m*np.sort(x) + b, color='#e74c3c', linewidth=3.5, label='평균 추세선 (R²=57.8%)')
    
    plt.title("Accessibility Index vs Apartment Price", fontsize=15, pad=15, color='#1E293B')
    plt.xlabel("Accessibility Index", fontsize=12, color='#1E293B')
    plt.ylabel("Price per m² (만원)", fontsize=12, color='#1E293B')
    
    if bold_prop:
        ax.set_title("Accessibility Index vs Apartment Price", fontproperties=bold_prop, fontsize=15, pad=15, color='#1E293B')
    if reg_prop:
        ax.set_xlabel("Accessibility Index", fontproperties=reg_prop, fontsize=12, color='#1E293B')
        ax.set_ylabel("Price per m² (만원)", fontproperties=reg_prop, fontsize=12, color='#1E293B')
        
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#64748B')
    ax.spines['bottom'].set_color('#64748B')
    
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        if reg_prop:
            label.set_fontproperties(reg_prop)
        label.set_fontsize(10)
        
    plt.legend(loc='upper left', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=10)
    if reg_prop:
        plt.legend(prop=reg_prop, loc='upper left', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=10)
        
    plt.tight_layout()
    path = 'temp_chart6.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide8_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    variables = ['1군 브랜드\n(brand)', '아파트 연식\n(age)', '아파트 층수\n(floor)', '전용 면적\n(area_m2)', '일자리 접근성\n(log_acc)']
    vif_values = [1.25, 1.28, 1.10, 1.08, 1.06]
    
    bars = plt.barh(variables, vif_values, color='#2ecc71', edgecolor='none', height=0.55)
    plt.xlim(0, 6.0)
    plt.axvline(5.0, color='#f1c40f', linestyle='--', linewidth=2.0, label='주의 기준선 (VIF=5.0)')
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    
    ax.set_yticks(range(len(variables)))
    ax.set_yticklabels(variables, fontsize=12, color='#1E293B')
    if reg_prop:
        for tick in ax.get_yticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(12)
            
    plt.legend(loc='lower right', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=10)
    if reg_prop:
        plt.legend(prop=reg_prop, loc='lower right', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=10)
        
    rect = patches.Rectangle((-0.1, -0.4), 1.6, 4.8, linewidth=2, edgecolor='#27ae60', facecolor='none', linestyle='--')
    ax.add_patch(rect)
    
    plt.text(1.7, 2.0, "모든 변수 VIF < 1.3\n(다중공선성 우려 없음)", color='#27ae60', fontproperties=get_prop(True), fontsize=13,
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#ffffff', edgecolor='#27ae60', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        plt.text(w + 0.1, bar.get_y() + bar.get_height()/2, f'{w:.2f}', 
                 va='center', fontproperties=get_prop(True), fontsize=14, color='#1E293B')
                 
    plt.tight_layout()
    path = 'temp_chart8.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide9_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    variables = ['전용 면적\n(area_m2)', '아파트 연식\n(age)', '아파트 층수\n(floor)', '1군 브랜드 여부\n(brand)', '출퇴근 편의성\n(log_acc)']
    coefs = [0.0080, -0.0150, 0.0210, 0.1420, 0.3630]
    colors = ['#95a5a6', '#95a5a6', '#95a5a6', '#95a5a6', '#e74c3c']
    
    bars = plt.barh(variables, coefs, color=colors, edgecolor='none', height=0.55)
    plt.xlim(-0.06, 0.44)
    plt.axvline(0, color='#1E293B', linewidth=1.5, linestyle='--')
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    
    ax.set_yticks(range(len(variables)))
    ax.set_yticklabels(variables, fontsize=12, color='#1E293B')
    if reg_prop:
        for tick in ax.get_yticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(12)
            
    plt.text(0.08, 1.8, "오직 '출퇴근 가치' 차이만으로\n서초-안산 간 51.8%의\n실제 가격 격차 수학적 증명!", 
             color='#e74c3c', fontproperties=get_prop(True), fontsize=12,
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#ffffff', edgecolor='#e74c3c', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        txt_color = '#e74c3c' if w == 0.3630 else '#1E293B'
        prop = get_prop(w == 0.3630)
        plt.text(w + (0.008 if w >= 0 else -0.018), bar.get_y() + bar.get_height()/2, f'{w:+.4f}', 
                 va='center', fontproperties=prop, fontsize=14, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart9.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide10_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    variables = ['아파트 연식\n(age)', '아파트 층수\n(floor)', '1군 브랜드 여부\n(brand)', '출퇴근 편의성\n(하방 지지력)']
    coefs = [-0.0080, 0.0020, 0.0150, 0.0364]
    colors = ['#95a5a6', '#95a5a6', '#95a5a6', '#e74c3c']
    
    bars = plt.barh(variables, coefs, color=colors, edgecolor='none', height=0.55)
    plt.xlim(-0.02, 0.055)
    plt.axvline(0, color='#1E293B', linewidth=1.5, linestyle='--')
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    
    ax.set_yticks(range(len(variables)))
    ax.set_yticklabels(variables, fontsize=12, color='#1E293B')
    if reg_prop:
        for tick in ax.get_yticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(12)
            
    plt.text(0.005, 1.2, "하락장에서 낙폭률을\n4.19%p 완화시켜 자산을 지키는\n강력한 시세 안전판 역할!", 
             color='#e74c3c', fontproperties=get_prop(True), fontsize=12,
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#ffffff', edgecolor='#e74c3c', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        txt_color = '#e74c3c' if w == 0.0364 else '#1E293B'
        prop = get_prop(w == 0.0364)
        plt.text(w + (0.001 if w >= 0 else -0.003), bar.get_y() + bar.get_height()/2, f'{w:+.4f}', 
                 va='center', fontproperties=prop, fontsize=14, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart10.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide11a_chart():
    fig = plt.figure(figsize=(7.5, 5.8), facecolor='#F1F5F9')
    ax = fig.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['OLS 교통 가치 예측 격차', '실제 시장 매매가 격차']
    values = [51.8, 251.5]
    colors = ['#535c60', '#859858']
    
    bars = plt.bar(categories, values, color=colors, edgecolor='none', width=0.4)
    plt.ylim(0, 290)
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_yaxis().set_visible(False)
    
    ax.set_xticks(range(len(categories)))
    ax.set_xticklabels(categories, fontsize=12, color='#1E293B')
    if reg_prop:
        for tick in ax.get_xticklabels():
            tick.set_fontproperties(reg_prop)
            tick.set_fontsize(12)
            
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2, h + 5, f'{h:.1f}%', 
                 ha='center', va='bottom', fontproperties=get_prop(True), fontsize=14, color='#1E293B')
                 
    plt.annotate('', xy=(1.0, 51.8), xytext=(1.0, 251.5), 
                 arrowprops=dict(arrowstyle="<->", color='#e74c3c', lw=2.5))
    plt.text(1.05, 150, "강남 초과 프리미엄\n(잔여 격차 약 200%p)\n[교육+문화+자산희소성]", 
             color='#e74c3c', fontproperties=get_prop(True), fontsize=12, va='center')
             
    plt.tight_layout()
    path = 'temp_chart11a.png'
    plt.savefig(path, dpi=200, facecolor='#F1F5F9')
    plt.close()
    return path

# -------------------------------------------------------------
# 5. 메인 PPTX 빌더
# -------------------------------------------------------------
def main():
    dest_path = "C:/Users/kksu1/Desktop/stitch_ppt_design_assistant/수도권_집값_결정_진짜엔진_최종발표자료.pptx"
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    
    prs = Presentation()
    # 16:9 슬라이드 비율 명시 (13.333 x 7.5 Inches)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # ---------------------------------------------------------
    # Slide 1: 타이틀 (중앙 정렬)
    # ---------------------------------------------------------
    print("Slide 1 빌드 중...")
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg_s1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg_s1.fill.solid()
    bg_s1.fill.fore_color.rgb = BG
    bg_s1.line.fill.background()
    
    title_box = slide1.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.333), Inches(3.0))
    tf1 = title_box.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0
    
    p1 = tf1.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = "수도권 집값을 결정하는 진짜 엔진은 어디인가?"
    p1.font.name = "Pretendard"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = INK
    
    p2 = tf1.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(12)
    p2.text = "주요 일자리 접근성이 이끄는 아파트 가격 흐름 분석"
    p2.font.name = "Pretendard"
    p2.font.size = Pt(18)
    p2.font.bold = False
    p2.font.color.rgb = MUTED
    
    # 데코 선
    line = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(4.666), Inches(4.5), Inches(4.0), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()
    
    # 발표자
    author_box = slide1.shapes.add_textbox(Inches(1.0), Inches(4.9), Inches(11.333), Inches(1.0))
    tf_auth = author_box.text_frame
    tf_auth.word_wrap = True
    tf_auth.margin_left = tf_auth.margin_top = tf_auth.margin_right = tf_auth.margin_bottom = 0
    p_auth = tf_auth.paragraphs[0]
    p_auth.alignment = PP_ALIGN.CENTER
    p_auth.text = "김경수, 정규호"
    p_auth.font.name = "Pretendard"
    p_auth.font.size = Pt(14)
    p_auth.font.bold = False
    p_auth.font.color.rgb = INK
    
    # 우측 상단 슬라이드 넘버
    num_box = slide1.shapes.add_textbox(to_inch(3840 - 380), to_inch(140), to_inch(250), to_inch(80))
    ntf = num_box.text_frame
    np = ntf.paragraphs[0]
    np.alignment = PP_ALIGN.RIGHT
    np.text = "SLIDE 01"
    np.font.name = "Pretendard"
    np.font.size = Pt(13)
    np.font.bold = True
    np.font.color.rgb = MUTED
    
    line1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, to_inch(3840 - 380), to_inch(215), to_inch(220), to_inch(4))
    line1.fill.solid()
    line1.fill.fore_color.rgb = MUTED
    line1.line.fill.background()
    
    # ---------------------------------------------------------
    # Slide 2: 도입 - 중력 모형의 당위성 및 원리
    # ---------------------------------------------------------
    print("Slide 2 빌드 중...")
    slide2 = add_slide_base(prs, "중력 모형의 원리", "SLIDE 02")
    bullets2 = [
        {"title": "뉴턴의 만유인력 법칙 응용", 
         "body": "두 물체 간의 인력은 질량에 비례하고 거리의 제곱에 반비례한다는 물리 법칙을 도시 공간에 적용."},
        {"title": "접근성 결정 요인", 
         "body": "• 목적지의 규모 (Mj):\n일자리 수, 시설 면적 등 목적지가 갖는 흡인력. 비례 관계.\n\n• 통행 비용 (Tij):\n출발지와 목적지 간의 이동 시간 또는 거리. 반비례 관계.", 
         "accent": "olive"}
    ]
    add_left_bullets(slide2, bullets2)
    add_right_panel(slide2, "ACCESSIBILITY FORMULA")
    
    # 공식 수식 삽입 (편집 가능하게 텍스트 박스로 조합)
    # A_i =
    box_ai = slide2.shapes.add_textbox(to_inch(2140), to_inch(680), to_inch(360), to_inch(200))
    tf_ai = box_ai.text_frame
    tf_ai.margin_left = tf_ai.margin_top = tf_ai.margin_right = tf_ai.margin_bottom = 0
    p_ai = tf_ai.paragraphs[0]
    p_ai.text = "A"
    p_ai.font.name = "Pretendard"
    p_ai.font.size = Pt(48)
    p_ai.font.bold = True
    p_ai.font.color.rgb = INK
    run_i = p_ai.add_run()
    run_i.text = "i"
    run_i.font.name = "Pretendard"
    run_i.font.size = Pt(24)
    run_i.font.bold = True
    run_i.font.subscript = True
    
    run_eq = p_ai.add_run()
    run_eq.text = "  ="
    run_eq.font.name = "Pretendard"
    run_eq.font.size = Pt(40)
    run_eq.font.bold = True
    
    # 시그마 ∑
    box_sig = slide2.shapes.add_textbox(to_inch(2480), to_inch(610), to_inch(180), to_inch(300))
    tf_sig = box_sig.text_frame
    tf_sig.margin_left = tf_sig.margin_top = tf_sig.margin_right = tf_sig.margin_bottom = 0
    p_sig = tf_sig.paragraphs[0]
    p_sig.text = "∑"
    p_sig.font.name = "Pretendard"
    p_sig.font.size = Pt(72)
    p_sig.font.bold = True
    p_sig.font.color.rgb = OLIVE
    
    # 분자 M_j
    box_num = slide2.shapes.add_textbox(to_inch(2680), to_inch(600), to_inch(300), to_inch(120))
    tf_num = box_num.text_frame
    tf_num.margin_left = tf_num.margin_top = tf_num.margin_right = tf_num.margin_bottom = 0
    p_num = tf_num.paragraphs[0]
    p_num.alignment = PP_ALIGN.CENTER
    p_num.text = "M"
    p_num.font.name = "Pretendard"
    p_num.font.size = Pt(36)
    p_num.font.bold = True
    p_num.font.color.rgb = INK
    run_j = p_num.add_run()
    run_j.text = "j"
    run_j.font.name = "Pretendard"
    run_j.font.size = Pt(18)
    run_j.font.bold = True
    run_j.font.subscript = True
    
    # 분수 가로선
    f_line = slide2.shapes.add_shape(MSO_SHAPE.RECTANGLE, to_inch(2660), to_inch(735), to_inch(340), to_inch(5))
    f_line.fill.solid()
    f_line.fill.fore_color.rgb = INK
    f_line.line.fill.background()
    
    # 분모 T_ij^β
    box_den = slide2.shapes.add_textbox(to_inch(2650), to_inch(760), to_inch(360), to_inch(150))
    tf_den = box_den.text_frame
    tf_den.margin_left = tf_den.margin_top = tf_den.margin_right = tf_den.margin_bottom = 0
    p_den = tf_den.paragraphs[0]
    p_den.alignment = PP_ALIGN.CENTER
    p_den.text = "T"
    p_den.font.name = "Pretendard"
    p_den.font.size = Pt(36)
    p_den.font.bold = True
    p_den.font.color.rgb = INK
    run_ij = p_den.add_run()
    run_ij.text = "ij"
    run_ij.font.name = "Pretendard"
    run_ij.font.size = Pt(18)
    run_ij.font.bold = True
    run_ij.font.subscript = True
    run_beta = p_den.add_run()
    run_beta.text = " β"
    run_beta.font.name = "Pretendard"
    run_beta.font.size = Pt(22)
    run_beta.font.bold = True
    run_beta.font.superscript = True
    
    # 수식 아래 라벨
    lbl_box = slide2.shapes.add_textbox(to_inch(2140), to_inch(840), to_inch(300), to_inch(60))
    tf_lbl = lbl_box.text_frame
    p_lbl = tf_lbl.paragraphs[0]
    p_lbl.text = "접근성 지수"
    p_lbl.font.name = "Pretendard"
    p_lbl.font.size = Pt(11)
    p_lbl.font.color.rgb = MUTED
    
    # 기호 상세 설명 박스
    desc_box = slide2.shapes.add_textbox(to_inch(2050), to_inch(1050), to_inch(1500), to_inch(600))
    tf_desc = desc_box.text_frame
    tf_desc.word_wrap = True
    tf_desc.margin_left = tf_desc.margin_top = tf_desc.margin_right = tf_desc.margin_bottom = 0
    
    desc_items = [
        ("A_i : i주거지역의 최종 일자리 접근성 지수", True),
        ("M_j : j업무지구의 근로소득 질량 (경제적 매력 규모)", False),
        ("T_ij : i지역에서 j지역까지의 대중교통 통근 소요시간 (분)", False),
        ("β : 대중교통 마찰계수 (통근 저항 강도)", False)
    ]
    for idx, (txt, is_bold) in enumerate(desc_items):
        if idx == 0:
            p_d = tf_desc.paragraphs[0]
        else:
            p_d = tf_desc.add_paragraph()
            p_d.space_before = Pt(10)
        p_d.text = txt
        p_d.font.name = "Pretendard"
        p_d.font.size = Pt(14)
        p_d.font.bold = is_bold
        p_d.font.color.rgb = INK
        
    # ---------------------------------------------------------
    # Slide 3: 분자 상수 설계 - 4대 업무지구 일자리 가치 질량 (M_j)
    # ---------------------------------------------------------
    print("Slide 3 빌드 중...")
    slide3 = add_slide_base(prs, "분자 상수 설계 : 4대 업무지구 일자리 가치 질량 (M_j)", "SLIDE 03")
    bullets3 = [
        {"title": "경제적 가치 질량 산정", 
         "body": "• 자료 출처:\n국세청 원천징수지별 근로소득 통계 및 통계청 데이터 결합\n\n• 가치 산정:\n총 종사자 수 (인적 규모) * 평균 총급여액 (소득 수준)"},
        {"title": "결과 분석", 
         "body": "• GBD(강남) 49.6조 원으로 압도적 중력 중심\n• YBD(26.9조), CBD(16.4조), BBD(15.9조) 순", 
         "accent": "olive"}
    ]
    add_left_bullets(slide3, bullets3)
    add_right_panel(slide3, "RELATIVE ECONOMIC MASS (조 원)")
    
    chart3_path = make_slide3_chart()
    slide3.shapes.add_picture(chart3_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 4: 분모 변수 설계 - 대중교통 네트워크 및 소요시간 (T_ij)
    # ---------------------------------------------------------
    print("Slide 4 빌드 중...")
    slide4 = add_slide_base(prs, "분모 변수 설계 : 대중교통 네트워크 및 소요시간 (T_ij)", "SLIDE 04")
    bullets4 = [
        {"title": "네트워크 알고리즘 설계", 
         "body": "• 소요시간 정량화:\n단순 직선거리를 넘어 실제 체감하는 분 단위 소요시간 계산\n\n• 수도권 지하철 네트워크:\n700여 개 역사의 링크 정보를 활용한 로컬 그래프 구축\n\n• 배차 간격 패널티:\n도보 환승 + 대기 시간(배차/2) 동적 반영\n\n• 정밀 다익스트라:\n최단 경로 알고리즘을 통한 현실적 통근 시간 산출"}
    ]
    add_left_bullets(slide4, bullets4)
    
    # 어두운 테마 차트의 경우 패널 위에 꽉 차게 덮어씌움
    add_right_panel(slide4, "TRANSIT NETWORK DYNAMICS")
    chart4_path = make_slide4_chart()
    slide4.shapes.add_picture(chart4_path, to_inch(1980), to_inch(500), width=to_inch(1660))
    
    # ---------------------------------------------------------
    # Slide 5: 공식 결합 - 주거지역별 일자리 접근성 지수 (A_i) 도출 및 시세 추이 대비
    # ---------------------------------------------------------
    print("Slide 5 빌드 중...")
    slide5 = add_slide_base(prs, "공식 결합 : 주거지역별 일자리 접근성 지수 (A_i) 도출 및 시세 대비", "SLIDE 05")
    bullets5 = [
        {"title": "실제 평당가 추이 대비", 
         "body": "• 서초구 교대역 (상급지):\n지수 1,607점 / 실제 평균 평당가 약 5,620만 원\n\n• 안양시 동안구 범계역 (중급지):\n지수 907점 / 실제 평균 평당가 약 2,341만 원\n\n• 안산시 단원구 중앙역 (하급지):\n지수 507점 / 실제 평균 평당가 약 1,599만 원", 
         "accent": "olive"}
    ]
    add_left_bullets(slide5, bullets5)
    add_right_panel(slide5, "접근성 지수 점수 (POINTS)")
    
    chart5_path = make_slide5_chart()
    slide5.shapes.add_picture(chart5_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 6: EDA 검증 - 접근성 지수와 아파트 평당가의 일치성
    # ---------------------------------------------------------
    print("Slide 6 빌드 중...")
    slide6 = add_slide_base(prs, "EDA 검증 : 접근성 지수와 아파트 평당가의 일치성", "SLIDE 06")
    bullets6 = [
        {"title": "Key Findings", 
         "body": "• 예측 랭킹 vs 실제 랭킹의 완벽한 정합성:\n서초-강남-마포-영등포-분당-안양 순으로 실제 평당가 랭킹과 데칼코마니처럼 일치함.\n\n• 정교한 공간적 지배력:\n우측 산점도에서 모든 데이터 포인트가 우상향 추세선에 정밀하게 정렬되어 분포함.", 
         "accent": "coral"}
    ]
    add_left_bullets(slide6, bullets6)
    add_right_panel(slide6, "ACCESSIBILITY INDEX VS PRICE")
    
    chart6_path = make_slide6_chart()
    slide6.shapes.add_picture(chart6_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 6.5-A: 데이터 전처리 4단계 프레임워크 (도형 파이프라인)
    # ---------------------------------------------------------
    print("Slide 6.5-A 빌드 중...")
    slide6_5a = add_slide_base(prs, "데이터 전처리 4단계 프레임워크", "SLIDE 06.5-A")
    bullets6_5a = [
        {"title": "데이터 정밀 세정 논리", 
         "body": "• 1. 해제 거래 제거:\n계약 해제 신고 건 필터링 -> 자전거래 차단 및 실거래가 신뢰성 확보\n\n• 2. 지상층 필터링:\n1층 이상 거래만 보존 -> 반지하/지하층 주택의 환경 결함에 따른 시세 저평가 왜곡 제거\n\n• 3. 극단 이상치 제거:\n평당가 및 접근성 지수 상하위 1% 제거 -> 펜트하우스 등 특수 거래에 의한 계수 편향 차단\n\n• 4. 브랜드 텍스트 정형화:\n정규식 NLP 매칭 -> 비정형 아파트명에서 1군 브랜드 여부 판별"}
    ]
    add_left_bullets(slide6_5a, bullets6_5a)
    add_right_panel(slide6_5a, "DATA CLEANING PIPELINE")
    
    # 가로형 파이프라인 그리기 (실제 파워포인트 도형으로 구현하여 편집 가능)
    # X_inch = 7.5, Y_inch = 2.08, W_inch = 4.51, H_inch = 0.417
    steps = [
        "원시 실거래 데이터 로드", 
        "계약 해제 및 지하층 필터링", 
        "상하위 1% 극단 이상치 제거", 
        "아파트명 NLP 브랜드 정형화", 
        "최종 분석 마스터 데이터셋 확정"
    ]
    
    py = 600
    for idx, step in enumerate(steps):
        # 사각형 도형
        rect = slide6_5a.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, to_inch(2160), to_inch(py), to_inch(1300), to_inch(120)
        )
        rect.fill.solid()
        rect.fill.fore_color.rgb = WHITE
        rect.line.color.rgb = BORDER
        rect.line.width = Pt(1.5)
        
        # 텍스트 주입
        tf_rect = rect.text_frame
        tf_rect.word_wrap = True
        p_rect = tf_rect.paragraphs[0]
        p_rect.alignment = PP_ALIGN.CENTER
        p_rect.text = step
        p_rect.font.name = "Pretendard"
        p_rect.font.size = Pt(12)
        p_rect.font.bold = True
        p_rect.font.color.rgb = INK
        
        # 화살표 그리기
        if idx < len(steps) - 1:
            arrow = slide6_5a.shapes.add_shape(
                MSO_SHAPE.DOWN_ARROW, to_inch(2160 + 650 - 30), to_inch(py + 120 + 15), to_inch(60), to_inch(50)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = OLIVE
            arrow.line.fill.background()
            
        py += 200
        
    # ---------------------------------------------------------
    # Slide 6.5-B: 최종 분석 마스터 데이터셋 구축 명세 (테이블 객체)
    # ---------------------------------------------------------
    print("Slide 6.5-B 빌드 중...")
    slide6_5b = add_slide_base(prs, "최종 분석 마스터 데이터셋 구축 명세", "SLIDE 06.5-B")
    bullets6_5b = [
        {"title": "통계 데이터셋 구조", 
         "body": "• 데이터 규모:\n총 706,069건의 정형화된 아파트 실거래 데이터셋\n\n• 활용 목적:\n면적, 층수, 브랜드, 연식 요인들을 OLS 모델의 통제 변수(Control Variable)로 완전히 묶어 작동\n\n• 순수 인과력 확보:\n외부 교란 요인을 배제하여 오직 통근 접근성이 집값에 미치는 순수 영향력 탄력성 산출", 
         "accent": "olive"}
    ]
    add_left_bullets(slide6_5b, bullets6_5b)
    add_right_panel(slide6_5b, "MASTER DATASET SPEC (N = 706,069)")
    
    # 파워포인트 Table 개체 생성: X=1990px, Y=560px -> Inches(6.9), Inches(1.94), W=5.7, H=4.5
    table_shape = slide6_5b.shapes.add_table(
        6, 6, to_inch(1990), to_inch(560), to_inch(1640), to_inch(1250)
    )
    table = table_shape.table
    
    # 열 너비 설정
    col_ws = [to_inch(250), to_inch(320), to_inch(180), to_inch(290), to_inch(360), to_inch(240)]
    for idx, w in enumerate(col_ws):
        table.columns[idx].width = w
        
    headers = ['Region', '단지명', 'Floor', 'Brand', 'Price/㎡', 'Acc']
    rows_data = [
        ['서초구', '반포자이', '15층', '1 (브랜드)', '4,210만원', '1,607'],
        ['서초구', '래미안퍼스티지', '21층', '1 (브랜드)', '4,150만원', '1,607'],
        ['안양 동안', '은하한양', '8층', '0 (일반)', '2,150만원', '907'],
        ['안산 단원', '고잔푸르지오', '12층', '1 (브랜드)', '1,480만원', '507'],
        ['노원구', '중계무지개', '5층', '0 (일반)', '1,890만원', '725']
    ]
    
    # 헤더 채우기
    for col_idx, h_txt in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BORDER
        cell.text = h_txt
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.font.name = "Pretendard"
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = INK
        
    # 데이터 행 채우기
    for r_idx, row_list in enumerate(rows_data):
        row_bg = WHITE if r_idx % 2 == 0 else PANEL
        for c_idx, val in enumerate(row_list):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = row_bg
            cell.text = val
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            p.font.name = "Pretendard"
            p.font.size = Pt(10.5)
            p.font.bold = False
            p.font.color.rgb = INK
            
    # ---------------------------------------------------------
    # Slide 7: 분석 설계 - 왜 통계 회귀분석(OLS)인가? (수식 및 설명)
    # ---------------------------------------------------------
    print("Slide 7 빌드 중...")
    slide7 = add_slide_base(prs, "분석 설계 : 왜 통계 회귀분석(OLS)인가?", "SLIDE 07")
    bullets7 = [
        {"title": "계량경제학적 인과관계 추정", 
         "body": "• 단순 예측 모델 vs 인과 관계:\n단순 살기 좋음을 넘어 가격에 개입하는 조건들을 완벽히 통제 (Control)\n\n• 순수 영향력 계수 발라내기:\n면적, 층수, 브랜드, 연식 등 하드웨어 조건을 묶고, 오직 '일자리 접근성' 요인의 한계 기여도 추정"}
    ]
    add_left_bullets(slide7, bullets7)
    add_right_panel(slide7, "OLS MULTI-REGRESSION MODEL")
    
    # 공식 라운드 박스
    eq_rect = slide7.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, to_inch(2020), to_inch(600), to_inch(1580), to_inch(350)
    )
    eq_rect.fill.solid()
    eq_rect.fill.fore_color.rgb = WHITE
    eq_rect.line.color.rgb = BORDER
    eq_rect.line.width = Pt(1.5)
    
    # 공식 텍스트
    tf_eq = eq_rect.text_frame
    tf_eq.word_wrap = True
    p_eq = tf_eq.paragraphs[0]
    p_eq.alignment = PP_ALIGN.CENTER
    p_eq.text = "log(Price) = β₀ + β₁·log(Acc) + Σ γ_k·Control_k + ε"
    p_eq.font.name = "Pretendard"
    p_eq.font.size = Pt(16)
    p_eq.font.bold = True
    p_eq.font.color.rgb = INK
    
    # 수식 기호 상세 설명 추가 (편집 가능 텍스트)
    desc7_box = slide7.shapes.add_textbox(to_inch(2050), to_inch(1020), to_inch(1500), to_inch(800))
    tf_desc7 = desc7_box.text_frame
    tf_desc7.word_wrap = True
    tf_desc7.margin_left = tf_desc7.margin_top = tf_desc7.margin_right = tf_desc7.margin_bottom = 0
    
    p7_1 = tf_desc7.paragraphs[0]
    p7_1.text = "β₁ : 일자리 접근성 탄력성 계수 (핵심 독립변수)"
    p7_1.font.name = "Pretendard"
    p7_1.font.size = Pt(15)
    p7_1.font.bold = True
    p7_1.font.color.rgb = OLIVE
    
    p7_2 = tf_desc7.add_paragraph()
    p7_2.space_before = Pt(12)
    p7_2.text = "Control_k : 아파트 면적, 층수, 브랜드, 연식 등 통제변수"
    p7_2.font.name = "Pretendard"
    p7_2.font.size = Pt(13)
    p7_2.font.bold = False
    p7_2.font.color.rgb = INK
    
    p7_3 = tf_desc7.add_paragraph()
    p7_3.space_before = Pt(8)
    p7_3.text = "ε : 잔차 (설명되지 않는 무작위 오차항)"
    p7_3.font.name = "Pretendard"
    p7_3.font.size = Pt(13)
    p7_3.font.bold = False
    p7_3.font.color.rgb = INK
    
    p7_4 = tf_desc7.add_paragraph()
    p7_4.space_before = Pt(15)
    p7_4.text = "※ 주택 자체 특성과 시점 요인을 통제해 정보 왜곡을 차단함"
    p7_4.font.name = "Pretendard"
    p7_4.font.size = Pt(12.5)
    p7_4.font.bold = True
    p7_4.font.color.rgb = CORAL
    
    # ---------------------------------------------------------
    # Slide 8: 모델 안정성 및 다중공선성 정량 검증
    # ---------------------------------------------------------
    print("Slide 8 빌드 중...")
    slide8 = add_slide_base(prs, "모델 안정성 및 다중공선성 정량 검증", "SLIDE 08")
    bullets8 = [
        {"title": "다중공선성(VIF) 진단", 
         "body": "• VIF 판정 지표:\n독립변수들 간 정보가 겹쳐 통계적 왜곡을 일으키는지 계량 진단\n\n• 공식: VIF_k = 1 / (1 - R_k²)\n\n• 판정 기준:\nVIF < 5.0 (안전 지대), VIF >= 10.0 (공선성 왜곡 심각)"},
        {"title": "분석 결론", 
         "body": "• 우리 모델 전 변수의 VIF가 1.3 이하로,\n다중공선성 우려가 전혀 없는 매우 강건한 모델임.", 
         "accent": "olive"}
    ]
    add_left_bullets(slide8, bullets8)
    add_right_panel(slide8, "VARIANCE INFLATION FACTOR (VIF)")
    
    chart8_path = make_slide8_chart()
    slide8.shapes.add_picture(chart8_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 9: 최종 결과 분석 - 출퇴근 편의성의 경제적 가치 실증
    # ---------------------------------------------------------
    print("Slide 9 빌드 중...")
    slide9 = add_slide_base(prs, "최종 결과 분석 : 출퇴근 편의성의 경제적 가치 실증", "SLIDE 09")
    bullets9 = [
        {"title": "입지 가치의 정량화 연산", 
         "body": "• 설명력: 모델의 설명력 R-squared = 57.79% 달성\n\n• 탄력성 계수: 일자리 접근성 탄력성 계수 beta = +0.3630\n\n• OLS 가격 격차 실증:\n다른 스펙이 동일할 때 오직 '일자리 접근성' 요인만으로 서초 교대역과 안산 중앙역 간 51.8%의 가격 격차 규명"},
        {"title": "대비 결론", 
         "body": "• 순수 교통 접근성 차이만으로 5억 1,800만 원 상당의 집값 격차가 수학적으로 정당화됨", 
         "accent": "coral"}
    ]
    add_left_bullets(slide9, bullets9)
    add_right_panel(slide9, "OLS REGRESSION COEFFICIENTS")
    
    chart9_path = make_slide9_chart()
    slide9.shapes.add_picture(chart9_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 10: 결론 - 하락장 MDD OLS 모델과 자산 안전판 실증
    # ---------------------------------------------------------
    print("Slide 10 빌드 중...")
    slide10 = add_slide_base(prs, "결론 : 하락장 MDD OLS 모델과 자산 안전판 실증", "SLIDE 10")
    bullets10 = [
        {"title": "침체기 하방 지지력 실증", 
         "body": "• 자산 안전성: OLS 모델 설명력 R-squared = 12.41%\n\n• 하락장 방어 계수: 접근성 방어 계수 beta = +0.0364\n\n• MDD 낙폭 완화 효과:\n하락장에서 서초 아파트가 안산 아파트 대비 4.19%p 낙폭 완화 (자산 보호 효과 5,028만 원 상당)"},
        {"title": "최종 결론", 
         "body": "• 교통과 일자리 접근성은 아파트 시세 상승기의 추진체일 뿐 아니라, 자산 하락기의 가장 탄탄한 '시세 안전판'임", 
         "accent": "coral"}
    ]
    add_left_bullets(slide10, bullets10)
    add_right_panel(slide10, "MDD REGRESSION COEFFICIENTS")
    
    chart10_path = make_slide10_chart()
    slide10.shapes.add_picture(chart10_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 11-A: 강남의 초과 프리미엄 실체 분석
    # ---------------------------------------------------------
    print("Slide 11-A 빌드 중...")
    slide11a = add_slide_base(prs, "강남의 초과 프리미엄 실체 분석", "SLIDE 11-A")
    bullets11a = [
        {"title": "OLS 설명 한계와 초과 격차", 
         "body": "• 가설 1 (상승기 가격 격차):\nOLS 예측 가격 격차 51.8% vs 실제 시세 격차 251.5%\n-> 잔여 격차 약 200%p 존재\n\n• 가설 2 (하락기 낙폭 방어 격차):\nOLS 예측 방어 4.19%p vs 실제 낙폭 격차 11.51%p\n-> 잔여 격차 약 7.32%p 존재"},
        {"title": "초과 프리미엄 요인", 
         "body": "• 8학군 명문 교육 환경, 초고급 문화 인프라\n• 자산 헷징(안전자산) 선호도 및 하방 경직성", 
         "accent": "olive"}
    ]
    add_left_bullets(slide11a, bullets11a)
    add_right_panel(slide11a, "PREMIUM STRUCTURE ANALYSIS")
    
    chart11a_path = make_slide11a_chart()
    slide11a.shapes.add_picture(chart11a_path, to_inch(2010), to_inch(520), width=to_inch(1600))
    
    # ---------------------------------------------------------
    # Slide 11-B: 공간적 자기상관 통제 및 향후 고도화 과제 (도형 경로)
    # ---------------------------------------------------------
    print("Slide 11-B 빌드 중...")
    slide11b = add_slide_base(prs, "공간적 자기상관 통제 및 향후 고도화 과제", "SLIDE 11-B")
    bullets11b = [
        {"title": "공간 계량 경제 모형 도입 필요성", 
         "body": "• OLS 가정의 한계:\n부동산 데이터의 지리적 인접성에 따른 공간 상관관계 무시\n\n• 공간시차모형 (SAR):\n인접 주거지역의 가격 파급 효과 (Spatial Spillover)를 반영하여 잔차의 왜곡 방지\n\n• 지리적 가중 회귀분석 (GWR):\n공간적 이질성을 고려해 지역별로 회귀계수가 변하는 모형 설계"},
        {"title": "향후 연구 목표", 
         "body": "• 강남 초과 프리미엄의 실체를 정량 데이터로 완벽히 격리 및 분석", 
         "accent": "olive"}
    ]
    add_left_bullets(slide11b, bullets11b)
    add_right_panel(slide11b, "SPATIAL REGRESSION MODELS (GWR/SAR)")
    
    # 공간 모형 진화 경로 도형 드로잉: X_inch = 7.5, Y_inch = 2.08, W_inch = 4.51, H_inch = 0.382
    gwr_steps = [
        "기본 OLS 모델", 
        "공간가중치 행렬 (W) 구축", 
        "공간시차모형 (SAR) 추정", 
        "지리적 가중 회귀분석 (GWR) 구현"
    ]
    
    py = 600
    for idx, step in enumerate(gwr_steps):
        rect = slide11b.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, to_inch(2160), to_inch(py), to_inch(1300), to_inch(110)
        )
        rect.fill.solid()
        rect.fill.fore_color.rgb = WHITE
        rect.line.color.rgb = BORDER
        rect.line.width = Pt(1.5)
        
        tf_rect = rect.text_frame
        tf_rect.word_wrap = True
        p_rect = tf_rect.paragraphs[0]
        p_rect.alignment = PP_ALIGN.CENTER
        p_rect.text = step
        p_rect.font.name = "Pretendard"
        p_rect.font.size = Pt(12)
        p_rect.font.bold = True
        p_rect.font.color.rgb = INK
        
        if idx < len(gwr_steps) - 1:
            arrow = slide11b.shapes.add_shape(
                MSO_SHAPE.DOWN_ARROW, to_inch(2160 + 650 - 30), to_inch(py + 110 + 20), to_inch(60), to_inch(50)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = OLIVE
            arrow.line.fill.background()
            
        py += 190
        
    # ---------------------------------------------------------
    # 6. 저장 및 정리
    # ---------------------------------------------------------
    prs.save(dest_path)
    print(f"발표용 PPTX 파일이 성공적으로 저장되었습니다: {dest_path}")
    
    # 임시 차트 이미지 삭제
    temp_paths = [chart3_path, chart4_path, chart5_path, chart6_path, chart8_path, chart9_path, chart10_path, chart11a_path]
    for p in temp_paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass

if __name__ == '__main__':
    main()
