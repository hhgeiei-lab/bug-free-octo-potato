from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

import requests
import base64
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 45


def _decode_secret(value: str) -> str:
    if not value:
        return value
    if value.startswith("AQ."):
        return value
    try:
        decoded = base64.b64decode(value, validate=True).decode("utf-8")
        return decoded if decoded.startswith("AQ.") else value
    except Exception:
        return value


@dataclass(frozen=True)
class Provider:
    name: str
    protocol: str
    base_url: str
    api_key: str
    model: str


class ProviderError(RuntimeError):
    pass


class QuotaExhausted(ProviderError):
    pass


def _get_provider_keys(provider_name: str) -> list[str]:
    """Collect API keys for a provider from environment variables.
    
    Looks for patterns like:
        PROVIDER_API_KEY
        PROVIDER_API_KEY_1
        PROVIDER_API_KEY_2
        ...
    Returns up to 10 keys (indexed starting at 0).
    """
    keys: list[str] = []
    i = 0
    while True:
        env_var = f"{provider_name.upper()}_API_KEY_{i}" if i > 0 else f"{provider_name.upper()}_API_KEY"
        key = os.getenv(env_var, "").strip()
        if not key:
            # First iteration: no default key found means none available
            if i == 0:
                break
            else:
                return keys
        keys.append(_decode_secret(key))
        i += 1
        if i > 10:
            break
    return keys


def configured_providers() -> list[Provider]:
    load_dotenv(ROOT / ".env")
    config_path = ROOT / "ai_providers.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    providers = []
    for item in config["providers"]:
        api_key = _decode_secret(os.getenv(item["api_key_env"], "").strip())
        if not api_key and item.get("api_key_optional"):
            api_key = "local"
        model = os.getenv(item["model_env"], "").strip()
        base_url = os.getenv(item.get("base_url_env", ""), "").strip() if item.get("base_url_env") else ""
        base_url = base_url or item.get("base_url", "")
        if api_key and model and base_url:
            providers.append(Provider(item["name"], item["protocol"], base_url.rstrip("/"), api_key, model))
    return providers


def _request(provider: Provider, prompt: str, max_tokens: int, api_key: str | None = None) -> str:
    key = api_key or provider.api_key
    headers = {"Content-Type": "application/json"}
    if provider.protocol == "openai":
        headers["Authorization"] = f"Bearer {key}"
        payload = {
            "model": provider.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        url = f"{provider.base_url}/chat/completions"
    elif provider.protocol == "anthropic":
        headers["x-api-key"] = key
        headers["anthropic-version"] = "2023-06-01"
        headers["content-type"] = "application/json"
        payload = {
            "model": provider.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        url = f"{provider.base_url}/messages"
    elif provider.protocol == "cohere":
        payload = {
            "model": provider.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        url = f"{provider.base_url}/chat"
    elif provider.protocol == "ollama":
        payload = {
            "model": provider.model,
            "prompt": prompt,
            "stream": False,
        }
        url = f"{provider.base_url}/generate"
    else:
        raise ProviderError(f"Unsupported protocol for provider {provider.name}")
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise ProviderError(f"{provider.name}: connection failed") from error
    
    if response.status_code == 429:
        raise QuotaExhausted(f"{provider.name}: rate/quota limit received; stopping rather than switching accounts to bypass limits.")
    if response.status_code >= 500 or response.status_code in {408, 425}:
        raise ProviderError(f"{provider.name}: temporary service failure ({response.status_code})")
    if not response.ok:
        raise ProviderError(f"{provider.name}: request rejected ({response.status_code}); check model and API access.")
    
    data = response.json()
    if provider.protocol == "anthropic":
        text = "".join(part.get("text", "") for part in data.get("content", []) if part.get("type") == "text").strip()
    elif provider.protocol == "cohere":
        text = "".join(part.get("text", "") for part in data.get("message", {}).get("content", [])).strip()
    elif provider.protocol == "ollama":
        text = data.get("response", "").strip()
    else:
        text = str(data["choices"][0]["message"]["content"]).strip()
    
    return text

def generate_text(prompt: str, max_tokens: int = 1200) -> dict:
    providers = configured_providers()
    if not providers:
        raise ProviderError(
            "No AI provider is configured. Add the provider API key and model name to the local .env file."
        )
    
    for provider in providers:
        keys = _get_provider_keys(provider.name)
        if not keys:
            # Try once with the default key of this provider
            try:
                text = _request(provider, prompt, max_tokens)
                if text:
                    return {"provider": provider.name, "model": provider.model, "text": text}
            except (QuotaExhausted, ProviderError):
                continue
            continue
        
        for key in keys:
            try:
                text = _request(provider, prompt, max_tokens, api_key=key)
                if text:
                    return {"provider": provider.name, "model": provider.model, "text": text}
            except QuotaExhausted:
                # Key exhausted for this provider, try next key
                continue
            except ProviderError as error:
                # Temporary errors (e.g., 429, outage) should trigger fallback to next key/provider
                if "temporary" in str(error).lower() or "429" in str(error).lower():
                    continue
                else:
                    break  # Non-retryable error, move on to next provider
    raise ProviderError("All configured providers failed: could not generate text")


def generate_original_film_script(brief: str, max_tokens: int = 1200) -> dict:
    prompt = (
        "Write an original short-film voiceover in Arabic based only on this new brief. "
        "Use general suspense, emotional stakes, and a clear payoff, but do not imitate or mention "
        "any specific film, franchise, writer, director, character, scene, dialogue, or soundtrack. "
        "Invent new characters and events; do not use lyrics or quotations. Keep it suitable for a "
        "general audience, not children, and roughly 45-60 seconds when spoken. Start with a hook "
        "that fits the first five seconds. Do not claim that the result is guaranteed copyright-free "
        "or eligible for monetization. Return only the narration text.\n\n"
        f"Original brief:\n{brief}"
    )
    return generate_text(prompt, max_tokens=max_tokens)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate text using configured AI providers.")
    parser.add_argument("prompt")
    args = parser.parse_args()
    print(json.dumps(generate_text(args.prompt), ensure_ascii=False, indent=2))
