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
OUT_MASTER_PATH = GRAVITY_DIR / "gravity_model_master.csv"

# 1군 브랜드 정의 (브랜드 더미 변수 생성용)
MAJOR_BRANDS = [
    "래미안", "자이", "힐스테이트", "푸르지오", "이편한세상", "e편한세상",
    "더샵", "롯데캐슬", "아이파크", "SK뷰", "SKVIEW", "포레나", "센트레빌", "데시앙"
]

def load_gravity_indices():
    # 1. 일자리 질량 상수 로드
    with open(CONSTANTS_PATH, "r", encoding="utf-8") as f:
        mass_data = json.load(f)
    
    # 2. 소요시간 매트릭스 로드
    matrix_df = pd.read_csv(MATRIX_PATH)
    
    # 학군지 가치 Proxy (학원 수 기준 상대 가치)
    school_mass = {"대치": 1000.0, "목동": 700.0, "평촌": 500.0, "중계": 400.0}
    # 교통허브 가치 Proxy (환승 노선 수 기준 가치)
    transit_mass = {"서울역": 5.0, "왕십리": 4.0, "공덕": 4.0, "사당": 4.0}
    
    gravity_indices = {}
    
    for _, row in matrix_df.iterrows():
        station = row["representative_station"]
        
        # (1) 직주근접 지수 - 대중교통(T) 기준
        job_t = 0.0
        for key in ["GBD", "YBD", "CBD", "BBD"]:
            m_j = float(mass_data[key]["mass_constant_billion_won"])
            t_ij = float(row[f"{key}_T"])
            t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
            job_t += (m_j / t_ij)
            
        # (2) 직주근접 지수 - 자가용(C) 기준
        job_c = 0.0
        for key in ["GBD", "YBD", "CBD", "BBD"]:
            m_j = float(mass_data[key]["mass_constant_billion_won"])
            c_ij = float(row[f"{key}_C"])
            c_ij = max(5.0, c_ij) if not pd.isna(c_ij) else 999.0
            job_c += (m_j / c_ij)
            
        # (3) 학군 접근성 지수 - 대중교통(T) 기준
        school_g = 0.0
        for key in ["대치", "목동", "중계", "평촌"]:
            m_j = school_mass[key]
            t_ij = float(row[f"{key}_T"])
            t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
            school_g += (m_j / t_ij)
            
        # (4) 교통 네트워크 중심성 지수 - 대중교통(T) 기준
        transit_g = 0.0
        for key in ["서울역", "왕십리", "공덕", "사당"]:
            m_j = transit_mass[key]
            t_ij = float(row[f"{key}_T"])
            t_ij = max(5.0, t_ij) if not pd.isna(t_ij) else 999.0
            transit_g += (m_j / t_ij)
            
        gravity_indices[station] = {
            "job_gravity_t": round(job_t, 2),
            "job_gravity_c": round(job_c, 2),
            "school_gravity": round(school_g, 2),
            "transit_gravity": round(transit_g, 2)
        }
        
    return gravity_indices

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

def find_header_skip(path):
    with path.open("r", encoding="cp949", errors="replace") as f:
        for i, line in enumerate(f):
            if line.startswith('"NO"') or line.startswith("NO,"):
                return i
    raise ValueError(f"header not found: {path}")

def clean_amount(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.replace('"', "", regex=False), errors="coerce")

def build_master():
    print("마스터 데이터셋 빌드 파이프라인 시작 (3대 입지 엔진 종합)...")
    if not os.path.exists(MATRIX_PATH):
        raise FileNotFoundError(f"실측 소요시간 매트릭스 파일이 없습니다: {MATRIX_PATH}\n수집기(collect_travel_time_naver_v4.py)를 먼저 작동시켜 주십시오.")
    if not os.path.exists(MAPPING_PATH):
        raise FileNotFoundError(f"동-역 매핑 파일이 없습니다: {MAPPING_PATH}\n매핑기(map_dongs_to_stations.py)를 먼저 작동시켜 주십시오.")
        
    gravity_maps = load_gravity_indices()
    mapping_df = pd.read_csv(MAPPING_PATH)
    parts = []
    
    csv_files = sorted(RAW_TX_DIR.glob("molit_apt_trade_*.csv"))
    for path in csv_files:
        if "_check" in path.name:
            continue
        print(f"가공 중: {path.name}")
        skip = find_header_skip(path)
        df = pd.read_csv(path, encoding="cp949", skiprows=skip, dtype=str)
        
        # 해제 거래 제거
        df = df[df["해제사유발생일"].fillna("-").eq("-")].copy()
        
        # 파싱 및 표준화
        df["area_m2"] = pd.to_numeric(df["전용면적(㎡)"], errors="coerce")
        df["deal_amount_10k"] = clean_amount(df["거래금액(만원)"])
        df["floor"] = pd.to_numeric(df["층"], errors="coerce")
        df["build_year"] = pd.to_numeric(df["건축년도"], errors="coerce")
        
        # 주거 가격 계산 (㎡당 절대 실거래가)
        df["price_per_m2"] = df["deal_amount_10k"] / df["area_m2"]
        
        # 날짜 및 건축연한 계산
        df["deal_ym"] = df["계약년월"].astype(str).str[:6]
        df["deal_year"] = pd.to_numeric(df["deal_ym"].str[:4], errors="coerce")
        df["age"] = df["deal_year"] - df["build_year"]
        
        # 주소 파싱
        parsed = df["시군구"].map(parse_address_parts)
        df["sido"] = [x[0] for x in parsed]
        df["sgg"] = [x[1] for x in parsed]
        df["dong"] = [x[2] for x in parsed]
        
        # 1군 브랜드 더미 생성 (1: 브랜드 아파트, 0: 일반 아파트)
        apt_names = df["단지명"].fillna("").astype(str)
        df["is_major_brand"] = np.where(apt_names.str.contains("|".join(MAJOR_BRANDS), regex=True), 1, 0)
        
        # 동-역 공간 매핑 데이터 이너 조인 (수도권 전체)
        df_mapped = df.merge(mapping_df, on=["sido", "sgg", "dong"], how="inner")
        
        if len(df_mapped) == 0:
            continue
            
        # 중력 지수 할당
        df_mapped["mapped_region"] = df_mapped["mapped_station"]
        df_mapped["job_gravity_t"] = df_mapped["mapped_station"].map(lambda x: gravity_maps[x]["job_gravity_t"] if x in gravity_maps else np.nan)
        df_mapped["job_gravity_c"] = df_mapped["mapped_station"].map(lambda x: gravity_maps[x]["job_gravity_c"] if x in gravity_maps else np.nan)
        df_mapped["school_gravity"] = df_mapped["mapped_station"].map(lambda x: gravity_maps[x]["school_gravity"] if x in gravity_maps else np.nan)
        df_mapped["transit_gravity"] = df_mapped["mapped_station"].map(lambda x: gravity_maps[x]["transit_gravity"] if x in gravity_maps else np.nan)
        df_mapped["accessibility_index"] = df_mapped["job_gravity_t"]
        
        parts.append(df_mapped[[
            "mapped_region", "accessibility_index", "job_gravity_t", "job_gravity_c", "school_gravity", "transit_gravity",
            "price_per_m2", "area_m2", "floor", "age", "is_major_brand", "deal_ym", "sido", "sgg", "dong", "단지명"
        ]])
            
    if not parts:
        raise RuntimeError("매핑된 아파트 거래 데이터를 찾을 수 없습니다. 원자료 및 수집 매트릭스를 확인해 주세요.")
        
    master_df = pd.concat(parts, ignore_index=True)
    
    # 결측값 및 무한대 제거
    master_df = master_df.replace([np.inf, -np.inf], np.nan)
    master_df = master_df.dropna(subset=["price_per_m2", "job_gravity_t", "school_gravity", "transit_gravity", "age", "floor"])
    
    # 층수 보정
    master_df = master_df[master_df["floor"] >= 1]
    
    # 마스터 데이터셋 저장
    master_df.to_csv(OUT_MASTER_PATH, index=False, encoding="utf-8-sig")
    print(f"마스터 데이터셋 생성 완료 (3대 엔진 데이터 탑재): {OUT_MASTER_PATH}")
    print(f"총 매핑된 실거래 건수: {len(master_df):,}건")
    print(master_df.head(10).to_string())

if __name__ == "__main__":
    build_master()
