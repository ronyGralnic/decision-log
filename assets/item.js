/* =========================================================================
   Decision Log · item renderer
   Reads window.DESK_ITEM (./data.js, generated from item.json) and builds the ADR page.
   Adding an item = adding a folder. Nothing in this file is item-specific.
   ========================================================================= */
(function(){
  "use strict";
  var h = Desk.h, rich = Desk.rich, P = Desk.p;
  var REDUCED = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var KEYS = ["A", "B", "C", "D"];
  var root = document.getElementById("item");
  var D = null;            // item data
  var OPT = {};            // key -> option
  var DRV = [];            // driver ids in order
  var bus = {w:null, touched:false, preset:null, on:[]};   // shared matrix state (weights) for the "choose" station
  function emit(){ bus.on.forEach(function(f){ f(); }); }

  function svg(markup, cls){ var s = h("span", {class:"fig " + (cls || ""), "aria-hidden":"true"}); s.innerHTML = markup; return s; }
  function inView(el, cb, margin){
    if (REDUCED || !("IntersectionObserver" in window)) { setTimeout(cb, 0); return; }
    var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if (e.isIntersecting){ io.disconnect(); cb(); } }); }, {rootMargin: margin || "0px 0px -12% 0px"});
    io.observe(el);
  }
  function fmt1(x){ return (Math.round(x * 10) / 10).toFixed(1).replace(/\.0$/, ""); }

  /* ---------- original stroke icons ---------- */
  var I = {
    globe:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z"/></svg>',
    stack:'<svg viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/><path d="M3 17.5l9 5 9-5"/></svg>',
    shield:'<svg viewBox="0 0 24 24"><path d="M12 3l8 3v6c0 5-3.5 8.3-8 9-4.5-.7-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>',
    home:'<svg viewBox="0 0 24 24"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></svg>',
    nodes:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><circle cx="4" cy="5" r="2"/><circle cx="20" cy="5" r="2"/><circle cx="4" cy="19" r="2"/><circle cx="20" cy="19" r="2"/><path d="M6 6l4 4M18 6l-4 4M6 18l4-4M18 18l-4-4"/></svg>',
    bolt:'<svg viewBox="0 0 24 24"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
    gauge:'<svg viewBox="0 0 24 24"><path d="M4 18a9 9 0 1 1 16 0"/><path d="M12 15l5-6"/><circle cx="12" cy="15" r="1.5"/></svg>',
    clock:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    person:'<svg viewBox="0 0 24 24"><circle cx="12" cy="7" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/></svg>',
    doc:'<svg viewBox="0 0 24 24"><path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h8M9 17h6"/></svg>',
    check:'<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    x:'<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    plus:'<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
    minus:'<svg viewBox="0 0 24 24"><path d="M5 12h14"/></svg>',
    info:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
    target:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/></svg>',
    help:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7v.5M12 17v.5"/></svg>',
    wrench:'<svg viewBox="0 0 24 24"><path d="M14.7 6.3a4 4 0 0 0 5 5L21 13l-8 8-2-2 6.5-6.5a4 4 0 0 1-5-5L10 5 8 7 6 5l3-3z"/></svg>',
    fork:'<svg viewBox="0 0 24 24"><path d="M21 12H13M13 12c-3 0-4-6-8-6M13 12c-3 0-4 6-8 6"/><circle cx="4" cy="6" r="1.6"/><circle cx="4" cy="18" r="1.6"/></svg>',
    flag:'<svg viewBox="0 0 24 24"><path d="M5 21V4M5 4h11l-2 4 2 4H5"/></svg>',
    arrowD:'<svg viewBox="0 0 24 24"><path d="M12 5v14M6 13l6 6 6-6"/></svg>',
    spark:'<svg viewBox="0 0 24 24"><path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/></svg>'
  };
  function icon(n, cls){ return svg(I[n] || I.info, "ico " + (cls || "")); }

  /* ---------- original flat avatars (same family as After Action) ---------- */
  function avatar(a){
    var hair = "";
    if (a.style === "bun") hair = '<circle cx="50" cy="20" r="11" fill="' + a.hair + '"/><path d="M27 44c0-15 10-23 23-23s23 8 23 23c-4-8-12-12-23-12s-19 4-23 12z" fill="' + a.hair + '"/>';
    if (a.style === "long") hair = '<path d="M24 70V44c0-16 11-25 26-25s26 9 26 25v26c-5-3-6-10-6-18 0-6-2-14-7-17-6 4-16 6-26 5-4 4-5 10-5 14 0 8-2 13-8 16z" fill="' + a.hair + '"/>';
    if (a.style === "short") hair = '<path d="M28 42c0-14 9-21 22-21s22 7 22 21c-6-6-14-8-22-8s-16 2-22 8z" fill="' + a.hair + '"/>';
    var glasses = a.glasses ? '<g fill="none" stroke="#2a2a2a" stroke-width="2"><circle cx="41" cy="50" r="6"/><circle cx="59" cy="50" r="6"/><path d="M47 50h6"/></g>' : "";
    var ear = a.earrings ? '<circle cx="28.5" cy="58" r="2.5" fill="#f2b705"/><circle cx="71.5" cy="58" r="2.5" fill="#f2b705"/>' : "";
    var m = '<svg viewBox="0 0 100 100" role="img" aria-hidden="true"><circle cx="50" cy="50" r="50" fill="' + a.bg + '"/>' +
      '<path d="M14 100c2-20 17-30 36-30s34 10 36 30z" fill="' + a.shirt + '"/><rect x="43" y="60" width="14" height="14" rx="5" fill="' + a.skin + '"/>' +
      (a.style === "long" ? hair : "") + '<ellipse cx="50" cy="48" rx="21" ry="24" fill="' + a.skin + '"/>' +
      '<ellipse cx="29" cy="51" rx="3.5" ry="5" fill="' + a.skin + '"/><ellipse cx="71" cy="51" rx="3.5" ry="5" fill="' + a.skin + '"/>' +
      (a.style !== "long" ? hair : "") + ear + '<circle cx="41.5" cy="50" r="2.2" fill="#2a2a2a"/><circle cx="58.5" cy="50" r="2.2" fill="#2a2a2a"/>' +
      '<path d="M43 61c4 3 10 3 14 0" fill="none" stroke="#6b3b2a" stroke-width="2.2" stroke-linecap="round"/>' + glasses + '</svg>';
    return svg(m, "avatar");
  }
  function okey(k){ return h("span", {class:"okey o" + k, "aria-hidden":"true"}, k); }

  /* ---------- matrix maths (shared) ---------- */
  function totals(w){
    var sw = 0, out = {};
    DRV.forEach(function(c){ sw += +w[c] || 0; });
    KEYS.forEach(function(k){
      var s = 0; DRV.forEach(function(c){ s += (+w[c] || 0) * D.matrix.scores[c][k][0]; });
      out[k] = sw ? s / sw / 5 * 100 : 0;
    });
    return out;
  }
  function winner(t){
    var best = null, top = -1, tie = false;
    KEYS.forEach(function(k){ if (t[k] > top + 1e-9){ top = t[k]; best = k; tie = false; } else if (Math.abs(t[k] - top) < 1e-9) tie = true; });
    return top <= 0 ? null : (tie ? "tie" : best);
  }
  function person(id){ return D.matrix.people.filter(function(p){ return p.id === id; })[0]; }
  function mix(a, b, t){ var o = {}; DRV.forEach(function(c){ o[c] = a[c] * (1 - t) + b[c] * t; }); return o; }
  function tippingPoint(){
    var A = person(D.matrix.tipping.from).weights, B = person(D.matrix.tipping.to).weights, w0 = winner(totals(A));
    for (var i = 0; i <= 100; i++){ var w = winner(totals(mix(A, B, i / 100))); if (w !== w0) return {t:i, from:w0, to:w}; }
    return null;
  }
  var SPACE = null;
  function weightSpace(){       // every integer weight combination 0..5 (6^8 − 1); counts the strict winner of each
    if (SPACE) return SPACE;
    var n = DRV.length, S = DRV.map(function(c){ return KEYS.map(function(k){ return D.matrix.scores[c][k][0]; }); });
    var cnt = {A:0, B:0, C:0, D:0, tie:0}, total = 0, w = new Array(n).fill(0), i, j;
    var combos = Math.pow(6, n);
    for (var idx = 1; idx < combos; idx++){
      i = 0; while (w[i] === 5){ w[i] = 0; i++; } w[i]++;
      var s0 = 0, s1 = 0, s2 = 0, s3 = 0;
      for (j = 0; j < n; j++){ var x = w[j]; if (x){ var r = S[j]; s0 += x * r[0]; s1 += x * r[1]; s2 += x * r[2]; s3 += x * r[3]; } }
      var m = Math.max(s0, s1, s2, s3), c = (s0 === m) + (s1 === m) + (s2 === m) + (s3 === m);
      total++;
      if (c > 1) cnt.tie++; else cnt[s0 === m ? "A" : s1 === m ? "B" : s2 === m ? "C" : "D"]++;
    }
    SPACE = {total:total, cnt:cnt};
    return SPACE;
  }

  /* ================================================================ */
  function fail(err){
    root.innerHTML = "";
    root.append(h("div", {class:"wrap loading"}, h("p", null, "לא הצלחנו לטעון את הפריט."), h("p", {class:"small"}, String(err.message || err))));
    if (window.console) console.error(err);
  }

  function why3(t){
    if (!t) return null;
    return h("div", {class:"why3", role:"note", "aria-label":"למה השלב הזה"},
      h("div", null, icon("target"), h("span", null, h("b", null, "מה עושים כאן"), h("span", {class:"t"}, rich(t.what)))),
      h("div", null, icon("help"), h("span", null, h("b", null, "למה עכשיו"), h("span", {class:"t"}, rich(t.why)))),
      h("div", null, icon("wrench"), h("span", null, h("b", null, "איך עושים לבד"), h("span", {class:"t"}, rich(t.how)))));
  }

  function render(d){
    D = d;
    d.options.forEach(function(o){ OPT[o.key] = o; });
    DRV = d.drivers.map(function(x){ return x.id; });
    Desk.terms.init(d.glossary);
    document.title = d.title + " · Decision Log";
    root.innerHTML = "";
    var sections = [];
    function section(id, no, title, field, intro, bodyFn, wide){
      sections.push({id:id, title:title});
      if (d.bridges && d.bridges[id]) root.append(h("div", {class:"bridge"}, h("span", null, rich(d.bridges[id]))));
      root.append(h("section", {id:id, class:"sec sec-" + id, "aria-labelledby":id + "-h"},
        h("div", {class: wide === false ? "wrap" : "wrap-wide"},
          h("div", {class:"sec-head"}, no ? h("span", {class:"no"}, no) : null, h("h2", {id:id + "-h"}, title), field ? h("span", {class:"field", dir:"ltr"}, field) : null),
          intro ? P(intro, "sec-intro") : null,
          why3(d.teach && d.teach[id]),
          bodyFn())));
    }

    header(d);
    root.append(h("section", {class:"wrap-wide", id:"open", "aria-label":"פתיחה", style:{paddingBlock:"8px 0"}}, P(d.trailer, "trailer")));
    sections.push({id:"open", title:"פתיחה"});

    section("minute", "00", "הסיפור בדקה", "Summary", null, function(){ return minute(d.minute); });
    section("primer", "01", "מה זה ADR?", "MADR", d.primer.intro, function(){ return primer(d.primer); });
    section("questions", "02", "שתי שאלות, לא אחת", "Context and Problem Statement", d.questions.intro, function(){ return dials(d.questions); });
    section("drivers", "03", "גורמי ההחלטה", "Decision Drivers", null, function(){ return drivers(d.drivers); });
    section("machine", "04", "מתי קריסה הופכת למשבר?", "Context · transmission model", d.machine.intro, function(){ return machine(d.machine); });
    section("options", "05", "ארבע אפשרויות", "Considered Options", null, function(){ return options(d.options); });
    section("matrix", "06", "מטריצת ההחלטה", "Decision Outcome · justification", d.matrix.intro, function(){ return matrix(d.matrix); });
    section("decision", "07", "ההחלטה: ADR-" + d.adr.no, "ADR-" + d.adr.no, null, function(){ return decision(d.adr, d.tripwires); });
    section("counter", "08", "ה-ADR הנגדי", "ADR-" + d.counter.no, d.counter.intro, function(){ return counter(d.counter); });
    section("choose", "09", "מה הייתם מחליטים?", "Your decision", d.choose.intro, function(){ return choose(d.choose); });
    section("rebuild", "10", "לשחזר לבד", "Rebuild it yourself", null, function(){ return rebuild(d.rebuild); });
    section("takeaways", null, "מה לקחתי מזה", "Lessons", null, function(){ return lessons(d.takeaways); });
    section("docs", null, "המסמכים", "Documents", d.docsIntro, function(){ return docs(d); });

    var rail = document.getElementById("rail");
    if (rail){
      rail.innerHTML = ""; rail.append(h("p", null, "בפריט"));
      sections.forEach(function(s){ rail.append(h("a", {href:"#" + s.id, "data-s":s.id}, s.title)); });
      var links = rail.querySelectorAll("a");
      if ("IntersectionObserver" in window){
        var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if (e.isIntersecting) links.forEach(function(a){ a.classList.toggle("on", a.getAttribute("data-s") === e.target.id); }); }); }, {rootMargin:"-30% 0px -60% 0px"});
        sections.forEach(function(s){ var el = document.getElementById(s.id); if (el) io.observe(el); });
      }
    }
    var bar = document.querySelector(".progress i");
    if (bar){
      var upd = function(){ var de = document.documentElement, max = de.scrollHeight - de.clientHeight; bar.style.width = (max > 0 ? de.scrollTop / max * 100 : 0) + "%"; };
      window.addEventListener("scroll", upd, {passive:true}); upd();
    }
    if (location.hash){ var tgt = document.getElementById(location.hash.slice(1)); if (tgt) setTimeout(function(){ tgt.scrollIntoView(); }, 60); }
  }

  /* ================================================================ */
  /* header: meta, title, hook lines + the fork                        */
  /* ================================================================ */
  function header(d){
    var lines = h("ol", {class:"hook"}, d.hero.lines.map(function(l){ return h("li", null, rich(l)); }));
    var q = h("p", {class:"hook-q"}, rich(d.hero.question));
    var fig = forkFigure(d);
    root.append(h("header", {class:"adr-head wrap-wide"},
      h("div", {class:"meta"},
        h("span", {class:"adr-id", dir:"ltr"}, "ADR-" + d.adrNo + " · " + d.id),
        h("span", {class:"stamp acc", dir:"ltr"}, d.status),
        h("span", {class:"tag"}, d.country), h("span", {class:"tag"}, d.domain)),
      h("h1", null, d.title),
      h("p", {class:"sub"}, rich(d.subtitle)),
      h("div", {class:"hero-grid"}, h("div", null, lines, q), fig),
      h("div", {class:"facts"},
        h("span", null, "זמן קריאה: ", h("b", null, d.readingMinutes + " דק׳")),
        h("span", null, "מקור: ", h("b", null, "מאמר מערכת, The Economist, " + d.sourceDateLabel)))));
    var lis = lines.querySelectorAll("li");
    var go = function(){
      if (REDUCED){ lis.forEach(function(li){ li.classList.add("on"); }); q.classList.add("on"); return; }
      lis.forEach(function(li, i){ setTimeout(function(){ li.classList.add("on"); }, 250 + i * 650); });
      setTimeout(function(){ q.classList.add("on"); }, 250 + lis.length * 650);
    };
    go();
  }
  function forkFigure(d){
    var W = 520, H = 300, fx = 330, y0 = 150, ys = [42, 114, 186, 258];
    var parts = ['<svg viewBox="0 0 ' + W + ' ' + H + '" direction="ltr" role="img" aria-label="מזלג: ארבע דרכים, ונבחרה דרך B">'];
    d.options.forEach(function(o, i){
      var y = ys[i], chosen = o.key === d.adr.chosen;
      var path = "M" + fx + " " + y0 + " C 270 " + y0 + " 250 " + y + " 190 " + y + " L 56 " + y;
      parts.push('<path class="road br o' + o.key + (chosen ? " on" : "") + '" pathLength="1" d="' + path + '" style="stroke:var(--o);' + (chosen ? "--len:1;--d:.9s" : "opacity:0;transition:opacity .6s " + (1.2 + i * .15) + "s") + '"/>');
      parts.push('<g class="o' + o.key + '"><circle cx="38" cy="' + y + '" r="16" style="fill:var(--o)"/><text class="kk" x="38" y="' + (y + 5) + '" text-anchor="middle">' + o.key + '</text></g>');
      parts.push('<text class="lab" x="122" y="' + (y - 11) + '" text-anchor="middle" direction="rtl">' + Desk.esc(o.name) + '</text>');
      parts.push('<text class="sl" x="122" y="' + (y + 21) + '" text-anchor="middle" direction="rtl">' + Desk.esc(o.tag) + (chosen ? " · נבחרה" : "") + '</text>');
    });
    parts.push('<path class="road trunk" pathLength="1" d="M ' + (W - 18) + ' ' + y0 + ' L ' + fx + ' ' + y0 + '" style="--len:1"/>');
    parts.push('<circle cx="' + fx + '" cy="' + y0 + '" r="8" fill="var(--accent)"/>');
    parts.push('<text class="lab" x="' + (W - 22) + '" y="' + (y0 - 16) + '" text-anchor="start" direction="rtl">היום</text>');
    parts.push('<text class="cap" x="' + (W - 22) + '" y="' + (y0 + 26) + '" text-anchor="start" direction="rtl">הנפקה בשבוע הבא</text>');
    parts.push('</svg>');
    var f = h("figure", {class:"forkfig", style:{margin:"0"}});
    f.innerHTML = parts.join("");
    f.append(h("figcaption", {class:"small muted", style:{padding:"4px 6px 0"}}, "ארבעה תרחישים שאפשר להתכונן אליהם. המאמר בחר ב-B."));
    var trunk = f.querySelector(".trunk"), chosen = f.querySelector(".road.br.on");
    if (!REDUCED){
      [trunk, chosen].forEach(function(p){ p.style.strokeDasharray = "1"; p.style.strokeDashoffset = "1"; p.classList.add("draw"); });
      trunk.style.setProperty("--d", ".2s");
    }
    setTimeout(function(){ f.querySelectorAll(".road.br:not(.on)").forEach(function(p){ p.style.opacity = ".55"; }); }, 30);
    return f;
  }

  /* ================================================================ */
  /* 00 · minute                                                      */
  /* ================================================================ */
  function minute(M){
    var grid = h("div", {class:"scenes"}, M.scenes.map(function(s, i){
      return h("article", {class:"scene"},
        h("div", {class:"st"}, h("span", {class:"n"}, "0" + (i + 1)), h("h3", null, s.title)),
        P(s.text),
        h("div", {class:"viz"}, sceneViz(s.viz)));
    }));
    return h("div", null, grid,
      M.quote ? h("figure", {class:"quote"}, h("p", {class:"q", lang:"en", dir:"ltr"}, "“" + M.quote.text + "”"), h("figcaption", {class:"tr"}, rich(M.quote.he + " · " + M.quote.who))) : null);
  }
  function sceneViz(v){
    if (v.type === "share"){
      var g = h("div", {class:"share", role:"img", "aria-label":v.v + "% " + v.label});
      for (var i = 0; i < 100; i++) g.append(h("i", {class: i < v.v ? "f" : "", style:{"--i":i}}));
      inView(g, function(){ g.classList.add("go"); });
      return h("div", null, g, h("div", {class:"cap"}, h("b", {dir:"ltr"}, v.v + "%"), h("span", null, v.label + " · " + v.unit)));
    }
    if (v.type === "drops"){
      var mx = Math.max.apply(null, v.items.map(function(x){ return Math.abs(x.v); }));
      var g2 = h("div", {class:"drops"}, v.items.map(function(x){
        return h("div", {class:"drop"}, h("div", {class:"tp"}, h("span", null, x.label), h("b", {dir:"ltr"}, x.display)),
          h("div", {class:"tk" + (x.v === 0 ? " zero" : "")}, x.v === 0 ? null : h("i", {style:{"--w": (Math.abs(x.v) / mx * 100) + "%"}})));
      }));
      inView(g2, function(){ g2.classList.add("go"); });
      return g2;
    }
    if (v.type === "eras"){
      return h("div", {class:"eras"}, v.items.map(function(x){
        return h("div", {class:"era" + (x.bad ? " bad" : "") + (x.now ? " now" : "")}, h("div", {class:"dot"}), h("b", null, x.y), h("span", null, x.t));
      }));
    }
    if (v.type === "verdict"){
      return h("div", {class:"verdict"}, v.items.map(function(x){
        return h("div", {class:"v " + x.tone}, h("span", null, x.q), h("span", null, icon(x.tone === "ok" ? "check" : "info"), " ", x.a));
      }));
    }
    return null;
  }

  /* ================================================================ */
  /* 01 · primer: clickable MADR anatomy                              */
  /* ================================================================ */
  function primer(Pm){
    var detail = h("div", {class:"fdetail", "aria-live":"polite"});
    var list = h("ol", {class:"frows"});
    function show(i){
      var f = Pm.fields[i];
      list.querySelectorAll("button").forEach(function(b, j){ b.setAttribute("aria-pressed", i === j ? "true" : "false"); });
      detail.innerHTML = "";
      detail.append(h("span", {class:"k", dir:"ltr"}, "## " + f.en), h("h3", null, f.he), h("p", {class:"ask"}, rich(f.ask)),
        h("div", {class:"here"}, h("b", null, "בפריט הזה"), rich(f.here)),
        h("a", {class:"btn", href:"#" + f.to}, icon("arrowD"), "קפצו לשם"));
    }
    Pm.fields.forEach(function(f, i){
      list.append(h("li", {class:"frow"}, h("button", {type:"button", "aria-pressed":"false", onclick:function(){ show(i); }},
        h("span", {class:"fn", dir:"ltr"}, "0" + (i + 1)), h("span", {class:"he"}, f.he), h("span", {class:"en"}, f.en))));
    });
    var paper = h("div", {class:"paper"},
      h("div", {class:"ph"}, h("span", {class:"dots", "aria-hidden":"true"}, h("i"), h("i"), h("i")), h("b", null, "תבנית MADR"), h("span", {class:"fn"}, "docs/decisions/0001-….md")),
      list);
    show(0);
    return h("div", {class:"madr"}, paper, detail);
  }

  /* ================================================================ */
  /* 02 · two questions: two dials pushed by evidence                 */
  /* ================================================================ */
  function dials(Q){
    var wrap = h("div", {class:"dials"});
    var players = [];
    Q.dials.forEach(function(dl){
      var gauge = h("div", {class:"gauge"});
      gauge.innerHTML = '<svg viewBox="0 0 300 178" direction="ltr" role="img" aria-label="' + Desk.esc(dl.q) + '">' +
        '<path class="trk" d="M30 150 A120 120 0 0 1 270 150"/><path class="lo" d="M30 150 A120 120 0 0 1 150 30"/><path class="hi" d="M150 30 A120 120 0 0 1 270 150"/>' +
        '<g class="needle"><line x1="150" y1="150" x2="150" y2="48"/><circle cx="150" cy="150" r="9"/></g>' +
        '<text x="30" y="174" text-anchor="middle" direction="rtl">' + Desk.esc(dl.lo) + '</text><text x="270" y="174" text-anchor="middle" direction="rtl">' + Desk.esc(dl.hi) + '</text></svg>';
      var needle = gauge.querySelector(".needle");
      function set(v){ needle.style.transform = "rotate(" + ((v - 50) / 50 * 90) + "deg)"; }
      var lis = dl.evidence.map(function(e){
        return h("li", {class: e.d > 0 ? "up" : "dn"}, h("span", {class:"ar", dir:"ltr"}, e.d > 0 ? "▲" : "▼"), h("span", null, rich(e.t)));
      });
      var vd = h("span", {class:"vd " + dl.tone}, dl.verdict);
      var timers = [];
      function play(){
        timers.forEach(clearTimeout); timers = [];
        var v = dl.start; set(v); vd.classList.remove("on"); lis.forEach(function(li){ li.classList.remove("on"); });
        dl.evidence.forEach(function(e, i){
          timers.push(setTimeout(function(){ v += e.d; set(v); lis[i].classList.add("on"); }, REDUCED ? 0 : 500 + i * 700));
        });
        timers.push(setTimeout(function(){ vd.classList.add("on"); }, REDUCED ? 0 : 500 + dl.evidence.length * 700));
      }
      set(dl.start);
      var card = h("div", {class:"dial"}, h("h3", null, dl.q), gauge, vd, h("ul", {class:"ev"}, lis));
      wrap.append(card); players.push(play);
    });
    var replay = h("button", {type:"button", class:"btn replay", onclick:function(){ players.forEach(function(p){ p(); }); }}, icon("clock"), "הפעילו שוב את הראיות");
    inView(wrap, function(){ players.forEach(function(p){ p(); }); });
    return h("div", null, wrap,
      h("div", {style:{display:"flex", gap:"12px", alignItems:"center", flexWrap:"wrap", marginTop:"14px"}}, replay, h("span", {class:"small muted"}, rich(Q.note))));
  }

  /* ================================================================ */
  /* 03 · drivers with the score strip of each option                 */
  /* ================================================================ */
  function drivers(L){
    var g = h("div", {class:"drivers"}, L.map(function(x, i){
      var row = D.matrix.scores[x.id];
      return h("article", {class:"drv", id:"drv-" + x.id},
        h("div", {class:"top"}, icon(x.icon), h("b", null, x.name), h("span", {class:"n", dir:"ltr"}, "D" + (i + 1))),
        h("p", {class:"qq"}, rich(x.q)),
        h("p", {class:"evd"}, rich(x.evidence)),
        h("span", {class:"src" + (/שלנו/.test(x.src) ? " ours" : "")}, "מקור: " + x.src),
        h("div", {class:"minibars", role:"img", "aria-label":"ציונים: " + KEYS.map(function(k){ return k + " " + row[k][0]; }).join(", ")},
          KEYS.map(function(k){
            return h("div", {class:"mb o" + k, title: OPT[k].name + ": " + row[k][1]}, h("div", {class:"bar"}, h("i", {style:{"--h": (row[k][0] / 5 * 100) + "%"}})), h("small", {dir:"ltr"}, k + " " + row[k][0]));
          })),
        h("p", {class:"minibars-cap"}, "כמה כל אפשרות מתאימה לגורם הזה (1 עד 5)"));
    }));
    inView(g, function(){ g.classList.add("go"); });
    return g;
  }

  /* ================================================================ */
  /* 04 · transmission machine                                        */
  /* ================================================================ */
  function machine(M){
    var st = {};
    M.toggles.forEach(function(t){ st[t.id] = 0; });
    var presetBar = h("div", {class:"presets", role:"group", "aria-label":"תרחישים מוכנים"});
    var tgl = h("div", {class:"toggles"});
    var pipes = h("div", {class:"pipes"});
    var mk = h("span", {class:"mk"});
    var res = h("div", {class:"res", "aria-live":"polite"});
    function pipe(label, v, tone){
      return h("div", {class:"pipe" + (v ? "" : " off")},
        h("div", null, h("span", {class:"pl"}, label), h("div", {class:"tube"}, h("i", {style:{"--w": Math.min(100, v / 25 * 100) + "%", "--c": tone}}))),
        h("span", {class:"pv", dir:"ltr"}, v ? "+" + v : "0"));
    }
    function draw(){
      var sev = M.base.v;
      tgl.querySelectorAll(".tg").forEach(function(el){
        var id = el.getAttribute("data-id");
        el.querySelectorAll("button").forEach(function(b, j){ b.setAttribute("aria-pressed", j === st[id] ? "true" : "false"); });
      });
      pipes.innerHTML = "";
      pipes.append(pipe(M.base.label + " (" + M.base.note + ")", M.base.v, "var(--warn)"));
      M.toggles.forEach(function(t){ var v = t.states[st[t.id]].v; sev += v; pipes.append(pipe(t.pipe, v, "var(--bad)")); });
      sev = Math.min(100, sev);
      mk.style.setProperty("--x", sev + "%");
      var band = M.bands.filter(function(b){ return sev < b.max; })[0];
      res.className = "res " + band.tone; res.innerHTML = "";
      res.append(h("b", null, band.label + " · " + sev), h("span", null, band.desc));
      presetBar.querySelectorAll(".chip").forEach(function(c){
        var p = M.presets[+c.getAttribute("data-i")], same = Object.keys(p.set).every(function(k){ return p.set[k] === st[k]; });
        c.setAttribute("aria-pressed", same ? "true" : "false");
      });
    }
    M.presets.forEach(function(p, i){
      presetBar.append(h("button", {type:"button", class:"chip", "data-i":i, "aria-pressed":"false", onclick:function(){ Object.assign(st, p.set); draw(); }}, p.label));
    });
    M.toggles.forEach(function(t){
      var seg = h("div", {class:"seg", role:"group", "aria-label":t.label});
      t.states.forEach(function(s, j){ seg.append(h("button", {type:"button", "aria-pressed":"false", onclick:function(){ st[t.id] = j; draw(); }}, s.l)); });
      tgl.append(h("div", {class:"tg", "data-id":t.id}, h("div", {class:"tl"}, icon(t.icon), t.label), seg));
    });
    var flow = h("div", {class:"flow"},
      h("div", {class:"node"}, icon("bolt"), "נפילה במניות AI"),
      pipes,
      h("div", {class:"node sink"}, icon("globe"), "הכלכלה כולה"),
      h("div", {class:"meter"},
        h("div", {class:"track"}, h("div", {class:"bands", "aria-hidden":"true"}, h("i"), h("i"), h("i"), h("i")), mk),
        h("div", {class:"ticks"}, h("span", null, "0"), h("span", null, "15"), h("span", null, "40"), h("span", null, "70"), h("span", null, "100")),
        res),
      h("p", {class:"model-note"}, icon("info"), h("span", null, rich(M.note))));
    draw();
    return h("div", null, presetBar, h("div", {class:"machine"}, tgl, flow));
  }

  /* ================================================================ */
  /* 05 · options with schematic curves                               */
  /* ================================================================ */
  function curve(o){
    var W = 300, Hh = 92, pts = o.curve, n = pts.length, lo = 45, hi = 122;
    var X = function(i){ return W - 10 - i * (W - 20) / (n - 1); };      // time runs right → left (RTL reading)
    var Y = function(v){ return 8 + (hi - v) / (hi - lo) * (Hh - 26); };
    var known = pts.map(function(v, i){ return v == null ? null : [X(i), Y(v)]; }).filter(Boolean);
    var path = known.map(function(p, i){ return (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ");
    var area = path + " L" + known[known.length - 1][0].toFixed(1) + " " + (Hh - 18) + " L" + known[0][0].toFixed(1) + " " + (Hh - 18) + " Z";
    var s = '<svg viewBox="0 0 ' + W + ' ' + Hh + '" direction="ltr" role="img" aria-label="' + Desk.esc("המחשה: " + o.scenario.replace(/\[\[[^|\]]+\|?([^\]]*)\]\]/g, "$1")) + '">' +
      '<line class="base" x1="10" x2="' + (W - 10) + '" y1="' + Y(100) + '" y2="' + Y(100) + '"/>';
    if (known.length < n){
      var last = known[known.length - 1];
      s += '<rect class="fog" x="10" y="6" width="' + (last[0] - 10) + '" height="' + (Hh - 26) + '" rx="8"/><text class="qm" x="' + ((last[0] + 10) / 2) + '" y="' + (Hh / 2 + 4) + '" text-anchor="middle">?</text>';
    } else s += '<path class="ar" d="' + area + '"/>';
    s += '<path class="ln" d="' + path + '"/>' +
      '<text x="' + (W - 10) + '" y="' + (Hh - 4) + '" text-anchor="start" direction="rtl">היום</text><text x="10" y="' + (Hh - 4) + '" text-anchor="end" direction="rtl">כמה שנים קדימה</text></svg>';
    return svg(s, "curve");
  }
  function options(L){
    return h("div", null, h("div", {class:"opts"}, L.map(function(o){
      return h("article", {class:"opt o" + o.key, id:"opt-" + o.key},
        h("div", {class:"top"}, okey(o.key), h("h3", null, o.name), h("span", {class:"tag"}, o.tag)),
        h("p", {class:"short"}, rich(o.short)),
        curve(o),
        h("p", {class:"sc"}, rich(o.scenario)),
        h("div", {class:"mon"}, h("b", null, "מה עושים ביום שני בבוקר"), h("ul", null, o.monday.map(function(x){ return h("li", null, rich(x)); }))),
        h("div", {class:"pc"},
          h("div", {class:"p"}, h("b", null, icon("plus"), "בעד"), h("ul", null, o.pros.map(function(x){ return h("li", null, rich(x)); }))),
          h("div", {class:"c"}, h("b", null, icon("minus"), "נגד"), h("ul", null, o.cons.map(function(x){ return h("li", null, rich(x)); })))));
    })), h("p", {class:"small muted", style:{marginTop:"12px"}}, "הקווים הם המחשה של צורת התרחיש (פעילות כלכלית, היום = 100), לא נתונים."));
  }

  /* ================================================================ */
  /* 06 · weighted matrix                                             */
  /* ================================================================ */
  function matrix(M){
    var w = Object.assign({}, person(M.people[0].id).weights);
    bus.w = w; bus.preset = M.people[0].id;
    var DR = {}; D.drivers.forEach(function(x){ DR[x.id] = x; });

    // personas = weight presets
    var pcards = M.people.map(function(p){
      var t = winner(totals(p.weights));
      return h("figure", {class:"person o" + t, "data-p":p.id, style:{margin:"0"}},
        h("div", {class:"pwho"}, avatar(p.avatar), h("figcaption", null, h("b", null, p.name + ", " + p.age), h("span", null, p.role))),
        h("blockquote", null, p.quote),
        h("span", {class:"lean"}, okey(t), "המשקלות " + (p.pron || "שלה") + " מצביעים על " + OPT[t].name),
        h("button", {type:"button", class:"btn use", onclick:function(){ setW(p.weights, p.id); }}, "השתמשו במשקלות של " + p.name));
    });
    var people = h("div", null, h("div", {class:"people"}, pcards), h("p", {class:"fict"}, icon("info"), M.peopleNote));

    // sliders
    var outs = {}, inputs = {};
    var sliders = h("div", {class:"sliders"}, DRV.map(function(c){
      var id = "w-" + c, o = h("output", {for:id, dir:"ltr"}, String(w[c]));
      var inp = h("input", {type:"range", min:"0", max:"5", step:"1", id:id, value:String(w[c]), "aria-label":"משקל: " + DR[c].name});
      inp.addEventListener("input", function(){ w[c] = +inp.value; bus.touched = true; bus.preset = null; draw(); });
      outs[c] = o; inputs[c] = inp;
      return h("div", {class:"sl"}, h("label", {for:id}, icon(DR[c].icon), DR[c].name), o, inp);
    }));
    var presetRow = h("div", {class:"chips", style:{marginBottom:"12px"}},
      M.people.map(function(p){ return h("button", {type:"button", class:"chip", "data-p":p.id, onclick:function(){ setW(p.weights, p.id); }}, p.name); }),
      h("button", {type:"button", class:"chip", "data-p":"equal", onclick:function(){ var e = {}; DRV.forEach(function(c){ e[c] = 3; }); setW(e, "equal"); }}, "שווים"));

    // results
    var rows = {}, results = h("div", {class:"results"}, KEYS.map(function(k){
      var r = h("div", {class:"res-row o" + k}, okey(k),
        h("div", null, h("div", {class:"nm"}, OPT[k].name), h("div", {class:"trk"}, h("i"))),
        h("span", {class:"sv", dir:"ltr"}, "0"));
      rows[k] = r; return r;
    }));
    var win = h("div", {class:"winner", "aria-live":"polite"});

    // heat map with reasons
    var reason = h("div", {class:"reason", "aria-live":"polite"});
    var heat = h("table", {class:"heat"},
      h("thead", null, h("tr", null, h("th", null, "גורם"), KEYS.map(function(k){ return h("th", {class:"k o" + k, scope:"col"}, okey(k)); }))),
      h("tbody", null, DRV.map(function(c){
        return h("tr", null, h("td", {class:"dn"}, DR[c].name, h("small", {class:"wv", dir:"ltr"}, "")),
          KEYS.map(function(k){
            var s = M.scores[c][k];
            return h("td", null, h("button", {type:"button", class:"o" + k, style:{"--s": s[0]}, "aria-pressed":"false", "aria-label":DR[c].name + ", " + OPT[k].name + ": " + s[0],
              onclick:function(e){ heat.querySelectorAll("button").forEach(function(b){ b.setAttribute("aria-pressed", "false"); }); e.currentTarget.setAttribute("aria-pressed", "true");
                reason.innerHTML = ""; reason.className = "reason o" + k; reason.append(h("b", null, OPT[k].name + " · " + DR[c].name + " · " + s[0] + "/5: "), s[1]); }}, String(s[0])));
          }));
      })));
    reason.append("לחצו על תא כדי לקרוא למה הוא קיבל את הציון.");

    // tipping chart
    var tp = tippingPoint();
    var A = person(M.tipping.from), B = person(M.tipping.to);
    var tipFig = h("div", {class:"tipchart"});
    var tipIn = h("input", {type:"range", min:"0", max:"100", step:"1", value:"0", "aria-label":"מעבר בין המשקלות של " + A.name + " ל" + B.name});
    tipIn.addEventListener("input", function(){ setW(mix(A.weights, B.weights, tipIn.value / 100), null, true); bus.touched = true; });
    function drawTip(cur){
      var Wd = Math.max(330, Math.min(860, tipFig.clientWidth || 760)), Hd = Wd < 500 ? 230 : 260, l = 36, r = 22, t = 14, b = 30;
      lastCur = cur;
      var X = function(p){ return Wd - r - p / 100 * (Wd - l - r); };     // 0% (A) on the right, as RTL reads
      var Y = function(v){ return t + (100 - v) / 70 * (Hd - t - b); };    // y from 30 to 100
      var s = '<svg viewBox="0 0 ' + Wd + ' ' + Hd + '" direction="ltr" role="img" aria-label="ציון כל אפשרות לאורך המעבר מ' + Desk.esc(A.name) + ' ל' + Desk.esc(B.name) + '">';
      [40, 60, 80, 100].forEach(function(v){ s += '<line class="gl" x1="' + l + '" x2="' + (Wd - r) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text x="' + (l - 8) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + v + '</text>'; });
      KEYS.forEach(function(k){
        var dpath = "";
        for (var p = 0; p <= 100; p += 2){ var tt = totals(mix(A.weights, B.weights, p / 100)); dpath += (p ? "L" : "M") + X(p).toFixed(1) + " " + Y(tt[k]).toFixed(1); }
        s += '<path class="ln o' + k + ((tp && (k === tp.from || k === tp.to)) ? "" : " dim") + '" style="stroke:var(--o)" d="' + dpath + '"/>';
        var te = totals(B.weights)[k];
        s += '<text x="' + (X(100) + 4) + '" y="' + (Y(te) + 4) + '" text-anchor="start" style="fill:var(--o);font-weight:700" class="o' + k + '">' + k + '</text>';
      });
      if (tp){ s += '<line class="cross" x1="' + X(tp.t) + '" x2="' + X(tp.t) + '" y1="' + t + '" y2="' + (Hd - b) + '"/><text class="crossl" x="' + (X(tp.t) - 6) + '" y="' + (t + 12) + '" text-anchor="start" direction="rtl">היפוך: ' + tp.t + '%</text>'; }
      if (cur != null) s += '<line class="cur" x1="' + X(cur) + '" x2="' + X(cur) + '" y1="' + t + '" y2="' + (Hd - b) + '"/>';
      s += '<text x="' + X(0) + '" y="' + (Hd - 8) + '" text-anchor="start" direction="rtl">' + Desk.esc(A.name) + '</text><text x="' + X(100) + '" y="' + (Hd - 8) + '" text-anchor="end" direction="rtl">' + Desk.esc(B.name) + '</text>';
      s += '<text x="' + X(50) + '" y="' + (Hd - 8) + '" text-anchor="middle" direction="rtl">50%</text></svg>';
      tipFig.innerHTML = s;
    }
    var lastCur = 0, lastW = 0;
    drawTip(0);
    if ("ResizeObserver" in window) new ResizeObserver(function(){ var cw = tipFig.clientWidth; if (cw && Math.abs(cw - lastW) > 4){ lastW = cw; drawTip(lastCur); } }).observe(tipFig);

    // weight space
    var spaceBox = h("div", {class:"space"}, h("p", {class:"small muted"}, "מחשב…"));
    function drawSpace(){
      var S = weightSpace(); spaceBox.innerHTML = "";
      var pc = function(n){ return n / S.total * 100; };
      spaceBox.append(h("h3", {style:{fontSize:"1rem", margin:"0 0 8px"}}, "מי מנצח בכל העולמות האפשריים?"),
        h("div", {class:"stack", role:"img", "aria-label":KEYS.map(function(k){ return k + " " + fmt1(pc(S.cnt[k])) + "%"; }).join(", ")},
          KEYS.map(function(k){ return h("i", {class:"o" + k, style:{width: pc(S.cnt[k]) + "%"}, title:k + ": " + fmt1(pc(S.cnt[k])) + "%"}); }),
          h("i", {class:"tie", style:{width: pc(S.cnt.tie) + "%"}, title:"שוויון"})),
        h("div", {class:"leg"}, KEYS.map(function(k){ return h("span", {class:"o" + k}, h("i"), k + " · " + OPT[k].name + ": ", h("b", {dir:"ltr"}, fmt1(pc(S.cnt[k])) + "%")); }),
          h("span", null, h("i", {class:"tie"}), "שוויון: ", h("b", {dir:"ltr"}, fmt1(pc(S.cnt.tie)) + "%"))),
        P(M.space, "small muted"));
    }

    function setW(nw, pid, fromTip){
      DRV.forEach(function(c){ w[c] = Math.round(nw[c] * 10) / 10; });
      bus.preset = pid || null; if (pid) bus.touched = true;
      if (!fromTip) tipIn.value = pid === M.tipping.from ? "0" : pid === M.tipping.to ? "100" : tipIn.value;
      draw(fromTip);
    }
    function draw(fromTip){
      DRV.forEach(function(c){ outs[c].textContent = fmt1(w[c]); inputs[c].value = String(Math.round(w[c])); });
      heat.querySelectorAll(".wv").forEach(function(el, i){ el.textContent = "×" + fmt1(w[DRV[i]]); });
      var t = totals(w), wn = winner(t);
      KEYS.forEach(function(k){
        rows[k].classList.toggle("win", k === wn);
        rows[k].querySelector(".trk i").style.setProperty("--w", t[k] + "%");
        rows[k].querySelector(".sv").textContent = fmt1(t[k]);
      });
      win.innerHTML = ""; win.className = "winner" + (wn && wn !== "tie" ? " o" + wn : "");
      if (!wn) win.append(icon("info"), h("div", null, h("b", null, "כל המשקלות אפס"), h("span", null, "תנו משקל לפחות לגורם אחד.")));
      else if (wn === "tie") win.append(icon("info"), h("div", null, h("b", null, "תיקו"), h("span", null, "שתי אפשרויות או יותר עם אותו ציון.")));
      else {
        var sorted = KEYS.slice().sort(function(a, b){ return t[b] - t[a]; });
        win.append(okey(wn), h("div", null, h("b", null, "המנצחת: " + OPT[wn].name),
          h("span", null, "בפער של " + fmt1(t[wn] - t[sorted[1]]) + " נקודות מ-" + sorted[1] + ". " + (wn === D.adr.chosen ? "זו גם ההחלטה של המאמר." : "המאמר החליט אחרת."))));
      }
      pcards.forEach(function(c){ c.classList.toggle("on", c.getAttribute("data-p") === bus.preset); });
      presetRow.querySelectorAll(".chip").forEach(function(c){ c.setAttribute("aria-pressed", c.getAttribute("data-p") === bus.preset ? "true" : "false"); });
      var A0 = person(M.tipping.from).weights, B0 = person(M.tipping.to).weights, onLine = true, tt = +tipIn.value / 100;
      DRV.forEach(function(c){ if (Math.abs(w[c] - Math.round((A0[c] * (1 - tt) + B0[c] * tt) * 10) / 10) > .051) onLine = false; });
      drawTip(onLine ? +tipIn.value : null);
      emit();
    }

    var left = h("div", {class:"panel"}, h("h3", null, "המשקלות שלכם", h("small", null, "0 = לא חשוב · 5 = חשוב מאוד")), presetRow, sliders);
    var right = h("div", {class:"panel"}, h("h3", null, "הציון המשוקלל", h("small", null, "מתוך 100")), results, win,
      h("h3", {style:{marginTop:"18px"}}, "הציונים שמאחורי זה", h("small", null, "32 תאים, לכל אחד נימוק")), heat, reason);
    var tipPanel = h("div", {class:"panel tip"},
      h("h3", null, "נקודת ההיפוך", h("small", null, "מ" + A.name + " (המאמר) ל" + B.name + " (הפסימית)")),
      P(tp ? "הזיזו לאט מ" + A.name + " ל" + B.name + ". רק אחרי **" + tp.t + "%** מהדרך, " + tp.to + " עוקפת את " + tp.from + ". כדי שההחלטה תתהפך, צריך להסכים כמעט לגמרי עם העמדה הפסימית." : "אין היפוך על הקו הזה.", "small"),
      tipFig,
      h("div", {class:"tipctl"}, h("span", null, A.name), tipIn, h("span", null, B.name)),
      spaceBox,
      h("ul", {class:"insights"}, M.insights.map(function(x){ return h("li", null, icon("spark"), h("span", null, rich(x))); })));
    draw();
    var shell = h("div", null, people, h("div", {class:"mx"}, left, right), tipPanel);
    inView(spaceBox, function(){ setTimeout(drawSpace, 30); }, "0px 0px 200px 0px");
    return shell;
  }

  /* ================================================================ */
  /* 07 · the decision record + tripwires                             */
  /* ================================================================ */
  function adrDoc(a, stampEl){
    function row(he, en, body){ return [h("dt", null, he, h("small", null, en)), h("dd", null, body)]; }
    var dl = h("dl", null,
      row("סטטוס", "Status", stampEl),
      row("הקשר ובעיה", "Context and Problem Statement", h("div", null, P(a.context), h("p", null, h("b", null, rich(a.problem))))),
      row("גורמי החלטה", "Decision Drivers", h("div", {class:"chiprow"}, D.drivers.map(function(x, i){ return h("a", {class:"tag", href:"#drv-" + x.id}, "D" + (i + 1) + " · " + x.name); }))),
      row("אפשרויות שנשקלו", "Considered Options", h("div", {class:"chiprow"}, D.options.map(function(o){ return h("span", {class:"ochip o" + o.key + (o.key === a.chosen ? " on" : "")}, okey(o.key), o.name); }))),
      row("ההחלטה", "Decision Outcome", h("div", null, h("p", null, h("b", null, "נבחרה אפשרות " + a.chosen + ": " + OPT[a.chosen].name + ". ")), P(a.because))),
      row("השלכות", "Consequences", h("div", {class:"gb"},
        h("div", {class:"g"}, h("b", null, "טוב"), h("ul", null, a.good.map(function(x){ return h("li", null, icon("check"), h("span", null, rich(x))); }))),
        h("div", {class:"b"}, h("b", null, "רע"), h("ul", null, a.bad.map(function(x){ return h("li", null, icon("x"), h("span", null, rich(x))); }))))),
      row("איך נדע שצדקנו", "Confirmation", P(a.confirm)),
      a.more ? row("מידע נוסף", "More Information", P(a.more)) : null);
    return h("article", {class:"adrdoc"},
      h("div", {class:"dh"}, h("span", {class:"adr-id", dir:"ltr"}, "ADR-" + a.no), h("h3", null, a.title), h("span", {class:"adr-id", dir:"ltr"}, a.date || "")),
      dl);
  }
  function decision(a, T){
    var stampDoc = h("span", {class:"stamp acc", dir:"ltr"}, a.status);
    var boardStamp = h("span", {class:"stamp acc", dir:"ltr"}, a.status);
    var bt = h("p", {class:"bt"}), bs = h("p", {class:"bs"});
    var tension = h("div", {class:"tension", "aria-hidden":"true"});
    for (var i = 0; i < T.threshold; i++) tension.append(h("i"));
    var items = T.items.map(function(x){
      var inp = h("input", {type:"checkbox", "data-w":x.w});
      var li = h("li", {class:"wire" + (x.decoy ? " dec" : "")},
        h("label", null, inp, h("span", null, h("span", {class:"wl"}, x.label), h("span", {class:"ws"}, "מקור: " + x.src), x.decoy ? h("span", {class:"wd", hidden:true}, rich(x.decoy)) : null)));
      inp.addEventListener("change", update);
      return li;
    });
    function update(){
      var sum = 0;
      items.forEach(function(li){
        var inp = li.querySelector("input"); li.classList.toggle("cut", inp.checked);
        if (inp.checked) sum += +inp.getAttribute("data-w");
        var wd = li.querySelector(".wd"); if (wd) wd.hidden = !inp.checked;
      });
      tension.querySelectorAll("i").forEach(function(el, j){ el.classList.toggle("on", j < sum); });
      var sup = sum >= T.threshold;
      [stampDoc, boardStamp].forEach(function(s){ s.className = "stamp " + (sup ? "sup" : "acc"); s.textContent = sup ? "Superseded by ADR-" + D.counter.no : a.status; });
      bt.textContent = sup ? "ADR-" + a.no + " הוחלף. ADR-" + D.counter.no + " נכנס לתוקף." : "ADR-" + a.no + " עדיין בתוקף";
      bs.textContent = sup ? "העולם השתנה כך שהצינורות שהיו סגורים נפתחו. ההחלטה הישנה לא נמחקת: היא נשארת בארכיון עם הפניה לחדשה."
        : sum ? "חוט אחד נקרע. עוד אחד, וההחלטה מוחלפת." : "סמנו מה קרה בעולם. " + T.threshold + " נקודות מספיקות כדי להחליף את ההחלטה.";
    }
    update();
    return h("div", null,
      adrDoc(a, stampDoc),
      h("div", {class:"sec-head", style:{marginTop:"34px"}}, h("h3", {style:{margin:"0", fontFamily:"var(--font-serif)", fontSize:"1.45rem"}}, rich("[[tripwire|חוטי מעידה]]: מתי חוזרים להחלטה")), h("span", {class:"field", dir:"ltr"}, "Revisit triggers")),
      P(T.intro, "sec-intro"),
      h("div", {class:"trip"}, h("ul", {class:"wires"}, items),
        h("div", {class:"board", "aria-live":"polite"}, boardStamp, tension, bt, bs)));
  }

  /* ================================================================ */
  /* 08 · the counter-ADR                                             */
  /* ================================================================ */
  function counter(C){
    var a = D.adr, M = D.matrix, wa = person(M.tipping.from).weights, wb = person(C.weightsFrom).weights;
    var ta = totals(wa), tb = totals(wb);
    function vcard(x, chosen, t, st){
      return h("article", {class:"vcard o" + chosen},
        h("div", {class:"top"}, h("span", {class:"adr-id", dir:"ltr"}, "ADR-" + x.no), h("span", {class:"stamp " + st, dir:"ltr"}, x.status), h("h3", null, x.title)),
        h("div", {class:"chiprow"}, h("span", {class:"ochip on o" + chosen}, okey(chosen), OPT[chosen].name), h("span", {class:"tag", dir:"ltr"}, chosen + " " + fmt1(t[chosen]) + " / 100")),
        P(x.because));
    }
    var mx = 5;
    var bf = h("div", {class:"butterfly"},
      h("div", {class:"bf-head"}, h("span", {class:"oB", style:{color:"var(--o)"}}, "ADR-" + a.no + " (" + person(M.tipping.from).name + ")"), h("span", null, "המשקלות"), h("span", {class:"oA", style:{color:"var(--o)"}}, "ADR-" + C.no + " (" + person(C.weightsFrom).name + ")")),
      D.drivers.map(function(x){
        return h("div", {class:"bf-row"},
          h("div", {class:"l oB"}, h("b", {dir:"ltr"}, wa[x.id]), h("i", {style:{"--w": (wa[x.id] / mx * 100) + "%"}})),
          h("span", {class:"nm"}, x.name),
          h("div", {class:"r oA"}, h("i", {style:{"--w": (wb[x.id] / mx * 100) + "%"}}), h("b", {dir:"ltr"}, wb[x.id])));
      }));
    var diff = h("div", {class:"diff", role:"table", "aria-label":"ההבדלים בין שני ה-ADRs"},
      h("div", {class:"dh"}, h("span", null, "--- ADR-" + a.no), h("span", null, "+++ ADR-" + C.no)),
      [].concat.apply([], C.diff.map(function(r){
        if (r.a === r.b) return h("div", {class:"dline same", role:"row"}, h("span", {class:"sg"}, "="), h("span", {class:"f"}, r.f), h("span", {class:"v"}, r.a));
        return [h("div", {class:"dline minus", role:"row"}, h("span", {class:"sg"}, "−"), h("span", {class:"f"}, r.f), h("span", {class:"v"}, r.a)),
                h("div", {class:"dline plus", role:"row"}, h("span", {class:"sg"}, "+"), h("span", {class:"f"}, r.f), h("span", {class:"v"}, r.b))];
      })));
    return h("div", null,
      h("div", {class:"vs"}, vcard(a, a.chosen, ta, "acc"), vcard(C, C.chosen, tb, "prop")),
      h("h3", {style:{marginTop:"26px", fontFamily:"var(--font-serif)", fontSize:"1.3rem"}}, "מה באמת שונה? רק המשקלות"),
      bf,
      h("h3", {style:{marginTop:"26px", fontFamily:"var(--font-serif)", fontSize:"1.3rem"}}, "ההבדל, כמו בסקירת קוד"),
      diff,
      h("div", {class:"gb", style:{marginTop:"16px"}},
        h("div", {class:"g panel"}, h("b", null, "טוב ב-ADR-" + C.no), h("ul", null, C.good.map(function(x){ return h("li", null, icon("check"), h("span", null, rich(x))); }))),
        h("div", {class:"b panel"}, h("b", null, "רע ב-ADR-" + C.no), h("ul", null, C.bad.map(function(x){ return h("li", null, icon("x"), h("span", null, rich(x))); })))),
      h("p", {class:"small muted", style:{marginTop:"12px"}}, h("b", null, "איך נדע ש-ADR-" + C.no + " טעה: "), rich(C.confirm)));
  }

  /* ================================================================ */
  /* 09 · what would you decide?                                      */
  /* ================================================================ */
  function choose(Ch){
    var pick = null;
    var out = h("div", {class:"verdicts", "aria-live":"polite"});
    var btns = D.options.map(function(o){
      return h("button", {type:"button", class:"pick o" + o.key, "aria-pressed":"false", onclick:function(){ pick = o.key; draw(); }},
        h("span", {style:{display:"flex", gap:"8px", alignItems:"center"}}, okey(o.key), h("b", null, o.name)), h("span", null, rich(o.short)));
    });
    function vbox(head, agree, text, extra){
      return h("div", {class:"vbox"}, h("div", {class:"vh"}, extra || null, h("span", null, head), agree == null ? null : h("span", {class:"agree " + (agree ? "y" : "n")}, agree ? "מסכים איתכם" : "לא מסכים")), P(text));
    }
    function draw(){
      btns.forEach(function(b, i){ b.setAttribute("aria-pressed", D.options[i].key === pick ? "true" : "false"); });
      out.innerHTML = "";
      if (!pick){ out.append(h("p", {class:"muted", style:{gridColumn:"1 / -1", margin:"0"}}, "בחרו אפשרות כדי לראות את התגובות.")); return; }
      var R = Ch.responses[pick];
      out.append(vbox("ADR-" + D.adr.no + " (המאמר)", pick === D.adr.chosen, R.adr1));
      out.append(vbox("ADR-" + D.counter.no + " (הנגדי)", pick === D.counter.chosen, R.adr2));
      var fans = D.matrix.people.filter(function(p){ return winner(totals(p.weights)) === pick; });
      if (fans.length){ var p = fans[0]; out.append(vbox(p.name + ", " + p.role, true, "המשקלות של " + p.name + " מובילים לאותה בחירה. " + p.why, avatar(p.avatar))); }
      else out.append(vbox("אף אחת מהדמויות", null, "אף אחת משלוש הדמויות לא מגיעה לבחירה הזאת עם המשקלות שלה. זה לא אומר שטעיתם, רק שאתם שוקלים אחרת מכולן."));
      var mine = winner(totals(bus.w));
      var txt = !bus.touched ? "עוד לא הזזתם משקלות במטריצה, ולכן היא עדיין על המשקלות של " + person(D.matrix.people[0].id).name + ", שמצביעים על " + OPT[mine].name + ". נסו לקבוע משקלות משלכם בתחנה 06 וחזרו."
        : mine === pick ? "המשקלות שקבעתם במטריצה מצביעים גם הם על " + OPT[mine].name + ". הבחירה והנימוק שלכם עקביים."
        : mine && mine !== "tie" ? "המשקלות שקבעתם במטריצה מצביעים על " + OPT[mine].name + ", לא על " + OPT[pick].name + ". אחד מהשניים מסתיר הנחה שלא כתבתם: אולי גורם שחסר במטריצה, או משקל שלא באמת משקף מה שחשוב לכם."
        : "המשקלות שלכם במטריצה לא מכריעים כרגע (אפס או תיקו).";
      out.append(vbox("המטריצה שלכם", bus.touched ? mine === pick : null, txt));
    }
    bus.on.push(function(){ if (pick) draw(); });
    draw();
    return h("div", null, h("div", {class:"picks", role:"group", "aria-label":"הבחירה שלכם"}, btns), out,
      h("div", {style:{marginTop:"12px"}}, h("button", {type:"button", class:"btn", onclick:function(){ pick = null; draw(); }}, "איפוס")));
  }

  /* ================================================================ */
  /* 10 · rebuild it yourself                                         */
  /* ================================================================ */
  function rebuild(R){
    var cards = R.cards.map(function(c, i){
      var a = h("span", {class:"a hide", "aria-hidden":"true"}, rich(c.a)), hint = h("span", {class:"hint"}, "נסו לענות, ואז לחצו");
      var b = h("button", {type:"button", class:"flash", "aria-pressed":"false", onclick:function(){
        var on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on ? "true" : "false");
        a.classList.toggle("hide", !on); a.setAttribute("aria-hidden", on ? "false" : "true"); hint.textContent = on ? "לחצו שוב כדי להסתיר" : "נסו לענות, ואז לחצו"; }},
        h("span", {class:"n", dir:"ltr"}, (i < 9 ? "0" : "") + (i + 1)), h("b", null, c.t), a, hint);
      return b;
    });
    function all(on){ cards.forEach(function(b){ if ((b.getAttribute("aria-pressed") === "true") !== on) b.click(); }); }
    var quiz = h("div", {class:"quiz"}, R.quiz.map(function(q, qi){
      var why = h("p", {class:"why", hidden:true}, rich(q.why));
      var os = h("div", {class:"os"}, q.o.map(function(o, oi){
        return h("button", {type:"button", onclick:function(){
          os.querySelectorAll("button").forEach(function(b, j){ b.classList.toggle("right", j === q.a); b.classList.toggle("wrong", j === oi && oi !== q.a); b.disabled = true; });
          why.hidden = false; why.prepend(h("b", null, oi === q.a ? "נכון. " : "לא בדיוק. "));
        }}, rich(o));
      }));
      return h("div", {class:"qz"}, h("p", {class:"qq"}, (qi + 1) + ". ", rich(q.q)), os, why);
    }));
    return h("div", null,
      h("ol", {class:"rb-steps"}, R.steps.map(function(s){ return h("li", null, h("b", null, s.t), P(s.d)); })),
      h("h3", {style:{marginTop:"26px", fontFamily:"var(--font-serif)", fontSize:"1.3rem"}}, "ה-ADR בשמונה כרטיסים"),
      h("div", {class:"cards"}, cards),
      h("div", {class:"cards-ctl"}, h("button", {type:"button", class:"btn", onclick:function(){ all(true); }}, "הצג הכול"), h("button", {type:"button", class:"btn", onclick:function(){ all(false); }}, "הסתר הכול")),
      h("h3", {style:{marginTop:"26px", fontFamily:"var(--font-serif)", fontSize:"1.3rem"}}, "שלוש שאלות"),
      quiz);
  }

  function lessons(L){
    return h("div", {class:"lessons"}, L.map(function(x, i){
      return h("article", {class:"lesson" + (i === 0 ? " lead" : "")}, h("div", {class:"l-ico"}, icon(x.icon || "info")),
        h("span", {class:"l-kind"}, x.kind), h("h3", null, x.head), P(x.text));
    }));
  }
  function docs(d){
    var prev = d.docsPreview ? h("a", {class:"doc-prev", href:d.docsPreview.href, "aria-label":"פתיחת המסמך בעברית"},
      h("img", {src:d.docsPreview.img, alt:d.docsPreview.alt || "עמוד השער של המסמך", loading:"lazy", width:"424", height:"600"})) : null;
    return h("div", {class:"docs-wrap" + (prev ? " has-prev" : "")}, prev,
      h("div", null,
        d.docsHighlights ? h("ul", {class:"doc-hl"}, d.docsHighlights.map(function(x){ return h("li", null, icon("check"), x); })) : null,
        h("div", {class:"dl"}, (d.docs || []).map(function(x){ return h("a", {href:x.href, download:""}, h("span", {class:"ext"}, x.ext), h("span", null, x.label, h("small", null, x.note))); })),
        d.template ? h("div", {class:"tpl"}, h("div", {class:"tpl-h"}, icon("doc"), h("b", null, d.template.title)), P(d.template.text),
          h("div", {class:"dl"}, d.template.files.map(function(x){ return h("a", {href:x.href, download:""}, h("span", {class:"ext"}, x.ext), h("span", null, x.label)); }))) : null,
        h("p", {class:"source-line"}, rich(d.sourceLine))));
  }

  /* bootstrap last: all vars above are initialised */
  if (window.DESK_ITEM) render(window.DESK_ITEM);
  else if (location.protocol === "file:") fail(new Error("data.js חסר. הריצו tools/build_item.py"));
  else fetch("item.json", {cache:"no-cache"}).then(function(r){ if (!r.ok) throw new Error("item.json " + r.status); return r.json(); }).then(render).catch(fail);
})();
