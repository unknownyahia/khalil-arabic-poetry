"""Write the one-example remedy record (02 §1, D-0035) from the raw wikitext of a Wikisource poem, so the example's
text comes from its source by code and is never typed (P-0001).

    curl -A "<your contact>" -o poem.wiki "https://ar.wikisource.org/w/index.php?title=<page>&action=raw"
    python tools/remedies/make_one_example.py poem.wiki <page title> <fetched on, YYYY-MM-DD> > data/remedies/one-example-v1.yaml

The poem must sit in a {{أبيات|...}} template, one bayt per line, halves separated by a double backslash. The first
two bayts become the example; whitespace inside each half is collapsed to single spaces and the text is NFC.
"""
import hashlib
import re
import sys
import unicodedata
import urllib.parse

import yaml


def first_two_bayts(wikitext: str) -> list[list[str]]:
    block = re.search(r"\{\{أبيات\|(.*?)\}\}", wikitext, flags=re.S)
    if not block:
        raise SystemExit("refused: no {{أبيات|...}} template in the page")
    bayts = []
    for line in (ln for ln in block.group(1).split("\n") if ln.strip()):
        halves = line.split("\\\\")
        if len(halves) != 2:
            raise SystemExit(f"refused: a line without exactly one double backslash: {line!r}")
        bayts.append([unicodedata.normalize("NFC", " ".join(h.split())) for h in halves])
        if len(bayts) == 2:
            return bayts
    raise SystemExit("refused: fewer than two bayts")


def main(path: str, title: str, fetched_on: str) -> None:
    raw = open(path, "rb").read()
    record = {
        "remedy": "one_example",
        "remedy_id": "one-example-v1",
        "example": {"bayts": first_two_bayts(raw.decode("utf-8"))},
        "source": {
            "url": "https://ar.wikisource.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
            "raw": "https://ar.wikisource.org/w/index.php?title=" + urllib.parse.quote(title) + "&action=raw",
            "fetched_on": fetched_on,
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "license": "public domain poem (Ahmed Shawqi, died 1932); transcription under CC BY-SA 4.0 (Wikisource)",
            "decision": "D-0035",
        },
    }
    sys.stdout.write("# Written by tools/remedies/make_one_example.py; never edit by hand (P-0001).\n")
    sys.stdout.write(yaml.safe_dump(record, allow_unicode=True, sort_keys=False, width=200))


if __name__ == "__main__":
    main(*sys.argv[1:4])
