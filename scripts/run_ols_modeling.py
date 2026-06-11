import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import os

def main():
    print("OLS 3대 입지 엔진 순차 모델링 시작...")
    
    # 데이터 로드
    data_path = 'data/processed/gravity_model/gravity_model_master.csv'
    if not os.path.exists(data_path):
        print(f"Error: {data_path} 를 찾을 수 없습니다.")
        return
        
    df = pd.read_csv(data_path)
    print(f"원본 마스터 데이터 크기: {df.shape}")
    
    # 1. 결측치 제거
    target_cols = ['price_per_m2', 'job_gravity_t', 'job_gravity_c', 'school_gravity', 'transit_gravity', 'area_m2', 'floor', 'age', 'is_major_brand']
    df = df.dropna(subset=target_cols)
    print(f"결측치 제거 후 데이터 크기: {df.shape}")
    
    # 2. 극단치(이상치) 제거 (상/하위 1% 제거) - 모델 안정성 확보
    price_low = df['price_per_m2'].quantile(0.01)
    price_high = df['price_per_m2'].quantile(0.99)
    
    # 중력 지수들도 하위/상위 1% 극단치 클리닝
    df = df[
        (df['price_per_m2'] >= price_low) & (df['price_per_m2'] <= price_high) &
        (df['job_gravity_t'] > 0) & (df['job_gravity_c'] > 0) &
        (df['school_gravity'] > 0) & (df['transit_gravity'] > 0)
    ]
    print(f"이상치 및 비정상 지수 제거 후 데이터 크기: {df.shape}")
    
    # 3. 비대칭성에 따른 로그 변환
    df['log_price'] = np.log(df['price_per_m2'])
    df['log_acc'] = np.log(df['accessibility_index'])
    df['log_job_t'] = np.log(df['job_gravity_t'])
    df['log_job_c'] = np.log(df['job_gravity_c'])
    df['log_school'] = np.log(df['school_gravity'])
    df['log_transit'] = np.log(df['transit_gravity'])
    
    # 4. 4단계 순차 OLS + 자가용 모형 실행
    models = {
        "Model 1 (직주 단독)": 'log_price ~ log_job_t + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)',
        "Model 2 (학군 단독)": 'log_price ~ log_school + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)',
        "Model 3 (교통 단독)": 'log_price ~ log_transit + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)',
        "Model 4 (통합 대중교통)": 'log_price ~ log_job_t + log_school + log_transit + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)',
        "Model 5 (통합 자가용)": 'log_price ~ log_job_c + log_school + log_transit + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)'
    }
    
    output_dir = 'docs/modeling_results'
    os.makedirs(output_dir, exist_ok=True)
    
    summary_txt_path = os.path.join(output_dir, 'ols_summary.txt')
    
    with open(summary_txt_path, 'w', encoding='utf-8') as f:
        f.write("==================================================\n")
        f.write("    수도권 3대 입지 엔진 OLS 회귀분석 최종 결과 보고서\n")
        f.write("==================================================\n\n")
        
        for name, formula in models.items():
            print(f"-> {name} 적합 중...")
            model = smf.ols(formula=formula, data=df)
            results = model.fit()
            
            f.write(f"### {name} ###\n")
            f.write(f"Formula: {formula}\n")
            f.write(f"R-squared: {results.rsquared:.6f} | Adj. R-squared: {results.rsquared_adj:.6f}\n")
            f.write(f"AIC: {results.aic:.2f} | BIC: {results.bic:.2f}\n")
            f.write("Coefficients:\n")
            
            # deal_ym 더미 변수를 제외한 변수만 깔끔하게 파일에 출력
            params = results.params
            pvalues = results.pvalues
            for var in params.index:
                if 'deal_ym' not in var:
                    f.write(f"  {var:<20}: Coef = {params[var]:>+9.4f} (p-value = {pvalues[var]:.4e})\n")
            f.write("\n" + "="*80 + "\n\n")
            
            # 터미널용 간략 정보 출력
            print(f"   R2: {results.rsquared:.4f} | AIC: {results.aic:.1f}")
            
    print(f"\n모든 OLS 회귀 결과 요약이 저장되었습니다: {summary_txt_path}")
    
    # 5. 시각화용 최종 데이터셋 저장
    final_data_path = 'data/processed/gravity_model/ols_final_data.csv'
    df.to_csv(final_data_path, index=False, encoding='utf-8-sig')
    print(f"시각화용 최종 데이터가 저장되었습니다: {final_data_path}")
    
    # 6. 산점도용 단지별/평형별/연도별 집계 데이터 생성 (Two-track 접근)
    if 'deal_year' not in df.columns:
        df['deal_year'] = pd.to_numeric(df['deal_ym'].astype(str).str[:4], errors='coerce')
        
    agg_df = df.groupby(['mapped_region', '단지명', 'area_m2', 'deal_year', 'is_major_brand']).agg({
        'price_per_m2': 'mean',
        'accessibility_index': 'first',
        'job_gravity_t': 'first',
        'job_gravity_c': 'first',
        'school_gravity': 'first',
        'transit_gravity': 'first',
        'floor': 'mean',
        'age': 'mean'
    }).reset_index()
    
    agg_df['log_price'] = np.log(agg_df['price_per_m2'])
    agg_df['log_acc'] = np.log(agg_df['accessibility_index'])
    agg_df['log_job_t'] = np.log(agg_df['job_gravity_t'])
    agg_df['log_job_c'] = np.log(agg_df['job_gravity_c'])
    agg_df['log_school'] = np.log(agg_df['school_gravity'])
    agg_df['log_transit'] = np.log(agg_df['transit_gravity'])
    
    agg_data_path = 'data/processed/gravity_model/ols_visualization_aggregated.csv'
    agg_df.to_csv(agg_data_path, index=False, encoding='utf-8-sig')
    print(f"시각화용 단지/평형/연도별 집계 데이터가 저장되었습니다: {agg_data_path} (크기: {agg_df.shape})")

if __name__ == '__main__':
    main()
