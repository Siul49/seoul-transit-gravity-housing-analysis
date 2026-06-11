import pandas as pd
import numpy as np
import os
import re
import time
import random
import base64
import requests
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
OUT_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_travel_time_matrix_naver_v4.csv"

# 72개 SGG와 매핑된 대표역 정의 (scripts/map_dongs_to_stations.py와 동일하게 유지)
STATIONS_MAPPING = {
    # 경기도
    "경기도 가평군": ["가평"],
    "경기도 고양시 덕양구": ["화정", "삼송"],
    "경기도 고양시 일산동구": ["정발산", "마두"],
    "경기도 고양시 일산서구": ["대화", "탄현"],
    "경기도 과천시": ["정부과천청사", "과천"],
    "경기도 광명시": ["철산", "광명", "광명사거리"],
    "경기도 광주시": ["경기광주"],
    "경기도 구리시": ["구리"],
    "경기도 군포시": ["산본", "금정"],
    "경기도 김포시": ["사우", "걸포북변", "구래"],
    "경기도 남양주시": ["다산", "별내", "도농"],
    "경기도 동두천시": ["동두천중앙"],
    "경기도 부천시 소사구": ["소사"],
    "경기도 부천시 오정구": ["부천종합운동장"],
    "경기도 부천시 원미구": ["부천시청", "부천"],
    "경기도 성남시 분당구": ["판교", "서현", "미금"],
    "경기도 성남시 수정구": ["산성"],
    "경기도 성남시 중원구": ["모란"],
    "경기도 수원시 권선구": ["고색"],
    "경기도 수원시 영통구": ["영통", "광교중앙"],
    "경기도 수원시 장안구": ["성균관대"],
    "경기도 수원시 팔달구": ["수원"],
    "경기도 시흥시": ["시흥대야", "시흥시청", "정왕"],
    "경기도 안산시 단원구": ["중앙", "초지"],
    "경기도 안산시 상록구": ["상록수", "한대앞"],
    "경기도 안성시": ["평택"],
    "경기도 안양시 동안구": ["범계", "평촌", "인덕원"],
    "경기도 안양시 만안구": ["안양", "명학"],
    "경기도 양주시": ["양주", "덕정"],
    "경기도 양평군": ["양평"],
    "경기도 여주시": ["여주"],
    "경기도 연천군": ["연천"],
    "경기도 오산시": ["오산", "오산대"],
    "경기도 용인시 기흥구": ["기흥", "구성"],
    "경기도 용인시 수지구": ["수지구청", "죽전"],
    "경기도 용인시 처인구": ["기흥"],
    "경기도 의왕시": ["의왕"],
    "경기도 의정부시": ["의정부", "회룡"],
    "경기도 이천시": ["이천", "부발"],
    "경기도 파주시": ["야당", "금촌", "운정"],
    "경기도 평택시": ["평택", "서정리"],
    "경기도 포천시": ["소요산"],
    "경기도 하남시": ["미사", "하남시청"],
    "경기도 화성시 동탄구": ["동탄"],
    "경기도 화성시 만세구": ["서동탄"],
    "경기도 화성시 병점구": ["병점"],
    "경기도 화성시 효행구": ["병점"],

    # 서울특별시
    "서울특별시 강남구": ["강남", "대치", "수서"],
    "서울특별시 강동구": ["천호", "고덕"],
    "서울특별시 강북구": ["미아사거리", "수유"],
    "서울특별시 강서구": ["발산", "화곡"],
    "서울특별시 관악구": ["신림", "서울대입구"],
    "서울특별시 광진구": ["건대입구", "구의"],
    "서울특별시 구로구": ["신도림", "구로"],
    "서울특별시 금천구": ["가산디지털단지", "금천구청"],
    "서울특별시 노원구": ["노원", "중계", "석계"],
    "서울특별시 도봉구": ["창동", "도봉"],
    "서울특별시 동대문구": ["청량리", "장한평"],
    "서울특별시 동작구": ["노량진", "사당"],
    "서울특별시 마포구": ["공덕", "망원", "마포"],
    "서울특별시 서대문구": ["신촌", "홍제"],
    "서울특별시 서초구": ["교대", "반포", "양재"],
    "서울특별시 성동구": ["왕십리", "옥수", "성수"],
    "서울특별시 성북구": ["길음", "석계"],
    "서울특별시 송파구": ["잠실", "문정", "가락시장"],
    "서울특별시 양천구": ["목동", "신정네거리"],
    "서울특별시 영등포구": ["여의도", "영등포", "당산"],
    "서울특별시 용산구": ["용산", "이촌"],
    "서울특별시 은평구": ["연신내", "구파발"],
    "서울특별시 종로구": ["혜화", "광화문"],
    "서울특별시 중구": ["시청", "약수"],
    "서울특별시 중랑구": ["상봉", "면목"]
}

# 모든 대표역을 수집 대상으로 동적 추출
REGION_REPRESENTATIVE_STATIONS = {}
for key, stations in STATIONS_MAPPING.items():
    for s in stations:
        # region_name과 representative_station을 동일하게 세팅
        # 단, 기존 수집된 행과의 연결성 유지를 위해 기존 수집된 역은 matrix_df 검색 시 representative_station 컬럼으로 대조함
        REGION_REPRESENTATIVE_STATIONS[s] = s

# 2. 4대 업무지구 실질적 오피스 중심 좌표 정의 (GBD, YBD, CBD, BBD)
DESTINATION_STATIONS = {
    "GBD": {"name": "강남파이낸스센터", "lon": 127.035313, "lat": 37.502013},
    "YBD": {"name": "파크원", "lon": 126.927690, "lat": 37.525280},
    "CBD": {"name": "디타워", "lon": 126.979040, "lat": 37.570990},
    "BBD": {"name": "판교테크노밸리", "lon": 127.105430, "lat": 37.401920}
}

# 3. 학군지 핵심 중심 좌표 정의
SCHOOL_CENTERS = {
    "대치": {"name": "대치동학원가", "lon": 127.063449, "lat": 37.494601},
    "목동": {"name": "목동학원가", "lon": 126.875049, "lat": 37.524557},
    "중계": {"name": "중계동학원가", "lon": 127.076969, "lat": 37.654478},
    "평촌": {"name": "평촌학원가", "lon": 126.950752, "lat": 37.389783}
}

# 4. 4대 교통 허브 중심 좌표 정의 (서울역, 왕십리, 공덕, 사당)
TRANSIT_HUBS = {
    "서울역": {"name": "서울역", "lon": 126.970602, "lat": 37.554648},
    "왕십리": {"name": "왕십리역", "lon": 127.038705, "lat": 37.561013},
    "공덕": {"name": "공덕역", "lon": 126.951058, "lat": 37.544005},
    "사당": {"name": "사당역", "lon": 126.981631, "lat": 37.476536}
}

# HTTP 공통 헤더 정의
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://map.naver.com/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7"
}

def encode_name(name):
    return base64.b64encode(name.encode("utf-8")).decode("utf-8")

def check_same_location(s_name, g_name):
    s_clean = s_name.replace("역", "").strip()
    g_clean = g_name.replace("역", "").strip()
    return s_clean == g_clean

# 경기도 북부(연천 38.1도 등) 수집을 위해 위도 한계를 38.3으로 확장
def get_station_coords(coords_df, station_name):
    sudogwon_df = coords_df[
        (coords_df["역위도"] >= 36.8) & (coords_df["역위도"] <= 38.3) &
        (coords_df["역경도"] >= 126.3) & (coords_df["역경도"] <= 127.8)
    ].copy()

    # 1. 완전 일치
    match = sudogwon_df[sudogwon_df["역사명"] == station_name]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 2. '역' 접미사 추가
    match = sudogwon_df[sudogwon_df["역사명"] == station_name + "역"]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 3. 괄호 시작 패턴
    match = sudogwon_df[sudogwon_df["역사명"].str.startswith(station_name + "(", na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 4. contains
    match = sudogwon_df[sudogwon_df["역사명"].str.contains(station_name, regex=False, na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    return None, None

def collect_transit_route(s_lon, s_lat, s_name, g_lon, g_lat, g_name):
    s_name_enc = encode_name(s_name + "역")
    g_name_enc = encode_name(g_name)
    url = (
        f"https://map.naver.com/p/api/directions/transit"
        f"?start={s_lon},{s_lat},name%3D{s_name_enc}"
        f"&goal={g_lon},{g_lat},name%3D{g_name_enc}"
        f"&mode=TIME&departureTime=2026-06-08T08:00:00%2B09:00"
    )
    
    for attempt in range(3):
        try:
            res = requests.get(url, headers=HEADERS, timeout=15)
            if res.status_code == 200:
                try:
                    data = res.json()
                except Exception as json_err:
                    print(f"  [Attempt {attempt+1}] JSON 파싱 에러 (HTML 차단 페이지 의심): {json_err}. 60초 대기...")
                    time.sleep(60)
                    continue
                
                if "paths" in data:
                    paths = data["paths"]
                    if len(paths) > 0:
                        duration_ms = paths[0].get("duration")
                        if duration_ms:
                            return round(duration_ms / 60000.0, 1)
                    else:
                        print("  -> 경로 빈 리스트 감지 (인접지 보정: 5.0분 처리)")
                        return 5.0
                else:
                    print(f"  [Attempt {attempt+1}] 'paths' 키 누락 (차단 의심). 60초 대기...")
                    time.sleep(60)
                    continue
            else:
                print(f"  [Attempt {attempt+1}] API 에러 또는 차단 감지 (Status {res.status_code}). 60초 대기...")
                time.sleep(60)
        except Exception as e:
            print(f"  [Attempt {attempt+1}] 대중교통 API 통신 에러: {e}. 30초 대기...")
            time.sleep(30)
            
    print("[CRITICAL] 대중교통 API 연속 실패로 수집을 일시 중단합니다 (차단 상태 의심).")
    raise RuntimeError("Naver Map API blocked or failing.")

def collect_car_route(s_lon, s_lat, s_name, g_lon, g_lat, g_name):
    s_name_enc = encode_name(s_name + "역")
    g_name_enc = encode_name(g_name)
    url = (
        f"https://map.naver.com/p/api/directions/car"
        f"?crs=EPSG:4326&rptype=4&respversion=4&output=json"
        f"&start={s_lon},{s_lat},name%3D{s_name_enc}"
        f"&goal={g_lon},{g_lat},name%3D{g_name_enc}"
        f"&cartype=1&fueltype=1&mileage=11.4"
        f"&mainoption=traoptimal"
    )
    
    for attempt in range(3):
        try:
            res = requests.get(url, headers=HEADERS, timeout=15)
            if res.status_code == 200:
                try:
                    data = res.json()
                except Exception as json_err:
                    print(f"  [Attempt {attempt+1}] JSON 파싱 에러 (HTML 차단 페이지 의심): {json_err}. 60초 대기...")
                    time.sleep(60)
                    continue
                    
                if "route" in data:
                    route = data["route"]
                    first_key = list(route.keys())[0] if route.keys() else None
                    if first_key and isinstance(route[first_key], list) and len(route[first_key]) > 0:
                        summary = route[first_key][0].get("summary", {})
                        duration_ms = summary.get("duration")
                        if duration_ms:
                            return round(duration_ms / 60000.0, 1)
                else:
                    print(f"  [Attempt {attempt+1}] 'route' 키 누락 (차단 의심). 60초 대기...")
                    time.sleep(60)
                    continue
            else:
                print(f"  [Attempt {attempt+1}] API 에러 또는 차단 감지 (Status {res.status_code}). 60초 대기...")
                time.sleep(60)
        except Exception as e:
            print(f"  [Attempt {attempt+1}] 자가용 API 통신 에러: {e}. 30초 대기...")
            time.sleep(30)
            
    print("[CRITICAL] 자가용 API 연속 실패로 수집을 일시 중단합니다 (차단 상태 의심).")
    raise RuntimeError("Naver Map API blocked or failing.")

def main():
    print("==================================================")
    print("네이버 지도 실측 대중교통/자가용 API 직접 호출 수집기 가동...")
    print("==================================================")
    
    coords_df = pd.read_csv(COORDS_PATH)
    
    # 출력 디렉토리 확인 및 생성
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # 기존 수집 파일 이어받기 지원
    if os.path.exists(OUT_PATH):
        matrix_df = pd.read_csv(OUT_PATH)
        print(f"기존 수집 파일을 발견했습니다 (크기: {len(matrix_df)}행). 미수집 경로를 이어받습니다.")
    else:
        columns = ["region_name", "representative_station"]
        for dest in DESTINATION_STATIONS.keys():
            columns.append(f"{dest}_T")
            columns.append(f"{dest}_C")
        for school in SCHOOL_CENTERS.keys():
            columns.append(f"{school}_T")
        for hub in TRANSIT_HUBS.keys():
            columns.append(f"{hub}_T")
            
        matrix_df = pd.DataFrame(columns=columns)
        
    total_regions = len(REGION_REPRESENTATIVE_STATIONS)
    current_region_cnt = 0
    
    for region, representative in REGION_REPRESENTATIVE_STATIONS.items():
        current_region_cnt += 1
        
        # 출발 좌표 확보
        s_lon, s_lat = get_station_coords(coords_df, representative)
        if s_lon is None:
            print(f"\n[{current_region_cnt}/{total_regions}] [Error] {representative}역 좌표를 csv에서 찾을 수 없습니다. 건너뜁니다.")
            continue
            
        # 해당 지역 행 존재 여부 체크 및 인덱스 셋업 (기존 수집 행은 representative_station으로 매칭)
        row_idx = matrix_df[matrix_df["representative_station"] == representative].index
        if len(row_idx) == 0:
            new_row = {"region_name": region, "representative_station": representative}
            matrix_df = pd.concat([matrix_df, pd.DataFrame([new_row])], ignore_index=True)
            row_idx = [len(matrix_df) - 1]
        idx = row_idx[0]
        
        # 만약 해당 행에 NaN이 하나라도 있으면 조회를 시도하고, 모두 차있으면 스킵
        columns_to_check = []
        for dest in DESTINATION_STATIONS.keys():
            columns_to_check.extend([f"{dest}_T", f"{dest}_C"])
        for school in SCHOOL_CENTERS.keys():
            columns_to_check.append(f"{school}_T")
        for hub in TRANSIT_HUBS.keys():
            columns_to_check.append(f"{hub}_T")
            
        needs_collection = False
        for col in columns_to_check:
            if col not in matrix_df.columns or pd.isna(matrix_df.at[idx, col]) or np.isnan(matrix_df.at[idx, col]):
                needs_collection = True
                break
                
        if not needs_collection:
            # 수집 대상 제외 (스킵)
            continue
            
        print(f"\n[{current_region_cnt}/{total_regions}] {region} ({representative}역 출발) 실측 수집 중...")
        
        # 1. 4대 업무지구(GBD, YBD, CBD, BBD) 대중교통/자가용 수집
        for dest_key, dest_info in DESTINATION_STATIONS.items():
            # (1) 대중교통
            col_t = f"{dest_key}_T"
            if col_t not in matrix_df.columns or pd.isna(matrix_df.at[idx, col_t]) or np.isnan(matrix_df.at[idx, col_t]):
                if check_same_location(representative, dest_info["name"]):
                    print(f"  -> {dest_key} 대중교통 동일 위치 강제 보정 (5.0분)")
                    matrix_df.at[idx, col_t] = 5.0
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                else:
                    print(f"  -> {dest_key} 대중교통 조회...")
                    t_min = collect_transit_route(s_lon, s_lat, representative, dest_info["lon"], dest_info["lat"], dest_info["name"])
                    matrix_df.at[idx, col_t] = t_min
                    print(f"     결과: {t_min}분")
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                    time.sleep(random.uniform(2.2, 4.0))
                
            # (2) 자가용
            col_c = f"{dest_key}_C"
            if col_c not in matrix_df.columns or pd.isna(matrix_df.at[idx, col_c]) or np.isnan(matrix_df.at[idx, col_c]):
                print(f"  -> {dest_key} 자가용 조회...")
                c_min = collect_car_route(s_lon, s_lat, representative, dest_info["lon"], dest_info["lat"], dest_info["name"])
                matrix_df.at[idx, col_c] = c_min
                print(f"     결과: {c_min}분")
                matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                time.sleep(random.uniform(2.2, 4.0))
                
        # 2. 4대 학군지(대치, 목동, 중계, 평촌) 대중교통 수집
        for sch_key, sch_info in SCHOOL_CENTERS.items():
            col_sch = f"{sch_key}_T"
            if col_sch not in matrix_df.columns or pd.isna(matrix_df.at[idx, col_sch]) or np.isnan(matrix_df.at[idx, col_sch]):
                if check_same_location(representative, sch_info["name"]):
                    print(f"  -> {sch_key}학군 대중교통 동일 위치 강제 보정 (5.0분)")
                    matrix_df.at[idx, col_sch] = 5.0
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                else:
                    print(f"  -> {sch_key}학군 대중교통 조회...")
                    sch_min = collect_transit_route(s_lon, s_lat, representative, sch_info["lon"], sch_info["lat"], sch_info["name"])
                    matrix_df.at[idx, col_sch] = sch_min
                    print(f"     결과: {sch_min}분")
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                    time.sleep(random.uniform(2.2, 4.0))

        # 3. 4대 교통 허브(서울역, 왕십리, 공덕, 사당) 대중교통 수집
        for hub_key, hub_info in TRANSIT_HUBS.items():
            col_hub = f"{hub_key}_T"
            if col_hub not in matrix_df.columns or pd.isna(matrix_df.at[idx, col_hub]) or np.isnan(matrix_df.at[idx, col_hub]):
                if check_same_location(representative, hub_info["name"]):
                    print(f"  -> {hub_key} 교통허브 대중교통 동일 위치 강제 보정 (5.0분)")
                    matrix_df.at[idx, col_hub] = 5.0
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                else:
                    print(f"  -> {hub_key} 교통허브 대중교통 조회...")
                    hub_min = collect_transit_route(s_lon, s_lat, representative, hub_info["lon"], hub_info["lat"], hub_info["name"])
                    matrix_df.at[idx, col_hub] = hub_min
                    print(f"     결과: {hub_min}분")
                    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                    time.sleep(random.uniform(2.2, 4.0))
                    
        # 한 정거장 완료 후 쿨다운 대기 (WAF 우회용)
        print("  -> 한 정거장 모든 노선 수집 완료. 15초 쿨다운 지연 대기...")
        time.sleep(15)
                
    print(f"\n==================================================")
    print(f"최종 실측 소요시간 매트릭스 수집 완료: {OUT_PATH}")
    print(f"==================================================")
    print(matrix_df.to_string(index=False))

if __name__ == "__main__":
    main()
