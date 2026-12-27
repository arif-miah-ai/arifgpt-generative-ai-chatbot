from functools import lru_cache
from pathlib import Path
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SYSTEM_PROMPT = (
    "You are ArifGPT, a helpful AI assistant. Reply in the user's language "
    "(Bangla or English). Be accurate and concise. If unsure, say so. "
    "Do not invent citations or claim to have used external tools."
)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    groq_api_key: SecretStr = SecretStr("")
    arifgpt_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-20b"
    database_path: Path = Path("data/arifgpt.sqlite3")
    temperature: float = Field(default=0.2, ge=0, le=1)
    max_completion_tokens: int = Field(default=2048, ge=128, le=4096)
    memory_max_turns: int = Field(default=5, ge=1, le=20)
    llm_timeout_seconds: float = Field(default=60, ge=5, le=180)
    max_concurrent_generations: int = Field(default=2, ge=1, le=10)
    system_prompt: str = SYSTEM_PROMPT

    @property
    def provider_ready(self) -> bool:
        return bool(self.groq_api_key.get_secret_value().strip())

@lru_cache
def get_settings() -> Settings:
    return Settings()
