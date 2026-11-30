"""Decision Log · print charts for the ADR documents (SVG, Hebrew RTL or English LTR).

Every chart is drawn in *logical* coordinates where x = 0 is where reading starts.
For Hebrew the Canvas mirrors x; text keeps its logical anchor because direction="rtl"
already reads start/end from the right. One drawing serves both languages.
Pure functions: data in, SVG string out. Used by tools/build_docs.py for the PDF (inline SVG)
and, rendered to PNG through Chrome, for the DOCX.
"""
import math, html

INK, INK2, LINE, SOFT = "#17191e", "#565d6a", "#d9d2c6", "#f3efe9"
ACC, SEAL, OKC, WARN, BAD = "#8a2f6f", "#9a6700", "#2b7a3d", "#9a6700", "#b42318"
OPT = {"A": "#b42318", "B": "#0e6e8c", "C": "#2b7a3d", "D": "#6b7280"}
OPT_SOFT = {"A": "#fde4e1", "B": "#dceff5", "C": "#e1f2e4", "D": "#eceef1"}
FONT = "Heebo, Arial, sans-serif"
MONO = "'IBM Plex Mono', Consolas, monospace"


def esc(s):
    return html.escape(str(s), quote=True)


def T(lang, he, en):
    return he if lang == "he" else en


class Canvas:
    def __init__(self, w, h, rtl):
        self.w, self.h, self.rtl, self.out = w, h, rtl, []

    def X(self, x):
        return self.w - x if self.rtl else x

    def rect(self, x, y, w, h, fill, rx=0, stroke="none", sw=1, extra=""):
        x0 = self.X(x + w) if self.rtl else x
        self.out.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" height="{max(h,0):.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def line(self, x1, y1, x2, y2, stroke=LINE, sw=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<line x1="{self.X(x1):.1f}" y1="{y1:.1f}" x2="{self.X(x2):.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round"{d}/>')

    def circle(self, x, y, r, fill, stroke="none", sw=1):
        self.out.append(f'<circle cx="{self.X(x):.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def poly(self, pts, fill="none", stroke=INK, sw=1.5, close=False, dash=None, opacity=1):
        d = " ".join(f"{self.X(x):.1f},{y:.1f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<{tag} points="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" opacity="{opacity}"{da}/>')

    def text(self, x, y, s, size=12, fill=INK, anchor="start", weight=400, mono=False):
        fam = MONO if mono else FONT
        dirn = ' direction="rtl"' if self.rtl and not mono else ""
        a = anchor
        if self.rtl and mono and anchor in ("start", "end"):      # LTR runs in a mirrored canvas: flip the anchor
            a = "end" if anchor == "start" else "start"
        self.out.append(f'<text x="{self.X(x):.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{a}"{dirn}>{esc(s)}</text>')

    def wrap(self, x, y, s, width, size=12, fill=INK, anchor="start", weight=400, lh=1.35):
        avg = size * 0.52
        words, line, lines = str(s).split(), "", []
        for w in words:
            cand = (line + " " + w).strip()
            if len(cand) * avg > width and line:
                lines.append(line); line = w
            else:
                line = cand
        if line: lines.append(line)
        for i, l in enumerate(lines):
            self.text(x, y + i * size * lh, l, size, fill, anchor, weight)
        return y + len(lines) * size * lh

    def svg(self, title=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-label="{esc(title)}" style="direction:ltr">' + "".join(self.out) + "</svg>")


def arc(cx, cy, r, a0, a1, n=40):
    """points on an arc; angles in degrees, 180 = logical start side, 0 = logical end side"""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# ---------------------------------------------------------------- 1. two dials
def dials(lang, D):
    c = Canvas(760, 270, lang == "he")
    for i, d in enumerate(D):
        cx, cy, r = 190 + i * 380, 170, 120
        c.text(cx, 26, d["q"], 15, INK, "middle", 700)
        c.poly(arc(cx, cy, r, 180, 90), stroke="#9fcaa8", sw=20)
        c.poly(arc(cx, cy, r, 90, 0), stroke="#e5c98a", sw=20)
        v = d["start"] + sum(e["d"] for e in d["evidence"])
        ang = 180 - v / 100 * 180
        c.line(cx, cy, cx + (r - 22) * math.cos(math.radians(ang)), cy - (r - 22) * math.sin(math.radians(ang)), INK, 4.5)
        c.circle(cx, cy, 9, INK)
        c.text(cx - r, cy + 26, d["lo"], 12, INK2, "middle")
        c.text(cx + r, cy + 26, d["hi"], 12, INK2, "middle")
        tone = OKC if d["tone"] == "ok" else WARN
        c.rect(cx - 90, 220, 180, 32, "#e1f2e4" if d["tone"] == "ok" else "#fbf0d3", rx=16)
        c.text(cx, 241, d["verdict"], 14, tone, "middle", 700)
    return c.svg(T(lang, "שתי השאלות", "The two questions"))


# ---------------------------------------------------------------- 2. scenario curves, small multiples
def curves(lang, options):
    c = Canvas(760, 330, lang == "he")
    for i, o in enumerate(options):
        col, row = i % 2, i // 2
        x0, y0, w, h = 20 + col * 375, 14 + row * 160, 345, 140
        c.rect(x0, y0, w, h, SOFT, rx=10)
        c.circle(x0 + 22, y0 + 22, 12, OPT[o["key"]])
        c.text(x0 + 22, y0 + 27, o["key"], 13, "#fff", "middle", 800, mono=True)
        c.text(x0 + 42, y0 + 27, o["name"] + " · " + o["tag"], 13, INK, "start", 700)
        lo, hi = 45, 122
        X = lambda k: x0 + 18 + k * (w - 36) / (len(o["curve"]) - 1)
        Y = lambda v: y0 + 44 + (hi - v) / (hi - lo) * (h - 64)
        c.line(x0 + 18, Y(100), x0 + w - 18, Y(100), "#b7ae9f", 1, "4 4")
        pts = [(X(k), Y(v)) for k, v in enumerate(o["curve"]) if v is not None]
        if len(pts) < len(o["curve"]):
            lx = pts[-1][0]
            c.rect(lx + 6, y0 + 40, x0 + w - 18 - lx - 6, h - 58, "#dfdad2", rx=8)
            c.text((lx + x0 + w - 12) / 2, y0 + h / 2 + 18, "?", 34, OPT[o["key"]], "middle", 800)
        c.poly(pts, stroke=OPT[o["key"]], sw=3)
        c.text(x0 + 18, y0 + h - 6, T(lang, "היום", "Today"), 10.5, INK2, "start")
        c.text(x0 + w - 18, y0 + h - 6, T(lang, "כמה שנים קדימה", "A few years on"), 10.5, INK2, "end")
    return c.svg(T(lang, "צורת התרחישים", "Scenario shapes"))


# ---------------------------------------------------------------- 3. score heat map
def heatmap(lang, drivers, keys, names, scores, weights=None):
    rows = len(drivers)
    c = Canvas(760, 50 + rows * 40, lang == "he")
    lx, cw = 230, 112
    for j, k in enumerate(keys):
        x = lx + j * (cw + 8)
        c.rect(x, 8, cw, 28, OPT[k], rx=7)
        c.text(x + cw / 2, 27, k + " · " + names[k], 12, "#fff", "middle", 700)
    for i, d in enumerate(drivers):
        y = 44 + i * 40
        c.text(8, y + 24, f"D{i+1}  {d['name']}", 12.5, INK, "start", 600)
        if weights: c.text(lx - 12, y + 24, "×" + str(weights[d["id"]]), 11, INK2, "end", 600, mono=True)
        for j, k in enumerate(keys):
            s = scores[d["id"]][k][0]; x = lx + j * (cw + 8)
            op = 0.12 + 0.18 * s
            c.rect(x, y, cw, 34, OPT[k], rx=7, extra=f'fill-opacity="{op:.2f}"')
            c.text(x + cw / 2, y + 23, str(s), 15, "#fff" if s >= 4 else INK, "middle", 800, mono=True)
    return c.svg(T(lang, "מפת ציונים", "Score heat map"))


# ---------------------------------------------------------------- 4. weighted totals per weight profile
def profiles(lang, profs, keys, names):
    """profs: [(label, {key: total})]"""
    c = Canvas(760, 40 + len(profs) * 118, lang == "he")
    lx, bw = 150, 520
    for i, (lab, tot) in enumerate(profs):
        y0 = 18 + i * 118
        c.text(8, y0 + 18, lab, 13, INK, "start", 700)
        win = max(tot, key=tot.get)
        for j, k in enumerate(keys):
            y = y0 + 8 + j * 24
            c.rect(lx, y, bw, 16, "#efebe4", rx=8)
            c.rect(lx, y, bw * tot[k] / 100, 16, OPT[k], rx=8, extra=f'fill-opacity="{1 if k == win else .45}"')
            c.text(lx - 8, y + 13, k, 11.5, OPT[k], "end", 800, mono=True)
            c.text(lx + bw * tot[k] / 100 + 8, y + 13, f"{tot[k]:.1f}".rstrip("0").rstrip("."), 11.5, INK, "start", 700 if k == win else 400, mono=True)
        c.line(4, y0 + 108, 756, y0 + 108, LINE, 1)
    return c.svg(T(lang, "ציון משוקלל לפי פרופיל משקלות", "Weighted totals by weight profile"))


# ---------------------------------------------------------------- 5. tipping chart
def tipping(lang, series, tip, a_name, b_name, keys):
    """series: {key: [(p, total)]} with p in 0..100"""
    c = Canvas(760, 300, lang == "he")
    l, r, t, b = 56, 30, 20, 44
    X = lambda p: l + p / 100 * (760 - l - r)
    Y = lambda v: t + (100 - v) / 70 * (300 - t - b)
    for v in (40, 60, 80, 100):
        c.line(l, Y(v), 760 - r, Y(v), "#e6e0d6", 1, "3 4")
        c.text(l - 10, Y(v) + 4, str(v), 11, INK2, "end", mono=True)
    for k in keys:
        main = tip and k in (tip["from"], tip["to"])
        c.poly([(X(p), Y(v)) for p, v in series[k]], stroke=OPT[k], sw=3.2 if main else 2, opacity=1 if main else .4)
        p, v = series[k][-1]
        c.text(X(p) + 8, Y(v) + 4, k, 12, OPT[k], "start", 800, mono=True)
    if tip:
        c.line(X(tip["t"]), t, X(tip["t"]), 300 - b, ACC, 2, "6 5")
        c.text(X(tip["t"]) - 8, t + 14, T(lang, f"היפוך: {tip['t']}%", f"Tipping point: {tip['t']}%"), 12.5, ACC, "end", 700)
    c.text(X(0), 300 - 14, a_name, 12, INK, "start", 700)
    c.text(X(100), 300 - 14, b_name, 12, INK, "end", 700)
    c.text(X(50), 300 - 14, "50%", 11, INK2, "middle", mono=True)
    return c.svg(T(lang, "נקודת ההיפוך", "Tipping point"))


# ---------------------------------------------------------------- 6. weight space shares
def space(lang, shares, keys, names, total):
    c = Canvas(760, 150, lang == "he")
    x = 20; W = 720
    for k in keys + ["tie"]:
        w = W * shares[k] / 100
        if w > 0.2: c.rect(x, 24, w, 34, OPT.get(k, "#c9c2b4"))
        x += w
    for i, k in enumerate(keys + ["tie"]):
        lx = 20 + (i % 3) * 245; ly = 86 + (i // 3) * 26
        c.rect(lx, ly - 10, 12, 12, OPT.get(k, "#c9c2b4"), rx=3)
        lab = (k + " · " + names[k]) if k != "tie" else T(lang, "שוויון", "Tie")
        c.text(lx + 20, ly, f"{lab}: {shares[k]:.2f}%".replace(".00%", "%"), 12, INK, "start", 600)
    c.text(20, 16, T(lang, f"כל {total:,} שילובי המשקלות השלמים 0 עד 5", f"All {total:,} integer weight combinations from 0 to 5"), 11.5, INK2, "start")
    return c.svg(T(lang, "מרחב המשקלות", "Weight space"))


# ---------------------------------------------------------------- 7. butterfly of weights
def butterfly(lang, drivers, wa, wb, la, lb):
    rows = len(drivers)
    c = Canvas(760, 50 + rows * 30, lang == "he")
    mid, half, unit = 380, 90, 52
    c.text(mid - half - 10, 20, la, 13, OPT["B"], "end", 700)
    c.text(mid + half + 10, 20, lb, 13, OPT["A"], "start", 700)
    for i, d in enumerate(drivers):
        y = 36 + i * 30
        c.text(mid, y + 14, d["name"], 11.5, INK, "middle", 600)
        a, b = wa[d["id"]], wb[d["id"]]
        c.rect(mid - half - 6 - a * unit, y + 2, a * unit, 16, OPT["B"], rx=4)
        c.rect(mid + half + 6, y + 2, b * unit, 16, OPT["A"], rx=4)
        c.text(mid - half - 12 - a * unit, y + 15, str(a), 11, OPT["B"], "end", 700, mono=True)
        c.text(mid + half + 12 + b * unit, y + 15, str(b), 11, OPT["A"], "start", 700, mono=True)
    return c.svg(T(lang, "המשקלות של שני ה-ADRs", "Weights behind the two ADRs"))


# ---------------------------------------------------------------- 8. transmission presets
def transmission(lang, rows, bands):
    """rows: [(label, severity)] · bands: [(max, label, colour)]"""
    c = Canvas(760, 70 + len(rows) * 46, lang == "he")
    lx, W = 230, 500
    x0 = lx; prev = 0
    for mx, lab, col in bands:
        mx = min(mx, 100)
        c.rect(lx + prev / 100 * W, 10, (mx - prev) / 100 * W, 20, col)
        c.text(lx + (prev + mx) / 200 * W, 46, lab, 10.5, INK2, "middle")
        prev = mx
    for i, (lab, sev) in enumerate(rows):
        y = 64 + i * 46
        c.text(8, y + 18, lab, 12.5, INK, "start", 700)
        c.rect(lx, y + 4, W, 20, "#efebe4", rx=10)
        col = OKC if sev < 40 else WARN if sev < 70 else BAD
        c.rect(lx, y + 4, W * sev / 100, 20, col, rx=10)
        c.text(lx + W * sev / 100 + 8, y + 19, str(sev), 12, INK, "start", 700, mono=True)
    return c.svg(T(lang, "מודל ההדבקה", "Transmission model"))
