import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import os

def main():
    print("2단계 잔차 회귀분석 시작...")
    
    # 데이터 로드
    data_path = 'data/processed/gravity_model/gravity_model_master.csv'
    if not os.path.exists(data_path):
        print(f"Error: {data_path} 를 찾을 수 없습니다.")
        return
        
    df = pd.read_csv(data_path)
    print(f"원본 데이터 크기: {df.shape}")
    
    # 1. 결측치 제거
    target_cols = ['price_per_m2', 'job_gravity_t', 'school_gravity', 'transit_gravity', 'area_m2', 'floor', 'age', 'is_major_brand']
    df = df.dropna(subset=target_cols)
    
    # 2. 극단치(이상치) 제거 (상/하위 1% 제거) - 모델 안정성
    price_low = df['price_per_m2'].quantile(0.01)
    price_high = df['price_per_m2'].quantile(0.99)
    
    df = df[
        (df['price_per_m2'] >= price_low) & (df['price_per_m2'] <= price_high) &
        (df['job_gravity_t'] > 0) & (df['school_gravity'] > 0) & (df['transit_gravity'] > 0)
    ]
    print(f"이상치 제거 후 데이터 크기: {df.shape}")
    
    # 3. 로그 변환
    df['log_price'] = np.log(df['price_per_m2'])
    df['log_job_t'] = np.log(df['job_gravity_t'])
    df['log_school'] = np.log(df['school_gravity'])
    df['log_transit'] = np.log(df['transit_gravity'])
    
    # ----------------------------------------------------
    # [1단계 OLS: 공간/시간 고정효과 분리]
    # 종속변수: log_price
    # 독립변수: C(sgg) [시군구 더미] + C(deal_ym) [년월 더미]
    # ----------------------------------------------------
    print("1단계 OLS 수행 중 (C(sgg) + C(deal_ym) 공간/시간 고정효과 분리)...")
    stage1_formula = 'log_price ~ C(sgg) + C(deal_ym)'
    model1 = smf.ols(formula=stage1_formula, data=df)
    results1 = model1.fit()
    
    # 잔차(Residual) 추출
    df['residual_price'] = results1.resid
    print(f"1단계 회귀결과 R-squared (구/월 더미의 총 설명력): {results1.rsquared:.4f}")
    
    # ----------------------------------------------------
    # [2단계 OLS: 순수 입지 가치 추정]
    # 종속변수: residual_price (자치구 고유 인프라 및 월별 거시 충격이 제로가 된 잔차 가격)
    # 독립변수: log_job_t + log_school + log_transit + area_m2 + floor + age + np.square(age) + is_major_brand
    # ----------------------------------------------------
    print("2단계 OLS 수행 중 (3대 입지 엔진 및 통제변수들 투입)...")
    stage2_formula = 'residual_price ~ log_job_t + log_school + log_transit + area_m2 + floor + age + np.square(age) + is_major_brand'
    model2 = smf.ols(formula=stage2_formula, data=df)
    results2 = model2.fit()
    
    # 결과 저장
    output_dir = 'docs/modeling_results'
    os.makedirs(output_dir, exist_ok=True)
    
    summary_txt = results2.summary().as_text()
    summary_path = os.path.join(output_dir, 'ols_2stage_summary.txt')
    
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(summary_txt)
        
    print(f"2단계 회귀결과 Summary 저장 완료: {summary_path}")
    print("\n--- 2단계 잔차 OLS 결과 요약 ---")
    print(f"Residual R-squared (2단계 변수들의 추가 설명력): {results2.rsquared:.4f}")
    print(f"일자리 접근성 (log_job_t) 계수: {results2.params['log_job_t']:.4f}")
    print(f"일자리 접근성 (log_job_t) P-value: {results2.pvalues['log_job_t']:.4e}")
    
    # 주요 변수들 출력
    params_df = results2.params.to_frame(name='coef')
    pvals_df = results2.pvalues.to_frame(name='p_value')
    summary_df = params_df.join(pvals_df)
    print("\n2단계 회귀 계수 테이블:")
    print(summary_df)

if __name__ == '__main__':
    main()
