import pandas as pd
import glob
from pathlib import Path

ROOT = Path(r"c:\Users\kksu1\Documents\데사")
RAW_TX_DIR = ROOT / "data" / "raw" / "real_transaction"

def find_header_skip(path):
    with path.open("r", encoding="cp949", errors="replace") as f:
        for i, line in enumerate(f):
            if line.startswith('"NO"') or line.startswith("NO,"):
                return i
    raise ValueError(f"header not found: {path}")

def parse_address_parts(addr):
    parts = str(addr).split()
    if len(parts) < 3:
        return "", "", ""
    sido = parts[0]
    if sido == "서울특별시":
        return sido, parts[1], parts[2]
    if sido == "경기도":
        if len(parts) >= 4 and parts[2].endswith("구"):
            return sido, f"{parts[1]} {parts[2]}", parts[3]
        return sido, parts[1], parts[2]
    return sido, parts[1], parts[2] if len(parts) > 2 else ""

def main():
    csv_files = sorted(RAW_TX_DIR.glob("molit_apt_trade_*.csv"))
    unique_regions = set()
    total_rows = 0
    
    for path in csv_files:
        if "_check" in path.name:
            continue
        print(f"Reading {path.name}...")
        try:
            skip = find_header_skip(path)
            df = pd.read_csv(path, encoding="cp949", skiprows=skip, dtype=str)
            # Remove cancellation trades
            df = df[df["해제사유발생일"].fillna("-").eq("-")]
            total_rows += len(df)
            
            # Parse address
            df["parsed"] = df["시군구"].map(parse_address_parts)
            for item in df["parsed"]:
                unique_regions.add(item) # (sido, sgg, dong)
        except Exception as e:
            print(f"Error reading {path.name}: {e}")
            
    unique_df = pd.DataFrame(list(unique_regions), columns=["sido", "sgg", "dong"])
    unique_df = unique_df[unique_df["sido"].isin(["서울특별시", "경기도"])]
    unique_df = unique_df.sort_values(by=["sido", "sgg", "dong"]).reset_index(drop=True)
    
    print(f"Total rows processed: {total_rows}")
    print(f"Unique dongs in Seoul/Gyeonggi: {len(unique_df)}")
    print(unique_df.groupby("sido")["sgg"].nunique())
    
    # Save to scratch
    out_path = ROOT / "scratch" / "unique_regions.csv"
    unique_df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"Saved to {out_path}")

if __name__ == "__main__":
    main()
