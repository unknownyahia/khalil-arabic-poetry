"""P-0060: the trials must measure what the studio does. D-0044's trials primed each request with the bayt
`tools/measurements/choose_primes.py` chose, while the studio picks from its bank by the request's seed, so the trials
measured primes the studio never uses. Now the studio's `write` and the trial tool both take the prime and the chooser
from `Studio.plan`, which picks with `primes.pick`, and the trial tool reads no other primes."""
import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TRIALS = REPO / "tools" / "measurements" / "fanar_trials.py"
STUDIO = REPO / "src" / "arabic_poetry" / "studio" / "app.py"


def calls(tree) -> set:
    return {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}


def method(tree, name: str):
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def trials_plan_as_the_studio(path: Path) -> bool:
    """The trial tool takes its primes from the studio's plan and from no --primes file."""
    text = path.read_text(encoding="utf-8")
    return "studio.plan" in calls(ast.parse(text)) and "--primes=" not in text


def test_the_studio_writes_from_its_plan_and_its_plan_picks_from_the_bank():
    tree = ast.parse(STUDIO.read_text(encoding="utf-8"))
    assert "self.plan" in calls(method(tree, "write"))
    assert "primes.pick" in calls(method(tree, "plan"))
    assert "primes.pick" not in calls(method(tree, "write"))


def test_the_trials_take_primes_and_the_chooser_from_the_studios_plan():
    assert trials_plan_as_the_studio(TRIALS)
