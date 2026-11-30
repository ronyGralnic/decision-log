#!/usr/bin/env python3
"""Decision Log · Open Graph images (1200×630) from kit/og-template.html.

Usage:  python3 tools/og.py [<ID> ...]      (no ID: site card only → assets/og.png)
Needs a local server on :8765 serving the site root (python3 -m http.server 8765).
"""
import sys, json, pathlib, shutil
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "http://localhost:8765/kit/og-template.html"
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
ACCENT = "#e79bd5"

def shoot(pg, data, out):
    pg.goto(URL, wait_until="networkidle")
    pg.evaluate("d => window.fill(d)", data)
    pg.evaluate("""() => { document.body.style.setProperty('--bg', '#141017');
      const s = document.getElementById('stripe'); s.style.height = '12px';
      s.style.background = 'linear-gradient(#8a2f6f 0 45%, transparent 45% 60%, #f2c14e 60%)'; }""")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(out)); print("wrote", out.relative_to(ROOT))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 630})
    shoot(pg, {"site": "DECISION LOG", "badge": "ADR", "title": "כל מאמר מערכת הוא החלטה בתחפושת",
               "sub": "מאמרי מערכת מהחדשות, מפורקים ל-ADR: אפשרויות, מטריצה שאתם משקללים, והצד השני",
               "left": "הקשר · גורמים · אפשרויות · מטריצה · ADR נגדי", "right": "ronygralnic.github.io/decision-log", "accent": ACCENT},
          ROOT / "assets" / "og.png")
    for item in sys.argv[1:]:
        d = json.loads((ROOT / "items" / item / "item.json").read_text(encoding="utf-8"))
        ch = next(o for o in d["options"] if o["key"] == d["adr"]["chosen"])
        shoot(pg, {"site": "DECISION LOG", "badge": f"ADR-{d['adrNo']} · {d['status'].upper()}", "title": d["title"], "sub": d["summary"],
                   "left": f"נבחרה {ch['key']}: {ch['name']} · {d['keyMetric']['value']} {d['keyMetric']['label']}", "right": f"ADR/{d['id']}", "accent": ACCENT},
              ROOT / "items" / item / "og.png")
    b.close()
