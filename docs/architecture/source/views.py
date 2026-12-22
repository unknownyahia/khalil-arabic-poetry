"""
views.py - content and layout of the Khalīl (Arabic Poetry Research Platform) architecture figure.

Edit labels here. Every coordinate is in points; the figure is 700 pt (247 mm) wide,
so it fits an A4 landscape page at 100 %.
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


def draw_header(d: Diagram, title: str, subtitle: str, tag: str, W: float):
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
           sw=0.6, rx=6.25, pad=0, padx=6.5, group=g,
           title="Formal checks cover two classical meters, eight rawī letters and poems of 2 or 4 bayts.")
    rule_y = by + bs + 7.5
    d.band("header-rule", 10, rule_y, W - 20, 0.6, fill=C["rule2"], rx=0, group=g)
    return rule_y + 8.5


# ----------------------------------------------------------------------------- expanded view
def build_expanded(header: bool = True) -> Diagram:
    """Detailed view: A4-landscape page with a header, or a header-less version for slides."""
    W = 700.0
    d = Diagram("arabic-poetry-expanded" if header else "arabic-poetry-expanded-slide", W, 100,
                "Khalīl, the Arabic Poetry Research Platform: system architecture",
                "The research core prepares permitted data, adapts the model, generates one sealed pool of K "
                "candidates per request, verifies and ranks every candidate, and compares selection arms on that "
                "same pool. Blind packets carry served poems to expert reviewers and their ratings back; only "
                "cleared results leave the platform.")
    k = Kit(d)
    y0 = draw_header(d, "Khalīl: Arabic Poetry Research Platform",
                     "Data, adaptation, generation, formal verification, selection and blind evaluation "
                     "around one sealed candidate pool",
                     "Scope: two meters · eight rawī letters", W) if header else 10.0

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
    OX0 = BRK0

    yS = y0
    y1a, y1b = y0 + 11, y0 + 57
    yB0 = y0 + 72
    ySec0, ySec1 = y0 + 90, y0 + 112
    yPr0, yPr1 = y0 + 115, y0 + 131
    yL1lab = y0 + 136
    yL1a, yL1b = y0 + 145, y0 + 201
    yL2lab = y0 + 207
    yL2a, yL2b = y0 + 216, y0 + 272
    yL3lab = y0 + 278
    yL3a, yL3b = y0 + 287, y0 + 343
    yP0, yP1 = y0 + 355, y0 + 369
    yB1 = y0 + 377
    yR4 = y0 + 387                       # bottom row top (inset, legend)
    yDB0, yDB1 = y0 + 393, y0 + 467
    ym1, ym2, ym3 = (yL1a + yL1b) / 2, (yL2a + yL2b) / 2, (yL3a + yL3b) / 2
    dash = (2.4, 1.7)

    # ------------------------------------------------------------------ researcher & CLI
    g = "interface"
    k.section("sec-users", 10, yS, "Researcher & interface", C["blue7"], group=g)
    d.card("researcher", 10, y1a, 50, y1b - y1a, [name("Researcher", size=7.0)],
           icon=ibadge("user-round", C["blue7"], C["blue1"], size=17, glyph=10, round_=True),
           fill=None, stroke=None, pad=0.5, gap=3, group=g,
           title="Runs every study step from the command line")
    FX0, FX1 = 74.0, 452.0
    d.band("cli-frame-bg", FX0, y1a, FX1 - FX0, y1b - y1a, fill="#FFFFFF", rx=5, group=g)
    d.band("cli-bar", FX0, y1a, FX1 - FX0, 11.2, fill=C["blue0"], rx=5, group=g)
    d.band("cli-bar-flat", FX0, y1a + 6.5, FX1 - FX0, 4.7, fill=C["blue0"], rx=0, group=g)
    d.band("cli-bar-rule", FX0, y1a + 10.9, FX1 - FX0, 0.5, fill=C["blue2"], rx=0, group=g)
    d.band("cli-frame", FX0, y1a, FX1 - FX0, y1b - y1a, fill=None, stroke=C["blue3"], sw=0.7, rx=5,
           group=g, title="Terminal")
    for i in range(3):
        d.dot(f"cli-dot-{i}", FX0 + 6.5 + i * 4.6, y1a + 5.6, 1.35, C["blue3"], group=g)
    d.label("cli-label", FX0 + 22, y1a + 1.9, [desc("Terminal · offline · one writer per run", size=6.0,
                                                     color=C["ink4"])], group=g)
    mid = (FX0 + FX1) / 2
    hdr = name("arabic-poetry CLI")
    hw = 11 + 3.5 + hdr.width()
    d.card("cli", mid - hw / 2 - 2, y1a + 14.0, hw + 4, 13, [hdr],
           icon=ibadge("square-terminal", C["blue7"], C["blue1"], size=11, glyph=7.6),
           layout="left", fill=None, stroke=None, pad=1, padx=2, gap=3.5, group=g,
           title="Command-line entry point of the arabic_poetry package")
    chip = (C["blue7"], C["blue0"], C["blue2"])
    cmds = [("data",) + chip, ("baseline",) + chip, ("verify",) + chip, ("select",) + chip,
            ("generate", C["navy"], C["blue1"], C["blue6"]), ("train",) + chip, ("evaluate",) + chip,
            ("report",) + chip]
    ws = [Kit.chip_w(t) for t, *_ in cmds]
    gap = 3.2
    x = mid - (sum(ws) + gap * (len(ws) - 1)) / 2
    for i, ((t, col, fill, stroke), w) in enumerate(zip(cmds, ws)):
        k.chip(f"cmd-{i}", x, y1a + 30.5, t, col, fill, stroke, group=g)
        x += w + gap
    d.arrow("a-researcher", [(60 + 1.5, (y1a + y1b) / 2 - 2), (FX0 - 1.2, (y1a + y1b) / 2 - 2)], C["ink4"],
            sw=0.75, group=g, title="The researcher runs the CLI")

    # ------------------------------------------------------------------ pinned inputs
    g = "inputs"
    k.section("sec-inputs", RX0, yS, "Pinned inputs", C["vio7"], group=g)
    d.card("inputs", RX0, y1a, RX1 - RX0, y1b - y1a,
           [name("Models, tools & corpora"), desc("Qwen3 Base · e5-small · CAMeL Tools", size=6.3),
            desc("permitted corpora and editions", size=6.3)],
           icon=ibadge("package", C["vio7"], C["vio1"], size=15, glyph=9.8), layout="left", halign="left",
           fill=C["vio0"], stroke=C["vio3"], sw=0.7, rx=4.5, pad=4, padx=6, gap=6, group=g,
           title="Model snapshots, tool data and corpora, each pinned by revision and SHA-256")
    XG = 497.0
    yI = (y1a + y1b) / 2
    d.arrow("a-inputs", [(RX0 - 0.5, yI), (XG, yI), (XG, ym1), (IX1 + 1.2, ym1)], C["vio6"], sw=0.85,
            group=g, title="Pinned inputs enter through the source and model registry")
    k.flow_label("l-inputs", 2, C["vio6"], XG + 4.5, yB0 + 22,
                 [flowtxt("pinned", size=6.3), flowtxt("inputs", size=6.3)], group=g)

    # ------------------------------------------------------------------ research core
    g = "core"
    d.band("core", BX0, yB0, BX1 - BX0, yB1 - yB0, fill="#FFFFFF", stroke=C["teal6"], sw=1.0, rx=7, group=g,
           title="Research core: the arabic_poetry Python package")
    k.section("sec-core", IX0, yB0 + 5.5, "Research core · arabic_poetry package", C["teal7"], group=g)
    d.label("core-sub", IX1 + 2, yB0 + 5.9,
            [desc("Python · offline CLI · immutable, manifested runs", size=6.2, color=C["ink4"])],
            halign="right", group=g)
    d.arrow("a-cli", [(ccx[2], y1b + 0.6), (ccx[2], ySec0 - 1.2)], C["navy2"], sw=0.9, group=g)
    k.flow_label("l-cli", 1, C["navy2"], ccx[2] - 4.5, y1b + 3.4,
                 [flowtxt("commands · configs · protocol file")], align="right", group=g)
    d.card("guard", IX0, ySec0, IX1 - IX0, ySec1 - ySec0,
           [name("Preflight guard  ›  schemas, digests, permissions and protocol state", size=6.8, color=C["vio7"]),
            desc("checked before any work: a refused command writes nothing, and final requests open only "
                 "after the freeze", size=6.3, color=C["vio7"])],
           icon=ibadge("shield-check", C["vio7"], C["vio1"], size=13, glyph=8.8),
           layout="left", halign="left", fill=C["vio0"], stroke=C["vio3"], sw=0.6, rx=3.5, pad=2, padx=4.5,
           gap=5, group=g, title="Every command passes this guard before it reads or writes anything")
    pname = name("Study protocol  ›", size=6.7, color=C["teal7"])
    d.card("protocol", IX0, yPr0, IX1 - IX0, yPr1 - yPr0, [pname],
           icon=ibadge("milestone", C["teal7"], C["teal1"], size=10, glyph=7),
           layout="left", halign="left", fill=C["teal0"], stroke=C["teal3"], sw=0.6, rx=3.2, pad=1.5, padx=6,
           gap=5, group=g, title="Each phase is frozen, with its digests, before its data is opened")
    x = IX0 + 6 + 10 + 5 + pname.width() + 5
    steps = ["Qualification", "Pilot", "Bridge", "Final test", "Analysis", "Release"]
    for i, t in enumerate(steps):
        final = t == "Final test"
        w = k.chip(f"step-{i}", x, yPr0 + 3.2, t, C["navy"] if final else C["teal7"],
                   C["teal1"] if final else "#FFFFFF", C["teal6"] if final else C["teal3"],
                   weight=600 if final else 500, group=g)
        x += w
        if i < len(steps) - 1:
            d.label(f"step-sep-{i}", x + 2.2, yPr0 + 3.6, [desc("›", size=6.6, color=C["ink4"])], group=g)
            x += 8.2
    d.label("protocol-note", IX1 - 6, yPr0 + 4.0,
            [desc("frozen before its data opens", size=6.2, color=C["teal7"])], halign="right", group=g)

    k.section("sec-data", IX0, yL1lab, "Data & adaptation", C["blue7"], group=g)
    k.section("sec-gen", IX0, yL2lab, "Generate & select", C["teal7"], group=g)
    k.section("sec-eval", IX0, yL3lab, "Verify & evaluate", C["emer7"], group=g)
    d.band("interfaces-zone", cols[3] - 3.5, yL2lab - 2.5, TW + 7, yL3b + 3.5 - (yL2lab - 2.5),
           fill=None, stroke=C["teal3"], sw=0.6, rx=4.5, dash=(2.2, 1.6), group=g)
    d.label("sec-interfaces", ccx[3], yL2lab - 0.2, [caps("Interfaces", C["teal7"], size=5.9)],
            halign="center", group=g)

    def module(id, col, ya, yb, title_lines, desc_lines, icon, tint, stroke, fill="#FFFFFF", sw=0.6,
               icon_fill=None, icon_color=None, title=""):
        ic, i_fill = tint
        x = cols[col]
        d.band(id, x, ya, TW, yb - ya, fill=fill, stroke=stroke, sw=sw, rx=4, group=g, title=title)
        d.card(f"{id}-head", x + 5, ya + 5, TW - 10, 18, [name(t) for t in title_lines],
               icon=ibadge(icon, icon_color or ic, icon_fill or i_fill, size=14, glyph=9.4), layout="left",
               halign="left", fill=None, stroke=None, pad=0, gap=4.5, group=g)
        d.label(f"{id}-desc", x + 5, ya + 27.5, [desc(t, size=6.3) for t in desc_lines], w=TW - 10, group=g)

    Bt = (C["blue7"], C["blue1"])
    T = (C["teal7"], C["teal1"])
    E = (C["emer7"], C["emer1"])
    # row 1: data flows right to left, from the registry to adaptation
    module("m-registry", 3, yL1a, yL1b, ["Source & Model", "Registry"],
           ["Pinned corpora, editions", "and model snapshots, each", "with its permitted uses"], "library", Bt,
           C["blue2"], title="Every source and model is registered with its revision, digests and permitted uses")
    module("m-prepare", 2, yL1a, yL1b, ["Corpus", "Preparation"],
           ["Adapters and quarantine;", "canonical and matching", "text; meter, rawī labels"], "scroll-text",
           Bt, C["blue2"])
    module("m-split", 1, yL1a, yL1b, ["Clusters", "& Split"],
           ["Near-duplicate clusters;", "train, validation, test", "and held-out poets"], "split", Bt, C["blue2"])
    module("m-lora", 0, yL1a, yL1b, ["LoRA", "Adaptation"],
           ["Trains on the train split", "with approved subjects;", "checkpoints, exact resume"],
           "graduation-cap", Bt, C["blue2"])
    for i, (a, b) in enumerate([(3, 2), (2, 1), (1, 0)]):
        d.arrow(f"a-data-{i}", [(cols[a] - 0.5, ym1), (cols[b] + TW + 1.2, ym1)], C["teal6"], sw=0.85, group=g)
    # row 2: generation, the sealed pool and the selection arms
    module("m-generate", 0, yL2a, yL2b, ["Candidate", "Generation"],
           ["Qwen3 base or adapted;", "K seeded slots under one", "token and time budget"], "sparkles", T,
           C["teal2"])
    module("m-pool", 1, yL2a, yL2b, ["Sealed", "Candidate Pool"],
           ["Immutable record of all K", "slots; every selection arm", "reads this same pool"], "lock", T,
           C["teal7"], fill=C["teal0"], sw=1.0, icon_fill=C["teal7"], icon_color="#FFFFFF",
           title="Once sealed, a pool never changes; all arms are compared on it")
    module("m-select", 2, yL2a, yL2b, ["Selection", "Arms"],
           ["Likelihood, verified,", "random, single draw", "and ablations"], "git-compare-arrows", T,
           C["teal2"])
    module("m-exchange", 3, yL2a, yL2b, ["Review", "Exchange"],
           ["Exports blind items;", "imports ratings, labels", "and adjudications"], "arrow-left-right", T,
           C["teal2"])
    for i, (a, b) in enumerate([(0, 1), (1, 2), (2, 3)]):
        d.arrow(f"a-gen-{i}", [(cols[a] + TW + 0.5, ym2), (cols[b] - 1.2, ym2)], C["teal6"], sw=0.85, group=g)
    # row 3: verification, ranking and scoring
    module("m-qualify", 0, yL3a, yL3b, ["Verifier", "Qualification"],
           ["Expert-labelled displays", "gate each meter and check", "before the verifier is used"],
           "badge-check", E, C["emer2"])
    module("m-verify", 1, yL3a, yL3b, ["Formal", "Verifier"],
           ["Format, CAMeL readings,", "meter and rawī; abstains", "when readings disagree"], "scan-text", E,
           C["emer2"], title="A check passes or fails only when every plausible reading agrees")
    module("m-rank", 2, yL3a, yL3b, ["Subject Ranker", "& Copy Gate"],
           ["E5 cosine ranks eligible", "candidates; blocks copies", "of training poems"], "list-ordered", E,
           C["emer2"])
    module("m-score", 3, yL3a, yL3b, ["Scoring, Report", "& Release"],
           ["Joint outcome, bootstrap,", "decision rows C1–C6;", "releases cleared text only"],
           "chart-column", T, C["teal2"])
    for i, (a, b) in enumerate([(0, 1), (1, 2)]):
        d.arrow(f"a-eval-{i}", [(cols[a] + TW + 0.5, ym3), (cols[b] - 1.2, ym3)], C["teal6"], sw=0.85, group=g)

    # vertical links between rows
    xc = cols[0] + TW - 10
    d.arrow("a-checkpoint", [(xc, yL1b + 0.6), (xc, yL2a - 1.2)], C["teal6"], sw=0.85, group=g)
    k.flow_label("l-checkpoint", 3, C["teal6"], xc + 4.5, yL1b + 2.6, [flowtxt("adapted checkpoint")], group=g)
    d.arrow("a-candidates", [(ccx[1], yL2b + 0.6), (ccx[1], yL3a - 1.2)], C["teal6"], sw=0.85, group=g)
    k.flow_label("l-candidates", 4, C["teal6"], ccx[1] + 4.5, yL2b + 2.6, [flowtxt("every candidate")],
                 group=g)
    d.arrow("a-eligibility", [(ccx[2], yL3a - 0.6), (ccx[2], yL2b + 1.2)], C["teal6"], sw=0.85, group=g)
    d.label("l-eligibility", ccx[2] + 4.5, yL2b + 2.6, [flowtxt("eligible + score")], group=g)
    d.arrow("a-ratings", [(ccx[3], yL2b + 0.6), (ccx[3], yL3a - 1.2)], C["teal6"], sw=0.85, group=g)
    d.label("l-ratings", ccx[3] + 4.5, yL2b + 2.6, [flowtxt("sealed ratings")], group=g)

    d.card("artifact-layer", IX0, yP0, IX1 - IX0, yP1 - yP0,
           [name("Artifact layer  ·  modules read inputs by digest and publish atomically, each package with "
                 "its manifest", size=6.6, color=C["blue7"])],
           icon=ibadge("archive", C["blue7"], C["blue1"], size=10, glyph=7),
           layout="left", halign="left", fill=C["blue0"], stroke=C["blue2"], sw=0.6, rx=3.2, pad=1.5, padx=6,
           gap=5, group=g)

    # ------------------------------------------------------------------ blind packets + people
    g = "people"
    k.section("sec-people", RX0, yB0 + 5.5, "People in the loop", C["amb7"], group=g)
    UY0, UY1 = ySec0, yL2b
    d.band("people", RX0, UY0, RX1 - RX0, UY1 - UY0, fill=C["amb0"], stroke=C["amb3"], sw=0.7, rx=4.5, group=g,
           title="Independent expert roles")
    d.card("people-head", RX0 + 6, UY0 + 6, RX1 - RX0 - 12, 18,
           [name("Expert reviewers"), desc("independent, blind to model and arm", size=6.3)],
           icon=ibadge("users-round", C["amb7"], C["amb1"], size=16, glyph=10.5), layout="left", halign="left",
           fill=None, stroke=None, pad=0, gap=5, group=g)
    d.band("people-rule", RX0 + 6, UY0 + 28, RX1 - RX0 - 12, 0.5, fill=C["amb2"], rx=0, group=g)
    roles = [("Prosodist", "signs off the meter and rawī rules"),
             ("Prosody readers", "two blind formal labels per poem"),
             ("Adjudicator", "resolves reader disagreements"),
             ("Literary raters", "subject and quality scores, 1–5"),
             ("Prompt custodian", "writes and holds the final requests")]
    for i, (t, dd) in enumerate(roles):
        yy = UY0 + 34.0 + i * 26.0
        d.dot(f"role-b{i}", RX0 + 9.2, yy + 4.1, 1.05, C["amb6"], group=g)
        d.label(f"role-{i}", RX0 + 13.5, yy, [name(t, size=6.7, color=C["ink"]), desc(dd, size=6.2)], group=g)
    d.label("people-note", RX0 + 9, UY1 - 13.5,
            [desc("Rule authors never read qualification items.", size=6.0, color=C["ink4"])], group=g)
    BY0, BY1 = ym2 - 20, ym2 + 20
    d.card("packets", BRK0, BY0, BRK1 - BRK0, BY1 - BY0,
           [name("Blind", size=7.2, color=C["amb7"]), desc("packets", size=6.3, color=C["amb7"], weight=500),
            desc("export · import", size=6.0, color=C["ink4"])],
           fill=C["amb1"], stroke=C["amb6"], sw=0.8, rx=20, pad=1, gap=0, group=g,
           title="Blind review packets: served poems out, ratings and labels back")
    yu, yd = ym2 - 6, ym2 + 6
    d.arrow("a-items-1", [(IX1 + 0.5, yu), (BRK0 - 1.2, yu)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-items-2", [(BRK1 + 0.5, yu), (RX0 - 1.2, yu)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-ratings-1", [(RX0 - 0.5, yd), (BRK1 + 1.2, yd)], C["amb6"], sw=0.9, dash=dash, group=g)
    d.arrow("a-ratings-2", [(BRK0 - 0.5, yd), (IX1 + 1.2, yd)], C["amb6"], sw=0.9, dash=dash, group=g)
    gx = (BX1 + RX0) / 2
    k.flow_label("l-items", 5, C["amb6"], gx, BY0 - 10.5, [flowtxt("blind items", size=6.3)], align="center",
                 group=g)
    k.flow_label("l-ratings-in", 6, C["amb6"], gx, BY1 + 2.4, [flowtxt("ratings · labels", size=6.3)],
                 align="center", group=g)

    # ------------------------------------------------------------------ outputs
    g = "outputs"
    k.section("sec-outputs", OX0, yL3lab, "Outputs", C["blue7"], group=g)
    OY0, OY1 = yL3a, yP1
    d.band("outputs", OX0, OY0, RX1 - OX0, OY1 - OY0, fill="#FFFFFF", stroke=C["blue3"], sw=0.7, rx=4.5,
           group=g, title="Results that leave the platform")
    outs = [("file-text", "Study report", "decision rows, OC table, rater agreement"),
            ("package-check", "Release bundle", "code, configs, manifests, permitted adapters"),
            ("globe", "Controlled demo", "HTTP API; cleared poems only")]
    for i, (ic, t, dd) in enumerate(outs):
        yy = OY0 + 6 + i * 26.0
        d.card(f"out-{i}", OX0 + 6, yy, RX1 - OX0 - 12, 17, [name(t), desc(dd, size=6.3)],
               icon=ibadge(ic, C["blue7"], C["blue1"], size=15, glyph=10), layout="left", halign="left",
               fill=None, stroke=None, pad=0, gap=5, group=g)
        if i < len(outs) - 1:
            d.band(f"out-rule-{i}", OX0 + 6, yy + 21.5, RX1 - OX0 - 12, 0.5, fill=C["blue2"], rx=0, group=g)
    d.arrow("a-results", [(IX1 + 0.5, ym3), (OX0 - 1.2, ym3)], C["teal6"], sw=0.9, group=g)
    d.badge("l-results-n", (IX1 + 3.5 + OX0) / 2 + 1.5, ym3 - 7.4, 7, C["teal6"], r=4.2, group=g)

    # ------------------------------------------------------------------ artifact store
    g = "store"
    xdb = ccx[1]
    d.arrow("a-store", [(xdb, yP1 + 1.2), (xdb, yDB0 - 1.2)], C["blue6"], sw=0.9, head_start=True, group=g)
    k.flow_label("l-store", 8, C["blue6"], xdb + 5, yB1 + 2.6, [flowtxt("read by digest · publish atomically")],
                 group=g)
    DBX1 = 291.0
    d.band("store", BX0, yDB0, DBX1 - BX0, yDB1 - yDB0, fill=C["blue0"], stroke=C["blue3"], sw=0.7, rx=4.5,
           group=g, title="Artifact store: immutable files with manifests")
    d.card("store-head", BX0 + 6, yDB0 + 11, 84, 15, [name("Artifact store")],
           icon=ibadge("database", C["blue7"], C["blue1"], size=15, glyph=10), layout="left", halign="left",
           fill=None, stroke=None, pad=0, gap=4.5, group=g)
    d.label("store-desc", BX0 + 6, yDB0 + 32,
            [desc("immutable files with", size=6.3), desc("SHA-256 manifests:", size=6.3),
             desc("JSON, JSONL, SQLite,", size=6.3), desc("model weights", size=6.3)], group=g)
    recs = ["sources & corpus records", "clusters & splits", "request sets & schedules", "sealed pools & slots",
            "verification reports", "selections & timings", "checkpoints & logs", "ratings & adjudications",
            "scores & decision rows", "clearances & indexes"]
    gx0 = BX0 + 97
    colw = (DBX1 - 6 - gx0) / 2
    for i, t in enumerate(recs):
        r, c = divmod(i, 2)
        yy = yDB0 + 12.0 + r * 10.4
        xx = gx0 + c * colw
        d.band(f"rec-key-{i}", xx, yy + 2.35, 3.0, 3.0, fill=C["blue3"], rx=0.6, group=g)
        d.label(f"rec-{i}", xx + 5.4, yy, [desc(t, size=6.3, color=C["ink2"])], group=g)
    d.band("rec-divider", gx0 - 6.5, yDB0 + 7, 0.5, yDB1 - yDB0 - 14, fill=C["blue2"], rx=0, group=g)

    # ------------------------------------------------------------------ inset: one pool, two selectors
    g = "same-pool"
    SX0, SX1 = 303.0, 529.0
    SY0, SY1 = yR4, yDB1
    d.band("pool-inset", SX0, SY0, SX1 - SX0, SY1 - SY0, fill=C["teal0"], stroke=C["teal3"], sw=0.6, rx=4.5,
           group=g, title="Selection arms are compared on the same sealed pool")
    d.label("pool-title", SX0 + 7, SY0 + 5.5, [caps("One sealed pool, two selectors", C["teal7"], size=5.9)],
            group=g)
    d.label("pool-request", SX0 + 7, SY0 + 14.0,
            [desc("Request: meter الطويل · rawī ب · two bayts · K = 4 candidates", size=6.0, color=C["ink3"])],
            group=g)
    slots = [("slot 0", "eligible", C["emer7"], C["emer0"], C["emer3"]),
             ("slot 1", "fails meter", C["rose7"], C["rose0"], C["rose3"]),
             ("slot 2", "uncertain", C["amb7"], C["amb0"], C["amb3"]),
             ("slot 3", "eligible", C["emer7"], C["emer0"], C["emer3"])]
    sw_, sg = 49.0, 5.0
    sx = SX0 + 7
    sy = SY0 + 24.5
    centers = []
    for i, (t, st, col, fill, stroke) in enumerate(slots):
        x = sx + i * (sw_ + sg)
        d.card(f"slot-{i}", x, sy, sw_, 19, [name(t, size=6.4, color=C["ink"]), desc(st, size=5.9, color=col,
                                                                                   weight=500)],
               fill=fill, stroke=stroke, sw=0.6, rx=3, pad=1, gap=0, group=g)
        centers.append(x + sw_)
    d.badge("pick-v", centers[0] - 1.5, sy + 1.5, "V", C["emer6"], r=3.6, group=g)
    d.badge("pick-l", centers[1] - 1.5, sy + 1.5, "L", C["navy2"], r=3.6, group=g)
    ly = sy + 23.5
    d.badge("line-v-n", SX0 + 10.6, ly + 3.8, "V", C["emer6"], r=3.6, group=g)
    d.label("line-v", SX0 + 17, ly, [flowtxt("Verified arm serves slot 0: best subject score among eligible",
                                             size=6.1, color=C["emer7"])], group=g)
    ly2 = ly + 9.4
    d.badge("line-l-n", SX0 + 10.6, ly2 + 3.8, "L", C["navy2"], r=3.6, group=g)
    d.label("line-l", SX0 + 17, ly2, [flowtxt("Likelihood arm serves slot 1: highest mean log-probability",
                                              size=6.1, color=C["navy2"])], group=g)
    d.label("pool-foot", SX0 + 7, ly2 + 10.4,
            [desc("Both served poems go to the same blind panel and are paired per request.", size=5.9,
                  color=C["ink4"])], group=g)

    # ------------------------------------------------------------------ legend
    g = "legend"
    LX0, LY0, LY1 = RX0, yR4, yDB1
    d.band("legend", LX0, LY0, RX1 - LX0, LY1 - LY0, fill=None, stroke=C["rule"], sw=0.5, rx=4, group=g)
    rows = [("CLI command", C["navy2"], None, False),
            ("Pinned input", C["vio6"], None, False),
            ("Module data flow", C["teal6"], None, False),
            ("Blind packet exchange", C["amb6"], dash, False),
            ("Artifact read / publish", C["blue6"], None, True)]
    step = 9.6
    top = LY0 + (LY1 - LY0 - 6 * step) / 2 + 1.0
    for i, (t, col, dsh, both) in enumerate(rows):
        yy = top + i * step
        d.arrow(f"lg-{i}", [(LX0 + 7, yy + 3.9), (LX0 + 23, yy + 3.9)], col, sw=0.85, dash=dsh,
                head_start=both, group=g)
        d.label(f"lg-t{i}", LX0 + 27, yy, [desc(t, size=6.2, color=C["ink2"])], group=g)
    yy = top + 5 * step
    d.badge("lg-badge", LX0 + 15, yy + 3.9, 1, C["ink3"], r=3.7, group=g)
    d.label("lg-t5", LX0 + 27, yy, [desc("Numbered key flows", size=6.2, color=C["ink2"])], group=g)

    # ------------------------------------------------------------------ footnote
    fy = yDB1 + 6.5
    d.label("footnote", 10, fy,
            [desc("Formal checks cover two meters, الطويل and الكامل, eight rawī letters and poems of 2 or 4 "
                  "bayts. The verifier runs only in scopes that passed expert qualification, and the demo shows a "
                  "poem only after originality clearance.", size=6.0, color=C["ink4"])], group="footnote")
    d.H = fy + 7.4 + 8.0
    return d
