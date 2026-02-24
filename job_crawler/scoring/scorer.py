from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from config import config
from scoring.models import JobPosting, JobRelevanceResponse, ScoredJob

job_relevance_parser = PydanticOutputParser(pydantic_object=JobRelevanceResponse)

_SCORING_TEMPLATE = """
You are an expert recruiter and career advisor. Evaluate how well a job posting matches a candidate's resume.

RESUME:
{resume_text}

JOB POSTING:
Title: {job_title}
Company: {job_company}
Location: {job_location}
Description:
{job_description}

Evaluate the match and provide:
- A relevance score from 0.0 to 10.0 (10 = perfect match, 0 = completely irrelevant)
- A 2–3 sentence explanation of the score
- A list of matching skills/experiences found in both the resume and job posting
- A list of required skills mentioned in the job but not evident in the resume

Be specific about technologies, years of experience, and domain alignment.

{format_instructions}
"""

_prompt = PromptTemplate(
    input_variables=["resume_text", "job_title", "job_company", "job_location", "job_description"],
    template=_SCORING_TEMPLATE,
    partial_variables={"format_instructions": job_relevance_parser.get_format_instructions()},
)

_llm = ChatOpenAI(temperature=config.llm_temperature, model_name=config.llm_model)

_scoring_chain = _prompt | _llm | job_relevance_parser


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def score_job(resume_text: str, job: JobPosting) -> ScoredJob:
    response: JobRelevanceResponse = _scoring_chain.invoke({
        "resume_text": resume_text,
        "job_title": job.title,
        "job_company": job.company,
        "job_location": job.location,
        "job_description": job.description[:4000],
    })
    return ScoredJob(
        **job.model_dump(),
        score=response.score,
        score_reasoning=response.score_reasoning,
        key_matches=response.key_matches,
        key_gaps=response.key_gaps,
    )


def score_jobs_batch(resume_text: str, jobs: list[JobPosting]) -> list[ScoredJob]:
    scored = []
    for i, job in enumerate(jobs):
        print(f"  Scoring {i + 1}/{len(jobs)}: {job.title} @ {job.company}")
        try:
            scored.append(score_job(resume_text, job))
        except Exception as e:
            print(f"  [WARN] Failed to score {job.url}: {e}")
    return scored
