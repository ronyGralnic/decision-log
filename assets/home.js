/* Decision Log · home: git-log strip + gallery. Reads window.DESK_INDEX (items/data.js); filters by domain, status and free text. */
(function(){
  "use strict";
  var h = Desk.h;
  var cards = document.getElementById("cards"), filters = document.getElementById("filters"), log = document.getElementById("gitlog");
  var state = {domain:"", status:"", q:""}, items = [];
  var NAMES = {A:"A", B:"B", C:"C", D:"D"};

  var load = window.DESK_INDEX ? Promise.resolve(window.DESK_INDEX)
    : location.protocol === "file:" ? Promise.reject(new Error("items/data.js missing"))
    : fetch("items/index.json", {cache:"no-cache"}).then(function(r){ if (!r.ok) throw new Error(r.status); return r.json(); });
  load.then(function(data){
      items = (data.items || []).slice().sort(function(a, b){ return b.issue.localeCompare(a.issue) || b.id.localeCompare(a.id); });
      gitlog(); buildFilters(); draw();
    })
    .catch(function(e){ cards.innerHTML = ""; cards.append(h("div", {class:"empty"}, "לא הצלחנו לטעון את רשימת ההחלטות.")); if (window.console) console.error(e); });

  function gitlog(){
    if (!log) return;
    log.querySelectorAll(".p").forEach(function(x){ x.remove(); });
    items.slice(0, 4).forEach(function(i){
      log.append(h("div", null, h("span", {class:"h"}, (i.hash || i.id.replace(/-/g, "").slice(-7))), " ",
        h("span", {class:"s"}, "ADR-" + i.adrNo), " ", h("span", null, i.titleEn || i.id), " ",
        h("span", {class:"p"}, "(" + i.status + ", vs ADR-" + i.counterNo + ")")));
    });
  }
  function uniq(key){ var s = {}; items.forEach(function(i){ if (i[key]) s[i[key]] = 1; }); return Object.keys(s).sort(); }
  function group(label, key){
    var g = h("div", {class:"group", role:"group", "aria-label":label}, h("span", null, label));
    [""].concat(uniq(key)).forEach(function(v){
      g.append(h("button", {type:"button", class:"chip", "aria-pressed": v === state[key] ? "true" : "false", onclick:function(){
        state[key] = v; g.querySelectorAll(".chip").forEach(function(c){ c.setAttribute("aria-pressed", c === this ? "true" : "false"); }, this); draw(); }}, v || "הכול"));
    });
    return g;
  }
  function buildFilters(){
    filters.innerHTML = "";
    var s = h("input", {type:"search", class:"search", placeholder:"חיפוש: נושא, מדינה, מילה…", "aria-label":"חיפוש החלטות"});
    s.addEventListener("input", function(){ state.q = s.value.trim(); draw(); });
    filters.append(group("תחום", "domain"), group("סטטוס", "status"), s);
  }
  function match(i){
    if (state.domain && i.domain !== state.domain) return false;
    if (state.status && i.status !== state.status) return false;
    if (state.q){
      var hay = [i.title, i.subtitle, i.summary, i.country, i.region, i.domain, i.chosenName].concat(i.tags || []).join(" ").toLowerCase();
      if (hay.indexOf(state.q.toLowerCase()) < 0) return false;
    }
    return true;
  }
  function draw(){
    cards.innerHTML = "";
    var list = items.filter(match);
    if (!list.length){ cards.append(h("div", {class:"empty"}, "אין החלטות שמתאימות לסינון.")); return; }
    list.forEach(function(i){
      cards.append(h("a", {class:"icard", href:"items/" + i.id + "/index.html"},
        h("div", {class:"top"}, h("span", {class:"stamp acc", dir:"ltr"}, i.status), h("span", {class:"tag"}, i.domain), h("span", {class:"adr-id", dir:"ltr"}, "ADR-" + i.adrNo)),
        h("h3", null, i.title),
        h("p", null, i.summary),
        i.options ? h("div", {class:"fork", "aria-label":"האפשרויות"}, i.options.map(function(o){
          return h("span", {class:"o" + o.key + (o.key === i.chosen ? " on" : "")}, o.key + " · " + o.name); })) : null,
        h("div", {class:"tags"}, (i.tags || []).map(function(t){ return h("span", {class:"tag"}, t); })),
        i.keyMetric ? h("div", {class:"metric"}, h("b", {dir:Desk.autoDir(i.keyMetric.value)}, i.keyMetric.value), h("span", null, i.keyMetric.label)) : null));
    });
  }
})();
