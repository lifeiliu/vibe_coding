import hashlib
from abc import ABC, abstractmethod
from typing import List

from scoring.models import JobPosting


class BaseCrawler(ABC):

    @abstractmethod
    async def fetch(self, keywords: List[str], location: str, max_jobs: int) -> List[JobPosting]:
        """Crawl job listings and return raw JobPosting objects."""
        ...

    def _make_job_id(self, source: str, url: str) -> str:
        return hashlib.sha256(f"{source}:{url}".encode()).hexdigest()[:16]
