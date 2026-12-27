from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.api.routes import router
from app.core.config import get_settings
from app.core.errors import AppError
from app.database.store import Store
from app.services.provider import GroqProvider
from app.services.chat import ChatService

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("arifgpt")

def create_app(settings=None, provider=None):
    settings = settings or get_settings()
    store = Store(settings.database_path)

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        if not settings.provider_ready: log.warning("GROQ_API_KEY missing; health works, live chat is disabled")
        if len(settings.arifgpt_api_key.get_secret_value()) < 24: log.warning("ARIFGPT_API_KEY missing or too short; protected endpoints disabled")
        yield

    app = FastAPI(title="ArifGPT API",version="1.0.0",description="Bilingual generative chat with private workspace sessions.",lifespan=lifespan)
    app.state.settings = settings
    app.state.store = store
    app.state.chat = ChatService(settings,store,provider or GroqProvider(settings))
    app.include_router(router)

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status,content={"error":{"code":exc.code,"message":exc.message}})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Do not include raw request values in error responses.
        return JSONResponse(status_code=422,content={"error":{"code":"validation_error","message":"Invalid request. Check the API schema and input limits."}})

    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception):
        log.error("Unexpected API failure: %s",type(exc).__name__)
        return JSONResponse(status_code=500,content={"error":{"code":"internal_error","message":"Unexpected server error."}})

    @app.get("/")
    def root():
        return {"name":"ArifGPT","version":"1.0.0","docs":"/docs","health":"/health"}

    @app.get("/health")
    def health():
        try: store.check()
        except Exception:
            return JSONResponse(status_code=503,content={"status":"unhealthy","database":"unavailable"})
        return {"status":"ok","database":"connected","provider_configured":settings.provider_ready,
                "auth_configured":len(settings.arifgpt_api_key.get_secret_value())>=24}

    return app

app = create_app()
