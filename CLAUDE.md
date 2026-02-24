# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projects Overview

This home directory contains several independent projects:

| Project | Location | Type |
|---|---|---|
| `ice_breaker` | `~/workspace/ice_breaker/` | Python LangChain LLM agent (primary) |
| `Medium` | `~/PycharmProjects/Medium/` | Python RAG with Pinecone |
| `pycode` | `~/workspace/pycode/` | Python LangChain experiments |
| `IntJava` | `~/workspace/IntJava/` | Java educational (Maven) |

---

## ice_breaker

**Purpose:** Takes a person's name, finds their LinkedIn profile via Tavily web search, scrapes it via ProxyCurl API, and uses OpenAI GPT to generate a structured summary + interesting facts.

### Running

```bash
cd ~/workspace/ice_breaker
python ice_breaker.py
```

No formal build/test system — run scripts directly with Python.

### Required environment variables (`.env`)

```
OPENAI_API_KEY=
PROXYCURL_API_KEY=
TAVILY_API_KEY=
```

### Architecture

```
Name input
  → linkedin_lookup_agent.py  (LangChain ReAct agent)
      → tools/tools.py         (Tavily search → LinkedIn URL)
  → third_parties/linkedin.py  (ProxyCurl API → profile JSON)
  → ice_breaker.py             (ChatOpenAI + PromptTemplate → structured output)
  → output_parser.py           (Pydantic: Summary{summary, facts[]})
```

- **Agent pattern:** `linkedin_lookup_agent.py` uses `create_react_agent` with a Tavily search tool to find the LinkedIn profile URL.
- **Mock mode:** `linkedin.py` can return a local JSON fixture instead of calling ProxyCurl — controlled by a `mock` flag.
- **Output:** `PydanticOutputParser` with `Summary` model (Pydantic `BaseModel`) containing `summary: str` and `facts: List[str]`.
- **Dependencies managed with Pipenv** (`Pipfile`); key packages: `langchain`, `langchain-openai`, `langchain-community`, `python-dotenv`, `pydantic`.

---

## Medium (RAG / Pinecone)

**Purpose:** Document ingestion into Pinecone vector store and retrieval-augmented generation.

### Running

```bash
cd ~/PycharmProjects/Medium
pipenv install
pipenv run python ingestion.py   # load & embed documents into Pinecone
pipenv run python main.py        # query the RAG chain
```

### Architecture

- `ingestion.py`: `TextLoader` → `CharacterTextSplitter` (1000-char chunks) → `OpenAIEmbeddings` → Pinecone index
- `main.py`: loads Pinecone store → LangChain retrieval chain (hub prompt) → ChatOpenAI response
- Python 3.12, `black` available for formatting

---

## IntJava

```bash
cd ~/workspace/IntJava
mvn clean install   # build
mvn test            # run tests
```

---

## Common Patterns

- All Python projects use `python-dotenv` — load credentials from `.env`, never hardcode.
- Pipenv is the dependency manager for all Python projects (`pipenv install`, `pipenv run`).
- LangChain version varies by project; `ice_breaker` targets ~0.3.x, `pycode` uses legacy 0.0.352.
