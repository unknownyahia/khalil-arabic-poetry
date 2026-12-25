"""Starting the studio (D-0052, D-0058, D-0060): a key is asked for once, never shown, and kept only where the person says; the demo and a
studio with a model that marks its own verse need no torch and no analyzer; each service says which models it has that day; and each way
to start says what is missing."""
import datetime as dt
import socket
import sys
from types import SimpleNamespace as NS

import pytest

from arabic_poetry.generation import doors as D
from arabic_poetry.generation import models
from arabic_poetry.studio import __main__ as S
from arabic_poetry.studio import app as A
from arabic_poetry.studio import keys as K

KEY = "sk-ant-made-up-for-this-test-0000"
CFG = models.load()
CLAUDE = models.find("claude", CFG).service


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
    return K.get_key(store, CLAUDE, CFG["services"])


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
    monkeypatch.setattr(models, "missing", lambda s: "anthropic")                                  # not installed
    monkeypatch.setattr(K, "get_key", lambda *a: pytest.fail("asked for a key first"))
    assert S.main([]) == 2 and "requirements-claude.txt" in capsys.readouterr().err and not started
    monkeypatch.setattr(models, "missing", lambda s: None)
    made, day = {}, dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)

    class Anthropic:
        def __init__(self, **kw):
            made.update(kw)
            has = [NS(id="claude-opus-9", display_name="Claude Opus 9", created_at=day.replace(year=2027), lifecycle="active"),
                   NS(id="claude-opus-5-6", display_name="Claude Opus 5.6", created_at=day, lifecycle="active")]
            self.models = NS(list=lambda **kw: has)
    monkeypatch.setitem(sys.modules, "anthropic", type("m", (), {"Anthropic": Anthropic}))
    monkeypatch.setattr(K, "get_key", lambda *a: (True, KEY))
    assert S.main([]) == 0 and made == {"api_key": KEY, "timeout": 300, "max_retries": 2}
    claude = started["studio"].poets["claude"]
    assert list(started["studio"].poets) == ["claude"] and started["studio"].fanar is None
    assert list(claude.models) == ["claude-opus-9", "claude-opus-5-6"] and claude.first == "claude-opus-5-6" and claude.now
    assert "Claude: 2 models on Anthropic's own list today; the page starts with Claude Opus 5.6" in capsys.readouterr().out
    monkeypatch.setattr(K, "get_key", lambda *a: (False, None))
    assert S.main([]) == 2                                                                         # no key, no studio
    assert real(models.find("ollama", CFG).service) is real(models.find("gpt", CFG).service) is None  # these need no package at all


@pytest.fixture
def lists(monkeypatch):
    """lists[service] is what that service's own list has, or the kind of what goes wrong; .keys the services a key was asked for."""
    has, keyed = {}, []

    def door(s, key, retries=2):
        def said(timeout):
            assert timeout == CFG["request"]["timeout_seconds_list"]
            if isinstance(has.get(s.id), str):
                raise D.WriterError(has[s.id])
            return [x if isinstance(x, D.Listed) else D.Listed(x) for x in has.get(s.id, [])]
        return NS(models=said)
    monkeypatch.setattr(models, "open_door", door)
    monkeypatch.setattr(models, "missing", lambda s: None)
    monkeypatch.setattr(K, "get_key", lambda store, s, services: (True, keyed.append(s.id)))
    return NS(has=has, keys=keyed)


def test_any_poets_side_by_side_with_one_key_for_a_service(started, lists):
    """D-0058, D-0060."""
    here = "http://localhost:8000/v1#my-model"
    lists.has.update(openai=["gpt-7", "gpt-6.2-sol", "gpt-image-3"], ollama=["qwen3:4b", "gemma3:12b"], google=["gemini-4-hydrogen"])
    asked = ["gpt", "openai/gpt-7", "ollama", here, "Gemini", "GPT", "openai"]
    assert S.main([x for name in asked for x in ("--model", name)]) == 0
    poets = started["studio"].poets
    assert {k: (p.name, list(p.models), p.first) for k, p in poets.items()} == {
        "gpt": ("GPT", ["gpt-7", "gpt-6.2-sol"], "gpt-6.2-sol"), "openai/gpt-7": ("gpt-7", ["gpt-7"], "gpt-7"), "ollama": ("Ollama", ["qwen3:4b", "gemma3:12b"], "qwen3:4b"),
        here: ("my-model", ["my-model"], "my-model"), "gemini": ("Gemini", ["gemini-4-hydrogen"], "gemini-4-hydrogen")}
    assert lists.keys == ["openai", "ollama", "localhost:8000", "google"] and len({id(p.session) for p in poets.values()}) == 1
    started.clear()
    assert S.main(["--model", "nobody"]) == 2 and not started


def test_a_key_that_its_service_refuses_is_said_at_the_start(started, lists, capsys):
    lists.has.update(anthropic="key")
    assert S.main([]) == 2 and not started
    said = capsys.readouterr().err
    assert "Anthropic does not take this API key" in said and "--forget-key" in said and "platform.claude.com" in said


@pytest.mark.parametrize("why,said", [("network", "did not answer"), ("limit", "is busy"), ("credit", "no credit"), ("service", "gave no list"), ("model", "gave no list"),
                                      ("way", "gave no list")])
def test_without_the_list_the_page_offers_the_models_the_project_knew(started, lists, capsys, why, said):
    lists.has.update(openai=why, openrouter=why)
    assert S.main(["--model", "gpt"]) == 0
    gpt = started["studio"].poets["gpt"]
    assert not gpt.now and gpt.first == "gpt-6.2-sol" and all(m.startswith("gpt-") and gpt.models[m].price for m in gpt.models) and len(gpt.models) == 4
    out = capsys.readouterr().out
    assert said in out and "4 models that this project knew on 2026-12-24" in out
    assert S.main(["--model", "openrouter"]) == 2 and "name one of its models" in capsys.readouterr().err                # nothing is known of everybody's


def test_one_model_is_asked_for_by_its_name_whatever_the_list_says(started, lists, capsys):
    ended = D.Listed("gpt-4.5", until="2026-07-14")
    lists.has.update(openai=["gpt-7", ended, D.Listed("ft:gpt-4.1:me")], ollama=["qwen3:latest"], google="network")
    for name, model, note in (("gpt-4.5", "gpt-4.5", "«gpt-4.5» ended on 2026-07-14"), ("gpt-4", "gpt-4", "has no «gpt-4» today"), ("openai/ft:gpt-4.1:me", "ft:gpt-4.1:me", None),
                              ("ollama/qwen3", "qwen3", None), ("gemini-1.5-pro", "gemini-1.5-pro", None)):
        assert S.main(["--model", name]) == 0 and list(started["studio"].poets[name].models) == [model]
        out = capsys.readouterr().out
        assert (note in out and "asked for by that name all the same" in out) if note else "note:" not in out


@pytest.mark.parametrize("has,said", [("off", "Ollama is not running on this computer. Start it"), ([], "Ollama has no model that writes yet"),
                                      (["nomic-embed-text:latest"], "ollama pull <name>")])
def test_a_computer_without_a_model_says_what_to_do(started, lists, capsys, has, said):
    lists.has.update(ollama=has)
    assert S.main(["--model", "ollama"]) == 2 and not started and said in capsys.readouterr().err


def test_whom_a_person_can_name_is_listed_without_a_key(monkeypatch, capsys, lists):
    monkeypatch.setattr(K, "get_key", lambda *a: pytest.fail("asked for a key"))
    lists.has.update(ollama=["qwen3:4b", "nomic-embed-text"], lmstudio="off", anthropic="key", openai="key", google="key", openrouter="key")
    assert S.main(["--models"]) == 0
    out = capsys.readouterr().out
    assert all(f"\n  {name} " in out for name in ("claude", "gpt", "gemini", "openrouter", "ollama", "lmstudio", "fanar")) and "Claude, from Anthropic" in out
    assert "  ollama       qwen3:4b\n" in out and "LM Studio is not running on this computer" in out and "openrouter/<name>" in out
    versions = [n for n in CFG["prices"]["usd_per_mtok"] if n in out]
    assert versions == ["claude-opus-5-6"]                                                         # the measured one; no other version is written here


def test_a_port_in_use_is_said_before_a_key_is_asked_for(monkeypatch, capsys):
    monkeypatch.setattr(S, "poets", lambda asked, cfg: pytest.fail("asked for a key first"))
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
