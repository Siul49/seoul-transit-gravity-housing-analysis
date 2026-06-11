import os
import sys
import time
import subprocess
import pandas as pd
import numpy as np
from pathlib import Path

# Add scripts directory to path to import STATIONS_MAPPING
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "scripts"))
from collect_travel_time_naver_v4 import STATIONS_MAPPING

MATRIX_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_travel_time_matrix_naver_v4.csv"

def get_unique_stations():
    stations = set()
    for s_list in STATIONS_MAPPING.values():
        stations.update(s_list)
    return stations

def check_completion():
    if not os.path.exists(MATRIX_PATH):
        return False, 0, []
        
    try:
        df = pd.read_csv(MATRIX_PATH)
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return False, 0, []
        
    unique_target_stations = get_unique_stations()
    collected_stations = set(df["representative_station"].dropna().unique())
    
    # Check if all target stations are in collected_stations
    missing_stations = unique_target_stations - collected_stations
    
    # Also check if there are any NaNs in the columns for the collected stations
    columns_to_check = [
        "GBD_T", "GBD_C", "YBD_T", "YBD_C", "CBD_T", "CBD_C", "BBD_T", "BBD_C",
        "대치_T", "목동_T", "중계_T", "평촌_T", "서울역_T", "왕십리_T", "공덕_T", "사당_T"
    ]
    
    incomplete_stations = []
    for _, row in df.iterrows():
        station = row["representative_station"]
        if station not in unique_target_stations:
            continue
        is_nan = False
        for col in columns_to_check:
            if col not in df.columns or pd.isna(row[col]) or np.isnan(row[col]):
                is_nan = True
                break
        if is_nan:
            incomplete_stations.append(station)
            
    all_incomplete = list(missing_stations) + incomplete_stations
    total_target = len(unique_target_stations)
    completed_count = total_target - len(all_incomplete)
    
    return len(all_incomplete) == 0, completed_count, all_incomplete

def run_command(cmd, desc):
    print(f"\n==================================================")
    print(f"Executing: {desc}")
    print(f"Command: {cmd}")
    print(f"==================================================")
    start_time = time.time()
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8', errors='replace')
    elapsed = time.time() - start_time
    
    print(res.stdout)
    if res.stderr:
        print("--- STDERR ---")
        print(res.stderr)
        
    if res.returncode != 0:
        print(f"[Error] Command failed with exit code {res.returncode}")
        return False
    print(f"[Success] Completed in {elapsed:.2f} seconds")
    return True

def main():
    print("==================================================")
    print("수도권 부동산 프로젝트 자동화 모니터 및 모델링 파이프라인")
    print("==================================================")
    
    while True:
        completed, cnt, missing = check_completion()
        total_target = len(get_unique_stations())
        print(f"Progress check: {cnt} / {total_target} stations collected (Remaining: {len(missing)}).")
        
        if completed:
            print("\nAll travel time data successfully collected!")
            break
            
        print("Still collecting. Waiting 45 seconds before next check...")
        time.sleep(45)
        
    # Execute Pipeline
    steps = [
        ("python scripts/build_master_dataset.py", "10개년 마스터 데이터셋 구축"),
        ("python scripts/build_master_dataset_20y.py", "20개년 마스터 데이터셋 구축"),
        ("python scripts/run_ols_modeling.py", "OLS 3대 입지 엔진 순차 모델링"),
        ("python scripts/run_gam_modeling.py", "GAM (일반화가산모형) 모델링"),
        ("python scripts/run_ols_validation_2026.py", "2026년 시계열 분리 OLS 검증"),
        ("python scripts/run_gam_mdd_20y.py", "20개년 2단계 잔차회귀 GAM (GAM-MDD) 모델링"),
        ("python scripts/run_mdd_modeling.py", "가설 2 (하락장 MDD 및 회복탄력성) 공식 OLS 모델링"),
        ("python scripts/run_lightgbm_modeling.py", "LightGBM 모델링"),
        ("python scripts/generate_presentation_plots.py", "발표용 시각화 차트 생성")
    ]
    
    for cmd, desc in steps:
        success = run_command(cmd, desc)
        if not success:
            print(f"\n[CRITICAL] Pipeline halted at step: {desc}")
            return
            
    print("\n==================================================")
    print("모든 파이프라인 단계 성공적으로 완료!")
    print("==================================================")
    
    # Print OLS Summary
    ols_summary_path = ROOT / "docs" / "modeling_results" / "ols_summary.txt"
    if os.path.exists(ols_summary_path):
        print("\n<<< OLS MODELING SUMMARY >>>")
        with open(ols_summary_path, "r", encoding="utf-8") as f:
            print(f.read())
            
    # Print GAM Summary
    gam_summary_path = ROOT / "docs" / "modeling_results" / "gam_summary.txt"
    if os.path.exists(gam_summary_path):
        print("\n<<< GAM MODELING SUMMARY >>>")
        with open(gam_summary_path, "r", encoding="utf-8") as f:
            print(f.read())

    # Print GAM-MDD Summary
    gam_mdd_summary_path = ROOT / "docs" / "modeling_results" / "gam_mdd_20y_summary.txt"
    if os.path.exists(gam_mdd_summary_path):
        print("\n<<< GAM-MDD 20Y SUMMARY >>>")
        with open(gam_mdd_summary_path, "r", encoding="utf-8") as f:
            print(f.read())

    # Print LightGBM Summary
    lgb_summary_path = ROOT / "docs" / "modeling_results" / "lightgbm_summary.txt"
    if os.path.exists(lgb_summary_path):
        print("\n<<< LIGHTGBM MODELING SUMMARY >>>")
        with open(lgb_summary_path, "r", encoding="utf-8") as f:
            print(f.read())

if __name__ == "__main__":
    main()
