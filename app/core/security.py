import hashlib
import hmac
from fastapi import Depends, Header, Request
from app.core.errors import AppError

def require_api_key(request: Request, x_api_key: str | None = Header(default=None)):
    expected = request.app.state.settings.arifgpt_api_key.get_secret_value()
    if len(expected) < 24:
        raise AppError("not_configured", "Backend service key is not configured (minimum 24 characters).", 503)
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise AppError("unauthorized", "Invalid service API key.", 401)

def workspace_owner(
    _: None = Depends(require_api_key),
    x_workspace_token: str | None = Header(default=None),
) -> str:
    if not x_workspace_token or not 32 <= len(x_workspace_token) <= 128 or not x_workspace_token.isascii():
        raise AppError("invalid_workspace", "A private workspace token of 32–128 ASCII characters is required.", 401)
    return hashlib.sha256(x_workspace_token.encode()).hexdigest()
