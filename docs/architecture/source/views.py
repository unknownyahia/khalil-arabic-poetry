"""
views.py - content and layout of the Khalīl (Arabic Poetry Research Platform) architecture figure.

Edit labels here. Every coordinate is in points; the figure is 700 pt (247 mm) wide,
so it fits an A4 landscape page at 100 %.

The figure shows the system that runs today (D-0046), in the studio's own look (D-0047): the colours, fonts and
shapes of src/arabic_poetry/studio/static/studio.css. The formal study's figure, drawn from the same source until
24 December 2026, is in Git history (docs/architecture/README.md says where).
"""
from diagram import Diagram, Icon, Line, Style, METRICS

# ----------------------------------------------------------------------------- the studio's tokens (studio.css)
S = dict(
    ground="#FAFAF8", surface="#FFFFFF", stone="#F2F1EC", ink="#16202A", ink2="#3C4650", muted="#5B6670",
    line="#E3E1DA", field="#D6D3CA", rule="#EEECE6", reading="#F7F6F2", score="#F4F1EA",
    teal="#0E5E63", teal_dark="#0A4549", teal_tint="#EEF5F5", saffron="#D98E1F", saffron_tint="#FFF6E6",
    fail="#9A3D0D", fail_tint="#FBEDE4", unc="#4A5560", unc_tint="#EEF0F2",
)
# derived for the figure only: arrows inside the package, the paler text on the teal card, skeleton verse
FLOW = "#2E7D81"
ON_TEAL = "#D2E6E7"
SKELETON = "#E4E1D9"
SAFFRON_TEXT = "#9C6410"

# ----------------------------------------------------------------------------- type scale
NAME = 7.4      # component names
DESC = 6.4      # descriptions, arrow labels
HEAD = 7.0      # section headings, as the studio's labels: semibold, sentence case


def name(t, size=NAME, color=S["ink"], weight=600, family="sans"):
    return Line(t, Style(size, weight, color, lh=round(size * 1.2, 2), family=family))


def desc(t, size=DESC, color=S["muted"], weight=400, family="sans"):
    return Line(t, Style(size, weight, color, lh=round(size * 1.24, 2), family=family))


def verse(t, size=7.6, color=S["teal"], weight=400):
    return Line(t, Style(size, weight, color, lh=round(size * 1.25, 2), family="verse"))


def flowtxt(t, color=S["ink2"], size=DESC, weight=500):
    return Line(t, Style(size, weight, color, lh=round(size * 1.24, 2)))


def tile(name_, color=S["teal"], fill=S["teal_tint"], size=14.0, glyph=9.0, round_=False):
    """An icon on a tinted tile, as the studio's teal-tint feet and avatars."""
    return Icon(name_, glyph, color, badge=fill, badge_size=size, badge_round=round_)


# ----------------------------------------------------------------------------- helpers
class Kit:
    """Recurring compositions: headings, pills, chips and numbered flow labels."""

    def __init__(self, d: Diagram):
        self.d = d

    def heading(self, id, x, y, text, group="", color=S["ink2"], size=HEAD, halign="left"):
        return self.d.label(id, x, y, [name(text, size=size, color=color)], halign=halign, group=group)

    def pill(self, id, x, y, text, color, fill, h=10.4, padx=5.2, size=6.3, weight=500, group="", title="",
             icon=None, align="left", stroke=None):
        """The studio's rounded pill (status, scores, verdict chips). (x, y) = top-left, or top-right with
        align='right'. Returns its width."""
        ln = Line(text, Style(size, weight, color, lh=round(size * 1.2, 2)))
        isz = icon.size if icon else 0
        w = ln.width() + 2 * padx + (isz + 2.0 if icon else 0)
        x0 = x - w if align == "right" else x
        self.d.card(id, x0, y, w, h, [ln], icon=icon, layout="left" if icon else "top", fill=fill,
                    stroke=stroke, sw=0.6, rx=h / 2, pad=0, padx=padx, gap=2.0, group=group, title=title)
        return w

    def flow_label(self, id, num, color, x, y, lines, align="left", group="", r=4.2):
        """Numbered badge + text block. (x, y) = top-left (align left), top-centre (center),
        or top-right (right) of the whole composition."""
        bd = 2 * r
        gap = 2.4
        tw = max(l.width() for l in lines)
        total = bd + gap + tw
        left = {"left": x, "center": x - total / 2, "right": x - total}[align]
        first_h = lines[0].style.line_h
        self.d.badge(f"{id}-n", left + r, y + first_h / 2, num, color, r=r, group=group)
        self.d.label(id, left + bd + gap, y, lines, group=group)
        return left, total


def draw_header(d: Diagram, title: str, subtitle: str, pills, W: float) -> float:
    """The studio's top bar: white, a hairline under it, the Aref Ruqaa wordmark, and status pills on the far side."""
    g = "header"
    k = Kit(d)
    hb = 40.0
    d.band("top-bar", 0, 0, W, hb, fill=S["surface"], rx=0, group=g)
    d.band("top-bar-rule", 0, hb, W, 0.7, fill=S["line"], rx=0, group=g, title="The studio's top bar")
    mark = Line("خليل", Style(26.0, 700, S["teal"], lh=29.0, family="wordmark"))
    d.label("wordmark", 14, 5.0, [mark], group=g, title="Khalīl's wordmark, as the studio draws it")
    tx = 14 + mark.width() + 11
    d.label("title", tx, 7.4, [name(title, size=11.5, color=S["ink"])], group=g)
    d.label("subtitle", tx, 22.6, [desc(subtitle, size=7.0, color=S["muted"])], group=g)
    x = W - 12
    for i, (text, color, fill, tip) in enumerate(reversed(pills)):
        x -= k.pill(f"pill-{i}", x, hb / 2 - 6.0, text, color, fill, h=12.0, padx=6.5, size=6.5, group=g,
                    title=tip, align="right") + 6
    return hb + 10.0


# ----------------------------------------------------------------------------- the figure
def build_expanded(header: bool = True) -> Diagram:
    """The system as it runs today: an A4-landscape page with a header, or a header-less version for slides."""
    W = 700.0
    d = Diagram("arabic-poetry-expanded" if header else "arabic-poetry-expanded-slide", W, 100,
                "Khalīl, the Arabic Poetry Research Platform: system architecture",
                "The studio writes each bayt with Fanar-2-Diwan after a real first bayt, checks every attempt's "
                "meter and rawī with Khalīl's rule-based verifier, passes over attempts that repeat real verse, and "
                "keeps the best of its attempts, four by default. Claude, run from Yahia's computer, reads the poems' "
                "tashkīl and rewrites them on their subjects, each bayt checked by the same chooser; it is measured "
                "and not yet in the studio. Trials, real verse and a friend's marks measure the result.")
    d.background = S["ground"]
    k = Kit(d)
    y0 = draw_header(d, "Khalīl · Arabic Poetry Research Platform",
                     "What runs today: Fanar-2-Diwan writes, a rule-based verifier checks each bayt's meter and "
                     "rawī, and the studio keeps the best attempt",
                     [("Two meters · eight rawī letters", S["ink2"], S["score"],
                       "The verifier's rules cover الطويل and الكامل and the rawī letters ب د ر س ع ل م ن; the studio "
                       "writes poems of 2 to 8 bayts."),
                      ("As of 24 Dec 2026", S["teal"], S["teal_tint"], "The system as committed on 24 December 2026")],
                     W) if header else 10.0

    # ------------------------------------------------------------------ grid
    BX0 = 10.0
    TW, TG = 99.0, 12.0
    IX0 = BX0 + 8.0
    cols = [IX0 + i * (TW + TG) for i in range(4)]
    ccx = [c + TW / 2 for c in cols]
    IX1 = cols[3] + TW                   # 450
    BX1 = IX1 + 9.0                      # 459
    BRK0, BRK1 = 471.0, 529.0
    RX0, RX1 = 541.0, 690.0

    yS = y0
    y1a, y1b = y0 + 10, y0 + 58
    yB0 = y1b + 14
    ySec0, ySec1 = yB0 + 19, yB0 + 41
    yL1lab = yB0 + 51
    yL1a, yL1b = yL1lab + 10, yL1lab + 66
    yL2lab = yL1b + 6
    yL2a, yL2b = yL2lab + 10, yL2lab + 66
    yL3lab = yL2b + 6
    yL3a, yL3b = yL3lab + 10, yL3lab + 66
    yP0, yP1 = yL3b + 10, yL3b + 24
    yB1 = yP1 + 8
    yR4 = yB1 + 10                       # bottom row top (store, inset, legend)
    yDB0, yDB1 = yR4 + 6, yR4 + 90
    ym1, ym2, ym3 = (yL1a + yL1b) / 2, (yL2a + yL2b) / 2, (yL3a + yL3b) / 2
    dash = (2.4, 1.7)

    # ------------------------------------------------------------------ Yahia & the studio page
    g = "interface"
    k.heading("sec-users", 10, yS, "You & the studio page", group=g)
    d.card("researcher", 10, y1a, 50, y1b - y1a, [name("Yahia", size=7.0)],
           icon=tile("user-round", size=19, glyph=11, round_=True), fill=None, stroke=None, pad=0.5, gap=3.5,
           group=g, title="Asks for a poem on the studio page")
    FX0, FX1 = 74.0, 452.0
    d.band("request", FX0, y1a, FX1 - FX0, y1b - y1a, fill=S["stone"], rx=9, group=g,
           title="The studio's request panel (D-0039), in miniature")
    d.label("request-title", FX0 + 9, y1a + 6, [name("Poem request", size=7.4)], group=g)
    d.label("request-url", FX1 - 9, y1a + 7, [desc("the studio page · 127.0.0.1:8765", size=6.0)], halign="right",
            group=g)
    yl, yc, hc = y1a + 20, y1a + 28.5, 13.0
    meters = [("الكامل", False), ("الطويل", True)]       # right to left, as the studio lays them out
    letters = list("نملعسردب")
    mw, lw, lg = 31.0, 10.6, 1.8
    widths = [2 * mw + 2.5, len(letters) * lw + (len(letters) - 1) * lg, 38.0, 34.0, 71.0]
    gapc = (FX1 - FX0 - 18 - sum(widths)) / (len(widths) - 1)
    x = FX0 + 9
    k.heading("lab-meter", x, yl, "Meter", size=5.9, group=g)
    for i, (t, on) in enumerate(meters):
        d.card(f"meter-{i}", x + i * (mw + 2.5), yc, mw, hc, [verse(t, size=7.4, color="#FFFFFF" if on else S["ink"])],
               fill=S["teal"] if on else S["surface"], stroke=None if on else S["field"], sw=0.6, rx=4, pad=0,
               group=g)
    x += widths[0] + gapc
    k.heading("lab-rawi", x, yl, "Rawī", size=5.9, group=g)
    for i, t in enumerate(letters):
        on = t == "ب"
        d.card(f"letter-{i}", x + i * (lw + lg), yc, lw, hc, [verse(t, size=7.6, color="#FFFFFF" if on else S["ink"])],
               fill=S["teal"] if on else S["surface"], stroke=None if on else S["field"], sw=0.6, rx=3, pad=0,
               group=g)
    x += widths[1] + gapc
    k.heading("lab-topic", x, yl, "Topic", size=5.9, group=g)
    d.card("topic", x, yc, widths[2], hc, [desc("عام", size=6.6, color=S["ink"])], fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=4, halign="left", pad=0, padx=5, group=g)
    d.glyph("topic-chevron", x + widths[2] - 9.5, yc + (hc - 5.0) / 2, Icon("chevron-down", 5.0, S["muted"]), group=g)
    x += widths[2] + gapc
    k.heading("lab-bayts", x, yl, "Bayts", size=5.9, group=g)
    d.card("stepper", x, yc, widths[3], hc, [name("2", size=6.8)], fill=S["surface"], stroke=S["field"], sw=0.6,
           rx=4, pad=0, group=g)
    d.glyph("stepper-less", x + 3.5, yc + (hc - 5.0) / 2, Icon("minus", 5.0, S["teal"]), group=g)
    d.glyph("stepper-more", x + widths[3] - 8.5, yc + (hc - 5.0) / 2, Icon("plus", 5.0, S["teal"]), group=g)
    x += widths[3] + gapc
    d.card("write", x, yc, widths[4], hc, [name("Write the poem", size=6.5, color="#FFFFFF")],
           icon=Icon("pen-line", 5.6, "#FFFFFF"), layout="left", fill=S["teal"], rx=4.5, pad=0, padx=7, gap=3.2,
           group=g, title="The studio's primary button")
    d.arrow("a-researcher", [(60 + 1.5, (y1a + y1b) / 2 - 2), (FX0 - 1.2, (y1a + y1b) / 2 - 2)], S["muted"],
            sw=0.75, group=g, title="Yahia fills in the request")

    # ------------------------------------------------------------------ pinned inputs
    g = "inputs"
    k.heading("sec-inputs", RX0, yS, "Pinned inputs", group=g)
    d.card("inputs", RX0, y1a, RX1 - RX0, y1b - y1a,
           [name("Models & tools"), desc("Fanar-2-Diwan · CATT · CAMeL Tools", size=6.3),
            desc("each at a pinned version", size=6.3)],
           icon=tile("package", size=16, glyph=10), layout="left", halign="left",
           fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, pad=4, padx=7, gap=6, group=g,
           title="QCRI's Fanar-2-Diwan at a pinned revision, CATT's release by its SHA-256, CAMeL Tools 1.6.0 "
                 "with calima-msa-r13; downloaded, never shipped (D-0028)")
    XG = 497.0
    yI = (y1a + y1b) / 2
    ysm = (ySec0 + ySec1) / 2
    d.arrow("a-inputs", [(RX0 - 0.5, yI), (XG, yI), (XG, ysm), (IX1 + 1.2, ysm)], S["muted"], sw=0.85,
            group=g, title="The studio loads the pinned model and tools once, at start")
    k.flow_label("l-inputs", 2, S["muted"], XG + 4.5, y1b + 4.0,
                 [flowtxt("pinned", size=6.3), flowtxt("inputs", size=6.3)], group=g)

    # ------------------------------------------------------------------ the package: studio and verifier
    g = "core"
    d.band("core", BX0, yB0, BX1 - BX0, yB1 - yB0, fill=S["stone"], rx=11, group=g,
           title="The arabic_poetry Python package: the studio and the verifier")
    d.label("sec-core", IX0, yB0 + 6.5, [name("Studio & verifier", size=8.0)], group=g)
    d.label("core-sub", IX1, yB0 + 7.4,
            [desc("arabic_poetry package · Python · no GPU, tested on two CPU cores", size=6.2)], halign="right",
            group=g)
    xq, xa = 132.0, 206.0                # between the panel's two header labels
    d.arrow("a-request", [(xq, y1b + 0.6), (xq, ySec0 - 1.2)], S["ink"], sw=0.95, group=g,
            title="The request goes to the studio server")
    k.flow_label("l-request", 1, S["ink"], xq - 4.5, y1b + 3.6, [flowtxt("request")], align="right",
                 group=g)
    d.arrow("a-answer", [(xa, ySec0 - 0.6), (xa, y1b + 1.2)], S["ink"], sw=0.95, group=g,
            title="The poem and its verdicts come back to the page")
    k.flow_label("l-answer", 5, S["ink"], xa + 4.5, y1b + 3.6,
                 [flowtxt("poem with tashkīl, verdicts, feet, attempts")], group=g)
    d.card("server", IX0, ySec0, IX1 - IX0, ySec1 - ySec0,
           [name("Studio server  ›  standard-library HTTP on 127.0.0.1, one poem at a time", size=6.8),
            desc("loads the model once, and checks each request before any work: meter, rawī, topic, "
                 "2–8 bayts, 1–8 tries", size=6.3)],
           icon=tile("square-terminal", size=14, glyph=9.2), layout="left", halign="left", fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=7, pad=2, padx=6, gap=5.5, group=g,
           title="python -m arabic_poetry.studio (D-0039)")

    k.heading("sec-write", IX0, yL1lab, "Write & choose", group=g)
    k.heading("sec-check", IX0, yL2lab, "Check · the verifier", group=g)
    k.heading("sec-measure", IX0, yL3lab, "Measure & mark", group=g)

    def module(id, col, ya, yb, title_lines, desc_lines, icon, title="", key=False, tint=None):
        x = cols[col]
        ic, i_fill = tint or (S["teal"], S["teal_tint"])
        if key:   # the studio's pressed toggle: teal, white text
            d.band(id, x, ya, TW, yb - ya, fill=S["teal"], rx=8, group=g, title=title)
            d.card(f"{id}-head", x + 6, ya + 6, TW - 12, 18, [name(t, color="#FFFFFF") for t in title_lines],
                   icon=tile(icon, color="#FFFFFF", fill=S["teal_dark"], size=15, glyph=9.6), layout="left",
                   halign="left", fill=None, stroke=None, pad=0, gap=5, group=g)
            d.label(f"{id}-desc", x + 6, ya + 29, [desc(t, size=6.3, color=ON_TEAL) for t in desc_lines],
                    w=TW - 12, group=g)
            return
        d.band(id, x, ya, TW, yb - ya, fill=S["surface"], stroke=S["field"], sw=0.6, rx=8, group=g, title=title)
        d.card(f"{id}-head", x + 6, ya + 6, TW - 12, 18, [name(t) for t in title_lines],
               icon=tile(icon, color=ic, fill=i_fill, size=15, glyph=9.6), layout="left", halign="left",
               fill=None, stroke=None, pad=0, gap=5, group=g)
        d.label(f"{id}-desc", x + 6, ya + 29, [desc(t, size=6.3) for t in desc_lines], w=TW - 12, group=g)

    # row 1: one bayt at a time, each written up to the tries asked (D-0041)
    module("m-bank", 0, yL1a, yL1b, ["Prime Bank", "of Real Bayts"],
           ["A real first bayt in the", "meter and rawī, by seed;", "read first, not part of it"], "library",
           title="D-0044: the poem is written after a real bayt, which is not part of it")
    module("m-write", 1, yL1a, yL1b, ["Fanar-2-Diwan", "Writer"],
           ["Forces the request's tags", "after every half line;", "temperature 0.55, top-p 0.92"], "sparkles",
           title="D-0037, D-0038, D-0042")
    module("m-copy", 2, yL1a, yL1b, ["Copy", "Guard"],
           ["Flags a half that repeats a", "known half, or the prime's", "poem within two letters"], "shield-check",
           title="P-0060: a copy is never kept while another attempt is left")
    module("m-choose", 3, yL1a, yL1b, ["Bayt", "Chooser"],
           ["Keeps the best attempt:", "meter, rawī, then a rhyme", "word not used before"], "list-ordered",
           key=True, title="D-0041: meter in the poem's family, then rawī, then a new rhyme word, then likelihood; "
                           "copies rank last")
    for i, (a, b) in enumerate([(0, 1), (1, 2), (2, 3)]):
        d.arrow(f"a-write-{i}", [(cols[a] + TW + 0.5, ym1), (cols[b] - 1.2, ym1)], FLOW, sw=0.85, group=g)
    yLoop = yL1a - 6.0
    d.arrow("a-loop", [(ccx[3], yL1a - 0.6), (ccx[3], yLoop), (ccx[1], yLoop), (ccx[1], yL1a - 1.2)],
            FLOW, sw=0.85, group=g, title="Another attempt at the same bayt, or the next bayt")
    d.label("l-loop", ccx[2], yLoop - 8.6,
            [flowtxt("next attempt, up to the tries asked (four by default), then the next bayt", size=6.3)],
            halign="center", group=g)

    # row 2: the verifier, as the studio runs it (personal profile, D-0036)
    module("m-profile", 0, yL2a, yL2b, ["Personal", "Profile"],
           ["A bayt passes when one", "reading true to its marks", "scans (D-0036)"], "file-text",
           title="configs/verification/personal-two-meter.yaml")
    module("m-read", 1, yL2a, yL2b, ["Word", "Readings"],
           ["CAMeL Tools' analyses,", "CATT's tashkīl, function", "words as verse reads them"], "scan-text",
           title="D-0040, D-0043")
    module("m-prosody", 2, yL2a, yL2b, ["Prosodic", "Writing"],
           ["Each reading as it is", "scanned: ṣila, tanwīn,", "waṣl, the article's lām"], "scroll-text")
    hh = (yL2b - yL2a - 4) / 2
    x3 = cols[3]
    for j, (t, sub, tip) in enumerate([("Meter scan · ʿarūḍ", "الطويل  ·  الكامل",
                                        "Each half against the feet, ʿarūḍ and ḍarb of الطويل and الكامل"),
                                       ("Rawī rules · RW01–RW10", "ب د ر س ع ل م ن",
                                        "Each bayt's rawī; the poem passes when every bayt rhymes on the "
                                        "requested letter")]):
        yy = yL2a + j * (hh + 4)
        d.card(f"m-verdict-{j}", x3, yy, TW, hh, [name(t, size=6.7, color=S["teal"]), verse(sub, size=7.8)],
               fill=S["teal_tint"], stroke=None, rx=7, pad=2, padx=6, gap=0, group=g, title=tip)
        d.arrow(f"a-check-v{j}", [(cols[2] + TW + 0.5, yy + hh / 2), (x3 - 1.2, yy + hh / 2)], FLOW,
                sw=0.85, group=g)
    for i, (a, b) in enumerate([(0, 1), (1, 2)]):
        d.arrow(f"a-check-{i}", [(cols[a] + TW + 0.5, ym2), (cols[b] - 1.2, ym2)], FLOW, sw=0.85, group=g)

    # row 3: measured and marked
    module("m-real", 0, yL3a, yL3b, ["Real-Verse", "Tests"],
           ["The checker on 451", "Wikisource poems by 16", "poets and 5 of Shawqi's"], "badge-check",
           title="docs/measurements/2026-12-23-wikisource-verifier.md")
    module("m-trials", 1, yL3a, yL3b, ["Studio", "Trials"],
           ["32 requests, 96 bayts,", "fixed seeds, the studio's", "own plan and chooser"], "chart-column",
           title="tools/measurements/fanar_trials.py")
    module("m-assess", 2, yL3a, yL3b, ["Assessment", "& Copy Search"],
           ["Each bayt checked as the", "studio checks it; halves", "searched in 24,210 bayts"],
           "git-compare-arrows", title="assess_fanar.py and copy_check.py")
    module("m-review", 3, yL3a, yL3b, ["Review", "Pages"],
           ["One page per round; the", "fourth sets Claude's poem", "beside Fanar's, unnamed"],
           "arrow-left-right", tint=(S["saffron"], S["saffron_tint"]),
           title="tools/handoffs/fanar_review_page.py, ab_review_page.py and compare_friend_marks.py")
    for i, (a, b) in enumerate([(1, 2), (2, 3)]):
        d.arrow(f"a-measure-{i}", [(cols[a] + TW + 0.5, ym3), (cols[b] - 1.2, ym3)], FLOW, sw=0.85, group=g)

    # between the rows
    d.arrow("a-attempt", [(ccx[1], yL1b + 0.6), (ccx[1], yL2a - 1.2)], FLOW, sw=0.85, group=g)
    k.flow_label("l-attempt", 3, FLOW, ccx[1] + 4.5, yL1b + 2.8, [flowtxt("each attempt")], group=g)
    d.arrow("a-verdicts", [(ccx[3], yL2a - 0.6), (ccx[3], yL1b + 1.2)], FLOW, sw=0.85, group=g)
    k.flow_label("l-verdicts", 4, FLOW, ccx[3] - 4.5, yL1b + 2.8, [flowtxt("pass · fail · abstain")],
                 align="right", group=g)

    d.card("records", IX0, yP0, IX1 - IX0, yP1 - yP0,
           [name("Checks & records  ·  tools/check.py runs the tests and every guard before each commit and in CI; "
                 "every number is dated", size=6.5, color=S["ink2"])],
           icon=tile("package-check", size=10, glyph=6.8), layout="left", halign="left", fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=6, pad=1.5, padx=6, gap=5, group=g,
           title="Problems, decisions, history and hand-offs are checked Markdown files")

    # ------------------------------------------------------------------ Claude beside Fanar (D-0048, D-0049)
    g = "claude"
    k.heading("sec-claude", RX0, yB0 + 6.5, "Claude beside Fanar", group=g)
    k.pill("claude-status", RX1, yB0 + 5.2, "not yet in the studio", S["unc"], S["unc_tint"], h=10.0, padx=5, size=6.0,
           align="right", group=g,
           title="Measured on 24 December; the friend's marks on the fourth page decide whether the studio takes it up "
                 "(D-0049)")
    CY0, CY1 = ySec0, yL1b
    d.band("claude", RX0, CY0, RX1 - RX0, CY1 - CY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, group=g,
           title="tools/llm: Claude Opus 5.6 through its API, from Yahia's computer with his key")
    d.card("claude-head", RX0 + 7, CY0 + 7, RX1 - RX0 - 14, 18,
           [name("Claude Opus 5.6"), desc("from Yahia's computer, his key", size=6.3)],
           icon=tile("pen-line", size=16, glyph=10.4), layout="left", halign="left", fill=None, stroke=None, pad=0,
           gap=5, group=g)
    d.band("claude-rule", RX0 + 7, CY0 + 30, RX1 - RX0 - 14, 0.6, fill=S["rule"], rx=0, group=g)
    roles = [("Reads each bayt", "its tashkīl, scanned in its marks", "D-0048"),
             ("Rewrites on the subject", "Fanar gets a topic, never the subject", "D-0049"),
             ("Checked by the chooser", "a bayt is kept only if it passes", "D-0027, D-0041")]
    for i, (t, dd, tip) in enumerate(roles):
        yy = CY0 + 36.0 + i * 20.0
        d.dot(f"claude-b{i}", RX0 + 10.0, yy + 4.2, 1.1, S["teal"], group=g)
        d.label(f"claude-{i}", RX0 + 14.5, yy, [name(t, size=6.7, color=S["ink2"]), desc(dd, size=6.2)], group=g)
    gxc = (BX1 + RX0) / 2
    yo, yi_ = ym1 - 6, ym1 + 6
    d.arrow("a-claude-out", [(IX1 + 0.5, yo), (RX0 - 1.2, yo)], S["saffron"], sw=0.9, dash=dash, group=g,
            title="Fanar's poems go out as requests (tools/llm/claude_edit.py prepare)")
    d.arrow("a-claude-in", [(RX0 - 0.5, yi_), (IX1 + 1.2, yi_)], S["saffron"], sw=0.9, dash=dash, group=g,
            title="Each rewritten bayt is put to the chooser in Claude's marks (claude_edit.py assess)")
    d.label("l-claude-out", gxc, yo - 9.0, [flowtxt("Fanar's poems", size=6.3)], halign="center", group=g)
    d.label("l-claude-in", gxc, yi_ + 2.4, [flowtxt("rewrites", size=6.3)], halign="center", group=g)

    # ------------------------------------------------------------------ kept for a formal study
    g = "study"
    k.heading("sec-study", RX0, yL2lab, "Kept for a formal study", group=g)
    k.pill("study-status", RX1, yL2lab - 1.3, "not in use", S["unc"], S["unc_tint"], h=10.0, padx=5, size=6.0,
           align="right", group=g, title="Built and tested; the studio does not use it (D-0034)")
    UY0, UY1 = yL2a, yL2b
    d.band("study", RX0, UY0, RX1 - RX0, UY1 - UY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, group=g,
           title="Built, tested and not used by the studio (D-0034)")
    d.card("study-head", RX0 + 7, UY0 + 5, RX1 - RX0 - 14, 17,
           [name("Built, not used by the studio"), desc("the formal study's reference (D-0034)", size=6.3)],
           icon=tile("graduation-cap", color=S["unc"], fill=S["unc_tint"], size=15, glyph=9.8), layout="left",
           halign="left", fill=None, stroke=None, pad=0, gap=5, group=g)
    d.label("study-parts", RX0 + 9, UY0 + 26.5,
            [desc(t, size=6.2) for t in ("the CLI · strict verifier profile",
                                         "Qwen3 Base with LoRA · sealed pools",
                                         "Kaggle notebooks · docs/design")],
            w=RX1 - RX0 - 18, group=g)

    # ------------------------------------------------------------------ the friend's pages and marks
    g = "people"
    k.heading("sec-people", RX0, yL3lab, "People in the loop", group=g)
    PY0, PY1 = yL3a, yP1
    d.band("people", RX0, PY0, RX1 - RX0, PY1 - PY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, group=g,
           title="No formal panels in the personal project (D-0034)")
    folk = [("Yahia", "uses the studio, runs Claude,", "relays pages and marks"),
            ("A friend who knows ʿarūḍ", "marks meter and tashkīl, picks", "the better poem; informal")]
    for i, (t, d1, d2) in enumerate(folk):
        yy = PY0 + 7 + i * 30.0
        d.card(f"person-{i}", RX0 + 7, yy, RX1 - RX0 - 14, 25, [name(t, size=7.0), desc(d1, size=6.2),
                                                               desc(d2, size=6.2)],
               icon=tile("user-round", size=16, glyph=10, round_=True), layout="left", halign="left",
               valign="top", fill=None, stroke=None, pad=0, gap=5, group=g)
        if i == 0:
            d.band("people-rule", RX0 + 7, yy + 27.5, RX1 - RX0 - 14, 0.6, fill=S["rule"], rx=0, group=g)
    d.label("people-note", RX0 + 9, PY1 - 13.0,
            [desc("Personal project: no formal panels (D-0034).", size=6.0)], w=RX1 - RX0 - 18, group=g)
    BY0, BY1 = ym3 - 19, ym3 + 19
    d.card("pages", BRK0, BY0, BRK1 - BRK0, BY1 - BY0,
           [name("Review", size=7.0), name("pages", size=7.0), desc("HTML · JSON", size=5.9)],
           fill=S["saffron_tint"], stroke=S["saffron"], sw=0.7, rx=19, pad=1, gap=0, group=g,
           title="A page made for the friend goes out; his marks come back as JSON")
    yu, yd = ym3 - 6, ym3 + 6
    d.arrow("a-pages-1", [(IX1 + 0.5, yu), (BRK0 - 1.2, yu)], S["saffron"], sw=0.9, dash=dash, group=g)
    d.arrow("a-pages-2", [(BRK1 + 0.5, yu), (RX0 - 1.2, yu)], S["saffron"], sw=0.9, dash=dash, group=g)
    d.arrow("a-marks-1", [(RX0 - 0.5, yd), (BRK1 + 1.2, yd)], S["saffron"], sw=0.9, dash=dash, group=g)
    d.arrow("a-marks-2", [(BRK0 - 0.5, yd), (IX1 + 1.2, yd)], S["saffron"], sw=0.9, dash=dash, group=g)
    gx = (BX1 + RX0) / 2
    k.flow_label("l-pages", 6, S["saffron"], gx, BY0 - 10.5, [flowtxt("each round", size=6.3)], align="center",
                 group=g)
    k.flow_label("l-marks", 7, S["saffron"], gx, BY1 + 2.4, [flowtxt("his marks", size=6.3)], align="center",
                 group=g)

    # ------------------------------------------------------------------ real verse, on Yahia's computer
    g = "store"
    xdb = ccx[0]
    d.arrow("a-real", [(xdb, yDB0 - 0.6), (xdb, yB1 + 1.2)], S["muted"], sw=0.9, group=g,
            title="Real verse is read where it lives, on Yahia's computer")
    k.flow_label("l-real", 8, S["muted"], xdb + 5, yB1 + 2.4, [flowtxt("real verse, read where it lives")],
                 group=g)
    DBX1 = 291.0
    d.band("store", BX0, yDB0, DBX1 - BX0, yDB1 - yDB0, fill=S["stone"], rx=9, group=g,
           title="Classical poems, public domain, kept out of Git; only counts are committed")
    d.card("store-head", BX0 + 8, yDB0 + 12, 84, 16, [name("Real verse")],
           icon=tile("database", fill=S["surface"], size=16, glyph=10), layout="left", halign="left",
           fill=None, stroke=None, pad=0, gap=5, group=g)
    d.label("store-desc", BX0 + 8, yDB0 + 35,
            [desc("on Yahia's computer,", size=6.3), desc("out of Git: only", size=6.3),
             desc("counts are committed", size=6.3)], group=g)
    recs = ["Wikisource, 23 Dec", "prime bank: first bayts", "1,005 poems, 24,210 bayts",
            "copy guard: every half", "classical, public domain", "meter test: 451 poems",
            "Shawqi: 5 poems", "rawī test: 688 poems"]
    gx0 = BX0 + 99
    colw = (DBX1 - 8 - gx0) / 2
    for i, t in enumerate(recs):
        r, c = divmod(i, 2)
        yy = yDB0 + 14.0 + r * 15.5
        xx = gx0 + c * (colw + 5)
        d.band(f"rec-key-{i}", xx, yy + 2.3, 3.2, 3.2, fill=S["teal"], rx=1.0, group=g)
        d.label(f"rec-{i}", xx + 6.0, yy, [desc(t, size=6.3, color=S["ink2"])], w=colw - 6.0 - 5 * c, group=g)
    d.band("rec-divider", gx0 - 7.5, yDB0 + 9, 0.6, yDB1 - yDB0 - 18, fill=S["field"], rx=0, group=g)

    # ------------------------------------------------------------------ inset: one bayt, four attempts
    g = "one-bayt"
    SX0, SX1 = 303.0, 529.0
    SY0, SY1 = yR4, yDB1
    d.band("bayt-card", SX0, SY0, SX1 - SX0, SY1 - SY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=10,
           group=g, title="How the chooser kept one bayt in the committed run of 24 December 2026")
    d.label("bayt-meta", SX0 + 9, SY0 + 6.5,
            [desc("Request 07 · draw 2 · الكامل · rawī ع · four bayts · the run of 24 Dec", size=6.0)], group=g)
    d.label("bayt-title", SX0 + 9, SY0 + 14.0, [name("One bayt, four attempts", size=8.0)], group=g)
    d.band("bayt-rule", SX0 + 9, SY0 + 26.5, SX1 - SX0 - 18, 0.6, fill=S["rule"], rx=0, group=g)
    rh = 10.5
    top = SY0 + 30.0
    tries = [("Attempt 1", [("meter", True), ("rawī", True)], ("copy · last", S["unc"], S["unc_tint"])),
             ("Attempt 2", [("meter", False), ("rawī", True)], None),
             ("Attempt 3", [("meter", False), ("rawī", True)], None),
             ("Attempt 4", [("meter", True), ("rawī", True)], ("new rhyme", S["teal"], S["teal_tint"]))]
    for i, (t, verdicts, extra) in enumerate(tries):
        yy = top + i * rh
        kept = i == 3
        if kept:
            d.band("kept-row", SX0 + 5, yy - 1.0, SX1 - SX0 - 10, rh, fill=S["saffron_tint"], rx=5, group=g,
                   title="The kept attempt, highlighted as the studio highlights a chosen bayt")
        d.label(f"try-{i}", SX0 + 9, yy + 0.9, [flowtxt(t, size=6.2, color=S["ink2"], weight=500)], group=g)
        bx = SX0 + 44
        d.band(f"try-{i}-sadr", bx, yy + 3.6, 21, 2.4, fill=SKELETON, rx=1.2, group=g)
        d.glyph(f"try-{i}-star", bx + 23.4, yy + 2.3, Icon("star-8", 5.0, S["saffron"], filled=True), group=g)
        d.band(f"try-{i}-ajuz", bx + 30.8, yy + 3.6, 21, 2.4, fill=SKELETON, rx=1.2, group=g)
        x = bx + 57
        for j, (v, ok) in enumerate(verdicts):
            icon = Icon("check", 4.6, "#FFFFFF") if ok else Icon("x", 4.6, S["fail"])
            w = k.pill(f"try-{i}-v{j}", x, yy + 0.5, v, "#FFFFFF" if ok else S["fail"],
                       S["teal"] if ok else S["fail_tint"], h=8.6, padx=3.6, size=5.9, icon=icon, group=g)
            x += w + 2.5
        if extra:
            et, ec, ef = extra
            x += k.pill(f"try-{i}-x", x, yy + 0.5, et, ec, ef, h=8.6, padx=3.6, size=5.9, group=g) + 2.5
        if kept:
            d.label("kept-word", SX1 - 10, yy + 0.9, [flowtxt("kept", size=6.2, color=SAFFRON_TEXT, weight=600)],
                    halign="right", group=g)
    fy_ = top + 4 * rh + 2.0
    d.label("bayt-foot", SX0 + 9, fy_,
            [desc("Kept: attempt 4 passes both in the poem's family, on a new rhyme.", size=5.9),
             desc("Attempt 1 passes too, but its ʿajuz repeats real verse (P-0060).", size=5.9)],
            w=SX1 - SX0 - 18, group=g)

    # ------------------------------------------------------------------ legend
    g = "legend"
    LX0, LY0, LY1 = RX0, yR4, yDB1
    d.band("legend", LX0, LY0, RX1 - LX0, LY1 - LY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, group=g)
    d.label("legend-title", LX0 + 9, LY0 + 7, [name("Legend", size=7.0, color=S["ink2"])], group=g)
    rows = [("Request and answer", S["ink"], None, 0.95),
            ("Data flow in the package", FLOW, None, 0.85),
            ("Input from outside the package", S["muted"], None, 0.85),
            ("Through Yahia: pages, marks, Claude", S["saffron"], dash, 0.9)]
    step = 11.0
    top = LY0 + 22.0
    for i, (t, col, dsh, sw) in enumerate(rows):
        yy = top + i * step
        d.arrow(f"lg-{i}", [(LX0 + 9, yy + 3.9), (LX0 + 25, yy + 3.9)], col, sw=sw, dash=dsh, group=g)
        d.label(f"lg-t{i}", LX0 + 30, yy, [desc(t, size=6.2, color=S["ink2"])], group=g)
    yy = top + 4 * step
    d.badge("lg-badge", LX0 + 17, yy + 3.9, 1, S["ink2"], r=3.8, group=g)
    d.label("lg-t4", LX0 + 30, yy, [desc("Numbered key flows", size=6.2, color=S["ink2"])], group=g)

    # ------------------------------------------------------------------ footnote
    fy = yDB1 + 6.5
    d.label("footnote", 10, fy,
            [desc("As of 24 December 2026. A pass is strong evidence and a fail weak, and on the chooser's bayts "
                  "the checker still passes some readings no reader would choose (P-0066, open).", size=6.0)],
            group="footnote")
    d.H = fy + 7.4 + 8.0
    return d
