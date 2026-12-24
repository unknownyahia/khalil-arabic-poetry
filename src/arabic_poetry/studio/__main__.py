"""python -m arabic_poetry.studio [--model NAME]... [--demo] [--open] [--host 127.0.0.1] [--port 8765]

Run from the repository root (see the README, D-0052, D-0058). `--model` names who writes, once, or several times over to choose
on the page; `--models` lists the names and what is on this computer:

- without it, Claude Opus 5.6, the model the project was measured with: `--model claude-opus-5-6`. It needs an Anthropic API key, asked for
  here, hidden while it is pasted, and the environment of tools/studio/requirements-claude.txt.
- a GPT or Gemini model, or any of a service's own: `--model gpt-6.2-sol`, `--model openrouter/<its name there>`. It needs that service's key
  and nothing but PyYAML.
- a model on this computer, free and without a key: `--model ollama/qwen3:4b`, or any server that speaks OpenAI's chat format,
  `--model "http://localhost:8000/v1#<its name there>"`.
- `--model fanar`: Fanar-2-Diwan on this computer, without a key (D-0039). It needs tools/studio/requirements-studio.txt with
  CAMeL Tools' data. The first start downloads the model (about 3.2 GB) and CATT's diacritizer (72 MB, D-0040), both checked
  against their pinned digests. Beside another model it loads on its first request.
- `--demo`: no key and no cost. The poems are the ones Claude Opus 5.6 wrote for the project's trials, on eight subjects in al-ṭawīl
  and al-kāmil and on one in each of the other meters and short forms.

Whichever it is, «زِن شعرًا» weighs verse that a person pastes, in every classical meter (D-0054). From its marks alone, unless
Fanar's readers are there or `--read-bare` adds CATT's diacritizer (tools/studio/requirements-weigh.txt), which reads verse
without marks too.
"""
import argparse
import json
import socket
import sys
import webbrowser
from pathlib import Path

import yaml

from ..generation import doors, models
from ..generation.poet import Saved, Writer
from . import keys

ANY = "configs/verification/any-meter.yaml"                      # how verse a person pastes is weighed (D-0054)
DEMO = ("docs/measurements/2026-12-24-claude-alone-3.json", "docs/measurements/2026-12-24-claude-variety-3.json",
        "docs/measurements/2026-12-24-claude-meters-1.json")
FANAR = "fanar"
SETUP = "pip install -r tools/studio/requirements-claude.txt"
SETUP_BARE = "pip install -r tools/studio/requirements-weigh.txt and then pip install --no-deps catt-tashkeel==1.0.2"


def port_taken(host: str, port: int) -> bool:
    """Whether something already listens there: most often an earlier studio, still open in another window."""
    with socket.socket() as s:
        s.settimeout(1)
        return port != 0 and s.connect_ex((host if host != "0.0.0.0" else "127.0.0.1", port)) == 0


def writers(names: list, cfg: dict) -> list | None:
    """A writer for each model named, a key asked for once for each service; None when one of them cannot be used."""
    found = [models.find(name, cfg) for name in names]
    for m in found:
        if models.missing(m):
            print(f"refused: this Python ({sys.executable}) has no {models.missing(m)} package, which {m.name} needs. {SETUP}, in the environment you "
                  "start the studio from, or start it with --demo or with another --model (--models lists them)", file=sys.stderr)
            return None
    store, held = keys.keychain(), {}
    for m in found:
        if m.service not in held:
            ok, held[m.service] = keys.get_key(store, m, cfg["services"])
            if not ok:
                return None
    return [Writer(m, models.open_door(m, held[m.service]), cfg["session"]) for m in found]


def listed(cfg: dict) -> str:
    """What --models prints: the names the file knows, and what the servers on this computer have."""
    lines = ["Models by name (US dollars for a million tokens, in and out):"]
    for name in cfg["models"]:
        m = models.find(name, cfg)
        lines.append(f"  {name:<20} {m.service_name:<10} {m.price[0]:g} / {m.price[1]:g}{'   the one this project was measured with' if m.measured else ''}")
    lines.append("On this computer, free, without a key:")
    for name, s in cfg["services"].items():
        if s.get("local"):
            has = doors.ollama_has(s["url"]) if s["door"] == "ollama" else doors.server_has(s["url"])
            lines += [f"  {name}/{x}" for x in has or []] or [f"  {name}/<model>   {s['name']} has no model yet" if has == [] else f"  {name}/<model>   {s['name']} is not running"]
    lines += [f"  {FANAR}   Fanar-2-Diwan, two meters (tools/studio/requirements-studio.txt)", "Any other:",
              *(f"  {name}/<model>   by the name {s['name']} gives it" for name, s in cfg["services"].items() if not s.get("local")),
              "  http://localhost:8000/v1#<model>   any server that speaks OpenAI's chat format"]
    return "\n".join(lines)


def saved_poems(cfg: dict) -> Saved:
    rows = [r for path in DEMO for r in json.loads(Path(path).read_text(encoding="utf-8"))["rows"]]
    return Saved(rows, models.find("claude-opus-5-6", cfg))


def catt(config: str) -> tuple:
    """(CATT's diacritizer, its name), its files fetched once and checked by digest (D-0040)."""
    from ..verification import diacritizer as D
    cfg = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    try:
        D.check_files(cfg, D.folder_of(cfg))
    except RuntimeError:
        print(f"fetching {cfg['name']} into {D.folder_of(cfg)} (about 72 MB, checked by digest)")
        D.fetch(cfg)
    return D.CattEO(cfg), cfg["name"]


def fanar_parts(cfg: dict, profile_cfg: dict, any_cfg: dict, prime_bank) -> tuple:
    """(loader, provider, device, prime bank): what writing with Fanar needs."""
    import torch
    from ..generation import fanar, primes
    from ..verification.camel import CamelMLE
    device = "cuda" if torch.cuda.is_available() else "cpu"
    provider = CamelMLE(top=max(c["search"]["retrieval_bound"] for c in (profile_cfg, any_cfg)))
    if profile_cfg.get("diacritizer"):                        # D-0040: CATT's reading beside CAMeL's
        from ..verification.diacritizer import WithDiacritizer
        provider = WithDiacritizer(provider, *catt(profile_cfg["diacritizer"]))
    bank = primes.load_bank(prime_bank)
    if bank is None:
        print("no prime bank: Fanar's poems start without a real bayt (D-0044; build one with tools/corpus/build_prime_bank.py)")
    return (lambda: fanar.load_pinned(cfg, device)), provider, device, bank


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m arabic_poetry.studio", description="Khalīl studio: write poems and weigh every bayt")
    ap.add_argument("--model", action="append", metavar="NAME", help="who writes, as --models lists them; again for another to choose on the page")
    ap.add_argument("--models", action="store_true", help="list the models by name and those on this computer, and stop")
    ap.add_argument("--demo", action="store_true", help="saved poems, one subject or more in every meter: no key, no cost")
    ap.add_argument("--read-bare", action="store_true", help="also weigh verse without marks, with CATT's diacritizer (72 MB once)")
    ap.add_argument("--open", action="store_true", help="open the page in the browser once the studio is up")
    ap.add_argument("--forget-key", action="store_true", help="remove the API keys from this computer's keychain, and stop")
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on (default: this computer only)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--config", default="configs/external/fanar-2-diwan.yaml")
    ap.add_argument("--profile", default="configs/verification/personal-two-meter.yaml")
    ap.add_argument("--prime-bank", default=None, help="real first bayts (D-0044); default ~/.cache/khalil/prime-bank.json")
    args = ap.parse_args(argv)
    needed = [models.CONFIG, args.profile, ANY, *(DEMO if args.demo else ()), *((args.config,) if FANAR in (args.model or ()) else ())]
    for path in needed:
        if not Path(path).is_file():
            print(f"{path} not found: run from the repository root", file=sys.stderr)
            return 2
    named = models.load()
    try:
        asked = [] if args.demo else list(dict.fromkeys(args.model or [named["default"]]))
        chosen = [name for name in asked if name != FANAR]
        services = [models.find(name, named).service for name in chosen]
    except models.Unknown as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    if args.models:
        print(listed(named))
        return 0
    if args.forget_key:
        gone = keys.forget(keys.keychain(), dict.fromkeys([*named["services"], *services]))
        print(f"gone from this computer's keychain: the API key for {', '.join(gone)}" if gone else "no API key is kept in this computer's keychain")
        return 0
    if port_taken(args.host, args.port):                       # said before a key is pasted for nothing
        print(f"refused: port {args.port} is already in use, most likely by a studio in another window. Use that one, stop it "
              f"with Ctrl+C, or add --port {args.port + 1}", file=sys.stderr)
        return 2
    profile_cfg, any_cfg = (yaml.safe_load(Path(p).read_text(encoding="utf-8")) for p in (args.profile, ANY))

    from ..verification.readings import MarksOnly
    from .app import Studio, serve
    cfg = loader = bank = None
    provider, device = MarksOnly(), "cpu"                      # a model that marks its own verse gives the checker all it needs (D-0052)
    reader = None                                              # what reads a person's verse, where it is not the same (D-0054)
    if args.read_bare:
        from ..verification.diacritizer import WithDiacritizer
        try:
            reader = WithDiacritizer(MarksOnly(), *catt(any_cfg["diacritizer"]))
        except (ImportError, RuntimeError) as e:
            print(f"refused: --read-bare needs CATT's diacritizer in this Python ({sys.executable}): {SETUP_BARE}. ({e})", file=sys.stderr)
            return 2
    poets = [saved_poems(named)] if args.demo else writers(chosen, named)
    if poets is None:
        return 2
    if FANAR in asked:
        cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
        loader, provider, device, bank = fanar_parts(cfg, profile_cfg, any_cfg, args.prime_bank)
    studio = Studio(cfg, profile_cfg, loader, provider, device, bank, poets, any_cfg, reader if provider.profile == MarksOnly.profile else None)
    server = serve(studio, args.host, args.port)
    url = f"http://{args.host}:{server.server_address[1]}/"
    print(f"Khalīl studio: {url}  ({'loading Fanar; ' if asked == [FANAR] else ''}Ctrl+C to stop)", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
