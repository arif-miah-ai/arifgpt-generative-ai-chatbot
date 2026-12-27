<div align="center">

# ✦ ArifGPT — Generative AI Chatbot

**Bilingual conversational AI · Cloud LLM inference · Real-time streaming**

An end-to-end AI engineering project by **[Arif Miah](https://github.com/arif-miah-ai)**.

[![Live AI Workspace](https://img.shields.io/badge/Live%20AI%20Workspace-Open%20App-13BFA6?style=for-the-badge&logo=streamlit&logoColor=white)](https://arifgpt-generative-ai-chatbot-ai.streamlit.app/)
[![FastAPI Backend](https://img.shields.io/badge/FastAPI-Live%20API-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://arifgpt-generative-ai-chatbot.onrender.com)
[![Swagger UI](https://img.shields.io/badge/Swagger-API%20Docs-85EA2D?style=for-the-badge&logo=swagger&logoColor=black)](https://arifgpt-generative-ai-chatbot.onrender.com/docs)
[![Health Check](https://img.shields.io/badge/Health%20Check-View%20Status-2563EB?style=for-the-badge&logo=render&logoColor=white)](https://arifgpt-generative-ai-chatbot.onrender.com/health)

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![LLM](https://img.shields.io/badge/LLM-GPT--OSS%2020B-412991?style=flat-square)](https://console.groq.com/docs/models)
[![Groq](https://img.shields.io/badge/Groq-Cloud%20Inference-F55036?style=flat-square)](https://groq.com/)
[![LangChain](https://img.shields.io/badge/LangChain-Prompt%20Orchestration-1C3C3C?style=flat-square&logo=langchain&logoColor=white)](https://docs.langchain.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/Local%20tests-18%2F18%20passed-16A34A?style=flat-square)](#testing)
[![License](https://img.shields.io/badge/License-MIT-EAB308?style=flat-square)](LICENSE)

[Overview](#overview) · [Screenshots](#application-screenshots) · [Architecture](#system-architecture) · [Evaluation](#evaluation-and-performance) · [Quick Start](#local-quick-start) · [API](#api-reference) · [Deployment](#deployment) · [Developer](#developer)

</div>

---

## Overview

ArifGPT is a bilingual generative AI application supporting English and বাংলা conversations. The system uses the pretrained **OpenAI GPT-OSS 20B** model through Groq's inference API, a modular FastAPI backend, LangChain Core prompt orchestration, a dark-themed Streamlit interface, and SQLite for local persistent conversation history.

The project demonstrates **LLM application engineering** rather than training or fine-tuning a model from scratch. No local GPU, dataset, or model weights are required.

### Live deployment

| Component | Link |
| :--- | :--- |
| 🌐 Streamlit chatbot | [Open live application](https://arifgpt-generative-ai-chatbot-ai.streamlit.app/) |
| ⚡ FastAPI service | [Open backend](https://arifgpt-generative-ai-chatbot.onrender.com/) |
| 📘 Interactive Swagger UI | [Explore API documentation](https://arifgpt-generative-ai-chatbot.onrender.com/docs) |
| 🩺 Health endpoint | [Check API status](https://arifgpt-generative-ai-chatbot.onrender.com/health) |
| 💻 GitHub source | [View repository](https://github.com/arif-miah-ai/arifgpt-generative-ai-chatbot) |

> [!NOTE]
> The hosted workspace requires a private access code to protect the developer's API quota. Contact the developer for a demo. Render's free instance may take time to wake up, and SQLite history on free hosting is not durable across restarts, redeployments, or spin-downs.

## Application Screenshots

<div align="center">

### English conversational workspace

<a href="https://arifgpt-generative-ai-chatbot-ai.streamlit.app/">
  <img src="assets/screenshots/chartbot_1.webp" alt="ArifGPT English machine learning conversation with dark interface and conversation sidebar" width="100%"/>
</a>

*English answer generation, multiple chat sessions, and a responsive chat interface.*

### Bengali response & inference telemetry

<a href="assets/screenshots/chartbot_2.webp">
  <img src="assets/screenshots/chartbot_2.webp" alt="ArifGPT Bengali answer and response metrics: 2.23 second latency, 0.47 second TTFT, 641 total tokens" width="100%"/>
</a>

*Bengali conversation, generation controls, streaming toggle, latency, TTFT, and token usage from a live cloud response.*

</div>

## Key Features

| AI & conversation | Application engineering |
| :--- | :--- |
| English and Bengali text generation | Modular FastAPI REST backend |
| GPT-OSS 20B cloud inference | Streamlit frontend |
| Real-time incremental text streaming | SQLite session and message persistence |
| Context-aware conversation memory | Service-key authentication and workspace isolation |
| Configurable temperature and token budget | Pydantic validation and safe error handling |
| Response latency and token telemetry | Docker, deployment configuration and CI workflow |

Additional capabilities include chat creation, renaming, clearing, deletion, and export of loaded message history. The default memory window is **five turns including the new turn**.

## System Architecture

```mermaid
flowchart TD
    U["User · বাংলা / English"] --> UI["Streamlit Cloud · Frontend"]
    UI -->|"HTTPS · Service API key and workspace token"| F["FastAPI · Render"]
    F --> C["Chat service · Validation and orchestration"]
    C -->|"Retrieve recent history"| DB[("SQLite · Sessions and messages")]
    C --> LC["LangChain Core · Prompt template"]
    LC --> G["Groq SDK · GPT-OSS 20B"]
    G -->|"Final-answer text chunks"| C
    C -->|"Save completed turn atomically"| DB
    C -->|"NDJSON / JSON response"| F
    F -->|"Stream response"| UI

    classDef frontend fill:#0F766E,color:#FFFFFF,stroke:#2DD4BF,stroke-width:2px;
    classDef backend fill:#1D4ED8,color:#FFFFFF,stroke:#60A5FA,stroke-width:2px;
    classDef model fill:#6D28D9,color:#FFFFFF,stroke:#A78BFA,stroke-width:2px;
    classDef storage fill:#92400E,color:#FFFFFF,stroke:#FBBF24,stroke-width:2px;
    class U,UI frontend;
    class F,C backend;
    class LC,G model;
    class DB storage;
```

<details>
<summary><b>How a chat request works</b></summary>

1. The user submits a question from Streamlit.
2. FastAPI validates the request and authenticates the service and workspace.
3. The chat service retrieves a bounded conversation window from SQLite.
4. LangChain Core builds a structured system, history, and user-message prompt.
5. The Groq SDK streams the GPT-OSS 20B completion.
6. The backend emits text deltas as NDJSON; the frontend updates the answer incrementally.
7. When generation succeeds, the backend commits the user and assistant message pair in one transaction.

</details>

<details>
<summary><b>Database design</b></summary>

```mermaid
erDiagram
    SESSIONS ||--o{ MESSAGES : contains
    SESSIONS {
        string id PK
        string owner
        string title
        string created_at
        string updated_at
        int revision
    }
    MESSAGES {
        int id PK
        string session_id FK
        string role
        string content
        string created_at
        string model
    }
```

Session ownership is derived from a hashed workspace token. Queries are parameterized and owner-scoped; revision checks prevent stale concurrent writes. Conversation history is persisted locally and on a persistent Docker volume, but not durably on the current free Render filesystem.

</details>

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| Language | Python 3.11 |
| LLM | OpenAI GPT-OSS 20B |
| Inference | Groq SDK |
| Prompt orchestration | LangChain Core (structured message templates) |
| Backend | FastAPI, Pydantic, Uvicorn |
| Frontend | Streamlit, HTTPX |
| Storage | SQLite |
| Testing | unittest, FastAPI TestClient, mocked provider |
| Delivery | Git, GitHub Actions, Docker |
| Hosting | Render + Streamlit Community Cloud |

## Evaluation and Performance

### Colab experimentation

The initial Google Colab notebook validated a pretrained language model using five small behavioural smoke tests. Real exported results are included in [artifacts/](artifacts/).

| Metric | Observed result |
| :--- | ---: |
| Behavioural checks passed | **5 / 5** |
| Smoke-test pass rate | **100%** |
| Median end-to-end latency | **6.236 s** |
| Mean total tokens per evaluated request | **192.4** |

| Behavioural check | Result | Latency |
| :--- | :---: | ---: |
| Basic factual knowledge | ✅ Pass | 6.162 s |
| Arithmetic | ✅ Pass | 6.264 s |
| Output formatting | ✅ Pass | 6.231 s |
| Bengali character output | ✅ Pass | 6.325 s |
| Uncertainty handling | ✅ Pass | 6.236 s |

[Experiment configuration](artifacts/experiment_config.json) · [Evaluation metrics CSV](artifacts/evaluation_metrics.csv) · [Evaluation summary CSV](artifacts/evaluation_summary.csv)

### Live cloud response sample

| Metric | Value |
| :--- | ---: |
| End-to-end response latency | **2.23 s** |
| Time to first text (TTFT) | **0.47 s** |
| Total token usage | **641** |

These cloud metrics are from the single response shown in the second screenshot. They are not averaged performance benchmarks, nor directly comparable to the Colab evaluation due to differing prompts and workloads. Passing five checks does **not** mean 100% overall LLM accuracy.

## Project Structure

```text
arifgpt-ai/
├── app/
│   ├── main.py                 # FastAPI application and health
│   ├── __main__.py             # Uvicorn startup
│   ├── schemas.py              # Pydantic request/response models
│   ├── api/routes.py           # REST and streaming routes
│   ├── core/                  # Configuration, authentication, errors
│   ├── database/store.py      # SQLite storage
│   └── services/              # Conversation service and Groq provider
├── frontend/
│   ├── app.py                 # Streamlit interface
│   ├── client.py              # Backend HTTP client
│   └── requirements.txt
├── artifacts/                 # Colab experiment outputs
├── assets/screenshots/        # Application screenshots
├── data/                      # Local SQLite database (ignored by Git)
├── docs/                      # API, setup, deployment, testing guides
├── scripts/                   # Environment setup and live smoke test
├── tests/                     # Automated unit/integration tests
├── .github/workflows/ci.yml
├── .streamlit/config.toml
├── .env.example
├── requirements.txt
├── Dockerfile
├── Dockerfile.frontend
├── docker-compose.yml
├── render.yaml
└── README.md
```

## Local Quick Start

### 1. Clone and configure environment

```bash
git clone https://github.com/arif-miah-ai/arifgpt-generative-ai-chatbot.git
cd arifgpt-generative-ai-chatbot
conda create -n arifgpt-ai python=3.11 -y
conda activate arifgpt-ai
python -m pip install -r requirements.txt
python scripts/setup_env.py
```

Use your own valid [Groq API key](https://console.groq.com/keys) in the hidden prompt. The setup script creates a local `.env` and a separate random service key. Verify the Groq value in the local file if pasting into hidden input did not work.

### 2. Run the backend

```bash
python -m app
```

[Local API](http://127.0.0.1:8000/) · [Swagger](http://127.0.0.1:8000/docs) · [Health](http://127.0.0.1:8000/health)

### 3. Run the frontend

Open a second terminal in the project root:

```bash
conda activate arifgpt-ai
python -m streamlit run frontend/app.py --server.address=127.0.0.1
```

Open [http://localhost:8501](http://localhost:8501) and start a conversation.

### 4. Test the application

```bash
python -m unittest discover -s tests -v
```

Optional live smoke test (requires a running backend and consumes provider quota):

```bash
python scripts/smoke_test.py --live
```

For Windows setup instructions in বাংলা, see [Start Here](docs/START_HERE_BANGLA.md).

<details>
<summary><b>Environment variables and default settings</b></summary>

| Variable | Purpose |
| :--- | :--- |
| `GROQ_API_KEY` | Private provider credential (backend only) |
| `ARIFGPT_API_KEY` | Shared private API service key (minimum 24 characters) |
| `GROQ_MODEL` | `openai/gpt-oss-20b` |
| `DATABASE_PATH` | `data/arifgpt.sqlite3` locally; `/app/data/arifgpt.sqlite3` in Docker |
| `TEMPERATURE` | `0.2` |
| `MAX_COMPLETION_TOKENS` | `2048` |
| `MEMORY_MAX_TURNS` | `5` (including the new turn) |
| `LLM_TIMEOUT_SECONDS` | `60` |
| `MAX_CONCURRENT_GENERATIONS` | `2` per API process |
| `ARIFGPT_API_URL` | `http://127.0.0.1:8000` locally |
| `ARIFGPT_ACCESS_CODE` | Private hosted-demo passcode |

Use [`.env.example`](.env.example) as the template. Never commit real API keys, access codes, workspace tokens or database files.

</details>

## API Reference

Explore the fully documented API via [Live Swagger UI](https://arifgpt-generative-ai-chatbot.onrender.com/docs).

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Service information |
| `GET` | `/health` | Database health and configuration indicators |
| `GET` | `/v1/metadata` | Model configuration |
| `GET` | `/v1/sessions` | List workspace sessions |
| `POST` | `/v1/sessions` | Create a conversation |
| `PATCH` | `/v1/sessions/{id}` | Rename conversation |
| `DELETE` | `/v1/sessions/{id}` | Delete conversation |
| `GET` | `/v1/sessions/{id}/messages` | Retrieve latest 200 messages |
| `DELETE` | `/v1/sessions/{id}/messages` | Clear messages |
| `POST` | `/v1/chat` | Generate JSON response |
| `POST` | `/v1/chat/stream` | Stream NDJSON response |

Protected endpoints require `X-API-Key`; session and chat routes also require `X-Workspace-Token`.

**Example request body** (use a session ID obtained from the create-session endpoint):

```json
{
  "session_id": "your-session-id",
  "message": "Explain Generative AI in Bangla",
  "temperature": 0.2,
  "max_tokens": 2048
}
```

See [API contract](docs/API.md) for the streaming event structure and errors. Health indicates key configuration and database connectivity, not live provider authentication by itself.

## Testing

**18 / 18 automated tests passed in local testing.** The test suite uses a mock model provider and a temporary SQLite database to validate application behaviour independently of Groq availability.

| Verified areas | Coverage |
| :--- | :--- |
| API | Health, authentication, input validation |
| Conversation | Sessions, history, bounded context |
| Database | Atomic persistence, clearing, restart persistence |
| Security | Workspace isolation and credential handling |
| Streaming | NDJSON events, errors, HTTP client integration |
| Reliability | Concurrency limit and failure rollback |

The developer also tested live English/Bengali responses and conversation recall locally and observed a successful cloud conversation. Mock tests do not measure real LLM quality. See the [initial build validation report](docs/TEST_REPORT.md) and [repository CI workflow](.github/workflows/ci.yml).

## Deployment

| Platform | Configuration |
| :--- | :--- |
| Render | Docker backend; health path `/health`; backend credentials set as environment variables |
| Streamlit Community Cloud | Entrypoint `frontend/app.py`; Python 3.11; API URL, matching service key and private access code set in Secrets |
| GitHub | Main branch, source code, CI workflow, evaluation files and documentation |

<details>
<summary><b>Run with Docker locally</b></summary>

After configuring `.env`:

```bash
docker compose up --build
```

The API listens on port 8000 and the frontend on port 8501. The named local Docker volume retains SQLite data across normal container recreation. Removing the volume deletes the local chat database.

</details>

Full instructions: [Deployment Guide](docs/DEPLOYMENT.md).

## Privacy, security and limitations

- API credentials are stored outside the repository; the Groq key stays on the backend.
- The workspace token is a private recovery credential, not verified user identity. Keep it secret.
- Chat content is stored in plaintext SQLite and sent to the inference provider. Do not submit sensitive information.
- A hosted demo requires a private access code and is not a production multi-tenant authentication system.
- Render's free filesystem is ephemeral, so hosted chat history may be lost; the local database or a persistent volume behaves differently.
- Model answers may be incorrect, unsupported, or incomplete. This version has no RAG, live web search, autonomous tools, or custom model training.
- The memory window is turn-based rather than exact token-budget management.

## Roadmap

- [x] Colab LLM experimentation and evaluation
- [x] Modular FastAPI backend and LangChain prompt templates
- [x] Streaming Streamlit workspace and SQLite history
- [x] Automated backend and HTTP integration tests
- [x] Local live validation
- [x] GitHub source publication
- [x] Render API and Streamlit Cloud deployment
- [ ] PostgreSQL and robust user authentication
- [ ] Improved Markdown/math rendering, response regeneration and history search
- [ ] RAG-based document chatbot and source-grounded answers
- [ ] Wider multilingual evaluation and observability

## Developer

<div align="center">

**Arif Miah · AI/ML & Generative AI Engineering**

[![GitHub](https://img.shields.io/badge/GitHub-Arif%20Miah-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/arif-miah-ai)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Arif%20Miah-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/arif-miahai/)
[![Kaggle](https://img.shields.io/badge/Kaggle-miadul-20BEFF?style=for-the-badge&logo=kaggle&logoColor=white)](https://www.kaggle.com/miadul)

If this project is useful, feel free to star the repository.

</div>

## References and License

[Groq text generation](https://console.groq.com/docs/text-chat) · [LangChain](https://docs.langchain.com/) · [FastAPI](https://fastapi.tiangolo.com/) · [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) · [Render persistent disks](https://render.com/docs/disks)

Distributed under the [MIT License](LICENSE).

