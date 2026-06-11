import pandas as pd
import json
import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

print("1. Starting...")
ROOT = Path(r"c:\Users\kksu1\Documents\데사")
COORDS_PATH = ROOT / "data" / "processed" / "gravity_model" / "subway_station_coords.csv"
UNIQUE_REGIONS_PATH = ROOT / "scratch" / "unique_regions.csv"
CACHE_PATH = ROOT / "data" / "processed" / "gravity_model" / "dong_geocode_cache.json"

print("2. Reading files...")
coords_df = pd.read_csv(COORDS_PATH)
unique_df = pd.read_csv(UNIQUE_REGIONS_PATH)

print("3. Loading cache...")
cache = {}
if os.path.exists(CACHE_PATH):
    with open(CACHE_PATH, "r", encoding="utf-8") as f:
        cache = json.load(f)

print("4. Importing mapping...")
from scripts.map_dongs_to_stations import get_station_coords, STATIONS_MAPPING

print("5. Resolving representative station coords...")
station_coords = {}
for key, stations in STATIONS_MAPPING.items():
    for s in stations:
        if s not in station_coords:
            lon, lat = get_station_coords(coords_df, s)
            if lon is None:
                print(f"Failed for representative station: {s}")
            else:
                station_coords[s] = (lon, lat)

print(f"6. Iterating through dongs (total {len(unique_df)})...")
for idx, row in unique_df.iterrows():
    sido = row["sido"]
    sgg = row["sgg"]
    dong = row["dong"]
    sgg_key = f"{sido} {sgg}"
    
    if idx % 50 == 0:
        print(f"  Processed {idx} dongs...")

print("7. Complete!")
