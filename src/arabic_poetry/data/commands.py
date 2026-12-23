"""The `data` command group (08 §2). Each planner loads and checks every input before a run directory exists
(a refusal is exit 2); the returned work runs inside the run lifecycle (a failure is exit 3)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from ..runner import producer, store_root
from . import clusters as cl
from . import index, prepare, registry, split, takedown


class Refused(Exception):
    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code, self.text = code, text


@dataclass
class Plan:
    out: Path
    resolved_config: dict
    work: object          # callable(run) -> manifest digest


def _yaml(path: str, what: str):
    """A YAML input that must also be JSON data: an unquoted date or other YAML-only value is refused, because
    the run records its inputs as canonical JSON."""
    import yaml
    try:
        value = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise Refused("input.missing", f"{what} {path}: {e.strerror or e}") from e
    except yaml.YAMLError as e:
        raise Refused("config.invalid", f"{what} {path}: {e}") from e
    try:
        canonical_bytes(value)
    except (TypeError, ValueError) as e:
        raise Refused("config.invalid", f"{what} {path} holds a value JSON cannot carry (quote dates): {e}") from e
    return value


def _jsonl(data: bytes) -> list[dict]:
    return [records.strict_loads(ln) for ln in data.decode("utf-8").splitlines()]


def _manifest(artifact_type, artifact_id, run, inputs, scope, permissions_ref, summary, command):
    return {"schema_version": 1, "artifact_type": artifact_type, "artifact_id": artifact_id,
            "producer": producer(command), "run_id": run.run_id, "protocol_ref": None, "inputs": inputs,
            "access_scope": scope, "permissions_ref": permissions_ref, "summary": summary}


def _packages(store: Path) -> dict:
    try:
        return artifacts.find_packages(store)
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("store.invalid", f"{store}: {e}") from e


def _check_not_suspended(manifest: dict, packages: dict) -> None:
    if manifest["artifact_id"] in takedown.suspended(packages):
        raise Refused("input.suspended", f"{manifest['artifact_id']} is suspended by a takedown (04 §8)")


def _read_input(path: str, expect_types: tuple[str, ...], packages: dict):
    """A package given on the command line: manifest-checked, of the expected type, not suspended."""
    try:
        manifest, files = artifacts.read_package(Path(path))
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("input.package_invalid", f"{path}: {e}") from e
    if manifest["artifact_type"] not in expect_types:
        raise Refused("input.wrong_artifact", f"{path} is a {manifest['artifact_type']}, not {' or '.join(expect_types)}")
    _check_not_suspended(manifest, packages)
    return manifest, files, sha256_hex((Path(path) / "manifest.json").read_bytes())


def _input_by_ref(manifest: dict, role: str, packages: dict):
    """The package a manifest names as an input, found in the store by artifact ID and manifest digest."""
    refs = [i for i in manifest["inputs"] if i["role"] == role]
    if len(refs) != 1:
        raise Refused("input.lineage", f"{manifest['artifact_id']} names {len(refs)} inputs with role {role}")
    ref = refs[0]
    found = packages.get(ref["artifact_id"])
    if found is None or found[2] != ref["sha256"]:
        raise Refused("input.not_found", f"{role} {ref['artifact_id']} with manifest {ref['sha256'][:12]} is not in the store")
    _check_not_suspended(found[1], packages)
    try:
        m, files = artifacts.read_package(found[0], ref["sha256"])
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("input.package_invalid", f"{found[0]}: {e}") from e
    return m, files, ref["sha256"]


def _refuse_fixture_only(manifest: dict) -> None:
    if manifest["summary"].get("use") == "fixture_only":
        raise Refused("input.fixture_only", f"{manifest['artifact_id']} is fixture_only (04 §2)")


def _permitted(eligibility_rows, role: str, failed_condition: str):
    """Poems whose row for `role` does not fail `failed_condition` (a permission recorded at prepare time)."""
    ok = {(r["poem_id"], r["record_version"]) for r in eligibility_rows
          if r["role"] == role and failed_condition not in r["failed"]}
    return lambda poem: (poem["poem_id"], poem["record_version"]) in ok


def _match_config(path: str) -> cl.MatchConfig:
    values = _yaml(path, "matching config")
    try:
        return cl.MatchConfig.from_dict(values or {})
    except (cl.ConfigInvalid, TypeError) as e:
        raise Refused("config.invalid", f"{path}: {e}") from e


# ---------------------------------------------------------------- data prepare

def plan_prepare(args) -> Plan:
    try:
        sources = registry.load_sources(Path(args.sources))
        for entry in sources.values():
            registry.require(entry, "prepare", args.local_fixture)
    except registry.PermissionRefused as e:
        raise Refused("permission.refused", str(e)) from e
    except (OSError, records.RecordError) as e:
        raise Refused("input.invalid", str(e)) from e
    for entry in sources.values():                       # preflight digests: exit 2 (08 §2); a change later is exit 3
        for f in entry["files"]:
            try:
                path, _ = artifacts.resolve(Path(args.snapshot), f["spelling"])
                data = path.read_bytes()
            except (OSError, artifacts.PathResolutionError) as e:
                raise Refused("input.missing", f"{f['spelling']}: {e}") from e
            if len(data) != f["bytes"] or sha256_hex(data) != f["sha256"]:
                raise Refused("input.digest_mismatch", f"{f['spelling']} differs from data/sources.yaml")
    perm_ref = sha256_hex(canonical_bytes(sorted(sources.values(), key=lambda e: e["source_id"])))

    def work(run):
        files, summary = prepare.prepare(sources, Path(args.snapshot), args.local_fixture)
        inputs = [{"role": "source", "artifact_id": sid, "sha256": sha256_hex(canonical_bytes(e))}
                  for sid, e in sorted(sources.items())]
        m = _manifest("corpus", "corpus-" + run.run_id, run, inputs, "restricted" if args.local_fixture else "project",
                      perm_ref, summary, "data prepare")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"sources": sources, "local_fixture": bool(args.local_fixture)}, work)


# ---------------------------------------------------------------- data split

SPLIT_KEYS = ("split_seed", "split_targets", "holdout_poets", "matching_config", "poet_aliases")


def plan_split(args) -> Plan:
    packages = _packages(store_root(args.env))
    manifest, files, digest = _read_input(args.dataset, ("corpus",), packages)
    _refuse_fixture_only(manifest)
    cfg = _yaml(args.config, "split config") or {}
    for key in SPLIT_KEYS:
        if key not in cfg:
            raise Refused("config.missing", f"{args.config}: {key}")
        if cfg[key] is None:
            raise Refused("config.undecided", f"{key} is a `decide` value fixed when the split is frozen (parameters.yaml)")
    targets = cfg["split_targets"]
    if set(targets) != set(split.PARTITIONS) or abs(sum(targets.values()) - 1) > 1e-9:
        raise Refused("config.invalid", "split_targets must give train, validation and test shares summing to 1")
    if not records.is_json_integer(cfg["split_seed"]):
        raise Refused("config.invalid", "split_seed must be an integer")
    match = _match_config(cfg["matching_config"])
    if not Path(cfg["poet_aliases"]).is_file():
        raise Refused("input.alias_table_missing", f"{cfg['poet_aliases']} does not exist")
    try:
        aliases = split.load_aliases(Path(cfg["poet_aliases"]))
    except ValueError as e:
        raise Refused("config.invalid", f"{cfg['poet_aliases']}: {e}") from e
    holdout = set(cfg["holdout_poets"])
    poems = _jsonl(files["poems.jsonl"])
    permitted = _permitted(_jsonl(files["eligibility.jsonl"]), "training", "permission.training")
    resolved = {"split_seed": cfg["split_seed"], "split_targets": targets, "holdout_poets": sorted(holdout),
                "matching": asdict(match), "poet_aliases_sha256": sha256_hex(Path(cfg["poet_aliases"]).read_bytes()),
                "dataset_manifest_sha256": digest}

    def work(run):
        out_files, summary, report = split.build(poems, match, cfg["split_seed"], targets, holdout, permitted,
                                                 split.poet_resolver(aliases))
        if not report["ok"]:
            raise RuntimeError("disjointness failed: " + "; ".join(report["problems"][:5]))
        m = _manifest("split_manifest", "split-" + run.run_id, run,
                      [{"role": "corpus", "artifact_id": manifest["artifact_id"], "sha256": digest}],
                      manifest["access_scope"], manifest["permissions_ref"], summary, "data split")
        return artifacts.publish(Path(args.out), out_files, m)
    return Plan(Path(args.out), resolved, work)


# ---------------------------------------------------------------- data index

def _train_poems(split_manifest: dict, split_files: dict, packages: dict):
    corpus, corpus_files, corpus_digest = _input_by_ref(split_manifest, "corpus", packages)
    train = {(r["poem_id"], r["record_version"]) for r in _jsonl(split_files["split_assignments.jsonl"])
             if r["partition"] == "train"}
    poems = [p for p in _jsonl(corpus_files["poems.jsonl"]) if (p["poem_id"], p["record_version"]) in train]
    elig = _jsonl(corpus_files["eligibility.jsonl"])
    return corpus, poems, elig


def plan_index(args) -> Plan:
    if args.role not in index.ROLES:
        raise Refused("input.invalid_role", f"--role must be one of {', '.join(index.ROLES)}")
    packages = _packages(store_root(args.env))
    match = _match_config(args.config)
    if args.role == "training":
        if args.training_splits:
            raise Refused("input.unexpected_option", "--training-splits is for the external_reference role")
        manifest, files, digest = _read_input(args.input, ("split_manifest",), packages)
        corpus, poems, elig = _train_poems(manifest, files, packages)
        allowed = [_permitted(elig, "training", "permission.training"),
                   _permitted(elig, "index_external", "permission.internal_indexing")]   # 04 §2: both keys
        reference, train_for_exclusion = poems, []
        inputs = [{"role": "split", "artifact_id": manifest["artifact_id"], "sha256": digest}]
        scope, perm_ref = manifest["access_scope"], manifest["permissions_ref"]
    else:
        if not args.training_splits:
            raise Refused("input.missing_option", "the external_reference role needs --training-splits")
        manifest, files, digest = _read_input(args.input, ("corpus",), packages)
        _refuse_fixture_only(manifest)
        reference = _jsonl(files["poems.jsonl"])
        allowed = [_permitted(_jsonl(files["eligibility.jsonl"]), "index_external", "permission.internal_indexing")]
        split_m, split_files, split_digest = _read_input(args.training_splits, ("split_manifest",), packages)
        corpus, train_for_exclusion, _ = _train_poems(split_m, split_files, packages)
        inputs = [{"role": "reference", "artifact_id": manifest["artifact_id"], "sha256": digest},
                  {"role": "split", "artifact_id": split_m["artifact_id"], "sha256": split_digest}]
        scopes = ("public", "project", "controlled", "restricted")
        scope = max(manifest["access_scope"], split_m["access_scope"], key=scopes.index)
        perm_ref = manifest["permissions_ref"]
    if not reference:
        raise Refused("input.empty", "no poems to index")
    refused = [p["poem_id"] for p in reference if not all(ok(p) for ok in allowed)]
    if refused:
        raise Refused("permission.refused", f"{len(refused)} poems lack the permissions this index needs, e.g. {refused[0]}")

    def work(run):
        kept, excl = index.exclusions(reference, train_for_exclusion, match) if train_for_exclusion else (reference, [])
        if not kept:
            raise RuntimeError("every reference cluster overlaps training; nothing to index")
        db = run.dir / "index.sqlite"                    # built in the run directory, published by copy
        profile = {"matching": match.matching, **{k: v for k, v in asdict(match).items() if k != "matching"}}
        index.build(db, kept, args.role, profile, match)
        con = index.open_read_only(db)
        try:
            probes = index.probes(con, kept[0]["bayts"], index.DISTINCT_PROBE, match)
        finally:
            con.close()
        if not probes["passed"]:
            raise RuntimeError(f"index probes failed: {probes}")
        out_files = {"index.sqlite": db.read_bytes(), "probes.json": canonical_bytes(probes)}
        if args.role == "external_reference":
            out_files["exclusions.jsonl"] = canonical_jsonl(excl)
        summary = {"role": args.role, "poems": len(kept), "excluded_clusters": len(excl), "profile": profile}
        m = _manifest("matching_index", f"index-{args.role}-{run.run_id}", run, inputs, scope, perm_ref, summary,
                      "data index")
        return artifacts.publish(Path(args.out), out_files, m)
    return Plan(Path(args.out), {"role": args.role, "matching": asdict(match), "inputs": inputs}, work)


# ---------------------------------------------------------------- data takedown

def plan_takedown(args) -> Plan:
    record = _yaml(args.record, "takedown record")
    if not isinstance(record, dict) or any(k not in record for k in takedown.REQUIRED):
        raise Refused("input.invalid_takedown", f"a takedown record needs {', '.join(takedown.REQUIRED)}")
    if not isinstance(record["record_ids"], list):
        raise Refused("input.invalid_takedown", "record_ids must be a list (empty means every record of the source)")
    store = store_root(args.env)
    packages = _packages(store)

    def work(run):
        seeds = set()
        for aid, (directory, m, digest) in packages.items():
            if m["artifact_type"] != "corpus" or not any(i["role"] == "source" and i["artifact_id"] == record["source_id"]
                                                         for i in m["inputs"]):
                continue
            if record["record_ids"]:
                _, files = artifacts.read_package(directory, digest)
                held = {p["poem_id"] for p in _jsonl(files["poems.jsonl"])}
                if not held & set(record["record_ids"]):
                    continue
            seeds.add(aid)
        hit = takedown.affected({aid: m for aid, (_, m, _) in packages.items()}, seeds)
        body = {"takedown_id": record["takedown_id"], "source_id": record["source_id"], "revision": record["revision"],
                "affected": hit}
        m = _manifest("audit_set", "takedown-" + record["takedown_id"], run, [], "controlled", "0" * 64,
                      {"kind": "takedown", "takedown_id": record["takedown_id"], "affected": len(hit)}, "data takedown")
        return artifacts.publish(Path(args.out), {"affected.json": canonical_bytes(body),
                                                  "record.json": canonical_bytes(record)}, m)
    return Plan(Path(args.out), {"record": record}, work)


PLANS = {("data", "prepare"): plan_prepare, ("data", "split"): plan_split, ("data", "index"): plan_index,
         ("data", "takedown"): plan_takedown}
