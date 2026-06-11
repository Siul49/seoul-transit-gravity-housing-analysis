import pandas as pd
import json
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
df = pd.read_csv(ROOT / "scratch" / "unique_regions.csv")
coords = pd.read_csv(ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv")
cache_path = ROOT / "data" / "processed" / "gravity_model" / "dong_geocode_cache.json"

cache = {}
if cache_path.exists():
    with open(cache_path, "r", encoding="utf-8") as f:
        cache = json.load(f)

# 역사 매핑 함수 정의
def has_station(row):
    dong = row["dong"].replace("동", "")
    return any(coords["역사명"].str.contains(dong, regex=False, na=False))

total = len(df)
local_count = 0
cached_count = 0
needs_online = 0
first_new = None

for idx, row in df.iterrows():
    key = f"{row['sido']} {row['sgg']} {row['dong']}"
    if has_station(row):
        local_count += 1
    elif key in cache:
        cached_count += 1
    else:
        if first_new is None:
            first_new = key
        needs_online += 1

print(f"Total Unique Dongs: {total}")
print(f" - Local station match count: {local_count}")
print(f" - Nominatim cached count: {cached_count}")
print(f" - Needs geocoding online count: {needs_online}")
print(f" - First new dong to geocode: {first_new}")
