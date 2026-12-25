"""Who may write (D-0058, D-0060). A person names a poet, and the service that has it says which models it has today:

    claude, gpt, gemini                     a company's models by the name people know; the page lists them, new and old
    openrouter, ollama, lmstudio            what that service has, or this computer
    http://localhost:8000/v1                any server that speaks OpenAI's chat format
    claude-opus-5-6, openrouter/x/y         one model alone, by its service's own name for it, with the service in front where the name does
                                            not say whose it is
    http://localhost:8000/v1#my-model       one model of a server

The names of models are the services' own, asked for when the studio starts. configs/external/models.yaml knows the services, and a few prices.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import re
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import doors

CONFIG = "configs/external/models.yaml"
DATED = re.compile(r"-(\d{4}-\d\d-\d\d|\d{8}|\d{3})$")                  # gpt-4.1-2025-04-14, claude-opus-4-1-20250805, gemini-2.0-flash-001


class Unknown(ValueError):
    """A name that says neither a poet nor a model whose service is known."""


@dataclass(frozen=True)
class Service:
    """Where models are asked: a service of the file, or a server that a person named by its address. poet: what people call its own models."""
    id: str
    name: str
    door: str
    url: str | None = None
    local: bool = False
    poet: str = ""
    own: str = ""
    other: str = ""
    first: str = ""
    key_env: str | None = None
    key_starts: str = ""
    keys_at: str | None = None
    check: str | None = None
    limit: str = "max_tokens"
    effort: str | None = None
    max_tokens: int = 24000
    timeout: float = 300


@dataclass(frozen=True)
class Model:
    """id: the service's own name for it; name: the same in words, where the service says it. price: US dollars for a million tokens, in and
    out, or None where nobody has said it; price_day: the day it was read, for one that is written in the file. measured: this project's trials
    ran on it. until: the last day its service will have it, or «soon», where the service says so."""
    id: str
    name: str
    service: Service
    price: tuple | None = None
    price_day: str | None = None
    measured: bool = False
    until: str | None = None

    def cost(self, tokens_in: int, tokens_out: int) -> float | None:
        """US dollars; None where the price is not known. A model on the person's own computer costs nothing."""
        if self.service.local:
            return 0.0
        return None if self.price is None else (tokens_in * self.price[0] + tokens_out * self.price[1]) / 1e6

    def about(self) -> dict:
        return {"id": self.id, "name": self.name, "measured": self.measured, "priced": self.price is not None or self.service.local,
                "price_day": self.price_day, "until": self.until}


@dataclass(frozen=True)
class Named:
    """What a person wrote after --model. id: how the studio calls it from there on; only: the one model named, or None for all its service has."""
    id: str
    service: Service
    only: str | None = None

    @property
    def name(self) -> str:
        return self.service.poet or self.service.name


def load(path: str | Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def service(id: str, cfg: dict) -> Service:
    s, room = dict(cfg["services"][id]), cfg["request"]
    local = bool(s.get("local"))
    s.update(effort=room["effort"] if s.get("effort") else None, max_tokens=room["max_tokens"], timeout=room["timeout_seconds_local" if local else "timeout_seconds"])
    return Service(id=id, **s)


def find(text: str, cfg: dict) -> Named:
    """What a person named; Unknown, with what can be written instead, for anything else."""
    text, words = text.strip(), {}
    for id, s in cfg["services"].items():
        words[id] = words[s.get("poet", id).lower()] = id
    if text.lower() in words:
        s = service(words[text.lower()], cfg)
        return Named((s.poet or s.id).lower(), s)
    if text.startswith(("http://", "https://")):
        url, _, name = text.partition("#")
        host, room = urllib.parse.urlsplit(url).netloc, cfg["request"]
        if not host:
            raise Unknown(f"«{text}» is not an address: http://localhost:8000/v1, or http://localhost:8000/v1#name for one of its models")
        local = doors.is_local(url)
        return Named(text, Service(id=host, name=host, door="openai", url=url.rstrip("/"), local=local, max_tokens=room["max_tokens"], other="embed",
                                   timeout=room["timeout_seconds_local" if local else "timeout_seconds"]), name or None)
    whose, _, name = text.partition("/")
    if whose.lower() in words and name:
        return Named(text, service(words[whose.lower()], cfg), name)
    for id, s in cfg["services"].items():
        if s.get("own") and re.match(s["own"], text) and not any(c.isspace() for c in text):
            return Named(text, service(id, cfg), text)
    poets = [s["poet"].lower() for s in cfg["services"].values() if s.get("poet")]
    raise Unknown(f"«{text}» is nobody this studio knows. Name one of {', '.join([*poets, *(id for id, s in cfg['services'].items() if not s.get('poet'))])}; or one "
                  f"model by its own name, such as {cfg['measured']['id']} or openrouter/<name>; or the address of a server that speaks OpenAI's chat format")


def bare(id: str) -> str:
    """The name without the day of its making: gpt-4.1 for gpt-4.1-2025-04-14."""
    return DATED.sub("", id)


def model(id: str, s: Service, cfg: dict, said: doors.Listed | None = None) -> Model:
    """One model of a service, with what its list says of it and what the file knows."""
    tried, prices = cfg["measured"], cfg["prices"]["usd_per_mtok"] if s.own else {}
    live, noted = said.price if said else None, prices.get(id) or prices.get(bare(id))
    price, measured = live or noted, s.id == tried["service"] and tried["id"] in (id, bare(id))
    return Model(id=id, name=said.name if said and said.name else tried["name"] if measured else id, service=s, price=tuple(price) if price else None,
                 price_day=str(cfg["prices"]["read_on"]) if noted and not live else None, measured=measured, until=said.until if said else None)


def version(id: str) -> tuple:
    """The numbers in a name, for a service that does not say when a model came: gemini-4-neon before gemini-3.8-flash. A name without one,
    such as gemini-flash-latest, is of today."""
    return tuple(int(n) for n in re.findall(r"\d+", bare(id))[:2]) or (float("inf"),)


def gone(x: doors.Listed) -> bool:
    """Whether its last day has passed. OpenAI's list keeps such models for a while."""
    return bool(x.until) and x.until != "soon" and x.until < dt.date.today().isoformat()


def written(s: Service, listed: list, cfg: dict) -> list[Model]:
    """The models of a service's list that write text and are still there, the newest first. A dated name is left out beside the name without
    a date; one that is wanted can still be named after --model."""
    ids = {x.id for x in listed}
    rows = [x for x in listed if re.match(s.own, x.id) and not (s.other and re.search(s.other, x.id, flags=re.I)) and not (bare(x.id) != x.id and bare(x.id) in ids)
            and not gone(x)]
    if any(x.since for x in rows):
        rows.sort(key=lambda x: -x.since)
    elif s.own:
        rows.sort(key=lambda x: version(x.id), reverse=True)
    return [model(x.id, s, cfg, x) for x in rows]


def known(s: Service, cfg: dict) -> list[Model]:
    """The models of a service that the file has a price of: what can be offered when its list cannot be had."""
    return [model(id, s, cfg) for id in cfg["prices"]["usd_per_mtok"] if s.own and re.match(s.own, id)]


def first(s: Service, models: list) -> str | None:
    """The model asked unless the person picks another: the one the file names while its service has it, else the newest of a company's own, or
    the first on this computer. None for a service that carries everybody's: there a person picks."""
    ids = [m.id for m in models]
    return next((i for i in ids if s.first and s.first in (i, bare(i))), None) or (ids[0] if ids and (s.own or s.local) else None)


def missing(s: Service) -> str | None:
    """The package this service's door needs and this Python has not, looked for before a key is asked for."""
    return "anthropic" if s.door == "anthropic" and importlib.util.find_spec("anthropic") is None else None


def open_door(s: Service, key: str | None, retries: int = 2):
    """A way to this service's models. One is opened for each model, since a door remembers what its model refused."""
    if s.door == "anthropic":
        import anthropic
        return doors.Anthropic(anthropic.Anthropic(api_key=key, timeout=s.timeout, max_retries=retries), s.effort)
    if s.door == "ollama":
        return doors.Ollama(s.url, s.timeout)
    if s.door == "gemini":
        return doors.Gemini(s.url, key, s.timeout)
    return doors.ChatCompletions(s.url, key, s.timeout, s.limit, s.effort, s.check)
