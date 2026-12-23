"""Authored test material for the data tests. Every line here was written for the tests; none is corpus text."""
import hashlib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
ALLOWED = {k: "allowed" for k in ("acquisition", "internal_indexing", "training", "evaluation", "reviewer_access",
                                 "hosted_judge", "excerpt_publication", "adapter_release", "serving")}

# Short authored poems: lists of (sadr, ajuz).
P1 = [("سلام على الوادي الجميل", "وعين الماء تجري في السهول"),
      ("وفي الصبح نغدو للحقول", "ونرجع والشمس عند الأفول"),
      ("ونكتب في الدفتر الأخضر", "حكايات جدي عن النخيل"),
      ("ونسهر في الليل نحكي", "عن البحر والسفن والرحيل")]
P1_EDITION = [P1[0], P1[1], ("ونكتب في الدفتر الأخضرِ", "حكايات جدي عن النخيلِ"), ("ونسهر في الليل نحكي", "عن البحر والسفن والدليل")]
P1_EXCERPT = [P1[0], P1[1], P1[2], ("وتلك الأيام لا تعود", "كما يعود الطير للسهول")]
P2 = [("رأيت المدينة تصحو", "على صوت باعة الخبز"),
      ("وتمضي الحافلات سراعا", "وتعلو مآذن الحي"),
      ("ويضحك طفل صغير", "ويرسم شمسا على الجدار")]
SHARED = ("هنا يلتقي الأصحاب دوما", "على قهوة المساء الطويل")
P3 = [("أحب الكتاب القديم", "وأوراقه الصفراء"), SHARED, ("وأقرأ فيه الحكايا", "إلى آخر الليل")]
P4 = [("مشينا على شاطئ البحر", "نعد الموج والصخر"), SHARED, ("وغنى الصياد لحنا", "فردد صوته النهر")]

WORDS = ["قمر", "نهر", "ليل", "صبح", "ورد", "غيم", "ريح", "بحر", "رمل", "نخل", "طير", "حقل", "باب", "دار", "درب",
         "سفر", "ضوء", "ظل", "نار", "ماء", "ثلج", "عشب", "حجر", "جبل", "سهل", "واد", "نجم", "شمس", "برق", "مطر"]


def generated_poem(i: int, n_bayts: int = 2):
    """A distinct authored poem: word choices from a fixed list, driven by i (no two share a bayt)."""
    def half(j, k):
        x = (i * 7919 + j * 104729 + k * 1299709) % (len(WORDS) ** 3)
        return " ".join(WORDS[(x // len(WORDS) ** e) % len(WORDS)] for e in range(3)) + f" {i}-{j}-{k}"
    return [(half(j, 0), half(j, 1)) for j in range(n_bayts)]


def pid(name: str) -> str:
    """The poem ID a test calls `name`."""
    from arabic_poetry.domain import poem_id
    return poem_id("authored-fixture", name)


def record(name: str, bayts, poet: str | None = "Authored Poet", meter: str | None = None, version: int = 1):
    """A minimal in-memory poem record for the cluster, split and index functions."""
    return {"poem_id": pid(name), "record_version": version, "bayts": [{"sadr": s, "ajuz": a} for s, a in bayts],
            "poet": {"original": poet, "canonical": None} if poet else None, "meter": {"canonical": meter}}


def text_of(bayts) -> str:
    return "\n".join(f"{s}\n{a}" for s, a in bayts)


def write_source(root: Path, files: dict, permitted=None, source_id="authored-fixture", attribution="Authored Poet",
                 status="admitted") -> Path:
    """files: display name -> str (LF between halves, written with CRLF) or bytes (written as given).
    Writes the files under root/src and a one-entry registry at root/sources.yaml; returns its path."""
    entries = []
    (root / "src").mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        data = body if isinstance(body, bytes) else body.replace("\n", "\r\n").encode("utf-8")
        (root / "src" / name).write_bytes(data)
        entries.append({"spelling": f"src/{name}", "display_name": name, "sha256": hashlib.sha256(data).hexdigest(),
                        "bytes": len(data)})
    entry = {"source_id": source_id, "kind": "file_tree", "title": "authored", "url": None, "edition": None,
             "acquired_on": "2026-12-23", "revision": "v1", "terms_evidence": [], "files": entries,
             "permitted_uses": {**ALLOWED, **(permitted or {})}, "attribution": attribution, "owner": "tests",
             "restrictions": [], "status": status}
    path = root / "sources.yaml"
    path.write_text(yaml.safe_dump([entry], allow_unicode=True), encoding="utf-8")
    return path


def match_config():
    from arabic_poetry.data.clusters import MatchConfig
    return MatchConfig.load(REPO / "configs" / "data" / "matching.yaml")
