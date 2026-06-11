import pandas as pd
import numpy as np
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_TX_DIR = ROOT / "data" / "raw" / "real_transaction"
GRAVITY_DIR = ROOT / "data" / "processed" / "gravity_model"

CONSTANTS_PATH = GRAVITY_DIR / "job_gravity_constants.json"
MATRIX_PATH = GRAVITY_DIR / "subway_travel_time_matrix_naver_v4.csv"
MAPPING_PATH = GRAVITY_DIR / "dong_to_station_mapping.csv"
OUT_MASTER_PATH = GRAVITY_DIR / "gravity_model_master_20y.csv"

# 과거 2006~2014년 데이터 원천 경로
PAST_DATA_PATH = ROOT / "data" / "raw" / "korean_apt_temp" / "datas" / "apt_lists.csv.bak"

MAJOR_BRANDS = [
    "래미안", "자이", "힐스테이트", "푸르지오", "이편한세상", "e편한세상",
    "더샵", "롯데캐슬", "아이파크", "SK뷰", "SKVIEW", "포레나", "센트레빌", "데시앙"
]

def find_header_skip(path):
    with path.open("r", encoding="cp949", errors="replace") as f:
        for i, line in enumerate(f):
            if line.startswith('"NO"') or line.startswith("NO,"):
                return i
    raise ValueError(f"header not found: {path}")

def clean_amount(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.replace('"', "", regex=False), errors="coerce")

def parse_address_parts(addr):
    parts = str(addr).split()
    if len(parts) < 3:
        return "", "", ""
    sido = parts[0]
    if sido == "서울특별시":
        return sido, parts[1], parts[2]
    if sido == "경기도":
        if len(parts) >= 4 and parts[2].endswith("구"):
            return sido, f"{parts[1]} {parts[2]}", parts[3]
        return sido, parts[1], parts[2]
    return sido, parts[1], parts[2] if len(parts) > 2 else ""

def build_master_20y():
    print("20개년 마스터 데이터셋 빌드 시작 (2006~2026)...")
    if not os.path.exists(MATRIX_PATH):
        raise FileNotFoundError(f"실측 소요시간 매트릭스 파일이 없습니다: {MATRIX_PATH}\n수집기(collect_travel_time_naver_v4.py)를 먼저 작동시켜 주십시오.")
    if not os.path.exists(MAPPING_PATH):
        raise FileNotFoundError(f"동-역 매핑 파일이 없습니다: {MAPPING_PATH}\n매핑기(map_dongs_to_stations.py)를 먼저 작동시켜 주십시오.")
        
    # 1. 일자리 상수 및 소요시간 매트릭스 로드
    with open(CONSTANTS_PATH, "r", encoding="utf-8") as f:
        mass_data = json.load(f)
    
    matrix_df = pd.read_csv(MATRIX_PATH)
    # 조회를 빠르게 하기 위해 dict로 변환 (대표역 명칭을 key로 설정)
    matrix_dict = {}
    for _, row in matrix_df.iterrows():
        matrix_dict[row["representative_station"]] = row.to_dict()
        
    # 2. 동적 중력 지수 계산기 함수 정의 (대표역 기준)
    def calculate_dynamic_gravity_vectorized(stations, years, months):
        """
        거래 지역의 대표역, 연도, 월 리스트를 바탕으로
        과거 인프라 개통 이력을 소급 보정한 3대 중력 지수를 벡터 연산하여 반환합니다.
        """
        job_t_list, job_c_list, school_g_list, transit_g_list = [], [], [], []
        
        school_mass = {"대치": 1000.0, "목동": 700.0, "평촌": 500.0, "중계": 400.0}
        transit_mass = {"서울역": 5.0, "왕십리": 4.0, "공덕": 4.0, "사당": 4.0}
        
        for station, year, month in zip(stations, years, months):
            if station not in matrix_dict:
                job_t_list.append(0.0)
                job_c_list.append(0.0)
                school_g_list.append(0.0)
                transit_g_list.append(0.0)
                continue
                
            time_row = matrix_dict[station].copy()
            
            # [동적 개통 정보 소급 패널티] - 대표역 명칭 기준으로 변경 매칭
            # 1. 신분당선 광교/남부 연장선 미개통 패널티 (2016년 1월 개통)
            if (year < 2016) and station in ["미금"]:
                time_row["GBD_T"] += 25.0
                time_row["CBD_T"] += 15.0
                
            # 2. 9호선 3단계 삼전~보훈병원 미개통 패널티 (2018년 12월 개통)
            if ((year < 2018) or (year == 2018 and month < 12)) and station in ["가락시장", "문정"]:
                time_row["YBD_T"] += 15.0
                time_row["GBD_T"] += 10.0
                
            # 3. 신분당선 강남~신사 미개통 패널티 (2022년 5월 개통)
            if ((year < 2022) or (year == 2022 and month < 5)) and station in ["판교", "서현", "미금"]:
                time_row["CBD_T"] += 12.0
                
            # 4. 서해선 소사~원시 미개통 패널티 (2018년 6월 개통)
            if ((year < 2018) or (year == 2018 and month < 6)) and station in ["시흥대야", "시흥시청", "중앙", "초지", "상록수", "한대앞"]:
                time_row["YBD_T"] += 20.0
                
            # (1) 직주근접 지수 - 대중교통(T)
            job_t = 0.0
            for key in ["GBD", "YBD", "CBD", "BBD"]:
                m_j = float(mass_data[key]["mass_constant_billion_won"])
                t_ij = float(time_row[f"{key}_T"])
                t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
                job_t += (m_j / t_ij)
                
            # (2) 직주근접 지수 - 자가용(C)
            job_c = 0.0
            for key in ["GBD", "YBD", "CBD", "BBD"]:
                m_j = float(mass_data[key]["mass_constant_billion_won"])
                c_ij = float(time_row[f"{key}_C"])
                c_ij = max(5.0, c_ij) if not pd.isna(c_ij) else 999.0
                job_c += (m_j / c_ij)
                
            # (3) 학군 접근성 지수 - 대중교통(T)
            school_g = 0.0
            for key in ["대치", "목동", "중계", "평촌"]:
                m_j = school_mass[key]
                t_ij = float(time_row[f"{key}_T"])
                t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
                school_g += (m_j / t_ij)
                
            # (4) 교통 네트워크 중심성 지수 - 대중교통(T)
            transit_g = 0.0
            for key in ["서울역", "왕십리", "공덕", "사당"]:
                m_j = transit_mass[key]
                t_ij = float(time_row[f"{key}_T"])
                t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
                transit_g += (m_j / t_ij)
                
            job_t_list.append(round(job_t, 2))
            job_c_list.append(round(job_c, 2))
            school_g_list.append(round(school_g, 2))
            transit_g_list.append(round(transit_g, 2))
            
        return job_t_list, job_c_list, school_g_list, transit_g_list

    # 동-역 공간 매핑 파일 로드
    mapping_df = pd.read_csv(MAPPING_PATH)
    parts_list = []
    
    # 3. 2015~2026년 데이터 가공 및 적재
    print("-> 2015~2026년 실거래 데이터 적재 및 조인 중...")
    csv_files = sorted(RAW_TX_DIR.glob("molit_apt_trade_seoul_*.csv")) + sorted(RAW_TX_DIR.glob("molit_apt_trade_gyeonggi_*.csv"))
    
    for path in csv_files:
        if "_check" in path.name:
            continue
        skip = find_header_skip(path)
        df = pd.read_csv(path, encoding="cp949", skiprows=skip, dtype=str)
        
        # 해제 거래 제거
        df = df[df["해제사유발생일"].fillna("-").eq("-")].copy()
        
        # 파싱 및 표준화
        df["area_m2"] = pd.to_numeric(df["전용면적(㎡)"], errors="coerce")
        df["deal_amount_10k"] = clean_amount(df["거래금액(만원)"])
        df["floor"] = pd.to_numeric(df["층"], errors="coerce")
        df["build_year"] = pd.to_numeric(df["건축년도"], errors="coerce")
        df["price_per_m2"] = df["deal_amount_10k"] / df["area_m2"]
        df["deal_ym"] = df["계약년월"].astype(str).str[:6]
        df["deal_year"] = pd.to_numeric(df["deal_ym"].str[:4], errors="coerce")
        df["deal_month"] = pd.to_numeric(df["deal_ym"].str[4:6], errors="coerce")
        df["age"] = df["deal_year"] - df["build_year"]
        
        # 주소 파싱
        parsed = df["시군구"].map(parse_address_parts)
        df["sido"] = [x[0] for x in parsed]
        df["sgg"] = [x[1] for x in parsed]
        df["dong"] = [x[2] for x in parsed]
        
        # 1군 브랜드
        apt_names = df["단지명"].fillna("").astype(str)
        df["is_major_brand"] = np.where(apt_names.str.contains("|".join(MAJOR_BRANDS), regex=True), 1, 0)
        
        # 동-역 매핑 이너 조인 (수도권 전체)
        df_mapped = df.merge(mapping_df, on=["sido", "sgg", "dong"], how="inner")
        if len(df_mapped) > 0:
            df_mapped["mapped_region"] = df_mapped["mapped_station"]
            parts_list.append(df_mapped[[
                "mapped_region", "price_per_m2", "area_m2", "floor", "age", "is_major_brand", 
                "deal_ym", "deal_year", "deal_month", "sido", "sgg", "dong"
            ]])
                
    # 4. 과거 2006~2014년 데이터 적재 및 융합
    print("-> 과거 2006~2014년 실거래 데이터 적재 및 거점 매칭 중...")
    past_df = pd.read_csv(PAST_DATA_PATH)
    
    # 서울/경기만 격리
    past_df = past_df[past_df["state"].isin(["서울", "경기"])].copy()
    past_df["sido"] = past_df["state"].map({"서울": "서울특별시", "경기": "경기도"})
    past_df = past_df.rename(columns={"city": "sgg"})
    
    # 동-역 매핑 이너 조인 (수도권 전체)
    past_mapped = past_df.merge(mapping_df, on=["sido", "sgg", "dong"], how="inner")
    
    if len(past_mapped) > 0:
        # 컬럼 포맷 표준화
        past_mapped["area_m2"] = past_mapped["size"]
        past_mapped["price_per_m2"] = past_mapped["price"] / past_mapped["area_m2"]
        past_mapped["deal_year"] = past_mapped["years"].astype(int)
        past_mapped["deal_month"] = past_mapped["month"].astype(int)
        past_mapped["deal_ym"] = (past_mapped["deal_year"] * 100 + past_mapped["deal_month"]).astype(str)
        past_mapped["age"] = past_mapped["deal_year"] - past_mapped["built_year"]
        past_mapped["is_major_brand"] = 0 # 과거 데이터는 디폴트 0 처리
        past_mapped["mapped_region"] = past_mapped["mapped_station"]
        
        past_standardized = past_mapped[[
            "mapped_region", "price_per_m2", "area_m2", "floor", "age", "is_major_brand",
            "deal_ym", "deal_year", "deal_month", "sido", "sgg", "dong"
        ]]
        
        parts_list.append(past_standardized)
        
    # 5. 전체 융합 및 중력 지수 동적 계산
    print("-> 20개년 데이터 융합 및 중력지수 동적 연산 시작...")
    master_df = pd.concat(parts_list, ignore_index=True)
    
    # 무효값 정제
    master_df = master_df.replace([np.inf, -np.inf], np.nan)
    master_df = master_df.dropna(subset=["price_per_m2", "area_m2", "floor", "age", "deal_year", "deal_month"])
    master_df = master_df[(master_df["floor"] >= 1) & (master_df["age"] >= 0)]
    
    # 동적 최단경로 중력지수 계산 (벡터화 호출)
    job_t, job_c, school, transit = calculate_dynamic_gravity_vectorized(
        master_df["mapped_region"].values,
        master_df["deal_year"].values,
        master_df["deal_month"].values
    )
    
    master_df["job_gravity_t"] = job_t
    master_df["job_gravity_c"] = job_c
    master_df["school_gravity"] = school
    master_df["transit_gravity"] = transit
    
    # 최종 필요한 컬럼만 추출하여 저장
    final_cols = [
        "mapped_region", "job_gravity_t", "job_gravity_c", "school_gravity", "transit_gravity",
        "price_per_m2", "area_m2", "floor", "age", "is_major_brand", "deal_ym"
    ]
    master_df_final = master_df[final_cols].copy()
    master_df_final.to_csv(OUT_MASTER_PATH, index=False, encoding="utf-8-sig")
    
    print(f"20개년 마스터 데이터셋 최종 생성 성공: {OUT_MASTER_PATH}")
    print(f"융합된 총 실거래 데이터 크기: {len(master_df_final):,} 건")

if __name__ == "__main__":
    build_master_20y()
