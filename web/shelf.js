(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const cardsBox = $("#cards"), fieldSel = $("#field"), count = $("#count");
  let cards = [], els = new Map(), openId = null;

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  const crosses = (c) => c.fields.join(" × ");
  let live = true;
  const named = (w) => (w.author ? w.author + ", " + w.title : w.title);
  const nf = new Intl.NumberFormat("en-US");

  function quote(box, s, titles) {
    const q = el("blockquote", "", "“" + s.quote + "”");
    const t = titles[s.world];
    const where = (t && s.label && s.label.includes(t) ? [s.label] : [t, s.label]).filter(Boolean).join(" · ");
    if (where) q.append(el("cite", "", where));
    box.append(q);
  }

  function follow(c) {
    // Pre-fill the existing Make flow with these two works and the follow-up question.
    let state = {};
    try { state = JSON.parse(localStorage.getItem("lantern.trail.v1")) || {}; } catch {}
    const request = { world: c.follow.world, other: c.follow.other, question: c.follow.question };
    state.draft = request;
    let page = "/trail#make";
    if (!live) {
      // Live reads are off: show this same discovery as a saved read, never a model call.
      state.paused = {
        live: false,
        exact: true,
        message: "Live reads are paused right now. Your question is safe. Here is the saved read for this discovery.",
        request,
        reads: [{
          id: c.id,
          question: c.title,
          idea: c.idea,
          discovery: { challenge: c.challenge, next: c.next },
          sources: c.sources,
          tokens: c.tokens,
          label: c.savedLabel,
        }],
      };
      delete state.pending;
      page = "/trail#paused";
    }
    try { localStorage.setItem("lantern.trail.v1", JSON.stringify(state)); } catch {}
    location.href = page;
  }

  function build(c) {
    const titles = Object.fromEntries(c.works.map((w) => [w.id, named(w)]));
    const art = el("article", "card");
    art.id = c.id;
    const head = el("button");
    head.type = "button";
    head.setAttribute("aria-expanded", "false");
    head.setAttribute("aria-controls", "b-" + c.id);
    if (c.fields.length) head.append(el("span", "kicker", crosses(c)));
    if (c.title) head.append(el("h3", "", c.title));
    const used = new Set(c.sources.map((x) => x.world));
    const shown = c.works.length > 2 ? c.works.filter((w) => used.has(w.id)) : c.works;
    if (shown.length) {
      const more = c.works.length - shown.length;
      head.append(el("p", "works", shown.map(named).join("  +  ") + (more > 0 ? "  (read alongside " + more + " more works)" : "")));
    }
    const body = el("div", "body");
    body.id = "b-" + c.id;
    body.hidden = true;
    if (c.idea) body.append(el("p", "idea", c.idea));
    const s = c.sources;
    const split = s.length === 3;
    const meet = split ? s.slice(0, 2) : s;
    if (meet.length) {
      body.append(el("h4", "", "The exact lines"));
      meet.forEach((x) => quote(body, x, titles));
    }
    if (split || c.challenge) {
      body.append(el("h4", "", "Where it breaks"));
      if (c.challenge) body.append(el("p", "", c.challenge));
      if (split) quote(body, s[2], titles);
    }
    if (c.next) {
      body.append(el("h4", "", "Follow-up question"));
      body.append(el("p", "next", c.next));
    }
    const facts = el("div", "facts");
    facts.append(el("p", "", "Read together in one request: " + nf.format(c.tokens) + " tokens"));
    const r = c.reach;
    if (r && Number.isInteger(r.keyword) && Number.isInteger(r.passages)) {
      let t = "Keyword search would rank this pairing #" + nf.format(r.keyword) + " of " + nf.format(r.passages) + " passages.";
      if (Number.isInteger(r.meaning)) t += " Meaning search: #" + nf.format(r.meaning) + ".";
      facts.append(el("p", "", t));
    }
    body.append(facts);
    const acts = el("div", "actions");
    if (c.follow) {
      const f = el("button", "primary", "Follow this question");
      f.type = "button";
      f.onclick = () => follow(c);
      acts.append(f);
    }
    const link = el("a", "quiet", "Link to this discovery");
    link.href = "/shelf#" + c.id;
    acts.append(link);
    body.append(acts);
    art.append(head, body);
    head.onclick = () => (openId === c.id ? setOpen(null) : setOpen(c.id, false, true));
    return art;
  }

  function setOpen(id, scroll, writeHash) {
    if (openId && els.has(openId)) {
      const a = els.get(openId);
      a.classList.remove("open");
      a.querySelector("button").setAttribute("aria-expanded", "false");
      a.querySelector(".body").hidden = true;
    }
    openId = id && els.has(id) ? id : null;
    if (openId) {
      const a = els.get(openId);
      a.hidden = false;
      a.classList.add("open");
      a.querySelector("button").setAttribute("aria-expanded", "true");
      a.querySelector(".body").hidden = false;
      if (scroll) a.scrollIntoView({ block: "start" });
    }
    if (writeHash) {
      const url = location.pathname + (openId ? "#" + openId : "");
      history.replaceState(null, "", url);
    }
  }

  function applyFilter() {
    const f = fieldSel.value;
    let n = 0;
    for (const c of cards) {
      const show = !f || c.fields.includes(f);
      els.get(c.id).hidden = !show;
      if (show) n++;
    }
    if (openId && els.get(openId).hidden) setOpen(null, false, true);
    count.textContent = n + (n === 1 ? " discovery" : " discoveries") + (f ? " in " + f : "");
  }

  function fromHash(scroll) {
    const id = decodeURIComponent(location.hash.slice(1));
    if (!id || !els.has(id)) return;
    if (els.get(id).hidden) { fieldSel.value = ""; applyFilter(); }
    setOpen(id, scroll, false);
  }

  function surprise() {
    const pool = cards.filter((c) => !els.get(c.id).hidden && c.id !== openId);
    if (!pool.length) return;
    const c = pool[Math.floor(Math.random() * pool.length)];
    setOpen(c.id, true, true);
    els.get(c.id).querySelector("button").focus({ preventScroll: true });
  }


  const NS = "http://www.w3.org/2000/svg";
  function svg(tag, attrs, text) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }
  // Authors better known by a given name or a two-word name than by their last word.
  const KNOWN_AS = { "Leonardo da Vinci": "Leonardo", "Dante Alighieri": "Dante", "Sun Tzu": "Sun Tzu", "Sor Juana Inés de la Cruz": "Sor Juana", "Murasaki Shikibu": "Murasaki" };
  const short = (t) => t.split(" · ")[0].replace(/^The /, "");
  const clip = (t) => (t.length > 23 ? t.slice(0, 22).trimEnd() + "…" : t);

  function drawMap(m) {
    if (!m || !m.nodes.length || !m.arcs.length) return;
    const box = $("#mapbox"), root = $("#map"), tip = $("#maptip");
    const fields = [...new Set(m.nodes.map((n) => n.field).filter(Boolean))].sort();
    const color = (f) => (f ? "hsl(" + ((fields.indexOf(f) * 137) % 360) + " 55% 68%)" : "#b5aa99");
    const nodes = [...m.nodes].sort((a, b) =>
      (a.field || "~").localeCompare(b.field || "~") || a.title.localeCompare(b.title));
    const CX = 320, CY = 250, R = 170, N = nodes.length;
    const pos = {};
    nodes.forEach((n, i) => {
      const t = (i / N) * 2 * Math.PI - Math.PI / 2;
      pos[n.id] = { x: CX + R * Math.cos(t), y: CY + R * Math.sin(t), t, n };
    });
    // field bands: one coloured stretch of the circle per field
    for (const f of fields) {
      const idx = nodes.map((n, i) => (n.field === f ? i : -1)).filter((i) => i >= 0);
      const a0 = (idx[0] / N) * 2 * Math.PI - Math.PI / 2 - 0.05, a1 = (idx[idx.length - 1] / N) * 2 * Math.PI - Math.PI / 2 + 0.05;
      const r = R + 16, big = a1 - a0 > Math.PI ? 1 : 0;
      const band = svg("path", {
        d: `M${CX + r * Math.cos(a0)} ${CY + r * Math.sin(a0)} A${r} ${r} 0 ${big} 1 ${CX + r * Math.cos(a1)} ${CY + r * Math.sin(a1)}`,
        fill: "none", stroke: color(f), "stroke-width": 4, "stroke-linecap": "round", opacity: 0.9,
      });
      band.append(svg("title", {}, f));
      root.append(band);
    }
    const hasDepth = m.arcs.some((a) => a.depth !== null);
    const seen = {}, arcEls = [], nodeEls = {};
    const arcLayer = svg("g", {}), nodeLayer = svg("g", {});
    root.append(arcLayer, nodeLayer);
    m.arcs.forEach((a, i) => {
      const key = [a.a, a.b].sort().join("|");
      const k = (seen[key] = (seen[key] || 0) + 1) - 1;
      const p = pos[a.a], q = pos[a.b];
      const pull = 0.12 + 0.14 * k; // parallel connections between the same works fan out
      const cx = CX + ((p.x + q.x) / 2 - CX) * pull, cy = CY + ((p.y + q.y) / 2 - CY) * pull;
      const d = `M${p.x.toFixed(1)} ${p.y.toFixed(1)} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${q.x.toFixed(1)} ${q.y.toFixed(1)}`;
      const g = svg("g", { class: "arc", tabindex: "0", role: "link", "aria-label": (a.title || "Discovery") + ", " + short(p.n.title) + " and " + short(q.n.title) });
      const t = hasDepth ? (a.depth === null ? 0 : a.depth) : 0.5;
      const line = svg("path", {
        class: "line", d, fill: "none", stroke: hasDepth ? "#f4bb69" : "#d9c9a8",
        "stroke-width": hasDepth ? (1.2 + 2.6 * t).toFixed(2) : 2,
        "stroke-opacity": hasDepth ? (0.22 + 0.78 * t).toFixed(2) : 0.55,
      });
      const hit = svg("path", { d, fill: "none", stroke: "transparent", "stroke-width": 14 });
      g.append(line, hit);
      const show = () => {
        g.classList.add("on");
        tip.textContent = a.title || "";
      };
      const hide = () => {
        g.classList.remove("on");
        tip.textContent = "\u00a0";
      };
      g.addEventListener("mouseenter", show);
      g.addEventListener("mouseleave", hide);
      g.addEventListener("focus", show);
      g.addEventListener("blur", hide);
      const go = () => {
        if (els.get(a.id).hidden) { fieldSel.value = ""; applyFilter(); }
        setOpen(a.id, true, true);
        els.get(a.id).querySelector("button").focus({ preventScroll: true });
      };
      g.addEventListener("click", go);
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
      g.dataset.a = a.a; g.dataset.b = a.b;
      arcLayer.append(g);
      arcEls.push(g);
    });
    nodes.forEach((n) => {
      const p = pos[n.id], right = Math.cos(p.t) >= 0;
      const lx = CX + (R + 30) * Math.cos(p.t), ly = CY + (R + 30) * Math.sin(p.t);
      const g = svg("g", { class: "node" });
      g.append(svg("circle", { cx: p.x, cy: p.y, r: 6, fill: color(n.field) }));
      const full = (n.author ? n.author + ", " : "") + n.title;
      const anchor = right ? "start" : "end";  // near the top or bottom, neighbours then run to opposite sides and do not overlap
      const parts = n.author ? n.author.split(" ") : [], surname = KNOWN_AS[n.author] || parts.pop() || "";
      const label = svg("text", { x: lx, y: ly + 5 + (Math.abs(Math.cos(p.t)) < 0.2 ? (Math.sin(p.t) < 0 ? -10 : 10) : 0), "text-anchor": anchor });
      label.textContent = clip((surname ? surname + ", " : "") + short(n.title));
      label.append(svg("title", {}, full + (n.field ? " (" + n.field + ")" : "")));
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "img");
      g.setAttribute("aria-label", full + (n.field ? ", " + n.field : ""));
      g.append(label);
      const hot = svg("circle", { cx: p.x, cy: p.y, r: 16, fill: "transparent" });
      g.append(hot);
      const on = () => {
        for (const e of arcEls) e.classList.toggle("dim", e.dataset.a !== n.id && e.dataset.b !== n.id);
        tip.textContent = full + (n.field ? " · " + n.field : "");
      };
      const off = () => {
        for (const e of arcEls) e.classList.remove("dim");
        tip.textContent = "\u00a0";
      };
      g.addEventListener("mouseenter", on);
      g.addEventListener("mouseleave", off);
      g.addEventListener("focus", on);
      g.addEventListener("blur", off);
      nodeLayer.append(g);
      nodeEls[n.id] = g;
    });
    const legend = $("#legend");
    for (const f of fields) {
      const item = el("span", "", f);
      item.style.setProperty("--c", color(f));
      legend.append(item);
    }
    if (hasDepth) $("#depthkey").hidden = false;
    box.hidden = false;
  }

  async function init() {
    let data;
    try {
      const r = await fetch("/api/shelf");
      if (!r.ok) throw new Error(r.status);
      data = await r.json();
    } catch {
      cardsBox.replaceChildren(el("p", "note", "The shelf could not load. Try again in a moment."));
      cardsBox.setAttribute("aria-busy", "false");
      return;
    }
    cards = data.cards || [];
    live = data.live !== false;
    cardsBox.replaceChildren();
    if (!cards.length) cardsBox.append(el("p", "note", "No discoveries are saved yet."));
    for (const c of cards) {
      const a = build(c);
      els.set(c.id, a);
      cardsBox.append(a);
    }
    cardsBox.setAttribute("aria-busy", "false");
    const fields = [...new Set(cards.flatMap((c) => c.fields))].sort();
    for (const f of fields) {
      const o = el("option", "", f);
      o.value = f;
      fieldSel.append(o);
    }
    drawMap(data.map);
    fieldSel.onchange = applyFilter;
    $("#surprise").onclick = surprise;
    applyFilter();
    requestAnimationFrame(() => fromHash(true));
  }
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  window.addEventListener("hashchange", () => fromHash(true));
  init();
})();
