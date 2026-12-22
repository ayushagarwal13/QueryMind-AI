# QueryMind AI

<p align="center">
  <img src="docs/assets/screenshots/querymind-banner.svg" width="100%" alt="QueryMind AI">
</p>

<p align="center">
  <a href="https://querymind-ai-ayush.netlify.app">
    <img src="https://img.shields.io/badge/Live_Demo-Explore_QueryMind_AI-14B8A6?style=for-the-badge">
  </a>
  <a href="docs/QueryMind_AI_Technical_Handbook.pdf">
    <img src="https://img.shields.io/badge/Technical_Handbook-Read_PDF-2563EB?style=for-the-badge">
  </a>

  <a href="https://youtu.be/1X_8g0zJxN8">
    <img src="https://img.shields.io/badge/YouTube-Video_Walkthrough-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube Demonstration">
  </a>

</p>


### Agentic AI & Hybrid RAG-Powered Text-to-SQL Platform

An intelligent database analytics platform that transforms natural-language questions into validated SQL queries and interactive business insights.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_AI-2D6A4F)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)
![Tests](https://img.shields.io/badge/Tests-670_Passed-brightgreen)

## Live Application & Documentation

| Resource | Link |
|---|---|
| Live Application | [Launch QueryMind AI](https://querymind-ai-ayush.netlify.app) |
| Technical Documentation | [33-Page Technical Handbook (PDF)](docs/QueryMind_AI_Technical_Handbook.pdf) |
| API Documentation | [Swagger UI](https://querymind-ai-production-116fe767.up.railway.app/docs) |
| Backend Health | [Health Endpoint](https://querymind-ai-production-116fe767.up.railway.app/health) |

**Note:** The live application is hosted using limited cloud trial resources. Availability may change. Restricted demo access can be requested from the author.

## Project Highlights

| Metric | Verified Result |
|---|---:|
| Agentic workflow | 8 nodes |
| Synthetic database records | 255,500 |
| Median query latency reduction | Up to 98.31% |
| Median embedding latency reduction | 77.13% |
| Execution correctness on selected benchmarks | 10/10 |
| Backend regression tests | 670 passed |
| Production API integration checks | 17 passed |

Performance results are based on selected, measured workloads and are not guarantees for every natural-language query.

## Overview

QueryMind AI enables users to interact with relational databases using natural language instead of manually writing SQL queries.

The platform combines Generative AI, Agentic AI, Hybrid Retrieval-Augmented Generation, graph-based schema linking, deterministic query planning, SQL validation, and controlled database execution.

Unlike conventional LLM-only Text-to-SQL systems, QueryMind AI uses deterministic processing wherever reliable and invokes an LLM only when assistance is required.

## Key Features

- Eight-node LangGraph agentic workflow.
- Natural-language-to-SQL conversion.
- Hybrid RAG using BM25 and FAISS.
- Reciprocal Rank Fusion for combining retrieval rankings.
- Graph-based schema linking and multi-hop join discovery.
- Deterministic query planning with LLM fallback.
- Parameterized SQL generation.
- Automated SQL validation and bounded self-correction.
- Secure read-only database execution.
- Interactive tables, charts, generated SQL and CSV export.
- Persistent user-specific query history and saved results.
- Email OTP verification and password recovery.
- Configurable Brevo and Resend email providers.
- Role-based authorization and administrator dashboard.
- Administrative audit logging.
- Query and authentication rate limiting.
- Separate analytical and application databases.

## System Architecture

```mermaid
flowchart TD

    U[User] --> A[React Frontend - Netlify]
    A --> B[FastAPI Backend - Railway]

    B --> C[Authentication and Authorization]
    C --> D[LangGraph Workflow]

    D --> E[1. Query Understanding]
    E --> F[2. Hybrid Schema Retrieval]
    F --> G[3. Schema Linking]
    G --> H[4. Structured Query Planning]
    H --> I[5. Deterministic SQL Generation]
    I --> J[6. SQL Validation and Repair]
    J --> K[7. Execution Decision]
    K --> L[8. Controlled SQL Execution]

    E -. LLM Fallback .-> O[NVIDIA API]
    H -. LLM Assistance .-> O

    F --> M[BM25 and FAISS]
    G --> N[NetworkX Schema Graph]

    E -. Unsafe or Ambiguous .-> X[Reject or Clarify]
    K -. Validation Failure .-> X

    L --> P[(Neon Analytical PostgreSQL)]
    C --> Q[(Neon Application PostgreSQL)]
    C --> T[Brevo or Resend Email API]

    L --> R[Structured Query Results]
    R --> A
    R --> Q
    X --> A
```

The diagram represents the functional workflow. Successful queries traverse all eight nodes, while unsafe, ambiguous or unsupported queries may terminate earlier.

## Agentic AI Workflow

| Node | Responsibility |
|---|---|
| 1. Query Understanding | Extract intent, entities, metrics, filters, aggregation and requested operation |
| 2. Hybrid Retrieval | Retrieve relevant database schema metadata using BM25, FAISS and RRF |
| 3. Schema Linking | Map business entities to actual columns and discover valid foreign-key paths |
| 4. Query Planning | Construct and validate a structured query plan using Python or LLM assistance |
| 5. SQL Generation | Deterministically compile the plan into parameterized PostgreSQL SQL |
| 6. SQL Validation | Validate SQL syntax, schema, safety and plan consistency with bounded repair |
| 7. Decision | Determine whether execution is permitted or the workflow should terminate |
| 8. Execution | Perform database validation and controlled read-only SQL execution |

## Hybrid RAG Architecture

```mermaid
flowchart LR

    A[Schema Metadata and Query] --> B[BM25 Sparse Retrieval]
    A --> C[MiniLM Embeddings]

    C --> D[FAISS Dense Retrieval]
    B --> E[Reciprocal Rank Fusion]
    D --> E

    E --> F[Ranked Schema Metadata]
    F --> G[Schema Linking]
    G --> H[Structured Query Planning]
```

The retrieval engine combines:

- BM25 for keyword-based sparse retrieval.
- Sentence Transformers for semantic embeddings.
- FAISS for dense vector similarity search.
- Reciprocal Rank Fusion for combining rankings.
- NetworkX for relational join discovery.
- Schema fingerprinting and index reuse to avoid unnecessary index reconstruction.

The embedding model is `sentence-transformers/all-MiniLM-L6-v2`, producing normalized 384-dimensional embeddings on CPU.

The retrieval engine indexes database schema metadata rather than embedding every analytical database record.

## Example Query

**Natural-language question:**

> Show the top 5 cities by total revenue in 2024.

The system identifies the required tables, connects payments to orders and customers, applies the successful-payment and date filters, aggregates revenue by city, and returns the five highest-ranked results.

| City | Total Revenue |
|---|---:|
| Kolkata | 433,568,525.77 |
| Bengaluru | 430,900,235.87 |
| Chandigarh | 408,836,417.42 |
| Mumbai | 404,205,473.28 |
| Delhi | 403,397,565.31 |

The application also exposes the generated SQL, validation status, execution latency and visualization.

## Performance Benchmarks

The following benchmarks were measured locally using selected workloads and independently validated PostgreSQL reference results.

### Query Pipeline Optimization

| Benchmark | Baseline Median | Optimized Median | Reduction |
|---|---:|---:|---:|
| Revenue analysis | 1,575.54 ms | 81.18 ms | 94.85% |
| Product analysis | 2,183.23 ms | 37.01 ms | 98.31% |

### Embedding Optimization

| Metric | Result |
|---|---:|
| Baseline median latency | 471.81 ms |
| Optimized median latency | 107.89 ms |
| Latency reduction | 77.13% |
| Speedup | 4.37x |

### LLM Usage Optimization

| Metric | Baseline | Optimized |
|---|---:|---:|
| LLM API calls | 15 | 0 |
| LLM token consumption | 20,502 | 0 |
| Execution correctness | 10/10 | 10/10 |

The query evaluation used two selected workloads, five warm repetitions per workload, per benchmark phase.

Zero LLM calls on supported workloads does not mean that every query can execute without LLM assistance.

A broader natural-language-to-SQL evaluation remains planned.

## Database

The analytical database contains 255,500 synthetic records generated using Faker.

| Table | Records |
|---|---:|
| Customers | 5,000 |
| Products | 500 |
| Orders | 50,000 |
| Order Items | 150,000 |
| Payments | 50,000 |
| **Total** | **255,500** |

### Analytical Database

- PostgreSQL database: `querymind_db`
- Read-only analytical database role.
- Synthetic retail and transaction data.
- Foreign-key relationships for multi-table analysis.

### Application Database

- PostgreSQL database: `querymind_app_db`
- User accounts and authentication sessions.
- Email verification and password recovery challenges.
- Persistent query history and saved results.
- Rate-limit counters.
- Administrative audit events.

The analytical and application databases use separate access privileges.

## Security

QueryMind AI implements a defense-in-depth approach:

- Early rejection of unauthorized write operations.
- Schema-aware query planning.
- Parameterized SQL generation.
- SQLGlot abstract syntax tree validation.
- Bounded SQL repair and final execution checks.
- Dedicated read-only analytical database role.
- Separate application and analytical databases.
- Query execution timeouts and result limits.
- Argon2id password hashing.
- HMAC-protected email OTP challenges.
- Secure, HttpOnly session cookies in production.
- Password recovery and session management.
- Trusted-origin validation.
- Role-based backend authorization.
- Account-specific query history isolation.
- Authentication and query rate limiting.
- Administrative audit logging.
- Verified TLS database connections.
- Restricted shared demo account without persistent history.

These controls are intended for a production-oriented portfolio demonstration, not a claim of formal security certification.

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python 3.12, JavaScript |
| Backend | FastAPI, Pydantic, SQLAlchemy, Psycopg |
| Agentic AI | LangGraph |
| LLM Integration | NVIDIA API, OpenAI-compatible client |
| Configured LLM | NVIDIA Nemotron 3.5 Lightning |
| Embeddings | Sentence Transformers, all-MiniLM-L6-v2 |
| Deep Learning Runtime | CPU-only PyTorch |
| Dense Retrieval | FAISS CPU |
| Sparse Retrieval | Rank-BM25 |
| Rank Fusion | Reciprocal Rank Fusion |
| Schema Graph | NetworkX |
| SQL Validation | SQLGlot |
| Database | PostgreSQL, Neon |
| Frontend | React.js, Vite |
| Authentication | Argon2id, OTP, Session Cookies |
| Email | Brevo, Resend |
| Containerization | Docker |
| Backend Hosting | Railway |
| Frontend Hosting | Netlify |
| Testing | Pytest |

## Cloud Deployment

```mermaid
flowchart TD

    A[GitHub Repository] --> B[Railway Docker Build]
    B --> C[FastAPI Backend]

    D[React Production Build] --> E[Netlify CDN]
    F[Web Browser] --> E
    E -->|HTTPS API Proxy| C

    C --> G[(Neon Analytical DB)]
    C --> H[(Neon Application DB)]
    C --> I[NVIDIA API]
    C --> J[Brevo Email API]

    K[CPU MiniLM and FAISS] --- C
```

| Component | Deployment |
|---|---|
| Frontend | Netlify |
| Backend | Railway |
| Container | Python 3.12 Linux Docker image |
| Analytical Database | Neon PostgreSQL |
| Application Database | Neon PostgreSQL |
| LLM Inference | Hosted NVIDIA API |
| Embedding Inference | Local CPU inside backend container |
| Email Delivery | Brevo HTTPS API |
| Source Control | GitHub |

The application uses a same-origin Netlify API proxy, preserving browser session-cookie behavior while keeping backend credentials server-side.

## Project Structure

```text
QueryMind-AI/
|
|-- backend/
|   |-- app/
|   |   |-- agents/
|   |   |-- api/
|   |   |-- db/
|   |   |-- llm/
|   |   |-- rag/
|   |   |-- repositories/
|   |   |-- schemas/
|   |   |-- security/
|   |   |-- services/
|   |   |-- templates/
|   |   |-- config.py
|   |   `-- main.py
|   |-- scripts/
|   |-- tests/
|   |-- .dockerignore
|   |-- .env.example
|   |-- Dockerfile
|   |-- requirements.txt
|   `-- requirements-dev.txt
|
|-- frontend/
|   |-- public/
|   |   `-- _redirects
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
|   `-- QueryMind_AI_Technical_Handbook.pdf
|
|-- .gitignore
`-- README.md
```

## Local Installation

### Prerequisites

- Python 3.12
- Node.js and npm
- PostgreSQL
- Git
- NVIDIA API credentials
- Brevo or Resend credentials for email functionality
- Docker Desktop (optional container-based execution)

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

Configure the required database, authentication, NVIDIA and email settings in `.env`.

For local HTTP development only, set `AUTH_COOKIE_SECURE=false` and configure the permitted local origins.

Never commit actual API keys, passwords or private environment files.

### Database Setup

Create two PostgreSQL databases:

- `querymind_db`
- `querymind_app_db`

Use the database initialization scripts and role configuration in the `database` directory.

Initialize the analytical schema and seed synthetic records.

From the backend directory:

```powershell
$env:PYTHONPATH = (Get-Location).Path

python ..\database\seed_data.py
```

Initialize the application schema and apply the migrations in numerical order to their designated databases, respecting the database safety guards.

Database initialization and migrations must be performed using an appropriately privileged database administrator account. Runtime analytical queries must use the restricted reader role.

### Start Backend

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Swagger documentation: http://127.0.0.1:8000/docs

### Frontend Setup

Open a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

Local application: http://127.0.0.1:5173

### Docker Setup

From the backend directory:

```powershell
docker build -t querymind-ai-backend:local .
```

With a correctly configured environment file containing database hosts reachable from the container:

```powershell
docker run --rm --env-file .env.cloud -p 127.0.0.1:8000:8000 querymind-ai-backend:local
```

The Docker image includes the CPU-only runtime and cached embedding model.

## Testing and Validation

### Latest Backend Regression Tests

| Metric | Result |
|---|---:|
| Passed | 670 |
| Skipped | 12 |
| Failed | 0 |

Run from the backend directory:

```powershell
python -m pip install -r requirements-dev.txt

python -m pytest -q
```

Use an appropriate disposable local test database for opted-in PostgreSQL integration testing:

```powershell
$env:QUERYMIND_RUN_DB_TESTS = "1"

python -m pytest -q

Remove-Item Env:QUERYMIND_RUN_DB_TESTS
```

### Release Smoke Testing

```powershell
python -m scripts.release_smoke
```

The earlier local release smoke test completed 13 checks covering authentication, administrator access, query execution, persistent history, saved results and session revocation.

### Additional Integration Verification

| Verification | Result |
|---|---|
| Brevo provider regression testing | 20 passed |
| Existing email-related regression testing | 41 passed |
| Frontend password validation | 12 passed |
| Demo account integration | 11 passed |
| Administrator integration | 4 passed |
| Production API integration | 17 passed |
| Production registration and OTP delivery | Verified |
| Production analytical queries | Verified |
| Write operation rejection | Verified |
| Saved history persistence | Verified |
| History deletion | Verified |
| CSV export | Verified |
| Production password recovery | Verified |

The targeted test suites may overlap with the full regression suite and should not be added together as independent test totals.

## Technical Documentation

The complete 33-page technical handbook covers:

- System architecture and development journey.
- Individual flow diagrams for all eight workflow nodes.
- Hybrid RAG and embedding architecture.
- Database schema and query planning.
- Authentication and security.
- API contracts and endpoints.
- Docker and cloud deployment.
- Verified performance benchmarks.
- Implementation trade-offs and important technical revision points.

[Read the complete QueryMind AI Technical Handbook (PDF)](docs/QueryMind_AI_Technical_Handbook.pdf)

## Current Status

- [x] Backend development
- [x] Frontend development
- [x] Eight-node Agentic AI workflow
- [x] Hybrid RAG implementation
- [x] Database integration
- [x] Authentication and authorization
- [x] Administration and audit logging
- [x] Performance benchmarking
- [x] 670 backend regression tests passed
- [x] Docker containerization
- [x] Cloud deployment
- [x] Production end-to-end smoke testing
- [x] Technical documentation
- [ ] Public video demonstration
- [ ] Broader SQL accuracy evaluation
- [ ] Expanded scalability and load testing

## Future Improvements

- Expanded Text-to-SQL golden evaluation dataset.
- Additional deterministic query patterns.
- Broader semantic accuracy benchmarking.
- Advanced database schema exploration.
- Production monitoring and observability.
- Multi-database support.
- Long-term hosting and scalability testing.

## Author

**Ayush Agarwal**

AI Engineer | Generative AI | Agentic AI | Python

- [GitHub](https://github.com/ayushagarwal13)
- [LinkedIn](https://www.linkedin.com/in/ayush-agarwal-130153220/)
- [Portfolio](https://ayushagarwal-ai.netlify.app/)
- [YouTube](https://www.youtube.com/@ThatAIGuyBuilds)

---

Built to make database intelligence accessible through natural language.


## Product Walkthrough

[Watch the complete YouTube demonstration](https://youtu.be/1X_8g0zJxN8)

### Natural Language Query Workspace

![Query Workspace](docs/assets/screenshots/querymind-composer.jpg)

### Validated Query Results

![Query Results](docs/assets/screenshots/querymind-table.jpg)

### Interactive Data Visualization

![Visualization](docs/assets/screenshots/querymind-chart.jpg)

### Generated SQL

![Generated SQL](docs/assets/screenshots/querymind-sql.jpg)
