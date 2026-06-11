import os
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf

def main():
    print("시간 더미(Time Dummy) 통제 모델의 실증 테스트 시작...")
    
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
    train_df = df[df['deal_year'] <= 2025].copy()
    test_df = df[df['deal_year'] == 2026].copy()
    
    # -----------------------------------------------------------------
    # 모델 A: 시간 더미(C(deal_ym))를 제거한 '순수 입지/주거 스펙 모델'
    # -----------------------------------------------------------------
    formula_no_time = 'log_price ~ log_acc + area_m2 + floor + age + np.square(age) + is_major_brand'
    print(f"\n[모델 A - 시간 더미 없음] OLS 적합 중...")
    model_a = smf.ols(formula=formula_no_time, data=train_df)
    results_a = model_a.fit()
    
    # Train In-sample R2
    train_r2_a = results_a.rsquared
    
    # Test Out-of-sample R2 (시간 더미가 없으므로 statsmodels의 predict()가 에러 없이 그대로 작동!)
    test_df['pred_log_price_a'] = results_a.predict(test_df)
    
    y_test = test_df['log_price']
    y_pred_a = test_df['pred_log_price_a']
    
    ss_res_a = np.sum((y_test - y_pred_a) ** 2)
    ss_tot_a = np.sum((y_test - np.mean(y_test)) ** 2)
    test_r2_a = 1 - (ss_res_a / ss_tot_a)
    
    rmse_a = np.sqrt(np.mean((y_test - y_pred_a) ** 2))
    mae_a = np.mean(np.abs(y_test - y_pred_a))
    
    # -----------------------------------------------------------------
    # 모델 B: 시간 더미(C(deal_ym))를 포함한 모델 (기존 모델)
    # -----------------------------------------------------------------
    formula_with_time = 'log_price ~ log_acc + area_m2 + floor + age + np.square(age) + is_major_brand + C(deal_ym)'
    print(f"[모델 B - 시간 더미 포함] OLS 적합 중...")
    model_b = smf.ols(formula=formula_with_time, data=train_df)
    results_b = model_b.fit()
    
    train_r2_b = results_b.rsquared
    
    # 202512 시점 더미 적용하여 예측 (이전 run_ols_validation_2026.py와 동일 로직)
    params_b = results_b.params.to_dict()
    test_df['pred_log_price_b'] = (
        params_b['Intercept'] +
        test_df['log_acc'] * params_b.get('log_acc', 0.0) +
        test_df['area_m2'] * params_b.get('area_m2', 0.0) +
        test_df['floor'] * params_b.get('floor', 0.0) +
        test_df['age'] * params_b.get('age', 0.0) +
        np.square(test_df['age']) * params_b.get('np.square(age)', 0.0) +
        test_df['is_major_brand'] * params_b.get('is_major_brand', 0.0)
    )
    deal_ym_cols = [col for col in params_b.keys() if 'C(deal_ym)' in col]
    latest_ym_col = sorted(deal_ym_cols)[-1] if deal_ym_cols else None
    latest_ym_coef = params_b[latest_ym_col] if latest_ym_col else 0.0
    test_df['pred_log_price_b'] += latest_ym_coef
    
    y_pred_b = test_df['pred_log_price_b']
    ss_res_b = np.sum((y_test - y_pred_b) ** 2)
    test_r2_b = 1 - (ss_res_b / ss_tot_a)
    
    rmse_b = np.sqrt(np.mean((y_test - y_pred_b) ** 2))
    mae_b = np.mean(np.abs(y_test - y_pred_b))
    
    print("\n=======================================================")
    print("           실증 데이터 검증 결과 (비교)")
    print("=======================================================")
    print(f"구분                     모델 A (시간더미 없음)   모델 B (시간더미 포함)")
    print("-------------------------------------------------------")
    print(f"Train R² (설명력)         {train_r2_a:>19.4%}   {train_r2_b:>19.4%}")
    print(f"Test R² (외삽 설명력)      {test_r2_a:>19.4%}   {test_r2_b:>19.4%}")
    print(f"Test RMSE                {rmse_a:>19.4f}   {rmse_b:>19.4f}")
    print(f"Test MAE                 {mae_a:>19.4f}   {mae_b:>19.4f}")
    print(f"Train log_acc 계수       {results_a.params.get('log_acc', 0.0):>+19.4f}   {results_b.params.get('log_acc', 0.0):>+19.4f}")
    print("=======================================================")
    
    # 2026년 단독 모델 (시간 더미 없음)과의 비교용 계수
    print("\n[비교용] 2026년 단독 모델 (시간 더미 없음) OLS 적합 중...")
    model_2026 = smf.ols(formula=formula_no_time, data=test_df)
    results_2026 = model_2026.fit()
    print(f"2026년 단독 모델 log_acc 계수: {results_2026.params.get('log_acc', 0.0):+.4f}")
    print(f"2026년 단독 모델 Train R²: {results_2026.rsquared:.4%}")

if __name__ == '__main__':
    main()
