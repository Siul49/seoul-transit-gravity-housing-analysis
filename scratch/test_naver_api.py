import requests

candidates = [
    # 1. v5 dir findtransit
    ("https://map.naver.com/v5/api/dir/findtransit", {
        "start": "127.014431,37.493957,교대",
        "destination": "127.02795,37.49805,강남",
        "departureTime": "2026-06-08T08:00:00",
        "crs": "EPSG:4326",
        "lang": "ko"
    }),
    # 2. p dir findtransit
    ("https://map.naver.com/p/api/dir/findtransit", {
        "start": "127.014431,37.493957,교대",
        "destination": "127.02795,37.49805,강남",
        "departureTime": "2026-06-08T08:00:00",
        "crs": "EPSG:4326",
        "lang": "ko"
    }),
    # 3. v5 dir findtransit (좌표만)
    ("https://map.naver.com/v5/api/dir/findtransit", {
        "start": "127.014431,37.493957",
        "destination": "127.02795,37.49805",
        "departureTime": "2026-06-08T08:00:00",
        "crs": "EPSG:4326",
        "lang": "ko"
    }),
    # 4. p dir findtransit (좌표만)
    ("https://map.naver.com/p/api/dir/findtransit", {
        "start": "127.014431,37.493957",
        "destination": "127.02795,37.49805",
        "departureTime": "2026-06-08T08:00:00",
        "crs": "EPSG:4326",
        "lang": "ko"
    }),
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://map.naver.com/",
    "Accept": "application/json, text/plain, */*"
}

for i, (url, params) in enumerate(candidates):
    print(f"\n--- Test {i+1}: {url} ---")
    try:
        response = requests.get(url, params=params, headers=headers)
        print("Status Code:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            print("Response Keys:", list(data.keys()))
            # 최단 시간 위치 탐색 및 성공 여부
            if "path" in data:
                print("Found 'path' key.")
            elif "routes" in data:
                print("Found 'routes' key.")
            else:
                # 결과 일부 보여주기
                print(str(data)[:200])
        else:
            print("Response Text:", response.text[:200])
    except Exception as e:
        print("Error:", e)
