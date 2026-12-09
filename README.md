# QueryMind AI

### Agentic AI & Hybrid RAG-Powered Text-to-SQL Platform

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_AI-green)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791)
![Tests](https://img.shields.io/badge/Tests-653_Passed-brightgreen)
![Version](https://img.shields.io/badge/Version-1.0.0-blue)

## Overview

QueryMind AI is an agentic Text-to-SQL platform that enables
users to interact with relational databases through natural
language instead of manually writing SQL queries.

The platform combines deterministic query processing,
hybrid Retrieval-Augmented Generation (RAG), graph-based
schema linking, intelligent query planning, automated SQL
validation, and controlled database execution.

QueryMind AI prioritizes accuracy, security, low latency,
and efficient LLM usage.

## Key Features

- Eight-node LangGraph agentic workflow.
- Natural-language-to-SQL conversion.
- Hybrid RAG using BM25 and FAISS.
- Reciprocal Rank Fusion for retrieval.
- Graph-based schema linking and join discovery.
- Deterministic query planning with LLM fallback.
- Automated SQL validation and self-correction.
- Secure read-only database execution.
- Interactive query results and analytics.
- Persistent query history and saved results.
- Email OTP verification and password recovery.
- Role-based access control.
- Administrator dashboard and audit logging.
- Query and authentication rate limiting.
- Separate analytical and application databases.

## System Architecture

```mermaid
flowchart TD

    A[React Frontend] --> B[FastAPI Backend]

    B --> C[Authentication and Authorization]

    C --> D[Agentic Text-to-SQL Workflow]

    D --> E[Query Understanding]
    E --> F[Hybrid Schema Retrieval]
    F --> G[Schema Linking]
    G --> H[Query Planning]
    H --> I[SQL Generation]
    I --> J[SQL Validation]
    J --> K[Execution Decision]
    K --> L[Controlled SQL Execution]

    F --> M[BM25 and FAISS]
    G --> N[Schema Relationship Graph]

    H -. LLM Fallback .-> O[NVIDIA API]
    I -. LLM Assistance .-> O

    L --> P[(Analytical PostgreSQL)]

    C --> Q[(Application PostgreSQL)]
    L --> R[Structured Query Results]
    R --> A
    R --> Q
```

## Agentic AI Workflow

| Node | Responsibility |
|------|----------------|
| 1. Query Understanding | Intent, entities, metrics, filters and aggregation extraction |
| 2. Hybrid Retrieval | Relevant table and column metadata retrieval |
| 3. Schema Linking | Entity mapping and foreign-key path discovery |
| 4. Query Planning | Deterministic or LLM-assisted query planning |
| 5. SQL Generation | Schema-grounded SQL generation |
| 6. SQL Validation | Syntax, schema and safety validation with bounded repair |
| 7. Decision | Controlled execution or rejection |
| 8. Execution | Read-only SQL execution and structured results |

## Hybrid RAG Architecture

QueryMind AI combines sparse and dense retrieval techniques
to identify relevant database schema information.

- BM25 for keyword-based sparse retrieval.
- Sentence Transformers for semantic embeddings.
- FAISS for dense vector similarity search.
- Reciprocal Rank Fusion for combining retrieval rankings.
- Graph-based foreign-key relationship discovery.
- Schema-grounded context for SQL planning and generation.

## Performance Benchmarks

The following results were measured locally using selected
benchmark workloads.

### Query Pipeline Optimization

| Benchmark | Baseline Median | Optimized Median | Reduction |
|-----------|----------------:|-----------------:|----------:|
| Revenue analysis | 1575.54 ms | 81.18 ms | 94.85% |
| Product analysis | 2183.23 ms | 37.01 ms | 98.31% |

### Embedding Optimization

| Metric | Result |
|--------|-------:|
| Baseline median latency | 471.81 ms |
| Optimized median latency | 107.89 ms |
| Latency reduction | 77.13% |
| Speedup | 4.37x |

### LLM Usage Optimization

| Metric | Baseline | Optimized |
|--------|---------:|----------:|
| LLM API calls | 15 | 0 |
| LLM token consumption | 20,502 | 0 |
| Execution correctness | 10/10 | 10/10 |

These results demonstrate optimization on selected query
patterns rather than universal performance or accuracy.

A broader SQL execution accuracy evaluation across diverse
natural-language questions is planned.

## Database

The analytical database contains 255,500 synthetic records.

| Table | Records |
|-------|--------:|
| Customers | 5,000 |
| Products | 500 |
| Orders | 50,000 |
| Order Items | 150,000 |
| Payments | 50,000 |
| Total | 255,500 |

Synthetic data is generated using Faker.

The application database separately manages user accounts,
sessions, verification challenges, query history, saved
results, rate limits, and security audit events.

## Security

QueryMind AI implements multiple security controls:

- Dedicated read-only analytical database role.
- Separate application and analytical databases.
- SQL validation using SQLGlot.
- Query execution timeouts and result limits.
- Argon2id password hashing.
- Email OTP verification.
- Secure session cookies.
- Password recovery with session revocation.
- Role-based authorization.
- Account-specific query history isolation.
- Trusted-origin validation.
- Authentication and query rate limiting.
- Administrative audit logging.

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| Programming Language | Python 3.12, JavaScript |
| Backend | FastAPI, Pydantic, SQLAlchemy |
| Agentic AI | LangGraph, LangChain |
| LLM | NVIDIA API |
| Embeddings | Sentence Transformers |
| Vector Search | FAISS |
| Sparse Retrieval | BM25 |
| Graph Processing | NetworkX |
| SQL Validation | SQLGlot |
| Database | PostgreSQL |
| Frontend | React.js, Vite |
| Authentication | Argon2id, OTP, Session Cookies |
| Email Service | Resend |
| Testing | Pytest |

## Project Structure

```text
QueryMind-AI/
|
|-- backend/
|   |-- app/
|   |   |-- agents/
|   |   |-- api/
|   |   |-- db/
|   |   |-- repositories/
|   |   |-- schemas/
|   |   |-- security/
|   |   |-- services/
|   |   |-- templates/
|   |   |-- config.py
|   |   `-- main.py
|   |-- scripts/
|   |-- tests/
|   |-- .env.example
|   `-- requirements.txt
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- lib/
|   |   `-- pages/
|   `-- package.json
|
|-- database/
|   `-- migrations/
|
|-- benchmarks/
|-- docs/
|-- .gitignore
`-- README.md
```

## Local Installation

### Prerequisites

- Python 3.12
- Node.js and npm
- PostgreSQL
- NVIDIA API access
- Resend API access for email functionality
- Git

### Clone Repository

```bash
git clone https://github.com/ayushagarwal13/QueryMind-AI.git
cd QueryMind-AI
```

### Backend Setup

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

Copy-Item .env.example .env
```

Configure the environment variables in `.env`.

Never commit actual credentials or API keys.

### Database Setup

Create two PostgreSQL databases:

- querymind_db
- querymind_app_db

Use the database initialization and role configuration scripts
in the database directory.

Initialize the analytical schema and seed synthetic records.

From the backend directory:

```powershell
$env:PYTHONPATH = (Get-Location).Path

python ..\database\seed_data.py
```

Initialize the application schema and apply the application
database migrations in numerical order.

Apply migration 006_database_isolation.sql to querymind_db.

Database initialization and migrations must be performed
using an appropriately privileged database administrator
account.

### Start Backend

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

FastAPI documentation:

http://127.0.0.1:8000/docs

### Frontend Setup

Open a separate terminal:

```powershell
cd frontend

npm install

npm run dev
```

Frontend:

http://127.0.0.1:5173

## Testing

QueryMind AI has successfully passed 653 automated tests,
including opted-in PostgreSQL integration tests.

Run the test suite from the backend directory:

```powershell
python -m pytest -q
```

Run with local database integration tests enabled:

```powershell
$env:QUERYMIND_RUN_DB_TESTS = "1"

python -m pytest -q

Remove-Item Env:QUERYMIND_RUN_DB_TESTS
```

### Release Smoke Testing

```powershell
python -m scripts.release_smoke
```

The local release smoke test successfully completed
13 checks covering authentication, administrator access,
query execution, persistent history, saved results, and
session revocation.

## Current Status

- [x] Backend development
- [x] Frontend development
- [x] Agentic AI workflow
- [x] Hybrid RAG implementation
- [x] Database integration
- [x] Authentication and authorization
- [x] Administration and audit logging
- [x] Performance benchmarking
- [x] 653 automated tests passed
- [x] Local release smoke testing
- [ ] Cloud deployment
- [ ] Deployed end-to-end testing
- [ ] Broader SQL accuracy evaluation
- [ ] Public video demonstration

## Future Improvements

- Expanded Text-to-SQL evaluation dataset.
- SQL execution accuracy benchmarking.
- Production monitoring and observability.
- Cloud deployment and scalability testing.
- Enhanced database schema exploration.

## Author

**Ayush Agarwal**

AI Engineer | Generative AI | Agentic AI | Python

- GitHub: https://github.com/ayushagarwal13
- LinkedIn: https://www.linkedin.com/in/ayush-agarwal-130153220/

---

Built to make database intelligence accessible through
natural language.