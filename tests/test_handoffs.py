"""Hand-offs to Yahia carry the exact thing (P-0020). The register refuses a request that only names a task, and the
prosodist's review packet is rebuilt byte for byte from the rule sources, with each Arabic rendering tied to the
English it was written from."""
import importlib.util
from pathlib import Path

import pytest
import yaml

TOOLS = Path(__file__).resolve().parents[1] / "tools" / "handoffs"


def load(name):
    spec = importlib.util.spec_from_file_location(f"handoffs_{name}", TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


register = load("register")
packet = load("prosodist_packet")

# The status message of 23 Dec, about 12:09, asked for these four things by name: no file, no commands, no question.
ORIGINAL_ASKS = [
    "A prosodist.",
    "The raters.",
    "The Shawqi permission, and a decision on who labels meter and rawī for the corpus poems.",
    "Whether the GitHub rename to `unknownyahia/khalil` was intended.",
]


@pytest.mark.skipif(not (TOOLS.parent / "private").is_dir(), reason="the public copy has no register (D-0057)")
def test_the_register_in_the_repository_passes():
    assert register.errors(register.REGISTER.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("ask", ORIGINAL_ASKS)
def test_a_request_that_only_names_the_task_is_refused(ask):
    """The recurrence replayed: each ask of that message, as an open entry in the same words, is refused."""
    entry = f"## H-001: {ask}\n\n- Status: open\n\n1. {ask}\n"
    assert any("hands over nothing" in e for e in register.errors(entry))


def test_a_request_that_puts_a_key_on_the_screen_is_refused():
    """P-0073, replayed: the steps of H-015 and H-018, whose export line stood on the screen with the key in it and came
    along when the terminal's output was copied into the chat."""
    entry = "## H-001: Run it\n\n- Status: open\n\n1. Set the key.\n\n```bash\n{}\n```\n"
    for line in ('export ANTHROPIC_API_KEY="..."', '$env:ANTHROPIC_API_KEY="..."', "run the `export` line with the real key"):
        assert any("puts a key on the screen" in e for e in register.errors(entry.format(line)))
    assert register.errors(entry.format("python ask_claude.py x-requests.jsonl")) == []


def test_the_same_requests_pass_once_they_hand_over_the_thing(tmp_path):
    (tmp_path / "packet.html").write_text("<p>rules</p>", encoding="utf-8")
    with_file = "## H-001: Review\n\n- Status: open\n- Files: `packet.html`\n\n1. Send the PDF.\n"
    question = ("## H-002: Rename\n\n- Status: open\n- Question: Did you mean to rename the repository to "
                "`unknownyahia/khalil`?\n\n1. Answer yes or no.\n")
    commands = "## H-003: Laptop\n\n- Status: open\n\n1. Run:\n\n```powershell\ngit pull\n```\n"
    for entry in (with_file, question, commands):
        assert register.errors(entry, root=tmp_path) == []


def test_a_named_file_must_exist_and_steps_must_be_numbered(tmp_path):
    entry = "## H-001: Review\n\n- Status: open\n- Files: `packet.html`\n\nSend it.\n"
    found = register.errors(entry, root=tmp_path)
    assert any("packet.html not found" in e for e in found)
    assert any("no numbered steps" in e for e in found)


def test_an_entry_being_prepared_says_by_whom():
    assert register.errors("## H-004: Sources\n\n- Status: preparing (Claude)\n") == []
    assert any("by whom" in e for e in register.errors("## H-004: Sources\n\n- Status: preparing\n"))


def test_a_dropped_request_no_longer_needs_its_file():
    entry = "## H-001: Review\n\n- Status: dropped, 23 Dec: no longer needed (D-0034)\n- Files: `missing.pdf`\n"
    assert register.errors(entry) == []


def test_the_packet_is_rebuilt_byte_for_byte(tmp_path):
    out = tmp_path / "packet.html"
    packet.main(["prosodist_packet.py", str(out)])
    assert out.read_bytes() == packet.OUT.read_bytes()


def test_a_changed_rule_cannot_keep_its_old_rendering():
    english = dict(packet.items("03§4", packet.section(packet.VERIFIER, "4")))["03§4.PW01"]
    assert packet.rendering("03§4.PW01", english)
    with pytest.raises(SystemExit, match="changed"):
        packet.rendering("03§4.PW01", english.replace("twice", "three times"))
    with pytest.raises(SystemExit, match="no Arabic rendering"):
        packet.rendering("03§4.PW99", "A new rule.")


def test_every_item_to_confirm_becomes_a_question():
    rules = yaml.safe_load(packet.RULES.read_text(encoding="utf-8"))
    asked = [english for _, english, _ in packet.questions(rules)]
    for _, _, text in packet.confirms(rules):
        assert text in asked
    for key in ("03§4", "03§9"):
        for _, english in packet.items(key, packet.section(packet.VERIFIER, key[-1])):
            if "**Confirm" in english:
                assert english in asked


def test_arrows_in_arabic_examples_point_the_way_arabic_is_read():
    """The first rendering showed «الْحَقُّ → حَقْقُ» with the arrow pointing back at the source."""
    shown = packet.inline("الْحَقُّ → حَقْقُ")
    assert shown == '<bdi dir="rtl" lang="ar">الْحَقُّ ← حَقْقُ</bdi>'
    assert packet.inline("غَادَرَ → غَا = 1 0").endswith('= <bdi dir="ltr">1 0</bdi></bdi>')
    assert packet.inline("(03 §1)", rtl=True) == '(<bdi dir="ltr">03 §1</bdi>)'
