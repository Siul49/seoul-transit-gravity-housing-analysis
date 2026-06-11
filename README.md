# 수도권 일자리 중력과 대중교통 접근성 기반 주거 가격 및 회복탄력성 실증 분석
> **Empirical Analysis of Housing Prices and Resilience in Seoul Metropolitan Area based on Job Gravity and Public Transit Accessibility**

본 프로젝트는 도시경제학의 **도시 중력 모형(Gravity Model)**과 **헤도닉 가격 모형(Hedonic Pricing Model)**을 결합하여, 수도권 부동산 가격 흐름을 지배하는 3대 입지 엔진이 아파트 절대 시세 및 침체기(하락장) 회복탄력성에 미치는 영향을 계량적으로 실증 분석한 연구 프로젝트입니다.

---

## 🌟 Key Research Questions & Hypotheses
1. **일자리 접근성 (Job Gravity)**: 고소득 직장 접근성 지수가 높은 주거지일수록 ㎡당 아파트 절대 실거래가 중앙값이 유의하게 높은가?
2. **회복탄력성 (Resilience)**: 일자리 접근성이 높은 지역일수록 부동산 침체기(하락장)에서 최대 낙폭(MDD)이 낮고 직전 고점 회복 속도가 빠른가?
3. **3대 입지 엔진 누적 효과**: 가격은 단일 엔진이 아니라 **직주근접($Job\_Gravity$)**, **대표 학군지 접근성($School\_Gravity$)**, **교통 허브 연결성($Transit\_Gravity$)**이 결합하고 누적될 때 기하급수적 프리미엄을 갖는가?
4. **비선형 머신러닝 예측**: 복잡한 비선형 공간 패턴을 학습할 수 있는 트리 기반 모델(LightGBM)이 선형 회귀 모델(OLS) 대비 아파트 실거래가 예측 정확도($R^2$)를 유의미하게 향상시키는가?

---

## 🛠 Methodology & Features

### 1. 3대 중력 모형 설계 (Gravity Models)
* **직주근접 중력**: 4대 업무지구(GBD, YBD, CBD, BBD)의 원천징수 근로소득 질량과 소요시간의 역수 결합.
* **학군지 접근 중력**: 4대 대표 학군지(대치, 목동, 중계, 평촌)의 교육 인프라 가치(학원수 Proxy)와 소요시간 결합.
* **교통 허브 중력**: 4대 교통 요충지(서울역, 왕십리, 공덕, 사당)의 연결 영향력(환승 철도 노선수 Proxy)과 소요시간 결합.

### 2. 네이버 지도 API 기반 실측 수집 체계
* 로컬 다익스트라(지하철 단절 왜곡)를 전면 극복하고 **네이버 지도 실측 API**를 통한 대규모 소요시간 매트릭스 수집.
* WAF(웹방화벽) 봇 차단을 우회하기 위한 **무작위 지연(3.5~6.0초) 및 자동 백오프(30초 대기 후 재시도) 로직** 설계.
* 결측치를 방지하는 **Gap-filling 복구 및 극단거리 도보 보정 알고리즘** 구현.

### 3. 통계 및 예측 파이프라인
* **4단계 순차 OLS 프로토콜 (Stepwise OLS)**: 통제 변수, 행정동 고정효과(Dong FE), 거래월 고정효과, 거래 시점 서울시 아파트 매매가격지수를 순차적으로 주입하여 다중공선성을 방어하고 인과관계를 규명.
* **LightGBM 머신러닝 파이프라인**: 20개년 시계열 실거래 데이터의 데이터 누수(Data Leakage)를 방지하기 위해 **Time-series Split**을 적용하고, 비선형 패턴을 학습하여 자산 가치(Valuation) 예측력을 극대화.

---

## 📁 Repository Structure
```text
데사 기말프로젝트/
├── data/                         # 데이터셋 폴더 (대용량 csv는 gitignore 처리)
│   ├── raw/                      # 수집 원천 데이터
│   └── processed/                # 전처리 완료된 중간 데이터셋
│       └── gravity_model/        # 중력모형 분석용 데이터셋
├── docs/                         # 기획서, 분석 계획서, 슬라이드 구성 및 스크립트 문서
├── fonts/                        # PPT/시각화용 글꼴 자산
├── outputs/                      # 시각화 차트 및 발표용 PDF/PPT 패키지
└── scripts/                      # 데이터 수집, 모델링 및 시각화 코드
    ├── collect_travel_time_naver_v4.py  # 네이버 지도 API 수집 스크립트
    ├── build_master_dataset.py          # 3대 중력지수 계산 및 마스터 데이터셋 구축
    ├── run_ols_modeling.py              # 4단계 순차 OLS 회귀분석 실행
    ├── run_lightgbm_modeling.py         # LightGBM 머신러닝 모델링 및 시계열 검증
    └── generate_presentation_plots.py   # 시각화 및 논문/발표용 플롯 생성
```

---

## 🚀 Getting Started

### 1. Installation & Environment Setup
이 프로젝트는 Python 3.8+ 환경에서 최적화되었습니다.
```bash
pip install -r requirements.txt
```
*(필요한 주요 패키지: `pandas`, `numpy`, `statsmodels`, `lightgbm`, `scikit-learn`, `requests`, `matplotlib`, `seaborn`)*

### 2. Execution Pipeline
1. **대중교통 소요시간 수집**:
   ```bash
   python scripts/collect_travel_time_naver_v4.py
   ```
2. **마스터 데이터셋 구축**:
   ```bash
   python scripts/build_master_dataset.py
   ```
3. **계량 회귀분석 실행 (OLS)**:
   ```bash
   python scripts/run_ols_modeling.py
   ```
4. **머신러닝 가격 예측 모델 학습 (LightGBM)**:
   ```bash
   python scripts/run_lightgbm_modeling.py
   ```

---

## 📄 License
This project is open source and available under the [MIT License](LICENSE).
