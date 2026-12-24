"""
views.py - content and layout of the Khalīl (Arabic Poetry Research Platform) architecture figure.

Edit labels here. Every coordinate is in points; the figure is 700 pt (247 mm) wide,
so it fits an A4 landscape page at 100 %.

The figure shows the system that runs today (D-0046): the studio, Fanar-2-Diwan, the verifier under the personal
profile, the chooser, and how the results are measured and marked. The formal study's figure, drawn from the same
source until 24 December 2026, is in Git history (docs/architecture/README.md says where).
"""
from diagram import Diagram, Icon, Line, Style, METRICS

# ----------------------------------------------------------------------------- palette
C = dict(
    ink="#0F172A", ink2="#334155", ink3="#475569", ink4="#64748B", rule="#CBD5E1", rule2="#E2E8F0",
    navy="#0B1F3A", navy2="#1E3A5F", navy1="#E6ECF4",
    teal7="#0F766E", teal6="#0D9488", teal3="#86CFC4", teal2="#B4E2DB", teal1="#DDF2EE", teal0="#F3FAF8",
    emer7="#047857", emer6="#059669", emer3="#8DD3B0", emer2="#B5E3CB", emer1="#DCF2E6", emer0="#F2FAF5",
    blue7="#24518A", blue6="#3A6AA8", blue3="#9DBBE0", blue2="#C3D5EC", blue1="#E1EAF6", blue0="#F3F7FC",
    vio7="#5B3FB0", vio6="#6E55C8", vio3="#B9A9EA", vio2="#D6CDF2", vio1="#ECE7FB", vio0="#F7F5FE",
    amb7="#975A0E", amb6="#C27417", amb3="#E8B56E", amb2="#F2D4A4", amb1="#FBEBD3", amb0="#FFF8EE",
    rose7="#A8281E", rose3="#EDA59B", rose0="#FFF5F3",
    slate1="#F1F5F9", slate0="#F8FAFC",
)

# ----------------------------------------------------------------------------- type scale
NAME = 7.4      # component names
DESC = 6.5      # descriptions, arrow labels
CHIP = 6.3      # chips, record lists, legend
CAPS = 6.3      # section labels (bold caps, tracked)


def name(t, size=NAME, color=C["ink"], weight=600):
    return Line(t, Style(size, weight, color, lh=round(size * 1.2, 2)))


def desc(t, size=DESC, color=C["ink3"], weight=400):
    return Line(t, Style(size, weight, color, lh=round(size * 1.22, 2)))


def caps(t, color, size=CAPS):
    return Line(t, Style(size, 700, color, tracking=0.085, upper=True, lh=round(size * 1.22, 2)))


def flowtxt(t, color=C["ink2"], size=DESC, weight=500):
    return Line(t, Style(size, weight, color, lh=round(size * 1.22, 2)))


def ibadge(name_, color, fill, size=13.0, glyph=8.6, stroke=None, round_=False):
    return Icon(name_, glyph, color, badge=fill, badge_size=size, badge_stroke=stroke, badge_round=round_)


# ----------------------------------------------------------------------------- helpers
class Kit:
    """Recurring compositions (section titles, chips, numbered flow labels)."""

    def __init__(self, d: Diagram):
        self.d = d

    def section(self, id, x, y, text, color, group=""):
        """Small coloured square + tracked caps label; (x, y) = top-left."""
        ln = caps(text, color)
        sq = 3.2
        self.d.band(f"{id}-key", x, y + (ln.style.line_h - sq) / 2, sq, sq, fill=color, rx=0.8, group=group)
        return self.d.label(id, x + sq + 2.6, y, [ln], group=group)

    def chip(self, id, x, y, text, color, fill, stroke, h=9.6, padx=3.6, weight=500, group="", size=CHIP,
             title=""):
        ln = Line(text, Style(size, weight, color, lh=round(size * 1.2, 2)))
        w = ln.width() + 2 * padx
        self.d.card(id, x, y, w, h, [ln], fill=fill, stroke=stroke, sw=0.5, rx=2.4, pad=0, padx=padx,
                    group=group, title=title)
        return w

    @staticmethod
    def chip_w(text, padx=3.6, weight=500, size=CHIP):
        return METRICS.width(text, size, weight) + 2 * padx

    def flow_label(self, id, num, color, x, y, lines, align="left", group="", r=4.2, halo=False):
        """Numbered badge + text block. (x, y) = top-left (align left), top-centre (center),
        or top-right (right) of the whole composition."""
        bd = 2 * r
        gap = 2.4
        tw = max(l.width() for l in lines)
        total = bd + gap + tw
        left = {"left": x, "center": x - total / 2, "right": x - total}[align]
        first_h = lines[0].style.line_h
        self.d.badge(f"{id}-n", left + r, y + first_h / 2, num, color, r=r, group=group)
        self.d.label(id, left + bd + gap, y, lines, group=group, halo=halo)
        return left, total


def draw_header(d: Diagram, title: str, subtitle: str, tag: str, W: float, tag_title: str = ""):
    g = "header"
    tsize = 12.0
    bx, by, bs, arm = 10.0, 9.0, 23.0, 6.0
    for i, (px, py, sx, sy) in enumerate([(bx, by, 1, 1), (bx + bs, by, -1, 1),
                                          (bx, by + bs, 1, -1), (bx + bs, by + bs, -1, -1)]):
        d.arrow(f"logo-corner-{i}", [(px, py + sy * arm), (px, py), (px + sx * arm, py)],
                C["navy2"], sw=1.1, head_end=False, group=g)
    gs = bs - 8
    d.glyph("logo-quill", bx + (bs - gs) / 2, by + (bs - gs) / 2, Icon("feather", gs, C["navy"]), group=g)
    tx = bx + bs + 8
    d.label("title", tx, by - 0.5, [Line(title, Style(tsize, 700, C["navy"], lh=round(tsize * 1.2, 2)))], group=g)
    d.label("subtitle", tx, by + tsize * 1.2 + 1.5, [desc(subtitle, size=7.0, color=C["ink3"])], group=g)
    ln = Line(tag, Style(6.0, 700, C["amb7"], tracking=0.08, upper=True, lh=7.2))
    tw = ln.width() + 13
    d.card("tag-scope", W - 10 - tw, by + bs / 2 - 6.25, tw, 12.5, [ln], fill=C["amb0"], stroke=C["amb3"],
           sw=0.6, rx=6.25, pad=0, padx=6.5, group=g, title=tag_title)
    rule_y = by + bs + 7.5
    d.band("header-rule", 10, rule_y, W - 20, 0.6, fill=C["rule2"], rx=0, group=g)
    return rule_y + 8.5


# ----------------------------------------------------------------------------- the figure
def build_expanded(header: bool = True) -> Diagram:
    """The system as it runs today: an A4-landscape page with a header, or a header-less version for slides."""
    W = 700.0
    d = Diagram("arabic-poetry-expanded" if header else "arabic-poetry-expanded-slide", W, 100,
                "Khalīl, the Arabic Poetry Research Platform: system architecture",
                "The studio writes each bayt with Fanar-2-Diwan after a real first bayt, checks every attempt's "
                "meter and rawī with Khalīl's rule-based verifier, passes over attempts that repeat real verse, and "
                "keeps the best of its attempts, four by default. Trials, real verse and a friend's marks measure the "
                "result.")
    k = Kit(d)
    y0 = draw_header(d, "Khalīl: Arabic Poetry Research Platform",
                     "What runs today: Fanar-2-Diwan writes, a rule-based verifier checks each bayt's meter and "
                     "rawī, and the studio keeps the best attempt",
                     "Scope: two meters · eight rawī letters", W,
                     tag_title="The verifier's rules cover الطويل and الكامل and the rawī letters ب د ر س ع ل م ن; "
                               "the studio writes poems of 2 to 8 bayts.") if header else 10.0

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
    y1a, y1b = y0 + 11, y0 + 57
    yB0 = y0 + 72
    ySec0, ySec1 = yB0 + 18, yB0 + 40
    yL1lab = yB0 + 50
    yL1a, yL1b = yL1lab + 9, yL1lab + 65
    yL2lab = yL1b + 6
    yL2a, yL2b = yL2lab + 9, yL2lab + 65
    yL3lab = yL2b + 6
    yL3a, yL3b = yL3lab + 9, yL3lab + 65
    yP0, yP1 = yL3b + 12, yL3b + 26
    yB1 = yP1 + 8
    yR4 = yB1 + 10                       # bottom row top (store, inset, legend)
    yDB0, yDB1 = yR4 + 6, yR4 + 80
    ym1, ym2, ym3 = (yL1a + yL1b) / 2, (yL2a + yL2b) / 2, (yL3a + yL3b) / 2
    dash = (2.4, 1.7)

    # ------------------------------------------------------------------ Yahia & the studio page
    g = "interface"
    k.section("sec-users", 10, yS, "You & the studio page", C["blue7"], group=g)
    d.card("researcher", 10, y1a, 50, y1b - y1a, [name("Yahia", size=7.0)],
           icon=ibadge("user-round", C["blue7"], C["blue1"], size=17, glyph=10, round_=True),
           fill=None, stroke=None, pad=0.5, gap=3, group=g,
           title="Asks for a poem on the studio page")
    FX0, FX1 = 74.0, 452.0
    d.band("page-frame-bg", FX0, y1a, FX1 - FX0, y1b - y1a, fill="#FFFFFF", rx=5, group=g)
    d.band("page-bar", FX0, y1a, FX1 - FX0, 11.2, fill=C["blue0"], rx=5, group=g)
    d.band("page-bar-flat", FX0, y1a + 6.5, FX1 - FX0, 4.7, fill=C["blue0"], rx=0, group=g)
    d.band("page-bar-rule", FX0, y1a + 10.9, FX1 - FX0, 0.5, fill=C["blue2"], rx=0, group=g)
    d.band("page-frame", FX0, y1a, FX1 - FX0, y1b - y1a, fill=None, stroke=C["blue3"], sw=0.7, rx=5,
           group=g, title="The studio page in a browser")
    for i in range(3):
        d.dot(f"page-dot-{i}", FX0 + 6.5 + i * 4.6, y1a + 5.6, 1.35, C["blue3"], group=g)
    d.label("page-label", FX0 + 22, y1a + 1.9, [desc("127.0.0.1:8765 · in a browser on the same computer",
                                                      size=6.0, color=C["ink4"])], group=g)
    mid = (FX0 + FX1) / 2
    hdr = name("Poem studio page")
    hw = 11 + 3.5 + hdr.width()
    d.card("page", mid - hw / 2 - 2, y1a + 14.0, hw + 4, 13, [hdr],
           icon=ibadge("globe", C["blue7"], C["blue1"], size=11, glyph=7.6),
           layout="left", fill=None, stroke=None, pad=1, padx=2, gap=3.5, group=g,
           title="The approved poem-studio design, ported to a local page (D-0039)")
    chip = (C["blue7"], C["blue0"], C["blue2"])
    asks = [("meter: الطويل or الكامل", C["navy"], C["blue1"], C["blue6"]), ("rawī: one of 8 letters",) + chip,
            ("topic",) + chip, ("2–8 bayts",) + chip, ("seed",) + chip, ("1–8 tries",) + chip]
    ws = [Kit.chip_w(t) for t, *_ in asks]
    gap = 3.2
    x = mid - (sum(ws) + gap * (len(ws) - 1)) / 2
    for i, ((t, col, fill, stroke), w) in enumerate(zip(asks, ws)):
        k.chip(f"ask-{i}", x, y1a + 30.5, t, col, fill, stroke, group=g)
        x += w + gap
    d.arrow("a-researcher", [(60 + 1.5, (y1a + y1b) / 2 - 2), (FX0 - 1.2, (y1a + y1b) / 2 - 2)], C["ink4"],
            sw=0.75, group=g, title="Yahia fills in the request")

    # ------------------------------------------------------------------ pinned inputs
    g = "inputs"
    k.section("sec-inputs", RX0, yS, "Pinned inputs", C["vio7"], group=g)
    d.card("inputs", RX0, y1a, RX1 - RX0, y1b - y1a,
           [name("Models & tools"), desc("Fanar-2-Diwan · CATT · CAMeL Tools", size=6.3),
            desc("each at a pinned version", size=6.3)],
           icon=ibadge("package", C["vio7"], C["vio1"], size=15, glyph=9.8), layout="left", halign="left",
           fill=C["vio0"], stroke=C["vio3"], sw=0.7, rx=4.5, pad=4, padx=6, gap=6, group=g,
           title="QCRI's Fanar-2-Diwan at a pinned revision, CATT's release by its SHA-256, CAMeL Tools 1.6.0 "
                 "with calima-msa-r13; downloaded, never shipped (D-0028)")
    XG = 497.0
    yI = (y1a + y1b) / 2
    ysm = (ySec0 + ySec1) / 2
    d.arrow("a-inputs", [(RX0 - 0.5, yI), (XG, yI), (XG, ysm), (IX1 + 1.2, ysm)], C["vio6"], sw=0.85,
            group=g, title="The studio loads the pinned model and tools once, at start")
    k.flow_label("l-inputs", 2, C["vio6"], XG + 4.5, y1b + 3.5,
                 [flowtxt("pinned", size=6.3), flowtxt("inputs", size=6.3)], group=g)

    # ------------------------------------------------------------------ the package: studio and verifier
    g = "core"
    d.band("core", BX0, yB0, BX1 - BX0, yB1 - yB0, fill="#FFFFFF", stroke=C["teal6"], sw=1.0, rx=7, group=g,
           title="The arabic_poetry Python package: the studio and the verifier")
    k.section("sec-core", IX0, yB0 + 5.5, "Studio & verifier · arabic_poetry package", C["teal7"], group=g)
    d.label("core-sub", IX1 + 2, yB0 + 5.9,
            [desc("Python · no GPU, tested on two CPU cores", size=6.2, color=C["ink4"])],
            halign="right", group=g)
    xq, xa = 225.0, 297.0                # between the core's two header labels
    d.arrow("a-request", [(xq, y1b + 0.6), (xq, ySec0 - 1.2)], C["navy2"], sw=0.9, group=g,
            title="The request goes to the studio server")
    k.flow_label("l-request", 1, C["navy2"], xq - 4.5, y1b + 3.4, [flowtxt("request")], align="right",
                 group=g)
    d.arrow("a-answer", [(xa, ySec0 - 0.6), (xa, y1b + 1.2)], C["navy2"], sw=0.9, group=g,
            title="The poem and its verdicts come back to the page")
    k.flow_label("l-answer", 5, C["navy2"], xa + 4.5, y1b + 3.4,
                 [flowtxt("poem with tashkīl, verdicts, feet, attempts")], group=g)
    d.card("server", IX0, ySec0, IX1 - IX0, ySec1 - ySec0,
           [name("Studio server  ›  standard-library HTTP on 127.0.0.1, one poem at a time", size=6.8,
                 color=C["blue7"]),
            desc("loads the model once, and checks each request before any work: meter, rawī, topic, "
                 "2–8 bayts, 1–8 tries", size=6.3, color=C["blue7"])],
           icon=ibadge("square-terminal", C["blue7"], C["blue1"], size=13, glyph=8.8),
           layout="left", halign="left", fill=C["blue0"], stroke=C["blue3"], sw=0.6, rx=3.5, pad=2, padx=4.5,
           gap=5, group=g, title="python -m arabic_poetry.studio (D-0039)")

    k.section("sec-write", IX0, yL1lab, "Write & choose", C["teal7"], group=g)
    k.section("sec-check", IX0, yL2lab, "Check · verifier", C["emer7"], group=g)
    k.section("sec-measure", IX0, yL3lab, "Measure & mark", C["blue7"], group=g)

    def module(id, col, ya, yb, title_lines, desc_lines, icon, tint, stroke, fill="#FFFFFF", sw=0.6,
               icon_fill=None, icon_color=None, title="", dash_=None):
        ic, i_fill = tint
        x = cols[col]
        d.band(id, x, ya, TW, yb - ya, fill=fill, stroke=stroke, sw=sw, rx=4, group=g, title=title, dash=dash_)
        d.card(f"{id}-head", x + 5, ya + 5, TW - 10, 18, [name(t) for t in title_lines],
               icon=ibadge(icon, icon_color or ic, icon_fill or i_fill, size=14, glyph=9.4), layout="left",
               halign="left", fill=None, stroke=None, pad=0, gap=4.5, group=g)
        d.label(f"{id}-desc", x + 5, ya + 27.5, [desc(t, size=6.3) for t in desc_lines], w=TW - 10, group=g)

    T = (C["teal7"], C["teal1"])
    E = (C["emer7"], C["emer1"])
    Bt = (C["blue7"], C["blue1"])
    # row 1: one bayt at a time, each written up to four times (D-0041)
    module("m-bank", 0, yL1a, yL1b, ["Prime Bank", "of Real Bayts"],
           ["A real first bayt in the", "meter and rawī, by seed;", "read first, not part of it"], "library", T,
           C["teal2"], title="D-0044: the poem is written after a real bayt, which is not part of it")
    module("m-write", 1, yL1a, yL1b, ["Fanar-2-Diwan", "Writer"],
           ["Forces the request's tags", "after every half line;", "temperature 0.55, top-p 0.92"], "sparkles",
           T, C["teal2"], title="D-0037, D-0038, D-0042")
    module("m-copy", 2, yL1a, yL1b, ["Copy", "Guard"],
           ["Flags a half that repeats a", "known half, or the prime's", "poem within two letters"], "shield-check", T,
           C["teal2"], title="P-0060: a copy is never kept while another attempt is left")
    module("m-choose", 3, yL1a, yL1b, ["Bayt", "Chooser"],
           ["Keeps the best attempt:", "meter, rawī, then a rhyme", "word not used before"], "list-ordered", T,
           C["teal7"], fill=C["teal0"], sw=1.0, icon_fill=C["teal7"], icon_color="#FFFFFF",
           title="D-0041: meter in the poem's family, then rawī, then a new rhyme word, then likelihood; "
                 "copies rank last")
    for i, (a, b) in enumerate([(0, 1), (1, 2), (2, 3)]):
        d.arrow(f"a-write-{i}", [(cols[a] + TW + 0.5, ym1), (cols[b] - 1.2, ym1)], C["teal6"], sw=0.85, group=g)
    yLoop = yL1a - 6.0
    d.arrow("a-loop", [(ccx[3], yL1a - 0.6), (ccx[3], yLoop), (ccx[1], yLoop), (ccx[1], yL1a - 1.2)],
            C["teal6"], sw=0.85, group=g, title="Another attempt at the same bayt, or the next bayt")
    d.label("l-loop", ccx[2], yLoop - 8.4,
            [flowtxt("next attempt, up to the tries asked (four by default), then the next bayt", size=6.3)], halign="center",
            group=g, halo=True)

    # row 2: the verifier, as the studio runs it (personal profile, D-0036)
    module("m-profile", 0, yL2a, yL2b, ["Personal", "Profile"],
           ["A bayt passes when one", "reading true to its marks", "scans (D-0036)"], "file-text", E,
           C["emer2"], title="configs/verification/personal-two-meter.yaml")
    module("m-read", 1, yL2a, yL2b, ["Word", "Readings"],
           ["CAMeL Tools' analyses,", "CATT's tashkīl, function", "words as verse reads them"], "scan-text", E,
           C["emer2"], title="D-0040, D-0043")
    module("m-prosody", 2, yL2a, yL2b, ["Prosodic", "Writing"],
           ["Each reading as it is", "scanned: ṣila, tanwīn,", "waṣl, the article's lām"], "scroll-text", E,
           C["emer2"])
    hh = (yL2b - yL2a - 4) / 2
    x3 = cols[3]
    for j, (t, dd, tip) in enumerate([("Meter Scan", "ʿarūḍ of الطويل and الكامل",
                                       "Each half against the feet, ʿarūḍ and ḍarb of الطويل and الكامل"),
                                      ("Rawī Rules", "RW01–RW10, 8 letters",
                                       "Each bayt's rawī; the poem passes when every bayt rhymes on the "
                                       "requested letter")]):
        yy = yL2a + j * (hh + 4)
        d.card(f"m-verdict-{j}", x3, yy, TW, hh, [name(t, size=7.0), desc(dd, size=6.2)],
               icon=ibadge("badge-check", C["emer7"], C["emer1"], size=12, glyph=8.2), layout="left",
               halign="left", fill=C["emer0"], stroke=C["emer3"], sw=0.6, rx=4, pad=3, padx=5, gap=4.5,
               group=g, title=tip)
        d.arrow(f"a-check-v{j}", [(cols[2] + TW + 0.5, yy + hh / 2), (x3 - 1.2, yy + hh / 2)], C["teal6"],
                sw=0.85, group=g)
    for i, (a, b) in enumerate([(0, 1), (1, 2)]):
        d.arrow(f"a-check-{i}", [(cols[a] + TW + 0.5, ym2), (cols[b] - 1.2, ym2)], C["teal6"], sw=0.85, group=g)

    # row 3: measured and marked
    module("m-real", 0, yL3a, yL3b, ["Real-Verse", "Tests"],
           ["The checker on 451", "Wikisource poems by 16", "poets and 5 of Shawqi's"], "badge-check",
           Bt, C["blue2"], title="docs/measurements/2026-12-23-wikisource-verifier.md")
    module("m-trials", 1, yL3a, yL3b, ["Studio", "Trials"],
           ["32 requests, 96 bayts,", "fixed seeds, the studio's", "own plan and chooser"], "chart-column",
           Bt, C["blue2"], title="tools/measurements/fanar_trials.py")
    module("m-assess", 2, yL3a, yL3b, ["Assessment", "& Copy Search"],
           ["Each bayt checked as the", "studio checks it; halves", "searched in 24,210 bayts"],
           "git-compare-arrows", Bt, C["blue2"], title="assess_fanar.py and copy_check.py")
    module("m-review", 3, yL3a, yL3b, ["Review", "Pages"],
           ["One page per round: meter,", "rawī and the checker's", "reading; marks compared"],
           "arrow-left-right", (C["amb7"], C["amb1"]), C["amb3"],
           title="tools/handoffs/fanar_review_page.py and compare_friend_marks.py")
    for i, (a, b) in enumerate([(1, 2), (2, 3)]):
        d.arrow(f"a-measure-{i}", [(cols[a] + TW + 0.5, ym3), (cols[b] - 1.2, ym3)], C["teal6"], sw=0.85,
                group=g)

    # between the rows
    d.arrow("a-attempt", [(ccx[1], yL1b + 0.6), (ccx[1], yL2a - 1.2)], C["teal6"], sw=0.85, group=g)
    k.flow_label("l-attempt", 3, C["teal6"], ccx[1] + 4.5, yL1b + 2.6, [flowtxt("each attempt")], group=g)
    d.arrow("a-verdicts", [(ccx[3], yL2a - 0.6), (ccx[3], yL1b + 1.2)], C["teal6"], sw=0.85, group=g)
    k.flow_label("l-verdicts", 4, C["teal6"], ccx[3] - 4.5, yL1b + 2.6, [flowtxt("pass · fail · abstain")],
                 align="right", group=g)

    d.card("records", IX0, yP0, IX1 - IX0, yP1 - yP0,
           [name("Checks & records  ·  tools/check.py runs the tests and every guard before each commit and in CI; "
                 "every number is dated", size=6.6, color=C["blue7"])],
           icon=ibadge("package-check", C["blue7"], C["blue1"], size=10, glyph=7),
           layout="left", halign="left", fill=C["blue0"], stroke=C["blue2"], sw=0.6, rx=3.2, pad=1.5, padx=6,
           gap=5, group=g, title="Problems, decisions, history and hand-offs are checked Markdown files")

    # ------------------------------------------------------------------ kept for a formal study
    g = "study"
    k.section("sec-study", RX0, yB0 + 5.5, "Kept for a formal study", C["ink3"], group=g)
    UY0, UY1 = ySec0, yL2b
    d.band("study", RX0, UY0, RX1 - RX0, UY1 - UY0, fill=C["slate0"], stroke=C["rule"], sw=0.7, rx=4.5,
           dash=(2.6, 1.8), group=g, title="Built, tested and not used by the studio (D-0034)")
    d.card("study-head", RX0 + 6, UY0 + 6, RX1 - RX0 - 12, 18,
           [name("Built, not used by the studio"), desc("the formal study's reference (D-0034)", size=6.3)],
           icon=ibadge("graduation-cap", C["ink3"], C["slate1"], size=16, glyph=10.5), layout="left",
           halign="left", fill=None, stroke=None, pad=0, gap=5, group=g)
    d.band("study-rule", RX0 + 6, UY0 + 28, RX1 - RX0 - 12, 0.5, fill=C["rule"], rx=0, group=g)
    parts = [("arabic-poetry CLI", "data, verify, select, generate, train, …"),
             ("Strict verifier profile", "passes only when every reading agrees"),
             ("Qwen3 Base with LoRA", "the study's generators (D-0013)"),
             ("Sealed pools & artifact store", "inputs by digest, manifested outputs"),
             ("Kaggle T4×2 notebooks", "device test and vocalization survey")]
    for i, (t, dd) in enumerate(parts):
        yy = UY0 + 34.0 + i * 24.5
        d.dot(f"study-b{i}", RX0 + 9.2, yy + 4.1, 1.05, C["ink4"], group=g)
        d.label(f"study-{i}", RX0 + 13.5, yy, [name(t, size=6.7, color=C["ink2"]), desc(dd, size=6.2)], group=g)
    d.label("study-note", RX0 + 9, UY1 - 13.5,
            [desc("Its design: docs/design; its figure: Git history.", size=6.0, color=C["ink4"])],
            w=RX1 - RX0 - 18, group=g)

    # ------------------------------------------------------------------ the friend's pages and marks
    g = "people"
    k.section("sec-people", RX0, yL3lab, "People in the loop", C["amb7"], group=g)
    PY0, PY1 = yL3a, yP1
    d.band("people", RX0, PY0, RX1 - RX0, PY1 - PY0, fill=C["amb0"], stroke=C["amb3"], sw=0.7, rx=4.5, group=g,
           title="No formal panels in the personal project (D-0034)")
    folk = [("user-round", "Yahia", "uses the studio, keeps the real", "verse, relays pages and marks"),
            ("user-round", "A friend who knows ʿarūḍ", "marks each bayt's meter and rawī,", "an informal check")]
    for i, (ic, t, d1, d2) in enumerate(folk):
        yy = PY0 + 6 + i * 31.0
        d.card(f"person-{i}", RX0 + 6, yy, RX1 - RX0 - 12, 26, [name(t, size=7.0), desc(d1, size=6.2),
                                                               desc(d2, size=6.2)],
               icon=ibadge(ic, C["amb7"], C["amb1"], size=15, glyph=9.8, round_=True), layout="left",
               halign="left", valign="top", fill=None, stroke=None, pad=0, gap=5, group=g)
        if i == 0:
            d.band("people-rule", RX0 + 6, yy + 28.5, RX1 - RX0 - 12, 0.5, fill=C["amb2"], rx=0, group=g)
    d.label("people-note", RX0 + 9, PY1 - 13.5,
            [desc("Personal project: no formal panels (D-0034).", size=6.0, color=C["ink4"])],
            w=RX1 - RX0 - 18, group=g)
    BY0, BY1 = ym3 - 20, ym3 + 20
    d.card("pages", BRK0, BY0, BRK1 - BRK0, BY1 - BY0,
           [name("Review", size=7.2, color=C["amb7"]), desc("pages", size=6.3, color=C["amb7"], weight=500),
            desc("HTML · JSON", size=6.0, color=C["ink4"])],
           fill=C["amb1"], stroke=C["amb6"], sw=0.8, rx=20, pad=1, gap=0, group=g,
           title="A page made for the friend goes out; his marks come back as JSON")
    yu, yd = ym3 - 6, ym3 + 6
    d.arrow("a-pages-1", [(IX1 + 0.5, yu), (BRK0 - 1.2, yu)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-pages-2", [(BRK1 + 0.5, yu), (RX0 - 1.2, yu)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-marks-1", [(RX0 - 0.5, yd), (BRK1 + 1.2, yd)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-marks-2", [(BRK0 - 0.5, yd), (IX1 + 1.2, yd)], C["amb6"], sw=0.9, dash=dash, group=g)
    gx = (BX1 + RX0) / 2
    k.flow_label("l-pages", 6, C["amb6"], gx, BY0 - 10.5, [flowtxt("each round", size=6.3)], align="center",
                 group=g)
    k.flow_label("l-marks", 7, C["amb6"], gx, BY1 + 2.4, [flowtxt("his marks", size=6.3)], align="center",
                 group=g)

    # ------------------------------------------------------------------ real verse, on Yahia's computer
    g = "store"
    xdb = ccx[0]
    d.arrow("a-real", [(xdb, yDB0 - 0.6), (xdb, yB1 + 1.2)], C["blue6"], sw=0.9, group=g,
            title="Real verse is read where it lives, on Yahia's computer")
    k.flow_label("l-real", 8, C["blue6"], xdb + 5, yB1 + 2.0, [flowtxt("real verse, read where it lives")],
                 group=g)
    DBX1 = 291.0
    d.band("store", BX0, yDB0, DBX1 - BX0, yDB1 - yDB0, fill=C["blue0"], stroke=C["blue3"], sw=0.7, rx=4.5,
           group=g, title="Classical poems, public domain, kept out of Git; only counts are committed")
    d.card("store-head", BX0 + 6, yDB0 + 11, 84, 15, [name("Real verse")],
           icon=ibadge("database", C["blue7"], C["blue1"], size=15, glyph=10), layout="left", halign="left",
           fill=None, stroke=None, pad=0, gap=4.5, group=g)
    d.label("store-desc", BX0 + 6, yDB0 + 32,
            [desc("on Yahia's computer,", size=6.3), desc("out of Git: only", size=6.3),
             desc("counts are committed", size=6.3)], group=g)
    recs = ["Wikisource, 23 Dec", "prime bank: first bayts", "1,005 poems, 24,210 bayts",
            "copy guard: every half", "classical, public domain", "meter test: 451 poems",
            "Shawqi: 5 poems", "rawī test: 688 poems"]
    gx0 = BX0 + 97
    colw = (DBX1 - 6 - gx0) / 2
    for i, t in enumerate(recs):
        r, c = divmod(i, 2)
        yy = yDB0 + 12.0 + r * 13.0
        xx = gx0 + c * (colw + 6)
        d.band(f"rec-key-{i}", xx, yy + 2.35, 3.0, 3.0, fill=C["blue3"], rx=0.6, group=g)
        d.label(f"rec-{i}", xx + 5.4, yy, [desc(t, size=6.3, color=C["ink2"])], w=colw - 5.4 - 6 * c, group=g)
    d.band("rec-divider", gx0 - 6.5, yDB0 + 7, 0.5, yDB1 - yDB0 - 14, fill=C["blue2"], rx=0, group=g)

    # ------------------------------------------------------------------ inset: one bayt, four attempts
    g = "one-bayt"
    SX0, SX1 = 303.0, 529.0
    SY0, SY1 = yR4, yDB1
    d.band("bayt-inset", SX0, SY0, SX1 - SX0, SY1 - SY0, fill=C["teal0"], stroke=C["teal3"], sw=0.6, rx=4.5,
           group=g, title="How the chooser kept one bayt in the committed run of 24 December 2026")
    d.label("bayt-title", SX0 + 7, SY0 + 5.5, [caps("One bayt, four attempts", C["teal7"], size=5.9)], group=g)
    d.label("bayt-request", SX0 + 7, SY0 + 14.0,
            [desc("Request 07, draw 2: الكامل · rawī ع · four bayts; its first bayt", size=6.0,
                  color=C["ink3"])], group=g)
    tries = [("attempt 1", "passes, a copy", C["amb7"], C["amb0"], C["amb3"]),
             ("attempt 2", "fails meter", C["rose7"], C["rose0"], C["rose3"]),
             ("attempt 3", "fails meter", C["rose7"], C["rose0"], C["rose3"]),
             ("attempt 4", "passes both", C["emer7"], C["emer0"], C["emer3"])]
    sw_, sg = 49.0, 5.0
    sx = SX0 + 7
    sy = SY0 + 24.5
    rights = []
    for i, (t, st, col, fill, stroke) in enumerate(tries):
        x = sx + i * (sw_ + sg)
        d.card(f"try-{i}", x, sy, sw_, 19, [name(t, size=6.4, color=C["ink"]), desc(st, size=5.9, color=col,
                                                                                 weight=500)],
               fill=fill, stroke=stroke, sw=0.6, rx=3, pad=1, gap=0, group=g)
        rights.append(x + sw_)
    d.badge("pick-k", rights[3] - 1.5, sy + 1.5, "K", C["emer6"], r=3.6, group=g)
    d.badge("pick-c", rights[0] - 1.5, sy + 1.5, "C", C["amb6"], r=3.6, group=g)
    ly = sy + 23.5
    d.badge("line-k-n", SX0 + 10.6, ly + 3.8, "K", C["emer6"], r=3.6, group=g)
    d.label("line-k", SX0 + 17, ly, [flowtxt("Kept: passes in the poem's family on a new rhyme word; tries stop",
                                             size=6.1, color=C["emer7"])], w=SX1 - SX0 - 24, group=g)
    ly2 = ly + 9.4
    d.badge("line-c-n", SX0 + 10.6, ly2 + 3.8, "C", C["amb6"], r=3.6, group=g)
    d.label("line-c", SX0 + 17, ly2, [flowtxt("Its ʿajuz repeats real verse, so it ranks last (P-0060)",
                                              size=6.1, color=C["amb7"])], w=SX1 - SX0 - 24, group=g)
    d.label("bayt-foot", SX0 + 7, ly2 + 10.4,
            [desc("The checker's verdicts as the chooser saw them, in the run of 24 Dec.", size=5.9,
                  color=C["ink4"])], w=SX1 - SX0 - 14, group=g)

    # ------------------------------------------------------------------ legend
    g = "legend"
    LX0, LY0, LY1 = RX0, yR4, yDB1
    d.band("legend", LX0, LY0, RX1 - LX0, LY1 - LY0, fill=None, stroke=C["rule"], sw=0.5, rx=4, group=g)
    rows = [("Request and answer", C["navy2"], None),
            ("Pinned input", C["vio6"], None),
            ("Data flow in the package", C["teal6"], None),
            ("Pages and marks", C["amb6"], dash),
            ("Real verse, read in place", C["blue6"], None)]
    step = 9.6
    top = LY0 + (LY1 - LY0 - 6 * step) / 2 + 1.0
    for i, (t, col, dsh) in enumerate(rows):
        yy = top + i * step
        d.arrow(f"lg-{i}", [(LX0 + 7, yy + 3.9), (LX0 + 23, yy + 3.9)], col, sw=0.85, dash=dsh, group=g)
        d.label(f"lg-t{i}", LX0 + 27, yy, [desc(t, size=6.2, color=C["ink2"])], group=g)
    yy = top + 5 * step
    d.badge("lg-badge", LX0 + 15, yy + 3.9, 1, C["ink3"], r=3.7, group=g)
    d.label("lg-t5", LX0 + 27, yy, [desc("Numbered key flows", size=6.2, color=C["ink2"])], group=g)

    # ------------------------------------------------------------------ footnote
    fy = yDB1 + 6.5
    d.label("footnote", 10, fy,
            [desc("As of 24 December 2026. A pass is strong evidence and a fail weak, and on the chooser's bayts "
                  "the checker still passes some readings no reader would choose (P-0066, open).", size=6.0,
                  color=C["ink4"])], group="footnote")
    d.H = fy + 7.4 + 8.0
    return d
