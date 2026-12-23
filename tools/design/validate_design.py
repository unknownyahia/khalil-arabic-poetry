import json, glob, os, re, sys, yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from _paths import DESIGN, REPO
D = str(DESIGN) + "/"
errors = []

# 1. parse everything
for f in sorted(glob.glob(D + "**/*", recursive=True)):
    if f.endswith(".json"):
        try: json.load(open(f, encoding="utf-8"), object_pairs_hook=lambda p: dict(p) if len({k for k, _ in p}) == len(p) else (_ for _ in ()).throw(ValueError("dup key")))
        except Exception as e: errors.append(f"parse {f}: {e}")
    elif f.endswith((".yaml", ".yml")):
        try: yaml.safe_load(open(f, encoding="utf-8"))
        except Exception as e: errors.append(f"parse {f}: {e}")

# 2. schemas: meta-validate, registry, examples
schemas = {}
for f in sorted(glob.glob(D + "schemas/*.schema.json")):
    s = json.load(open(f, encoding="utf-8")); name = os.path.basename(f)
    if s.get("$schema") != "https://json-schema.org/draft/2020-12/schema": errors.append(f"$schema {name}")
    if s.get("$id") != f"https://schemas.arabic-poetry.invalid/v1/{name}": errors.append(f"$id {name}: {s.get('$id')}")
    try: Draft202012Validator.check_schema(s)
    except Exception as e: errors.append(f"metaschema {name}: {e.message[:200]}")
    schemas[name] = s
reg = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in schemas.values()])
n_examples = 0
for name, s in schemas.items():
    v = Draft202012Validator(s, registry=reg)
    for ex in s.get("examples", []):
        n_examples += 1
        errs = list(v.iter_errors(ex))
        if errs: errors.append(f"example {name}: {errs[0].message[:200]}")
    # every $ref resolves
    def refs(node):
        if isinstance(node, dict):
            for k, x in node.items():
                if k == "$ref": yield x
                else: yield from refs(x)
        elif isinstance(node, list):
            for x in node: yield from refs(x)
    res = reg.resolver(base_uri=s["$id"])
    for r in refs(s):
        try: res.lookup(r)
        except Exception as e: errors.append(f"ref {name} -> {r}: {e}")

# 3. rules file validates against ruleset schema
rules = yaml.safe_load(open(D + "rules/meters.draft.yaml", encoding="utf-8"))
for e in Draft202012Validator(schemas["ruleset.schema.json"], registry=reg).iter_errors(rules):
    errors.append(f"rules vs ruleset schema: {e.message[:200]}")

# 4. cross references in markdown
mds = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(D + "*.md")}
heads = {}
for fn, t in mds.items():
    m = re.match(r"(\d\d)-", fn)
    if m: heads[m.group(1)] = set(int(x) for x in re.findall(r"^## (\d+)\.", t, re.M))
common = schemas["common.schema.json"]["$defs"]
enum_vals = set()
for k in ("reason_code", "selector_outcome", "terminal_status", "interruption_cause", "arm_id", "joint_outcome",
          "check_outcome", "vocalization_condition", "boundary_kind", "originality_disposition", "missingness"):
    enum_vals |= set(common[k]["enum"])
fixtures = {os.path.basename(f) for f in glob.glob(D + "fixtures/*.json")}
fixture_stems = {f[:-5] for f in fixtures}
schema_stems = {n[:-len(".schema.json")] for n in schemas}
param_text = open(D + "parameters.yaml", encoding="utf-8").read()
for fn, t in list(mds.items()) + [("parameters.yaml", param_text)]:
    for a, b in re.findall(r"\b(0[1-8]) §(\d+)", t):
        if int(b) not in heads.get(a, set()): errors.append(f"{fn}: dangling ref {a} §{b}")
    for b in re.findall(r"DES §(\d+)", t):
        if not 1 <= int(b) <= 21: errors.append(f"{fn}: dangling DES §{b}")
    for tok in re.findall(r"`([^`\n]+)`", t):
        if re.fullmatch(r"(format|length|meter|rawi|vocalization|copy|verifier)\.[a-z_]+", tok) and tok not in enum_vals:
            errors.append(f"{fn}: unknown reason code {tok}")
        if tok.endswith(".json") and "/" not in tok and not tok.endswith("schema.json") and tok not in fixtures and tok not in ("pool.json", "run.json", "manifest.json", "environment.json", "resolved_config.json", "probes.json", "reconciliation.json", "disjointness.json", "batch_decision.json", "rng.json", "sampler.json", "progress.json", "release.json"):
            errors.append(f"{fn}: unknown fixture {tok}")
    for stem in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", t):
        pass
# schema names cited in 'Schemas:' lines
for fn, t in mds.items():
    for line in re.findall(r"^Schemas?: (.*)$", t, re.M):
        for stem in re.findall(r"`([a-z-]+)`", line):
            if stem not in schema_stems: errors.append(f"{fn}: unknown schema {stem}")
    for line in re.findall(r"^.*Fixtures?: (.*)$", t, re.M):
        for name in re.findall(r"`([a-z_.]+\.json)`", line):
            if name not in fixtures: errors.append(f"{fn}: unknown fixture {name}")
# README fixture table stems
for stem in re.findall(r"`([a-z_]+(?:\.draft)?)` →", mds["README.md"]) + re.findall(r", `([a-z_]+(?:\.draft)?)`", mds["README.md"]):
    if stem not in fixture_stems and stem + "" not in fixture_stems: errors.append(f"README: unknown fixture stem {stem}")
# relative links
for fn, t in mds.items():
    for link in re.findall(r"\]\(([^)#]+)\)", t):
        if link.startswith("http"): continue
        p = os.path.normpath(os.path.join(D, link))
        if not (os.path.exists(p) or p.startswith(str(REPO / "docs" / "ARABIC")) or p.endswith("IMPROVEMENT_PLAN.md")):
            errors.append(f"{fn}: broken link {link}")
# versioned names (P-0004): a name the package versions, such as `requested_lines_blank_eos_v2`, must not appear
# unversioned or with a version the package does not define, in the package, the plan or the improved design
from _paths import PLAN, DES
versioned = {}
for t in list(mds.values()) + [param_text]:
    for name, v in re.findall(r"`([a-z][a-z0-9_]*?)_v(\d+)`", t):
        versioned.setdefault(name, set()).add(v)
docs = dict(mds)
docs["plan"] = open(PLAN, encoding="utf-8").read()
docs["improved design"] = open(DES, encoding="utf-8").read()
for label, t in docs.items():
    for name, vs in versioned.items():
        for m in re.finditer(r"(?<![A-Za-z0-9_])%s(?:_v(\d+))?(?![A-Za-z0-9_])" % re.escape(name), t):   # bare words too, as in the YAML block of P-0004 (P-0016)
            if m.group(1) is None or m.group(1) not in vs:
                errors.append(f"{label}: `{m.group(0)}` but the design package defines {name}_v{'/'.join(sorted(vs))}")
print(f"schemas={len(schemas)} examples={n_examples} fixtures={len(fixtures)} md={len(mds)} versioned_names={len(versioned)}")
print("\n".join(errors) if errors else "NO ERRORS")
sys.exit(1 if errors else 0)
