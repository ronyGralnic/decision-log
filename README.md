# Decision Log

Editorials from the news, rewritten as Architecture Decision Records, in Hebrew. Part of the Desk family.
Live: https://ronygralnic.github.io/decision-log/

Every leader reaches a decision. Each item rewrites it the way engineers record one (MADR): context and problem,
decision drivers, at least three considered options, the outcome and its price. Then the reader weighs it:
a weighted decision matrix with live weights and fictional personas as weight presets, a tipping-point chart,
and the share of all possible weightings each option wins. Every item also ships a **counter-ADR** that reaches the
opposite decision from the same context (a steelman, not a straw man), **tripwires** that supersede the decision
(and decoys that should not), and a "what would you decide?" check against your own weights.

Every item ships a professional decision-record pack in Hebrew and English (DOCX + PDF): cover, document control,
contents with real page numbers, both ADRs in full MADR, all matrix scores with reasons, sensitivity analysis,
the transmission model, tripwires, glossary and a step-by-step reproduction appendix, with 8 RTL-aware figures.
A blank MADR template (HE/EN) lives in `assets/templates/`.

## Structure
```
index.html, about.html        home (git-log strip, MADR anatomy, how to read, gallery + filters) and about
assets/                       site identity (site.css), item renderer (item.js), gallery (home.js), favicon, og.png, templates/
kit/                          shared Desk kit: tokens, RTL typography, dark mode, glossary popovers, fonts
templates/item.html           page shell for an item (title/OG filled in by tools/build_item.py)
items/index.json              gallery index (source)          items/data.js   → window.DESK_INDEX (generated)
items/<ID>/                   item.json (all content, source)  data.js        → window.DESK_ITEM  (generated)
                              doc-en.json (English overlay for the documents), index.html, og.png, docs/*.docx|pdf
tools/                        build_item.py · og.py · build_docs.py · charts.py · build_template.py · check.py
interview/                    private notes, git-ignored
```

## Works from disk too
Pages read their data from generated `data.js` files through a plain `<script>` tag, so the whole site opens straight
from `file://` as well as from GitHub Pages. All links point at real files (`…/index.html`). Edit the JSON, then run
`build_item.py`. Never edit `data.js` by hand. `check.py` runs every page over http **and** file://.

## Adding an item (no engine changes)
```bash
mkdir items/<ID> && $EDITOR items/<ID>/item.json items/<ID>/doc-en.json
python3 -m http.server 8765 &                 # tools below expect the site on :8765
python3 tools/build_item.py <ID>              # validates, then index.html, data.js, items/index.json, items/data.js
python3 tools/og.py <ID>                      # og.png
python3 tools/build_docs.py <ID>              # docs/ (he/en, docx/pdf) + cover preview
python3 tools/check.py --item <ID>            # http + file:// × 1280/390 × light/dark, console, overflow, every interaction
```
Tools need `pip install playwright python-docx`, Chrome/Chromium and poppler (`pdftoppm`, `pdftotext`).

## item.json in brief
Inline markup in any text field: `**bold**`, `[[termId]]` or `[[termId|label]]` (term must exist in `glossary`; don't wrap a term in bold).
`hero{lines, question}` · `trailer` · `minute{scenes[{title,text,viz:share|drops|eras|verdict}], quote}` (≤1 quote, <15 words) ·
`teach{section:{what,why,how}}` · `primer{fields}` (MADR anatomy) · `questions{dials[{q,start,evidence[{t,d}],verdict,tone}]}` ·
`drivers[{id,icon,name,q,evidence,src}]` · `machine{base,toggles,presets,bands}` · `options[{key,name,tag,short,scenario,monday,pros,cons,curve}]` ·
`matrix{scores{driver:{A:[1-5,reason]…}}, people[{weights…}], tipping{from,to}, insights}` · `adr{…MADR, chosen}` · `tripwires{threshold,items[{w,decoy?}]}` ·
`counter{…MADR, chosen, weightsFrom, diff}` · `choose{responses}` · `rebuild{steps,cards,quiz}` · `takeaways` · `docs` · `doc{…}` · `bridges` · `glossary`.

## Analytics
GoatCounter (`decision-log`), loaded only on `*.github.io`.

Content is summarised in our own words from leaders in The Economist; charts are not reproduced. Educational analysis, not investment or policy advice.
