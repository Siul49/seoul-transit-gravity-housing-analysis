import pandas as pd
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
unique_df = pd.read_csv(ROOT / "scratch" / "unique_regions.csv")
sggs = unique_df[["sido", "sgg"]].drop_duplicates().reset_index(drop=True)
for idx, row in sggs.iterrows():
    print(f"{idx+1}. {row['sido']} {row['sgg']}")
