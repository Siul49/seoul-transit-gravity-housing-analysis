import pandas as pd
import numpy as np
import networkx as nx
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_link_time.csv"
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
OUT_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_travel_time_matrix.csv"

# 1. 분석 대상 후보 지역과 대표 지하철역 매핑 테이블 정의
# (기본 구/시군구 후보 및 동 단위 교통 후보 포함)
REGION_REPRESENTATIVE_STATIONS = {
    # 서울 기본 후보
    "강남구": "강남",
    "서초구": "교대",
    "송파구": "잠실",
    "영등포구": "영등포",
    "동작구": "노량진",
    "마포구": "마포",
    "노원구": "노원",
    "도봉구": "도봉",
    "금천구": "금천구청",
    
    # 경기 기본 후보
    "과천시": "정부과천청사",
    "성남시 분당구": "서현",
    "광명시": "철산",
    "안양시 동안구": "범계",
    "안양시 만안구": "안양",
    "하남시": "하남시청",
    "시흥시": "시흥대야",
    "안산시 단원구": "중앙",
    "안산시 상록구": "상록수",
    
    # 동 단위 교통 후보군
    "한강로동 일대": "신용산",
    "행당동 일대": "왕십리",
    "청량리동 일대": "청량리",
    "공덕동 일대": "공덕",
    "당산동 일대": "당산"
}

# 4대 업무지구 핵심 목적지역 정의
DESTINATION_STATIONS = {
    "GBD": "강남",
    "YBD": "여의도",
    "CBD": "광화문",
    "BBD": "판교"
}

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

def load_graph():
    df = pd.read_csv(LINK_PATH)
    G = nx.Graph()
    for _, row in df.iterrows():
        # v3 고도화: 역사명에 노선명을 붙여 고유 노드화 (동일역 다른노선의 환승에지 유효화)
        u = f"{str(row['from_station']).strip()}_{str(row['from_line']).strip()}"
        v = f"{str(row['to_station']).strip()}_{str(row['to_line']).strip()}"
        G.add_edge(u, v, weight=float(row["travel_time_min"]))
    return G

def calc_matrix():
    print("지하철 소요시간 매트릭스 연산 시작...")
    G = load_graph()
    all_nodes = list(G.nodes)
    
    # 역사명에 매칭되는 그래프 상의 모든 노선별 고유 노드 찾기
    def find_nodes(station_name):
        name_clean = station_name.strip()
        candidates = []
        for node in all_nodes:
            parts = node.split('_')
            if len(parts) < 2:
                continue
            node_station = parts[0]
            node_line = parts[1]
            
            # v3 고도화: 수도권 노선이 아닌 지방 노선(부산, 대구 등) 배제
            if node_line not in LINE_HEADWAY_MAP:
                continue
                
            # "교대(법원·검찰청)" 등 괄호로 부기된 명칭을 처리하기 위해 괄호 제거한 기본 역명 추출
            base_node_station = node_station.split('(')[0].strip()
            
            if name_clean == base_node_station or f"{name_clean}역" == base_node_station or base_node_station == name_clean:
                candidates.append(node)
                
        # 만약 정확한 매칭이 없으면 부분 매칭 시도 (수도권 노선 한정)
        if not candidates:
            for node in all_nodes:
                parts = node.split('_')
                if len(parts) < 2:
                    continue
                node_station = parts[0]
                node_line = parts[1]
                if node_line not in LINE_HEADWAY_MAP:
                    continue
                if name_clean in node_station or node_station in name_clean:
                    candidates.append(node)
        return candidates

    matrix_rows = []
    
    for region, representative in REGION_REPRESENTATIVE_STATIONS.items():
        start_nodes = find_nodes(representative)
        if not start_nodes:
            print(f"경고: {region}의 대표역 {representative}을 노선망 그래프에서 찾을 수 없습니다.")
            continue
            
        row_data = {
            "region_name": region,
            "representative_station": representative
        }
        
        # 4대 업무지구역까지의 최단 소요시간 계산
        for dest_key, dest_name in DESTINATION_STATIONS.items():
            dest_nodes = find_nodes(dest_name)
            if not dest_nodes:
                row_data[dest_key] = np.nan
                continue
                
            min_time = np.nan
            # 출발 노드 후보군 x 도착 노드 후보군 교차 다익스트라 연산
            for s_node in start_nodes:
                # v3 고도화: 출발역 최초 지하철 대기 시간(배차간격의 1/2) 가산
                s_line = s_node.split('_')[1]
                initial_wait = LINE_HEADWAY_MAP.get(s_line, 6.0) / 2.0
                
                for d_node in dest_nodes:
                    try:
                        # Dijkstra 최단 소요시간 계산
                        shortest_time = nx.shortest_path_length(G, source=s_node, target=d_node, weight="weight")
                        total_time = shortest_time + initial_wait
                        if pd.isna(min_time) or total_time < min_time:
                            min_time = total_time
                    except (nx.NetworkXNoPath, nx.NodeNotFound):
                        continue
            
            row_data[dest_key] = round(float(min_time), 2) if not pd.isna(min_time) else np.nan
                
        matrix_rows.append(row_data)
        
    matrix_df = pd.DataFrame(matrix_rows)
    
    # 누락된 경로(결측치)가 있을 경우, 보조 좌표 데이터를 활용해 하버사인 직선 거리 비례 시간으로 보간
    coords_df = pd.read_csv(COORDS_PATH)
    
    def get_coords(station_name):
        match = coords_df[coords_df["역사명"].str.contains(station_name, regex=False, na=False)]
        if not match.empty:
            return match.iloc[0]["역위도"], match.iloc[0]["역경도"]
        return None, None
        
    def haversine_dist(lat1, lon1, lat2, lon2):
        R = 6371.0
        lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
        return R * 2 * np.arcsin(np.sqrt(np.sin((lat2-lat1)/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin((lon2-lon1)/2)**2))

    for idx, row in matrix_df.iterrows():
        start_st = row["representative_station"]
        start_lat, start_lon = get_coords(start_st)
        
        for dest_key, dest_name in DESTINATION_STATIONS.items():
            if pd.isna(row[dest_key]) and start_lat is not None:
                # 목적지역 좌표 획득
                dest_lat, dest_lon = get_coords(dest_name)
                if dest_lat is not None:
                    # 하버사인 직선거리 기반 시속 40km 환산 시간 + 10분(대기/접근 손실 보정)
                    dist = haversine_dist(start_lat, start_lon, dest_lat, dest_lon)
                    estimated_time = (dist / 40.0) * 60.0 + 10.0
                    matrix_df.at[idx, dest_key] = round(estimated_time, 2)
                    print(f"보정: {row['region_name']} -> {dest_name} 경로 단절로 하버사인 추정 소요시간({estimated_time:.1f}분) 적용")

    matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"소요시간 매트릭스 계산 및 저장 완료: {OUT_PATH}")
    print(matrix_df.to_string(index=False))

if __name__ == "__main__":
    calc_matrix()
