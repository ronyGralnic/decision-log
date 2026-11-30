#!/usr/bin/env python3
"""Decision Log · the professional decision-record pack: both ADRs, Hebrew + English, PDF + DOCX.

Usage:  python3 tools/build_docs.py <ID>          (site must be served on :8765 for fonts)
Reads   items/<ID>/item.json    (Hebrew content, numbers, scores, weights)
        items/<ID>/doc-en.json  (English overlay: same shape as the text parts of item.json)
Writes  items/<ID>/docs/decision-log-<ID>-{he,en}.{pdf,docx}  +  docs/cover-he.png (web preview)

Structure: cover (KPIs, abstract, record metadata) · document control · contents with real page numbers ·
1 executive summary · 2 context and the two questions · 3 decision drivers · 4 considered options ·
5 weighted decision matrix (32 reasoned scores, weight profiles) · 6 sensitivity (tipping point, weight space,
single-weight flips) · 7 ADR-0001 (full MADR) · 8 ADR-0002 (counter, full MADR, diff) · 9 transmission model ·
10 revisit triggers · 11 lessons · appendices A glossary, B method, C assumptions/open questions,
D reproducing the analysis step by step, E references. Eight figures (tools/charts.py), mirrored for RTL.
PDF: HTML printed by Chrome, two passes so the contents carry real page numbers.
DOCX: python-docx, same figures as PNG, Arial, true RTL tables and paragraphs.
"""
import json, re, sys, copy, itertools, pathlib, shutil, subprocess, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import charts as CH
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVER = "http://localhost:8765"
HEB = re.compile(r"[֐-׿]")
KEYS = ["A", "B", "C", "D"]

GLOSSARY = {}   # filled in main(): bare [[id]] prints as the glossary term

def plain(s):
    s = re.sub(r"\[\[[a-z0-9\-]+\|([^\]]+)\]\]", r"\1", str(s))
    s = re.sub(r"\[\[([a-z0-9\-]+)\]\]", lambda m: GLOSSARY.get(m.group(1), {}).get("term", m.group(1)), s)
    return s.replace("**", "")

def overlay(base, top):
    """deep-merge the English overlay onto the Hebrew item: dicts by key, lists by index, scalars replaced"""
    if isinstance(base, dict) and isinstance(top, dict):
        out = dict(base)
        for k, v in top.items(): out[k] = overlay(base.get(k), v) if k in base else v
        return out
    if isinstance(base, list) and isinstance(top, list):
        return [overlay(base[i], top[i]) if i < len(top) else base[i] for i in range(len(base))]
    return top if top is not None else base

# ------------------------------------------------------------------ maths (same as assets/item.js)
def totals(d, w):
    sw = sum(w[c["id"]] for c in d["drivers"])
    return {k: (sum(w[c["id"]] * d["matrix"]["scores"][c["id"]][k][0] for c in d["drivers"]) / sw / 5 * 100 if sw else 0) for k in KEYS}

def winner(t):
    m = max(t.values()); ws = [k for k in KEYS if abs(t[k] - m) < 1e-9]
    return ws[0] if len(ws) == 1 else "tie"

def mix(d, a, b, t): return {c["id"]: a[c["id"]] * (1 - t) + b[c["id"]] * t for c in d["drivers"]}

def person(d, pid): return next(p for p in d["matrix"]["people"] if p["id"] == pid)

def tipping(d):
    A, B = person(d, d["matrix"]["tipping"]["from"])["weights"], person(d, d["matrix"]["tipping"]["to"])["weights"]
    w0 = winner(totals(d, A))
    for i in range(101):
        w = winner(totals(d, mix(d, A, B, i / 100)))
        if w != w0: return {"t": i, "from": w0, "to": w}
    return None

def weight_space(d):
    ids = [c["id"] for c in d["drivers"]]; S = [[d["matrix"]["scores"][c][k][0] for k in KEYS] for c in ids]
    cnt = dict.fromkeys(KEYS + ["tie"], 0); n = 0
    for ws in itertools.product(range(6), repeat=len(ids)):
        if not any(ws): continue
        n += 1; r = [sum(ws[j] * S[j][i] for j in range(len(ids))) for i in range(4)]; m = max(r)
        win = [i for i in range(4) if r[i] == m]
        cnt[KEYS[win[0]] if len(win) == 1 else "tie"] += 1
    return n, {k: v / n * 100 for k, v in cnt.items()}

def flips(d):
    """from the first persona's weights, raise one weight alone until the winner changes (0..30)"""
    base = person(d, d["matrix"]["people"][0]["id"])["weights"]; w0 = winner(totals(d, base)); out = []
    for c in d["drivers"]:
        hit = None
        for x10 in range(0, 301):
            w = dict(base); w[c["id"]] = x10 / 10
            ww = winner(totals(d, w))
            if ww not in (w0, "tie"): hit = (x10 / 10, ww); break
        out.append((c, base[c["id"]], hit))
    return out

def severity(m, setting):
    return min(100, m["base"]["v"] + sum(t["states"][setting[t["id"]]]["v"] for t in m["toggles"]))

# ------------------------------------------------------------------ labels
L = {
 "he": dict(dir="rtl", kind="רשומת החלטה · ARCHITECTURE DECISION RECORD", fig="איור", toc="תוכן עניינים", ctrl="בקרת מסמך",
   ctrl_rows=["מזהה", "גרסה", "תאריך", "סיווג", "כותבים", "תבנית"], authors="Decision Log", template="MADR 4.0",
   meta=["רשומות", "סטטוס", "מקבלי ההחלטה", "תאריך המקור"], abstract="תקציר",
   s=["סיכום מנהלים", "הקשר: שתי שאלות", "גורמי ההחלטה", "האפשרויות שנשקלו", "מטריצת החלטה משוקללת", "ניתוח רגישות",
      "ההחלטה: ADR-{a}", "ההחלטה הנגדית: ADR-{c}", "מודל ההדבקה", "חוטי מעידה: מתי חוזרים להחלטה", "לקחים"],
   app=["נספח א׳: מילון מונחים", "נספח ב׳: שיטה ומקורות הנתונים", "נספח ג׳: הנחות ושאלות פתוחות", "נספח ד׳: שחזור הניתוח צעד אחר צעד", "נספח ה׳: מקורות"],
   oneline="ההחלטה במשפט", flip="מה יהפוך אותה", status="סטטוס", date="תאריך", deciders="מקבלי ההחלטה", context="הקשר ובעיה",
   problem="השאלה להכרעה", drivers="גורמי החלטה", options="אפשרויות שנשקלו", outcome="ההחלטה", chosen="נבחרה אפשרות",
   because="נימוק", good="השלכות טובות", bad="השלכות רעות", confirm="אימות: איך נדע", more="מידע נוסף", proscons="בעד ונגד לכל אפשרות",
   pros="בעד", cons="נגד", monday="מה עושים ביום שני בבוקר", n="#", drv="גורם", q="השאלה", ev="ראיה", src="מקור", opt="אפשרות", tag="תרחיש",
   short="הכנה", scen="מה קורה", question="שאלה", evid="ראיה", push="כיוון", up="▲ מעלה", down="▼ מוריד", verdict="תשובה",
   score="ציון", reason="נימוק", weight="משקל", profile="פרופיל משקלות", total="ציון משוקלל (מתוך 100)", winner="מנצחת",
   persona="דמות (בדויה)", role="תפקיד", lens="איך היא שוקלת", equal="משקלות שווים", f="שדה", same="זהה", toggle="מתג", state="מצב",
   value="תוספת", preset="תרחיש", result="תוצאה", sev="חומרה", wire="חוט מעידה", w="משקל", decoy="פתיון: לא מזיז את ההחלטה",
   term="מונח", defn="הגדרה", assum="הנחות", openq="שאלות פתוחות", alone="משקל לבדו שיהפוך", from_="מהמשקל", none="לא מתהפך עד 30",
   page="עמוד", record="רשומה", kpi="מדדי מפתח", formula="הנוסחה", worked="דוגמה מחושבת", steps="איך לחזור על זה עם מאמר אחר",
   space_t="מרחב המשקלות", tip_t="נקודת ההיפוך", ins="תובנות", note_model="המודל הוא המחשה מבנית. המספרים בו נבחרו כדי להציג את הטיעון, לא כתחזית.",
   cmp="השוואה בין שתי הרשומות", base="בסיס", basel="נפילה בשוק",
   caps=["שתי השאלות: לאן הראיות מזיזות כל מחוג", "צורת התרחישים (המחשה, היום = 100)", "מפת הציונים: 8 גורמים × 4 אפשרויות, עם משקלות המאמר",
         "ציון משוקלל לפי פרופיל משקלות", "נקודת ההיפוך: מהמשקלות של המאמר אל העמדה הפסימית", "מרחב המשקלות: מי מנצח בכל השילובים",
         "המשקלות שמאחורי שני ה-ADRs", "מודל ההדבקה: חומרה לפי תרחיש"]),
 "en": dict(dir="ltr", kind="ARCHITECTURE DECISION RECORD", fig="Figure", toc="Contents", ctrl="Document control",
   ctrl_rows=["ID", "Version", "Date", "Classification", "Authors", "Template"], authors="Decision Log", template="MADR 4.0",
   meta=["Records", "Status", "Deciders", "Source date"], abstract="Abstract",
   s=["Executive summary", "Context: two questions", "Decision drivers", "Considered options", "Weighted decision matrix", "Sensitivity analysis",
      "ADR-{a}: the decision", "ADR-{c}: the counter-decision", "Transmission model", "Tripwires: when to revisit", "Lessons learned"],
   app=["Appendix A: Glossary", "Appendix B: Method and data provenance", "Appendix C: Assumptions and open questions", "Appendix D: Reproducing the analysis step by step", "Appendix E: References"],
   oneline="The decision in one sentence", flip="What would flip it", status="Status", date="Date", deciders="Deciders", context="Context and problem statement",
   problem="Question to decide", drivers="Decision drivers", options="Considered options", outcome="Decision outcome", chosen="Chosen option",
   because="Justification", good="Good consequences", bad="Bad consequences", confirm="Confirmation", more="More information", proscons="Pros and cons of the options",
   pros="Pros", cons="Cons", monday="What we do on Monday morning", n="#", drv="Driver", q="Question", ev="Evidence", src="Source", opt="Option", tag="Scenario",
   short="Preparation", scen="What happens", question="Question", evid="Evidence", push="Push", up="▲ raises", down="▼ lowers", verdict="Answer",
   score="Score", reason="Reason", weight="Weight", profile="Weight profile", total="Weighted score (of 100)", winner="Winner",
   persona="Persona (fictional)", role="Role", lens="How they weigh", equal="Equal weights", f="Field", same="same", toggle="Switch", state="State",
   value="Adds", preset="Scenario", result="Outcome", sev="Severity", wire="Tripwire", w="Weight", decoy="Decoy: does not move the decision",
   term="Term", defn="Definition", assum="Assumptions", openq="Open questions", alone="Weight alone that flips", from_="From weight", none="no flip up to 30",
   page="Page", record="Record", kpi="Key figures", formula="The formula", worked="Worked example", steps="How to repeat this with another leader",
   space_t="Weight space", tip_t="Tipping point", ins="Insights", note_model="The model is a structural illustration. Its numbers were chosen to show the argument, not as a forecast.",
   cmp="Comparing the two records", base="Base", basel="Market fall",
   caps=["The two questions: where the evidence moves each dial", "Scenario shapes (illustration, today = 100)", "Score heat map: 8 drivers × 4 options, with the leader's weights",
         "Weighted score by weight profile", "Tipping point: from the leader's weights toward the pessimistic view", "Weight space: who wins across all combinations",
         "The weights behind the two ADRs", "Transmission model: severity by scenario"]),
}

# ------------------------------------------------------------------ content model (one shape, two languages)
def model(d, en, lang):
    src = d if lang == "he" else overlay(copy.deepcopy(d), {k: v for k, v in en.items() if k not in ("matrix", "glossary", "doc")})
    if lang == "en":
        for c in src["drivers"]:
            for k in KEYS: src["matrix"]["scores"][c["id"]][k] = [d["matrix"]["scores"][c["id"]][k][0], en["matrix"]["reasons"][c["id"]][k]]
        src["matrix"]["people"] = [overlay(p, q) for p, q in zip(d["matrix"]["people"], en["matrix"]["people"])]
        src["matrix"]["insights"] = en["matrix"]["insights"]
        src["doc"] = overlay(d["doc"], en["doc"])
    P = lambda x: plain(x) if isinstance(x, str) else [plain(i) for i in x]
    names = {o["key"]: P(o["name"]) for o in src["options"]}
    gl = []
    for gid, g in d["glossary"].items():
        gl.append([g["en"] if lang == "en" else f'{g["term"]} ({g["en"]})', P(g["def"]) if lang == "he" else en["glossary"][gid]])
    gl.sort(key=lambda r: r[0].lower())
    return src, names, gl

# ------------------------------------------------------------------ figures
def make_figs(d, src, names, lang):
    t = L[lang]
    dl = []
    for x in src["questions"]["dials"]:
        y = dict(x); y["q"] = plain(x["q"]); dl.append(y)
    opts = [dict(o, name=plain(o["name"]), tag=plain(o["tag"])) for o in src["options"]]
    amit = person(src, d["matrix"]["people"][0]["id"])
    profs = [(p["name"], totals(d, p["weights"])) for p in src["matrix"]["people"]]
    profs.append((t["equal"], totals(d, {c["id"]: 3 for c in d["drivers"]})))
    tp = tipping(d); A = person(d, d["matrix"]["tipping"]["from"]); B = person(d, d["matrix"]["tipping"]["to"])
    series = {k: [(p, totals(d, mix(d, A["weights"], B["weights"], p / 100))[k]) for p in range(0, 101, 2)] for k in KEYS}
    an = person(src, A["id"])["name"]; bn = person(src, B["id"])["name"]
    n, sh = weight_space(d)
    drv = [dict(c, name=plain(c["name"])) for c in src["drivers"]]
    wb = person(d, d["counter"]["weightsFrom"])["weights"]
    M = src["machine"]
    rows = [(plain(p["label"]), severity(d["machine"], p["set"])) for p in M["presets"]]
    bands = [(b["max"], plain(b["label"]), c) for b, c in zip(M["bands"], ["#cfe5d4", "#9fcaa8", "#e5c98a", "#eaa59c"])]
    figs = [CH.dials(lang, dl), CH.curves(lang, opts), CH.heatmap(lang, drv, KEYS, names, src["matrix"]["scores"], amit["weights"]),
            CH.profiles(lang, profs, KEYS, names), CH.tipping(lang, series, tp, an, bn, KEYS), CH.space(lang, sh, KEYS, names, n),
            CH.butterfly(lang, drv, A["weights"], wb, f"ADR-{d['adr']['no']} · {an}", f"ADR-{d['counter']['no']} · {person(src, d['counter']['weightsFrom'])['name']}"),
            CH.transmission(lang, rows, bands)]
    return figs, dict(profs=profs, tp=tp, n=n, sh=sh, an=an, bn=bn, rows=rows)

# ------------------------------------------------------------------ shared section data
def sections(d, src, names, lang, X):
    """everything the two renderers print, already flattened to plain strings"""
    t = L[lang]; P = plain; a, c = src["adr"], src["counter"]
    S = {}
    S["drivers"] = [[f"D{i+1}", P(x["name"]), P(x["q"]), P(x["evidence"]), P(x["src"])] for i, x in enumerate(src["drivers"])]
    S["options"] = [[o["key"], P(o["name"]), P(o["tag"]), P(o["short"]), P(o["scenario"])] for o in src["options"]]
    S["optdetail"] = [(o["key"], P(o["name"]), [P(x) for x in o["pros"]], [P(x) for x in o["cons"]], [P(x) for x in o["monday"]]) for o in src["options"]]
    S["scores"] = []
    for i, x in enumerate(src["drivers"]):
        for k in KEYS:
            s = src["matrix"]["scores"][x["id"]][k]
            S["scores"].append([f"D{i+1} {P(x['name'])}", f"{k} · {names[k]}", str(s[0]), P(s[1])])
    S["people"] = [[p["name"], P(p["role"]), P(p["why"])] + [str(d["matrix"]["people"][j]["weights"][x["id"]]) for x in d["drivers"]] for j, p in enumerate(src["matrix"]["people"])]
    S["profs"] = [[lab] + [f"{tt[k]:.1f}".replace(".0", "") for k in KEYS] + [f"{winner(tt)} · {names[winner(tt)]}" if winner(tt) != "tie" else "tie"] for lab, tt in X["profs"]]
    S["flips"] = []
    for x, w0, hit in flips(d):
        nm = next(P(y["name"]) for y in src["drivers"] if y["id"] == x["id"])
        S["flips"].append([nm, str(w0), (f"{hit[0]:g} → {hit[1]}" if hit else t["none"])])
    S["questions"] = []
    for q in src["questions"]["dials"]:
        for e in q["evidence"]:
            S["questions"].append([P(q["q"]), P(e["t"]), t["up"] if e["d"] > 0 else t["down"]])
    S["toggles"] = [[P(x["label"]), P(s["l"]), ("+" + str(s["v"])) if s["v"] else "0"] for x in src["machine"]["toggles"] for s in x["states"]]
    S["presets"] = []
    for p, (lab, sev) in zip(src["machine"]["presets"], X["rows"]):
        band = next(b for b in src["machine"]["bands"] if sev < b["max"])
        S["presets"].append([lab, str(sev), P(band["label"])])
    S["wires"] = [[P(x["label"]), str(x["w"]) if x["w"] else "0", P(x["src"]) + (" · " + t["decoy"] if x.get("decoy") else "")] for x in src["tripwires"]["items"]]
    S["diff"] = [[P(r["f"]), P(r["a"]), P(r["b"]) if r["a"] != r["b"] else t["same"]] for r in c["diff"]]
    S["lessons"] = [(P(x["kind"]), P(x["head"]), P(x["text"])) for x in src["takeaways"]]
    S["steps"] = [(P(x["t"]), P(x["d"])) for x in src["rebuild"]["steps"]]
    amit = person(d, d["matrix"]["people"][0]["id"])["weights"]; tt = totals(d, amit); sw = sum(amit.values())
    terms = " + ".join(f"{amit[x['id']]}×{d['matrix']['scores'][x['id']]['B'][0]}" for x in d["drivers"])
    raw = sum(amit[x["id"]] * d["matrix"]["scores"][x["id"]]["B"][0] for x in d["drivers"])
    S["worked"] = (f"B: ({terms}) = {raw}; {raw} / ({sw} × 5) × 100 = {tt['B']:.1f}")
    return S

def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ------------------------------------------------------------------ HTML → PDF
def build_html(d, src, names, gl, lang, meta, figs, X, S, pages=None):
    t = L[lang]; a, c = src["adr"], src["counter"]; doc = src["doc"]; fign = [0]
    an, cn = d["adr"]["no"], d["counter"]["no"]
    sect = [s.format(a=an, c=cn) for s in t["s"]]
    def fig(i, cls=""):
        fign[0] += 1
        return f'<figure class="{cls}">{figs[i]}<figcaption><b>{t["fig"]} {fign[0]}.</b> {esc(t["caps"][i])}</figcaption></figure>'
    def tbl(head, rows, cls=""):
        def td(v):
            v = str(v); ltr = lang == "he" and not HEB.search(v) and len(v) < 22
            return f'<td{" dir=ltr" if ltr else ""}>{esc(v)}</td>'
        return (f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>" +
                "".join("<tr>" + "".join(td(v) for v in r) + "</tr>" for r in rows) + "</tbody></table>")
    def ul(xs, tag="ul"): return f"<{tag}>" + "".join(f"<li>{esc(plain(x))}</li>" for x in xs) + f"</{tag}>"
    def h2(i, title, key): return f'<h2 id="{key}"><span class="mk">QQ{key}QQ</span><span class="no">{i}</span>{esc(title)}</h2>'
    secs = [(str(i + 1), s, f"S{i+1}") for i, s in enumerate(sect)] + [("", x, f"A{i+1}") for i, x in enumerate(t["app"])]
    toc = "".join(f'<li><span class="tn">{n}</span><span class="tt">{esc(s)}</span><span class="dots"></span><span class="tp">{(pages or {}).get(k, "")}</span></li>' for n, s, k in secs)
    kp = "".join(f'<div class="kpi"><b dir="ltr">{esc(v)}</b><span>{esc(l)}</span></div>' for v, l in doc["kpis"])
    chosen_c = names[d["adr"]["chosen"]]; chosen_x = names[d["counter"]["chosen"]]
    def madr(r, no, st, chosen, extra=""):
        rows = [
          f'<tr><th>{t["status"]}</th><td><span class="stamp {"acc" if st == "Accepted" else "prop"}" dir="ltr">{esc(st)}</span></td></tr>',
          f'<tr><th>{t["date"]}</th><td dir="ltr">{esc(d["adr"]["date"])}</td></tr>',
          f'<tr><th>{t["deciders"]}</th><td>{esc(plain(a["deciders"]))}</td></tr>',
          f'<tr><th>{t["context"]}</th><td>{esc(plain(a["context"]))}<br><b>{esc(plain(a["problem"]))}</b></td></tr>',
          f'<tr><th>{t["drivers"]}</th><td>{" · ".join(f"D{i+1} {esc(plain(x["name"]))}" for i, x in enumerate(src["drivers"]))}</td></tr>',
          f'<tr><th>{t["options"]}</th><td>{" · ".join(f"<b>{k}</b> {esc(names[k])}" for k in KEYS)}</td></tr>',
          f'<tr class="hl"><th>{t["outcome"]}</th><td><b>{t["chosen"]} {chosen}: {esc(names[chosen])}.</b> {esc(plain(r["because"]))}</td></tr>',
          f'<tr><th>{t["good"]}</th><td>{ul(r["good"])}</td></tr>',
          f'<tr><th>{t["bad"]}</th><td>{ul(r["bad"])}</td></tr>',
          f'<tr><th>{t["confirm"]}</th><td>{esc(plain(r["confirm"]))}</td></tr>']
        if r.get("more"): rows.append(f'<tr><th>{t["more"]}</th><td>{esc(plain(r["more"]))}</td></tr>')
        return f'<div class="madr"><div class="mh"><span dir="ltr">ADR-{no}</span><b>{esc(plain(r["title"]))}</b></div><table class="mt">{"".join(rows)}</table></div>{extra}'
    optcards = "".join(f'<div class="oc o{k}"><div class="ot"><span class="ok">{k}</span><b>{esc(nm)}</b></div><div class="pc"><div><h5>{t["pros"]}</h5>{ul(pr)}</div><div><h5>{t["cons"]}</h5>{ul(co)}</div></div><h5>{t["monday"]}</h5>{ul(mo)}</div>' for k, nm, pr, co, mo in S["optdetail"])
    body = f"""
<section class="cover">
  <div class="band"><div class="brand">DECISION LOG</div><div class="kind">{esc(t['kind'])} · MADR</div></div>
  <div class="cv-main">
    <div class="ids"><span dir="ltr">ADR-{an}</span><span class="stamp acc" dir="ltr">Accepted</span><span dir="ltr">ADR-{cn}</span><span class="stamp prop" dir="ltr">Proposed</span></div>
    <h1>{esc(src['title'])}</h1><p class="sub">{esc(plain(src['subtitle']))}</p>
    <div class="fork">{''.join(f'<span class="fk o{k}{" on" if k == d["adr"]["chosen"] else ""}"><i>{k}</i>{esc(names[k])}</span>' for k in KEYS)}</div>
    <div class="kpis">{kp}</div>
    <div class="abs"><h3>{esc(t['abstract'])}</h3><p>{esc(doc['abstract'])}</p></div>
    {tbl(t['meta'], [[f"ADR-{an} · ADR-{cn}", "Accepted · Proposed", plain(a['deciders']), meta['date_' + lang]]], 'meta')}
  </div>
</section>
<section class="pg">
  <h3 class="h3c">{esc(t['ctrl'])}</h3>
  {tbl(t['ctrl_rows'], [[f"DL/{meta['id']}", doc['version'], doc['date'], doc['classification'], t['authors'], t['template']]], 'meta')}
  <h3 class="h3c">{esc(t['toc'])}</h3><ol class="toc">{toc}</ol>
</section>
<section class="pg">
{h2(1, sect[0], 'S1')}
<div class="two"><div>{''.join(f'<p>{esc(p)}</p>' for p in doc['summary'])}</div>
<aside><div class="box acc"><h4>{esc(t['oneline'])}</h4><p><b>{esc(plain(a['title']))}</b></p></div>
<div class="box"><h4>{esc(t['flip'])}</h4>{ul([x['label'] for x in src['tripwires']['items'] if x['w']])}</div></aside></div>
{h2(2, sect[1], 'S2')}
<p>{esc(plain(a['context']))}</p><p class="q"><b>{esc(t['problem'])}:</b> {esc(plain(a['problem']))}</p>
{fig(0)}
{tbl([t['question'], t['evid'], t['push']], S['questions'], 'qs')}
</section>
<section class="flow">
{h2(3, sect[2], 'S3')}
{tbl([t['n'], t['drv'], t['q'], t['ev'], t['src']], S['drivers'], 'drv')}
{h2(4, sect[3], 'S4')}
{fig(1)}
{tbl([t['opt'], t['opt'], t['tag'], t['short'], t['scen']], S['options'], 'opts')}
<h4>{esc(t['proscons'])}</h4><div class="ocs">{optcards}</div>
</section>
<section class="flow">
{h2(5, sect[4], 'S5')}
{''.join(f'<p>{esc(x)}</p>' for x in doc['methodology'][1:3])}
{fig(2)}
{tbl([t['drv'], t['opt'], t['score'], t['reason']], S['scores'], 'scores')}
<h4>{esc(t['persona'])}</h4>
{tbl([t['persona'], t['role'], t['lens']] + [f"D{i+1}" for i in range(len(d['drivers']))], S['people'], 'people')}
{fig(3)}
{tbl([t['profile']] + KEYS + [t['winner']], S['profs'], 'profs')}
</section>
<section class="flow">
{h2(6, sect[5], 'S6')}
{fig(4)}{fig(5)}
{tbl([t['drv'], t['from_'], t['alone']], S['flips'], 'flips')}
<div class="box"><h4>{esc(t['ins'])}</h4>{ul(src['matrix']['insights'])}</div>
</section>
<section class="pg">
{h2(7, sect[6], 'S7')}
{madr(a, an, 'Accepted', d['adr']['chosen'])}
</section>
<section class="pg">
{h2(8, sect[7], 'S8')}
{madr(c, cn, 'Proposed', d['counter']['chosen'])}
{fig(6)}
<h4>{esc(t['cmp'])}</h4>
{tbl([t['f'], f"ADR-{an}", f"ADR-{cn}"], S['diff'], 'diff')}
</section>
<section class="flow">
{h2(9, sect[8], 'S9')}
<p>{esc(plain(src['machine']['intro']))}</p>
{fig(7)}
{tbl([t['toggle'], t['state'], t['value']], [[t['base'], plain(src['machine']['base']['label']), '+' + str(d['machine']['base']['v'])]] + S['toggles'], 'tog')}
{tbl([t['preset'], t['sev'], t['result']], S['presets'], 'pre')}
<p class="note">{esc(t['note_model'])}</p>
{h2(10, sect[9], 'S10')}
<p>{esc(plain(src['tripwires']['intro']))}</p>
{tbl([t['wire'], t['w'], t['src']], S['wires'], 'wires')}
{h2(11, sect[10], 'S11')}
<div class="lessons">{''.join(f'<div class="ls"><span>{esc(k)}</span><b>{esc(hd)}</b><p>{esc(x)}</p></div>' for k, hd, x in S['lessons'])}</div>
</section>
<section class="pg">
{h2('', t['app'][0], 'A1')}{tbl([t['term'], t['defn']], gl, 'gl')}
{h2('', t['app'][1], 'A2')}{ul(doc['methodology'])}
{h2('', t['app'][2], 'A3')}<h4>{esc(t['assum'])}</h4>{ul(doc['assumptions'])}<h4>{esc(t['openq'])}</h4>{ul(doc['openQuestions'])}
{h2('', t['app'][3], 'A4')}
<h4>{esc(t['formula'])}</h4><pre>score(option) = Σ (weight_d × score_d,option) / (Σ weight_d × 5) × 100</pre>
<h4>{esc(t['worked'])}</h4><pre>{esc(S['worked'])}</pre>
<h4>{esc(t['steps'])}</h4><ol class="steps">{''.join(f'<li><b>{esc(a1)}.</b> {esc(b1)}</li>' for a1, b1 in S['steps'])}</ol>
{h2('', t['app'][4], 'A5')}{ul(doc['references'])}
<p class="note src">{esc(plain(src['sourceLine'])) if lang == 'he' else 'Based on a leader in The Economist, November 14th 2026 ("The lessons of manias past"). The summary, analysis, scores, weights and model are ours.'}</p>
</section>"""
    return f"""<!doctype html><html lang="{lang}" dir="{t['dir']}"><head><meta charset="utf-8"><title>{esc(src['title'])}</title>
<link rel="stylesheet" href="/kit/fonts.css"><style>
@page {{ size:A4; margin:18mm 16mm 18mm; }}
@page :first {{ margin:0; }}
*{{box-sizing:border-box}}
body {{ font-family: Heebo, Arial, sans-serif; font-size: 9.6pt; line-height: 1.55; color: #17191e; margin:0; }}
.cover {{ height:297mm; display:flex; flex-direction:column; break-after:page; }}
.band {{ background:#19131a; color:#fff; padding:16mm 16mm 10mm; position:relative; }}
.band::after {{ content:""; position:absolute; inset:auto 0 0 0; height:2.4mm; background:linear-gradient(#8a2f6f 0 45%, transparent 45% 60%, #f2c14e 60%); }}
.brand {{ font:700 10pt 'IBM Plex Mono',monospace; letter-spacing:.2em; color:#e79bd5; }}
.kind {{ font:600 8.5pt 'IBM Plex Mono',monospace; letter-spacing:.1em; color:#b7aebc; margin-top:2mm; }}
.cv-main {{ padding:13mm 16mm 12mm; flex:1; display:flex; flex-direction:column; gap:5.5mm; }}
.ids {{ display:flex; gap:3mm; align-items:center; font:600 9pt 'IBM Plex Mono',monospace; color:#565d6a; }}
.stamp {{ display:inline-block; font:700 7.5pt 'IBM Plex Mono',monospace; letter-spacing:.12em; text-transform:uppercase; border:.5mm solid currentColor; outline:.25mm solid currentColor; outline-offset:.5mm; border-radius:1mm; padding:.8mm 2mm; transform:rotate(-3deg); }}
.stamp.acc {{ color:#2b7a3d; }} .stamp.prop {{ color:#9a6700; }}
h1 {{ font-family:'Frank Ruhl Libre',serif; font-size:34pt; line-height:1.1; margin:0; }}
.sub {{ font-size:12.5pt; color:#565d6a; margin:0; max-width:160mm; }}
.fork {{ display:flex; gap:2.5mm; flex-wrap:wrap; }}
.fk {{ display:inline-flex; align-items:center; gap:2mm; border:.35mm dashed #c9c2b4; border-radius:5mm; padding:1mm 3mm 1mm 1mm; font-size:9.5pt; color:#565d6a; }}
[dir=rtl] .fk {{ padding:1mm 1mm 1mm 3mm; }}
.fk i {{ font:800 8.5pt 'IBM Plex Mono',monospace; font-style:normal; width:5.5mm; height:5.5mm; border-radius:50%; display:grid; place-items:center; color:#fff; background:#c9c2b4; }}
.fk.on {{ border:.5mm solid var(--o); color:#17191e; font-weight:700; background:var(--os); }} .fk.on i {{ background:var(--o); }}
.oA {{ --o:#b42318; --os:#fde4e1; }} .oB {{ --o:#0e6e8c; --os:#dceff5; }} .oC {{ --o:#2b7a3d; --os:#e1f2e4; }} .oD {{ --o:#6b7280; --os:#eceef1; }}
.kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:3mm; }}
.kpi {{ border:.5mm solid #e4ded4; border-radius:3mm; padding:4mm; }}
.kpi b {{ display:block; font:800 21pt/1 Heebo,sans-serif; color:#8a2f6f; text-align:start; }}
.kpi span {{ font-size:8.5pt; color:#565d6a; }}
.abs {{ background:#f7f5f1; border-inline-start:1.2mm solid #8a2f6f; padding:4mm 5mm; border-radius:2mm; }}
.abs h3 {{ margin:0 0 1.5mm; font-size:10pt; }} .abs p {{ margin:0; font-size:10.3pt; }}
.pg {{ break-before:page; }} .flow {{ margin-top:2mm; }}
.h3c {{ font-family:'Frank Ruhl Libre',serif; font-size:15pt; margin:0 0 3mm; }}
.toc {{ list-style:none; padding:0; margin:0 0 6mm; }}
.toc li {{ display:flex; align-items:baseline; gap:2mm; padding:1.5mm 0; font-size:10.5pt; }}
.toc .tn {{ font:700 9pt 'IBM Plex Mono',monospace; color:#8a2f6f; width:7mm; }}
.toc .dots {{ flex:1; border-bottom:.3mm dotted #9b9488; transform:translateY(-1mm); }}
.toc .tp {{ font:600 9pt 'IBM Plex Mono',monospace; min-width:6mm; text-align:end; }}
h2 {{ font-family:'Frank Ruhl Libre',serif; font-size:16pt; margin:7mm 0 3mm; padding-bottom:1.5mm; border-bottom:.5mm solid #8a2f6f; break-after:avoid; position:relative; }}
h2 .no {{ font:700 9pt 'IBM Plex Mono',monospace; color:#fff; background:#8a2f6f; border-radius:1.2mm; padding:.6mm 1.8mm; margin-inline-end:3mm; vertical-align:3pt; }}
h2 .no:empty {{ display:none; }}
h2 .mk {{ position:absolute; font-size:1pt; color:#fff; }}
h4 {{ margin:4mm 0 1.5mm; font-size:10pt; break-after:avoid; }} h5 {{ margin:2mm 0 1mm; font-size:8.6pt; color:#565d6a; }}
p {{ margin:0 0 2.2mm; }} p.q {{ background:#f7f5f1; padding:2.5mm 3.5mm; border-radius:2mm; }}
.two {{ display:grid; grid-template-columns:1.25fr 1fr; gap:6mm; }}
.box {{ border:.4mm solid #e4ded4; border-radius:2.5mm; padding:3mm 4mm; margin-bottom:3mm; break-inside:avoid; }}
.box h4 {{ margin-top:0; }} .box ul, .box ol {{ margin:0; padding-inline-start:4.5mm; }} .box li {{ margin-bottom:1mm; }}
.box.acc {{ background:#f6e3ef; border-color:#e7c2db; }}
figure {{ margin:3mm 0 4mm; break-inside:avoid; border:.3mm solid #e4ded4; border-radius:2.5mm; padding:3mm; }}
figure svg {{ width:100%; height:auto; display:block; }}
figcaption {{ font-size:8.3pt; color:#565d6a; margin-top:2mm; }} figcaption b {{ color:#17191e; }}
table {{ width:100%; border-collapse:collapse; margin:2mm 0 4mm; font-size:8.5pt; }}
th, td {{ border-bottom:.3mm solid #e4ded4; padding:1.5mm 2mm; text-align:start; vertical-align:top; }}
thead th {{ background:#19131a; color:#fff; font-weight:600; font-size:8pt; }} tr {{ break-inside:avoid; }} tbody tr:nth-child(even) td {{ background:#faf8f4; }}
table.meta td {{ font-weight:600; }}
table.drv td:first-child, table.opts td:first-child {{ font:700 8pt 'IBM Plex Mono',monospace; color:#8a2f6f; width:7mm; }}
table.drv td:nth-child(2) {{ font-weight:700; width:26mm; }} table.drv td:nth-child(3) {{ width:38mm; }} table.drv td:last-child {{ width:20mm; color:#565d6a; }}
table.opts td:nth-child(2) {{ font-weight:700; width:26mm; }}
table.scores td:nth-child(1) {{ width:34mm; font-weight:600; }} table.scores td:nth-child(2) {{ width:30mm; }} table.scores td:nth-child(3) {{ width:10mm; font:800 10pt 'IBM Plex Mono',monospace; text-align:center; }}
table.scores tr:nth-child(4n+1) td {{ border-top:.5mm solid #c9c2b4; }}
table.people td {{ text-align:center; }} table.people td:nth-child(-n+3) {{ text-align:start; }} table.people td:first-child {{ font-weight:700; }}
table.profs td:first-child, table.flips td:first-child, table.diff td:first-child, table.gl td:first-child {{ font-weight:700; }}
table.profs td:last-child {{ font-weight:800; color:#8a2f6f; }}
table.qs td:first-child {{ width:42mm; font-weight:600; }} table.qs td:last-child {{ width:22mm; white-space:nowrap; }}
table.wires td:nth-child(2), table.pre td:nth-child(2) {{ font:700 9pt 'IBM Plex Mono',monospace; text-align:center; width:14mm; }}
table.gl td:first-child {{ width:46mm; }}
.madr {{ border:.4mm solid #e4ded4; border-radius:3mm; overflow:hidden; break-inside:auto; }}
.madr .mh {{ display:flex; gap:3mm; align-items:baseline; background:#f0ece6; padding:3mm 4mm; }}
.madr .mh span {{ font:700 9pt 'IBM Plex Mono',monospace; color:#8a2f6f; }} .madr .mh b {{ font-family:'Frank Ruhl Libre',serif; font-size:13pt; }}
table.mt {{ margin:0; font-size:9pt; }} table.mt th {{ width:34mm; background:#faf8f4; color:#565d6a; font-size:8.5pt; font-weight:700; }}
table.mt tr.hl td, table.mt tr.hl th {{ background:#f6e3ef; }} table.mt ul {{ margin:0; padding-inline-start:4.5mm; }}
.ocs {{ display:grid; grid-template-columns:1fr 1fr; gap:3mm; }}
.oc {{ border:.35mm solid #e4ded4; border-top:1.2mm solid var(--o); border-radius:2.5mm; padding:2.5mm 3.5mm; break-inside:avoid; font-size:8.6pt; }}
.oc .ot {{ display:flex; gap:2mm; align-items:center; }} .oc .ok {{ font:800 8.5pt 'IBM Plex Mono',monospace; background:var(--o); color:#fff; border-radius:1.2mm; padding:.3mm 1.6mm; }}
.oc .pc {{ display:grid; grid-template-columns:1fr 1fr; gap:2mm; }} .oc ul {{ margin:0; padding-inline-start:4mm; }} .oc li {{ margin-bottom:.6mm; }}
pre {{ direction:ltr; text-align:left; font:8pt/1.5 'IBM Plex Mono',monospace; background:#19131a; color:#efe7ee; padding:3mm 4mm; border-radius:2mm; white-space:pre-wrap; break-inside:avoid; }}
.lessons {{ display:grid; grid-template-columns:1fr 1fr; gap:3mm; }}
.ls {{ border:.3mm solid #e4ded4; border-radius:2.5mm; padding:3mm 4mm; break-inside:avoid; }}
.ls span {{ font:700 7.5pt Heebo,sans-serif; color:#8a2f6f; }} .ls b {{ display:block; font-family:'Frank Ruhl Libre',serif; font-size:12pt; margin:1mm 0; }} .ls p {{ margin:0; color:#565d6a; }}
ol.steps {{ padding-inline-start:5mm; }} ol.steps li {{ margin-bottom:1.2mm; }}
.note {{ color:#565d6a; font-size:8.2pt; }} .src {{ margin-top:6mm; border-top:.3mm solid #e4ded4; padding-top:2mm; }}
ul {{ padding-inline-start:5mm; }} li {{ margin-bottom:1mm; }}
</style></head><body>{body}</body></html>"""

def find_pages(pdf):
    out = {}
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))
    for p in range(1, n + 1):
        txt = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), str(pdf), "-"], capture_output=True, text=True).stdout
        for m in re.findall(r"QQ([SA]\d+)QQ", txt): out.setdefault(m, p)
    return out

# ------------------------------------------------------------------ DOCX
ACC = RGBColor(0x8A, 0x2F, 0x6F); GREY = RGBColor(0x56, 0x5D, 0x6A); INKC = RGBColor(0x17, 0x19, 0x1E)

def set_rtl_par(p, rtl):
    if rtl:
        pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:bidi"); b.set(qn("w:val"), "1"); pPr.append(b)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

def run(p, text, rtl, bold=False, size=None, color=None, mono=False):
    r = p.add_run(text); rPr = r._r.get_or_add_rPr()
    fonts = rPr.find(qn("w:rFonts"))
    if fonts is None: fonts = OxmlElement("w:rFonts"); rPr.insert(0, fonts)
    f = "Consolas" if mono else "Arial"
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): fonts.set(qn(a), f)
    if rtl: e = OxmlElement("w:rtl"); e.set(qn("w:val"), "1"); rPr.append(e)
    r.bold = bold
    if bold and rtl: rPr.append(OxmlElement("w:bCs"))
    if size:
        r.font.size = Pt(size); sz = OxmlElement("w:szCs"); sz.set(qn("w:val"), str(int(size * 2))); rPr.append(sz)
    if color: r.font.color.rgb = color
    return r

def para(doc, text="", rtl=False, size=10, bold=False, color=None, after=4, style=None, align=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    set_rtl_par(p, rtl)
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.2
    if text: run(p, text, rtl, bold=bold, size=size, color=color)
    return p

def heading(doc, text, rtl, level=1, num=None):
    p = doc.add_paragraph(style="Heading %d" % level)
    set_rtl_par(p, rtl)
    p.paragraph_format.space_before = Pt(14 if level == 1 else 8); p.paragraph_format.space_after = Pt(6); p.paragraph_format.keep_with_next = True
    if num: run(p, f"{num}  ", rtl, bold=True, size=15 if level == 1 else 11.5, color=ACC)
    run(p, text, rtl, bold=True, size=15 if level == 1 else 11.5, color=INKC)
    return p

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcolor); tcPr.append(s)

def table(doc, header, rows, rtl, widths=None, first_bold=False, hl_row=None):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.autofit = False; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    if rtl: t._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.paragraphs[0].text = ""; set_rtl_par(c.paragraphs[0], rtl)
        run(c.paragraphs[0], h, rtl, bold=True, size=8.5, color=RGBColor(0xFF, 0xFF, 0xFF)); shade(c, "19131A")
    for ri, r in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(r):
            p = cells[i].paragraphs[0]; v = str(v)
            if ri % 2: shade(cells[i], "FAF8F4")
            if hl_row is not None and ri == hl_row: shade(cells[i], "F6E3EF")
            if rtl and not HEB.search(v): p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; run(p, v, False, size=8.5, bold=first_bold and i == 0)
            else: set_rtl_par(p, rtl); run(p, v, rtl, size=8.5, bold=first_bold and i == 0)
    if not widths: widths = [17.0 / len(header)] * len(header)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); t._tbl.tblPr.append(lay)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
        gc = t._tbl.tblGrid.findall(qn("w:gridCol"))[i]; gc.set(qn("w:w"), str(int(Cm(w).twips)))
    for row in t.rows:
        for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def bullets(doc, items, rtl, numbered=False):
    for i, x in enumerate(items, 1):
        p = para(doc, "", rtl, after=2, style="List Bullet" if not numbered else None)
        if numbered: run(p, f"{i}. ", rtl, bold=True, size=9.5, color=ACC)
        run(p, plain(x), rtl, size=9.5)

def field(p, instr):
    r = p.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin"); r._r.append(f1)
    r2 = p.add_run(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r2._r.append(it)
    r3 = p.add_run(); f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end"); r3._r.append(f2)

def build_docx(d, src, names, gl, lang, meta, pngs, X, S, out):
    rtl = lang == "he"; t = L[lang]; fign = [0]; a, c = src["adr"], src["counter"]; doc_ = src["doc"]
    an, cn = d["adr"]["no"], d["counter"]["no"]; sect = [s.format(a=an, c=cn) for s in t["s"]]
    doc = Document(); sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.9); sec.top_margin = sec.bottom_margin = Cm(1.8)
    if rtl: sec._sectPr.append(OxmlElement("w:bidi"))
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10); st.element.rPr.rFonts.set(qn("w:cs"), "Arial")
    sec.different_first_page_header_footer = True
    hp = sec.header.paragraphs[0]; set_rtl_par(hp, rtl); run(hp, f"Decision Log · ADR-{an} / ADR-{cn} · {src['title']}", rtl, size=8, color=GREY)
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(fp, t["page"] + " ", rtl, size=8, color=GREY); field(fp, "PAGE")
    def fig(i):
        fign[0] += 1
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(pngs[i]), width=Cm(16.5))
        cp = para(doc, "", rtl, after=8); run(cp, f"{t['fig']} {fign[0]}. ", rtl, bold=True, size=8.5); run(cp, t["caps"][i], rtl, size=8.5, color=GREY)
    def madr(r, no, status, chosen):
        heading(doc, f"ADR-{no}: {plain(r['title'])}", rtl, 2)
        rows = [[t["status"], status], [t["date"], d["adr"]["date"]], [t["deciders"], plain(a["deciders"])],
                [t["context"], plain(a["context"]) + " " + plain(a["problem"])],
                [t["drivers"], " · ".join(f"D{i+1} {plain(x['name'])}" for i, x in enumerate(src["drivers"]))],
                [t["options"], " · ".join(f"{k} {names[k]}" for k in KEYS)],
                [t["outcome"], f"{t['chosen']} {chosen}: {names[chosen]}. {plain(r['because'])}"],
                [t["good"], " • ".join(plain(x) for x in r["good"])], [t["bad"], " • ".join(plain(x) for x in r["bad"])],
                [t["confirm"], plain(r["confirm"])]]
        if r.get("more"): rows.append([t["more"], plain(r["more"])])
        table(doc, [t["f"], f"ADR-{no}"], rows, rtl, [3.8, 13.2], first_bold=True, hl_row=6)
    # cover
    p = para(doc, "", rtl, after=2); run(p, "DECISION LOG · " + t["kind"], rtl, bold=True, size=9, color=ACC)
    p = para(doc, "", rtl, after=10); run(p, f"ADR-{an} (Accepted)  ·  ADR-{cn} (Proposed)  ·  MADR", rtl, size=9, color=GREY)
    para(doc, src["title"], rtl, size=30, bold=True, after=6)
    para(doc, plain(src["subtitle"]), rtl, size=12.5, color=GREY, after=12)
    p = para(doc, "", rtl, after=10)
    for k in KEYS:
        run(p, f"  {k} · {names[k]}  ", rtl, bold=k == d["adr"]["chosen"], size=10, color=ACC if k == d["adr"]["chosen"] else GREY)
    table(doc, [k[1] for k in doc_["kpis"]], [[k[0] for k in doc_["kpis"]]], rtl)
    p = para(doc, "", rtl, after=4); run(p, t["abstract"], rtl, bold=True, size=11, color=ACC)
    para(doc, doc_["abstract"], rtl, size=10.5, after=12)
    table(doc, t["meta"], [[f"ADR-{an} · ADR-{cn}", "Accepted · Proposed", plain(a["deciders"]), meta["date_" + lang]]], rtl)
    doc.add_page_break()
    heading(doc, t["ctrl"], rtl, 2)
    table(doc, t["ctrl_rows"], [[f"DL/{meta['id']}", doc_["version"], doc_["date"], doc_["classification"], t["authors"], t["template"]]], rtl, [3, 1.6, 2.4, 4.2, 3, 2.8])
    heading(doc, t["toc"], rtl, 2)
    for i, s in enumerate(sect): p = para(doc, "", rtl, after=2); run(p, f"{i+1}   ", rtl, bold=True, color=ACC); run(p, s, rtl)
    for x in t["app"]: p = para(doc, "", rtl, after=2); run(p, x, rtl)
    doc.add_page_break()
    heading(doc, sect[0], rtl, 1, "1")
    for x in doc_["summary"]: para(doc, x, rtl)
    heading(doc, t["oneline"], rtl, 2); para(doc, plain(a["title"]), rtl, bold=True, color=ACC)
    heading(doc, t["flip"], rtl, 2); bullets(doc, [x["label"] for x in src["tripwires"]["items"] if x["w"]], rtl)
    heading(doc, sect[1], rtl, 1, "2"); para(doc, plain(a["context"]), rtl); para(doc, t["problem"] + ": " + plain(a["problem"]), rtl, bold=True)
    fig(0); table(doc, [t["question"], t["evid"], t["push"]], S["questions"], rtl, [4.6, 10, 2.4], first_bold=True)
    heading(doc, sect[2], rtl, 1, "3")
    table(doc, [t["n"], t["drv"], t["q"], t["ev"], t["src"]], S["drivers"], rtl, [1, 2.8, 3.6, 7.6, 2])
    heading(doc, sect[3], rtl, 1, "4"); fig(1)
    table(doc, [t["opt"], t["opt"], t["tag"], t["short"], t["scen"]], S["options"], rtl, [1, 2.6, 2.4, 4, 7])
    heading(doc, t["proscons"], rtl, 2)
    for k, nm, pr, co, mo in S["optdetail"]:
        p = para(doc, "", rtl, after=2); run(p, f"{k} · {nm}", rtl, bold=True, size=10.5, color=ACC)
        table(doc, [t["pros"], t["cons"], t["monday"]], [[" • ".join(pr), " • ".join(co), " • ".join(mo)]], rtl, [5.4, 6.2, 5.4])
    heading(doc, sect[4], rtl, 1, "5")
    for x in doc_["methodology"][1:3]: para(doc, x, rtl)
    fig(2)
    table(doc, [t["drv"], t["opt"], t["score"], t["reason"]], S["scores"], rtl, [3.4, 3, 1.2, 9.4])
    heading(doc, t["persona"], rtl, 2)
    n = len(d["drivers"])
    table(doc, [t["persona"], t["role"], t["lens"]] + [f"D{i+1}" for i in range(n)], S["people"], rtl, [1.8, 2.8, 4.6] + [7.8 / n] * n, first_bold=True)
    fig(3); table(doc, [t["profile"]] + KEYS + [t["winner"]], S["profs"], rtl, [3.6, 1.6, 1.6, 1.6, 1.6, 7], first_bold=True)
    heading(doc, sect[5], rtl, 1, "6"); fig(4); fig(5)
    table(doc, [t["drv"], t["from_"], t["alone"]], S["flips"], rtl, [6, 3, 8], first_bold=True)
    heading(doc, t["ins"], rtl, 2); bullets(doc, src["matrix"]["insights"], rtl)
    doc.add_page_break()
    heading(doc, sect[6], rtl, 1, "7"); madr(a, an, "Accepted", d["adr"]["chosen"])
    doc.add_page_break()
    heading(doc, sect[7], rtl, 1, "8"); madr(c, cn, "Proposed", d["counter"]["chosen"]); fig(6)
    heading(doc, t["cmp"], rtl, 2); table(doc, [t["f"], f"ADR-{an}", f"ADR-{cn}"], S["diff"], rtl, [3.4, 6.8, 6.8], first_bold=True)
    heading(doc, sect[8], rtl, 1, "9"); para(doc, plain(src["machine"]["intro"]), rtl); fig(7)
    table(doc, [t["toggle"], t["state"], t["value"]], [[t["base"], plain(src["machine"]["base"]["label"]), "+" + str(d["machine"]["base"]["v"])]] + S["toggles"], rtl, [5.6, 8.6, 2.8])
    table(doc, [t["preset"], t["sev"], t["result"]], S["presets"], rtl, [6, 2.4, 8.6], first_bold=True)
    para(doc, t["note_model"], rtl, size=8.5, color=GREY)
    heading(doc, sect[9], rtl, 1, "10"); para(doc, plain(src["tripwires"]["intro"]), rtl)
    table(doc, [t["wire"], t["w"], t["src"]], S["wires"], rtl, [8.6, 1.6, 6.8])
    heading(doc, sect[10], rtl, 1, "11")
    for k, hd, x in S["lessons"]:
        p = para(doc, "", rtl, after=4); run(p, k + " · ", rtl, bold=True, size=9, color=ACC); run(p, hd + ". ", rtl, bold=True); run(p, x, rtl)
    doc.add_page_break()
    heading(doc, t["app"][0], rtl, 1); table(doc, [t["term"], t["defn"]], gl, rtl, [4.8, 12.2], first_bold=True)
    heading(doc, t["app"][1], rtl, 1); bullets(doc, doc_["methodology"], rtl)
    heading(doc, t["app"][2], rtl, 1); heading(doc, t["assum"], rtl, 2); bullets(doc, doc_["assumptions"], rtl); heading(doc, t["openq"], rtl, 2); bullets(doc, doc_["openQuestions"], rtl)
    heading(doc, t["app"][3], rtl, 1)
    heading(doc, t["formula"], rtl, 2); para(doc, "score(option) = Σ (weight_d × score_d,option) / (Σ weight_d × 5) × 100", False, size=9, align=WD_ALIGN_PARAGRAPH.LEFT)
    heading(doc, t["worked"], rtl, 2); para(doc, S["worked"], False, size=9, align=WD_ALIGN_PARAGRAPH.LEFT)
    heading(doc, t["steps"], rtl, 2); bullets(doc, [f"{x}: {y}" for x, y in S["steps"]], rtl, numbered=True)
    heading(doc, t["app"][4], rtl, 1); bullets(doc, doc_["references"], rtl)
    doc.core_properties.title = src["title"]; doc.core_properties.author = "Decision Log"
    doc.save(out)

# ------------------------------------------------------------------ main
def main():
    item = sys.argv[1]
    folder = ROOT / "items" / item
    d = json.loads((folder / "item.json").read_text(encoding="utf-8"))
    en = json.loads((folder / "doc-en.json").read_text(encoding="utf-8"))
    GLOSSARY.update(d["glossary"])
    issue = datetime.date.fromisoformat(d["issue"])
    meta = {"id": d["id"], "date_he": d["sourceDateLabel"], "date_en": f"{issue.strftime('%B')} {issue.day}, {issue.year}"}
    out = folder / "docs"; out.mkdir(exist_ok=True)
    work = ROOT / ".docbuild"; shutil.rmtree(work, ignore_errors=True); work.mkdir()
    from playwright.sync_api import sync_playwright
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        pg = b.new_page(device_scale_factor=2)
        for lang in ("he", "en"):
            src, names, gl = model(d, en, lang)
            figs, X = make_figs(d, src, names, lang)
            S = sections(d, src, names, lang, X)
            base = f"decision-log-{item}-{lang}"
            pngs = []
            for i, s in enumerate(figs):
                hp = work / f"{lang}-fig{i}.html"
                hp.write_text(f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/kit/fonts.css"><style>body{{margin:0;background:#fff}}svg{{display:block}}</style></head><body>{s}</body></html>', encoding="utf-8")
                pg.goto(f"{SERVER}/.docbuild/{hp.name}", wait_until="networkidle"); pg.evaluate("document.fonts.ready")
                png = work / f"{lang}-fig{i}.png"; pg.locator("svg").first.screenshot(path=str(png)); pngs.append(png)
            build_docx(d, src, names, gl, lang, meta, pngs, X, S, out / f"{base}.docx")
            pages = None
            for _ in range(2):
                (work / f"{base}.html").write_text(build_html(d, src, names, gl, lang, meta, figs, X, S, pages), encoding="utf-8")
                pg.goto(f"{SERVER}/.docbuild/{base}.html", wait_until="networkidle"); pg.evaluate("document.fonts.ready")
                pg.pdf(path=str(out / f"{base}.pdf"), format="A4", print_background=True, prefer_css_page_size=True, display_header_footer=True,
                       header_template=f'<div style="font:7px Arial;color:#999;width:100%;padding:0 16mm;text-align:{"right" if lang == "he" else "left"}">Decision Log · ADR-{d["adr"]["no"]} / ADR-{d["counter"]["no"]}</div>',
                       footer_template='<div style="font:7.5px Arial;color:#888;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
                pages = find_pages(out / f"{base}.pdf")
        b.close()
    subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "60", "-png", "-singlefile", str(out / f"decision-log-{item}-he.pdf"), str(out / "cover-he")], check=True)
    shutil.rmtree(work)
    for f in sorted(out.iterdir()): print("wrote", f.relative_to(ROOT), f.stat().st_size // 1024, "KB")

if __name__ == "__main__":
    main()
