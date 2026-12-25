"""
render.py - turn the layout model into deliverables.

  python3 render.py preview          quick PNG previews in ./_preview
  python3 render.py all               SVG, PDF, PNG, outlined SVG, JSON into ../

Requires: Python 3.10+, fontTools, brotli, uharfbuzz, pikepdf, Pillow, Playwright (Chromium or Chrome) and
poppler-utils (pdftocairo). The fonts are vendored in fonts_latin/ and fonts_ar/. Set CHROME_PATH to use an installed
Chrome instead of Playwright's own Chromium.
"""
import base64
import os
import io
import subprocess
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

from diagram import FONTS, METRICS, render_svg
import views

HERE = Path(__file__).resolve().parent
OUT = HERE.parent


def _woff2_rule(path: Path, family: str, weight: int, text: str, features) -> str:
    font = TTFont(path)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = features
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return ("@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2');}" % (family, weight, b64))


def subset_font_css(d) -> str:
    """@font-face rules with WOFF2 subsets of every font the figure draws with, at every weight it uses, holding the
    characters drawn in that font (as METRICS picks them), so the SVG renders true in browsers. Every layout feature
    is kept, for Arabic joining and marks."""
    used: dict = {}
    for e in d.els:
        texts = [(ln.shown, ln.style.family, ln.style.weight) for ln in e.lines]
        if e.kind == "badge":
            texts.append((e.num, "sans", 700))
        for text, family, weight in texts:
            for f, piece in METRICS.pieces(text, family, weight):
                if f is not None:
                    used.setdefault(f, set()).update(piece)
    rules = []
    for (key, weight), chars in sorted(used.items()):
        family, files = FONTS[key]
        rules.append(_woff2_rule(files[weight], family, weight, "".join(sorted(chars | {" "})), ["*"]))
    return "".join(rules) + "text{font-synthesis:none}"


def page_html(svg: str, w_pt: float, h_pt: float) -> str:
    return ("<!doctype html><html><head><meta charset='utf-8'><style>"
            "@page{size:%.3fpt %.3fpt;margin:0}html,body{margin:0;padding:0;background:#fff}"
            "svg{display:block;width:%.3fpt;height:%.3fpt}</style></head><body>%s</body></html>"
            % (w_pt, h_pt, w_pt, h_pt, svg))


def shoot(pairs, dpi=300, pdf=False):
    """pairs: list of (svg_text, w_pt, h_pt, out_path)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        exe = os.environ.get("CHROME_PATH")
        b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch()
        for svg, w, h, out in pairs:
            scale = dpi / 96.0
            pg = b.new_page(viewport={"width": int(w * 96 / 72) + 1, "height": int(h * 96 / 72) + 1},
                            device_scale_factor=scale)
            pg.set_content(page_html(svg, w, h))
            pg.evaluate("document.fonts.ready")
            if pdf:
                pg.pdf(path=str(out), width=f"{w / 72:.5f}in", height=f"{h / 72:.5f}in", print_background=True,
                       margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            else:
                pg.locator("svg").first.screenshot(path=str(out), omit_background=False)
            pg.close()
        b.close()


def crop_pdf(path: Path, w: float, h: float) -> None:
    """Chromium rounds page sizes to whole CSS pixels; trim the page to the figure exactly."""
    import pikepdf
    with pikepdf.open(path, allow_overwriting_input=True) as pdf:
        for page in pdf.pages:
            x0, y0, x1, y1 = [float(v) for v in page.mediabox]
            box = pikepdf.Array([x0, y1 - h, x0 + w, y1])
            page.mediabox = box
            page.cropbox = box
        pdf.docinfo["/Title"] = "Khalīl, the Arabic Poetry Research Platform: system architecture"
        pdf.docinfo["/Subject"] = "Controllable classical Arabic poetry: generation, verification, selection and evaluation"
        pdf.save(path)


def set_png_dpi(path: Path, dpi: int) -> None:
    from PIL import Image
    im = Image.open(path)
    im.save(path, dpi=(dpi, dpi), optimize=True)


def builds():
    return [("arabic-poetry_architecture_expanded", views.build_expanded(header=True)),
            ("arabic-poetry_architecture_expanded_slide", views.build_expanded(header=False))]


def preview(only=None):
    pv = HERE / "_preview"
    pv.mkdir(exist_ok=True)
    pairs = []
    for name, d in builds():
        if only and only not in name:
            continue
        for w in d.warnings:
            print(f"[{name}] WARN {w}")
        svg = render_svg(d, font_css=subset_font_css(d))
        (pv / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        pairs.append((svg, d.W, d.H, pv / f"{name}.png"))
    shoot(pairs, dpi=220)
    print("previews:", [str(p[3]) for p in pairs])


def all_outputs():
    files = []
    for name, d in builds():
        for w in d.warnings:
            print(f"[{name}] WARN {w}")
        svg = render_svg(d, font_css=subset_font_css(d))
        (OUT / "svg").mkdir(exist_ok=True)
        (OUT / "pdf").mkdir(exist_ok=True)
        (OUT / "png").mkdir(exist_ok=True)
        (OUT / "source" / "layout").mkdir(exist_ok=True, parents=True)
        svg_path = OUT / "svg" / f"{name}.svg"
        svg_path.write_text(svg, encoding="utf-8", newline="\n")
        pdf_path = OUT / "pdf" / f"{name}.pdf"
        png_path = OUT / "png" / f"{name}_600dpi.png"
        shoot([(svg, d.W, d.H, pdf_path)], pdf=True)
        crop_pdf(pdf_path, d.W, d.H)
        shoot([(svg, d.W, d.H, png_path)], dpi=600)
        set_png_dpi(png_path, 600)
        outl = OUT / "svg" / f"{name}_outlined.svg"
        subprocess.run(["pdftocairo", "-svg", str(pdf_path), str(outl)], check=True)
        (OUT / "source" / "layout" / f"{name}.layout.json").write_text(d.to_json(), encoding="utf-8", newline="\n")
        files += [svg_path, outl, pdf_path, png_path]
    for f in files:
        print(f"{f.relative_to(OUT)}  {f.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "preview":
        preview(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        all_outputs()
