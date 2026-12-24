"""
diagram.py - a small layout model for the Khalīl (Arabic Poetry Research Platform) architecture figures.

One model, two outputs:
  * render_svg()  -> publication SVG with live text (the studio's fonts), explicit arrowheads
  * to_json()     -> structured, tool-neutral description of every element

All coordinates are in typographic points (1 pt = 1/72 in), so a figure that is
454 pt wide prints at exactly 160 mm, the text width of an A4 report page.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from dataclasses import dataclass, field, asdict
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
AR = HERE / "fonts_ar"                # IBM Plex Sans Arabic, Amiri, Aref Ruqaa: static TrueType (SIL OFL 1.1)
LAT = HERE / "fonts_latin"            # IBM Plex Sans: static TrueType (SIL OFL 1.1)
LUCIDE_DIR = HERE / "icons"           # Lucide icons (ISC licence), vendored, and the studio's own star

# The studio's fonts (src/arabic_poetry/studio/static/studio.css): IBM Plex Sans Arabic for the interface, Amiri for
# verse and letters, Aref Ruqaa for the wordmark. The figure's English text is in IBM Plex Sans, the Latin face of the
# same family, since Plex Sans Arabic has no ā, ī, ū, ḍ or ṣ. Every font is vendored, so the build needs no download.
FONTS = {   # key: (CSS family, {weight: file})
    "plex": ("IBM Plex Sans", {400: LAT / "IBMPlexSans-Regular.ttf", 500: LAT / "IBMPlexSans-Medium.ttf",
                               600: LAT / "IBMPlexSans-SemiBold.ttf", 700: LAT / "IBMPlexSans-Bold.ttf"}),
    "plex-arabic": ("IBM Plex Sans Arabic", {400: AR / "IBMPlexSansArabic-Regular.ttf",
                                             500: AR / "IBMPlexSansArabic-Medium.ttf",
                                             600: AR / "IBMPlexSansArabic-SemiBold.ttf",
                                             700: AR / "IBMPlexSansArabic-Bold.ttf"}),
    "amiri": ("Amiri", {400: AR / "Amiri-Regular.ttf"}),
    "aref": ("Aref Ruqaa", {700: AR / "ArefRuqaa-Bold.ttf"}),
}
# A line's family names a stack; each character is drawn by the first font of the stack that has it, as a browser
# falls back (ʿ, which neither Plex has, comes from Amiri).
STACKS = {"sans": ("plex", "plex-arabic", "amiri"), "verse": ("amiri", "plex", "plex-arabic"),
          "wordmark": ("aref", "amiri")}
GENERIC = {"sans": "sans-serif", "verse": "serif", "wordmark": "serif"}
# Half the height of the stack's capitals or letter body, in em: where a line's text centres on its line box.
CAP_HALF = {"sans": 0.349, "verse": 0.30, "wordmark": 0.28}


def css_stack(family: str) -> str:
    return ", ".join(f"'{FONTS[k][0]}'" for k in STACKS[family]) + ", " + GENERIC[family]


FONT_STACK = css_stack("sans")


# --------------------------------------------------------------------------- fonts
def is_arabic(ch: str) -> bool:
    o = ord(ch)
    return 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0x08A0 <= o <= 0x08FF \
        or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def script_runs(text: str):
    """Split text into (is_arabic, run) pieces. Spaces and punctuation stay with the run they sit in."""
    runs = []
    for ch in text:
        a = is_arabic(ch)
        if runs and (runs[-1][0] == a or not ch.strip() or ch in "،؛؟"):
            runs[-1][1] += ch
        else:
            runs.append([a, ch])
    return [(a, s) for a, s in runs]


class Metrics:
    """Advance widths, every run shaped with HarfBuzz in the font that draws it."""

    def __init__(self) -> None:
        self._cmaps: dict = {}
        self._hb: dict = {}
        self.missing: set[str] = set()

    @staticmethod
    def weight_of(key: str, weight: int) -> int:
        """The font's weight nearest to the one asked for (Amiri has one, so ʿ in a bold line is regular)."""
        return min(FONTS[key][1], key=lambda w: (abs(w - weight), w))

    def _cmap(self, key: str, weight: int) -> set:
        if (key, weight) not in self._cmaps:
            self._cmaps[(key, weight)] = set(TTFont(FONTS[key][1][weight]).getBestCmap())
        return self._cmaps[(key, weight)]

    def font_for(self, ch: str, family: str, weight: int, prefer=None):
        """(font key, weight) that draws ch: the run's own font when it has the character (spaces in an Arabic run),
        else the first font of the family's stack that has it."""
        keys = ([prefer] if prefer else []) + [k for k in STACKS[family] if k != prefer]
        for key in keys:
            w = self.weight_of(key, weight)
            if ord(ch) in self._cmap(key, w):
                return key, w
        self.missing.add(ch)
        return None

    def pieces(self, text: str, family: str = "sans", weight: int = 400):
        """[((font key, weight), text)] in logical order, as the browser picks fonts: each letter from the first font
        of the stack that has it, and a space or punctuation mark from the font of the letter before it."""
        out = []
        for _, run in script_runs(text):
            prev = None
            for ch in run:
                common = not ch.isalnum() and not unicodedata.category(ch).startswith(("L", "M", "N"))
                f = self.font_for(ch, family, weight, prefer=prev[0] if (common and prev) else None)
                if not common:
                    prev = f
                if out and out[-1][0] == f:
                    out[-1][1] += ch
                else:
                    out.append([f, ch])
        return [(f, t) for f, t in out]

    def _shape(self, key: str, weight: int, text: str, size: float) -> float:
        import uharfbuzz as hb
        if (key, weight) not in self._hb:
            blob = hb.Blob.from_file_path(str(FONTS[key][1][weight]))
            face = hb.Face(blob)
            self._hb[(key, weight)] = (hb.Font(face), face.upem)
        font, upem = self._hb[(key, weight)]
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {"kern": True, "liga": True})
        return sum(p.x_advance for p in buf.glyph_positions) / upem * size

    def width(self, text: str, size: float, weight: int = 400, tracking: float = 0.0, family: str = "sans") -> float:
        total = 0.0
        for f, piece in self.pieces(text, family, weight):
            if f is None:
                total += 0.6 * size * len(piece)          # no font has it: counted wide, and reported by `missing`
            else:
                total += self._shape(f[0], f[1], piece, size)
        return total + tracking * size * len(text)


class _LazyMetrics:
    """Loads the fonts on first use, so importing this module needs no fonts (the icon check, P-0019)."""

    _metrics = None

    def __getattr__(self, name):
        if _LazyMetrics._metrics is None:
            _LazyMetrics._metrics = Metrics()
        return getattr(_LazyMetrics._metrics, name)


METRICS = _LazyMetrics()


# --------------------------------------------------------------------------- icons
def _lucide(name: str) -> str:
    raw = (LUCIDE_DIR / f"{name}.svg").read_text(encoding="utf-8")
    body = raw[raw.index(">", raw.index("<svg")) + 1: raw.rindex("</svg>")]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = re.sub(r"<metadata\b.*?</metadata>", "", body, flags=re.S)   # content-credential manifests added in transit (P-0006)
    body = re.sub(r"\s+", " ", body).strip()
    return body.replace(" />", "/>")


_ICON_CACHE: dict[str, str] = {}


def icon_body(name: str) -> str:
    if name not in _ICON_CACHE:
        _ICON_CACHE[name] = _lucide(name)
    return _ICON_CACHE[name]


# --------------------------------------------------------------------------- model
@dataclass
class Style:
    size: float
    weight: int = 400
    color: str = "#0F172A"
    tracking: float = 0.0          # em, applied after every character (CSS semantics)
    upper: bool = False
    lh: float | None = None        # line height in pt (default 1.22 x size)
    italic: bool = False
    family: str = "sans"           # sans | verse | wordmark (STACKS)

    @property
    def line_h(self) -> float:
        return self.lh if self.lh else round(self.size * 1.22, 2)


@dataclass
class Line:
    text: str
    style: Style

    @property
    def shown(self) -> str:
        return self.text.upper() if self.style.upper else self.text

    def width(self) -> float:
        s = self.style
        return METRICS.width(self.shown, s.size, s.weight, s.tracking, s.family)


@dataclass
class Icon:
    name: str
    size: float                     # glyph size in pt
    color: str
    badge: str | None = None        # fill of a rounded-square badge behind the glyph
    badge_size: float | None = None
    badge_stroke: str | None = None
    badge_round: bool = False
    filled: bool = False            # drawn as a filled shape (the studio's star), not a Lucide stroke


@dataclass
class El:
    id: str
    kind: str                       # band | card | label | arrow | badge | dot | icon
    x: float = 0
    y: float = 0
    w: float = 0
    h: float = 0
    group: str = ""
    title: str = ""                 # accessible name / tooltip
    # box styling
    fill: str | None = None
    stroke: str | None = None
    sw: float = 0.0
    rx: float = 0.0
    dash: tuple | None = None
    # card content
    icon: Icon | None = None
    lines: list = field(default_factory=list)
    layout: str = "top"             # top | left | none
    halign: str = "center"          # center | left | right
    valign: str = "center"          # center | top
    pad: float = 4.0
    padx: float | None = None
    gap: float = 3.0
    bg_halo: bool = False           # labels: white plate behind text
    # arrows
    pts: list = field(default_factory=list)
    head_end: bool = True
    head_start: bool = False
    # badge
    num: str = ""
    text_color: str = "#FFFFFF"


class Diagram:
    def __init__(self, name: str, width: float, height: float, title: str, desc: str):
        self.name, self.W, self.H, self.title, self.desc = name, width, height, title, desc
        self.els: list[El] = []
        self.warnings: list[str] = []
        self.background = "#FFFFFF"

    # ---- builders -------------------------------------------------------------
    def add(self, el: El) -> El:
        if any(e.id == el.id for e in self.els):
            raise ValueError(f"duplicate id {el.id}")
        self.els.append(el)
        return el

    def band(self, id, x, y, w, h, fill=None, stroke=None, sw=0.6, rx=4, dash=None, group="", title=""):
        return self.add(El(id, "band", x, y, w, h, group=group, title=title, fill=fill,
                           stroke=stroke, sw=sw, rx=rx, dash=dash))

    def card(self, id, x, y, w, h, lines, icon=None, layout="top", fill="#FFFFFF", stroke=None,
             sw=0.6, rx=4, halign="center", valign="center", pad=4.0, padx=None, gap=3.0,
             group="", title="", dash=None):
        el = self.add(El(id, "card", x, y, w, h, group=group, title=title, fill=fill, stroke=stroke,
                         sw=sw, rx=rx, icon=icon, lines=lines, layout=layout, halign=halign,
                         valign=valign, pad=pad, padx=padx, gap=gap, dash=dash))
        self._check_fit(el)
        return el

    def label(self, id, x, y, lines, w=None, halign="left", group="", halo=False, title=""):
        """x,y = top-left of the text block (or top-centre when halign == 'center')."""
        tw = max(l.width() for l in lines)
        th = sum(l.style.line_h for l in lines)
        bw = w if w is not None else tw
        bx = {"left": x, "center": x - bw / 2, "right": x - bw}[halign]
        el = self.add(El(id, "label", bx, y, bw, th, group=group, title=title, lines=lines,
                         halign=halign, layout="none", pad=0, bg_halo=halo))
        if tw > bw + 0.01:
            self.warnings.append(f"{id}: text {tw:.1f} wider than box {bw:.1f}")
        return el

    def arrow(self, id, pts, color, sw=0.8, dash=None, head_end=True, head_start=False, group="", title=""):
        return self.add(El(id, "arrow", group=group, title=title, stroke=color, sw=sw, dash=dash,
                           pts=[tuple(p) for p in pts], head_end=head_end, head_start=head_start))

    def badge(self, id, cx, cy, num, fill, r=4.4, group=""):
        return self.add(El(id, "badge", cx - r, cy - r, 2 * r, 2 * r, group=group, fill=fill, num=str(num),
                           rx=r, title=f"Flow {num}"))

    def dot(self, id, cx, cy, r, fill, group=""):
        return self.add(El(id, "dot", cx - r, cy - r, 2 * r, 2 * r, group=group, fill=fill, rx=r))

    def glyph(self, id, x, y, icon: Icon, group=""):
        s = icon.badge_size or icon.size
        return self.add(El(id, "icon", x, y, s, s, group=group, icon=icon))

    # ---- geometry helpers ------------------------------------------------------
    def _content_box(self, el: El):
        px = el.padx if el.padx is not None else el.pad
        return el.x + px, el.y + el.pad, el.w - 2 * px, el.h - 2 * el.pad

    def _check_fit(self, el: El):
        cx, cy, cw, ch = self._content_box(el)
        tw = max((l.width() for l in el.lines), default=0)
        th = sum(l.style.line_h for l in el.lines)
        isz = (el.icon.badge_size or el.icon.size) if el.icon else 0
        if el.layout == "left" and el.icon:
            cw -= isz + el.gap
        if el.layout == "top" and el.icon:
            ch -= isz + el.gap
        if tw > cw + 0.01:
            self.warnings.append(f"{el.id}: text width {tw:.1f} > {cw:.1f}")
        if th > ch + 0.01:
            self.warnings.append(f"{el.id}: text height {th:.1f} > {ch:.1f}")

    def card_layout(self, el: El):
        """Return (icon_xy or None, text_top, text_x, anchor) for a card."""
        cx, cy, cw, ch = self._content_box(el)
        th = sum(l.style.line_h for l in el.lines)
        isz = (el.icon.badge_size or el.icon.size) if el.icon else 0
        icon_xy = None
        if el.layout == "top" and el.icon:
            block = isz + (el.gap + th if el.lines else 0)
            top = cy + (ch - block) / 2 if el.valign == "center" else cy
            if el.halign == "center":
                icon_xy = (cx + cw / 2 - isz / 2, top)
            else:
                icon_xy = (cx, top)
            ttop = top + isz + el.gap
            tx = cx + cw / 2 if el.halign == "center" else cx
            return icon_xy, ttop, tx, ("middle" if el.halign == "center" else "start")
        if el.layout == "left" and el.icon:
            if el.valign == "center":
                icon_xy = (cx, cy + ch / 2 - isz / 2)
                ttop = cy + (ch - th) / 2
            else:
                icon_xy = (cx, cy)
                ttop = cy
            tx = cx + isz + el.gap
            return icon_xy, ttop, tx, "start"
        ttop = cy + (ch - th) / 2 if el.valign == "center" else cy
        if el.halign == "center":
            return None, ttop, cx + cw / 2, "middle"
        if el.halign == "right":
            return None, ttop, cx + cw, "end"
        return None, ttop, cx, "start"

    # ---- exports ---------------------------------------------------------------
    def to_json(self) -> str:
        def conv(e: El):
            d = asdict(e)
            d["lines"] = [{"text": l.text, **asdict(l.style)} for l in e.lines]
            return {k: v for k, v in d.items() if v not in (None, "", [], 0, 0.0, False) or k in ("x", "y")}
        return json.dumps({"name": self.name, "title": self.title, "description": self.desc,
                           "units": "pt (1/72 in)", "width": self.W, "height": self.H,
                           "elements": [conv(e) for e in self.els]}, indent=1)


# --------------------------------------------------------------------------- SVG
def _f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def _arrow_head(tip, prev, sw):
    """Filled triangular head; returns (polygon points, shortened end point)."""
    (x2, y2), (x1, y1) = tip, prev
    L = 3.2 + 1.4 * sw              # head length
    hw = 1.25 + 0.75 * sw           # half width
    dx, dy = x2 - x1, y2 - y1
    d = (dx * dx + dy * dy) ** 0.5 or 1
    ux, uy = dx / d, dy / d
    bx, by = x2 - ux * L, y2 - uy * L
    px, py = -uy, ux
    poly = [(x2, y2), (bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)]
    inner = (x2 - ux * L * 0.72, y2 - uy * L * 0.72)
    return poly, inner


def _icon_svg(icon: Icon, x: float, y: float) -> str:
    out = []
    s = icon.badge_size or icon.size
    if icon.badge:
        stroke = f' stroke="{icon.badge_stroke}" stroke-width="0.5"' if icon.badge_stroke else ""
        out.append(f'<rect x="{_f(x)}" y="{_f(y)}" width="{_f(s)}" height="{_f(s)}" '
                   f'rx="{_f(s / 2 if icon.badge_round else s * 0.26)}" fill="{icon.badge}"{stroke}/>')
    gx = x + (s - icon.size) / 2
    gy = y + (s - icon.size) / 2
    k = icon.size / 24
    paint = (f'fill="{icon.color}" stroke="none"' if icon.filled else
             f'fill="none" stroke="{icon.color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"')
    out.append(f'<g transform="translate({_f(gx)} {_f(gy)}) scale({k:.4f})" {paint}>{icon_body(icon.name)}</g>')
    return "".join(out)


def _text_svg(lines, top, x, anchor) -> str:
    out = []
    y = top
    for ln in lines:
        s = ln.style
        base = y + s.line_h / 2 + CAP_HALF[s.family] * s.size
        attrs = [f'x="{_f(x)}"', f'y="{_f(base)}"', f'font-size="{_f(s.size)}"',
                 f'font-weight="{s.weight}"', f'fill="{s.color}"']
        if s.family != "sans":
            attrs.append(f'font-family="{css_stack(s.family)}"')
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if s.tracking:
            attrs.append(f'letter-spacing="{_f(s.tracking * s.size)}"')
        if s.italic:
            attrs.append('font-style="italic"')
        out.append(f'<text {" ".join(attrs)}>{_esc(ln.shown)}</text>')
        y += s.line_h
    return "".join(out)


def render_svg(d: Diagram, font_css: str = "", background: str | None = None) -> str:
    rank = {"band": 0, "arrow": 1, "card": 2, "dot": 3, "icon": 3, "badge": 4, "label": 5}
    W, H = d.W, d.H
    mm = 25.4 / 72
    head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * mm:.2f}mm" height="{H * mm:.2f}mm" '
            f'viewBox="0 0 {_f(W)} {_f(H)}" font-family="{FONT_STACK}" role="img" '
            f'aria-labelledby="t-{d.name} d-{d.name}">',
            f'<title id="t-{d.name}">{_esc(d.title)}</title>',
            f'<desc id="d-{d.name}">{_esc(d.desc)}</desc>']
    if font_css:
        head.append(f"<defs><style>{font_css}</style></defs>")
    head.append(f'<rect id="background" width="{_f(W)}" height="{_f(H)}" fill="{background or d.background}"/>')
    # paint order across groups: all bands first, then arrows, then the rest
    body = []
    layered: list[tuple[int, str, str]] = []
    for e in d.els:
        layered.append((rank[e.kind], e.group or "misc", _el_svg(d, e)))
    by_layer: dict[int, dict[str, list[str]]] = {}
    for r, g, s in layered:
        by_layer.setdefault(r, {}).setdefault(g, []).append(s)
    names = {0: "boundaries", 1: "connectors", 2: "components", 3: "markers", 4: "flow-numbers", 5: "annotations"}
    for r in sorted(by_layer):
        body.append(f'<g id="{names[r]}">')
        for g, items in by_layer[r].items():
            body.append(f'<g id="{names[r]}-{g}">' + "".join(items) + "</g>")
        body.append("</g>")
    return "\n".join(head + body + ["</svg>"])


def _el_svg(d: Diagram, e: El) -> str:
    t = f"<title>{_esc(e.title)}</title>" if e.title else ""
    if e.kind == "band" or (e.kind == "card"):
        dash = f' stroke-dasharray="{" ".join(_f(v) for v in e.dash)}"' if e.dash else ""
        stroke = f' stroke="{e.stroke}" stroke-width="{_f(e.sw)}"' if e.stroke else ""
        fill = e.fill or "none"
        inset = e.sw / 2 if e.stroke else 0
        rect = (f'<rect x="{_f(e.x + inset)}" y="{_f(e.y + inset)}" width="{_f(e.w - 2 * inset)}" '
                f'height="{_f(e.h - 2 * inset)}" rx="{_f(e.rx)}" fill="{fill}"{stroke}{dash}/>')
        if e.kind == "band":
            return f'<g id="{e.id}">{t}{rect}</g>'
        icon_xy, ttop, tx, anchor = d.card_layout(e)
        parts = [rect]
        if e.icon and icon_xy:
            parts.append(_icon_svg(e.icon, *icon_xy))
        parts.append(_text_svg(e.lines, ttop, tx, anchor))
        return f'<g id="{e.id}">{t}{"".join(parts)}</g>'
    if e.kind == "label":
        x = {"left": e.x, "center": e.x + e.w / 2, "right": e.x + e.w}[e.halign]
        anchor = {"left": "start", "center": "middle", "right": "end"}[e.halign]
        halo = ""
        if e.bg_halo:
            halo = (f'<rect x="{_f(e.x - 1.5)}" y="{_f(e.y - 0.5)}" width="{_f(e.w + 3)}" '
                    f'height="{_f(e.h + 1)}" rx="1.5" fill="#FFFFFF"/>')
        return f'<g id="{e.id}">{t}{halo}{_text_svg(e.lines, e.y, x, anchor)}</g>'
    if e.kind == "arrow":
        pts = list(e.pts)
        heads = []
        if e.head_end:
            poly, inner = _arrow_head(pts[-1], pts[-2], e.sw)
            heads.append(poly)
            pts[-1] = inner
        if e.head_start:
            poly, inner = _arrow_head(pts[0], pts[1], e.sw)
            heads.append(poly)
            pts[0] = inner
        dash = f' stroke-dasharray="{" ".join(_f(v) for v in e.dash)}"' if e.dash else ""
        path = "M" + " L".join(f"{_f(x)} {_f(y)}" for x, y in pts)
        out = [f'<path d="{path}" fill="none" stroke="{e.stroke}" stroke-width="{_f(e.sw)}" '
               f'stroke-linejoin="round"{dash}/>']
        for poly in heads:
            out.append(f'<path d="M{_f(poly[0][0])} {_f(poly[0][1])} L{_f(poly[1][0])} {_f(poly[1][1])} '
                       f'L{_f(poly[2][0])} {_f(poly[2][1])} Z" fill="{e.stroke}"/>')
        return f'<g id="{e.id}">{t}{"".join(out)}</g>'
    if e.kind == "badge":
        r = e.w / 2
        cx, cy = e.x + r, e.y + r
        fs = 5.9
        return (f'<g id="{e.id}">{t}<circle cx="{_f(cx)}" cy="{_f(cy)}" r="{_f(r)}" fill="{e.fill}"/>'
                f'<text x="{_f(cx)}" y="{_f(cy + CAP_HALF["sans"] * fs * 0.98)}" font-size="{fs}" font-weight="700" '
                f'fill="{e.text_color}" text-anchor="middle">{_esc(e.num)}</text></g>')
    if e.kind == "dot":
        r = e.w / 2
        return f'<circle id="{e.id}" cx="{_f(e.x + r)}" cy="{_f(e.y + r)}" r="{_f(r)}" fill="{e.fill}"/>'
    if e.kind == "icon":
        return f'<g id="{e.id}">{_icon_svg(e.icon, e.x, e.y)}</g>'
    raise ValueError(e.kind)
