# ArifGPT · Generative AI Chatbot

**Arif Miah** | Version 1.0.0 | Python 3.11 | Groq · LangChain · FastAPI · Streamlit · SQLite

A bilingual, cloud-inference conversational assistant built from the successful Colab LLM experiments. No local model weights, GPU training or dataset required. An original, dark-themed Streamlit interface wraps a separate REST/streaming API.

## Features

- Bangla/English assistant powered by `openai/gpt-oss-20b`
- Streaming NDJSON and non-streaming JSON endpoints
- Multiple chat sessions, rename, clear, delete and export loaded messages
- Bounded conversation memory (latest five turns, including the new turn by default)
- SQLite storage, parameter validation, transaction-safe paired messages
- Service API key, private workspace-token isolation, optional frontend access gate
- Latency, TTFT, token usage (when provider supplies it), generation settings
- Mocked unit/integration tests, Docker, Render Blueprint, GitHub Actions

## Architecture

```mermaid
flowchart TD
    U[Browser user] --> S[Streamlit UI]
    S -->|Service key + workspace token| F[FastAPI]
    F --> C[Chat service]
    C -->|Read bounded history / atomic commit| D[(SQLite)]
    C --> L[LangChain prompt template]
    L --> G[Groq SDK / GPT-OSS 20B]
    G -->|Final answer chunks| C
    C -->|NDJSON or JSON| F
    F --> S
```

## Colab experiment evidence

Actual user-provided results are archived in `artifacts/`. The exported notebook evaluated five checks and passed all five (not a broad accuracy benchmark). Median latency **6.236 s**, mean total tokens **192.4**. The source model/config is used by default. The application additionally sets GPT-OSS reasoning effort to low and excludes separate reasoning output; latency may differ. The app has its own mocked tests, which do not validate live model quality.

## Quick start — Windows / Anaconda

Use **Anaconda Prompt**, not an unconfigured CMD terminal. Extract the entire ZIP, enter the folder that contains this README:

```bat
cd /d "C:\Users\hp\Downloads\ArifGPT_End_to_End_Project\arifgpt-ai"
conda create -n arifgpt-ai python=3.11 -y
conda activate arifgpt-ai
python -m pip install -r requirements.txt
python scripts\setup_env.py
```

Adjust the path to your actual extraction folder. The setup script asks for your **existing Groq API key** in hidden input and generates a separate random service key. It writes `.env` without printing secrets. Never upload `.env`.

**Terminal 1 — backend** (leave running):

```bat
conda activate arifgpt-ai
python -m app
```

- Health: http://127.0.0.1:8000/health
- Swagger documentation: http://127.0.0.1:8000/docs
- Health reports whether keys are configured, not whether Groq has accepted them.

**Terminal 2 — frontend** (same project folder):

```bat
conda activate arifgpt-ai
python -m streamlit run frontend/app.py --server.address=127.0.0.1
```

Open http://localhost:8501. Start a chat, ask a Bangla or English question, check history and metrics. Save the private workspace token from the sidebar if you want to restore your workspace after reload. SQLite is not deleted when the local application stops.

### Testing

```bat
python -m unittest discover -s tests -v
python scripts/smoke_test.py --live
```

The first command uses a fake provider and temporary DB, no key/API calls. The second requires a running backend and real Groq key, and makes one quota-consuming request. No test results or chat text are committed as private application database files.

## Environment variables

| Variable | Purpose / default |
|---|---|
| GROQ_API_KEY | Groq secret, backend only |
| ARIFGPT_API_KEY | Shared service secret, at least 24 characters, same at API and frontend |
| GROQ_MODEL | openai/gpt-oss-20b |
| DATABASE_PATH | data/arifgpt.sqlite3 |
| TEMPERATURE | 0.2 |
| MAX_COMPLETION_TOKENS | 2048 |
| MEMORY_MAX_TURNS | 5 (including new turn) |
| LLM_TIMEOUT_SECONDS | 60 |
| MAX_CONCURRENT_GENERATIONS | 2 per API process |
| ARIFGPT_API_URL | http://127.0.0.1:8000 |
| ARIFGPT_ACCESS_CODE | strong private passcode required for remote backend; distinct from API key |
| HOST / PORT | 127.0.0.1 / 8000; container binds 0.0.0.0 |

## API endpoints

Public: `GET /`, `GET /health`, `GET /docs`. All `/v1` endpoints require `X-API-Key`. Session and chat routes additionally require a 32–128 character private `X-Workspace-Token`; generate with `secrets.token_urlsafe(32)`.

| Method | Path | Purpose |
|---|---|---|
| GET | /v1/metadata | Model configuration |
| GET / POST | /v1/sessions | List / create sessions |
| PATCH / DELETE | /v1/sessions/{id} | Rename / delete |
| GET / DELETE | /v1/sessions/{id}/messages | Latest 200 messages / clear |
| POST | /v1/chat | JSON chat response |
| POST | /v1/chat/stream | NDJSON text deltas and final result |

Sample body (use a session ID returned by POST /v1/sessions):
```json
{"session_id":"your-session-id","message":"Explain AI in Bangla","temperature":0.2,"max_tokens":2048}
```

See [API contract](docs/API.md) for headers and streaming protocol.

## Deployment

1. Create a GitHub repository, e.g. `arifgpt-generative-ai-chatbot`. Push source, examples and docs; check secrets and DB are ignored.
2. Use Render Docker Web Service or `render.yaml` Blueprint with `GROQ_API_KEY` and a generated `ARIFGPT_API_KEY`. Health path `/health`. Copy the backend HTTPS URL.
3. In Streamlit Community Cloud choose repo, branch main and entrypoint `frontend/app.py`. Use Python 3.11 if available. Paste API URL, same service key and a strong private access code in Advanced settings → Secrets. Do not set the Groq key on Streamlit.
4. Wait for health and Streamlit startup, then test chat and workspace recovery.

**Important:** Render free service files are ephemeral on restarts/redeploys, and cold starts can delay the first request. Local SQLite or a Docker named volume is persistent. Use a paid persistent disk mounted at `/app/data` (check permissions and costs), or migrate to PostgreSQL for real multi-user production. Never assume a free cloud demo preserves chat history. Review [deployment guide](docs/DEPLOYMENT.md).

## Docker (optional)
After creating `.env`:
```sh
docker compose up --build
```
Local ports are 8000 and 8501. The named `chat_data` volume survives normal container recreation. `docker compose down -v` deletes stored chat history.

## Privacy and limitations

- A workspace token is a bearer credential, not verified user identity. Anyone with it and service access can retrieve that workspace. Chat contents are stored in plaintext SQLite and sent to Groq. Avoid confidential/personal data; back up or delete histories as appropriate.
- This is a private portfolio prototype, not multi-tenant enterprise SaaS. Access code does not replace real login, per-user quotas, abuse monitoring, encryption, CSRF protections for a future browser-to-API design or secret rotation.
- Use HTTPS on public deployment, keep API keys private, use strong access code and restrict app sharing. Rate limits and costs depend on Groq plan. No live web access or RAG in v1.0.
- One API worker, bounded generation concurrency, no exact token budgeting. History list displays latest 200 messages. A dropped stream can leave the client uncertain whether a completed turn was stored; reload before retrying.
- Model may hallucinate. Smoke-test pass rate is not general accuracy; production quality, provider availability and latency need live testing.

## Developer
- GitHub: https://github.com/arif-miah-ai
- LinkedIn: https://www.linkedin.com/in/arif-miahai/
- Kaggle: https://www.kaggle.com/miadul

## References
- https://console.groq.com/docs/text-chat
- https://console.groq.com/docs/reasoning
- https://docs.langchain.com/oss/python/integrations/chat/groq
- https://render.com/docs/disks
- https://docs.streamlit.io/deploy/streamlit-community-cloud

License: MIT (see LICENSE).
