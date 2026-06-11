import pandas as pd

def main():
    path = 'data/processed/gravity_model/subway_travel_time_matrix_naver_v4.csv'
    df = pd.read_csv(path)
    print("기존 1.0분 값의 개수:")
    print((df == 1.0).sum())
    
    # representative_station과 region_name 제외한 컬럼에서 1.0 -> 5.0 치환
    for col in df.columns:
        if col not in ['region_name', 'representative_station']:
            df[col] = df[col].replace(1.0, 5.0)
            
    df.to_csv(path, index=False, encoding='utf-8-sig')
    print("\n치환 완료 후 1.0분 값의 개수:")
    print((df == 1.0).sum())
    print("치환이 완료되었습니다.")

if __name__ == '__main__':
    main()
