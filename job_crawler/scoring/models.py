from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    id: str
    source: str  # "linkedin" or "indeed"
    title: str
    company: str
    location: str
    url: str
    description: str
    date_posted: Optional[str] = None
    salary_range: Optional[str] = None
    crawled_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ScoredJob(JobPosting):
    score: float = Field(description="Relevance score 0–10 (10 = perfect match)")
    score_reasoning: str = Field(description="Brief explanation of the score")
    key_matches: List[str] = Field(description="Skills/experiences that match this job")
    key_gaps: List[str] = Field(description="Required skills not found in the resume")


class JobRelevanceResponse(BaseModel):
    """LLM output model — parsed by PydanticOutputParser."""
    score: float = Field(description="Relevance score from 0.0 to 10.0")
    score_reasoning: str = Field(description="2–3 sentence explanation of the score")
    key_matches: List[str] = Field(description="List of matching skills/experiences")
    key_gaps: List[str] = Field(description="List of skills required but not in the resume")
