import asyncio
from typing import List
from urllib.parse import quote

from playwright.async_api import async_playwright
from playwright_stealth import stealth_async

from crawlers.base import BaseCrawler
from scoring.models import JobPosting


class IndeedCrawler(BaseCrawler):

    async def fetch(self, keywords: List[str], location: str, max_jobs: int) -> List[JobPosting]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            )

            jobs = []
            for keyword in keywords:
                page = await context.new_page()
                await stealth_async(page)
                keyword_jobs = await self._search_jobs(page, keyword, location, max_jobs)
                jobs.extend(keyword_jobs)
                await page.close()

            await browser.close()
        return jobs

    async def _search_jobs(self, page, keyword: str, location: str, max_jobs: int) -> List[JobPosting]:
        search_url = (
            f"https://www.indeed.com/jobs?q={quote(keyword)}&l={quote(location)}&sort=date"
        )
        await page.goto(search_url, wait_until="networkidle")
        await asyncio.sleep(2)

        cards = await page.query_selector_all("[data-jk]")
        job_keys = []
        for card in cards[:max_jobs]:
            jk = await card.get_attribute("data-jk")
            if jk:
                job_keys.append(jk)

        print(f"  Indeed: found {len(job_keys)} job keys for '{keyword}'")

        jobs = []
        for jk in job_keys:
            url = f"https://www.indeed.com/viewjob?jk={jk}"
            job = await self._scrape_job_detail(page, url)
            if job:
                jobs.append(job)
            await asyncio.sleep(1.0)
        return jobs

    async def _scrape_job_detail(self, page, url: str) -> JobPosting | None:
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(1)

            title = (
                await page.text_content('[data-testid="jobsearch-JobInfoHeader-title"]') or ""
            )
            company = (
                await page.text_content('[data-testid="inlineHeader-companyName"]') or ""
            )
            location = (
                await page.text_content('[data-testid="job-location"]') or ""
            )
            desc_el = await page.query_selector("#jobDescriptionText")
            description = await desc_el.text_content() if desc_el else ""

            return JobPosting(
                id=self._make_job_id("indeed", url),
                source="indeed",
                title=title.strip(),
                company=company.strip(),
                location=location.strip(),
                url=url,
                description=description.strip(),
            )
        except Exception as e:
            print(f"  [WARN] Indeed scrape failed for {url}: {e}")
            return None
