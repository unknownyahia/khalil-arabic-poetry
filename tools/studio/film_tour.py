"""The GIF at the top of the README: a tour of the studio, filmed from its own page (D-0058, D-0060).

    python tools/studio/film_tour.py [out.gif] [--stills=<folder>]

It starts the studio with several poets to choose from. Nobody is asked: each poet's models are the ones the project knows by name, in place of its
service's list, and its answer is the committed one. It goes through the page in Chrome as a
person would, and keeps what it sees, frame by frame, with the time each is held. Only the caption under the page, the pointer and the title,
numbers and closing cards are drawn here; the English of the verse and every number come from the files the page and the reports use. The minutes a
model takes to write are cut, and the caption says so.

It needs playwright with Chrome (CHROME_PATH, else Playwright's own), Pillow and numpy. gifsicle, on the PATH or at GIFSICLE, makes the file about a third smaller.
--stills keeps one picture of each scene, to look at before the film is shown to anyone.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

import numpy as np  # noqa: E402
import yaml  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from arabic_poetry.generation import doors, models, poet  # noqa: E402
from arabic_poetry.studio import app  # noqa: E402
from arabic_poetry.verification import readings  # noqa: E402

MEASURED = REPO / "docs" / "measurements"
FONTS = REPO / "docs" / "architecture" / "source"
W, PAGE, BAND = 1000, 528, 92                                             # the film's width, the page's part of it and the caption's
CLAUDE, SMALL = "claude", "ollama"
SHOWN = (CLAUDE, "gpt", "gemini", SMALL)                                  # the poets the studio is started with
REQUEST = "01.1"                                                          # of the committed run of D-0051; its English is on the public page
SCENES = 8


def load(name: str):
    return json.loads((MEASURED / name).read_text(encoding="utf-8"))


# --- the studio, with the committed answers ------------------------------------------------------------------------------------------
class Kept(poet.Poet):
    """A poet whose answer is the one it gave before, with what it took then, once the film lets it through."""

    def __init__(self, named, has: list, session: poet.Session, poems: list, tokens: tuple, seconds: float):
        super().__init__(named.id, named.name, has, lambda m: self, session, models.first(named.service, has))
        self.poems, self.tokens, self.seconds, self.through = poems, tokens, seconds, threading.Event()

    def ask(self, model: str, *asked) -> doors.Reply:
        assert self.through.wait(30)
        text = json.dumps({"poems": [{"image": p["image"], "likelihood": 0.05, "bayts": [{"sadr": s, "ajuz": a} for s, a in p["lines"]]}
                                     for p in self.poems]}, ensure_ascii=False)
        return doors.Reply(text, "end", "stop", *self.tokens, model)

    def write(self, m, **request) -> dict:
        return {**super().write(m, **request), "seconds": self.seconds}


def start() -> tuple:
    """(the studio's address, its poets, the request, the small model's answer)."""
    cfg = models.load(REPO / models.CONFIG)
    profile, every = (yaml.safe_load((REPO / "configs" / "verification" / f).read_text(encoding="utf-8")) for f in ("personal-two-meter.yaml", "any-meter.yaml"))
    row, tried = next(r for r in load("2026-12-24-claude-alone-3.json")["rows"] if r["id"] == REQUEST), load("2026-12-24-any-model-qwen3-4b.json")
    small = next(r for r in tried["rows"] if r["request"]["meter_id"] == row["request"]["meter_id"])
    said = next(r for r in map(json.loads, (MEASURED / "2026-12-24-claude-alone-3-responses.jsonl").read_text(encoding="utf-8").splitlines()) if r["id"] == REQUEST)
    answers = {CLAUDE: (row["poems"], (said["usage"]["input_tokens"], said["usage"]["output_tokens"]), said["seconds"]),
               SMALL: (small["poems"], small["tokens"], small["seconds"])}
    session, writers = poet.Session(cfg["session"]), {}
    for named in (models.find(name, cfg) for name in SHOWN):
        has = [models.model(tried["model"]["name"], named.service, cfg)] if named.id == SMALL else models.known(named.service, cfg)
        writers[named.id] = Kept(named, has, session, *answers.get(named.id, ([], (0, 0), 0.0)))
    studio = app.Studio(None, profile, None, readings.MarksOnly(), poets=writers.values(), any_cfg=every)
    server = app.serve(studio, port=0, preload=False)
    server.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/", writers, row["request"], small


def numbers() -> list:
    """The three numbers of the last card but one, each counted in its report."""
    trials = [r for name in ("alone-3", "variety-3", "meters-1") for r in load(f"2026-12-24-claude-{name}.json")["rows"]]
    poems = [p for r in trials for p in r["poems"]]
    seen = load("2026-12-24-all-meters-2.json")["never seen"]["after"]["all"]
    scanned = load("2026-12-24-claude-pyarud.json")["reports"].values()
    return [(sum(p["passes"] for p in poems), len(poems), "poems by Claude Opus 5.6 keep their meter and rhyme in every bayt, in all sixteen meters"),
            (seen["named right"], seen["bayts"], "bayts by real poets, which it had never seen, are given the meter their page names"),
            (sum(r["bayts accepted"] for r in scanned), sum(r["bayts"] for r in scanned),
             "of those poems' bayts are accepted by a second scanner, pyarud, written by other people")]


# --- the film ------------------------------------------------------------------------------------------------------------------------
def font(family: str, file: str, weight: int) -> str:
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/ttf;base64,{data})}}"


CARD = "".join((font("Plex", "fonts_latin/IBMPlexSans-Regular.ttf", 400), font("Plex", "fonts_latin/IBMPlexSans-SemiBold.ttf", 600),
                font("Ruqaa", "fonts_ar/ArefRuqaa-Bold.ttf", 700))) + """
*{box-sizing:border-box;margin:0}body{font-family:Plex,sans-serif;color:#16202A;background:#FAFAF8;overflow:hidden}
.band{width:1000px;height:92px;background:#0A4549;color:#fff;display:grid;grid-template-columns:1fr auto;align-items:center;gap:24px;padding:0 34px}
.band b{display:block;font-weight:600;font-size:24px;line-height:30px}.band span{display:block;font-size:16px;line-height:22px;color:#CFE3E4;margin-top:3px}
.dots{display:flex;gap:6px}.dots i{width:20px;height:5px;border-radius:3px;background:#2E7D81}.dots i.on{background:#D98E1F}
.full{width:1000px;height:620px;display:grid;place-content:center;justify-items:center;text-align:center;gap:14px;padding:0 60px}
.mark{font-family:Ruqaa;font-size:150px;line-height:1.25;color:#0E5E63}.full h1{font-weight:600;font-size:34px}.full p{font-size:20px;line-height:30px;color:#3C4650;max-width:760px}
.nums{width:1000px;height:620px;padding:52px 70px;display:grid;align-content:center;gap:30px}.nums h1{font-weight:600;font-size:26px;color:#0E5E63}
.nums div{display:grid;grid-template-columns:330px 1fr;gap:34px;align-items:center;border-top:1px solid #E3E1DA;padding-top:24px}
.nums b{font-weight:600;font-size:40px;color:#0E5E63}.nums b small{font-weight:400;font-size:22px;color:#5B6670}.nums p{font-size:19px;line-height:27px;color:#3C4650}
code{font-size:19px;background:#0A4549;color:#fff;border-radius:10px;padding:14px 22px;margin-top:8px}
"""


class Film:
    def __init__(self, browser, url: str, stills: Path | None):
        self.frames, self.stills, self.at, self.url = [], stills, [W * 0.5, PAGE * 0.75], url
        self.cards = browser.new_page(viewport={"width": W, "height": PAGE + BAND})
        self.page = browser.new_page(viewport={"width": W, "height": PAGE})
        self.metrics = self.page.context.new_cdp_session(self.page)
        self.band, self.scene = None, 0

    # -- what is on the film
    def add(self, image: Image.Image, ms: int) -> None:
        """One frame, held for ms; the same picture again only makes the last one longer."""
        if self.frames and self.frames[-1][0].tobytes() == image.tobytes():
            self.frames[-1][1] += ms
        else:
            self.frames.append([image, ms])

    def card(self, html: str, ms: int, size=(W, PAGE + BAND)) -> Image.Image:
        self.cards.set_viewport_size({"width": size[0], "height": size[1]})
        self.cards.set_content(f"<style>{CARD}</style>{html}")
        self.cards.evaluate("document.fonts.ready")
        image = Image.open(io.BytesIO(self.cards.screenshot())).convert("RGB")
        if ms:
            self.cut(image, ms)
        return image

    def cut(self, image: Image.Image, ms: int) -> None:
        """To another picture, through two that are half of each."""
        if self.frames:
            last = self.frames[-1][0]
            self.frames += [[Image.blend(last, image, share), 40] for share in (0.25, 0.5, 0.75)]
        self.frames.append([image, ms])

    def caption(self, title: str, line: str, new_scene: bool = True) -> None:
        self.scene += new_scene
        dots = "".join(f'<i class="{"on" if i < self.scene else ""}"></i>' for i in range(SCENES))
        self.band = self.card(f'<div class="band"><div><b>{title}</b><span>{line}</span></div><div class="dots">{dots}</div></div>', 0, (W, BAND))

    # -- the page
    def view(self, css_width: int, top: str | None = None, shift: int = 0) -> None:
        """The page laid out css_width wide and drawn at the film's width, scrolled to an element."""
        ratio = W / css_width
        self.ratio = ratio
        self.metrics.send("Emulation.setDeviceMetricsOverride", {"width": css_width, "height": round(PAGE / ratio), "deviceScaleFactor": ratio, "mobile": False})
        self.page.wait_for_timeout(120)
        if top:
            self.page.evaluate("([s, d]) => window.scrollTo(0, document.querySelector(s).getBoundingClientRect().top + window.scrollY - d)", [top, shift])
            self.page.wait_for_timeout(60)

    def look(self, pointer: bool = True, ring: bool = False) -> Image.Image:
        """The page and the caption as they are now, with the browser's own pointer where the film draws it."""
        self.page.mouse.move(self.at[0] / self.ratio, self.at[1] / self.ratio)
        shot = Image.open(io.BytesIO(base64.b64decode(self.metrics.send("Page.captureScreenshot", {"format": "png"})["data"]))).convert("RGB")
        self.bare = shot if shot.size == (W, PAGE) else shot.resize((W, PAGE), Image.LANCZOS)
        return self.draw(pointer, ring)

    def draw(self, pointer: bool = True, ring: bool = False) -> Image.Image:
        image = Image.new("RGB", (W, PAGE + BAND))
        image.paste(self.bare, (0, 0))
        image.paste(self.band, (0, PAGE))
        if pointer:
            point(image, self.at, ring)
        return image

    def hold(self, ms: int, pointer: bool = True) -> None:
        self.add(self.look(pointer), ms)

    def enter(self, ms: int, name: str, pointer: bool = True) -> None:
        """A new view, cut to and held."""
        self.cut(self.look(pointer), ms)
        self.still(name)

    def still(self, name: str) -> None:
        if self.stills:
            self.frames[-1][0].save(self.stills / f"{self.scene:02d}-{name}.png")

    def go(self, target, steps: int = 9) -> None:
        """The pointer to the middle of an element, easing in and out."""
        box = target.bounding_box()
        end = [(box["x"] + box["width"] / 2) * self.ratio, (box["y"] + box["height"] / 2) * self.ratio]
        begin = list(self.at)
        for i in range(1, steps + 1):
            t = i / steps
            t = t * t * (3 - 2 * t)
            self.at = [begin[0] + (end[0] - begin[0]) * t, begin[1] + (end[1] - begin[1]) * t]
            self.add(self.draw(), 40)

    def glide(self, boxes: list, under: int, ms: int) -> None:
        """The pointer along a row of elements, just under them, from the first to the last."""
        for target in boxes:
            box, begin = target.bounding_box(), list(self.at)
            end = [(box["x"] + box["width"] / 2) * self.ratio, (box["y"] + box["height"] + under) * self.ratio]
            for t in (0.5, 0.85, 1.0):
                self.at = [begin[0] + (end[0] - begin[0]) * t, begin[1] + (end[1] - begin[1]) * t]
                self.add(self.draw(), 40)
            self.add(self.draw(), ms)

    def click(self, target, after: int = 350) -> None:
        self.go(target)
        self.add(self.draw(ring=True), 110)
        target.click()
        self.page.evaluate("document.activeElement && document.activeElement.blur()")
        self.page.wait_for_timeout(80)
        self.hold(after)

    def type(self, target, text: str, each: int = 2) -> None:
        self.go(target)
        self.add(self.draw(ring=True), 110)
        target.click()
        for i in range(0, len(text) + each, each):
            target.fill(text[:i])
            self.hold(75)

    def scroll(self, by: int, steps: int = 9) -> None:
        start = self.page.evaluate("window.scrollY")
        for i in range(1, steps + 1):
            t = i / steps
            self.page.evaluate("y => window.scrollTo(0, y)", start + by * t * t * (3 - 2 * t))
            self.hold(40)

    def save(self, out: Path) -> None:
        """One palette for the whole film, so that what does not move costs nothing."""
        colours = palette([packed(f[0]) for f in self.frames[::max(1, len(self.frames) // 40)]])
        table, frames = rgb(np.array(colours, dtype=np.uint32)), []
        for image, _ in self.frames:
            pixels = packed(image)
            seen, where = np.unique(pixels, return_inverse=True)
            frame = Image.fromarray(nearest(seen, table).astype(np.uint8)[where].reshape(pixels.shape), "P")
            frame.putpalette([int(v) for row in table for v in row])
            frames.append(frame)
        out.parent.mkdir(parents=True, exist_ok=True)
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=[f[1] for f in self.frames], loop=0, optimize=False, disposal=1)
        tool = os.environ.get("GIFSICLE") or shutil.which("gifsicle")
        if tool:
            subprocess.run([tool, "-O3", "--careful", "--batch", str(out)], check=True, timeout=600)
        print(f"{out}: {len(frames)} frames, {sum(f[1] for f in self.frames) / 1000:.1f} s, {out.stat().st_size / 1e6:.1f} MB")


def packed(image: Image.Image) -> np.ndarray:
    """Each pixel's colour as one number."""
    return np.asarray(image, dtype=np.uint32) @ np.array([65536, 256, 1], dtype=np.uint32)


def rgb(colours) -> np.ndarray:
    return np.stack([colours >> 16, colours >> 8 & 255, colours & 255], axis=-1).astype(np.int32)


def nearest(colours, table: np.ndarray) -> np.ndarray:
    """The index of the nearest colour of the table to each one, by a distance that weighs green most, as eyes do."""
    away = (rgb(colours)[:, None, :] - table[None, :, :]) ** 2 @ np.array([3, 6, 1])
    return away.argmin(axis=1)


def palette(pixels: list) -> list:
    """256 colours: the studio's own tokens and the most common ones exactly, then the middles of what is left, by k-means in which a
    colour counts for the square root of its area, so that small words in another colour keep it."""
    seen, count = np.unique(np.concatenate([p.ravel() for p in pixels]), return_counts=True)
    tokens = [int(h, 16) for h in re.findall(r"#([0-9A-Fa-f]{6})\b", (REPO / "src/arabic_poetry/studio/static/studio.css").read_text(encoding="utf-8"))]
    present = set(seen.tolist())
    exact = list(dict.fromkeys([t for t in tokens if t in present] + seen[np.argsort(-count)][:70].tolist()))[:120]
    common = np.argsort(-count)[:24000]
    points, weight = rgb(seen[common]).astype(float), np.sqrt(count[common])
    start = np.unique(points[np.argsort(-weight)][len(exact)::40], axis=0)
    middles = np.concatenate([rgb(np.array(exact, dtype=np.uint32)), start[np.linspace(0, len(start) - 1, 256 - len(exact)).astype(int)]]).astype(float)
    for _ in range(12):
        near = ((points[:, None, :] - middles[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        total = np.bincount(near, weight, 256)
        for channel in range(3):
            moved = np.bincount(near, weight * points[:, channel], 256) / np.maximum(total, 1e-9)
            middles[len(exact):, channel] = np.where(total > 0, moved, middles[:, channel])[len(exact):]      # the exact ones stay
    return [int(r) << 16 | int(g) << 8 | int(b) for r, g, b in middles.round()]


def point(image: Image.Image, at: list, ring: bool) -> None:
    """The pointer, and a ring where it presses, drawn at four times their size so that their edges are smooth."""
    size, k = 44, 4
    patch = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    if ring:
        d.ellipse([4 * k, 4 * k, 40 * k, 40 * k], outline=(217, 142, 31, 255), width=3 * k)
    arrow = [(22, 22), (22, 40), (26.4, 36), (29.6, 42.6), (32.6, 41.2), (29.6, 34.8), (35.4, 34.4)]
    d.polygon([(x * k, y * k) for x, y in arrow], fill=(22, 32, 42, 255), outline=(255, 255, 255, 255), width=k + 2)
    patch = patch.resize((size, size), Image.LANCZOS)
    image.paste(patch, (round(at[0]) - 22, round(at[1]) - 22), patch)


def tour(film: Film, writers: dict, request: dict, small: dict) -> None:
    p = film.page
    english = next(s for s in json.loads((REPO / "docs/showcase/poems.json").read_text(encoding="utf-8")) if s["id"] == REQUEST)
    known = next(m for m in json.loads((REPO / "docs/showcase/meters.json").read_text(encoding="utf-8")) if m["id"] == "basit")["lines"][0]
    first = english["poems"][0]

    film.card('<div class="full"><div class="mark">خليل</div><h1>Classical Arabic verse, written by any model</h1>'
              '<p>and weighed, bayt by bayt, by the rules of its meter</p></div>', 2600)

    # 1. the poet
    p.goto(film.url)
    p.locator("#modes").wait_for()
    p.wait_for_timeout(900)
    names = p.locator("#writers button")
    film.view(660, "#request", 14)
    film.caption("Choose the poet", "Claude, GPT, Gemini, any model on OpenRouter, or a free one on your own computer")
    film.enter(1700, "poet")
    for i, wait in ((1, 750), (2, 750), (3, 1100), (0, 700)):
        film.click(names.nth(i), wait)
    film.caption("… and any of its models", "The list is its company's own, as it is that day: the new ones, and the old ones it still has", False)
    film.go(p.locator("#model"))
    has = [o.get_attribute("value") for o in p.locator("#model option").all()]
    for model in (*has[1:], has[0]):
        p.locator("#model").select_option(model)
        p.evaluate("document.activeElement.blur()")
        film.hold(620 if model != has[0] else 1300)
    film.still("model")

    # 2. the request
    film.caption("Ask in your own words", f"A subject («{english['en'].lower()}»), one of the sixteen meters, a rhyme letter, a length")
    film.view(660, "#subject", 74)
    film.enter(700, "request")
    film.type(p.locator("#subject"), request["subject"])
    film.hold(500)
    film.view(660, "#meter-field", 20)
    film.enter(500, "meter")
    film.go(p.locator("#meter"))
    for meter in ("kamil", "basit", "khafif", "mutaqarib", request["meter_id"]):
        p.locator("#meter").select_option(meter)
        p.evaluate("document.activeElement.blur()")
        film.hold(520)
    film.click(p.locator("#letters button", has_text=request["rawi"]), 500)
    while p.locator("#count").inner_text() != "٢":
        p.locator("#less").click()
    film.click(p.locator("#write"), 0)

    # 3. five poems
    film.caption("One request, five poems", f"Claude Opus 5.6 took {int(writers[CLAUDE].seconds + 0.5)} seconds over this answer; the wait is cut here")
    film.view(1240, "body")
    film.at = [W * 0.33, PAGE * 0.8]
    film.enter(1100, "wait")
    p.wait_for_timeout(500)
    film.hold(1000)
    writers[CLAUDE].through.set()
    p.locator("#five:not([hidden])").wait_for()
    p.wait_for_timeout(150)
    film.enter(2200, "page")
    film.caption("One request, five poems", "Unlike one another, each on an image of its own, with every vowel marked", False)
    film.view(980, "#five", 16)
    film.enter(3400, "five")

    # 4. each bayt
    line = first["bayts"][0]["en"].rstrip(",")
    film.caption(f"«{first['en']}»", f"{line} …")
    film.click(p.locator("#ideas button").first, 200)
    film.view(980, ".poemcard", 16)
    film.enter(3800, "poem")
    film.caption("Every bayt is weighed, foot by foot", "As it is heard, against the rules of its meter. No model is asked whether it scans")
    film.view(980, "#mizan", 16)
    film.at = [W * 0.94, PAGE * 0.74]
    film.enter(900, "feet")
    film.glide([p.locator("#feet-sadr .foot, #feet-ajuz .foot").nth(i) for i in range(8)], 6, 260)
    film.hold(900)

    # 5. the same judge for a small model
    whole = sum(x["passes"] for x in small["poems"])
    kept = sum(x["meter"].count("pass") for x in small["poems"])
    film.caption("The same judge for every poet", "Qwen3 4B, small and free: " + (
        "not one of its bayts keeps the meter, and the studio says so" if not kept else f"{whole} of its {len(small['poems'])} poems pass whole"))
    writers[SMALL].through.set()
    p.evaluate("window.scrollTo(0, 0)")
    names.nth(3).click()
    p.locator("#write").click()
    p.locator("#ideas .chip.fail").first.wait_for()
    p.wait_for_timeout(200)
    film.view(980, "#five", 16)
    film.enter(3600, "small")

    # 6. a word is changed
    p.locator("#history button").nth(1).click()
    p.locator("#edit").click()
    film.view(760, "#verse", 30)
    film.at = [W * 0.3, PAGE * 0.5]
    film.caption("Change one word", "«needle» becomes «thread» …")
    box = p.locator("#verse")
    text = box.input_value()
    old, new = "إِبْرَةٌ", "خَيْطٌ"
    assert text.count(old) == 1
    start, end = text.split(old)
    choose = "([e, a, b]) => { e.focus(); e.setSelectionRange(a, b); }"
    p.evaluate(choose, [box.element_handle(), len(text), len(text)])
    film.enter(1000, "edit")
    p.evaluate(choose, [box.element_handle(), len(start), len(start) + len(old)])
    film.hold(1100)
    for n in range(2, len(new) + 1, 2):
        box.fill(start + new[:n] + end)
        p.evaluate(choose, [box.element_handle(), len(start) + n, len(start) + n])
        film.hold(190)
    film.hold(700)
    film.scroll(120)
    film.click(p.locator("#weigh-go"), 0)
    p.locator("#bayts mark.break").first.wait_for()
    film.caption("… and it names the word that breaks", "The rest of the bayt still fits al-ṭawīl. The page underlines the word and says why", False)
    film.at = [W * 0.62, PAGE * 0.8]
    film.view(980, ".poemcard", 16)
    film.enter(3200, "break")
    film.scroll(p.evaluate("document.querySelector('#explain').getBoundingClientRect().bottom + 40 - window.innerHeight"))
    film.hold(2400)

    # 7. any verse
    film.caption("Weigh any verse", "Paste a line, and it tries all sixteen meters and names the one it is in")
    film.view(760, "#verse", 30)
    film.enter(700, "paste")
    film.click(p.locator("#verses button").first, 1100)
    p.locator("#poem-title", has_text="البسيط").wait_for()
    film.caption(f"«{known['en'].split(';')[0]}» …", f"{known['by'].replace(', d.', ', died')}. The meter is al-basīṭ, «the outspread»", False)
    film.at = [W * 0.62, PAGE * 0.8]
    film.view(980, ".poemcard", 16)
    film.enter(2300, "named")
    film.scroll(p.evaluate("document.querySelector('#mizan').getBoundingClientRect().top - 16"))
    film.hold(2600)

    # 8. what is known
    rows = "".join(f"<div><b>{a:,} <small>of {b:,}</small></b><p>{what}</p></div>" for a, b, what in numbers())
    film.card(f'<div class="nums"><h1>Measured, 24 December 2026</h1>{rows}</div>', 6500)
    film.still("numbers")
    film.card('<div class="full"><div class="mark" style="font-size:96px">خليل</div><h1>Try it now, without a key</h1>'
              '<code>python -m arabic_poetry.studio --demo --open</code><p style="font-size:17px">or with the model of your choice: --model</p></div>', 4200)
    film.still("end")


def main(argv: list) -> int:
    from playwright.sync_api import sync_playwright
    out = Path(next((a for a in argv if not a.startswith("--")), REPO / "docs" / "images" / "studio-tour.gif"))
    stills = next((Path(a.split("=", 1)[1]) for a in argv if a.startswith("--stills=")), None)
    if stills:
        stills.mkdir(parents=True, exist_ok=True)
    url, writers, request, small = start()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        film = Film(browser, url, stills)
        tour(film, writers, request, small)
        browser.close()
    film.save(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
