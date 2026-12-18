"""Builds the Aerial Needs logo family as SVG paths (no font needed to view).
Usage: python3 logo.py BOLD_FONT LIGHT_FONT OUTDIR
Brand font is Jost (assets/fonts/jost-var.woff2, OFL)."""
import sys, os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

AMBER, MAG, LIGHT, BG = "#FAAF40", "#AC2067", "#D9D9DE", "#121212"

def load(path, wght=None):
    f = TTFont(path)
    if wght is not None and "fvar" in f:
        from fontTools.varLib.instancer import instantiateVariableFont
        f = instantiateVariableFont(f, {"wght": wght})
    return f

def word(font, text, size, track_em):
    """Return (path_d, width, height) for text at size px, origin top-left of cap height."""
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    upm = font["head"].unitsPerEm; s = size / upm
    cap = getattr(font["OS/2"], "sCapHeight", 0) or upm * 0.7
    pen = SVGPathPen(gs); x = 0; names = [cmap[ord(c)] for c in text]
    for i, n in enumerate(names):
        tp = TransformPen(pen, (s, 0, 0, -s, x, cap * s))
        gs[n].draw(tp)
        x += hmtx[n][0] * s + (track_em * size if i < len(names) - 1 else 0)
    # trim side bearings using real bounds
    bp = BoundsPen(gs); xx = 0
    for i, n in enumerate(names):
        gs[n].draw(TransformPen(bp, (1, 0, 0, 1, xx / s, 0)))
        xx += hmtx[n][0] * s + (track_em * size if i < len(names) - 1 else 0)
    xmin, _, xmax, _ = bp.bounds
    return pen.getCommands(), xmin * s, xmax * s, cap * s

def g(d, dx, dy, fill):
    return f'<path transform="translate({dx:.2f} {dy:.2f})" fill="{fill}" d="{d}"/>'

def svg(w, h, body, title, bg=None):
    r = f'<rect width="{w:.0f}" height="{h:.0f}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{r}{body}</svg>\n')

def main(bold_path, light_path, out):
    os.makedirs(out, exist_ok=True)
    B, Lt = load(bold_path, 700), load(light_path, 300)
    pad = 8
    for variant, (ca, cr, cn) in {"color": (AMBER, MAG, LIGHT), "white": ("#FFF",) * 3, "black": ("#111",) * 3}.items():
        # stacked (matches the current logo): AERIAL / rule / NEEDS, same width
        da, ax0, ax1, ah = word(B, "AERIAL", 100, 0.02)
        wa = ax1 - ax0
        # fit NEEDS tracking so it matches AERIAL's width
        lo, hi = 0.0, 1.5
        for _ in range(40):
            mid = (lo + hi) / 2; _, n0, n1, _ = word(Lt, "NEEDS", 64, mid)
            lo, hi = (mid, hi) if n1 - n0 < wa else (lo, mid)
        dn, nx0, nx1, nh = word(Lt, "NEEDS", 64, lo)
        rule_y = pad + ah + 14; ny = rule_y + 6 + 16
        W, H = wa + 2 * pad, ny + nh + pad
        body = g(da, pad - ax0, pad, ca) + f'<rect x="{pad}" y="{rule_y:.2f}" width="{wa:.2f}" height="6" fill="{cr}"/>' + g(dn, pad - nx0, ny, cn)
        open(f"{out}/logo-stacked-{variant}.svg", "w").write(svg(W, H, body, "Aerial Needs"))
        # horizontal: AERIAL NEEDS on one line
        da2, a0, a1, ah2 = word(B, "AERIAL", 100, 0.02)
        dn2, b0, b1, bh2 = word(Lt, "NEEDS", 100, 0.12)
        gap = 34; W2 = (a1 - a0) + gap + (b1 - b0) + 2 * pad; H2 = ah2 + 2 * pad
        body2 = g(da2, pad - a0, pad, ca) + g(dn2, pad + (a1 - a0) + gap - b0, pad, cn)
        open(f"{out}/logo-horizontal-{variant}.svg", "w").write(svg(W2, H2, body2, "Aerial Needs"))
        # submark: A over rule, N light
        dA, A0, A1, Ah = word(B, "A", 100, 0); dN, N0, N1, Nh = word(Lt, "N", 100, 0)
        gap3 = 10; W3 = (A1 - A0) + gap3 + (N1 - N0) + 2 * pad; H3 = Ah + 2 * pad + 14
        body3 = (g(dA, pad - A0, pad, ca) + g(dN, pad + (A1 - A0) + gap3 - N0, pad, cn)
                 + f'<rect x="{pad}" y="{pad + Ah + 8:.2f}" width="{W3 - 2 * pad:.2f}" height="6" fill="{cr}"/>')
        open(f"{out}/submark-{variant}.svg", "w").write(svg(W3, H3, body3, "Aerial Needs"))
    # favicon: bold amber A with the magenta rule, readable at 16 px
    dA, A0, A1, Ah = word(B, "A", 46, 0); w = A1 - A0; x0 = (64 - w) / 2; y0 = (64 - Ah - 9) / 2
    fav = (f'<rect width="64" height="64" rx="14" fill="{BG}"/>' + g(dA, x0 - A0, y0, AMBER)
           + f'<rect x="{x0:.2f}" y="{y0 + Ah + 4:.2f}" width="{w:.2f}" height="5" fill="{MAG}"/>')
    open(f"{out}/favicon.svg", "w").write(svg(64, 64, fav, "Aerial Needs"))

if __name__ == "__main__":
    main(*sys.argv[1:4])
