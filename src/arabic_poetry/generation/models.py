"""Which model writes (D-0058): the names of configs/external/models.yaml, and any other by its service or its address.

    claude-opus-5-6                         a model the file names, with its price
    openrouter/qwen/qwen3-max               <service>/<the name that service gives it>; the services are in the file
    ollama/qwen3:4b                         a model on this computer
    http://localhost:8000/v1#my-model       any server that speaks OpenAI's chat format: its address, #, the name it gives the model
"""
from __future__ import annotations

import importlib.util
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import doors

CONFIG = "configs/external/models.yaml"


class Unknown(ValueError):
    """A name that says neither a model nor a service of the file."""


@dataclass(frozen=True)
class Model:
    """id: what a person names it by; model: what its service calls it. price: US dollars for a million tokens, in and out, or None where nobody
    has written it down. measured: this project's trials ran on it."""
    id: str
    model: str
    name: str
    service: str
    service_name: str
    door: str
    url: str | None
    local: bool
    key_env: str | None
    price: tuple | None
    measured: bool
    max_tokens: int
    timeout: float
    limit: str
    effort: str | None
    key_starts: str
    keys_at: str | None

    def cost(self, tokens_in: int, tokens_out: int) -> float | None:
        """US dollars; None where the price is not known. A model on the person's own computer costs nothing."""
        if self.local:
            return 0.0
        return None if self.price is None else (tokens_in * self.price[0] + tokens_out * self.price[1]) / 1e6


def load(path: str | Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _model(cfg: dict, id: str, model: str, service: str, s: dict, row: dict | None = None) -> Model:
    row, room = row or {}, cfg["request"]
    local = bool(s.get("local"))
    return Model(id=id, model=model, name=row.get("name", model), service=service, service_name=s["name"], door=s["door"], url=s.get("url"), local=local,
                 key_env=s.get("key_env"), price=tuple(row["usd_per_mtok"]) if row.get("usd_per_mtok") else None, measured=bool(row.get("measured")),
                 max_tokens=room["max_tokens"], timeout=room["timeout_seconds_local" if local else "timeout_seconds"], limit=s.get("limit", "max_tokens"),
                 effort=room["effort"] if s.get("effort") else None, key_starts=s.get("key_starts", ""), keys_at=s.get("keys_at"))


def find(text: str, cfg: dict) -> Model:
    """The model a person named; Unknown, with what can be written instead, for anything else."""
    text, services = text.strip(), cfg["services"]
    row = cfg["models"].get(text)
    if row:
        return _model(cfg, text, text, row["service"], services[row["service"]], row)
    if text.startswith(("http://", "https://")):
        url, _, name = text.partition("#")
        host = urllib.parse.urlsplit(url).netloc
        if not host or not name:
            raise Unknown(f"«{text}» needs the model's name after the address: {url.rstrip('/')}#name")
        local = doors.is_local(url)
        return _model(cfg, text, name, host, {"name": host, "door": "openai", "url": url.rstrip("/"), "local": local})
    service, _, name = text.partition("/")
    if service in services and name:
        listed = cfg["models"].get(name)
        if listed and listed["service"] == service:
            return find(name, cfg)
        return _model(cfg, text, name, service, services[service])
    raise Unknown(f"«{text}» is no model this studio knows. Name one of {', '.join(cfg['models'])}, or write <service>/<model>, with one of the services "
                  f"{', '.join(services)}, or the address of any server that speaks OpenAI's chat format: http://localhost:8000/v1#name")


def missing(m: Model) -> str | None:
    """The package this model's door needs and this Python has not, looked for before a key is asked for."""
    return "anthropic" if m.door == "anthropic" and importlib.util.find_spec("anthropic") is None else None


def open_door(m: Model, key: str | None, retries: int = 2):
    """The way to this model."""
    if m.door == "anthropic":
        import anthropic
        return doors.Anthropic(anthropic.Anthropic(api_key=key, timeout=m.timeout, max_retries=retries), m.effort)
    if m.door == "ollama":
        return doors.Ollama(m.url, m.timeout)
    if m.door == "gemini":
        return doors.Gemini(m.url, key, m.timeout)
    return doors.ChatCompletions(m.url, key, m.timeout, m.limit, m.effort)
