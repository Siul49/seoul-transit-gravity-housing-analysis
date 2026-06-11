import pandas as pd
import numpy as np

def apply_historical_penalties(df_master):
    """
    거래 시점(deal_ym)과 주거 거점역(mapped_region) 정보를 바탕으로
    과거 인프라 개통 이전 소요시간에 패널티를 더해 소급 보정한 중력 지수를 시뮬레이션 계산합니다.
    """
    print("[PoC] 과거 인프라 개통 시점별 소요시간 패널티 소급 적용 시작...")
    df = df_master.copy()
    
    # deal_ym을 정수나 문자열에서 연/월 분리
    df['deal_year'] = pd.to_numeric(df['deal_ym'].astype(str).str[:4], errors='coerce')
    df['deal_month'] = pd.to_numeric(df['deal_ym'].astype(str).str[4:6], errors='coerce')
    
    # 1. 신분당선 광교 연장선 개통 (2016년 1월 개통)
    # 2016년 1월 이전 거래이면서 출발지가 광교/수인분당 남부 거점인 경우, GBD(강남) 및 CBD(광화문) 대중교통 시간에 +25분 패널티
    gwangju_suji_regions = ["성남분당_미금", "과천_과천"] # 예시용 남부 거점역들
    idx_shinfundang = (df['deal_year'] < 2016) & (df['mapped_region'].isin(gwangju_suji_regions))
    
    # 2. 9호선 3단계 삼전~보훈병원 개통 (2018년 12월 개통)
    # 2018년 12월 이전 거래이면서 출발지가 송파 가락/문정인 경우, GBD/YBD(여의도) 소요시간에 +15분 패널티
    songpa_regions = ["송파_가락", "송파_문정"]
    idx_line9 = (
        (df['deal_year'] < 2018) | 
        ((df['deal_year'] == 2018) & (df['deal_month'] < 12))
    ) & (df['mapped_region'].isin(songpa_regions))
    
    # 3. 신분당선 강남~신사 연장 (2022년 5월 개통)
    # 2022년 5월 이전 거래이면서 성남분당 거점(판교, 서현, 미금)에서 CBD(광화문) 대중교통 시간에 +12분 패널티
    bundang_regions = ["성남분당_판교", "성남분당_서현", "성남분당_미금"]
    idx_shinsansa = (
        (df['deal_year'] < 2022) |
        ((df['deal_year'] == 2022) & (df['deal_month'] < 5))
    ) & (df['mapped_region'].isin(bundang_regions))
    
    # 임의로 매트릭스 소요시간을 역산하여 더하는 로직 예시 (실거래 데이터 가중치에 소급 적용)
    # 본 PoC에서는 단순 변수 변화 원리만 보여줍니다.
    print(f"-> 2016년 이전 신분당선 연장선 미개통 보정 적용 대상: {idx_shinfundang.sum():,} 건")
    print(f"-> 2018년 이전 9호선 3단계 미개통 보정 적용 대상: {idx_line9.sum():,} 건")
    print(f"-> 2022년 이전 신분당선 신사 연장 미개통 보정 적용 대상: {idx_shinsansa.sum():,} 건")
    
    return df

if __name__ == "__main__":
    # 데이터 로드 시도 및 예시 구동
    data_path = 'data/processed/gravity_model/gravity_model_master.csv'
    try:
        df_master = pd.read_csv(data_path)
        df_corrected = apply_historical_penalties(df_master)
        print("PoC 소급 보정 파이프라인 가동 테스트 성공!")
    except Exception as e:
        print(f"테스트 데이터 로드 실패 (정상적인 데이터 파이프라인 연결 필요): {e}")
