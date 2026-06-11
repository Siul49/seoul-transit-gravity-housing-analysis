import pandas as pd
import numpy as np
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_TX_DIR = ROOT / "data" / "raw" / "real_transaction"
GRAVITY_DIR = ROOT / "data" / "processed" / "gravity_model"

CONSTANTS_PATH = GRAVITY_DIR / "job_gravity_constants.json"
# 52개 거점용 신규 수집 매트릭스 파일 매핑
MATRIX_PATH = GRAVITY_DIR / "subway_travel_time_matrix_naver_v4.csv"
OUT_MASTER_PATH = GRAVITY_DIR / "gravity_model_master.csv"

# 1군 브랜드 정의 (브랜드 더미 변수 생성용)
MAJOR_BRANDS = [
    "래미안", "자이", "힐스테이트", "푸르지오", "이편한세상", "e편한세상",
    "더샵", "롯데캐슬", "아이파크", "SK뷰", "SKVIEW", "포레나", "센트레빌", "데시앙"
]

# 52개 주거 거점별 법정동 매핑 패턴 정의
TRANSPORT_PATTERNS = {
    # 서울 상위
    "강남_강남": ("역삼동", "삼성동", "논현동", "신사동", "압구정동", "청담동"),
    "강남_대치": ("대치동", "개포동", "도곡동", "일원동"),
    "강남_수서": ("수서동", "세곡동", "자곡동", "율현동"),
    "서초_교대": ("서초동", "잠원동"),
    "서초_반포": ("반포동", "방배동"),
    "서초_양재": ("양재동", "우면동", "내곡동"),
    "송파_잠실": ("잠실동", "신천동", "풍납동"),
    "송파_가락": ("가락동", "방이동", "오금동", "마천동", "거여동"),
    "송파_문정": ("문정동", "장지동", "삼전동", "석촌동"),
    
    # 서울 중위
    "마포_마포": ("마포동", "도화동", "용강동", "대흥동", "염리동", "아현동", "신공덕동"),
    "마포_공덕": ("공덕동", "토정동", "신수동", "현석동", "구수동", "창전동", "상수동", "하중동"),
    "마포_망원": ("망원동", "합정동", "서교동", "동교동", "연남동", "성산동", "중동", "상암동"),
    "성동_왕십리": ("행당동", "왕십리동", "홍익동", "도선동", "마장동", "사근동"),
    "성동_옥수": ("금호동1가", "금호동2가", "금호동3가", "금호동4가", "옥수동", "응봉동"),
    "성동_성수": ("성수동1가", "성수동2가", "송정동", "용답동"),
    "용산_용산": ("한강로1가", "한강로2가", "한강로3가", "동자동", "갈월동", "남영동", "청파동", "원효로", "문배동", "신계동"),
    "용산_이촌": ("이촌동", "서빙고동", "동빙고동", "주성동", "보광동", "한남동", "이태원동"),
    "영등포_영등포": ("영등포동", "신길동", "도림동", "문래동", "대림동"),
    "영등포_여의도": ("여의도동",),
    "영등포_당산": ("당산동", "당산동1가", "당산동2가", "당산동3가", "당산동4가", "당산동5가", "당산동6가", "양평동", "양평동1가", "양평동2가", "양평동3가", "양평동4가", "양평동5가", "양평동6가"),
    "동작_노량진": ("노량진동", "본동", "대방동", "신대방동"),
    "동작_사당": ("사당동", "동작동", "흑석동", "상도동", "상도1동"),
    
    # 서울 하위
    "노원_노원": ("상계동",),
    "노원_중계": ("중계동", "하계동"),
    "노원_석계": ("월계동", "공릉동"),
    "도봉_도봉": ("도봉동", "방학동"),
    "도봉_창동": ("창동", "쌍문동"),
    "금천_금천구청": ("시흥동", "독산동"),
    "금천_가산": ("가산동",),
    
    # 경기 상위
    "과천_과천": ("갈현동", "원문동", "별양동", "부림동", "중앙동", "주암동", "과천동"),
    "성남분당_판교": ("삼평동", "백현동", "판교동", "운중동", "하산운동"),
    "성남분당_서현": ("서현동", "야탑동", "이매동", "분당동", "율동"),
    "성남분당_미금": ("금곡동", "구미동", "정자동", "수내동", "동원동"),
    "하남_미사": ("망월동", "선동", "풍산동", "덕풍동"),
    "하남_하남시청": ("신장동", "천현동", "창우동", "학암동", "감이동", "위례동"),
    
    # 경기 중위
    "광명_철산": ("철산동", "하안동"),
    "광명_광명사거리": ("광명동", "옥길동"),
    "광명_광명역": ("일직동", "소하동", "노온사동"),
    "안양동안_범계": ("호계동", "비산동"),
    "안양동안_평촌": ("평촌동", "관양동"),
    "안양동안_인덕원": ("관양동",),
    "안양만안_안양": ("안양동",),
    "안양만안_명학": ("석수동", "박달동"),
    "고양일산_정발산": ("마두동", "장항동", "정발산동"),
    "고양일산_대화": ("대화동", "주엽동", "일산동", "탄현동", "덕이동"),
    
    # 경기 하위
    "시흥_시흥대야": ("대야동", "신천동", "은행동", "계수동", "과림동"),
    "시흥_시흥시청": ("장현동", "능곡동", "하중동", "광석동", "군자동", "월곶동", "정왕동", "조남동"),
    "안산단원_중앙": ("고잔동", "호수동", "신길동", "원곡동"),
    "안산단원_초지": ("초지동", "선부동", "와동"),
    "안산상록_상록수": ("본오동", "사동", "팔곡동"),
    "안산상록_한대앞": ("이동", "일동", "건건동", "수암동")
}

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
        region = row["region_name"]
        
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
            
        gravity_indices[region] = {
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
        
    gravity_maps = load_gravity_indices()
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
        
        # 52개 정밀 거점역 법정동 단위 조인 매칭
        mapped_rows = []
        for region, indices in gravity_maps.items():
            if region not in TRANSPORT_PATTERNS:
                continue
                
            dongs = TRANSPORT_PATTERNS[region]
            
            # 행정구/시군구 필터 셋업 (타구의 동명 오조인 방지)
            sgg_part = region.split('_')[0]
            if sgg_part == "강남": sgg_name = "강남구"
            elif sgg_part == "서초": sgg_name = "서초구"
            elif sgg_part == "송파": sgg_name = "송파구"
            elif sgg_part == "마포": sgg_name = "마포구"
            elif sgg_part == "성동": sgg_name = "성동구"
            elif sgg_part == "용산": sgg_name = "용산구"
            elif sgg_part == "영등포": sgg_name = "영등포구"
            elif sgg_part == "동작": sgg_name = "동작구"
            elif sgg_part == "노원": sgg_name = "노원구"
            elif sgg_part == "도봉": sgg_name = "도봉구"
            elif sgg_part == "금천": sgg_name = "금천구"
            elif sgg_part == "과천": sgg_name = "과천시"
            elif sgg_part == "성남분당": sgg_name = "성남시 분당구"
            elif sgg_part == "하남": sgg_name = "하남시"
            elif sgg_part == "광명": sgg_name = "광명시"
            elif sgg_part == "안양동안": sgg_name = "안양시 동안구"
            elif sgg_part == "안양만안": sgg_name = "안양시 만안구"
            elif sgg_part == "고양일산": sgg_name = "고양시 일산동구"  # 일산동구/서구 동시 매칭 유연성 부여
            elif sgg_part == "시흥": sgg_name = "시흥시"
            elif sgg_part == "안산단원": sgg_name = "안산시 단원구"
            elif sgg_part == "안산상록": sgg_name = "안산시 상록구"
            else: sgg_name = ""
            
            # 고양시 일산은 동구/서구 동시 매칭
            if sgg_part == "고양일산":
                mask = df["sgg"].isin(["고양시 일산동구", "고양시 일산서구"]) & df["dong"].isin(dongs)
            else:
                mask = df["sgg"].eq(sgg_name) & df["dong"].isin(dongs)
                
            if mask.any():
                sub = df.loc[mask].copy()
                sub["mapped_region"] = region
                sub["job_gravity_t"] = indices["job_gravity_t"]
                sub["job_gravity_c"] = indices["job_gravity_c"]
                sub["school_gravity"] = indices["school_gravity"]
                sub["transit_gravity"] = indices["transit_gravity"]
                mapped_rows.append(sub)
                
        if mapped_rows:
            merged_chunk = pd.concat(mapped_rows, ignore_index=True)
            parts.append(merged_chunk[[
                "mapped_region", "job_gravity_t", "job_gravity_c", "school_gravity", "transit_gravity",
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
