import pandas as pd
import numpy as np
import networkx as nx
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCEL_PATH = ROOT / "data" / "raw" / "transport" / "kric_urban_rail_station_20260228.xlsx"
OUT_DIR = ROOT / "data" / "processed" / "gravity_model"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def haversine_distance(lat1, lon1, lat2, lon2):
    # 위경도 좌표로 두 지점 간의 하버사인 거리(km) 계산
    R = 6371.0 # 지구 반지름 (km)
    
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    
    return R * c

# 수도권 주요 지하철 노선별 평균 배차 간격 (단위: 분)
LINE_HEADWAY_MAP = {
    "1호선": 7.0,
    "2호선": 2.5,
    "3호선": 4.0,
    "4호선": 4.5,
    "5호선": 4.0,
    "6호선": 5.0,
    "7호선": 4.0,
    "8호선": 5.0,
    "9호선": 3.5,
    "신분당선": 3.5,
    "수인분당선": 8.0,
    "경의중앙선": 15.0,
    "경춘선": 20.0,
    "경강선": 15.0,
    "서해선": 12.0,
    "김포골드": 3.0,
    "우이신설선": 4.0,
    "에버라인": 6.0,
    "의정부경전철": 5.0,
    "인천1호선": 6.0,
    "인천2호선": 5.5,
    "공항철도": 8.0,
    # 국철 및 광역철도/지방 구간 노선명 매핑 추가 (수도권 네트워크 정상 통합용)
    "경부선": 7.5,
    "경인선": 7.0,
    "경원선": 7.5,
    "장항선": 15.0,
    "안산선": 5.0,
    "과천선": 4.5,
    "안산과천선": 4.5,
    "일산선": 4.5,
    "분당선": 8.0,
    "중앙선": 15.0
}

def clean_station_code(code):
    # 역번호를 정렬 가능하도록 정규화 (예: 'S112' -> 112 등, 순수 숫자 추출 시도)
    import re
    if pd.isna(code):
        return 9999
    code_str = str(code).strip()
    digits = re.findall(r'\d+', code_str)
    if digits:
        return int(digits[0])
    return 9999

def build_network():
    print("지하철 노선망 데이터 로딩 및 네트워크 빌드 시작...")
    df = pd.read_excel(EXCEL_PATH)
    
    # 1. 수도권 노선 필터링 (서울교통공사, 한국철도공사 수도권 노선 등)
    # 노선명에 '수도권', '도시철도', '경원선', '경부선', '중앙선', '호선', '공항철도', '신분당', '수인분당' 등이 있는 것을 타겟
    # 간소화를 위해 노선명이 결측이 아닌 것을 전체 분석하되, 서울/경기 시도명 필터링
    df = df[df["역위도"].notna() & df["역경도"].notna()].copy()
    
    # 역번호 정규화 정렬 키 생성
    df["code_num"] = df["역번호"].apply(clean_station_code)
    
    # 2. 인접역 연결 링크 생성 (Link Generation)
    links = []
    station_coords = []
    
    # 노선명별로 묶어 역사명과 역번호 순으로 정렬하여 순서대로 이음
    for name, g in df.groupby("노선명"):
        g_sorted = g.sort_values("code_num")
        stations = g_sorted.to_dict('records')
        
        for i in range(len(stations) - 1):
            s1 = stations[i]
            s2 = stations[i+1]
            
            # 두 역 간 하버사인 거리 계산
            dist = haversine_distance(s1["역위도"], s1["역경도"], s2["역위도"], s2["역경도"])
            
            # 지하철 시속 45km 기준 소요시간(분) 환산 + 정차시간 0.5분(30초)
            # 단, 너무 인접한 경우 최소 소요시간 1.5분 보장
            travel_time = max(1.5, (dist / 45.0) * 60.0 + 0.5)
            
            links.append({
                "from_station": s1["역사명"],
                "from_line": s1["노선명"],
                "to_station": s2["역사명"],
                "to_line": s2["노선명"],
                "distance_km": round(dist, 3),
                "travel_time_min": round(travel_time, 2)
            })
            
    # 3. 환승역 링크 추가 (Transfer Generation)
    # 역사명이 같고 노선명이 다른 환승역들의 집합을 찾아 상호 연결
    # v3 고도화: 도보 환승 시간(평균 3.0분) + 두 노선 대기 시간의 기대치 평균(배차간격의 1/2 평균) 적용
    transfer_groups = df[df["환승역구분"] == "환승역"].groupby("역사명")
    for name, g in transfer_groups:
        records = g.to_dict('records')
        for i in range(len(records)):
            for j in range(i + 1, len(records)):
                r1 = records[i]
                r2 = records[j]
                if r1["노선명"] != r2["노선명"]:
                    headway_a = LINE_HEADWAY_MAP.get(r1["노선명"], 6.0)
                    headway_b = LINE_HEADWAY_MAP.get(r2["노선명"], 6.0)
                    refined_penalty = round(3.0 + (headway_a + headway_b) / 4.0, 2)
                    
                    links.append({
                        "from_station": r1["역사명"],
                        "from_line": r1["노선명"],
                        "to_station": r2["역사명"],
                        "to_line": r2["노선명"],
                        "distance_km": 0.0,
                        "travel_time_min": refined_penalty
                    })
                    
    # CSV로 링크 가중치 데이터 저장
    links_df = pd.DataFrame(links)
    links_df.to_csv(OUT_DIR / "subway_link_time.csv", index=False, encoding="utf-8-sig")
    print(f"지하철 링크 소요시간 저장 완료: {len(links_df)}개 링크")
    
    # 4. 고유 역사 좌표계 데이터 저장
    coords_df = df[["역사명", "노선명", "역위도", "역경도"]].drop_duplicates()
    coords_df.to_csv(OUT_DIR / "subway_station_coords.csv", index=False, encoding="utf-8-sig")
    print(f"지하철 역사 좌표계 저장 완료: {len(coords_df)}개 역")
    
if __name__ == "__main__":
    build_network()
