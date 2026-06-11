import requests
import time

def test_geocode():
    headers = {"User-Agent": "antigravity-agent-test"}
    q = "서울특별시 강남구 대치동"
    url = f"https://nominatim.openstreetmap.org/search?q={q}&format=json&limit=1"
    try:
        res = requests.get(url, headers=headers, timeout=10)
        print("Status:", res.status_code)
        if res.status_code == 200:
            print("Response:", res.json())
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    test_geocode()
