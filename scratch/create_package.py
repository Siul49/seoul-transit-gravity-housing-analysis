import os
import shutil
import zipfile
from pathlib import Path

def create_package():
    # 1. Paths Setup
    ROOT = Path("c:/Users/kksu1/Documents/데사")
    PACKAGE_NAME = "일자리_중력_및_대중교통_실증_분석"
    PKG_DIR = ROOT / PACKAGE_NAME
    
    # Clean previous package directory if exists
    if PKG_DIR.exists():
        shutil.rmtree(PKG_DIR)
    
    # Subdirectories
    SCRIPTS_DIR = PKG_DIR / "scripts"
    DATA_DIR = PKG_DIR / "data" / "processed"
    OUTPUTS_DIR = PKG_DIR / "outputs" / "charts"
    DOCS_DIR = PKG_DIR / "docs"
    
    # Create directories
    for d in [SCRIPTS_DIR, DATA_DIR, OUTPUTS_DIR, DOCS_DIR]:
        d.mkdir(parents=True, exist_ok=True)
        
    print("Package directory structure created.")
    
    # 2. Copy scripts
    scripts_to_copy = [
        "build_master_dataset.py",
        "run_ols_modeling.py",
        "run_gam_modeling.py",
        "run_ablation_study.py",
        "run_2stage_regression.py",
        "calc_travel_time_matrix.py",
        "collect_travel_time_naver_v4.py"
    ]
    for script in scripts_to_copy:
        src = ROOT / "scripts" / script
        if src.exists():
            shutil.copy2(src, SCRIPTS_DIR / script)
            print(f"Copied script: {script}")
        else:
            print(f"Warning: Script {script} not found!")

    # 3. Copy data
    data_to_copy = [
        "job_gravity_constants.json",
        "subway_travel_time_matrix_naver_v4.csv",
        "ols_visualization_aggregated.csv",
        "subway_station_coords.csv",
        "subway_link_time.csv"
    ]
    for data in data_to_copy:
        src = ROOT / "data" / "processed" / "gravity_model" / data
        if src.exists():
            shutil.copy2(src, DATA_DIR / data)
            print(f"Copied data: {data}")
        else:
            print(f"Warning: Data {data} not found!")
            
    # 4. Copy outputs (charts)
    charts_to_copy = {
        "1_distribution_skewness.png": "1_distribution_skewness.png",
        "2_scatter_log_relationship.png": "2_scatter_log_relationship.png",
        "3_correlation_heatmap.png": "3_correlation_heatmap.png",
        "4_coefficient_forest_plot.png": "4_coefficient_forest_plot.png",
        "5_accessibility_ranking.png": "5_accessibility_ranking.png",
        "6_job_districts_value.png": "6_job_districts_value.png",
        "7_mdd_coefficient_plot.png": "7_mdd_coefficient_plot.png"
    }
    for src_name, dest_name in charts_to_copy.items():
        src = ROOT / "docs" / "images" / src_name
        if src.exists():
            shutil.copy2(src, OUTPUTS_DIR / dest_name)
            print(f"Copied chart: {src_name}")
        else:
            print(f"Warning: Chart {src_name} not found!")

    # 5. Copy docs
    docs_to_copy = [
        "01_최종_구현_계획서(OLS_실증분석).md",
        "02_기획_진화_히스토리_로그.md",
        "03_최종_기획_및_분석_설계_고민_정리.md",
        "04_데이터_전처리_및_최단경로_명세서.md",
        "07_분석_비판_및_보완_대안_보고서.md",
        "07_분석_한계점_및_고도화_보고서.md",
        "프로젝트_방향_및_분석계획_요약.md"
    ]
    for doc in docs_to_copy:
        src = ROOT / "docs" / doc
        if src.exists():
            shutil.copy2(src, DOCS_DIR / doc)
            print(f"Copied doc: {doc}")
        else:
            print(f"Warning: Doc {doc} not found!")

    # 6. Create README.md at package root
    readme_content = """# 수도권 일자리 중력 및 대중교통 실증 분석 산출물 안내

## 분석 개요

본 프로젝트는 수도권 부동산 가격 흐름을 지배하는 '양질의 일자리(중력)'와 그 전파 경로인 '대중교통 네트워크 접근성'이 아파트 절대 시세 및 하락장 회복탄력성(MDD)에 미치는 영향을 계량적으로 실증한 작업공간입니다.
다운로드 폴더의 1차 추정 시뮬레이션을 발전시켜, 네이버 지도 API 기반 실측 소요시간 및 70만 건 이상의 대규모 실거래가 데이터를 결합한 통합 3대 입지 엔진(직주근접, 학군, 교통) 회귀분석 모델을 구현했습니다.

## 폴더 구조

```text
일자리_중력_및_대중교통_실증_분석/
  ├── scripts/
  │     ├── build_master_dataset.py          (실거래가와 중력 지수 매핑 및 마스터 구축)
  │     ├── run_ols_modeling.py              (OLS 다중회귀 분석 모델 실행)
  │     ├── run_gam_modeling.py              (GAM 비선형 다차원 모델 실행)
  │     ├── run_ablation_study.py            (변수 기여도 평가 및 절제 연구)
  │     ├── run_2stage_regression.py         (2단계 이중선택 회귀분석)
  │     ├── calc_travel_time_matrix.py       (대중교통 최소 소요시간 매트릭스 가공)
  │     └── collect_travel_time_naver_v4.py  (네이버 지도 API 최단경로 실측수집기)
  ├── data/
  │     └── processed/
  │           ├── job_gravity_constants.json           (4대 권역별 원천징수 근로소득 질량 상수)
  │           ├── subway_travel_time_matrix_naver_v4.csv(52개 주거지별 실측 소요시간 매트릭스)
  │           ├── ols_visualization_aggregated.csv    (시각화용 행정동 단위 집계 데이터)
  │           ├── subway_station_coords.csv            (역 위치 좌표 데이터)
  │           └── subway_link_time.csv                 (역 간 네트워크 링크 소요시간)
  ├── outputs/
  │     └── charts/
  │           ├── 1_distribution_skewness.png          (실거래가 왜도 분포도)
  │           ├── 2_scatter_log_relationship.png       (중력 지수 vs 로그 실거래가 산점도)
  │           ├── 3_correlation_heatmap.png            (변수 간 상관관계 히트맵)
  │           ├── 4_coefficient_forest_plot.png        (OLS 회귀 계수 포레스트 플롯)
  │           ├── 5_accessibility_ranking.png          (교통 허브 중심성 랭킹 차트)
  │           ├── 6_job_districts_value.png            (업무지구별 소득 질량 시각화)
  │           └── 7_mdd_coefficient_plot.png           (하락장 MDD 회복탄력성 회귀 계수)
  └── docs/
        ├── 01_최종_구현_계획서(OLS_실증분석).md     (프로젝트 최종 연구 설계서)
        ├── 02_기획_진화_히스토리_로그.md           (프로젝트 기획 변경 이력)
        ├── 03_최종_기획_및_분석_설계_고민_정리.md   (데이터 가공 및 설계 고민 분석)
        ├── 04_데이터_전처리_및_최단경로_명세서.md   (네이버 API 수집 및 전처리 기술 명세)
        ├── 07_분석_비판_및_보완_대안_보고서.md     (통계적 한계점 및 보완 대안서)
        ├── 07_분석_한계점_및_고도화_보고서.md       (추가 고도화 설계 방안 보고서)
        └── 프로젝트_방향_및_분석계획_요약.md       (입지 분석 설계 핵심 요약)
```

## 주요 성과 및 해석
1. **네이버 API 실측**: 기존 다익스트라(Dijkstra) 기반의 노선 단절 오차를 극복하고, 네이버 지도 API를 활용해 실제 대중교통 배차간격과 도보 환승을 반영한 정교한 소요시간을 활용했습니다.
2. **다중회귀모델 설명력**: 가격을 단독 설명하는 모델에서 탈피하여 직주근접, 학군 접근성, 교통 중심지 접근성을 동시에 통제한 결과 통합 회귀 모형의 설명력($R^2$)을 **65%** 수준으로 확보했습니다.
3. **하락장 회복탄력성(MDD) 검증**: 일자리 접근성이 뛰어난 지역일수록 하락장에서의 가격 변동 폭이 적고 빠르게 회복(MDD 방어)함을 실증 데이터로 규명했습니다.
"""
    
    with open(PKG_DIR / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    print("README.md created.")

    # 6. Create Zip file
    ZIP_PATH = ROOT / f"{PACKAGE_NAME}.zip"
    print(f"Creating zip file: {ZIP_PATH}")
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PKG_DIR):
            for file in files:
                file_path = Path(root) / file
                archive_name = file_path.relative_to(PKG_DIR.parent)
                zf.write(file_path, archive_name)
                
    print(f"Zip file successfully created: {ZIP_PATH}")
    
    # 7. Clean up pkg directory
    shutil.rmtree(PKG_DIR)
    print("Temporary package directory cleaned up.")

if __name__ == "__main__":
    create_package()
