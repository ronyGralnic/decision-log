#!/usr/bin/env python3
"""Decision Log · blank MADR templates (Hebrew + English DOCX) → assets/templates/adr-template-{he,en}.docx

Each field carries a one-line instruction and an example from the first item, plus an empty decision matrix.
Usage:  python3 tools/build_template.py
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_docs import Document, Pt, Cm, OxmlElement, WD_ALIGN_PARAGRAPH, qn, para, run, heading, table, set_rtl_par, field, ACC, GREY

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = {
 "he": dict(title="<מה הוחלט, במשפט קצר>", kind="DECISION LOG · תבנית ADR (MADR)", intro="מלאו שדה אחרי שדה, לפי הסדר. ההנחיה באפור, ואחריה דוגמה. מחקו את ההנחיות לפני שמפרסמים.",
   fields=[("סטטוס", "Proposed / Accepted / Superseded by ADR-NNNN / Deprecated.", "Accepted"),
           ("תאריך ומקבלי החלטה", "מי החליט, ומתי.", "2026-11-14 · מערכת העיתון"),
           ("הקשר ובעיה", "2–4 משפטים: מה קורה עכשיו, ומה השאלה שצריך להכריע. אם יש בעצם שתי שאלות, הפרידו ביניהן.", "קריסה בשוק סבירה. השאלה: האם היא תהפוך למשבר?"),
           ("גורמי החלטה", "רשימה ממוספרת D1, D2… לכל גורם: שאלה, ראיה, מקור.", "D2 מבנה המימון: בהון או בחוב? רוב המימון בהון (הדיווח)."),
           ("אפשרויות שנשקלו", "לפחות שלוש: ההחלטה, ההפך שלה, ו\"לדחות\". לכל אחת: מה עושים ביום שני בבוקר.", "A משבר מערכתי · B קריסה מרוסנת · C אין קריסה · D לדחות"),
           ("ההחלטה ונימוקה", "\"נבחרה אפשרות X, כי…\". משפט אחד, ואחריו הנימוק מהמטריצה.", "נבחרה B: הצינורות שהופכים קריסה למשבר סגורים ברובם."),
           ("השלכות", "טוב: מה מרוויחים. רע: מה המחיר. בלי \"רע\" זה לא ADR כן.", "רע: פגיעים יותר לזעזוע נוסף."),
           ("אימות", "איך נדע בדיעבד שצדקנו או טעינו.", "אם יגיע מיתון, הוא רדוד כמו 2001."),
           ("חוטי מעידה", "תנאים מוגדרים מראש שיחזירו את ההחלטה לשולחן. וגם מה לא אמור להזיז אותה.", "אשראי למשקי בית מעל המגמה."),
           ("ADR נגדי", "קישור ל-ADR שמגיע להחלטה ההפוכה מאותו הקשר, בגרסה החזקה שלו.", "ADR-0002: להתכונן למשבר מערכתי.")],
   mx="מטריצת החלטה (ציון 1–5 בכל תא, משקל 0–5 לכל גורם)", drv="גורם", w="משקל", tot="ציון משוקלל", formula="ציון = Σ(משקל × ציון) / (Σמשקלות × 5) × 100", page="עמוד"),
 "en": dict(title="<what was decided, in one short sentence>", kind="DECISION LOG · ADR TEMPLATE (MADR)", intro="Fill in field by field, in order. The instruction is in grey, then an example. Delete the instructions before publishing.",
   fields=[("Status", "Proposed / Accepted / Superseded by ADR-NNNN / Deprecated.", "Accepted"),
           ("Date and deciders", "Who decided, and when.", "2026-11-14 · the editorial board"),
           ("Context and problem statement", "2-4 sentences: what is happening and the question to decide. If there are really two questions, separate them.", "A market crash is likely. Question: will it become a crisis?"),
           ("Decision drivers", "Numbered D1, D2… For each: a question, evidence, source.", "D2 Funding structure: equity or debt? Mostly equity (report)."),
           ("Considered options", "At least three: the decision, its opposite, and \"defer\". For each: what we do on Monday morning.", "A systemic crisis · B contained crash · C no crash · D defer"),
           ("Decision outcome", "\"Chosen option X, because…\". One sentence, then the matrix-based justification.", "Chosen B: the channels that turn a crash into a crisis are mostly closed."),
           ("Consequences", "Good: what we gain. Bad: the price. Without \"bad\" it is not an honest ADR.", "Bad: more exposed to a second shock."),
           ("Confirmation", "How we will know, afterwards, whether we were right.", "If a recession comes, it is shallow, like 2001."),
           ("Tripwires", "Conditions set in advance that reopen the decision, and what should not move it.", "Household credit above trend."),
           ("Counter-ADR", "Link to the ADR that reaches the opposite decision from the same context, in its strongest form.", "ADR-0002: prepare for a systemic crisis.")],
   mx="Decision matrix (score 1-5 per cell, weight 0-5 per driver)", drv="Driver", w="Weight", tot="Weighted score", formula="score = Σ(weight × score) / (Σweights × 5) × 100", page="Page"),
}

def build(lang):
    rtl = lang == "he"; f = F[lang]
    doc = Document(); sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.9); sec.top_margin = sec.bottom_margin = Cm(1.8)
    if rtl: sec._sectPr.append(OxmlElement("w:bidi"))
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10); st.element.rPr.rFonts.set(qn("w:cs"), "Arial")
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; run(fp, f["page"] + " ", rtl, size=8, color=GREY); field(fp, "PAGE")
    p = para(doc, "", rtl, after=4); run(p, f["kind"], rtl, bold=True, size=9, color=ACC)
    p = para(doc, "", rtl, after=2); run(p, "ADR-NNNN", False, bold=True, size=12, color=GREY, mono=True)
    para(doc, f["title"], rtl, size=22, bold=True, after=8)
    para(doc, f["intro"], rtl, size=9.5, color=GREY, after=10)
    for i, (name, how, ex) in enumerate(f["fields"], 1):
        heading(doc, name, rtl, 2, f"{i:02d}")
        para(doc, how, rtl, size=9, color=GREY, after=2)
        p = para(doc, "", rtl, size=9, after=2); run(p, ("לדוגמה: " if rtl else "e.g. ") + ex, rtl, size=9, color=GREY)
        para(doc, "", rtl, after=12)
    heading(doc, f["mx"], rtl, 2)
    table(doc, [f["drv"], f["w"], "A", "B", "C", "D"], [[f"D{i}", "", "", "", "", ""] for i in range(1, 9)] + [[f["tot"], "", "", "", "", ""]], rtl, [6, 2.2, 2.2, 2.2, 2.2, 2.2], first_bold=True)
    para(doc, f["formula"], False, size=9, color=GREY, align=WD_ALIGN_PARAGRAPH.LEFT)
    out = ROOT / "assets" / "templates" / f"adr-template-{lang}.docx"; out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out); print("wrote", out.relative_to(ROOT))

for lang in ("he", "en"): build(lang)
