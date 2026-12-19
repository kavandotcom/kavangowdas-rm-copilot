# Resource Management Copilot – Build Plan

Nov 23, 2026 · @Zoftware Labs

## What you'll build

A chat assistant for resource managers that answers questions from a database, from policy documents, or both, and suggests bench employees for new projects. You build it from scratch on your Mac at your own pace, stage by stage, then deploy it to the cloud.

It has four capabilities, chosen by one agent:

1. **Data questions (text-to-SQL):** "How many people in India have been on bench for more than 30 days, by skill?"
2. **Policy Q&A (RAG):** "What happens to an employee after 60 days on bench?", answered from PDFs with citations.
3. **Bench-to-project matching:** "Who on bench fits a Java + AWS project starting next month?", using skill embeddings plus SQL filters.
4. **Mixed questions:** "Which bench employees in Bangalore are past the 60-day policy limit?" needs SQL and the policy together.

By the end you'll have built and can explain agents, tool calling, RAG, text-to-SQL, embeddings, memory, guardrails, evaluation, observability, MCP and deployment.

## Architecture

&#91;embedded content: architecture · UI to agent to three tools on one Postgres\]

Every question passes through the API's guardrails to one LangGraph agent, which calls one or more tools and writes the final answer. An MCP server (Phase 7) exposes the same three tools to outside clients.

## Tech stack

Everything runs locally in Docker except the LLM API. The tools are free or open source, and the LLM runs on Gemini's free tier, so the build costs nothing. Free-tier prompts may be used by Google to improve its products, which is fine because all data here is synthetic.

| Layer | Tool | Why |
| --- | --- | --- |
| LLM | Google Gemini Flash (free tier, AI Studio key); Ollama + Llama as offline backup | Free, strong tool calling; rate limits teach retries and caching; Ollama covers limit-hit days |
| Second provider | AWS Bedrock (Claude or Llama), added in Phase 6 | Shows a provider-agnostic design and uses your AWS background |
| Agent framework | LangGraph (+ LangChain components) | Industry standard for stateful agents, tool calling and human-in-the-loop |
| Backend | FastAPI (async), Pydantic, SQLAlchemy, Alembic | Same as your KPMG stack, so you go deeper rather than wider |
| Database | PostgreSQL 16 + pgvector | One store for business data, embeddings and chat memory |
| Document parsing | PyMuPDF or Unstructured | PDF to text with page numbers for citations |
| Keyword search | Postgres full-text search (BM25-style) | Hybrid search without another service |
| Reranker | Cross-encoder (bge-reranker-base) via sentence-transformers | Real reranking model, runs on CPU |
| Embeddings | Gemini Embedding (or bge-small locally) | Free tier; compare two models in evaluation |
| Cache | Redis | Semantic cache and rate limiting |
| Frontend | React + Vite + TypeScript, from Stage 0 | Streaming chat UI with citations and tool steps |
| Evaluation | RAGAS (RAG), custom SQL execution-accuracy suite, DeepEval (LLM-as-judge) | The three evaluation types interviewers ask about |
| Observability | Langfuse (self-hosted in Docker) | Traces, token cost, latency, prompt versions |
| Guardrails | Presidio (PII), custom prompt-injection checks, sqlglot | Covers input, output and SQL safety |
| MCP | Python MCP SDK | Exposes your tools to Claude Desktop or VS Code |
| DevOps | Docker Compose, GitHub Actions, pytest, ruff | CI on every push |
| Cloud | AWS: ECS Fargate or EC2, RDS Postgres, Secrets Manager, CloudWatch | Deploy once you're done, then tear it down to save cost |

## Data

Use only synthetic data that you generate yourself. Never copy KPMG schema files, rows or code to your laptop. Build the schema fresh from the domain concepts you already understand.

**Tables (about 10, designed by you):**

| Table | Holds |
| --- | --- |
| employees | id, name, grade, location, country, practice, manager\_id, join\_date |
| skills / employee\_skills | skill list and proficiency per employee |
| projects | id, client, start/end date, location, required skills, status |
| allocations | employee, project, % allocation, start/end date |
| forecast\_hours | employee, month, forecast vs actual hours |
| bench | employee, bench\_start\_date, reason, status |
| bench\_daily\_snapshot | daily headcount for trend questions |
| chat\_sessions / chat\_messages | conversation memory |
| doc\_chunks | policy chunks + embeddings + page numbers |
| audit\_log | per-request traces, tokens, cost |

**Synthetic data:** a Python script using Faker generates about 2,000 employees, 150 projects and 12 months of allocations and forecasts. Seed it so the numbers are reproducible.

**Documents:** write (or have an LLM draft) 6–8 short policy PDFs: bench policy, allocation rules, leave impact on utilisation, skill-taxonomy guide, project staffing SOP, plus a few sample project SOWs. These feed RAG.

**Eval sets:** about 60 questions with the correct SQL result, and about 40 policy questions with the expected answer and source page. You build them alongside each phase.

NOTE: Before I implement abything here, I 1st learn about it and then start it here. So Give me list of things to learn before implementing

## Phases

There are 9 stages (0–8), worked at your own pace: move on when a stage's "Done when" check passes. Weeks are rough estimates only. Each phase ends with something working that you can demo and explain, and you commit to GitHub after every phase.

| # | Phase | Weeks | Build | Learn | Done when |
| --- | --- | --- | --- | --- | --- |
| 0 | Foundations | 1 | Repo, Docker Compose (Postgres + pgvector, Redis), FastAPI skeleton, schema with Alembic, Faker data script, React + Vite page calling /health, first Gemini call with 429 retry | Async FastAPI, Alembic, Docker networking | `docker compose up` gives a seeded DB, a /health endpoint the React page shows, and a working Gemini call |
| 1 | Text-to-SQL tool | 2 | Schema catalog, table retrieval, SQL generation, sqlglot validation, EXPLAIN, repair loop, answer synthesis | Prompting for SQL, structured output, few-shot examples | 60-question SQL eval runs and reports execution accuracy |
| 2 | RAG over policies | 2 | PDF ingestion, chunking (fixed vs recursive vs semantic), embeddings, hybrid search, cross-encoder rerank, citations | Chunking trade-offs, BM25 vs vector, RRF, reranking | Policy answers show page citations; RAGAS faithfulness and context-precision measured |
| 3 | Agent + tools | 2 | LangGraph agent with SQL, RAG and matching tools; streaming; persistent memory; human approval step | Tool calling, ReAct, state graphs, checkpointers, HITL | Mixed questions work; the UI streams the steps the agent takes |
| 4 | Matching | 1 | Skill-profile embeddings, filter on availability + location in SQL, LLM ranking with reasons | Embedding similarity + structured filters | "Who fits project X?" returns a ranked list with reasons |
| 5 | Guardrails + safety | 1 | PII masking, prompt-injection checks, role-based data access, rate limits, semantic cache | OWASP LLM Top 10, caching strategies | Injection and PII test cases pass; cache hit rate shows in logs |
| 6 | Evaluation + observability | 1.5 | Langfuse tracing, token and cost per request, DeepEval judge, model comparison (incl. Bedrock), CI runs evals | LLM-as-judge, regression testing, cost tracking | GitHub Actions runs tests + evals on every push |
| 7 | MCP + UI polish | 0.5 | MCP server exposing your tools; React UI with citations and feedback buttons | MCP protocol, user feedback loops | Claude Desktop or VS Code can call your tools |
| 8 | Deploy to AWS | 1 | ECS Fargate (or EC2), RDS, Secrets Manager, CloudWatch; a teardown script | Container deployment, IAM, cost control | Public URL works, then is torn down to save money |

Keep a short notes file per phase: what you built, one design decision and why, and one problem you hit. Those notes become your interview answers.

## Laptop setup and folder structure

Your Mac with 16 GB RAM runs all of this, Ollama included. Install:

- [ ] Homebrew, plus Docker Desktop (or OrbStack, lighter)
- [ ] Python 3.12 with uv (package manager), Node 20+
- [ ] VS Code with the Python, Docker and REST Client extensions
- [ ] Git + a new GitHub repo (`rm-copilot`)
- [ ] A Gemini API key from Google AI Studio (free tier)
- [ ] Optional: Ollama, an AWS free-tier account (Phase 8)

```
rm-copilot/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routes (chat, ingest, admin)
│   │   ├── core/           # config, logging, security
│   │   ├── db/             # models, session, migrations
│   │   ├── llm/            # provider wrapper (OpenAI, Bedrock, Ollama)
│   │   ├── agent/          # LangGraph graph, state, nodes
│   │   ├── tools/
│   │   │   ├── sql/        # catalog, retrieval, generate, validate
│   │   │   ├── rag/        # ingest, chunk, embed, search, rerank
│   │   │   └── matching/   # skill profiles, ranking
│   │   ├── guardrails/     # PII, injection, access control
│   │   ├── memory/         # chat history, summaries
│   │   └── mcp_server/     # MCP tool exposure
│   ├── evals/              # SQL + RAG eval sets and runners
│   ├── tests/
│   └── alembic/
├── frontend/               # React + Vite chat UI
├── data/
│   ├── generate.py         # Faker synthetic data
│   └── policies/           # policy PDFs
├── infra/                  # AWS deploy + teardown
├── docs/notes/             # one notes file per phase
├── .github/workflows/      # CI: tests + evals
└── docker-compose.yml
```

## Decisions

- Laptop: Mac, 16 GB RAM
- LLM: Gemini free tier; Ollama as backup
- Time: flexible, stage by stage, no fixed weekly hours
- Frontend: React from the start
- Workflow: a new chat per stage inside the Interview Prep project

* [ ] Still open: AWS or Azure for Stage 8 (decide when you get there)
