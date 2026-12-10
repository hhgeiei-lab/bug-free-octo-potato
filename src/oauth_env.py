from pathlib import Path
import os
import json
import tempfile
import base64


def _decode_if_base64(value: str) -> str:
    if not value:
        return value
    if value.lstrip().startswith("{"):
        return value
    try:
        decoded = base64.b64decode(value, validate=True).decode("utf-8")
        return decoded if decoded.lstrip().startswith("{") or decoded.lstrip().startswith("[") else value
    except Exception:
        return value


def get_secret_path() -> Path:
    """Get path to client_secret.json, writing from YOUTUBE_CLIENT_SECRET_JSON env var if local file missing."""
    secret_env = _decode_if_base64(os.getenv("YOUTUBE_CLIENT_SECRET_JSON", ""))
    local_default = Path("oauth/client_secret.json")
    if not local_default.exists() and secret_env:
        local_default.parent.mkdir(parents=True, exist_ok=True)
        local_default.write_text(secret_env, encoding="utf-8")
    secret_path = Path(os.getenv("YOUTUBE_CLIENT_SECRET", str(local_default)))
    if not secret_path.is_absolute():
        
        ROOT = Path(__file__).resolve().parents[1]
        secret_path = ROOT / secret_path
    if not secret_path.exists() and secret_env:
        secret_path.parent.mkdir(parents=True, exist_ok=True)
        secret_path.write_text(secret_env, encoding="utf-8")
    return secret_path

def get_token_path(token_name: str = "oauth/token.json") -> Path:
    """Get path to token.json, writing from YOUTUBE_TOKEN_JSON or YOUTUBE_ANALYTICS_TOKEN_JSON env var if local file missing."""
    env_var_name = "YOUTUBE_ANALYTICS_TOKEN_JSON" if "analytics" in token_name else "YOUTUBE_TOKEN_JSON"
    token_env = _decode_if_base64(os.getenv(env_var_name, ""))
    local_default = Path(token_name)
    if not local_default.exists() and token_env:
        local_default.parent.mkdir(parents=True, exist_ok=True)
        local_default.write_text(token_env, encoding="utf-8")
    token_path = Path(os.getenv("YOUTUBE_TOKEN", str(local_default)))
    if not token_path.is_absolute():
        
        ROOT = Path(__file__).resolve().parents[1]
        token_path = ROOT / token_path
    if not token_path.exists() and token_env:
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(token_env, encoding="utf-8")
    return token_path
