"""python -m arabic_poetry.studio [--writer claude|fanar|both] [--demo] [--open] [--host 127.0.0.1] [--port 8765]

Run from the repository root (see the README for the three ways to start it, D-0052):

- `--writer claude`, the default: Claude writes five poems on a subject. It needs an Anthropic API key, asked for here,
  hidden while it is pasted, and the environment of tools/studio/requirements-claude.txt.
- `--writer fanar`: Fanar-2-Diwan writes on this computer, without a key (D-0039). It needs
  tools/studio/requirements-studio.txt with CAMeL Tools' data. The first start downloads the model (about 3.2 GB) and
  CATT's diacritizer (72 MB, D-0040), both checked against their pinned digests.
- `--writer both`: the two side by side; Fanar loads on its first request.
- `--demo`: no key and no cost. The poems are the ones Claude wrote for the project's trials, on eight subjects in al-ṭawīl
  and al-kāmil and on one in each of the other meters and short forms.

Whichever it is, «زِن شعرًا» weighs verse that a person pastes, in every classical meter (D-0054). From its marks alone, unless
Fanar's readers are there or `--read-bare` adds CATT's diacritizer (tools/studio/requirements-weigh.txt), which reads verse
without marks too.
"""
import argparse
import getpass
import json
import os
import socket
import sys
import webbrowser
from pathlib import Path

import yaml

CLAUDE = "configs/external/claude.yaml"
ANY = "configs/verification/any-meter.yaml"                      # how verse a person pastes is weighed (D-0054)
DEMO = ("docs/measurements/2026-12-24-claude-alone-3.json", "docs/measurements/2026-12-24-claude-variety-3.json",
        "docs/measurements/2026-12-24-claude-meters-1.json")
SERVICE, ACCOUNT = "khalil-studio", "anthropic-api-key"          # the key's place in the computer's own keychain
SETUP = "pip install -r tools/studio/requirements-claude.txt"
SETUP_BARE = "pip install -r tools/studio/requirements-weigh.txt and then pip install --no-deps catt-tashkeel==1.0.2"


def wrong_with_key(key: str) -> str | None:
    """Why this text cannot be a key, or None, without showing it (as tools/llm/ask_claude.py, P-0070, P-0073)."""
    if not key:
        return "nothing was pasted"
    if not key.startswith("sk-ant-"):
        return "it does not start with sk-ant-, so its beginning is missing or it is not a key"
    if len(key) < 20 or any(c.isspace() for c in key):
        return "it is too short or has spaces, so part of it is missing or something else was pasted"
    return None


def keychain():
    """The computer's own store of secrets through the keyring package, or None where there is none."""
    try:
        import keyring
        keyring.get_password(SERVICE, ACCOUNT)
        return keyring
    except Exception:  # noqa: BLE001 - not installed, or no store on this computer: the key is asked for each time
        return None


def get_key(store, key_env: str) -> str | None:
    """The API key: from the keychain when the person had it kept there, else asked for in the terminal and hidden while it
    is pasted. It is never printed. Without a terminal it is read from the environment variable key_env."""
    kept = store.get_password(SERVICE, ACCOUNT) if store else None
    if kept and wrong_with_key(kept) is None:
        print("using the API key kept in this computer's keychain (--forget-key removes it)")
        return kept
    in_terminal = sys.stdin is not None and sys.stdin.isatty()
    key = getpass.getpass("Paste your Anthropic API key and press Enter (nothing will show): ").strip() if in_terminal \
        else os.environ.get(key_env, "").strip()
    wrong = wrong_with_key(key)
    if wrong:
        print(f"refused: that is not a whole API key: {wrong}. Nothing was sent; run the same command again and paste the "
              "whole key when it asks", file=sys.stderr)
        return None
    if store and in_terminal and input("Keep it in this computer's keychain, so you paste it only once? [y/N] ").strip().lower() in ("y", "yes"):
        store.set_password(SERVICE, ACCOUNT, key)
        print("kept; --forget-key removes it")
    return key


def port_taken(host: str, port: int) -> bool:
    """Whether something already listens there: most often an earlier studio, still open in another window."""
    with socket.socket() as s:
        s.settimeout(1)
        return port != 0 and s.connect_ex((host if host != "0.0.0.0" else "127.0.0.1", port)) == 0


def claude_writer(args) -> object | None:
    """Claude behind the key, or None when there is no key to use."""
    from ..generation.claude import Writer
    cfg = yaml.safe_load(Path(CLAUDE).read_text(encoding="utf-8"))
    try:
        import anthropic
    except ImportError:
        print(f"refused: this Python ({sys.executable}) has no anthropic package. {SETUP}, in the environment you start the "
              "studio from, or start it with --demo or --writer fanar", file=sys.stderr)
        return None
    key = get_key(keychain(), cfg["key_env"])
    if key is None:
        return None
    return Writer(cfg, anthropic.Anthropic(api_key=key, timeout=cfg["variety_request"]["timeout_seconds"], max_retries=cfg["request"]["retries"]))


def saved_poems():
    from ..generation.claude import Saved
    rows = [r for path in DEMO for r in json.loads(Path(path).read_text(encoding="utf-8"))["rows"]]
    return Saved(rows, "claude-opus-5-6")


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
    ap.add_argument("--writer", choices=("claude", "fanar", "both"), default="claude")
    ap.add_argument("--demo", action="store_true", help="saved poems, one subject or more in every meter: no key, no cost")
    ap.add_argument("--read-bare", action="store_true", help="also weigh verse without marks, with CATT's diacritizer (72 MB once)")
    ap.add_argument("--open", action="store_true", help="open the page in the browser once the studio is up")
    ap.add_argument("--forget-key", action="store_true", help="remove the API key from this computer's keychain, and stop")
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on (default: this computer only)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--config", default="configs/external/fanar-2-diwan.yaml")
    ap.add_argument("--profile", default="configs/verification/personal-two-meter.yaml")
    ap.add_argument("--prime-bank", default=None, help="real first bayts (D-0044); default ~/.cache/khalil/prime-bank.json")
    args = ap.parse_args(argv)
    if args.forget_key:
        store = keychain()
        if store and store.get_password(SERVICE, ACCOUNT):
            store.delete_password(SERVICE, ACCOUNT)
            print("the API key is gone from this computer's keychain")
        else:
            print("no API key is kept in this computer's keychain")
        return 0
    needed = [args.profile, ANY, *(DEMO if args.demo else ()), *((CLAUDE,) if args.writer != "fanar" and not args.demo else ()),
              *((args.config,) if args.writer != "claude" and not args.demo else ())]
    for path in needed:
        if not Path(path).is_file():
            print(f"{path} not found: run from the repository root", file=sys.stderr)
            return 2
    if port_taken(args.host, args.port):                       # said before a key is pasted for nothing
        print(f"refused: port {args.port} is already in use, most likely by a studio in another window. Use that one, stop it "
              f"with Ctrl+C, or add --port {args.port + 1}", file=sys.stderr)
        return 2
    profile_cfg, any_cfg = (yaml.safe_load(Path(p).read_text(encoding="utf-8")) for p in (args.profile, ANY))

    from ..verification.readings import MarksOnly
    from .app import Studio, serve
    claude = cfg = loader = bank = None
    provider, device = MarksOnly(), "cpu"                      # Claude's marks are all the checker needs (D-0052)
    reader = None                                              # what reads a person's verse, where it is not the same (D-0054)
    if args.read_bare:
        from ..verification.diacritizer import WithDiacritizer
        try:
            reader = WithDiacritizer(MarksOnly(), *catt(any_cfg["diacritizer"]))
        except (ImportError, RuntimeError) as e:
            print(f"refused: --read-bare needs CATT's diacritizer in this Python ({sys.executable}): {SETUP_BARE}. ({e})", file=sys.stderr)
            return 2
    if args.demo:
        claude = saved_poems()
    else:
        if args.writer != "fanar":
            claude = claude_writer(args)
            if claude is None:
                return 2
        if args.writer != "claude":
            cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
            loader, provider, device, bank = fanar_parts(cfg, profile_cfg, any_cfg, args.prime_bank)
    studio = Studio(cfg, profile_cfg, loader, provider, device, bank, claude, any_cfg, reader if provider.profile == MarksOnly.profile else None)
    server = serve(studio, args.host, args.port)
    url = f"http://{args.host}:{server.server_address[1]}/"
    print(f"Khalīl studio: {url}  ({'loading Fanar; ' if args.writer == 'fanar' and not args.demo else ''}Ctrl+C to stop)", flush=True)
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
