#!/usr/bin/env python3
"""Decision Log · visual + behaviour check.

Usage:  python3 tools/check.py [--url http://localhost:8765/] [--item <ID>] [--out shots/] [--no-file] [--quick]
        --quick: item page only, http, light, both widths (for debugging)

For every page (home, about, item) × width (1280, 390) × theme (light, dark), over http AND file://:
  full-page screenshot; fails on horizontal page scroll, elements outside the viewport, console errors/warnings,
  page errors and failed requests. On the item page it drives every interactive component (see drive_item).
Plus a file:// navigation test (home → card → item → home → about) and a check that every download link exists.
Needs: pip install playwright, and Chrome/Chromium (uses /usr/bin/google-chrome if present).
"""
import sys, json, pathlib, shutil
from playwright.sync_api import sync_playwright

args = sys.argv[1:]
def opt(k, d): return args[args.index(k) + 1] if k in args else d
URL = opt("--url", "http://localhost:8765/")
ITEM = opt("--item", None)
OUT = pathlib.Path(opt("--out", "shots")); OUT.mkdir(parents=True, exist_ok=True)
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
ROOT = pathlib.Path(__file__).resolve().parent.parent
pages = [("home", "index.html"), ("about", "about.html")]
if ITEM: pages.append(("item", f"items/{ITEM}/index.html"))
bases = [("http", URL)]
if "--no-file" not in args: bases.append(("file", ROOT.as_uri() + "/"))
problems, report = [], []

def drive_item(pg, ok):
    d = pg.evaluate("window.DESK_ITEM")
    pg.wait_for_selector(".frow button", timeout=8000)
    # glossary popover: opens, has a title, Escape closes
    pg.locator(".term").first.click(); pg.wait_for_selector(".term-pop", timeout=2000)
    assert pg.locator(".term-pop h4").inner_text().strip(); pg.keyboard.press("Escape")
    assert pg.locator(".term-pop").count() == 0; ok.append("term-popover")
    # hook lines appear one after another
    pg.wait_for_timeout(3600); assert pg.locator(".hook li.on").count() == len(d["hero"]["lines"]) and pg.locator(".hook-q.on").count() == 1; ok.append("hook")
    # MADR anatomy: a field shows its detail
    pg.locator(".frow button").nth(3).click()
    assert d["primer"]["fields"][3]["he"] in pg.locator(".fdetail h3").inner_text(); ok.append("madr-anatomy")
    # dials: every evidence lights up and the verdict shows
    pg.locator(".dials").scroll_into_view_if_needed(); pg.wait_for_timeout(5600)
    n_ev = sum(len(x["evidence"]) for x in d["questions"]["dials"])
    assert pg.locator(".ev li.on").count() == n_ev and pg.locator(".dial .vd.on").count() == len(d["questions"]["dials"])
    pg.locator(".replay").click(); pg.wait_for_timeout(200); assert pg.locator(".ev li.on").count() < n_ev; ok.append("dials")
    # drivers: one card per driver, score strips animate
    pg.locator(".drivers").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    assert pg.locator(".drv").count() == len(d["drivers"]) and pg.locator(".drivers.go").count() == 1; ok.append("drivers")
    # transmission machine: presets move the meter into the right band
    pg.locator(".presets .chip").nth(1).click(); txt = pg.locator(".meter .res b").inner_text()
    assert "1873" in txt and "bad" in pg.locator(".meter .res").get_attribute("class")
    pg.locator(".presets .chip").nth(0).click(); assert pg.locator(".meter .res").get_attribute("class").endswith("ok")
    pg.locator(".tg").last.locator("button").nth(1).click(); assert "warn" in pg.locator(".meter .res").get_attribute("class"); ok.append("machine")
    assert pg.locator(".opt").count() == len(d["options"]); ok.append("options")
    # matrix: personas set the weights, the winner follows; heat cell explains itself; tipping slider; weight space
    pg.locator(".person .use").nth(1).click(); assert pg.locator(".res-row.win.oA").count() == 1
    pg.locator(".person .use").nth(2).click(); assert pg.locator(".res-row.win.oC").count() == 1
    pg.locator(".person .use").nth(0).click(); assert pg.locator(".res-row.win.oB").count() == 1
    pg.locator(".heat button").nth(13).click(); assert len(pg.locator(".reason").inner_text()) > 20
    pg.locator(".sl input").nth(0).fill("0"); pg.locator(".sl input").nth(0).dispatch_event("input")
    assert pg.locator(".sl output").nth(0).inner_text() == "0"
    pg.locator(".tipctl input").fill("100"); pg.locator(".tipctl input").dispatch_event("input"); assert pg.locator(".res-row.win.oA").count() == 1
    pg.locator(".tipctl input").fill("0"); pg.locator(".tipctl input").dispatch_event("input"); assert pg.locator(".res-row.win.oB").count() == 1
    pg.locator(".space").scroll_into_view_if_needed(); pg.wait_for_selector(".space .stack", timeout=8000); ok.append("matrix")
    # tripwires: a decoy does not flip the record, two real wires do
    wires = pg.locator(".wire input")
    pg.locator(".wire.dec input").first.check(); assert "accepted" in pg.locator(".board .stamp").inner_text().lower()
    assert pg.locator(".wire.dec .wd").first.is_visible()
    wires.nth(0).check(); assert "superseded" in pg.locator(".board .stamp").inner_text().lower()
    wires.nth(0).uncheck(); pg.locator(".wire.dec input").first.uncheck(); assert "accepted" in pg.locator(".board .stamp").inner_text().lower(); ok.append("tripwires")
    # counter-ADR: butterfly rows and diff lines
    assert pg.locator(".bf-row").count() == len(d["drivers"]) and pg.locator(".dline").count() >= len(d["counter"]["diff"]); ok.append("counter")
    # choose: each pick shows four verdict boxes
    for i in range(len(d["options"])):
        pg.locator(".pick").nth(i).click(); assert pg.locator(".vbox").count() == 4
    ok.append("choose")
    # rebuild: flash cards reveal, quiz marks the right answer
    pg.locator(".flash").first.click(); assert pg.locator(".flash").first.get_attribute("aria-pressed") == "true"
    pg.locator(".cards-ctl .btn").first.click(); assert pg.locator(".flash .a.hide").count() == 0
    q = d["rebuild"]["quiz"][0]; pg.locator(".qz").first.locator(".os button").nth(q["a"]).click()
    assert pg.locator(".qz").first.locator(".right").count() == 1 and pg.locator(".qz .why").first.is_visible(); ok.append("rebuild")
    assert pg.locator(".lesson").count() == len(d["takeaways"]); ok.append("lessons")

def watch(pg):
    errs = []
    pg.on("console", lambda m, e=errs: e.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda x, e=errs: e.append(f"pageerror: {x}"))
    pg.on("requestfailed", lambda r, e=errs: e.append(f"requestfailed: {r.url}") if "goatcounter" not in r.url else None)
    return errs

OUTSIDE_JS = """() => { const vw = document.documentElement.clientWidth, out = [];
    document.querySelectorAll('body *').forEach(el => { const r = el.getBoundingClientRect();
      if (r.width && (r.right > vw + 1 || r.left < -1) && getComputedStyle(el).position !== 'fixed') {
        let p = el, clipped = false; while ((p = p.parentElement)) { const o = getComputedStyle(p).overflowX; if (o === 'hidden' || o === 'auto' || o === 'scroll') { clipped = p !== document.body && p !== document.documentElement; if (clipped) break; } }
        if (!clipped) out.push(el.tagName + '.' + el.className + ' ' + Math.round(r.left) + '→' + Math.round(r.right)); } }); return out.slice(0, 5); }"""

def check_page(b, proto, base, name, path, w, h, theme):
    tag = f"{proto}-{name}-{w}-{theme}"
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, color_scheme=theme, is_mobile=w < 500, has_touch=w < 500)
    pg = ctx.new_page(); errs = watch(pg)
    pg.goto(base + path, wait_until="load"); pg.wait_for_timeout(600)
    if pg.evaluate("document.documentElement.getAttribute('data-theme')") != theme: errs.append("theme not applied")
    passed = []
    if name == "home" and pg.locator(".icard").count() == 0: errs.append("gallery is empty")
    if name == "item":
        try: drive_item(pg, passed)
        except Exception as ex:
            import traceback; tb = traceback.extract_tb(ex.__traceback__)[-1]
            errs.append(f"interaction failed after {passed[-1] if passed else 'start'} (line {tb.lineno}: {tb.line}): {str(ex).splitlines()[0] if str(ex) else type(ex).__name__}")
        hh = pg.evaluate("document.body.scrollHeight")
        for y in range(0, hh, 800): pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(40)
        pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(300)
    over = pg.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - document.documentElement.clientWidth")
    wide = pg.evaluate(OUTSIDE_JS)
    pg.screenshot(path=str(OUT / f"{tag}.png"), full_page=True)
    if over > 0: errs.append(f"horizontal scroll: {over}px")
    if wide: errs.append(f"elements outside viewport: {wide}")
    ctx.close()
    return tag, passed, errs

def check_file_navigation(b):
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page(); errs = watch(pg)
    try:
        pg.goto(ROOT.as_uri() + "/index.html"); pg.wait_for_selector(".icard", timeout=5000)
        pg.locator(".icard").first.click(); pg.wait_for_selector(".frow button", timeout=8000)
        if not pg.url.startswith("file://") or not pg.url.endswith("/index.html"): errs.append(f"card went to {pg.url}")
        pg.locator(".site-header .brand").click(); pg.wait_for_selector(".icard", timeout=5000)
        pg.locator(".nav a", has_text="אודות").click(); pg.wait_for_selector("h1", timeout=5000)
        if not pg.url.endswith("/about.html"): errs.append(f"about link went to {pg.url}")
    except Exception as ex:
        errs.append(f"navigation failed at {pg.url}: {str(ex).splitlines()[0]}")
    ctx.close()
    return "file-navigation", ["home→item→home→about"] if not errs else [], errs

def check_downloads():
    errs = []
    if ITEM:
        d = json.loads((ROOT / "items" / ITEM / "item.json").read_text(encoding="utf-8"))
        hrefs = [x["href"] for x in d.get("docs", [])] + [x["href"] for x in d.get("template", {}).get("files", [])] + [d["docsPreview"]["img"]] if d.get("docsPreview") else []
        for h in hrefs:
            if not (ROOT / "items" / ITEM / h).resolve().exists(): errs.append(f"missing download: {h}")
    for h in ("assets/templates/adr-template-he.docx", "assets/templates/adr-template-en.docx", "assets/og.png"):
        if not (ROOT / h).exists(): errs.append(f"missing: {h}")
    return "downloads", ["all files exist"] if not errs else [], errs

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else p.chromium.launch()
    runs = [(proto, base, name, path, w, h, theme) for proto, base in bases for name, path in pages
            for w, h in ((1280, 900), (390, 844)) for theme in ("light", "dark")]
    if "--quick" in args: runs = [r for r in runs if r[0] == "http" and r[2] == "item" and r[6] == "light"]
    results = [check_page(b, *r) for r in runs]
    if any(proto == "file" for proto, _ in bases) and "--quick" not in args: results.append(check_file_navigation(b))
    results.append(check_downloads())
    for tag, passed, errs in results:
        report.append({"page": tag, "interactions": passed, "issues": errs})
        if errs: problems.append((tag, errs))
    b.close()

for r in report:
    print(("OK  " if not r["issues"] else "ERR ") + r["page"] + ("  ✓ " + ", ".join(r["interactions"]) if r["interactions"] else ""))
    for e in r["issues"]: print("     - " + e)
print(f"{sum(1 for r in report if not r['issues'])}/{len(report)} passed")
(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(1 if problems else 0)
