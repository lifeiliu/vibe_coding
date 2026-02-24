import json
from datetime import datetime
from pathlib import Path
from typing import List, Set

from config import config
from scoring.models import JobPosting, ScoredJob


def load_seen_ids() -> Set[str]:
    seen = set()
    output_dir = Path(config.output_dir)
    if not output_dir.exists():
        return seen
    for f in output_dir.glob("jobs_*.json"):
        try:
            data = json.loads(f.read_text())
            for job in data:
                if "id" in job:
                    seen.add(job["id"])
        except (json.JSONDecodeError, KeyError):
            pass
    return seen


def deduplicate(jobs: List[JobPosting], seen_ids: Set[str]) -> List[JobPosting]:
    new_jobs = [j for j in jobs if j.id not in seen_ids]
    dupes = len(jobs) - len(new_jobs)
    if dupes:
        print(f"  Deduplication: skipped {dupes} already-seen jobs.")
    return new_jobs


def save_scored_jobs(scored_jobs: List[ScoredJob]) -> Path:
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    output_path = output_dir / f"jobs_{today}.json"

    existing = []
    if output_path.exists():
        try:
            existing = json.loads(output_path.read_text())
        except json.JSONDecodeError:
            existing = []

    new_entries = [job.model_dump() for job in scored_jobs]
    all_entries = existing + new_entries

    output_path.write_text(json.dumps(all_entries, indent=2, ensure_ascii=False))
    print(f"  Saved {len(new_entries)} new jobs → {output_path}")
    return output_path
