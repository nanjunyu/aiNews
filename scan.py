import asyncio
import json
from playwright.async_api import async_playwright

async def scrape_infoq_hotlist():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        # 用字典来存储抓到的数据，闭包里可以修改
        hotlist_container = {"data": None}

        async def capture_response(response):
            if "getHotList" in response.url:
                try:
                    json_data = await response.json()
                    hotlist_container["data"] = json_data
                except:
                    pass

        page.on("response", capture_response)

        await page.goto("https://www.infoq.cn/hotlist?tag=day", wait_until="networkidle")
        await asyncio.sleep(5)  # 等待请求发出

        if hotlist_container["data"] is None:
            print("未捕获到热榜数据")
        else:
            print(json.dumps(hotlist_container["data"], ensure_ascii=False, indent=2))

        await browser.close()
        return hotlist_container["data"]

if __name__ == "__main__":
    asyncio.run(scrape_infoq_hotlist())
