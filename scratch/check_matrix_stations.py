import pandas as pd
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
MATRIX_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_travel_time_matrix_naver_v4.csv"

if MATRIX_PATH.exists():
    df = pd.read_csv(MATRIX_PATH)
    print("Columns:", df.columns.tolist())
    print("Total rows:", len(df))
    print("Stations in matrix:", df["representative_station"].tolist())
else:
    print("Matrix file not found!")
