import pandas as pd
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
df = pd.read_csv(COORDS_PATH)

for term in ["동두천", "소요", "연천"]:
    match = df[df["역사명"].str.contains(term, na=False)]
    print(f"--- Matches for {term} ---")
    print(match)
