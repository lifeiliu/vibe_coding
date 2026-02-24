import asyncio
import json
from pathlib import Path
from typing import List
from urllib.parse import quote

from playwright.async_api import BrowserContext, Page, async_playwright
from playwright_stealth import stealth_async

from config import config
from crawlers.base import BaseCrawler
from scoring.models import JobPosting

_COOKIE_FILE = Path(__file__).parent.parent / ".linkedin_cookies.json"


class LinkedInCrawler(BaseCrawler):

    async def fetch(self, keywords: List[str], location: str, max_jobs: int) -> List[JobPosting]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=50)
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
            )

            await self._load_or_login(context)

            jobs = []
            for keyword in keywords:
                page = await context.new_page()
                await stealth_async(page)
                keyword_jobs = await self._search_jobs(page, keyword, location, max_jobs)
                jobs.extend(keyword_jobs)
                await page.close()

            await self._save_cookies(context)
            await browser.close()

        return jobs

    async def _load_or_login(self, context: BrowserContext) -> None:
        if _COOKIE_FILE.exists():
            cookies = json.loads(_COOKIE_FILE.read_text())
            await context.add_cookies(cookies)
            page = await context.new_page()
            await page.goto("https://www.linkedin.com/feed/", wait_until="networkidle")
            if "login" not in page.url and "checkpoint" not in page.url:
                await page.close()
                print("  LinkedIn: reusing saved session.")
                return
            await page.close()
        await self._login(context)

    async def _login(self, context: BrowserContext) -> None:
        print("  LinkedIn: logging in...")
        page = await context.new_page()
        await stealth_async(page)
        await page.goto("https://www.linkedin.com/login", wait_until="networkidle")
        await page.fill("#username", config.linkedin_email)
        await page.fill("#password", config.linkedin_password)
        await asyncio.sleep(1.5)
        await page.click('[data-litms-control-urn="login-submit"]')
        await page.wait_for_url("**/feed/**", timeout=20000)
        print("  LinkedIn: login successful.")
        await page.close()

    async def _search_jobs(self, page: Page, keyword: str, location: str, max_jobs: int) -> List[JobPosting]:
        search_url = (
            f"https://www.linkedin.com/jobs/search/?"
            f"keywords={quote(keyword)}&location={quote(location)}"
        )
        await page.goto(search_url, wait_until="networkidle")
        await asyncio.sleep(2)

        job_urls = await self._collect_job_urls(page, max_jobs)
        print(f"  LinkedIn: found {len(job_urls)} job URLs for '{keyword}'")

        jobs = []
        for url in job_urls:
            job = await self._scrape_job_detail(page, url)
            if job:
                jobs.append(job)
            await asyncio.sleep(1.5)
        return jobs

    async def _collect_job_urls(self, page: Page, max_jobs: int) -> List[str]:
        urls = set()
        for _ in range(10):  # max 10 scroll attempts
            cards = await page.query_selector_all("a.job-card-container__link")
            for card in cards:
                href = await card.get_attribute("href")
                if href and "/jobs/view/" in href:
                    urls.add("https://www.linkedin.com" + href.split("?")[0])
            if len(urls) >= max_jobs:
                break
            await page.evaluate(
                "document.querySelector('.jobs-search-results-list')?.scrollBy(0, 800)"
            )
            await asyncio.sleep(1.5)
        return list(urls)[:max_jobs]

    async def _scrape_job_detail(self, page: Page, url: str) -> JobPosting | None:
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(1)

            title = await page.text_content("h1.t-24") or ""
            company_el = await page.query_selector(
                ".job-details-jobs-unified-top-card__company-name a"
            )
            company = await company_el.text_content() if company_el else ""
            location_el = await page.query_selector(
                ".job-details-jobs-unified-top-card__bullet"
            )
            location = await location_el.text_content() if location_el else ""
            desc_el = await page.query_selector("#job-details")
            description = await desc_el.text_content() if desc_el else ""

            return JobPosting(
                id=self._make_job_id("linkedin", url),
                source="linkedin",
                title=title.strip(),
                company=company.strip(),
                location=location.strip(),
                url=url,
                description=description.strip(),
            )
        except Exception as e:
            print(f"  [WARN] LinkedIn scrape failed for {url}: {e}")
            return None

    async def _save_cookies(self, context: BrowserContext) -> None:
        cookies = await context.cookies()
        _COOKIE_FILE.write_text(json.dumps(cookies, indent=2))
