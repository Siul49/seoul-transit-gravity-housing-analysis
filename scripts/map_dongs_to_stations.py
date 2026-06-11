import pandas as pd
import numpy as np
import json
import os
import time
import requests
from pathlib import Path
from math import radians, cos, sin, asin, sqrt

ROOT = Path(__file__).resolve().parents[1]
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
UNIQUE_REGIONS_PATH = ROOT / "scratch" / "unique_regions.csv"
CACHE_PATH = ROOT / "data" / "processed" / "gravity_model" / "dong_geocode_cache.json"
OUT_MAPPING_PATH = ROOT / "data" / "processed" / "gravity_model" / "dong_to_station_mapping.csv"

# 72개 SGG와 매핑된 대표역 정의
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

# 38.3도까지 허용하도록 get_station_coords의 위도 한계 확장
def get_station_coords(coords_df, station_name):
    # 경기도 북부(연천 38.1도 등) 지원을 위해 위도 범위를 38.3까지로 확장
    sudogwon_df = coords_df[
        (coords_df["역위도"] >= 36.8) & (coords_df["역위도"] <= 38.3) &
        (coords_df["역경도"] >= 126.3) & (coords_df["역경도"] <= 127.8)
    ].copy()

    match = sudogwon_df[sudogwon_df["역사명"] == station_name]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    match = sudogwon_df[sudogwon_df["역사명"] == station_name + "역"]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    match = sudogwon_df[sudogwon_df["역사명"].str.startswith(station_name + "(", na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    match = sudogwon_df[sudogwon_df["역사명"].str.contains(station_name, regex=False, na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    return None, None

def haversine(lon1, lat1, lon2, lat2):
    # 두 지점 간의 대원 거리 계산 (킬로미터)
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 6371.0 # 지구 반지름 (km)
    return c * r

def geocode_dong(sido, sgg, dong, cache):
    key = f"{sido} {sgg} {dong}"
    if key in cache:
        return cache[key]["lon"], cache[key]["lat"]
        
    # Nominatim API 호출
    headers = {"User-Agent": "antigravity-spatial-mapping-agent"}
    url = f"https://nominatim.openstreetmap.org/search?q={key}&format=json&limit=1"
    
    print(f"Geocoding online: {key}...")
    for attempt in range(3):
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json()
                if data:
                    lon = round(float(data[0]["lon"]), 6)
                    lat = round(float(data[0]["lat"]), 6)
                    cache[key] = {"lon": lon, "lat": lat}
                    # 캐시 즉시 디스크 쓰기
                    with open(CACHE_PATH, "w", encoding="utf-8") as f:
                        json.dump(cache, f, ensure_ascii=False, indent=2)
                    return lon, lat
                else:
                    print(f"  -> No result found for: {key}")
                    break
            elif res.status_code == 429:
                print(f"  -> Rate limit hit (429). Waiting 5 seconds...")
                time.sleep(5)
        except Exception as e:
            print(f"  -> Error: {e}. Retrying in 2 seconds...")
            time.sleep(2)
            
    # 실패 시 캐시에 빈 값 저장해서 재요청 방지
    cache[key] = {"lon": None, "lat": None}
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    return None, None

def main():
    print("법정동-대표 거점역 공간 최단 거리 매핑 파이프라인 가동...")
    
    coords_df = pd.read_csv(COORDS_PATH)
    unique_df = pd.read_csv(UNIQUE_REGIONS_PATH)
    
    # 캐시 파일 로드
    cache = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            cache = json.load(f)
            
    # 대표역 좌표 미리 추출
    station_coords = {}
    for key, stations in STATIONS_MAPPING.items():
        for s in stations:
            if s not in station_coords:
                lon, lat = get_station_coords(coords_df, s)
                if lon is not None:
                    station_coords[s] = (lon, lat)
                else:
                    raise ValueError(f"대표역 좌표를 찾을 수 없습니다: {s}")
                    
    results = []
    
    # 838개 법정동에 대해 최단거리 계산 및 매핑
    for idx, row in unique_df.iterrows():
        sido = row["sido"]
        sgg = row["sgg"]
        dong = row["dong"]
        sgg_key = f"{sido} {sgg}"
        
        if sgg_key not in STATIONS_MAPPING:
            print(f"경고: STATIONS_MAPPING에 {sgg_key}가 누락되었습니다. 건너뜁니다.")
            continue
            
        candidate_stations = STATIONS_MAPPING[sgg_key]
        
        # 1단계: 동 내에 지하철역이 있으며, 그 역이 후보 역 중 하나인지 체크 (지리적 정보 최적 활용)
        matched_station = None
        dong_clean = dong.replace("동", "")
        for cs in candidate_stations:
            if cs == dong_clean:
                matched_station = cs
                break
                
        if matched_station:
            # 동일 역 매칭 시 거리 0.0으로 즉시 종결
            results.append({
                "sido": sido,
                "sgg": sgg,
                "dong": dong,
                "mapped_station": matched_station,
                "distance_km": 0.0
            })
            continue
            
        # 2단계: 동 좌표 구하기 (지하철역 이름과 매칭 또는 Nominatim 활용)
        dong_lon, dong_lat = None, None
        
        # 동 이름과 유사한 역이 CSV에 있는지 체크
        local_lon, local_lat = get_station_coords(coords_df, dong_clean)
        if local_lon is not None:
            dong_lon, dong_lat = local_lon, local_lat
        else:
            # 온라인 지오코딩 수행
            lon, lat = geocode_dong(sido, sgg, dong, cache)
            if lon is not None:
                dong_lon, dong_lat = lon, lat
                time.sleep(1.0) # OSM 사용 가이드라인 준수
                
        # 3단계: 최단 거리 매핑
        if dong_lon is not None:
            min_dist = float('inf')
            closest_station = None
            for cs in candidate_stations:
                cs_lon, cs_lat = station_coords[cs]
                dist = haversine(dong_lon, dong_lat, cs_lon, cs_lat)
                if dist < min_dist:
                    min_dist = dist
                    closest_station = cs
            
            results.append({
                "sido": sido,
                "sgg": sgg,
                "dong": dong,
                "mapped_station": closest_station,
                "distance_km": round(min_dist, 3)
            })
        else:
            # 좌표 획득 실패 시 첫 번째 후보역으로 강제 할당
            results.append({
                "sido": sido,
                "sgg": sgg,
                "dong": dong,
                "mapped_station": candidate_stations[0],
                "distance_km": -1.0
            })
            print(f"경고: {sido} {sgg} {dong}의 좌표를 구하지 못해 첫 번째 후보역({candidate_stations[0]})으로 강제 할당했습니다.")
            
    # 결과 저장
    out_df = pd.DataFrame(results)
    out_df.to_csv(OUT_MAPPING_PATH, index=False, encoding="utf-8-sig")
    print(f"동-역 매핑 결과 저장 완료: {OUT_MAPPING_PATH}")
    print(f"총 매핑된 법정동 수: {len(out_df)}개")
    print(out_df.head(10).to_string())

if __name__ == "__main__":
    main()
