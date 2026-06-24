from __future__ import annotations
import asyncio
import os
from playwright.async_api import async_playwright, expect
import json
from pydantic import BaseModel
import re
import httpx

async def get_cloudflare_cookies(url: str, max_retries: int = 3) -> list[dict]:
    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    "http://localhost:8191/v1",
                    json={
                        "cmd": "request.get",
                        "url": url,
                        "maxTimeout": 60000
                    }
                )
                data = response.json()
                if data["status"] != "ok":
                    raise Exception(f"FlareSolverr failed: {data['message']}")
                return data["solution"]["cookies"]
        except Exception as e:
            print(f"FlareSolverr attempt {attempt}/{max_retries} failed: {e}")
            if attempt == max_retries:
                raise Exception(f"FlareSolverr failed after {max_retries} attempts.") from e
            await asyncio.sleep(3)

homepage_url = 'https://clutch.co'

# Paste your real browser cookies here
# From Chrome DevTools: Application → Cookies → https://clutch.co

#REAL_COOKIES: list[dict[str, str]] = [
#    {"name": "cf_clearance",  "value": "W09k82T8BLqYicPHUQQrLiFbG815AVeNJiEoqhLjCPU-1779817609-1.2.1.1-2.ZHx.RImL_xJoHRrkD5mQyXPbOXr.NwInTxXMuW6DsNKt2fhbXZG8JGXo1_nCYNqL0mICPq0Hf8JOi2WqdyFqGSFle4uT_mGsxs3BN_At21ARvL265cngOU7F9j9J2zcaIh8KkOBDw0Y0qmehoc0CG1TfTWhMky9Gbg8HJmAN_.jdt5oT1_MME__cBBS._QEMb3Ffxfg47KlbMsNXXOlX2qq3M_zcTV0jpmf4R9knEXlrttmnuN4f3TW9LKBl9o4BMEjw8XPur_zndThZS8GdOA.fKzb4HipsVttb8dBQZ87ZYiG9b2e5dA4xBZ2HfL3Ey.PRBr4eStlPO7avnKwA", "domain": ".clutch.co", "path": "/"},
#    {"name": "__cf_bm",       "value": "xqSaIETAa.PBkV2hLLIAXK8wTfRh_zjKgB9GNkKoVEs-1779817610.675428-1.0.1.1-67INoK9F9vepP7qqQjHN3VHHkZvRkJ0C297oswVNCV5egorvVQ4F1w033RpMHS5WRYszKrZqb5myZsyDh4jv4oF5.RHXetja_MpLBJQxj12lpsMqE0kY40Eu1jGxH9g9", "domain": ".clutch.co", "path": "/"},
#    {"name": "__csrftoken",   "value": "4ae94c536ade5c486a4f9e1e5fbe005495c489911d372caadb47d952380f31625e4faa3d55b3b4c4ac1ed02775e3f79495aef69a2d8886f51f888e746a0454dd|1809893612384", "domain": "clutch.co",  "path": "/"},
#]

class SelectorNotFoundError(Exception):
    def __init__(self, selector: str, url: str):
        self.selector = selector
        self.url = url
        super().__init__(f"Selector '{selector}' was not found on page: {url}")

class ExpectedSchema(BaseModel):
    name: str
    url: str
    sub_topics: list[ExpectedSchema] = []
    breadcrumbs: list[str]

ExpectedSchema.model_rebuild()

async def navigate_with_retry(page, url: str | re.Pattern, max_retry: int = 3):
    number_of_trials = 0
    while number_of_trials < max_retry:
        try:
            if isinstance(url, re.Pattern):
                await page.wait_for_url(url, timeout=60000, wait_until='domcontentloaded')
                return await page.content()
            else:
                response = await page.goto(url, timeout=20000, wait_until='domcontentloaded')
                if response and response.ok:
                    return await page.content()
                else:
                    number_of_trials += 1
        except Exception as e:
            number_of_trials += 1
            print(f"Attempt {number_of_trials} failed: {e}")
            if isinstance(url, re.Pattern):
                await asyncio.sleep(2)
                try:
                    await page.reload(timeout=30000, wait_until='domcontentloaded')
                except Exception:
                    pass
    raise Exception(f"Failed to navigate to '{url}' after {max_retry} attempts")

async def main():
    os.makedirs("result", exist_ok=True)

    solved_cookies = await get_cloudflare_cookies(homepage_url)
    print(f"Got {len(solved_cookies)} cookies from FlareSolverr.")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)

        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/148.0.0.0 Safari/537.36'
            ),
            locale='en-US',
            timezone_id='America/New_York',
            extra_http_headers={
                'accept': (
                    'text/html,application/xhtml+xml,application/xml;'
                    'q=0.9,image/avif,image/webp,image/apng,*/*;'
                    'q=0.8,application/signed-exchange;v=b3;q=0.7'
                ),
                'accept-encoding': 'gzip, deflate, br, zstd',
                'accept-language': 'en-US,en;q=0.9',
                'cache-control': 'no-cache',
                'pragma': 'no-cache',
                'priority': 'u=0, i',
                'upgrade-insecure-requests': '1',
                'sec-ch-ua': '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"',
                'sec-ch-ua-arch': 'x86',
                'sec-ch-ua-bitness': '64',
                'sec-ch-ua-full-version': '148.0.7778.168',
                'sec-ch-ua-full-version-list': (
                    '"Chromium";v="148.0.7778.168", '
                    '"Google Chrome";v="148.0.7778.168", '
                    '"Not/A)Brand";v="99.0.0.0"'
                ),
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-model': '',
                'sec-ch-ua-platform': '"Windows"',
                'sec-ch-ua-platform-version': '10.0.0',
                'sec-fetch-dest': 'document',
                'sec-fetch-mode': 'navigate',
                'sec-fetch-site': 'none',
                'sec-fetch-user': '?1',
            }
        )

        await context.add_cookies([
            {
                "name": c["name"],
                "value": c["value"],
                "domain": c["domain"],
                "path": c.get("path", "/"),
                "secure": c.get("secure", True),
                "sameSite": "Lax"
            }
            for c in solved_cookies
        ])
        print(f"Injected {len(solved_cookies)} cookies.")

        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        if await navigate_with_retry(page, homepage_url):
            with open('result/sitemap.json', 'w') as file:
                json.dump([], file, indent=2)
            print('Output file has been initialized.')

        print(await page.title())

        try:
            section = await page.wait_for_selector('section.homepage-services', timeout=5000)
        except Exception:
            raise SelectorNotFoundError('section.homepage-services', page.url)
        else:
            await section.scroll_into_view_if_needed()
            print('Section scrolled into view.')

        try:
            all_services_btn = await section.wait_for_selector('a[class*=__browse-link]')
        except Exception:
            raise SelectorNotFoundError('all_services_btn', page.url)
        else:
            await all_services_btn.click()

        await navigate_with_retry(page, re.compile(r".*/sitemap"))

        try:
            await expect(page.locator('main div#sitemap')).to_be_visible(timeout=10000)
            print('Sitemap div is visible.')
        except AssertionError:
            raise SelectorNotFoundError('main div#sitemap', page.url)

        categories = await page.query_selector_all('div.sitemap > div.sitemap-wrap:not([data-menu])')
        print(f"Found {len(categories)} categories.")

        category_entries: list[ExpectedSchema] = []

        for category in categories:
            category_item = await category.query_selector(":scope > button")
            category_name = await category_item.inner_text() if category_item else "Unknown"

            entry = ExpectedSchema(
                name=category_name,
                url=f"{homepage_url}/#",
                sub_topics=[],
                breadcrumbs=[category_name]
            )

            await category.click()

            try:
                subcategory_menu = await category.query_selector("ul.sitemap-menu")
                subcategories = await subcategory_menu.query_selector_all(":scope > li:nth-child(n)")
            except Exception:
                raise SelectorNotFoundError('ul.sitemap-menu', page.url)
            
            print(f"{len(subcategories)} has been added to {entry.name}")

            for subcategory in subcategories:
                subcategory_item = await subcategory.query_selector("button")
                subcategory_name = await subcategory_item.inner_text() if subcategory_item else "Unknown"
            
                other_instances_inner_subcategory_elements = []

                if subcategory_item:
                    await subcategory_item.click()
                    try:
                        await subcategory.wait_for_selector(
                            "div.sitemap-section button.title",
                            state="visible",
                            timeout=15000
                        )
                    except Exception:
                        print("there are no inner subcategory elements for", subcategory_name)
                    else:
                        other_instances_inner_subcategory_elements = await subcategory.query_selector_all('div.sitemap-data__menu div.sitemap-section button.title')
                        print(len(other_instances_inner_subcategory_elements), "found for", subcategory_name)
                    
                subcategory_entry = ExpectedSchema(
                    name=subcategory_name,
                    url=entry.url,
                    sub_topics=[],
                    breadcrumbs=[*entry.breadcrumbs, subcategory_name]
                )

                first_instance_inner_subcategory_item = await subcategory_item.query_selector(":scope + a")

                if first_instance_inner_subcategory_item:
                    first_instance_inner_subcategory_name = await first_instance_inner_subcategory_item.inner_text()
                    first_instance_url = await first_instance_inner_subcategory_item.get_attribute("href")
                else:
                    first_instance_inner_subcategory_name = "Unknown"
                    first_instance_url = None

                first_instance_entry = ExpectedSchema(
                    name=first_instance_inner_subcategory_name,
                    url=homepage_url + '/' + first_instance_url,
                    sub_topics=[],
                    breadcrumbs=[*subcategory_entry.breadcrumbs, first_instance_inner_subcategory_name]
                )

                subcategory_entry.sub_topics.append(first_instance_entry)
                    
                for element in other_instances_inner_subcategory_elements:
                    element_name = await element.inner_text() if element else "Unknown"

                    other_instances_entry = ExpectedSchema(
                        name=element_name,
                        url=f"{homepage_url}/#",
                        sub_topics = [],
                        breadcrumbs=[*subcategory_entry.breadcrumbs, element_name]
                    )

                    inner_sub_subcategories = await element.query_selector_all(":scope + div > ul > li > a")
                    for sub_subcategory in inner_sub_subcategories:
                        sub_subcategory_name = await sub_subcategory.inner_text() if sub_subcategory else "Unknown"
                        sub_subcategory_url = await sub_subcategory.get_attribute("href")

                        sub_subcategory_entry = ExpectedSchema(
                            name=sub_subcategory_name,
                            url=f"{homepage_url}/{sub_subcategory_url}",
                            sub_topics=[],
                            breadcrumbs=[*other_instances_entry.breadcrumbs, sub_subcategory_name]
                        )

                        other_instances_entry.sub_topics.append(sub_subcategory_entry)

                    subcategory_entry.sub_topics.append(other_instances_entry)

                entry.sub_topics.append(subcategory_entry)

            category_entries.append(entry)

        with open('result/sitemap.json', 'w') as file:
            json.dump([item.model_dump() for item in category_entries], file, indent=2)
        print(f'Sitemap saved with {len(category_entries)} categories.')

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())