import pandas as pd
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"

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

def get_station_coords(coords_df, station_name):
    sudogwon_df = coords_df[
        (coords_df["역위도"] >= 36.9) & (coords_df["역위도"] <= 37.9) &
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

def main():
    coords_df = pd.read_csv(COORDS_PATH)
    all_stations = set()
    for stations in STATIONS_MAPPING.values():
        for s in stations:
            all_stations.add(s)
            
    print(f"Total unique representative stations: {len(all_stations)}")
    
    missing = []
    for s in sorted(all_stations):
        lon, lat = get_station_coords(coords_df, s)
        if lon is None:
            missing.append(s)
            
    if missing:
        print("Missing stations with no coordinates in CSV:")
        for s in missing:
            print(f" - {s}")
    else:
        print("All stations successfully resolved to coordinates!")

if __name__ == "__main__":
    main()
