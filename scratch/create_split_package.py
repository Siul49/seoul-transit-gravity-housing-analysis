import os
import shutil
import zipfile
from pathlib import Path

def create_split_package():
    # 1. Paths Setup
    ROOT = Path("c:/Users/kksu1/Documents/데사")
    PACKAGE_NAME = "일자리_중력_및_대중교통_실증_분석_최종본"
    PKG_DIR = ROOT / PACKAGE_NAME
    
    # Clean previous package directory if exists
    if PKG_DIR.exists():
        shutil.rmtree(PKG_DIR)
        
    # Directories for 01 (Actual Analysis)
    ACTUAL_DIR = PKG_DIR / "01_실제_수행_분석"
    ACTUAL_SCRIPTS = ACTUAL_DIR / "scripts"
    ACTUAL_DATA = ACTUAL_DIR / "data"
    ACTUAL_OUTPUTS = ACTUAL_DIR / "outputs"
    
    # Directories for 02 (Planning & Roadmap)
    ROADMAP_DIR = PKG_DIR / "02_기획_고민_및_고도화_로드맵"
    ROADMAP_SCRIPTS = ROADMAP_DIR / "scripts"
    ROADMAP_DOCS = ROADMAP_DIR / "docs"
    
    # Create all directories
    for d in [ACTUAL_SCRIPTS, ACTUAL_DATA, ACTUAL_OUTPUTS, ROADMAP_SCRIPTS, ROADMAP_DOCS]:
        d.mkdir(parents=True, exist_ok=True)
        
    print("Split directory structure created.")
    
    # 2. Copy to 01_실제_수행_분석 / scripts
    actual_scripts_list = [
        "build_master_dataset.py",
        "run_ols_modeling.py",
        "run_gam_modeling.py",
        "calc_travel_time_matrix.py",
        "collect_travel_time_naver_v4.py"
    ]
    for script in actual_scripts_list:
        src = ROOT / "scripts" / script
        if src.exists():
            shutil.copy2(src, ACTUAL_SCRIPTS / script)
            print(f"[01 Script] Copied {script}")
            
    # 3. Copy to 01_실제_수행_분석 / data
    actual_data_list = [
        "job_gravity_constants.json",
        "subway_travel_time_matrix_naver_v4.csv",
        "ols_visualization_aggregated.csv",
        "subway_station_coords.csv",
        "subway_link_time.csv"
    ]
    for data in actual_data_list:
        src = ROOT / "data" / "processed" / "gravity_model" / data
        if src.exists():
            shutil.copy2(src, ACTUAL_DATA / data)
            print(f"[01 Data] Copied {data}")
            
    # 4. Copy to 01_실제_수행_분석 / outputs
    actual_charts_list = [
        "1_distribution_skewness.png",
        "2_scatter_log_relationship.png",
        "3_correlation_heatmap.png",
        "4_coefficient_forest_plot.png",
        "5_accessibility_ranking.png",
        "6_job_districts_value.png",
        "7_mdd_coefficient_plot.png"
    ]
    for chart in actual_charts_list:
        src = ROOT / "docs" / "images" / chart
        if src.exists():
            shutil.copy2(src, ACTUAL_OUTPUTS / chart)
            print(f"[01 Chart] Copied {chart}")
            
    # 5. Copy to 02_기획_고민_및_고도화_로드맵 / scripts
    roadmap_scripts_list = [
        "run_ablation_study.py",
        "run_2stage_regression.py"
    ]
    for script in roadmap_scripts_list:
        src = ROOT / "scripts" / script
        if src.exists():
            shutil.copy2(src, ROADMAP_SCRIPTS / script)
            print(f"[02 Script] Copied {script}")
            
    # 6. Copy to 02_기획_고민_및_고도화_로드맵 / docs
    roadmap_docs_list = [
        "01_최종_구현_계획서(OLS_실증분석).md",
        "02_기획_진화_히스토리_로그.md",
        "03_최종_기획_및_분석_설계_고민_정리.md",
        "04_데이터_전처리_및_최단경로_명세서.md",
        "07_분석_비판_및_보완_대안_보고서.md",
        "07_분석_한계점_및_고도화_보고서.md",
        "프로젝트_방향_및_분석계획_요약.md"
    ]
    for doc in roadmap_docs_list:
        src = ROOT / "docs" / doc
        if src.exists():
            shutil.copy2(src, ROADMAP_DOCS / doc)
            print(f"[02 Doc] Copied {doc}")

    # 7. Create README.md at root
    readme_content = """# 수도권 일자리 중력 및 대중교통 실증 분석 패키지 (최종 정제본)

## 📌 패키지 구성 개요

본 패키지는 팀 파트너와 심사위원들이 분석의 실제 실행 결과와 기획적 논의 과정을 혼동하지 않도록 **두 개의 독립된 영역으로 완벽히 이원화하여 구성**했습니다.

1. **`01_실제_수행_분석`**: 
   - 현재 프로젝트에서 **실제로 실행하여 최종 결과물을 도출한 완성형 코드와 데이터, 시각화 폴더**입니다.
   - 네이버 API 기반 실측 소요시간 데이터를 생성하고, OLS 다중회귀분석과 GAM(일반화 가법 모형)을 실행하는 완성된 파이프라인으로 구성되어 있습니다.
   - **주의**: 기획 단계에서 제외하기로 합의한 **'행정동 고정효과'**와 **'LightGBM 예측 모델'**은 이 분석 파이프라인에서 전면 배제하여 순수한 모델링만 남겨두었습니다.

2. **`02_기획_고민_및_고도화_로드맵`**:
   - 주제 선정부터 최종안 확정까지의 **기획 변천사, 기획서, 전처리 명세서, 그리고 학술적 한계 및 고도화 대안을 기록한 문서집**입니다.
   - 행정동 고정효과(Dong FE)의 한계와 과적합 문제를 실증하기 위해 돌렸던 **피처 제거 실험(Ablation Study) 코드**와 다중공선성을 해결하기 위한 대안으로 제시한 **2단계 잔차회귀(2-Stage) 코드**는 기획 및 검증 자료용으로 분류하여 이 폴더에 격리해 두었습니다.

---

## 📂 상세 폴더 구조 및 파일 역할

```text
일자리_중력_및_대중교통_실증_분석_최종본/
  ├── README.md (본 안내 문서)
  │
  ├── 01_실제_수행_분석/ (★ 실제 결과물을 낸 메인 파이프라인)
  │     ├── scripts/
  │     │     ├── collect_travel_time_naver_v4.py  (네이버 지도 API 최단경로 실측수집기)
  │     │     ├── calc_travel_time_matrix.py       (대중교통 최소 소요시간 매트릭스 가공 코드)
  │     │     ├── build_master_dataset.py          (실거래가와 중력 지수 매핑 및 마스터 구축)
  │     │     ├── run_ols_modeling.py              (최종 OLS 다중회귀분석 모델 실행 코드)
  │     │     └── run_gam_modeling.py              (최종 GAM 비선형 스플라인 모델 실행 코드)
  │     ├── data/
  │     │     ├── job_gravity_constants.json       (4대 권역별 원천징수 근로소득 질량 상수)
  │     │     ├── subway_travel_time_matrix_naver_v4.csv (52개 주거지별 실측 소요시간 매트릭스)
  │     │     ├── ols_visualization_aggregated.csv (시각화용 행정동 단위 가격 집계 테이블)
  │     │     ├── subway_station_coords.csv        (지하철역 위경도 좌표 데이터)
  │     │     └── subway_link_time.csv             (역 간 최단경로 시간 가중치 데이터)
  │     └── outputs/
  │           ├── 1_distribution_skewness.png      (실거래가 변수의 왜도 분포 시각화)
  │           ├── 2_scatter_log_relationship.png   (중력 지수 vs 실거래가 산점도 및 회귀선)
  │           ├── 3_correlation_heatmap.png        (독립변수 간 다중공선성 히트맵)
  │           ├── 4_coefficient_forest_plot.png    (최종 OLS 회귀계수 포레스트 플롯)
  │           ├── 5_accessibility_ranking.png      (교통 허브 중심성 최종 랭킹 차트)
  │           ├── 6_job_districts_value.png        (업무지구별 소득 질량 통계 차트)
  │           └── 7_mdd_coefficient_plot.png       (하락장 가격 복원력 MDD OLS 회귀 계수)
  │
  └── 02_기획_고민_및_고도화_로드맵/ (★ 기획 고민 기록 및 학술적 보완 자료)
        ├── scripts/
        │     ├── run_ablation_study.py            (행정동 고정효과의 단순 공간 암기 맹점 증명 실험)
        │     └── run_2stage_regression.py         (다중공선성 극복을 위한 2단계 잔차회귀 대안 모델)
        └── docs/
              ├── 01_최종_구현_계획서(OLS_실증분석).md     (프로젝트 최종 학술 연구 설계 계획서)
              ├── 02_기획_진화_히스토리_로그.md           (상향 경로 분석에서 중력 모형으로의 전환 로그)
              ├── 03_최종_기획_및_분석_설계_고민_정리.md   (52개 상세 거점 선정 및 지리적 교집합 고민 해결)
              ├── 04_데이터_전처리_및_최단경로_명세서.md   (API 봇 방어 우회 수집 및 전처리 상세 명세)
              ├── 07_분석_비판_및_보완_대안_보고서.md     (그리드 서치, 5분 Floor, 2단계 회귀 등 비판 대안)
              ├── 07_분석_한계점_및_고도화_보고서.md       (추가 고도화 설계 방안 보고서)
              └── 프로젝트_방향_및_분석계획_요약.md       (입지 분석 설계 및 마일스톤 요약)
```

## 💡 파트너와 공유 시 핵심 설명 가이드

* **실행 결과 검증**: 실제로 돌려보고 뽑아낸 결과물이나 코드를 확인할 때는 **`01_실제_수행_분석`** 폴더만 확인하면 됩니다. 여기에 기획에서 빼기로 한 LightGBM이나 행정동 고정효과는 전혀 들어있지 않습니다.
* **보고서의 논리적 디펜스**: 왜 행정동 고정효과를 사용하지 않았는지 교수님이나 심사위원에게 설득하기 위한 근거 자료(Ablation Study) 및 기획 변경 의사결정 기록은 **`02_기획_고민_및_고도화_로드맵`**의 문서집을 참고하면 됩니다.
"""

    with open(PKG_DIR / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    print("README.md created.")

    # 8. Create Zip file
    ZIP_PATH = ROOT / f"{PACKAGE_NAME}.zip"
    print(f"Creating zip file: {ZIP_PATH}")
    with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PKG_DIR):
            for file in files:
                file_path = Path(root) / file
                archive_name = file_path.relative_to(PKG_DIR.parent)
                zf.write(file_path, archive_name)
                
    print(f"Zip file successfully created: {ZIP_PATH}")
    
    # 9. Clean up pkg directory
    shutil.rmtree(PKG_DIR)
    print("Temporary package directory cleaned up.")

if __name__ == "__main__":
    create_split_package()
