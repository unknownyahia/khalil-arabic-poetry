"""Starting the studio (D-0052, D-0058): a key is asked for once, never shown, and kept only where the person says; the demo and a studio
with a model that marks its own verse need no torch and no analyzer, and each way to start says what is missing."""
import socket
import sys

import pytest

from arabic_poetry.generation import models
from arabic_poetry.studio import __main__ as S
from arabic_poetry.studio import app as A
from arabic_poetry.studio import keys as K

KEY = "sk-ant-made-up-for-this-test-0000"
CFG = models.load()
OPUS = models.find("claude-opus-5-6", CFG)


class Store:
    def __init__(self, key=None):
        self.key = key

    def get_password(self, service, account):
        return self.key if account == "anthropic-api-key" else None

    def set_password(self, service, account, key):
        assert account == "anthropic-api-key"                                                      # where it was kept before D-0058
        self.key = key

    def delete_password(self, service, account):
        self.key = None


@pytest.fixture
def terminal(monkeypatch):
    """A terminal in which the person pastes `pasted` and answers `answer`; `asked` counts the hidden prompts."""
    said = {"pasted": KEY, "answer": "", "asked": 0}

    def hidden(prompt):
        said["asked"] += 1
        return said["pasted"]
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(K.getpass, "getpass", hidden)
    monkeypatch.setattr("builtins.input", lambda prompt: said["answer"])
    return said


def get(store):
    return K.get_key(store, OPUS, CFG["services"])


@pytest.mark.parametrize("answer,kept", [("", None), ("n", None), ("y", KEY), ("YES", KEY)])
def test_the_key_is_kept_only_when_the_person_says_so_and_is_never_shown(terminal, capsys, answer, kept):
    terminal["answer"], store = answer, Store()
    assert get(store) == (True, KEY) and store.key == kept
    assert get(None) == (True, KEY) and terminal["asked"] == 2                                     # no keychain here: asked again
    if kept:
        assert get(store) == (True, KEY) and terminal["asked"] == 2                                # kept: not asked
    out = capsys.readouterr()
    assert KEY not in out.out + out.err and KEY[7:] not in out.out + out.err


@pytest.mark.parametrize("pasted", ["", "your-key", KEY[1:], "sk-ant-short", KEY[:20] + " " + KEY[20:]])
def test_what_is_not_a_whole_key_is_refused_without_showing_it(terminal, capsys, pasted):
    terminal["pasted"], store = pasted, Store()
    assert get(store) == (False, None) and store.key is None
    out = capsys.readouterr()
    assert "Nothing was sent" in out.err and (not pasted or pasted not in out.out + out.err)


def test_a_key_already_set_in_the_terminal_is_not_used_there(terminal, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-an-old-one-that-was-deleted")
    assert get(None) == (True, KEY)                                                                # P-0073


def test_forget_key(monkeypatch, capsys):
    store = Store(KEY)
    monkeypatch.setattr(K, "keychain", lambda: store)
    assert S.main(["--forget-key"]) == 0 and store.key is None and "gone from this computer's keychain: the API key for anthropic" in capsys.readouterr().out
    assert S.main(["--forget-key"]) == 0 and "no API key" in capsys.readouterr().out


@pytest.fixture
def started(monkeypatch):
    """main() without the waiting: what it would have served."""
    made, real = {}, A.serve

    def serve(studio, host, port):
        made.update(studio=studio, host=host)
        server = real(studio, host, 0)
        server.serve_forever = lambda: None
        return server
    monkeypatch.setattr(A, "serve", serve)
    monkeypatch.setattr(S, "port_taken", lambda host, port: False)                                 # a studio may run on this computer
    monkeypatch.setattr(K, "keychain", lambda: None)
    return made


def test_the_demo_starts_without_a_key_or_a_model(started, monkeypatch):
    opened = []
    monkeypatch.setattr(S.webbrowser, "open", opened.append)
    monkeypatch.setattr(K, "get_key", lambda *a: pytest.fail("the demo asked for a key"))
    assert S.main(["--demo"]) == 0 and opened == []
    assert S.main(["--demo", "--open"]) == 0 and len(opened) == 1 and opened[0].startswith("http://127.0.0.1:")
    s = started["studio"]
    saved = s.poets["claude-opus-5-6"]
    assert saved.kind == "saved" and s.fanar is None and started["host"] == "127.0.0.1" and len(saved.requests()) == 29


def test_claude_is_the_default_and_says_what_is_missing(started, monkeypatch, capsys):
    real = models.missing
    monkeypatch.setattr(models, "missing", lambda m: "anthropic")                                  # not installed
    monkeypatch.setattr(K, "get_key", lambda *a: pytest.fail("asked for a key first"))
    assert S.main([]) == 2 and "requirements-claude.txt" in capsys.readouterr().err and not started
    monkeypatch.setattr(models, "missing", lambda m: None)
    made = {}

    class Anthropic:
        def __init__(self, **kw):
            made.update(kw)
    monkeypatch.setitem(sys.modules, "anthropic", type("m", (), {"Anthropic": Anthropic}))
    monkeypatch.setattr(K, "get_key", lambda *a: (True, KEY))
    assert S.main([]) == 0 and made == {"api_key": KEY, "timeout": 300, "max_retries": 2}
    assert list(started["studio"].poets) == ["claude-opus-5-6"] and started["studio"].fanar is None
    monkeypatch.setattr(K, "get_key", lambda *a: (False, None))
    assert S.main([]) == 2                                                                         # no key, no studio
    assert real(models.find("ollama/qwen3:4b", CFG)) is real(models.find("gpt-6.2-sol", CFG)) is None  # these need no package at all


def test_any_models_side_by_side_with_one_key_for_a_service(started, monkeypatch, capsys):
    """D-0058."""
    asked = []
    monkeypatch.setattr(K, "get_key", lambda store, m, services: (True, asked.append(m.service)))
    here = "http://localhost:8000/v1#my-model"
    assert S.main(["--model", "gpt-6.2-sol", "--model", "openai/gpt-7", "--model", "ollama/qwen3:4b", "--model", here, "--model", "gpt-6.2-sol"]) == 0
    assert list(started["studio"].poets) == ["gpt-6.2-sol", "openai/gpt-7", "ollama/qwen3:4b", here] and asked == ["openai", "ollama", "localhost:8000"]
    started.clear()
    assert S.main(["--model", "gpt"]) == 2 and not started
    said = capsys.readouterr().err
    assert "«gpt» is no model this studio knows" in said and "claude-opus-5-6" in said and "openrouter" in said


def test_the_models_are_listed_without_a_key(monkeypatch, capsys):
    monkeypatch.setattr(K, "get_key", lambda *a: pytest.fail("asked for a key"))
    monkeypatch.setattr(S.doors, "ollama_has", lambda url: ["qwen3:4b"])
    monkeypatch.setattr(S.doors, "server_has", lambda url: None)
    assert S.main(["--models"]) == 0
    out = capsys.readouterr().out
    assert all(name in out for name in CFG["models"]) and "ollama/qwen3:4b" in out and "LM Studio is not running" in out and "openrouter/<model>" in out


def test_a_port_in_use_is_said_before_a_key_is_asked_for(monkeypatch, capsys):
    monkeypatch.setattr(S, "writers", lambda names, cfg: pytest.fail("asked for a key first"))
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        port = other.getsockname()[1]
        assert S.main(["--port", str(port)]) == 2
    err = capsys.readouterr().err
    assert f"port {port} is already in use" in err and f"--port {port + 1}" in err
    assert not S.port_taken("127.0.0.1", port) and not S.port_taken("127.0.0.1", 0)


def test_run_from_another_folder_it_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert S.main(["--demo"]) == 2 and "run from the repository root" in capsys.readouterr().err
