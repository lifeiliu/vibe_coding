import asyncio
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

from config import config
from crawlers.indeed import IndeedCrawler
from crawlers.linkedin import LinkedInCrawler
from resume.parser import extract_resume_text
from scoring.scorer import score_jobs_batch
from storage.job_store import deduplicate, load_seen_ids, save_scored_jobs


async def run():
    print(f"\n=== Job Crawler  {datetime.now().strftime('%Y-%m-%d %H:%M')} ===\n")

    # 1. Parse resume
    print(f"[1/6] Parsing resume: {config.resume_path}")
    resume_text = extract_resume_text(config.resume_path)
    print(f"      {len(resume_text)} characters extracted.\n")

    # 2. Load previously seen job IDs
    print("[2/6] Loading seen job IDs...")
    seen_ids = load_seen_ids()
    print(f"      {len(seen_ids)} previously seen jobs.\n")

    # 3. Crawl LinkedIn
    print(f"[3/6] Crawling LinkedIn — keywords={config.keywords}, location={config.location}")
    linkedin_jobs = await LinkedInCrawler().fetch(
        keywords=config.keywords,
        location=config.location,
        max_jobs=config.max_jobs_per_source,
    )
    print(f"      {len(linkedin_jobs)} LinkedIn jobs found.\n")

    # 4. Crawl Indeed
    print(f"[4/6] Crawling Indeed — keywords={config.keywords}, location={config.location}")
    indeed_jobs = await IndeedCrawler().fetch(
        keywords=config.keywords,
        location=config.location,
        max_jobs=config.max_jobs_per_source,
    )
    print(f"      {len(indeed_jobs)} Indeed jobs found.\n")

    # 5. Deduplicate
    print("[5/6] Deduplicating...")
    all_jobs = deduplicate(linkedin_jobs + indeed_jobs, seen_ids)
    print(f"      {len(all_jobs)} new jobs to score.\n")

    if not all_jobs:
        print("No new jobs to process. Exiting.")
        return

    # 6. Score with LLM
    print(f"[6/6] Scoring {len(all_jobs)} jobs with {config.llm_model}...")
    scored = score_jobs_batch(resume_text, all_jobs)

    passing = sorted(
        [j for j in scored if j.score >= config.score_threshold],
        key=lambda j: j.score,
        reverse=True,
    )
    print(f"\n      {len(passing)}/{len(scored)} jobs at or above threshold ({config.score_threshold}/10).\n")

    if passing:
        save_scored_jobs(passing)
        print("\nTOP MATCHES:")
        for j in passing[:5]:
            print(f"  [{j.score:.1f}] {j.title} @ {j.company}")
            print(f"        {j.url}")
    else:
        print("No jobs above threshold found.")

    print(f"\n=== Done ===\n")


if __name__ == "__main__":
    asyncio.run(run())
