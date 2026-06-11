import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import matplotlib.patches as patches

def set_korean_font():
    plt.rcParams['font.family'] = 'Malgun Gothic'
    plt.rcParams['axes.unicode_minus'] = False
    sns.set_theme(style="whitegrid", font="Malgun Gothic", rc={"axes.unicode_minus":False})

def main():
    print("발표용 시각화 차트 (3차 개선판) 생성 시작...")
    set_korean_font()
    
    data_path = 'data/processed/gravity_model/ols_final_data.csv'
    agg_data_path = 'data/processed/gravity_model/ols_visualization_aggregated.csv'
    if not os.path.exists(data_path):
        print(f"Error: {data_path} 를 찾을 수 없습니다.")
        return
    if not os.path.exists(agg_data_path):
        print(f"Error: {agg_data_path} 를 찾을 수 없습니다.")
        return
        
    df = pd.read_csv(data_path)
    df_agg = pd.read_csv(agg_data_path)
    output_dir = 'docs/images'
    os.makedirs(output_dir, exist_ok=True)
    
    # ---------------------------------------------------------
    # 1. 비대칭성 히스토그램 (미니멀리즘 & 시인성 강화)
    # ---------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # 쏠림 현상만 보여주는 히스토그램
    sns.histplot(df['accessibility_index'], kde=True, ax=axes[0], color='#2980b9', alpha=0.7)
    axes[0].set_title('직주근접 가치 점수 분포 (왜곡 존재)', fontsize=15, fontweight='bold', pad=10)
    axes[0].set_xlabel('직주근접(일자리) 가치 점수', fontsize=12)
    axes[0].set_ylabel('데이터 개수', fontsize=12)
    # 쏠림 구간 하이라이트 박스 추가 (좌측 집중)
    rect0 = patches.Rectangle((300, 0), 500, 150000, linewidth=2, edgecolor='#e74c3c', facecolor='#e74c3c', alpha=0.15, linestyle='--')
    axes[0].add_patch(rect0)
    axes[0].annotate('데이터가 좌측에 극도로 쏠림\n(로그 변환 필수)', xy=(550, 100000), xytext=(900, 120000),
                    arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=2, headwidth=8),
                    fontsize=11, fontweight='bold', color='#e74c3c', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#e74c3c', alpha=0.9))
    
    sns.histplot(df['price_per_m2'], kde=True, ax=axes[1], color='#34495e', alpha=0.7)
    axes[1].set_title('아파트 평당 가격 분포 (왜곡 존재)', fontsize=15, fontweight='bold', pad=10)
    axes[1].set_xlabel('평당 가격 (만원)', fontsize=12)
    axes[1].set_ylabel('데이터 개수', fontsize=12)
    # 평당 가격 쏠림 하이라이트 박스 추가 (좌측 집중)
    rect1 = patches.Rectangle((300, 0), 1700, 150000, linewidth=2, edgecolor='#e74c3c', facecolor='#e74c3c', alpha=0.15, linestyle='--')
    axes[1].add_patch(rect1)
    axes[1].annotate('가격을 왜곡하는 좌측 편향 분포\n(정규성을 위한 로그 변환 필요)', xy=(1000, 90000), xytext=(2200, 120000),
                    arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=2, headwidth=8),
                    fontsize=11, fontweight='bold', color='#e74c3c', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#e74c3c', alpha=0.9))
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '1_distribution_skewness.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '1_skewness_distribution'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '1_skewness_distribution', 'plot.png'), dpi=300)
    plt.close()
    
    # ---------------------------------------------------------
    # 2. 산점도 및 추세선 (주요 8개 핵심 지역군별 색상 구분)
    # ---------------------------------------------------------
    plt.figure(figsize=(11.5, 7))
    
    # 주요 8개 핵심 지역군 정의 및 필터링
    target_regions = ['강남구', '서초구', '마포구', '영등포구', '성남시 분당구', '안양시 동안구', '노원구', '안산시 상록구']
    df_agg_filtered = df_agg[df_agg['mapped_region'].isin(target_regions)].copy()
    
    # 지역별 색상 팔레트 지정 (시각적 구분이 용이한 다채로운 팔레트 사용)
    region_colors = {
        '서초구': '#2c3e50',
        '강남구': '#e74c3c',
        '마포구': '#9b59b6',
        '영등포구': '#3498db',
        '성남시 분당구': '#2ecc71',
        '안양시 동안구': '#f1c40f',
        '노원구': '#e67e22',
        '안산시 상록구': '#95a5a6'
    }
    
    # 주요 지역군별로 색상을 다르게 칠해 지역적 접근성 편차를 시각적으로 분리
    sns.scatterplot(
        x='log_acc', y='log_price', data=df_agg_filtered,
        hue='mapped_region', palette=region_colors,
        hue_order=target_regions,
        alpha=0.4, s=30, edgecolor=None
    )
    
    # 필터링된 데이터의 평균 추세선
    sns.regplot(
        x='log_acc', y='log_price', data=df_agg_filtered,
        scatter=False, line_kws={'color':'#e74c3c', 'linewidth':4}
    )
    
    # 상급지 클러스터 강조 (서초, 강남 지역: log_acc 7.2~7.5, log_price 8.2~8.6 부근)
    plt.gca().add_patch(patches.Ellipse((7.35, 8.45), 0.35, 0.45, angle=0, linewidth=2, edgecolor='#e74c3c', facecolor='none', linestyle='--'))
    plt.annotate('상급지 (서초·강남)\n높은 교통가치 & 초고가', xy=(7.2, 8.35), xytext=(6.2, 8.4),
                 arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=11, fontweight='bold', color='#e74c3c', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#e74c3c', alpha=0.9))

    # 하급지 클러스터 강조 (안산 상록, 노원 지역: log_acc 6.2~6.6, log_price 7.2~7.6 부근)
    plt.gca().add_patch(patches.Ellipse((6.28, 7.38), 0.3, 0.4, angle=0, linewidth=2, edgecolor='#34495e', facecolor='none', linestyle='--'))
    plt.annotate('출발지/하급지 (안산·노원)\n낮은 교통가치 & 상대적 저가', xy=(6.2, 7.3), xytext=(5.6, 6.7),
                 arrowprops=dict(facecolor='#34495e', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=11, fontweight='bold', color='#34495e', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#34495e', alpha=0.9))

    plt.title('주요 지역별 직주근접 가치와 아파트 가격 간의 상관관계', fontsize=16, fontweight='bold', pad=15)
    plt.xlabel('Log(직주근접 가치 점수)', fontsize=12)
    plt.ylabel('Log(평당 가격)', fontsize=12)
    
    # 범례 깔끔하게 정리
    plt.legend(title='주요 분석 지역', loc='upper left', frameon=True, fontsize=10)

    # 추세선 설명용 심플한 텍스트 하나만 남김
    plt.text(df_agg_filtered['log_acc'].min() + 0.2, df_agg_filtered['log_price'].max() - 0.3, 
             '빨간선: 직주근접 가치가 높을수록 집값이 비싸지는 평균 추세선\n(지역별 점의 분포를 통해 지수 수준과 가격대의 비례 관계 확인 가능)', 
             color='#e74c3c', fontweight='bold', fontsize=11,
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#e74c3c', alpha=0.9))

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '2_scatter_log_relationship.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '2_scatter_relationship'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '2_scatter_relationship', 'plot.png'), dpi=300)
    plt.close()
    
    # ---------------------------------------------------------
    # 3. 상관관계 히트맵 및 VIF 다중공선성 정량 검증 도식화
    # ---------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    
    # 3-1. 상관관계 히트맵
    corr_cols = ['log_acc', 'area_m2', 'floor', 'age', 'is_major_brand']
    corr_matrix = df[corr_cols].corr()
    labels = ['직주근접 점수', '면적', '층수', '연식', '1군브랜드']
    
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap='Blues', vmin=-1, vmax=1,
                xticklabels=labels, yticklabels=labels, annot_kws={"size": 12, "weight": "bold"},
                ax=axes[0], cbar_kws={'shrink': 0.8})
    axes[0].set_title('1) 변수 간 상관관계 히트맵 (상관성 진단)', fontsize=13, fontweight='bold', pad=15)
    
    # 3-2. VIF 바 차트 및 가이드라인
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    from statsmodels.tools.tools import add_constant
    
    X_vif = df[corr_cols].copy()
    X_vif = add_constant(X_vif)
    
    vif_values = []
    for i, col in enumerate(corr_cols):
        vif = variance_inflation_factor(X_vif.values, i + 1)
        vif_values.append(vif)
        
    vif_df = pd.DataFrame({
        'Variable': labels,
        'VIF': vif_values
    }).sort_values(by='VIF', ascending=True)
    
    vif_colors = ['#2ecc71' if v < 5 else '#f1c40f' if v < 10 else '#e74c3c' for v in vif_df['VIF']]
    bars = axes[1].barh(vif_df['Variable'], vif_df['VIF'], color=vif_colors, height=0.5)
    
    axes[1].axvline(5.0, color='#f1c40f', linestyle='--', linewidth=1.5, label='주의 기준선 (VIF=5.0)')
    axes[1].axvline(10.0, color='#e74c3c', linestyle='--', linewidth=1.5, label='위험 임계선 (VIF=10.0)')
    
    axes[1].set_title('2) 변수별 VIF(분산팽창요인) 정량 검증 및 판단 기준', fontsize=13, fontweight='bold', pad=15)
    axes[1].set_xlabel('VIF 수치', fontsize=11)
    axes[1].set_xlim(0, 11)
    axes[1].legend(loc='lower right', frameon=True)
    
    for bar in bars:
        width = bar.get_width()
        axes[1].text(width + 0.15, bar.get_y() + bar.get_height()/2, f'{width:.2f}', 
                     va='center', fontweight='bold', fontsize=11, color='#2c3e50')
                     
    guide_text = (
        "■ 다중공선성 판정 지표 (VIF)\n"
        "  - 공식: VIF = 1 / (1 - R²)\n"
        "  - VIF < 5.0 : 매우 안정 (독립성 확보, 녹색)\n"
        "  - 5.0 ≤ VIF < 10.0 : 주의 요망 (황색)\n"
        "  - VIF ≥ 10.0 : 공선성 왜각 심각 (적색)\n\n"
        "※ 분석 결과: 모든 변수의 VIF가 1.3 이하로,\n"
        "   다중공선성 우려가 전혀 없는 매우 강건한 모델임."
    )
    axes[1].text(4.5, 0.15, guide_text, fontsize=9.5, color='#2c3e50', fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.5', facecolor='#f8f9fa', edgecolor='#bdc3c7', alpha=0.9))
                 
    # VIF 바들에 박스 치기: 모든 변수의 VIF가 1.3 이하에 밀집됨을 표시
    rect_vif = patches.Rectangle((-0.2, -0.4), 1.8, 4.8, linewidth=2, edgecolor='#2ecc71', facecolor='none', linestyle='--')
    axes[1].add_patch(rect_vif)
    axes[1].annotate('모든 변수 VIF < 1.3\n(다중공선성 우려 없음)', xy=(1.3, 2.5), xytext=(4.5, 3.5),
                     arrowprops=dict(facecolor='#2ecc71', shrink=0.08, width=1.5, headwidth=6),
                     fontsize=11, fontweight='bold', color='#2ecc71', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#2ecc71', alpha=0.9))

    plt.suptitle('모델 안정성 검증: 변수 간 상관관계 및 다중공선성(VIF) 전수 진단', fontsize=15, fontweight='bold', y=0.96)
    plt.tight_layout()
    plt.subplots_adjust(top=0.88)
    plt.savefig(os.path.join(output_dir, '3_correlation_heatmap.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '3_vif_correlation'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '3_vif_correlation', 'plot.png'), dpi=300)
    plt.close()
    
    # ---------------------------------------------------------
    # 4. OLS 회귀계수 결과 요약 (공간 및 비선형 통제 고도화 모델)
    # ---------------------------------------------------------
    import statsmodels.formula.api as smf
    formula = 'log_price ~ log_acc + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)'
    model = smf.ols(formula=formula, data=df).fit()
    
    coefs = model.params.drop('Intercept')
    coefs = coefs[~coefs.index.str.contains('deal_ym')]
    
    var_names = {
        'log_acc': '출퇴근 편의성 (핵심 변수)',
        'is_major_brand': '1군 브랜드 브랜드',
        'floor': '층수',
        'age': '연식 (노후도)',
        'np.square(age)': '연식 제곱 (재건축 기대)',
        'area_m2': '면적'
    }
    coef_df = pd.DataFrame({
        'Variable': [var_names.get(x, x) for x in coefs.index],
        'Coef': coefs.values
    }).sort_values(by='Coef', ascending=True)
    
    plt.figure(figsize=(11.5, 5.5))
    
    # 핵심 변수만 강조하고 나머지는 차분하게 처리
    colors = []
    for var in coef_df['Variable']:
        if '출퇴근 편의성' in var:
            colors.append('#e74c3c') # 강조 코랄레드
        else:
            colors.append('#95a5a6') # 차분한 그레이
    
    bars = plt.barh(coef_df['Variable'], coef_df['Coef'], color=colors, height=0.55)
    
    plt.axvline(0, color='black', linewidth=1.5, linestyle='--')
    plt.title('아파트 평당 가격에 미치는 독립 변수별 영향력 (공간/비선형 통제)', fontsize=16, fontweight='bold', pad=15)
    
    # 핵심 변수(출퇴근 편의성) 설명 말풍선 추가
    plt.annotate('오직 \'출퇴근 가치\' 차이만으로\n서초-안산 간 51.8%의 가격 격차 규명!', 
                 xy=(0.3630, 5.0), xytext=(0.10, 3.2),
                 arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=11, fontweight='bold', color='#e74c3c', 
                 bbox=dict(boxstyle='round,pad=0.4', fc='white', ec='#e74c3c', alpha=0.9))

    for bar in bars:
        width = bar.get_width()
        label_x_pos = width + 0.01 if width > 0 else width - 0.05
        plt.text(label_x_pos, bar.get_y() + bar.get_height()/2, f'{width:+.3f}', 
                 va='center', fontweight='bold', fontsize=12, color='#2c3e50')
 
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '4_coefficient_forest_plot.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '4_ols_coefficients'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '4_ols_coefficients', 'plot.png'), dpi=300)
    plt.close()
    
    # ---------------------------------------------------------
    # 5. 핵심 지역군별 일자리 접근성 지수 (A_i) 랭킹 바 차트 (심플)
    # ---------------------------------------------------------
    print("5. 핵심 지역군별 일자리 접근성 지수 랭킹 바 차트 생성...")
    target_regions = ['강남구', '서초구', '마포구', '영등포구', '성남시 분당구', '안양시 동안구', '노원구', '안산시 상록구']
    
    region_acc = df[df['mapped_region'].isin(target_regions)][['mapped_region', 'accessibility_index']].drop_duplicates()
    region_acc = region_acc.sort_values(by='accessibility_index', ascending=True)
    
    plt.figure(figsize=(11, 6))
    colors = sns.color_palette("Blues_r", len(target_regions))
    bars = plt.barh(region_acc['mapped_region'], region_acc['accessibility_index'], color=colors[::-1], edgecolor='none', height=0.55)
    
    plt.title('주요 지역별 일자리 접근성 지수 랭킹', fontsize=16, fontweight='bold', pad=15)
    plt.xlabel('일자리 접근성 지수 (A_i)', fontsize=12)
    plt.ylabel('지역명', fontsize=12)
    
    # 입지 3단계 스펙트럼 대비 주석
    # 서초구 (상급지): index 1607, 평당가 5,620만원
    plt.annotate('상급지 (서초구)\n지수 1,607점\n실제 평당가: 5,620만 원', xy=(1607, 7), xytext=(1100, 5.5),
                 arrowprops=dict(facecolor='#2c3e50', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=10, fontweight='bold', color='#2c3e50', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#2c3e50', alpha=0.9))
                  
    # 안양시 동안구 (중급지): index 907, 평당가 2,341만원
    plt.annotate('중급지 (안양 동안)\n지수 907점\n실제 평당가: 2,341만 원', xy=(907, 2), xytext=(1200, 2.5),
                 arrowprops=dict(facecolor='#f1c40f', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=10, fontweight='bold', color='#f1c40f', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#f1c40f', alpha=0.9))

    # 안산시 상록구 (하급지): index 507, 평당가 1,599만원
    plt.annotate('하급지 (안산 상록)\n지수 507점\n실제 평당가: 1,599만 원', xy=(507, 0), xytext=(800, 0.8),
                 arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=10, fontweight='bold', color='#e74c3c', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#e74c3c', alpha=0.9))

    for bar in bars:
        width = bar.get_width()
        plt.text(width + 15, bar.get_y() + bar.get_height()/2, f'{width:,.0f}', 
                 va='center', fontweight='bold', fontsize=11, color='#2c3e50')
                 
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '5_accessibility_ranking.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '5_accessibility_ranking'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '5_accessibility_ranking', 'plot.png'), dpi=300)
    plt.close()

    # ---------------------------------------------------------
    # 6. 4대 업무지구 가치 및 소득 수준 시각화 (깔끔화)
    # ---------------------------------------------------------
    print("6. 4대 업무지구 가치 및 소득 수준 시각화 생성...")
    import json
    constants_path = 'data/processed/gravity_model/job_gravity_constants.json'
    with open(constants_path, 'r', encoding='utf-8') as f:
        job_data = json.load(f)
        
    districts = ['GBD', 'YBD', 'CBD', 'BBD']
    names = ['강남 (GBD)', '여의도 (YBD)', '도심 (CBD)', '판교 (BBD)']
    employees = [job_data[d]['employees'] / 10000 for d in districts]
    salaries = [job_data[d]['average_salary_ten_thousand_won'] for d in districts]
    mass = [job_data[d]['mass_constant_billion_won'] / 1000 for d in districts]
    
    fig, ax1 = plt.subplots(figsize=(10.5, 6.5))
    
    # 종사자 수 (막대)
    color_bar = '#34495e'
    bars = ax1.bar(names, employees, color=color_bar, alpha=0.8, width=0.35, label='종사자 수 (만 명)')
    ax1.set_xlabel('업무지구 (District)', fontsize=12, fontweight='bold', labelpad=10)
    ax1.set_ylabel('종사자 수 (만 명)', color=color_bar, fontsize=12, fontweight='bold')
    ax1.tick_params(axis='y', labelcolor=color_bar)
    ax1.set_ylim(0, 95)
    
    # 막대 위 수치
    for i, bar in enumerate(bars):
        yval = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2, yval + 2, f'{yval:.0f}만 명\n(M_j: {mass[i]:.1f}조원)', 
                 ha='center', va='bottom', fontweight='bold', color=color_bar, fontsize=10)
    
    # 평균 연봉 (꺾은선)
    ax2 = ax1.twinx()
    color_line = '#e74c3c'
    line = ax2.plot(names, salaries, color=color_line, marker='o', linewidth=3, markersize=8, label='평균 급여 (만 원)')
    ax2.set_ylabel('평균 급여 (만 원)', color=color_line, fontsize=12, fontweight='bold')
    ax2.tick_params(axis='y', labelcolor=color_line)
    ax2.set_ylim(4800, 6400)
    
    # 꺾은선 위 수치
    for i, txt in enumerate(salaries):
        ax2.text(i, txt + 40, f'{txt:,.0f}만 원', 
                 ha='center', va='bottom', fontweight='bold', color=color_line, fontsize=10)
                 
    # GBD 가치 질량 강조 어노테이션 추가
    ax1.annotate('일자리 경제 가치 질량(M_j) 압도적 1위!\n연간 급여 총액: 49.6조 원', xy=(0, 85), xytext=(0.8, 80),
                 arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=1.5, headwidth=6),
                 fontsize=11, fontweight='bold', color='#e74c3c', bbox=dict(boxstyle='round,pad=0.4', fc='white', ec='#e74c3c', alpha=0.9))

    plt.title('4대 업무지구별 종사자 수, 평균 급여 및 일자리 가치(M_j) 분석', fontsize=15, fontweight='bold', pad=20)
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '6_job_districts_value.png'), dpi=300)
    # 폴더 내 plot.png로도 저장
    os.makedirs(os.path.join(output_dir, '6_job_districts_value'), exist_ok=True)
    plt.savefig(os.path.join(output_dir, '6_job_districts_value', 'plot.png'), dpi=300)
    plt.close()
    
    # ---------------------------------------------------------
    # 7. 가설 2 하락장 MDD 회귀계수 결과 요약 플롯 (v3 고도화)
    # ---------------------------------------------------------
    print("7. 하락장 MDD 회귀계수 결과 요약 플롯 생성...")
    mdd_final_path = 'data/processed/gravity_model/mdd_regression_final.csv'
    if os.path.exists(mdd_final_path):
        mdd_df = pd.read_csv(mdd_final_path)
        
        # MDD 회귀 실행
        import statsmodels.formula.api as smf
        mdd_model = smf.ols(formula='mdd ~ log_acc + area_grp + floor + age + is_major_brand', data=mdd_df).fit()
        
        mdd_coefs = mdd_model.params.drop('Intercept')
        mdd_var_names = {
            'log_acc': '출퇴근 편의성 (하방 지지력)',
            'area_grp': '평형 (면적)',
            'floor': '층수',
            'age': '연식 (노후도)',
            'is_major_brand': '1군 브랜드 여부'
        }
        mdd_coef_df = pd.DataFrame({
            'Variable': [mdd_var_names.get(x, x) for x in mdd_coefs.index],
            'Coef': mdd_coefs.values
        }).sort_values(by='Coef', ascending=True)
        
        plt.figure(figsize=(11.5, 5.5))
        mdd_colors = []
        for var in mdd_coef_df['Variable']:
            if '출퇴근 편의성' in var:
                mdd_colors.append('#e74c3c') # 하방 지지력 강조 코랄레드
            else:
                mdd_colors.append('#95a5a6') # 그레이
                
        mdd_bars = plt.barh(mdd_coef_df['Variable'], mdd_coef_df['Coef'], color=mdd_colors, height=0.55)
        
        plt.axvline(0, color='black', linewidth=1.5, linestyle='--')
        plt.title('하락장 아파트 낙폭(MDD)에 미치는 독립 변수별 영향력 (가설 2 검증)', fontsize=16, fontweight='bold', pad=15)
        plt.xlabel('회귀계수 (Coefficient)', fontsize=12)
        
        # 하방 지지력 설명 말풍선 추가
        plt.annotate('통근 편의성이 좋은 상급지는\n하락장에서 낙폭률을 4.19%p 완화시켜\n내 소중한 자산을 지켜내는 방어선 역할!', 
                     xy=(0.0364, 4.0), xytext=(-0.040, 2.5),
                     arrowprops=dict(facecolor='#e74c3c', shrink=0.08, width=1.5, headwidth=6),
                     fontsize=10.5, fontweight='bold', color='#e74c3c', 
                     bbox=dict(boxstyle='round,pad=0.4', fc='white', ec='#e74c3c', alpha=0.9))

        for bar in mdd_bars:
            width = bar.get_width()
            label_x_pos = width + 0.001 if width > 0 else width - 0.005
            plt.text(label_x_pos, bar.get_y() + bar.get_height()/2, f'{width:+.4f}', 
                     va='center', fontweight='bold', fontsize=12, color='#2c3e50')
                     
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, '7_mdd_coefficient_plot.png'), dpi=300)
        # 폴더 내 plot.png로도 저장
        os.makedirs(os.path.join(output_dir, '7_mdd_coefficients'), exist_ok=True)
        plt.savefig(os.path.join(output_dir, '7_mdd_coefficients', 'plot.png'), dpi=300)
        plt.close()
        print("7. 하락장 MDD 회귀계수 플롯 저장 완료.")
        
    print("가독성이 최적화된 발표 이미지 생성이 완료되었습니다.")

if __name__ == '__main__':
    main()
