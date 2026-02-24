import os
from dataclasses import dataclass, field
from typing import List

from dotenv import load_dotenv

load_dotenv()


@dataclass
class CrawlerConfig:
    # Search parameters — edit these before each run
    keywords: List[str] = field(default_factory=lambda: ["software engineer", "backend engineer"])
    location: str = "San Francisco, CA"
    max_jobs_per_source: int = 50
    score_threshold: float = 7.0  # 0–10; only jobs at or above this are saved

    # Resume — place your file here
    resume_path: str = os.path.join(os.path.dirname(__file__), "resume", "my_resume.pdf")

    # LLM
    llm_model: str = "gpt-4o"
    llm_temperature: float = 0.0

    # LinkedIn credentials loaded from .env
    linkedin_email: str = os.getenv("LINKEDIN_EMAIL", "")
    linkedin_password: str = os.getenv("LINKEDIN_PASSWORD", "")

    # Output directory
    output_dir: str = os.path.join(os.path.dirname(__file__), "output")


# Singleton imported by all modules
config = CrawlerConfig()
