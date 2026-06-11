import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import os

def main():
    print("가설 2 (하락장 MDD 및 회복탄력성) 공식 OLS 모델링 시작...")
    
    # 데이터 로드
    data_path = 'data/processed/gravity_model/gravity_model_master.csv'
    if not os.path.exists(data_path):
        print(f"Error: {data_path} 를 찾을 수 없습니다. 마스터셋을 먼저 구축해 주세요.")
        return
        
    df = pd.read_csv(data_path)
    print(f"로드된 마스터 데이터 크기: {df.shape}")
    
    # 1. 2021~2023년 부동산 하락기 전후의 실거래 추출
    # 수도권 하락장 공식 시기: 2021년 9월(고점) ~ 2023년 3월(금리 인상기 최저점)
    df['deal_year'] = pd.to_numeric(df['deal_ym'].astype(str).str[:4])
    
    # 단지별 평형별 고유 그룹 ID 생성 (전용면적은 소수점 첫째자리 반올림하여 평형 매핑 유사성 강화)
    df['area_grp'] = df['area_m2'].round(1)
    df['unit_id'] = df['mapped_region'] + "_" + df['단지명'] + "_" + df['area_grp'].astype(str)
    
    # 하락장 분석 기간 필터링: 2021년 1월 ~ 2023년 12월
    analysis_period = df[(df['deal_ym'] >= 202101) & (df['deal_ym'] <= 202312)].copy()
    
    # 단지평형(unit_id)별 2021년 고점 가격 및 2022~2023년 하락장 저점 가격 산출
    print("단지별 하락장 고점 및 저점 실거래가 산출 중...")
    peak_prices = analysis_period[analysis_period['deal_ym'] <= 202112].groupby('unit_id')['price_per_m2'].max().to_frame(name='peak_price')
    trough_prices = analysis_period[analysis_period['deal_ym'] >= 202206].groupby('unit_id')['price_per_m2'].min().to_frame(name='trough_price')
    
    # 결합
    mdd_df = peak_prices.join(trough_prices, how='inner')
    
    # 2. 고점 대비 최대 하락률 (MDD) 계산
    # MDD = (저점 - 고점) / 고점 (음수값이며, 0에 가까울수록 하락폭이 작아 가격 방어가 우수한 것)
    mdd_df['mdd'] = (mdd_df['trough_price'] - mdd_df['peak_price']) / mdd_df['peak_price']
    
    # 이상거래에 의한 왜곡 방지를 위해 비현실적인 특수 가격 변동 필터링 (-70% ~ 0% 범위만 정상으로 인정)
    mdd_df = mdd_df[(mdd_df['mdd'] < 0) & (mdd_df['mdd'] > -0.70)]
    
    # 3. 설명변수 및 단지별 통제변수 결합
    unit_features = analysis_period.groupby('unit_id').agg({
        'accessibility_index': 'first',
        'is_major_brand': 'first',
        'age': 'mean',
        'floor': 'mean',
        'area_grp': 'first'
    })
    
    regression_df = mdd_df.join(unit_features, how='inner').reset_index()
    print(f"MDD 분석 대상 유효 샘플 수: {len(regression_df):,}개 단지-평형군")
    
    # 비대칭성에 의한 자연로그 변환
    regression_df['log_acc'] = np.log(regression_df['accessibility_index'])
    
    # 4. OLS 다중회귀분석 실행
    # 종속변수: mdd (하락장 최대 낙폭)
    # 독립변수: log_acc (일자리 접근성 지수)
    # 통제변수: area_grp (면적), floor (평균 층수), age (평균 연식), is_major_brand (브랜드)
    formula = 'mdd ~ log_acc + area_grp + floor + age + is_major_brand'
    
    print(f"적용 공식: {formula}")
    model = smf.ols(formula=formula, data=regression_df)
    results = model.fit()
    
    # 5. 결과 저장
    output_dir = 'docs/modeling_results'
    os.makedirs(output_dir, exist_ok=True)
    
    summary_txt = results.summary().as_text()
    summary_path = os.path.join(output_dir, 'ols_mdd_summary.txt')
    
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(summary_txt)
        
    print(f"OLS MDD Summary가 저장되었습니다: {summary_path}")
    print("\n--- OLS MDD 핵심 결과 ---")
    print(f"R-squared: {results.rsquared:.4f}")
    
    p_val_df = results.pvalues.to_frame(name='p_value')
    coef_df = results.params.to_frame(name='coef')
    t_val_df = results.tvalues.to_frame(name='t_value')
    joined_results = coef_df.join(t_val_df).join(p_val_df)
    
    print("계수(Coefficients) 및 P-value:")
    print(joined_results)
    
    # 6. 시각화를 위한 중간 데이터 저장 (mdd_regression_final.csv)
    mdd_final_path = 'data/processed/gravity_model/mdd_regression_final.csv'
    regression_df.to_csv(mdd_final_path, index=False, encoding='utf-8-sig')
    print(f"MDD 시각화용 최종 데이터 저장 완료: {mdd_final_path}")

if __name__ == '__main__':
    main()
