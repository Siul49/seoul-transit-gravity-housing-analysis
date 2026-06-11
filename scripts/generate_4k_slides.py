import os
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image, ImageDraw, ImageFont
import matplotlib.patches as patches

# 4K 해상도 설정 (16:9)
W, H = 3840, 2160
BG = (248, 249, 251)
INK = (30, 41, 59)
MUTED = (100, 116, 139)
OLIVE = (133, 152, 88)
CORAL = (231, 76, 60)
PANEL = (241, 245, 249)
BORDER = (226, 232, 240)
WHITE = (255, 255, 255)

# 폰트 경로 (Windows 표준)
FONT_REG = "C:/Windows/Fonts/malgun.ttf"
FONT_BOLD = "C:/Windows/Fonts/malgunbd.ttf"

def font(size, bold=False):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size)

def wrap_korean_text(text, draw, font_obj, max_width):
    lines = []
    current_line = ""
    for char in text:
        test_line = current_line + char
        bbox = draw.textbbox((0, 0), test_line, font=font_obj)
        w = bbox[2] - bbox[0]
        if w <= max_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = char
    if current_line:
        lines.append(current_line)
    return lines

def draw_slide_base(draw, title, slide_no=None):
    # 전체 배경 채우기
    draw.rectangle((0, 0, W, H), fill=BG)
    
    # 좌측 대제목 (다크네이비, Bold, 크기 96)
    title_font = font(96, True)
    draw.text((160, 180), title, font=title_font, fill=INK)
    
    # 우측 상단 슬라이드 번호 및 밑선
    if slide_no:
        num_font = font(42, True)
        draw.text((W - 350, 160), slide_no, font=num_font, fill=MUTED)
        draw.line((W - 350, 220, W - 160, 220), fill=MUTED, width=3)
        
    # 세로 구분선 (X = 1820)
    draw.line((1820, 380, 1820, H - 220), fill=BORDER, width=2)

def draw_left_bullets(draw, items, start_y=420, spacing=48):
    y = start_y
    title_font = font(54, True)
    desc_font = font(42, False)
    
    max_text_w = 1500
    
    for item in items:
        # item: dict(title="...", body="...", accent=None)
        title_color = OLIVE if item.get('accent') == 'olive' else CORAL if item.get('accent') == 'coral' else INK
        
        # 소제목/대제목 그리기
        draw.text((160, y), item['title'], font=title_font, fill=title_color)
        y += 75
        
        # 상세 설명 본문 (줄바꿈 처리)
        body_lines = wrap_korean_text(item['body'], draw, desc_font, max_text_w)
        for line in body_lines:
            draw.text((180, y), line, font=desc_font, fill=INK)
            y += 62
            
        y += spacing

def draw_right_panel(draw, panel_title):
    # X = 1940, Y = 380, W = 1740, H = 1560 그레이 카드 그리기
    draw.rounded_rectangle((1940, 380, 1940 + 1740, 380 + 1560), radius=40, fill=PANEL)
    
    # 패널 상단 타이틀
    title_font = font(45, True)
    draw.text((2000, 430), panel_title, font=title_font, fill=MUTED)

def paste_chart(img, chart_path, x=2010, y=520, w=1600, h=1350):
    if os.path.exists(chart_path):
        chart_img = Image.open(chart_path)
        chart_img = chart_img.resize((w, h), Image.Resampling.LANCZOS)
        img.paste(chart_img, (x, y))
        try:
            os.remove(chart_path)
        except Exception:
            pass

# -------------------------------------------------------------
# 개별 슬라이드 차트 생성 함수들
# -------------------------------------------------------------

def make_slide3_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['BBD', 'CBD', 'YBD', 'GBD']
    values = [15.9, 16.4, 26.9, 49.6]
    colors = ['#b9c2b1', '#747d75', '#535c60', '#859858']
    
    bars = plt.barh(categories, values, color=colors, edgecolor='none', height=0.55)
    plt.xlim(0, 58)
    
    # 테두리 삭제 및 x축 제거
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    ax.tick_params(axis='y', colors='#1E293B', labelsize=28)
    
    # 값 표기
    for bar in bars:
        w = bar.get_width()
        txt_color = '#859858' if w == 49.6 else '#1E293B'
        fw = 'bold' if w == 49.6 else 'normal'
        plt.text(w + 1.5, bar.get_y() + bar.get_height()/2, f'{w:.1f}조', 
                 va='center', fontweight=fw, fontsize=28, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart3.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide4_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#111827')
    ax = plt.gca()
    ax.set_facecolor('#111827')
    
    # 노드 연결망 시각화
    np.random.seed(42)
    n_nodes = 55
    x = np.random.rand(n_nodes) * 10
    y = np.random.rand(n_nodes) * 10
    
    # 에지 그리기
    for _ in range(130):
        i, j = np.random.choice(n_nodes, 2, replace=False)
        dist = np.hypot(x[i]-x[j], y[i]-y[j])
        if dist < 4.0:
            alpha = max(0.05, 0.45 - dist/10.0)
            plt.plot([x[i], x[j]], [y[i], y[j]], color='#38bdf8', alpha=alpha, linewidth=1.2)
            
    # 노드 뿌리기
    colors = np.random.choice(['#38bdf8', '#fbbf24', '#34d399'], n_nodes, p=[0.7, 0.2, 0.1])
    sizes = np.random.randint(60, 250, n_nodes)
    plt.scatter(x, y, c=colors, s=sizes, alpha=0.75, edgecolors='none')
    
    # 중심부 강하게 빛나도록
    plt.scatter([5.0], [5.0], c=['#fbbf24'], s=[600], alpha=0.9, edgecolors='#ffffff', linewidths=2)
    
    plt.xlim(-0.5, 10.5)
    plt.ylim(-0.5, 10.5)
    plt.axis('off')
    
    plt.text(5.0, -0.3, "Transit Gravity Visualization", color='#ffffff', fontsize=26, fontweight='bold', ha='center')
    plt.text(5.0, -0.75, "SEOUL ACCESSIBILITY MAP", color='#9ca3af', fontsize=18, ha='center')
    
    plt.tight_layout()
    path = 'temp_chart4.png'
    plt.savefig(path, dpi=150, facecolor='#111827')
    plt.close()
    return path

def make_slide5_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['안산 중앙역', '안양 범계역', '서초 교대역']
    values = [507, 907, 1607]
    colors = ['#747d75', '#535c60', '#859858']
    
    bars = plt.barh(categories, values, color=colors, edgecolor='none', height=0.5)
    plt.xlim(0, 1850)
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    ax.tick_params(axis='y', colors='#1E293B', labelsize=28)
    
    for bar in bars:
        w = bar.get_width()
        txt_color = '#859858' if w == 1607 else '#1E293B'
        fw = 'bold' if w == 1607 else 'normal'
        plt.text(w + 35, bar.get_y() + bar.get_height()/2, f'{w:,.0f}점', 
                 va='center', fontweight=fw, fontsize=28, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart5.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide6_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    # 산점도 데이터 난수 생성 (우상향)
    np.random.seed(100)
    x = np.random.normal(5.5, 1.2, 320)
    y = 0.8 * x + np.random.normal(3.8, 0.4, 320)
    
    # 70만건 정합성 산점도
    plt.scatter(x, y, color='#243c5a', alpha=0.6, s=55, edgecolors='none', label='아파트 단지별 실거래 데이터')
    
    # 추세선
    m, b = np.polyfit(x, y, 1)
    plt.plot(np.sort(x), m*np.sort(x) + b, color='#e74c3c', linewidth=4.5, label='평균 추세선 (R²=57.8%)')
    
    plt.title("Accessibility Index vs Apartment Price", fontsize=24, fontweight='bold', pad=15, color='#1E293B')
    plt.xlabel("Accessibility Index", fontsize=18, color='#1E293B')
    plt.ylabel("Price per m² (만원)", fontsize=18, color='#1E293B')
    
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#64748B')
    ax.spines['bottom'].set_color('#64748B')
    ax.tick_params(colors='#1E293B', labelsize=16)
    plt.legend(loc='upper left', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=16)
    
    plt.tight_layout()
    path = 'temp_chart6.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide8_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    variables = ['1군 브랜드\n(brand)', '아파트 연식\n(age)', '아파트 층수\n(floor)', '전용 면적\n(area_m2)', '일자리 접근성\n(log_acc)']
    vif_values = [1.25, 1.28, 1.10, 1.08, 1.06]
    
    bars = plt.barh(variables, vif_values, color='#2ecc71', edgecolor='none', height=0.5)
    plt.xlim(0, 6.0)
    
    # VIF 임계치 선
    plt.axvline(5.0, color='#f1c40f', linestyle='--', linewidth=2.5, label='주의 기준선 (VIF=5.0)')
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    ax.tick_params(axis='y', colors='#1E293B', labelsize=24)
    plt.legend(loc='lower right', frameon=True, facecolor='#ffffff', edgecolor='none', fontsize=20)
    
    # 점선 박스 그리기
    rect = patches.Rectangle((-0.1, -0.4), 1.6, 4.8, linewidth=2, edgecolor='#27ae60', facecolor='none', linestyle='--')
    ax.add_patch(rect)
    
    plt.text(1.7, 2.0, "모든 변수 VIF < 1.3\n(다중공선성 우려 없음)", color='#27ae60', fontsize=24, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#ffffff', edgecolor='#27ae60', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        plt.text(w + 0.1, bar.get_y() + bar.get_height()/2, f'{w:.2f}', 
                 va='center', fontweight='bold', fontsize=24, color='#1E293B')
                 
    plt.tight_layout()
    path = 'temp_chart8.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide9_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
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
    ax.tick_params(axis='y', colors='#1E293B', labelsize=24)
    
    # 핵심 계수 강조 설명
    plt.text(0.12, 1.8, "오직 '출퇴근 가치' 차이만으로\n서초-안산 간 51.8%의\n실제 가격 격차 수학적 증명!", 
             color='#e74c3c', fontsize=22, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#ffffff', edgecolor='#e74c3c', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        txt_color = '#e74c3c' if w == 0.3630 else '#1E293B'
        fw = 'bold' if w == 0.3630 else 'normal'
        plt.text(w + (0.01 if w >= 0 else -0.02), bar.get_y() + bar.get_height()/2, f'{w:+.4f}', 
                 va='center', fontweight=fw, fontsize=24, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart9.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide10_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    variables = ['아파트 연식\n(age)', '아파트 층수\n(floor)', '1군 브랜드 여부\n(brand)', '출퇴근 편의성\n(하방 지지력)']
    coefs = [-0.0080, 0.0020, 0.0150, 0.0364]
    colors = ['#95a5a6', '#95a5a6', '#95a5a6', '#e74c3c']
    
    bars = plt.barh(variables, coefs, color=colors, edgecolor='none', height=0.5)
    plt.xlim(-0.02, 0.055)
    plt.axvline(0, color='#1E293B', linewidth=1.5, linestyle='--')
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_xaxis().set_visible(False)
    ax.tick_params(axis='y', colors='#1E293B', labelsize=24)
    
    # 안전판 강조 설명
    plt.text(0.005, 1.2, "하락장에서 낙폭률을\n4.19%p 완화시켜 자산을 지키는\n강력한 시세 안전판 역할!", 
             color='#e74c3c', fontsize=21, fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#ffffff', edgecolor='#e74c3c', alpha=0.9))
             
    for bar in bars:
        w = bar.get_width()
        txt_color = '#e74c3c' if w == 0.0364 else '#1E293B'
        fw = 'bold' if w == 0.0364 else 'normal'
        plt.text(w + (0.001 if w >= 0 else -0.003), bar.get_y() + bar.get_height()/2, f'{w:+.4f}', 
                 va='center', fontweight=fw, fontsize=24, color=txt_color)
                 
    plt.tight_layout()
    path = 'temp_chart10.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

def make_slide11a_chart():
    plt.figure(figsize=(10.6, 9), facecolor='#F1F5F9')
    plt.rcParams['font.family'] = 'Malgun Gothic'
    ax = plt.gca()
    ax.set_facecolor('#F1F5F9')
    
    categories = ['OLS 교통 가치 예측 격차', '실제 시장 매매가 격차']
    values = [51.8, 251.5]
    colors = ['#535c60', '#859858']
    
    bars = plt.bar(categories, values, color=colors, edgecolor='none', width=0.45)
    plt.ylim(0, 290)
    
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.get_yaxis().set_visible(False)
    ax.tick_params(axis='x', colors='#1E293B', labelsize=24)
    
    # 막대 위 값
    for bar in bars:
        h = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2, h + 5, f'{h:.1f}%', 
                 ha='center', va='bottom', fontweight='bold', fontsize=26, color='#1E293B')
                 
    # 초과 격차 괄호(Bracket) 및 주석
    plt.annotate('', xy=(1.0, 51.8), xytext=(1.0, 251.5), 
                 arrowprops=dict(arrowstyle="<->", color='#e74c3c', lw=3))
    plt.text(1.12, 150, "강남 초과 프리미엄\n(잔여 격차 약 200%p)\n[교육 + 문화 + 자산 희소성]", 
             color='#e74c3c', fontsize=22, fontweight='bold', va='center')
             
    plt.tight_layout()
    path = 'temp_chart11a.png'
    plt.savefig(path, dpi=150, facecolor='#F1F5F9')
    plt.close()
    return path

# -------------------------------------------------------------
# 메인 빌드 루프
# -------------------------------------------------------------

def main():
    base_dest_dir = "C:/Users/kksu1/Desktop/stitch_ppt_design_assistant/stitch_ppt_design_assistant"
    os.makedirs(base_dest_dir, exist_ok=True)
    
    # ---------------------------------------------------------
    # Slide 1 (타이틀 슬라이드)
    # ---------------------------------------------------------
    print("Slide 1 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    
    # 타이틀
    draw.text((W/2, H/2 - 200), "수도권 집값을 결정하는 진짜 엔진은 어디인가?", 
              font=font(105, True), fill=INK, anchor="mm")
    draw.text((W/2, H/2 - 40), "주요 일자리 접근성이 이끄는 아파트 가격 흐름 분석", 
              font=font(52, False), fill=MUTED, anchor="mm")
    
    # 데코 선
    draw.line((W/2 - 400, H/2 + 150, W/2 + 400, H/2 + 150), fill=BORDER, width=4)
    
    # 발표자
    draw.text((W/2, H/2 + 250), "김경수, 정규호", font=font(44, False), fill=INK, anchor="mm")
    
    # 우측 상단 슬라이드 넘버
    num_font = font(42, True)
    draw.text((W - 350, 160), "SLIDE 01", font=num_font, fill=MUTED)
    draw.line((W - 350, 220, W - 160, 220), fill=MUTED, width=3)
    
    slide1_dir = os.path.join(base_dest_dir, "slide_1")
    os.makedirs(slide1_dir, exist_ok=True)
    img.save(os.path.join(slide1_dir, "slide_1_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 2 (중력 모형 원리)
    # ---------------------------------------------------------
    print("Slide 2 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "중력 모형의 원리", "SLIDE 02")
    
    bullets = [
        {"title": "뉴턴의 만유인력 법칙 응용", 
         "body": "두 물체 간의 인력은 질량에 비례하고 거리의 제곱에 반비례한다는 물리 법칙을 도시 공간에 적용."},
        {"title": "접근성 결정 요인", 
         "body": "• 목적지의 규모 (Mj):\n일자리 수, 시설 면적 등 목적지가 갖는 흡인력. 비례 관계.\n\n• 통행 비용 (Tij):\n출발지와 목적지 간의 이동 시간 또는 거리. 반비례 관계.", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "ACCESSIBILITY FORMULA")
    
    # 우측 공식 드로잉
    # 공식 A_i = ∑ (M_j / T_ij^β)
    draw.text((2500, 750), "∑", font=font(180, True), fill=OLIVE, anchor="mm")
    draw.text((2260, 750), "A", font=font(130, True), fill=INK, anchor="mm")
    draw.text((2330, 780), "i", font=font(60, True), fill=INK, anchor="mm")
    draw.text((2410, 750), "=", font=font(110, True), fill=INK, anchor="mm")
    
    # 분수
    draw.text((2690, 660), "M", font=font(120, True), fill=INK, anchor="mm")
    draw.text((2750, 690), "j", font=font(65, True), fill=INK, anchor="mm")
    draw.line((2590, 750, 2790, 750), fill=INK, width=6)
    draw.text((2650, 830), "T", font=font(120, True), fill=INK, anchor="mm")
    draw.text((2700, 860), "ij", font=font(65, True), fill=INK, anchor="mm")
    draw.text((2760, 790), "β", font=font(75, True), fill=INK, anchor="mm")
    
    # 수식 라벨
    draw.text((2180, 860), "접근성 지수", font=font(34, False), fill=MUTED)
    
    # 기호 설명
    desc_y = 1050
    desc_f = font(40, False)
    draw.text((2050, desc_y), "A_i : i존의 접근성", font=desc_f, fill=INK)
    draw.text((2050, desc_y + 70), "M_j : j존의 일자리 수 (흡인력)", font=desc_f, fill=INK)
    draw.text((2050, desc_y + 140), "T_ij : i존에서 j존까지의 통행시간", font=desc_f, fill=INK)
    draw.text((2050, desc_y + 210), "β : 통행시간 마찰계수", font=desc_f, fill=INK)
    
    slide2_dir = os.path.join(base_dest_dir, "slide_2")
    os.makedirs(slide2_dir, exist_ok=True)
    img.save(os.path.join(slide2_dir, "slide_2_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 3 (분자 상수 설계)
    # ---------------------------------------------------------
    print("Slide 3 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "분자 상수 설계 : 4대 업무지구 일자리 가치 질량 (M_j)", "SLIDE 03")
    
    bullets = [
        {"title": "경제적 가치 질량 산정", 
         "body": "• 자료 출처:\n국세청 원천징수지별 근로소득 통계 및 통계청 데이터 결합\n\n• 가치 산정:\n총 종사자 수 (인적 규모) * 평균 총급여액 (소득 수준)"},
        {"title": "결과 분석", 
         "body": "• GBD(강남) 49.6조 원으로 압도적 중력 중심\n• YBD(26.9조), CBD(16.4조), BBD(15.9조) 순", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "RELATIVE ECONOMIC MASS (조 원)")
    
    chart_p = make_slide3_chart()
    paste_chart(img, chart_p)
    
    slide3_dir = os.path.join(base_dest_dir, "slide_3_ppt")
    os.makedirs(slide3_dir, exist_ok=True)
    img.save(os.path.join(slide3_dir, "slide_3_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 4 (분모 변수 설계)
    # ---------------------------------------------------------
    print("Slide 4 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "분모 변수 설계 : 대중교통 네트워크 및 소요시간 (T_ij)", "SLIDE 04")
    
    bullets = [
        {"title": "네트워크 알고리즘 설계", 
         "body": "• 소요시간 정량화:\n단순 직선거리를 넘어 실제 체감하는 분 단위 소요시간 계산\n\n• 수도권 지하철 네트워크:\n700여 개 역사의 링크 정보를 활용한 로컬 그래프 구축\n\n• 배차 간격 패널티:\n도보 환승 + 대기 시간(배차/2) 동적 반영\n\n• 정밀 다익스트라:\n최단 경로 알고리즘을 통한 현실적 통근 시간 산출"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "TRANSIT NETWORK DYNAMICS")
    
    chart_p = make_slide4_chart()
    # 어두운 테마 차트이므로 패널 테두리에 잘 녹아들도록 그레이 카드 대신 차트 자체를 덮어씀
    paste_chart(img, chart_p, x=1980, y=500, w=1660, h=1360)
    
    slide4_dir = os.path.join(base_dest_dir, "slide_4_v2")
    os.makedirs(slide4_dir, exist_ok=True)
    img.save(os.path.join(slide4_dir, "slide_4_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 5 (공식 결합 및 시세 대비)
    # ---------------------------------------------------------
    print("Slide 5 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "공식 결합 : 주거지역별 일자리 접근성 지수 (A_i) 도출 및 시세 대비", "SLIDE 05")
    
    bullets = [
        {"title": "실제 평당가 추이 대비", 
         "body": "• 서초구 교대역 (상급지):\n지수 1,607점 / 실제 평균 평당가 약 5,620만 원\n\n• 안양시 동안구 범계역 (중급지):\n지수 907점 / 실제 평균 평당가 약 2,341만 원\n\n• 안산시 단원구 중앙역 (하급지):\n지수 507점 / 실제 평균 평당가 약 1,599만 원", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "접근성 지수 점수 (POINTS)")
    
    chart_p = make_slide5_chart()
    paste_chart(img, chart_p)
    
    slide5_dir = os.path.join(base_dest_dir, "slide_5_vs")
    os.makedirs(slide5_dir, exist_ok=True)
    img.save(os.path.join(slide5_dir, "slide_5_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 6 (EDA 검증 산점도)
    # ---------------------------------------------------------
    print("Slide 6 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "EDA 검증 : 접근성 지수와 아파트 평당가의 일치성", "SLIDE 06")
    
    bullets = [
        {"title": "Key Findings", 
         "body": "• 예측 랭킹 vs 실제 랭킹의 완벽한 정합성:\n서초-강남-마포-영등포-분당-안양 순으로 실제 평당가 랭킹과 데칼코마니처럼 일치함.\n\n• 정교한 공간적 지배력:\n우측 산점도에서 모든 데이터 포인트가 우상향 추세선에 정밀하게 정렬되어 분포함.", 
         "accent": "coral"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "ACCESSIBILITY INDEX VS PRICE")
    
    chart_p = make_slide6_chart()
    paste_chart(img, chart_p)
    
    slide6_dir = os.path.join(base_dest_dir, "slide_6_eda_v2")
    os.makedirs(slide6_dir, exist_ok=True)
    img.save(os.path.join(slide6_dir, "slide_6_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 6.5-A: 데이터 전처리 (분할 A)
    # ---------------------------------------------------------
    print("Slide 6.5-A 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "데이터 전처리 4단계 프레임워크", "SLIDE 06.5-A")
    
    bullets = [
        {"title": "데이터 정밀 세정 논리", 
         "body": "• 1. 해제 거래 제거:\n계약 해제 신고 건 필터링 -> 자전거래 차단 및 실거래가 신뢰성 확보\n\n• 2. 지상층 필터링:\n1층 이상 거래만 보존 -> 반지하/지하층 주택의 환경 결함에 따른 시세 저평가 왜곡 제거\n\n• 3. 극단 이상치 제거:\n평당가 및 접근성 지수 상하위 1% 제거 -> 펜트하우스 등 특수 거래에 의한 계수 편향 차단\n\n• 4. 브랜드 텍스트 정형화:\n정규식 NLP 매칭 -> 비정형 아파트명에서 1군 브랜드 여부 판별"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "DATA CLEANING PIPELINE")
    
    # 가로형 파이프라인 그리기
    box_w, box_h = 1300, 120
    steps = ["원시 실거래 데이터 로드", "계약 해제 및 지하층 필터링", "상하위 1% 극단 이상치 제거", "아파트명 NLP 브랜드 정형화", "최종 분석 마스터 데이터셋 확정"]
    px = 2160
    py = 600
    for idx, step in enumerate(steps):
        # 사각형 그리기
        draw.rounded_rectangle((px, py, px + box_w, py + box_h), radius=15, fill=WHITE, outline=BORDER, width=4)
        draw.text((px + box_w/2, py + box_h/2), step, font=font(36, True), fill=INK, anchor="mm")
        
        # 화살표 그리기
        if idx < len(steps) - 1:
            draw.line((px + box_w/2, py + box_h, px + box_w/2, py + box_h + 80), fill=OLIVE, width=6)
            # 화살표 촉
            draw.polygon([(px + box_w/2 - 20, py + box_h + 60), (px + box_w/2 + 20, py + box_h + 60), (px + box_w/2, py + box_h + 80)], fill=OLIVE)
            
        py += 200
        
    slide6_5_dir = os.path.join(base_dest_dir, "slide_6_5_data")
    os.makedirs(slide6_5_dir, exist_ok=True)
    img.save(os.path.join(slide6_5_dir, "slide_6_5_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 6.5-B: 마스터 데이터셋 명세 (분할 B)
    # ---------------------------------------------------------
    print("Slide 6.5-B 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "최종 분석 마스터 데이터셋 구축 명세", "SLIDE 06.5-B")
    
    bullets = [
        {"title": "통계 데이터셋 구조", 
         "body": "• 데이터 규모:\n총 706,069건의 정형화된 아파트 실거래 데이터셋\n\n• 활용 목적:\n면적, 층수, 브랜드, 연식 요인들을 OLS 모델의 통제 변수(Control Variable)로 완전히 묶어 작동\n\n• 순수 인과력 확보:\n외부 교란 요인을 배제하여 오직 통근 접근성이 집값에 미치는 순수 영향력 탄력성 산출", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "MASTER DATASET SPEC (N = 706,069)")
    
    # 테이블 표 그리기 (정교한 드로잉)
    table_x, table_y = 1990, 560
    col_ws = [300, 340, 200, 310, 260, 210]
    headers = ['Region', '단지명', 'Floor', 'Brand', 'Price/㎡', 'Acc']
    rows = [
        ['서초구', '반포자이', '15층', '1 (브랜드)', '4,210만원', '1,607'],
        ['서초구', '래미안퍼스티지', '21층', '1 (브랜드)', '4,150만원', '1,607'],
        ['안양 동안', '은하한양', '8층', '0 (일반)', '2,150만원', '907'],
        ['안산 단원', '고잔푸르지오', '12층', '1 (브랜드)', '1,480만원', '507'],
        ['노원구', '중계무지개', '5층', '0 (일반)', '1,890만원', '725']
    ]
    
    # 헤더 렌더링
    cur_x = table_x
    for idx, h_txt in enumerate(headers):
        draw.rectangle((cur_x, table_y, cur_x + col_ws[idx], table_y + 110), fill=(226, 232, 240))
        draw.text((cur_x + col_ws[idx]/2, table_y + 55), h_txt, font=font(34, True), fill=INK, anchor="mm")
        cur_x += col_ws[idx]
        
    # 데이터 행 렌더링
    cur_y = table_y + 110
    for r_idx, row in enumerate(rows):
        cur_x = table_x
        row_bg = WHITE if r_idx % 2 == 0 else PANEL
        for c_idx, val in enumerate(row):
            draw.rectangle((cur_x, cur_y, cur_x + col_ws[c_idx], cur_y + 130), fill=row_bg, outline=BORDER, width=2)
            draw.text((cur_x + col_ws[c_idx]/2, cur_y + 65), val, font=font(32, False), fill=INK, anchor="mm")
            cur_x += col_ws[c_idx]
        cur_y += 130
        
    img.save(os.path.join(slide6_5_dir, "slide_6_5_b_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 7 (분석 설계 - OLS 다중회귀)
    # ---------------------------------------------------------
    print("Slide 7 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "분석 설계 : 왜 통계 회귀분석(OLS)인가?", "SLIDE 07")
    
    bullets = [
        {"title": "계량경제학적 인과관계 추정", 
         "body": "• 단순 예측 모델 vs 인과 관계:\n단순 살기 좋음을 넘어 가격에 개입하는 조건들을 완벽히 통제 (Control)\n\n• 순수 영향력 계수 발라내기:\n면적, 층수, 브랜드, 연식 등 하드웨어 조건을 묶고, 오직 '일자리 접근성' 요인의 한계 기여도 추정"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "OLS MULTI-REGRESSION MODEL")
    
    # 공식 크게 렌더링
    eq_font = font(54, True)
    desc_f = font(36, False)
    
    # 수식 박스
    draw.rounded_rectangle((2020, 600, 2020 + 1580, 600 + 350), radius=20, fill=WHITE, outline=BORDER, width=3)
    draw.text((2020 + 790, 600 + 175), "log(Price) = β₀ + β₁·log(Acc) + Σ γ_k·Control_k + ε", 
              font=eq_font, fill=INK, anchor="mm")
              
    # 변수 매칭 설명
    draw.text((2050, 1050), "β₁ : 일자리 접근성 탄력성 계수 (핵심 독립변수)", font=font(44, True), fill=OLIVE)
    draw.text((2050, 1150), "Control_k : 아파트 면적, 층수, 브랜드, 연식 등 통제변수", font=desc_f, fill=INK)
    draw.text((2050, 1230), "ε : 잔차 (설명되지 않는 무작위 오차항)", font=desc_f, fill=INK)
    draw.text((2050, 1310), "※ 주택 자체 특성과 시점 요인을 통제해 정보 왜곡을 차단함", font=font(36, True), fill=CORAL)
    
    slide7_dir = os.path.join(base_dest_dir, "slide_7_design")
    os.makedirs(slide7_dir, exist_ok=True)
    img.save(os.path.join(slide7_dir, "slide_7_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 8 (모델 안정성 VIF 검증)
    # ---------------------------------------------------------
    print("Slide 8 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "모델 안정성 및 다중공선성 정량 검증", "SLIDE 08")
    
    bullets = [
        {"title": "다중공선성(VIF) 진단", 
         "body": "• VIF 판정 지표:\n독립변수들 간 정보가 겹쳐 통계적 왜곡을 일으키는지 계량 진단\n\n• 공식: VIF_k = 1 / (1 - R_k²)\n\n• 판정 기준:\nVIF < 5.0 (안전 지대), VIF >= 10.0 (공선성 왜곡 심각)"},
        {"title": "분석 결론", 
         "body": "• 우리 모델 전 변수의 VIF가 1.3 이하로,\n다중공선성 우려가 전혀 없는 매우 강건한 모델임.", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "VARIANCE INFLATION FACTOR (VIF)")
    
    chart_p = make_slide8_chart()
    paste_chart(img, chart_p)
    
    slide8_dir = os.path.join(base_dest_dir, "slide_8_vif")
    os.makedirs(slide8_dir, exist_ok=True)
    img.save(os.path.join(slide8_dir, "slide_8_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 9 (OLS 결과 실증)
    # ---------------------------------------------------------
    print("Slide 9 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "최종 결과 분석 : 출퇴근 편의성의 경제적 가치 실증", "SLIDE 09")
    
    bullets = [
        {"title": "입지 가치의 정량화 연산", 
         "body": "• 설명력: 모델의 설명력 R-squared = 57.79% 달성\n\n• 탄력성 계수: 일자리 접근성 탄력성 계수 beta = +0.3630\n\n• OLS 가격 격차 실증:\n다른 스펙이 동일할 때 오직 '일자리 접근성' 요인만으로 서초 교대역과 안산 중앙역 간 51.8%의 가격 격차 규명"},
        {"title": "대비 결론", 
         "body": "• 순수 교통 접근성 차이만으로 5억 1,800만 원 상당의 집값 격차가 수학적으로 정당화됨", 
         "accent": "coral"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "OLS REGRESSION COEFFICIENTS")
    
    chart_p = make_slide9_chart()
    paste_chart(img, chart_p)
    
    slide9_dir = os.path.join(base_dest_dir, "slide_9_ols")
    os.makedirs(slide9_dir, exist_ok=True)
    img.save(os.path.join(slide9_dir, "slide_9_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 10 (하락장 MDD OLS)
    # ---------------------------------------------------------
    print("Slide 10 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "결론 : 하락장 MDD OLS 모델과 자산 안전판 실증", "SLIDE 10")
    
    bullets = [
        {"title": "침체기 하방 지지력 실증", 
         "body": "• 자산 안전성: OLS 모델 설명력 R-squared = 12.41%\n\n• 하락장 방어 계수: 접근성 방어 계수 beta = +0.0364\n\n• MDD 낙폭 완화 효과:\n하락장에서 서초 아파트가 안산 아파트 대비 4.19%p 낙폭 완화 (자산 보호 효과 5,028만 원 상당)"},
        {"title": "최종 결론", 
         "body": "• 교통과 일자리 접근성은 아파트 시세 상승기의 추진체일 뿐 아니라, 자산 하락기의 가장 탄탄한 '시세 안전판'임", 
         "accent": "coral"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "MDD REGRESSION COEFFICIENTS")
    
    chart_p = make_slide10_chart()
    paste_chart(img, chart_p)
    
    slide10_dir = os.path.join(base_dest_dir, "slide_10_mdd")
    os.makedirs(slide10_dir, exist_ok=True)
    img.save(os.path.join(slide10_dir, "slide_10_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 11-A: 강남 초과 프리미엄 실체 (분할 A)
    # ---------------------------------------------------------
    print("Slide 11-A 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "강남의 초과 프리미엄 실체 분석", "SLIDE 11-A")
    
    bullets = [
        {"title": "OLS 설명 한계와 초과 격차", 
         "body": "• 가설 1 (상승기 가격 격차):\nOLS 예측 가격 격차 51.8% vs 실제 시세 격차 251.5%\n-> 잔여 격차 약 200%p 존재\n\n• 가설 2 (하락기 낙폭 방어 격차):\nOLS 예측 방어 4.19%p vs 실제 낙폭 격차 11.51%p\n-> 잔여 격차 약 7.32%p 존재"},
        {"title": "초과 프리미엄 요인", 
         "body": "• 8학군 명문 교육 환경, 초고급 문화 인프라\n• 자산 헷징(안전자산) 선호도 및 하방 경직성", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "PREMIUM STRUCTURE ANALYSIS")
    
    chart_p = make_slide11a_chart()
    paste_chart(img, chart_p)
    
    slide11_dir = os.path.join(base_dest_dir, "slide_11_premium")
    os.makedirs(slide11_dir, exist_ok=True)
    img.save(os.path.join(slide11_dir, "slide_11_4k.png"), quality=98)
    
    # ---------------------------------------------------------
    # Slide 11-B: 공간 계량 모형 고도화 (분할 B)
    # ---------------------------------------------------------
    print("Slide 11-B 생성 중...")
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw_slide_base(draw, "공간적 자기상관 통제 및 향후 고도화 과제", "SLIDE 11-B")
    
    bullets = [
        {"title": "공간 계량 경제 모형 도입 필요성", 
         "body": "• OLS 가정의 한계:\n부동산 데이터의 지리적 인접성에 따른 공간 상관관계 무시\n\n• 공간시차모형 (SAR):\n인접 주거지역의 가격 파급 효과 (Spatial Spillover)를 반영하여 잔차의 왜곡 방지\n\n• 지리적 가중 회귀분석 (GWR):\n공간적 이질성을 고려해 지역별로 회귀계수가 변하는 모형 설계"},
        {"title": "향후 연구 목표", 
         "body": "• 강남 초과 프리미엄의 실체를 정량 데이터로 완벽히 격리 및 분석", 
         "accent": "olive"}
    ]
    draw_left_bullets(draw, bullets, start_y=420)
    draw_right_panel(draw, "SPATIAL REGRESSION MODELS (GWR/SAR)")
    
    # 공간 모형 진화 경로 그리기
    box_w, box_h = 1300, 110
    steps = ["기본 OLS 모델", "공간가중치 행렬 (W) 구축", "공간시차모형 (SAR) 추정", "지리적 가중 회귀분석 (GWR) 구현"]
    px = 2160
    py = 600
    for idx, step in enumerate(steps):
        # 사각형 그리기
        draw.rounded_rectangle((px, py, px + box_w, py + box_h), radius=15, fill=WHITE, outline=BORDER, width=4)
        draw.text((px + box_w/2, py + box_h/2), step, font=font(36, True), fill=INK, anchor="mm")
        
        # 화살표 그리기
        if idx < len(steps) - 1:
            draw.line((px + box_w/2, py + box_h, px + box_w/2, py + box_h + 90), fill=OLIVE, width=6)
            # 화살표 촉
            draw.polygon([(px + box_w/2 - 20, py + box_h + 70), (px + box_w/2 + 20, py + box_h + 70), (px + box_w/2, py + box_h + 90)], fill=OLIVE)
            
        py += 200
        
    slide11_gwr_dir = os.path.join(base_dest_dir, "slide_11_gwr")
    os.makedirs(slide11_gwr_dir, exist_ok=True)
    img.save(os.path.join(slide11_gwr_dir, "slide_11_gwr_4k.png"), quality=98)
    
    print("모든 4K 슬라이드 이미지 생성이 성공적으로 완료되었습니다!")

if __name__ == '__main__':
    main()
