import asyncio
from playwright.async_api import async_playwright
import os

async def main():
    print("Playwright 브라우저 구동 시작...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        # 교대역 -> 강남역 길찾기 URL
        url = "https://map.naver.com/p/directions/127.014431,37.493957,%EA%B5%90%EB%8C%80%EC%97%AD/127.02795,37.49805,%EA%B0%95%EB%82%A8%EC%97%AD/-/transit?c=15.00,0,0,0,dh"
        
        print(f"URL 이동 중: {url}")
        await page.goto(url, wait_until="networkidle", timeout=60000)
        
        # 길찾기 버튼 클릭 시도 (사이드바 리셋 방지 XPath 적용)
        print("정교한 길찾기 버튼 클릭 시도...")
        try:
            # '다시입력' 버튼의 형제 요소인 파란색 길찾기 버튼을 타겟팅
            # a 태그나 button 태그 모두 대응 가능하도록 * 와 contains 적용
            xpath_selectors = [
                '//button[contains(text(), "다시입력")]/following-sibling::button',
                '//a[contains(text(), "다시입력")]/following-sibling::a',
                '//*[contains(text(), "다시입력")]/following-sibling::*',
                '//*[contains(text(), "다시입력")]/parent::*//*[contains(text(), "길찾기") and not(contains(@class, "menu"))]'
            ]
            
            clicked = False
            for xp in xpath_selectors:
                try:
                    locator = page.locator(xp).first
                    if await locator.is_visible():
                        await locator.click()
                        print(f"클릭 성공: XPath '{xp}'")
                        clicked = True
                        break
                except Exception:
                    continue
            
            if not clicked:
                # 클래스 기반으로 직접 클릭 (사이드바 메뉴는 보통 btn_direction 클래스가 없음)
                await page.locator("button.btn_direction").first.click()
                print("클릭 성공: button.btn_direction")
                clicked = True
                
        except Exception as e:
            print("버튼 클릭 실패:", e)
            
        # 클릭 후 비동기 데이터 렌더링 대기 (5초)
        print("비동기 데이터 렌더링 대기 중 (5초)...")
        await page.wait_for_timeout(5000)
        
        # 스크린샷 저장
        os.makedirs("scratch", exist_ok=True)
        await page.screenshot(path="scratch/naver_map_test_after_click_xpath.png")
        print("스크린샷 저장 완료: scratch/naver_map_test_after_click_xpath.png")
        
        # 결과 텍스트 파싱
        text_content = await page.evaluate("() => document.body.innerText")
        print("\n--- 클릭 후 페이지 전체 텍스트 일부 (앞 1000자) ---")
        print(text_content[:1000])
        print("-----------------------------------------------\n")
        
        if "분" in text_content:
            print("성공: '분' 텍스트를 감지했습니다!")
            import re
            times = re.findall(r'(\d+시간\s*\d+분|\d+분)', text_content)
            print("추출된 시간 리스트:", times)
        else:
            print("경고: 대중교통 경로 결과를 여전히 찾지 못했습니다.")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
