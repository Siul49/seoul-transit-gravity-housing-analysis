from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "real_transaction"
ADMIN_DIR = ROOT / "data" / "raw" / "admin"

BASE = "https://rt.molit.go.kr"
PAGE = f"{BASE}/pt/xls/xls.do?mobileAt="
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 Chrome/124 Safari/537.36"
)

SIDO_TARGETS = [
    ("seoul", "서울특별시", "11000"),
    ("gyeonggi", "경기도", "41000"),
]

YEARS = list(range(2015, 2027))


def curl_bytes(url: str, data: bytes | None = None) -> bytes:
    cmd = [
        "curl.exe",
        "-L",
        "--ssl-no-revoke",
        "-A",
        USER_AGENT,
        "-H",
        f"Referer: {PAGE}",
        "-H",
        "X-Requested-With: XMLHttpRequest",
    ]
    if data is not None:
        cmd += [
            "-H",
            "Content-Type: application/x-www-form-urlencoded; charset=UTF-8",
            "--data",
            data.decode("utf-8"),
        ]
    cmd.append(url)
    return run_curl_capture(cmd)


def curl_to_file(url: str, out_file: Path, data: bytes) -> None:
    cmd = [
        "curl.exe",
        "-L",
        "--ssl-no-revoke",
        "-A",
        USER_AGENT,
        "-H",
        f"Referer: {PAGE}",
        "-H",
        "X-Requested-With: XMLHttpRequest",
        "-H",
        "Content-Type: application/x-www-form-urlencoded; charset=UTF-8",
        "--data",
        data.decode("utf-8"),
        "-o",
        str(out_file),
        url,
    ]
    run_curl_file(cmd)


def run_curl_capture(cmd: list[str]) -> bytes:
    last_error: subprocess.CalledProcessError | None = None
    for attempt in range(1, 4):
        try:
            return subprocess.run(cmd, check=True, capture_output=True).stdout
        except subprocess.CalledProcessError as exc:
            last_error = exc
            print(f"curl retry {attempt}/3 after exit {exc.returncode}")
            time.sleep(attempt)
    raise last_error


def run_curl_file(cmd: list[str]) -> None:
    last_error: subprocess.CalledProcessError | None = None
    for attempt in range(1, 4):
        try:
            subprocess.run(cmd, check=True)
            return
        except subprocess.CalledProcessError as exc:
            last_error = exc
            print(f"curl retry {attempt}/3 after exit {exc.returncode}")
            time.sleep(attempt)
    raise last_error


def get_session_id() -> str:
    html = curl_bytes(PAGE).decode("utf-8", errors="ignore")
    (OUT_DIR / "molit_download_page.html").write_text(html, encoding="utf-8")
    match = re.search(r"jsessionid=([^\";]+)", html)
    if not match:
        raise RuntimeError("Could not find jsessionid on MOLIT download page")
    return match.group(1)


def form_body(sido_name: str, sido_code: str, year: int) -> bytes:
    params = {
        "srhThingNo": "A",
        "srhDelngSecd": "1",
        "srhAddrGbn": "1",
        "srhLfstsSecd": "1",
        "sidoNm": sido_name,
        "sggNm": "",
        "emdNm": "",
        "loadNm": "",
        "areaNm": "",
        "hsmpNm": "",
        "mobileAt": "",
        "srhFromDt": f"{year}-01-01",
        "srhToDt": f"{year}-12-31",
        "srhNewRonSecd": "",
        "srhSidoCd": sido_code,
        "srhSggCd": "",
        "srhEmdCd": "",
        "srhRoadNm": "",
        "srhLoadCd": "",
        "srhHsmpCd": "",
        "srhArea": "",
        "srhFromAmount": "",
        "srhToAmount": "",
        "srhLrArea": "",
    }
    return urlencode(params).encode("utf-8")


def download_admin_codes(sid: str) -> None:
    ADMIN_DIR.mkdir(parents=True, exist_ok=True)
    sido = curl_bytes(f"{BASE}/data/sido.do;jsessionid={sid}")
    (ADMIN_DIR / "molit_sido.json").write_bytes(sido)
    for slug, _, prefix in SIDO_TARGETS:
        data = urlencode({"signguCode": prefix[:2]}).encode("utf-8")
        sgg = curl_bytes(f"{BASE}/data/sgg.do;jsessionid={sid}", data)
        (ADMIN_DIR / f"molit_sgg_{slug}.json").write_bytes(sgg)
        time.sleep(0.2)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sid = get_session_id()
    download_admin_codes(sid)

    check_url = f"{BASE}/pt/xls/ptXlsDownDataCheck.do;jsessionid={sid}"
    csv_url = f"{BASE}/pt/xls/ptXlsCSVDown.do;jsessionid={sid}"

    for slug, sido_name, sido_code in SIDO_TARGETS:
        for year in YEARS:
            out_file = OUT_DIR / f"molit_apt_trade_{slug}_{year}.csv"
            check_file = OUT_DIR / f"molit_apt_trade_{slug}_{year}_check.json"
            if out_file.exists() and out_file.stat().st_size > 1000:
                print(f"skip {out_file.name}")
                continue
            body = form_body(sido_name, sido_code, year)
            check = curl_bytes(check_url, body)
            check_file.write_bytes(check)
            print(f"check {slug} {year}: {check.decode('utf-8', errors='ignore')}")
            curl_to_file(csv_url, out_file, body)
            print(f"saved {out_file.name}: {out_file.stat().st_size:,} bytes")
            time.sleep(0.5)


if __name__ == "__main__":
    main()
