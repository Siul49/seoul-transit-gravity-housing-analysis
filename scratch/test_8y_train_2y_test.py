import os
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf

def main():
    print("8년 학습 (2015~2022) 및 2년 테스트 (2023~2024) OLS 시계열 검증 시작...")
    
    # 데이터 로드
    data_path = 'data/processed/gravity_model/gravity_model_master.csv'
    df = pd.read_csv(data_path)
    
    # 결측치 및 이상치 정제 (동일 조건)
    df = df.dropna(subset=['price_per_m2', 'accessibility_index', 'area_m2', 'floor', 'age', 'is_major_brand'])
    price_low = df['price_per_m2'].quantile(0.01)
    price_high = df['price_per_m2'].quantile(0.99)
    acc_low = df['accessibility_index'].quantile(0.01)
    acc_high = df['accessibility_index'].quantile(0.99)
    
    df = df[
        (df['price_per_m2'] >= price_low) & (df['price_per_m2'] <= price_high) &
        (df['accessibility_index'] >= acc_low) & (df['accessibility_index'] <= acc_high)
    ].copy()
    
    df['log_price'] = np.log(df['price_per_m2'])
    df['log_acc'] = np.log(df['accessibility_index'])
    
    df['deal_year'] = pd.to_numeric(df['deal_ym'].astype(str).str[:4], errors='coerce')
    
    # 8년 Train (2015~2022), 2년 Test (2023~2024) 분할
    train_df = df[(df['deal_year'] >= 2015) & (df['deal_year'] <= 2022)].copy()
    test_df = df[(df['deal_year'] >= 2023) & (df['deal_year'] <= 2024)].copy()
    
    print(f"학습 데이터(Train, 2015-2022) 크기: {len(train_df):,} 건")
    print(f"테스트 데이터(Test, 2023-2024) 크기: {len(test_df):,} 건")
    
    # Train OLS 모델 피팅
    formula = 'log_price ~ log_acc + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)'
    print("\nTrain OLS 모델 적합 중...")
    results = smf.ols(formula=formula, data=train_df).fit()
    
    # Test 예측 연산
    params = results.params.to_dict()
    
    # 기초 가치 예측 결합
    test_df['pred_log_price'] = (
        params['Intercept'] +
        test_df['log_acc'] * params.get('log_acc', 0.0) +
        test_df['area_m2'] * params.get('area_m2', 0.0) +
        test_df['floor'] * params.get('floor', 0.0) +
        test_df['age'] * params.get('age', 0.0) +
        np.square(test_df['age']) * params.get('np.square(age)', 0.0) +
        test_df['is_major_brand'] * params.get('is_major_brand', 0.0)
    )
    
    # 시간 고정 효과 더미의 처리: 학습 기간 중 가장 최신 시점(2022년 12월)의 시간 효과를 대입
    deal_ym_cols = [col for col in params.keys() if 'C(deal_ym)' in col]
    latest_ym_col = sorted(deal_ym_cols)[-1] if deal_ym_cols else None
    latest_ym_coef = params[latest_ym_col] if latest_ym_col else 0.0
    
    test_df['pred_log_price'] += latest_ym_coef
    
    # 외삽 평가 지표 (Out-of-sample)
    y_test = test_df['log_price']
    y_pred = test_df['pred_log_price']
    
    ss_res = np.sum((y_test - y_pred) ** 2)
    ss_tot = np.sum((y_test - np.mean(y_test)) ** 2)
    test_r2 = 1 - (ss_res / ss_tot)
    
    rmse = np.sqrt(np.mean((y_test - y_pred) ** 2))
    mae = np.mean(np.abs(y_test - y_pred))
    
    # -------------------------------------------------------------
    # 비교군: 2023~2024년 데이터만 단독으로 피팅했을 때의 결과 산출
    # -------------------------------------------------------------
    print("Test 데이터(2023-2024 단독) 독립 OLS 적합 중...")
    test_results = smf.ols(formula=formula, data=test_df).fit()
    test_params = test_results.params.to_dict()
    
    print("\n=======================================================")
    print("      8년 학습 / 2년 테스트 OLS 시계열 검증 결과")
    print("=======================================================")
    print(f"Train R² (2015-2022 설명력):  {results.rsquared:.4%}")
    print(f"Test R²  (2023-2024 외삽설명): {test_r2:.4%}")
    print(f"Test RMSE (평균 오차 크기):   {rmse:.4f}")
    print(f"Test MAE  (평균 절대 오차):   {mae:.4f}")
    print("-------------------------------------------------------")
    print(f"Train log_acc 계수 (15-22):   {params.get('log_acc', 0.0):+.4f}")
    print(f"Test log_acc 계수  (23-24):   {test_params.get('log_acc', 0.0):+.4f}")
    print(f"계수 편차 (Gap):              {abs(params.get('log_acc', 0.0) - test_params.get('log_acc', 0.0)):.4f}")
    print("=======================================================")
    
    # 23-24년 단독 모델의 R²
    print(f"2023-2024 단독 학습 모델의 R²:  {test_results.rsquared:.4%}")
    print(f"격차 한계치 비교 (Test R² vs 단독 R²): 단독 {test_results.rsquared:.2%} 대비 외삽 {test_r2:.2%} (편차: {test_results.rsquared - test_r2:.2%}p)")

if __name__ == '__main__':
    main()
