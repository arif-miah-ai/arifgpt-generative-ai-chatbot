# Deploy ArifGPT

## GitHub
From the extracted project root:
```sh
git init
git add .
git status
git commit -m "Initial ArifGPT v1.0.0"
git branch -M main
git remote add origin https://github.com/arif-miah-ai/arifgpt-generative-ai-chatbot.git
git push -u origin main
```
Create the empty repo first. Verify git status before committing: no real .env, .streamlit/secrets.toml or databases.

## Render API
- Connect repo → Web Service → Docker Runtime. Dockerfile in root. Or use the included Blueprint.
- Set GROQ_API_KEY, ARIFGPT_API_KEY (random 32+ characters), GROQ_MODEL=openai/gpt-oss-20b. Dockerfile reads PORT set by Render.
- Health check path: /health. No need to install Docker locally for Render.
- Check https://your-service.onrender.com/health. status=ok, provider_configured=true, auth_configured=true confirms app startup/config presence.
- Free instances may sleep; allow cold start before retry. Free disk does not persist through restarts or redeployment. For persistent local-file storage, choose a paid persistent disk and mount /app/data, ensure runtime can write there. Otherwise replace SQLite with managed database. Costs/availability depend on plan.

## Streamlit Community Cloud
- Deploy repo with main file path frontend/app.py. Dependencies live in frontend/requirements.txt (backend dependencies separate).
- Put in Advanced settings → Secrets:
```toml
ARIFGPT_API_URL = "https://your-service.onrender.com"
ARIFGPT_API_KEY = "YOUR_SAME_BACKEND_SERVICE_KEY"
ARIFGPT_ACCESS_CODE = "YOUR_STRONG_PRIVATE_DEMO_PASSCODE"
```
Keep the private app access code distinct from API key. Share demo only with trusted viewers if using a common access code.

## Troubleshooting
- No API connection: validate exact HTTPS URL, /health, cold start and logs.
- 401: verify key match; check workspace token in hand-written API calls.
- 503: key not configured; review Render env variables, redeploy.
- 429: wait for Groq quota or concurrency slot; lower max tokens/use fewer requests.
- Model unavailable: check Groq model list, update GROQ_MODEL and redeploy.
- Disk reset: expected on ephemeral deployment; recover from backup, use persistent storage.
- UI cannot open workspace: set ARIFGPT_ACCESS_CODE and restart.
- Groq inference unavailable: health does not make a provider call; run opt-in smoke test after local setup.
