"""The API keys of the services a studio may ask (D-0052, D-0058). A key is asked for in the terminal, hidden while it is pasted, or
taken from the computer's own keychain when the person had it kept there. It is never printed, never written to a file and never
sent anywhere but to the service it belongs to: a key that begins like another service's is refused before anything is sent.
"""
from __future__ import annotations

import getpass
import os
import sys

SERVICE = "khalil-studio"                                        # the keys' place in the computer's own keychain
OWN_SERVER = "STUDIO_API_KEY"                                    # the variable for a server named by its address


def account(service: str) -> str:
    return f"{service}-api-key"


def keychain():
    """The computer's own store of secrets through the keyring package, or None where there is none."""
    try:
        import keyring
        keyring.get_password(SERVICE, account("anthropic"))
        return keyring
    except Exception:  # noqa: BLE001 - not installed, or no store on this computer: a key is asked for each time
        return None


def belongs_to(key: str, services: dict) -> str | None:
    """The service whose keys begin as this one does, by the longest beginning: sk-ant- is Anthropic's although OpenAI's begin with sk-."""
    known = [(len(s["key_starts"]), name) for name, s in services.items() if s.get("key_starts") and key.startswith(s["key_starts"])]
    return max(known)[1] if known else None


def wrong_with_key(key: str, m, services: dict) -> str | None:
    """Why this text cannot be a key for model m's service, or None, without showing it (P-0070, P-0073)."""
    if not key:
        return "nothing was pasted"
    owner = belongs_to(key, services)
    if owner and owner != m.service and not (m.service not in services and owner == "openai"):      # many servers' keys begin with sk-
        return f"it begins like a key for {services[owner]['name']}"
    if m.key_starts and not key.startswith(m.key_starts):
        return f"it does not start with {m.key_starts}, so its beginning is missing or it is not a key"
    if m.service in services and len(key) < 20 or any(c.isspace() for c in key):
        return "it is too short or has spaces, so part of it is missing or something else was pasted"
    return None


def get_key(store, m, services: dict) -> tuple[bool, str | None]:
    """(whether the studio can go on, the key for model m's service): from the keychain, else the terminal, else, where there is no
    terminal, the service's environment variable. A model on this computer needs none; a server named by its address may need none."""
    own = m.service not in services
    if m.local:
        return True, os.environ.get(OWN_SERVER, "").strip() or None if own else None
    if own and not m.url.lower().startswith("https://"):
        return True, None                                                # a key would not be sent there without encryption (doors.py)
    kept = store.get_password(SERVICE, account(m.service)) if store is not None else None
    if kept and wrong_with_key(kept, m, services) is None:
        print(f"using the API key for {m.service_name} kept in this computer's keychain (--forget-key removes it)")
        return True, kept
    in_terminal = sys.stdin is not None and sys.stdin.isatty()
    if in_terminal:
        what = f"Paste your API key for {m.service_name} and press Enter (nothing will show{'; Enter alone if it takes none' if own else ''}): "
        key = getpass.getpass(what).strip()
    else:
        key = os.environ.get(m.key_env or OWN_SERVER, "").strip()
    if own and not key:
        return True, None
    wrong = wrong_with_key(key, m, services)
    if wrong:
        print(f"refused: that is not a whole API key for {m.service_name}: {wrong}. Nothing was sent; run the same command again and paste the "
              f"whole key when it asks{f' (keys: {m.keys_at})' if m.keys_at else ''}", file=sys.stderr)
        return False, None
    if store is not None and in_terminal and input("Keep it in this computer's keychain, so you paste it only once? [y/N] ").strip().lower() in ("y", "yes"):
        store.set_password(SERVICE, account(m.service), key)
        print("kept; --forget-key removes it")
    return True, key


def forget(store, services) -> list[str]:
    """Removes the keys kept for these services; the services whose key was there."""
    gone = [s for s in services if store is not None and store.get_password(SERVICE, account(s))]
    for s in gone:
        store.delete_password(SERVICE, account(s))
    return gone
