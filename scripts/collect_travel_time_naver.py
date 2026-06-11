import asyncio
import pandas as pd
import numpy as np
import os
import re
import random
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
OUT_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_travel_time_matrix_naver.csv"

# 1. 분석 대상 후보 지역과 대표 지하철역 매핑
REGION_REPRESENTATIVE_STATIONS = {
    "강남구": "강남",
    "서초구": "교대",
    "송파구": "잠실",
    "영등포구": "영등포",
    "동작구": "노량진",
    "마포구": "마포",
    "노원구": "노원",
    "도봉구": "도봉",
    "금천구": "금천구청",
    "과천시": "정부과천청사",
    "성남시 분당구": "서현",
    "광명시": "철산",
    "안양시 동안구": "범계",
    "안양시 만안구": "안양",
    "하남시": "하남시청",
    "시흥시": "시흥대야",
    "안산시 단원구": "중앙",
    "안산시 상록구": "상록수",
    "한강로동 일대": "신용산",
    "행당동 일대": "왕십리",
    "청량리동 일대": "청량리",
    "공덕동 일대": "공덕",
    "당산동 일대": "당산"
}

# 4대 업무지구 핵심 목적지역
DESTINATION_STATIONS = {
    "GBD": "강남",
    "YBD": "여의도",
    "CBD": "광화문",
    "BBD": "판교"
}

# 역사 좌표 읽기 함수
def get_station_coords(coords_df, station_name):
    # '역사명'에서 매칭되는 좌표 추출
    match = coords_df[coords_df["역사명"].str.contains(station_name, regex=False, na=False)]
    if not match.empty:
        return round(float(match.iloc[0]["역경도"]), 6), round(float(match.iloc[0]["역위도"]), 6)
        
    # 부분 매칭
    for _, row in coords_df.iterrows():
        if station_name in str(row["역사명"]) or str(row["역사명"]) in station_name:
            return round(float(row["역경도"]), 6), round(float(row["역위도"]), 6)
    return None, None

def parse_time_text(text):
    # '최적\n15분' 또는 '최적\n1시간 10분' 패턴 추출
    # 개행이나 공백 허용
    match = re.search(r'최적\s*\n?\s*(\d+시간\s*\d+분|\d+분)', text)
    if match:
        time_str = match.group(1)
        minutes = 0
        if '시간' in time_str:
            parts = time_str.split('시간')
            minutes += int(parts[0].strip()) * 60
            if len(parts) > 1 and '분' in parts[1]:
                minutes += int(parts[1].replace('분', '').strip())
        else:
            minutes = int(time_str.replace('분', '').strip())
        return minutes
    return None

async def collect_one_route(page, start_lon, start_lat, start_name, goal_lon, goal_lat, goal_name):
    url = f"https://map.naver.com/p/directions/{start_lon},{start_lat},{start_name}역/{goal_lon},{goal_lat},{goal_name}역/-/transit?c=15.00,0,0,0,dh"
    
    # 지연 정책 (Rate Limit 방어용 무작위 지연)
    await asyncio.sleep(random.uniform(1.5, 3.5))
    
    # 3회 재시도 정책
    for attempt in range(3):
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # 파란색 길찾기 버튼 정밀 클릭 (사이드바 리셋 방지 XPath)
            xpath_selectors = [
                '//button[contains(text(), "다시입력")]/following-sibling::button',
                '//a[contains(text(), "다시입력")]/following-sibling::a',
                '//*[contains(text(), "다시입력")]/following-sibling::*',
                'button.btn_direction',
                '.btn_direction'
            ]
            
            clicked = False
            for sel in xpath_selectors:
                try:
                    locator = page.locator(sel).first
                    if await locator.is_visible():
                        await locator.click()
                        clicked = True
                        break
                except Exception:
                    continue
            
            if not clicked:
                # 텍스트로 클릭 시도
                await page.click("text=길찾기", timeout=3000)
            
            # 비동기 렌더링 대기
            await page.wait_for_timeout(random.randint(4000, 5500))
            
            # 바디 텍스트 긁기
            text_content = await page.evaluate("() => document.body.innerText")
            
            # 시간 파싱
            minutes = parse_time_text(text_content)
            if minutes is not None:
                return minutes
            else:
                # 가끔 '최적' 없이 바로 분수가 나오는 경우 차선책 정규식 매칭
                match_backup = re.search(r'(\d+시간\s*\d+분|\d+분)', text_content)
                if match_backup:
                    time_str = match_backup.group(1)
                    minutes = 0
                    if '시간' in time_str:
                        parts = time_str.split('시간')
                        minutes += int(parts[0].strip()) * 60
                        if len(parts) > 1 and '분' in parts[1]:
                            minutes += int(parts[1].replace('분', '').strip())
                    else:
                        minutes = int(time_str.replace('분', '').strip())
                    return minutes
                
            print(f"  [Attempt {attempt+1}] 파싱 실패. 텍스트 확인 중...")
        except Exception as e:
            print(f"  [Attempt {attempt+1}] 에러 발생: {e}")
            await asyncio.sleep(2)
            
    return np.nan

async def main():
    print("네이버 지도 실측 대중교통 소요시간 수집 파이프라인 시작...")
    coords_df = pd.read_csv(COORDS_PATH)
    
    # 출력 파일 초기화 혹은 불러오기 (이어받기 기능 지원)
    if os.path.exists(OUT_PATH):
        matrix_df = pd.read_csv(OUT_PATH)
        print("기존 수집 파일을 발견했습니다. 미수집 경로를 이어받아 수집합니다.")
    else:
        matrix_df = pd.DataFrame(columns=["region_name", "representative_station", "GBD", "YBD", "CBD", "BBD"])
        
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # 브라우저 기본 크기 설정
        await page.set_viewport_size({"width": 1280, "height": 800})
        
        total_routes = len(REGION_REPRESENTATIVE_STATIONS) * len(DESTINATION_STATIONS)
        current_count = 0
        
        for region, representative in REGION_REPRESENTATIVE_STATIONS.items():
            # 1. 출발지 좌표 확보
            s_lon, s_lat = get_station_coords(coords_df, representative)
            if s_lon is None:
                print(f"경고: {region}의 대표역 {representative}의 좌표를 찾을 수 없습니다.")
                continue
                
            # 기존 레코드 존재 여부 확인
            row_idx = matrix_df[matrix_df["region_name"] == region].index
            if len(row_idx) == 0:
                new_row = {
                    "region_name": region,
                    "representative_station": representative,
                    "GBD": np.nan, "YBD": np.nan, "CBD": np.nan, "BBD": np.nan
                }
                matrix_df = pd.concat([matrix_df, pd.DataFrame([new_row])], ignore_index=True)
                row_idx = [len(matrix_df) - 1]
                
            idx = row_idx[0]
            
            for dest_key, dest_name in DESTINATION_STATIONS.items():
                current_count += 1
                
                # 이미 값이 채워져 있으면 스킵
                if not pd.isna(matrix_df.at[idx, dest_key]):
                    continue
                    
                # 2. 도착지 좌표 확보
                d_lon, d_lat = get_station_coords(coords_df, dest_name)
                if d_lon is None:
                    continue
                    
                print(f"[{current_count}/{total_routes}] 수집 중: {region}({representative}) -> {dest_key}({dest_name})...")
                
                # 3. 경로 검색 수행
                minutes = await collect_one_route(
                    page, 
                    s_lon, s_lat, representative,
                    d_lon, d_lat, dest_name
                )
                
                matrix_df.at[idx, dest_key] = minutes
                print(f"  => 결과: {minutes}분")
                
                # 실시간 파일 저장 (수집 중 튕김 방지)
                matrix_df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
                
        await browser.close()
        
    print(f"네이버 지도 대중교통 실측 수집 완료: {OUT_PATH}")
    print(matrix_df.to_string(index=False))

if __name__ == "__main__":
    asyncio.run(main())
