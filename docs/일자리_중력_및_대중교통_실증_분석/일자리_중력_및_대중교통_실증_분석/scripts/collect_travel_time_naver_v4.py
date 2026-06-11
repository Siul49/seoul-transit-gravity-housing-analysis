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

# 1. 52개 상세 주거 거점역 매핑
REGION_REPRESENTATIVE_STATIONS = {
    # 서울 상위 (강남3구 거점 세분화)
    "강남_강남": "강남",
    "강남_대치": "대치",
    "강남_수서": "수서",
    "서초_교대": "교대",
    "서초_반포": "반포",
    "서초_양재": "양재",
    "송파_잠실": "잠실",
    "송파_가락": "가락시장",
    "송파_문정": "문정",
    # 서울 중위 (일자리/교통 거점 세분화)
    "마포_마포": "마포",
    "마포_공덕": "공덕",
    "마포_망원": "망원",
    "성동_왕십리": "왕십리",
    "성동_옥수": "옥수",
    "성동_성수": "성수",
    "용산_용산": "신용산",
    "용산_이촌": "이촌",
    "영등포_영등포": "영등포",
    "영등포_여의도": "여의도",
    "영등포_당산": "당산",
    "동작_노량진": "노량진",
    "동작_사당": "사당",
    # 서울 하위 (대조군 세분화)
    "노원_노원": "노원",
    "노원_중계": "중계",
    "노원_석계": "석계",
    "도봉_도봉": "도봉",
    "도봉_창동": "창동",
    "금천_금천구청": "금천구청",
    "금천_가산": "가산디지털단지",
    # 경기 상위 (준서울 거점 세분화)
    "과천_과천": "정부과천청사",
    "성남분당_판교": "판교",
    "성남분당_서현": "서현",
    "성남분당_미금": "미금",
    "하남_미사": "미사",
    "하남_하남시청": "하남시청",
    # 경기 중위 (복합 중심지 세분화)
    "광명_철산": "철산",
    "광명_광명사거리": "광명사거리",
    "광명_광명역": "광명역",
    "안양동안_범계": "범계",
    "안양동안_평촌": "평촌",
    "안양동안_인덕원": "인덕원",
    "안양만안_안양": "안양",
    "안양만안_명학": "명학",
    "고양일산_정발산": "정발산",
    "고양일산_대화": "대화",
    # 경기 하위 (하한 대조군 세분화)
    "시흥_시흥대야": "시흥대야",
    "시흥_시흥시청": "시흥시청",
    "안산단원_중앙": "중앙",
    "안산단원_초지": "초지",
    "안산상록_상록수": "상록수",
    "안산상록_한대앞": "한대앞"
}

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
    # 네이버 지도 API 전용 Base64 이름 인코딩
    return base64.b64encode(name.encode("utf-8")).decode("utf-8")

def check_same_location(s_name, g_name):
    # 동일 위치 여부 판단 (예: "공덕"과 "공덕역", "사당"과 "사당역")
    s_clean = s_name.replace("역", "").strip()
    g_clean = g_name.replace("역", "").strip()
    return s_clean == g_clean

# 역사 좌표 조회 (수도권 필터링 및 우선순위 일치 적용)
def get_station_coords(coords_df, station_name):
    sudogwon_df = coords_df[
        (coords_df["역위도"] >= 36.9) & (coords_df["역위도"] <= 37.9) &
        (coords_df["역경도"] >= 126.3) & (coords_df["역경도"] <= 127.8)
    ].copy()

    # 1. 완전 일치 (예: 강남 -> 강남, 철산 -> 철산)
    match = sudogwon_df[sudogwon_df["역사명"] == station_name]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 2. '역' 접미사 추가 완전 일치 (예: 영등포 -> 영등포역)
    match = sudogwon_df[sudogwon_df["역사명"] == station_name + "역"]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 3. 괄호가 붙은 시작 패턴 (예: 교대 -> 교대(법원·검찰청), 잠실 -> 잠실(송파구청))
    match = sudogwon_df[sudogwon_df["역사명"].str.startswith(station_name + "(", na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 4. 마지막 수단으로 contains
    match = sudogwon_df[sudogwon_df["역사명"].str.contains(station_name, regex=False, na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    return None, None

def collect_transit_route(s_lon, s_lat, s_name, g_lon, g_lat, g_name):
    # 대중교통 경로 수집 API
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
                    print(f"  [Attempt {attempt+1}] JSON 파싱 에러 (HTML 차단 페이지 의심): {json_err}. 30초 대기...")
                    time.sleep(30)
                    continue
                
                if "paths" in data:
                    paths = data["paths"]
                    if len(paths) > 0:
                        duration_ms = paths[0].get("duration")
                        if duration_ms:
                            return round(duration_ms / 60000.0, 1) # 밀리초 -> 분 단위
                    else:
                        # paths가 존재하되 비어 있는 경우 (인접 지역 보정)
                        print("  -> 경로 빈 리스트 감지 (인접지 보정: 5.0분 처리)")
                        return 5.0
                else:
                    print(f"  [Attempt {attempt+1}] 'paths' 키 누락 (차단 의심). 30초 대기...")
                    time.sleep(30)
                    continue
            elif res.status_code in [403, 429]:
                print(f"  [Attempt {attempt+1}] Rate limit 또는 차단 감지 (Status {res.status_code}). 30초 대기...")
                time.sleep(30)
        except Exception as e:
            print(f"  [Attempt {attempt+1}] 대중교통 API 통신 에러: {e}. 15초 대기...")
            time.sleep(15)
    return np.nan

def collect_car_route(s_lon, s_lat, s_name, g_lon, g_lat, g_name):
    # 자가용 경로 수집 API (JSON 강제 포맷팅)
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
                data = res.json()
                if "route" in data:
                    route = data["route"]
                    first_key = list(route.keys())[0] if route.keys() else None
                    if first_key and isinstance(route[first_key], list) and len(route[first_key]) > 0:
                        summary = route[first_key][0].get("summary", {})
                        duration_ms = summary.get("duration")
                        if duration_ms:
                            return round(duration_ms / 60000.0, 1) # 밀리초 -> 분 단위
                return np.nan
            elif res.status_code == 429 or res.status_code == 403:
                print(f"  [Attempt {attempt+1}] Rate limit 또는 차단 감지 (Status {res.status_code}). 10초 대기...")
                time.sleep(10)
        except Exception as e:
            print(f"  [Attempt {attempt+1}] 자가용 API 통신 에러: {e}")
            time.sleep(3)
    return np.nan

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
        print("기존 수집 파일을 발견했습니다. 미수집 경로를 이어받습니다.")
    else:
        # 컬럼 명세: 대중교통(T)과 자가용(C) 분리
        columns = ["region_name", "representative_station"]
        for dest in DESTINATION_STATIONS.keys():
            columns.append(f"{dest}_T")  # 대중교통
            columns.append(f"{dest}_C")  # 자가용
        for school in SCHOOL_CENTERS.keys():
            columns.append(f"{school}_T") # 학군 (대중교통 기준)
        for hub in TRANSIT_HUBS.keys():
            columns.append(f"{hub}_T")    # 교통허브 (대중교통 기준)
            
        matrix_df = pd.DataFrame(columns=columns)
        
    total_regions = len(REGION_REPRESENTATIVE_STATIONS)
    current_region_cnt = 0
    
    for region, representative in REGION_REPRESENTATIVE_STATIONS.items():
        current_region_cnt += 1
        print(f"\n[{current_region_cnt}/{total_regions}] {region} ({representative}역 출발) 실측 수집 중...")
        
        # 출발 좌표 확보
        s_lon, s_lat = get_station_coords(coords_df, representative)
        if s_lon is None:
            print(f"  [Error] {representative}역 좌표를 csv에서 찾을 수 없습니다. 건너뜁니다.")
            continue
            
        # 해당 지역 행 존재 여부 체크 및 인덱스 셋업
        row_idx = matrix_df[matrix_df["region_name"] == region].index
        if len(row_idx) == 0:
            new_row = {"region_name": region, "representative_station": representative}
            matrix_df = pd.concat([matrix_df, pd.DataFrame([new_row])], ignore_index=True)
            row_idx = [len(matrix_df) - 1]
        idx = row_idx[0]
        
        # 1. 4대 업무지구(GBD, YBD, CBD, BBD) 대중교통/자가용 수집
        for dest_key, dest_info in DESTINATION_STATIONS.items():
            # (1) 대중교통
            col_t = f"{dest_key}_T"
            if pd.isna(matrix_df.at[idx, col_t]) or np.isnan(matrix_df.at[idx, col_t]):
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
                    time.sleep(random.uniform(3.5, 6.0)) # 봇 감지 우회 무작위 대기
                
            # (2) 자가용
            col_c = f"{dest_key}_C"
            if pd.isna(matrix_df.at[idx, col_c]) or np.isnan(matrix_df.at[idx, col_c]):
                print(f"  -> {dest_key} 자가용 조회...")
                c_min = collect_car_route(s_lon, s_lat, representative, dest_info["lon"], dest_info["lat"], dest_info["name"])
                matrix_df.at[idx, col_c] = c_min
                print(f"     결과: {c_min}분")
                matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                time.sleep(random.uniform(3.5, 6.0))
                
        # 2. 4대 학군지(대치, 목동, 중계, 평촌) 대중교통 수집
        for sch_key, sch_info in SCHOOL_CENTERS.items():
            col_sch = f"{sch_key}_T"
            if pd.isna(matrix_df.at[idx, col_sch]) or np.isnan(matrix_df.at[idx, col_sch]):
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
                    time.sleep(random.uniform(3.5, 6.0))

        # 3. 4대 교통 허브(서울역, 왕십리, 공덕, 사당) 대중교통 수집
        for hub_key, hub_info in TRANSIT_HUBS.items():
            col_hub = f"{hub_key}_T"
            if pd.isna(matrix_df.at[idx, col_hub]) or np.isnan(matrix_df.at[idx, col_hub]):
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
                    time.sleep(random.uniform(3.5, 6.0))
                
    print(f"\n==================================================")
    print(f"최종 실측 소요시간 매트릭스 수집 완료: {OUT_PATH}")
    print(f"==================================================")
    print(matrix_df.to_string(index=False))

if __name__ == "__main__":
    main()
