"""Run every repository check. Works the same on Windows, macOS and Linux.

    python tools/check.py              fast checks (about 10 seconds)
    python tools/check.py --notebook   also run the notebook tests (needs torch, transformers, peft, nbclient)

A check that cannot run here (a missing package, no corpus, wrong environment) says "skip" and why.

Each check names the problems (docs/problems/PROBLEMS.md) it guards, so a mistake that was fixed once
stays fixed. Exit 0 only when every check passes; skipped parts are printed with their reason.
"""
import argparse, filecmp, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DESIGN = REPO / "docs" / "design"
CHECKS = {}          # name -> (function, problem IDs it guards)
ARGS = argparse.Namespace(notebook=False)


def check(name, guards=()):
    def register(fn):
        CHECKS[name] = (fn, tuple(guards))
        return fn
    return register


def run(*args, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    return r.returncode, (r.stdout + r.stderr).strip()


@check("environment-pins", guards=["P-0037"])
def environment_pins():
    """With --notebook, every package pinned for Kaggle is installed at its pinned version, before any test runs.
    The smoke notebook's test removes torchao from the environment it runs in (P-0008), so a local copy of CI's
    environment drifts after one run; this says so instead of letting later runs pass without torchao (P-0037)."""
    if not ARGS.notebook:
        return None, "skipped: only with --notebook"
    from importlib import metadata
    pins = REPO / "tools" / "notebooks" / "requirements-kaggle-2026-12-22.txt"
    wrong = []
    for line in pins.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s#]+)", line)
        if not m:
            continue
        try:
            got = metadata.version(m[1])
        except metadata.PackageNotFoundError:
            got = None
        if got is None or got.split("+")[0] != m[2].split("+")[0]:
            wrong.append(f"{m[1]} {got or 'missing'} (pinned {m[2]})")
    return not wrong, "as pinned" if not wrong else f"{wrong}; reinstall: pip install -r {pins.relative_to(REPO)}"


@check("design-manifest", guards=["P-0002"])
def design_manifest():
    """Every file in docs/design matches docs/design/MANIFEST.sha256."""
    bad = []
    for line in (DESIGN / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((DESIGN / name).read_bytes()).hexdigest() != digest:
            bad.append(name)
    listed = {ln.split("  ", 1)[1] for ln in (DESIGN / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()}
    on_disk = {p.relative_to(DESIGN).as_posix() for p in DESIGN.rglob("*") if p.is_file() and p.name != "MANIFEST.sha256"}
    unlisted = sorted(on_disk - listed)
    return not bad and not unlisted, f"{len(listed)} files" + (f"; changed: {bad}" if bad else "") + (f"; not in manifest: {unlisted}" if unlisted else "")


@check("design-consistency", guards=["P-0002", "P-0004"])
def design_consistency():
    """Schemas, examples, rules, cross-references, names and links in the design package."""
    code, out = run(REPO / "tools" / "design" / "validate_design.py")
    return code == 0 and "NO ERRORS" in out, out.splitlines()[-1] if out else "no output"


@check("versioned-names-replay", guards=["P-0004", "P-0016"])
def versioned_names_replay():
    """Putting the stale stop-policy name back into the improved design makes the validator fail."""
    code, out = run(REPO / "tools" / "design" / "test_versioned_names.py")
    lines = [ln for ln in out.splitlines() if ln.startswith(("pass", "FAIL"))]
    return code == 0, f"{sum(ln.startswith('pass') for ln in lines)}/{len(lines)} cases as expected" + ("" if code == 0 else f": {lines}")


@check("spec-code", guards=["P-0002"])
def spec_code():
    """The code printed in 02 reproduces the boundary, parser and selection fixtures."""
    code, out = run(REPO / "tools" / "design" / "check_spec_code.py")
    return code == 0 and "failures: 0" in out, out.splitlines()[-1] if out else "no output"


@check("fixtures-reproduce", guards=["P-0001"])
def fixtures_reproduce():
    """Regenerating every fixture from tools/design gives identical bytes (no hand-typed values)."""
    with tempfile.TemporaryDirectory() as tmp:
        for script in ("make_fixtures_core.py", "make_fixtures_more.py", "make_schema_examples.py"):
            code, out = run(REPO / "tools" / "design" / script, tmp)
            if code != 0:
                return False, f"{script} failed: {out[-300:]}"
        made = sorted(Path(tmp).glob("*.json"))
        differ = [p.name for p in made if not filecmp.cmp(p, DESIGN / "fixtures" / p.name, shallow=False)]
        skipped = sorted({q.name for q in (DESIGN / "fixtures").glob("*.json")} - {p.name for p in made})
    note = f"{len(made) - len(differ)}/{len(made)} identical"
    if skipped:
        note += f"; not regenerated without the local Shawqi corpus: {', '.join(skipped)}"
    return not differ, note + (f"; DIFFER: {differ}" if differ else "")


@check("notebook-build", guards=["P-0009", "P-0018", "P-0031"])
def notebook_build():
    """Each committed notebook is exactly what its builder produces, and two builds are byte-identical (random cell
    IDs once made this check impossible to pass, P-0018). The survey notebook embeds the package, so any change
    under src/ needs a rebuild: python tools/notebooks/build_kaggle_survey.py."""
    try:
        import nbformat  # noqa: F401
    except ImportError:
        return None, "skipped: nbformat is not installed (pip install nbformat)"
    stale = []
    for builder, committed, extra in NOTEBOOKS:
        with tempfile.TemporaryDirectory() as tmp:
            builds = []
            for n in (1, 2):
                out_nb = Path(tmp) / f"nb{n}.ipynb"
                code, out = run(REPO / "tools" / "notebooks" / builder, out_nb, *extra)
                if code != 0:
                    return False, f"{builder}: {out[-300:]}"
                builds.append(out_nb.read_bytes())
        if builds[0] != builds[1]:
            return False, f"{builder}: two builds differ: the builder is not deterministic"
        if builds[0] != (REPO / "notebooks" / committed).read_bytes():
            stale.append(committed)
    return not stale, (f"{len(NOTEBOOKS)} notebooks identical, and two builds of each match" if not stale
                       else f"differs from its builder's output, rebuild it: {stale}")


@check("rules-replay", guards=["P-0010", "P-0012", "P-0021"])
def rules_replay():
    """The notebook's DDP microbatch rule, memory sweep and process-group time limit, replayed on the cases
    that went wrong."""
    code, out = run(REPO / "tools" / "notebooks" / "test_rules_replay.py", REPO / "notebooks" / "kaggle_t4x2_smoke_test.ipynb")
    lines = [ln for ln in out.splitlines() if ln.startswith(("pass", "FAIL"))]
    return code == 0, f"{sum(ln.startswith('pass') for ln in lines)}/{len(lines)} replays pass" + ("" if code == 0 else f": {lines}")


@check("parameters-vs-measurements", guards=["P-0011"])
def parameters_vs_measurements():
    """Token caps hold the longest measured texts: the Kaggle probe (4 fully vocalized bayts) and the
    whole Shawqi corpus (docs/measurements/*-shawqi-token-lengths.json), each plus EOS."""
    try:
        import yaml
    except ImportError:
        return None, "skipped: PyYAML is not installed"
    params = yaml.safe_load((DESIGN / "parameters.yaml").read_text(encoding="utf-8"))
    per_slot = params["generation"]["max_new_tokens_per_slot"]["value"]
    context = params["training"]["max_train_context"]["value"]
    targets, examples = {}, {}
    for path in sorted((REPO / "docs" / "measurements").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("token_probe"):
            probe = data["token_probe"]
            targets["probe"] = max(max(probe["vocalized_target_tokens"].values()), max(probe["plain_target_tokens"].values())) + 1
            examples["probe"] = max(probe["example_tokens"].values())
        for view, v in data.get("views", {}).items():
            targets[f"corpus {view}"] = v["longest_4_bayts"] + 1
            examples[f"corpus {view}"] = v["longest_example_tokens"]
    if not targets:
        return None, "skipped: no token measurements"
    ok = per_slot >= max(targets.values()) and context >= max(examples.values())
    return ok, (f"max_new_tokens_per_slot {per_slot} >= {max(targets.values())} ({max(targets, key=targets.get)}); "
                f"max_train_context {context} >= {max(examples.values())} ({max(examples, key=examples.get)})")


ID = re.compile(r"\b[PD]-\d{4}\b")


@check("problem-log", guards=["P-0014", "P-0065"])
def problem_log():
    """Every problem has the five steps; every fixed one names a guard that exists and mentions its ID."""
    text = (REPO / "docs" / "problems" / "PROBLEMS.md").read_text(encoding="utf-8")
    entries = re.split(r"^## (?=P-\d{4})", text, flags=re.M)[1:]
    errors, guarded = [], 0
    guarded_by_checks = {pid for _, (_, ids) in CHECKS.items() for pid in ids}
    for e in entries:
        pid = e[:6]
        for part in ("**Identify.**", "**Diagnose.**", "**Design.**", "**Push through.**", "**Never again.**"):
            if part not in e:
                errors.append(f"{pid} lacks {part}")
        status = re.search(r"^- Status: (\w+)", e, flags=re.M)
        if not status or status.group(1) not in ("open", "fixed", "guarded", "accepted"):
            errors.append(f"{pid} has no valid status")
            continue
        if status.group(1) in ("fixed", "guarded"):
            guards = re.findall(r"`(check:[\w-]+|[\w./-]+\.(?:py|md|ipynb|yaml|yml|json|txt)|tools/hooks/[\w-]+)`",
                                e.split("**Never again.**", 1)[-1])
            if not guards:
                errors.append(f"{pid} is {status.group(1)} but names no guard")
            for g in guards:
                if g.startswith("check:"):
                    if g[6:] not in CHECKS or pid not in CHECKS[g[6:]][1]:
                        errors.append(f"{pid}: {g} does not exist or does not list {pid}")
                else:
                    path = REPO / g
                    if g in PRIVATE and kept_private():
                        continue
                    if not path.exists() or pid not in path.read_text(encoding="utf-8", errors="replace"):
                        errors.append(f"{pid}: guard {g} is missing or does not mention {pid}")
            guarded += 1
    for pid in guarded_by_checks:
        if f"## {pid}" not in text:
            errors.append(f"a check guards {pid}, which is not in the log")
    errors += index_errors(text, entries)
    return not errors, f"{len(entries)} problems, {guarded} closed with guards" + (f"; {errors}" if errors else "")


def index_errors(text: str, entries: list) -> list:
    """The index at the top lists every entry once, with the entry's status (P-0065: P-0063 had no row)."""
    rows = re.findall(r"^\| (P-\d{4}) \| .+ \| (\w+) \| .+ \|$", text, flags=re.M)
    index, errors = dict(rows), []
    if len(index) != len(rows):
        errors.append("an ID appears twice in the index")
    for e in entries:
        pid, status = e[:6], re.search(r"^- Status: (\w+)", e, flags=re.M)
        if pid not in index:
            errors.append(f"{pid} is not in the index")
        elif status and index[pid] != status.group(1):
            errors.append(f"{pid}: the index says {index[pid]}, the entry {status.group(1)}")
    for pid in set(index) - {e[:6] for e in entries}:
        errors.append(f"{pid} is in the index but not in the log")
    return errors


@check("decision-records", guards=["P-0015"])
def decision_records():
    """Each decision record has its context, options, why, why not and revisit trigger; the index lists all."""
    folder = REPO / "docs" / "decisions"
    records = sorted(folder.glob("D-*.md"))
    index = (folder / "README.md").read_text(encoding="utf-8")
    errors = []
    for r in records:
        t = r.read_text(encoding="utf-8")
        did = r.name[:6]
        if not t.startswith(f"# {did}:"):
            errors.append(f"{r.name}: title must start with '# {did}:'")
        for h in ("## Context", "## Options", "## Decision", "## Why", "## Why not", "## Revisit when"):
            if f"\n{h}" not in t:
                errors.append(f"{did} lacks {h}")
        status = re.search(r"^- Status: (.+)$", t, flags=re.M)
        if not status or not re.match(r"(accepted|proposed|rejected|superseded by D-\d{4})", status.group(1)):
            errors.append(f"{did} has no valid status")
        if did not in index:
            errors.append(f"{did} is missing from the index")
    return not errors, f"{len(records)} records" + (f"; {errors}" if errors else "")


PRIVATE = ("docs/handoffs/README.md", "docs/history/HISTORY.md", "tools/private/make_public_copy.py")


def kept_private() -> str | None:
    """Why a check has nothing to read in the public copy, which is made without the PRIVATE files (D-0057). Where only some of them
    are missing, something is wrong, and the check goes on and fails."""
    return "skipped: kept private (D-0057)" if not any((REPO / p).exists() for p in PRIVATE) else None


@check("handoffs", guards=["P-0020"])
def handoffs():
    """Every open request to Yahia hands over the exact thing (a file, commands or a question) with numbered steps."""
    if kept_private():
        return None, kept_private()
    sys.path.insert(0, str(REPO / "tools" / "handoffs"))
    import register
    text = register.REGISTER.read_text(encoding="utf-8")
    errors = register.errors(text)
    total = len(re.findall(r"^## H-\d{3}", text, flags=re.M))
    still_open = len(re.findall(r"^- Status: open", text, flags=re.M))
    return not errors, f"{total} hand-offs, {still_open} open" + (f"; {errors}" if errors else "")


@check("history-append-only", guards=["P-0015"])
def history_append_only():
    """docs/history/HISTORY.md only grows: the committed text (HEAD, and HEAD~1 in CI) is a prefix of today's."""
    if kept_private():
        return None, kept_private()
    path = "docs/history/HISTORY.md"
    now = (REPO / path).read_text(encoding="utf-8")
    compared = []
    for rev in ("HEAD", "HEAD~1"):
        r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=REPO, capture_output=True)
        if r.returncode != 0:
            continue                      # no git, or the file did not exist at that commit
        old = r.stdout.decode("utf-8").replace("\r\n", "\n").rstrip()
        if not now.replace("\r\n", "\n").startswith(old):
            return False, f"the {rev} text was changed, not appended to; add a correction entry instead"
        compared.append(rev)
    return True, "only appended since " + (", ".join(compared) if compared else "the file was created")


@check("design-copies", guards=["P-0002"])
def design_copies():
    """The package's schemas and rule file and the tests' fixtures are byte-identical to the design package (slice 1
    copies the schemas and fixtures unchanged, slice 3 the rule file), and the configs' copies of parameters.yaml
    values are equal to it. The other meters' rules are the personal project's and no part of the design (D-0054)."""
    import yaml
    pairs = [(DESIGN / "schemas", REPO / "src" / "arabic_poetry" / "schemas", "*.json"),
             (DESIGN / "fixtures", REPO / "tests" / "fixtures", "*.json"),
             (DESIGN / "rules", REPO / "src" / "arabic_poetry" / "rules", "*.yaml")]
    differ, own = [], {"meters.more.yaml"}
    for src, dst, glob in pairs:
        names = {p.name for p in src.glob(glob)} | {p.name for p in dst.glob(glob)} - own
        differ += [f"{dst.relative_to(REPO).as_posix()}/{n}" for n in sorted(names)
                   if not (src / n).exists() or not (dst / n).exists() or (src / n).read_bytes() != (dst / n).read_bytes()]
    params = yaml.safe_load((DESIGN / "parameters.yaml").read_text(encoding="utf-8"))["data"]
    copies = {"configs/data/matching.yaml": None, "configs/data/split.yaml": ["split_targets"]}
    for rel, keys in copies.items():
        cfg = yaml.safe_load((REPO / rel).read_text(encoding="utf-8"))
        for k in keys or cfg:
            if k not in params or params[k].get("value") != cfg.get(k):
                differ.append(f"{rel}:{k}")
    return not differ, "identical" if not differ else f"differ from docs/design: {differ}"


def left_to_the_platform(source: str) -> list[tuple[int, str]]:
    """(line, what is missing) for every text file that this code opens without naming its encoding, or writes without naming its line
    ending. Python then takes the platform's: cp1252 and \\r\\n on Windows, UTF-8 and \\n elsewhere."""
    import ast
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        given, args = {k.arg: k.value for k in node.keywords}, node.args
        if name in ("read_text", "write_text"):
            mode, encoded = name[0], "encoding" in given or len(args) > (name == "write_text")
        elif name in ("open", "fdopen", "NamedTemporaryFile"):
            method = isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", "") not in ("io", "os")
            at = 0 if method else 1                                                     # Path.open(mode) and open(path, mode)
            mode = getattr(given.get("mode", args[at] if len(args) > at else None), "value", None if method or len(args) > at else "r")
            encoded = "encoding" in given
            if not isinstance(mode, str) or "b" in mode or set(mode) - set("rwaxt+"):   # bytes, or something else that opens
                continue
        else:
            continue
        found += [(node.lineno, "encoding")] * (not encoded) + [(node.lineno, "newline")] * (bool(set(mode) & set("wax+")) and "newline" not in given)
    return found


@check("text-files", guards=["P-0019", "P-0096"])
def text_files():
    """Every text file that the project's code opens names its encoding, and its line ending where it writes, so that a file is the same
    bytes on every platform. What a test writes is thrown away, so there only the encoding is looked at."""
    missing, files = [], 0
    for top in ("src", "tools", "docs/architecture/source", "tests"):
        for p in sorted((REPO / top).rglob("*.py")):
            files += 1
            missing += [f"{p.relative_to(REPO).as_posix()}:{line} names no {what}" for line, what in left_to_the_platform(p.read_text(encoding="utf-8"))
                        if top != "tests" or what == "encoding"]
    return not missing, f"{files} files of code" + (f"; {missing}" if missing else "")


@check("no-ignored-sources", guards=["P-0030"])
def no_ignored_sources():
    """Nothing the platform reads is hidden by .gitignore: every file under the source folders is tracked or
    trackable, apart from the intended ignores (P-0030: `models/` once hid `configs/models/`)."""
    intended = ("__pycache__/", ".pyc", ".DS_Store", "docs/architecture/source/_preview/", "docs/architecture/source/fonts/",
                ".pytest_cache/", ".ipynb_checkpoints/", ".egg-info/")                      # the last is what `pip install -e .` leaves
    folders = ["configs", "data", "src", "tests", "tools", "docs", "notebooks", ".github"]
    try:
        out = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--", *folders],
                             cwd=REPO, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"skipped: git is not available ({e})"
    if out.returncode != 0:
        return None, f"skipped: not a git checkout ({out.stderr.strip()[:80]})"
    hidden = [p for p in out.stdout.splitlines() if p and not any(m in p for m in intended)]
    return not hidden, "none hidden" if not hidden else f"ignored by .gitignore: {hidden[:8]}"


KEYS = re.compile(r"(?:sk-|\bk-)?ant-[a-z]{3,6}\d*-[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{30,}|\bhf_[A-Za-z0-9]{30,}"
                  r"|\bsk-(?:proj|svcacct|or-v1)-[A-Za-z0-9_-]{24,}|\bAIza[A-Za-z0-9_-]{35}|\bAQ\.[A-Za-z0-9_-]{30,}")        # the services of configs/external/models.yaml (D-0058)


def key_lines(text: str) -> list[int]:
    """The lines that hold something shaped like a key of Anthropic, OpenAI, Google, OpenRouter, GitHub or Hugging Face, by number only:
    the key itself is never repeated."""
    return [n for n, line in enumerate(text.splitlines(), 1) if KEYS.search(line)]


@check("no-keys", guards=["P-0073"])
def no_keys():
    """No file of the repository holds a key: a key in Git history cannot be taken back, only revoked."""
    try:
        names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=REPO, capture_output=True,
                               timeout=60, check=True).stdout.decode("utf-8").split("\0")
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"skipped: git is not available ({type(e).__name__})"
    found, read = [], 0
    for name in filter(None, names):
        path = REPO / name
        if path.is_file() and path.stat().st_size < 20_000_000:
            read += 1
            found += [f"{name}:{n}" for n in key_lines(path.read_text(encoding="utf-8", errors="ignore"))]
    return not found, f"{read} files, no key" if not found else f"something shaped like a key in {found[:8]}: remove it and revoke the key"


def what_failed(out: str) -> str:
    """The name of every test that failed, then the end of pytest's output. On GitHub pytest prints each message whole, and the last one
    alone can fill any cut from the end, so that no test is named (P-0096)."""
    names = re.findall(r"^(?:FAILED|ERROR) (.+?)(?: - |$)", out, flags=re.M)
    return "".join(f"{n}\n" for n in names) + out[-1500:]


@check("unit-tests", guards=["P-0022", "P-0023", "P-0025", "P-0026", "P-0027", "P-0028", "P-0029", "P-0031", "P-0032", "P-0033", "P-0034", "P-0024", "P-0036", "P-0038", "P-0039", "P-0040", "P-0041", "P-0042", "P-0043", "P-0044", "P-0045", "P-0046", "P-0047", "P-0048", "P-0049", "P-0050", "P-0051", "P-0052", "P-0053", "P-0054", "P-0055", "P-0056", "P-0057", "P-0058", "P-0059", "P-0060", "P-0061", "P-0062", "P-0064", "P-0065", "P-0066", "P-0067", "P-0068", "P-0069", "P-0070", "P-0071", "P-0072", "P-0073", "P-0074", "P-0075", "P-0076", "P-0077", "P-0078", "P-0079", "P-0080", "P-0081", "P-0082", "P-0083", "P-0084", "P-0085", "P-0086", "P-0087", "P-0088", "P-0089", "P-0090", "P-0091", "P-0092", "P-0093", "P-0094", "P-0095", "P-0097", "P-0098"])
def unit_tests():
    """The package's tests (python -m pytest): contracts, generation, evaluation, states and CLI."""
    try:
        import pytest  # noqa: F401
    except ImportError:
        return None, "skipped: pytest is not installed (pip install -r tools/requirements-checks.txt)"
    code, out = run("-m", "pytest", "-p", "no:cacheprovider")
    last = [ln for ln in out.splitlines() if ln.strip()][-1] if out else "no output"
    return code == 0, last if code == 0 else what_failed(out)


@check("times-not-in-future", guards=["P-0024"])
def times_not_in_future():
    """Times in the history, the problem log's 'Found' lines and the estimates' 'written at' times are not later
    than now (Qatar time, UTC+3).
    This catches a typed time only while it is still in the future; CLAUDE.md rule 15 covers the rest."""
    import datetime as dt
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).replace(tzinfo=None)
    months = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                          "September", "October", "November", "December"], 1)}
    seen, late = 0, []

    def stamp(day, month, year, hhmm, where):
        nonlocal seen
        h, m = map(int, hhmm.split(":"))
        t = dt.datetime(int(year), months[month], int(day), h, m)
        seen += 1
        if t > now:
            late.append(f"{where}: {t:%d %b %H:%M}")

    day, history = None, REPO / "docs" / "history" / "HISTORY.md"
    for line in [] if kept_private() else history.read_text(encoding="utf-8").splitlines():
        head = re.match(r"^## (\d{1,2}) (\w+) (\d{4})$", line)
        if head:
            day = head.groups()
            continue
        lead = re.match(r"^- (\d{2}:\d{2})(?:[–-](\d{2}:\d{2}))?\b", line)
        if day and lead:
            for hhmm in filter(None, lead.groups()):
                stamp(*day, hhmm, "HISTORY.md")
    for found in re.finditer(r"^- Found: (\d{1,2}) (\w+) (\d{4}),(.*)$", (REPO / "docs" / "problems" / "PROBLEMS.md").read_text(encoding="utf-8"), re.M):
        for hhmm in re.findall(r"\b(\d{2}:\d{2})\b", found[4]):       # every time in the line (P-0024, 11:00)
            stamp(found[1], found[2], found[3], hhmm, "PROBLEMS.md")
    short = {m[:3]: m for m in months}                    # estimates rows start "| 23 Dec |" (P-0024, 10:36)
    for row in (REPO / "docs" / "measurements" / "estimates.md").read_text(encoding="utf-8").splitlines():
        date = re.match(r"^\| (\d{1,2}) (\w{3}) \|", row)
        if date and date[2] in short:
            month = months[short[date[2]]]                # rows carry no year: the latest year not after today
            year = now.year if (month, int(date[1])) <= (now.month, now.day) else now.year - 1
            for hhmm in re.findall(r"written at (\d{2}:\d{2})", row):
                stamp(date[1], short[date[2]], str(year), hhmm, "estimates.md")
    return not late, f"{seen} times, none after {now:%d %b %H:%M}" if not late else f"in the future: {late}"


@check("figure-icons", guards=["P-0006"])
def figure_icons():
    """Every icon loads into valid SVG through the figure's own loader. The committed icons carry the
    content-credential metadata that broke the loader once, so this replays the original failure."""
    try:
        import fontTools  # noqa: F401  (diagram.py imports it)
    except ImportError:
        return None, "skipped: fontTools is not installed (pip install fonttools)"
    import xml.etree.ElementTree as ET
    src = REPO / "docs" / "architecture" / "source"
    sys.path.insert(0, str(src))
    try:
        import diagram
    finally:
        sys.path.pop(0)
    names = sorted(p.stem for p in (src / "icons").glob("*.svg"))
    with_metadata = sum("<metadata" in (src / "icons" / f"{n}.svg").read_text(encoding="utf-8") for n in names)
    bad = []
    for name in names:
        body = diagram._lucide(name)
        try:
            ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{body}</svg>')
        except ET.ParseError as e:
            bad.append(f"{name}: {e}")
    return not bad, f"{len(names)} icons, {with_metadata} with transfer metadata" + (f"; {bad}" if bad else "")


NOTEBOOKS = [("build_kaggle_smoke.py", "kaggle_t4x2_smoke_test.ipynb", ()),
             ("build_kaggle_survey.py", "kaggle_vocalization_survey.ipynb", ()),
             ("build_kaggle_survey.py", "kaggle_one_example_survey.ipynb", ("configs/experiments/one-example-survey.yaml",)),
             ("build_kaggle_fanar.py", "kaggle_fanar_poems.ipynb", ())]
NOTEBOOK_TESTS = [(t, "kaggle_t4x2_smoke_test.ipynb", ()) for t in
                  ["run_local.py", "test_fp16_path_cpu.py", "test_resume_detects_broken_restore.py",
                   "test_failure_is_reported.py", "test_kaggle_versions.py"]] + \
                 [("run_survey_local.py", "kaggle_vocalization_survey.ipynb", ()),
                  ("run_survey_local.py", "kaggle_one_example_survey.ipynb", ("one_example_report.json", "one_example_pools.zip")),
                  ("run_fanar_local.py", "kaggle_fanar_poems.ipynb", ())]


@check("notebook-tests", guards=["P-0008", "P-0009", "P-0013", "P-0017"])
def notebook_tests():
    """The smoke notebook on CPU with a tiny random Qwen3, five ways, each survey notebook once, and the Fanar notebook
    with a tiny random GPT-2 (it installs the pinned transformers 4.51.3 stack, so it needs PyPI). Slow (a few
    minutes): only with --notebook.
    test_kaggle_versions.py runs only in an environment made from requirements-kaggle-2026-12-22.txt."""
    if not ARGS.notebook:
        return None, "skipped: run with --notebook (needs torch, transformers, peft, nbclient)"
    passed, notes = 0, []
    for test, notebook, extra in NOTEBOOK_TESTS:
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run(REPO / "tools" / "notebooks" / test, REPO / "notebooks" / notebook, tmp, *extra)
        if code == 0:
            passed += 1
        elif code == 77:
            notes.append(f"{test} {out.splitlines()[-1]}")
        else:
            notes.append(f"{test} FAILED:\n{out[-1500:]}")
    failed = [n for n in notes if "FAILED" in n]
    return not failed, f"{passed}/{len(NOTEBOOK_TESTS)} passed" + (f"; {'; '.join(notes)}" if notes else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notebook", action="store_true", help="also run the notebook tests")
    ARGS.notebook = ap.parse_args().notebook
    failed = 0
    for name, (fn, guards) in CHECKS.items():
        try:
            ok, note = fn()
        except Exception as e:  # noqa: BLE001 - a crashing check is a failed check
            ok, note = False, f"{type(e).__name__}: {e}"
        label = "pass" if ok else "skip" if ok is None else "FAIL"
        failed += ok is False
        print(f"  {label}  {name:28s} {note}" + (f"  [guards {', '.join(guards)}]" if guards else ""))
    print("all checks passed" if not failed else f"{failed} check(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
