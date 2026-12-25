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
# the five images of request 03, first draw, in docs/measurements/2026-12-24-claude-alone-3.json
FIVE = ("دلو في بئر القرية يعود بوجه الطفل", "تنور الأم ورغيف الفجر", "طائرة ورقية أفلت خيطها فوق السنابل",
        "شجرة التوت والاسم المنقوش على ساقها", "لقاء الشيخ بطفولته على عتبة الدار")
ON_TEAL = "#D2E6E7"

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
                "In the studio, the model a person chooses writes five unlike poems on a subject they type, with full tashkīl, and "
                "Khalīl's rule-based verifier weighs every bayt's meter and rawī in those marks. The model may be Claude, GPT, "
                "Gemini, one behind OpenRouter or any server that speaks OpenAI's form, or a free one on the person's own computer; "
                "each is asked the same through one of four doors. Fanar-2-Diwan writes there too, one bayt at a time after a real "
                "first bayt, and the studio keeps the best of its attempts. Trials, real verse and a friend's marks measure the result.")
    d.background = S["ground"]
    k = Kit(d)
    y0 = draw_header(d, "Khalīl · Arabic Poetry Research Platform",
                     "What runs today: the model you choose writes five poems, and a rule-based verifier weighs every bayt",
                     [("Any model writes", "#FFFFFF", S["teal"],
                       "Claude, GPT, Gemini, any model behind OpenRouter or a server that speaks OpenAI's form, or a free one on the "
                       "person's own computer (D-0058)"),
                      ("All 16 meters", S["ink2"], S["score"],
                       "Poems of 2 to 6 bayts in every classical meter and seven short forms (D-0055), and of 2 to 8 with Fanar in "
                       "الطويل or الكامل, on the rawī letters ب د ر س ع ل م ن. Verse a person pastes is weighed in every meter too (D-0054)."),
                      ("As of 25 Dec 2026", S["teal"], S["teal_tint"], "The system as committed on 25 December 2026")],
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
    ySec0, ySec1 = yB0 + 19, yB0 + 49
    yL1lab = yB0 + 59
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
    d.card("researcher", 10, y1a, 50, y1b - y1a, [name("You", size=7.0)],
           icon=tile("user-round", size=19, glyph=11, round_=True), fill=None, stroke=None, pad=0.5, gap=3.5,
           group=g, title="Asks for a poem on the studio page")
    FX0, FX1 = 74.0, 452.0
    d.band("request", FX0, y1a, FX1 - FX0, y1b - y1a, fill=S["stone"], rx=9, group=g,
           title="The studio's request panel (D-0039), in miniature")
    d.label("request-title", FX0 + 9, y1a + 6, [name("Poem request", size=7.4)], group=g)
    d.label("request-url", FX1 - 9, y1a + 7, [desc("the studio page · 127.0.0.1:8765", size=6.0)], halign="right",
            group=g)
    yl, yc, hc = y1a + 20, y1a + 28.5, 13.0
    letters = list("نملعسردب")
    lw, lg = 9.6, 1.5
    widths = [63.0, 70.0, 42.0, len(letters) * lw + (len(letters) - 1) * lg, 29.0, 37.0]
    gapc = (FX1 - FX0 - 18 - sum(widths)) / (len(widths) - 1)
    x = FX0 + 9
    k.heading("lab-poet", x, yl, "Poet", size=5.9, group=g)
    d.card("poet", x, yc, widths[0], hc, [Line("Claude", Style(6.8, 500, S["ink"], lh=7.4))], fill=S["surface"], stroke=S["field"], sw=0.6,
           rx=4, pad=0, padx=4, halign="left", group=g, title="One of the poets the studio was started with, and any of the models its service has that day (D-0058, D-0060)")
    d.glyph("poet-list", x + widths[0] - 8.0, yc + (hc - 5.0) / 2, Icon("chevron-down", 5.0, S["teal"]), group=g)
    x += widths[0] + gapc
    k.heading("lab-subject", x, yl, "Subject", size=5.9, group=g)
    d.card("subject", x, yc, widths[1], hc, [verse("ذكرى الطفولة في القرية", size=7.0, color=S["ink"])], fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=4, pad=0, padx=4, group=g, title="Typed by the person, in his own words (D-0052)")
    x += widths[1] + gapc
    k.heading("lab-meter", x, yl, "Meter", size=5.9, group=g)
    d.card("meter", x, yc, widths[2], hc, [verse("الطويل", size=7.4, color=S["ink"])], fill=S["surface"], stroke=S["field"], sw=0.6,
           rx=4, pad=0, padx=4, group=g, title="One of the sixteen meters or of seven short forms, from a list (D-0055)")
    d.glyph("meter-list", x + 4.0, yc + (hc - 5.0) / 2, Icon("chevron-down", 5.0, S["teal"]), group=g)
    x += widths[2] + gapc
    k.heading("lab-rawi", x, yl, "Rawī", size=5.9, group=g)
    for i, t in enumerate(letters):
        on = t == "د"
        d.card(f"letter-{i}", x + i * (lw + lg), yc, lw, hc, [verse(t, size=7.6, color="#FFFFFF" if on else S["ink"])],
               fill=S["teal"] if on else S["surface"], stroke=None if on else S["field"], sw=0.6, rx=3, pad=0,
               group=g)
    x += widths[3] + gapc
    k.heading("lab-bayts", x, yl, "Bayts", size=5.9, group=g)
    d.card("stepper", x, yc, widths[4], hc, [name("4", size=6.8)], fill=S["surface"], stroke=S["field"], sw=0.6,
           rx=4, pad=0, group=g)
    d.glyph("stepper-less", x + 3.5, yc + (hc - 5.0) / 2, Icon("minus", 5.0, S["teal"]), group=g)
    d.glyph("stepper-more", x + widths[4] - 8.5, yc + (hc - 5.0) / 2, Icon("plus", 5.0, S["teal"]), group=g)
    x += widths[4] + gapc
    d.card("write", x, yc, widths[5], hc, [name("Write", size=6.5, color="#FFFFFF")],
           icon=Icon("pen-line", 5.6, "#FFFFFF"), layout="left", fill=S["teal"], rx=4.5, pad=0, padx=6, gap=3.0,
           group=g, title="The studio's primary button")
    d.arrow("a-researcher", [(60 + 1.5, (y1a + y1b) / 2 - 2), (FX0 - 1.2, (y1a + y1b) / 2 - 2)], S["muted"],
            sw=0.75, group=g, title="The person fills in the request")

    ysm = (ySec0 + ySec1) / 2
    # ------------------------------------------------------------------ the package: studio and verifier
    g = "core"
    d.band("core", BX0, yB0, BX1 - BX0, yB1 - yB0, fill=S["stone"], rx=11, group=g,
           title="The arabic_poetry Python package: the studio and the verifier")
    d.label("sec-core", IX0, yB0 + 6.5, [name("Studio & verifier", size=8.0)], group=g)
    d.label("core-sub", IX1, yB0 + 7.4,
            [desc("arabic_poetry package · Python · needs PyYAML, and Anthropic's package for Claude", size=6.2)], halign="right",
            group=g)
    xq, xa = 132.0, 206.0                # between the panel's two header labels
    d.arrow("a-request", [(xq, y1b + 0.6), (xq, ySec0 - 1.2)], S["ink"], sw=0.95, group=g,
            title="The request goes to the studio server")
    k.flow_label("l-request", 1, S["ink"], xq - 4.5, y1b + 3.6, [flowtxt("request")], align="right",
                 group=g)
    d.arrow("a-answer", [(xa, ySec0 - 0.6), (xa, y1b + 1.2)], S["ink"], sw=0.95, group=g,
            title="The poem and its verdicts come back to the page")
    k.flow_label("l-answer", 6, S["ink"], xa + 4.5, y1b + 3.6,
                 [flowtxt("five poems with tashkīl, verdicts and feet")], group=g)
    d.card("server", IX0, ySec0, cols[3] - TG - IX0, ySec1 - ySec0,
           [name("Studio server  ›  standard-library HTTP on 127.0.0.1, one request at a time", size=6.8),
            desc("checks each request before any work and asks every model in the same tested words;", size=6.3),
            desc("counts what each answer cost, stops a session at $10, and keeps the keys to itself", size=6.3)],
           icon=tile("square-terminal", size=15, glyph=9.6), layout="left", halign="left", fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=7, pad=2, padx=6, gap=5.5, group=g,
           title="python -m arabic_poetry.studio (D-0039, D-0052), generation/poet.py")
    d.card("doors", cols[3], ySec0, TW, ySec1 - ySec0,
           [name("Model doors", size=6.9, color="#FFFFFF"), desc("Anthropic · OpenAI", size=6.3, color=ON_TEAL),
            desc("Google · Ollama", size=6.3, color=ON_TEAL)],
           icon=tile("door-open", color="#FFFFFF", fill=S["teal_dark"], size=15, glyph=9.6), layout="left", halign="left", fill=S["teal"],
           stroke=None, rx=7, pad=2, padx=6, gap=5, group=g,
           title="generation/doors.py (D-0058): one request in the form each service takes; a field it refuses is said another way")
    d.arrow("a-doors", [(cols[3] - TG + 0.5, ysm), (cols[3] - 1.2, ysm)], FLOW, sw=0.85, group=g)

    k.heading("sec-write", IX0, yL1lab, "Write & choose", group=g)
    k.pill("write-status", IX0 + 56.0, yL1lab - 1.3, "Fanar writes here", S["unc"], S["unc_tint"], h=10.0, padx=5, size=6.0,
           group=g, title="--model fanar (D-0039, D-0058)")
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
           ["Meter in the poem's family,", "rawī, a new rhyme word,", "no half of known verse"], "list-ordered",
           key=True, title="D-0041: a model's poem passes when every bayt does; of Fanar's attempts the best is kept, "
                           "and copies rank last")
    for i, (a, b) in enumerate([(0, 1), (1, 2), (2, 3)]):
        d.arrow(f"a-write-{i}", [(cols[a] + TW + 0.5, ym1), (cols[b] - 1.2, ym1)], FLOW, sw=0.85, group=g)
    yLoop = yL1a - 6.0
    d.arrow("a-loop", [(ccx[3], yL1a - 0.6), (ccx[3], yLoop), (ccx[1], yLoop), (ccx[1], yL1a - 1.2)],
            FLOW, sw=0.85, group=g, title="Another attempt at the same bayt, or the next bayt")
    d.label("l-loop", ccx[2], yLoop - 8.6,
            [flowtxt("Fanar: next attempt, up to four, then the next bayt", size=6.3)],
            halign="center", group=g)

    # row 2: the verifier, as the studio runs it (personal profile, D-0036)
    module("m-profile", 0, yL2a, yL2b, ["Personal", "Profile"],
           ["A bayt passes when one", "reading true to its marks", "scans (D-0036)"], "file-text",
           title="configs/verification/personal-two-meter.yaml")
    module("m-read", 1, yL2a, yL2b, ["Word", "Readings"],
           ["The model's marks as it", "wrote them; bare text by", "CAMeL Tools and CATT"], "scan-text",
           title="D-0027, D-0040, D-0043")
    module("m-prosody", 2, yL2a, yL2b, ["Prosodic", "Writing"],
           ["Each reading as it is", "scanned: ṣila, tanwīn,", "waṣl, the article's lām"], "scroll-text")
    hh = (yL2b - yL2a - 4) / 2
    x3 = cols[3]
    for j, (t, sub, tip) in enumerate([("Meter scan · ʿarūḍ", "البحور الستة عشر",
                                        "Each half against the feet, ʿarūḍ and ḍarb of its meter, any of the sixteen or their "
                                        "short forms (D-0054, D-0055)"),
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
           ["451 Wikisource poems by", "16 poets, and unseen", "bayts in 14 meters"], "badge-check",
           title="docs/measurements/2026-12-24-verifier-typed-text.md and 2026-12-24-all-meters.md")
    module("m-trials", 1, yL3a, yL3b, ["Studio", "Trials"],
           ["265 poems by Claude and", "Fanar's 96 bayts, by the", "studio's own rule"], "chart-column",
           title="tools/llm/claude_variety.py, claude_meters.py and tools/measurements/fanar_trials.py")
    module("m-assess", 2, yL3a, yL3b, ["Assessment", "& Copy Search"],
           ["Each bayt checked as the", "studio checks it; halves", "searched in 24,210 bayts"],
           "git-compare-arrows", title="assess_fanar.py and copy_check.py")
    module("m-review", 3, yL3a, yL3b, ["Review", "Pages"],
           ["One page per round: two", "poems side by side, never", "saying which is which"],
           "arrow-left-right", tint=(S["saffron"], S["saffron_tint"]),
           title="tools/handoffs/ab_review_page.py and unlike_review_page.py; scored by rules written before the marks")
    for i, (a, b) in enumerate([(1, 2), (2, 3)]):
        d.arrow(f"a-measure-{i}", [(cols[a] + TW + 0.5, ym3), (cols[b] - 1.2, ym3)], FLOW, sw=0.85, group=g)

    # between the rows
    d.arrow("a-attempt", [(ccx[1], yL1b + 0.6), (ccx[1], yL2a - 1.2)], FLOW, sw=0.85, group=g)
    k.flow_label("l-attempt", 4, FLOW, ccx[1] + 4.5, yL1b + 2.8, [flowtxt("each bayt, whoever wrote it")], group=g)
    d.arrow("a-verdicts", [(ccx[3], yL2a - 0.6), (ccx[3], yL1b + 1.2)], FLOW, sw=0.85, group=g)
    k.flow_label("l-verdicts", 5, FLOW, ccx[3] - 4.5, yL1b + 2.8, [flowtxt("pass · fail · abstain")],
                 align="right", group=g)

    d.card("records", IX0, yP0, IX1 - IX0, yP1 - yP0,
           [name("Checks & records  ·  tools/check.py runs the tests and every guard before each commit and in CI; "
                 "every number is dated", size=6.5, color=S["ink2"])],
           icon=tile("package-check", size=10, glyph=6.8), layout="left", halign="left", fill=S["surface"],
           stroke=S["field"], sw=0.6, rx=6, pad=1.5, padx=6, gap=5, group=g,
           title="Problems, decisions, history and hand-offs are checked Markdown files")

    # ------------------------------------------------------------------ the poet: any model (D-0052, D-0058)
    g = "models"
    k.heading("sec-models", RX0, yS, "The poet", group=g)
    k.pill("models-status", RX1, yS - 1.3, "any model you choose", S["teal"], S["teal_tint"], h=10.0, padx=5, size=6.0,
           align="right", group=g, title="--model, once, or several times to choose on the page (D-0058)")
    CY0, CY1 = y1a, yL1b
    d.band("models", RX0, CY0, RX1 - RX0, CY1 - CY0, fill=S["surface"], stroke=S["teal"], sw=0.8, rx=9, group=g,
           title="configs/external/models.yaml knows the services; each says itself which models it has (D-0060)")
    d.card("models-head", RX0 + 7, CY0 + 7, RX1 - RX0 - 14, 18,
           [name("Every model it has today"), desc("new or old, from its service's own list", size=6.3)],
           icon=tile("pen-line", size=16, glyph=10.4), layout="left", halign="left", fill=None, stroke=None, pad=0,
           gap=5, group=g)
    rows = [("With a key of your own", "key-round",
             [("Claude", "Anthropic"), ("GPT", "OpenAI"), ("Gemini", "Google"), ("Any other", "OpenRouter, or a server")]),
            ("On your computer, free", "laptop",
             [("Open models", "Ollama, LM Studio, vLLM"), ("Fanar-2-Diwan", "for Arabic poems")])]
    yy = CY0 + 31.0
    for i, (head, icon, items) in enumerate(rows):
        d.band(f"models-rule{i}", RX0 + 7, yy, RX1 - RX0 - 14, 0.6, fill=S["rule"], rx=0, group=g)
        d.glyph(f"models-i{i}", RX0 + 9, yy + 5.0, Icon(icon, 7.4, S["teal"]), group=g)
        d.label(f"models-h{i}", RX0 + 20, yy + 4.6, [name(head, size=6.7, color=S["ink2"])], group=g)
        yy += 16.0
        for j, (who, where) in enumerate(items):
            d.dot(f"models-{i}{j}", RX0 + 12.7, yy + 4.0, 1.1, S["teal"], group=g)
            d.label(f"models-{i}{j}-who", RX0 + 20, yy, [name(who, size=6.5, color=S["ink"])], group=g)
            d.label(f"models-{i}{j}-where", RX1 - 9, yy + 0.2, [desc(where, size=6.2)], halign="right", group=g)
            yy += 12.6
        yy += 4.4
    EY = CY1 - 36.0
    d.band("models-evidence", RX0 + 6, EY, RX1 - RX0 - 12, CY1 - EY - 6, fill=S["teal_tint"], rx=6, group=g,
           title="docs/measurements/2026-12-24-claude-alone-3.md, 2026-12-24-claude-meters-1.md and 2026-12-24-any-model.md")
    d.label("models-measured", RX0 + 12, EY + 4.0,
            [name("Weighed by the same verifier", size=6.5, color=S["teal"]), desc("Claude Opus 5.6: 265 of 265 poems pass", size=6.2),
             desc("Qwen3 4B: 0 of 20. GPT, Gemini: not tried", size=6.2)], w=RX1 - RX0 - 24, group=g)
    gxc = (BX1 + RX0) / 2
    d.arrow("a-ask", [(IX1 + 0.5, ysm), (RX0 - 1.2, ysm)], S["ink"], sw=0.95, group=g,
            title="The subject, meter, rawī and length, and the images already shown for the subject")
    d.arrow("a-poems", [(RX0 - 0.5, ym1), (IX1 + 1.2, ym1)], S["ink"], sw=0.95, group=g,
            title="Five poems; each bayt goes to the verifier in the model's own marks")
    k.flow_label("l-ask", 2, S["ink"], gxc + 1, ysm + 3.0, [flowtxt("the same words,", size=6.3), flowtxt("used images", size=6.3)], align="center", group=g)
    k.flow_label("l-poems", 3, S["ink"], gxc + 1, ym1 + 3.0, [flowtxt("five poems,", size=6.3), flowtxt("full tashkīl", size=6.3)], align="center", group=g)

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
    folk = [("Yahia", "uses the studio with his own key,", "relays pages and marks"),
            ("A friend who knows ʿarūḍ", "marks mistakes, picks the better", "poem; informal")]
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
    k.flow_label("l-pages", 7, S["saffron"], gx, BY0 - 10.5, [flowtxt("each round", size=6.3)], align="center",
                 group=g)
    k.flow_label("l-marks", 8, S["saffron"], gx, BY1 + 2.4, [flowtxt("his marks", size=6.3)], align="center",
                 group=g)

    # ------------------------------------------------------------------ real verse, on Yahia's computer
    g = "store"
    xdb = ccx[0]
    d.arrow("a-real", [(xdb, yDB0 - 0.6), (xdb, yB1 + 1.2)], S["muted"], sw=0.9, group=g,
            title="Real verse is read where it lives, on Yahia's computer")
    k.flow_label("l-real", 9, S["muted"], xdb + 5, yB1 + 2.4, [flowtxt("real verse, read where it lives")],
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

    # ------------------------------------------------------------------ inset: one subject, five poems
    g = "five-poems"
    SX0, SX1 = 303.0, 529.0
    SY0, SY1 = yR4, yDB1
    d.band("five-card", SX0, SY0, SX1 - SX0, SY1 - SY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=10, group=g,
           title="The answer to request 03 in the committed run of D-0051 (24 December 2026)")
    d.label("five-title", SX0 + 9, SY0 + 6.5, [name("One subject, five poems", size=8.0)], group=g)
    d.label("five-meta", SX1 - 9, SY0 + 8.2, [desc("الطويل · rawī د · four bayts each", size=6.0)], halign="right", group=g)
    d.band("five-rule", SX0 + 9, SY0 + 19.5, SX1 - SX0 - 18, 0.6, fill=S["rule"], rx=0, group=g)
    rh, top = 10.6, SY0 + 22.6
    for i, image in enumerate(FIVE):
        yy, opened = top + i * rh, i == 3
        if opened:
            d.band("open-row", SX0 + 5, yy, SX1 - SX0 - 10, rh, fill=S["saffron_tint"], rx=5, group=g,
                   title="The poem the person opens, highlighted as the studio highlights it")
        d.label(f"five-{i}", SX1 - 21, yy + 0.4, [verse(image, size=7.2, color=S["ink"])], halign="right", group=g)
        d.badge(f"five-n{i}", SX1 - 13, yy + rh / 2, i + 1, S["saffron"] if opened else S["unc"], r=3.7, group=g)
        x = SX0 + 9
        for j, v in enumerate(("meter 4/4", "rawī 4/4")):
            x += k.pill(f"five-{i}-v{j}", x, yy + 1.0, v, "#FFFFFF", S["teal"], h=8.6, padx=3.6, size=5.9,
                        icon=Icon("check", 4.6, "#FFFFFF"), group=g) + 2.5
    d.label("five-foot", SX0 + 9, top + 5 * rh + 2.6,
            [desc("By Claude Opus 5.6. Asked again, a model is told to avoid these images.", size=5.9)], w=SX1 - SX0 - 18, group=g)

    # ------------------------------------------------------------------ legend
    g = "legend"
    LX0, LY0, LY1 = RX0, yR4, yDB1
    d.band("legend", LX0, LY0, RX1 - LX0, LY1 - LY0, fill=S["surface"], stroke=S["line"], sw=0.7, rx=9, group=g)
    d.label("legend-title", LX0 + 9, LY0 + 7, [name("Legend", size=7.0, color=S["ink2"])], group=g)
    rows = [("Request and answer", S["ink"], None, 0.95),
            ("Data flow in the package", FLOW, None, 0.85),
            ("Input from outside the package", S["muted"], None, 0.85),
            ("Through Yahia: pages and marks", S["saffron"], dash, 0.9)]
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
            [desc("As of 25 December 2026. A pass is strong evidence. A fail on real verse is weaker: the verifier misreads or "
                  "cannot read about one bayt in nine. The poems' quality is one reader's word so far.", size=6.0)],
            group="footnote")
    d.H = fy + 7.4 + 8.0
    return d
