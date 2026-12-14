(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const MIN = 200, MAX = 1500000;
  const nf = new Intl.NumberFormat("en-US");
  const text = $("#text"), counter = $("#counter"), w1 = $("#w1"), w2 = $("#w2");
  const statusEl = $("#status"), go = $("#go"), seedline = $("#seedline");

  function el(tag, cls, t) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (t !== undefined) n.textContent = t;
    return n;
  }
  function quote(box, q, where) {
    const b = el("blockquote", "", "“" + q + "”");
    b.append(el("cite", "", where));
    box.append(b);
  }
  function workWhere(s) {
    return [s.title, s.label].filter(Boolean).join(" · ");
  }
  let OPS = [], SAVED = {}, LIVE = true, last = null, chosen = "";
  const opName = (k) => (OPS.find((o) => o.key === k) || {}).name || k;
  const rows = {};

  function renderCard(c) {
    const box = el("article", "wcard");
    if (c.operation) box.append(el("span", "optag", "Operation: " + opName(c.operation)));
    box.append(el("h4", "", "The pairing"));
    box.append(el("p", "pairing", c.pairing));
    quote(box, c.user_quote.quote, c.user_quote.source + " \u00b7 " + c.user_quote.position_pct + "% into your text");
    quote(box, c.world1_quote.quote, "World 1 \u00b7 " + workWhere(c.world1_quote));
    quote(box, c.world2_quote.quote, "World 2 \u00b7 " + workWhere(c.world2_quote));
    box.append(el("h4", "", "Where it breaks"));
    quote(box, c.breaks.quote, workWhere(c.breaks));
    box.append(el("h4", "", "The question it leaves you"));
    box.append(el("p", "asked", c.question));
    box.append(el("h4", "", "Push it further"));
    const ol = el("ol");
    c.moves.forEach((m) => ol.append(el("li", "", m)));
    box.append(ol);
    return box;
  }
  function meta(r, saved) {
    const names = (r.works || []).map((w) => w.title).join(" + ");
    const bits = [];
    if (r.operation) bits.push("Operation: " + opName(r.operation));
    if (saved) bits.push("Saved example, not a read of your text");
    if (names) bits.push("Your text with " + names);
    if (r.seconds) bits.push(r.seconds + " seconds");
    bits.push(r.cards.length + " card" + (r.cards.length === 1 ? "" : "s") + " kept");
    bits.push(r.dropped + " dropped because a quote did not check out");
    if (r.returned != null) bits.push(r.returned + " returned by the model");
    return bits.join(" · ");
  }
  function show(box, metaEl, cardsEl, r, saved) {
    metaEl.textContent = meta(r, saved);
    const t = metaEl.id === "meta" ? $("#tokens") : $("#example-tokens");
    t.textContent = "Read together: " + nf.format(r.tokens) + " tokens, one request";
    cardsEl.replaceChildren(...r.cards.map(renderCard));
    box.hidden = false;
  }

  function setupOps(id, onPick, markSaved) {
    const row = $("#ops-" + id), hint = $("#ophint-" + id);
    const defaultHint = "Hover or focus an operation to read what it does.";
    hint.textContent = defaultHint;
    rows[id] = { row, hint, defaultHint, buttons: new Map() };
    OPS.forEach((o) => {
      const b = el("button", "chip" + (markSaved && SAVED[o.key] ? " saved" : ""), o.name);
      b.type = "button";
      b.title = o.hint;
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-describedby", "ophint-" + id);
      const say = () => { hint.textContent = o.hint; };
      const back = () => { hint.textContent = rows[id].note || defaultHint; };
      b.addEventListener("mouseenter", say);
      b.addEventListener("focus", say);
      b.addEventListener("mouseleave", back);
      b.addEventListener("blur", back);
      b.addEventListener("click", () => onPick(o.key, id));
      row.append(b);
      rows[id].buttons.set(o.key, b);
    });
  }
  function mark(id, key) {
    const r = rows[id];
    if (!r) return;
    r.buttons.forEach((b, k) => b.setAttribute("aria-pressed", String(k === key)));
  }
  function note(id, msg, err) {
    const r = rows[id];
    if (!r) return;
    r.note = msg;
    r.hint.className = "note ophint" + (err ? " err" : "");
    r.hint.textContent = msg || r.defaultHint;
  }
  function busy(on) {
    Object.values(rows).forEach((r) => r.buttons.forEach((b) => { b.disabled = on; }));
  }

  // Pick before the first read: it only sets the operation the form will send.
  function pickForm(key, id) {
    chosen = chosen === key ? "" : key;
    mark("form", chosen);
    note("form", chosen ? opName(chosen) + ": " + (OPS.find((o) => o.key === chosen) || {}).hint : "");
  }

  // Saved example: show a saved read under this operation if there is one, else say so plainly.
  function pickExample(key) {
    mark("example", key);
    const saved = SAVED[key];
    if (saved && saved.cards) {
      show($("#example-box"), $("#example-note"), $("#example-cards"), saved, true);
      note("example", "Saved read of the example under " + opName(key) + ". Not a read of your text.");
    } else {
      $("#example-cards").replaceChildren();
      $("#example-tokens").textContent = "";
      note("example", "Saved example only: there is no saved read for " + opName(key) + ".", true);
    }
    $("#example-note").textContent = (saved ? meta(saved, true) : "");
  }

  // After cards: re-read the same three sources under the picked operation, one request.
  async function pickResult(key) {
    if (!last) return;
    mark("result", key);
    if (!LIVE) {
      const saved = SAVED[key];
      note("result", saved ? "Live reads are off. Showing the saved example read under this operation." : "Saved example only: live reads are off and there is no saved read for " + opName(key) + ".", !saved);
      return;
    }
    busy(true); go.disabled = true;
    note("result", "Reading the same three sources under " + opName(key) + ". This can take a few minutes.");
    try {
      const body = await post(key);
      if (body.error) { note("result", body.error, true); return; }
      show($("#result"), $("#meta"), $("#cards"), body, false);
      note("result", body.cards.length ? "" : "No card under " + opName(key) + " passed the quote check. Try another operation.", !body.cards.length);
    } catch (e) {
      note("result", "The reading could not finish. Your text was not stored.", true);
    } finally {
      busy(false); go.disabled = false;
    }
  }

  async function post(operation) {
    const res = await fetch("/api/worktable", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ text: last.text, works: last.works }, operation ? { operation } : {})),
    });
    const body = await res.json();
    if (res.ok) return body;
    const d = body.detail;
    if (d && typeof d === "object" && d.message) {
      if (d.example && d.example.cards) {
        show($("#example-box"), $("#example-note"), $("#example-cards"), d.example, true);
        $("#example-note").textContent = (d.example.note ? d.example.note + " " : "") + meta(d.example, true);
      }
      return { error: d.message };
    }
    return { error: typeof d === "string" ? d : "The reading could not finish." };
  }

  function count() {
    const n = text.value.trim().length;
    counter.textContent = nf.format(n) + " characters. Minimum " + MIN + ", maximum " + nf.format(MAX) + ".";
    return n;
  }
  text.addEventListener("input", count);

  function fillSelects(list) {
    const groups = new Map();
    list.forEach((w) => {
      if (!groups.has(w.category)) groups.set(w.category, []);
      groups.get(w.category).push(w);
    });
    for (const sel of [w1, w2]) {
      for (const [cat, ws] of groups) {
        const g = document.createElement("optgroup");
        g.label = cat;
        ws.forEach((w) => {
          const o = document.createElement("option");
          o.value = w.id;
          o.textContent = (w.author ? w.author + ", " : "") + w.title + " (" + nf.format(w.tokens) + " tokens)";
          g.append(o);
        });
        sel.append(g);
      }
    }
  }

  async function init() {
    try {
      const [worlds, ex, ops] = await Promise.all([
        fetch("/api/worlds").then((r) => r.json()),
        fetch("/api/worktable/example").then((r) => r.json()),
        fetch("/api/worktable/operations").then((r) => r.json()).catch(() => ({})),
      ]);
      OPS = ops.operations || [];
      SAVED = ops.saved || {};
      LIVE = ops.live !== false;
      setupOps("form", pickForm, false);
      setupOps("example", pickExample, true);
      setupOps("result", pickResult, false);
      $("#ops-example").closest(".opsbox").hidden = !(ex && ex.cards && ex.cards.length);
      fillSelects(worlds);
      w2.selectedIndex = Math.min(w2.options.length - 1, 40);
      if (ex && ex.cards && ex.cards.length) {
        $("#example-note").textContent = ex.note || "";
        show($("#example-box"), $("#example-note"), $("#example-cards"), ex, true);
        $("#example-note").textContent = (ex.note ? ex.note + " " : "") + meta(ex, true);
      }
    } catch (e) {
      statusEl.textContent = "Could not load the shelf.";
    }
  }

  $("#surprise").addEventListener("click", async () => {
    const seed = Math.random().toString(16).slice(2, 10);
    const r = await fetch("/api/worktable/surprise?seed=" + encodeURIComponent(seed)).then((x) => x.json());
    w1.value = r.works[0];
    w2.value = r.works[1];
        seedline.textContent = "Seed " + r.seed + " picked " + w1.options[w1.selectedIndex].textContent + " and " + w2.options[w2.selectedIndex].textContent + ". Same seed, same picks.";
  });

  $("#form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const n = count();
    if (n < MIN || n > MAX) {
      statusEl.className = "note err";
      statusEl.textContent = n < MIN ? "Your material is too short. Paste at least " + MIN + " characters." : "Your material is too long.";
      return;
    }
    const works = [w1.value, w2.value];
    if (!w1.value || !w2.value || w1.value === w2.value) {
      statusEl.className = "note err";
      statusEl.textContent = "Pick two different works.";
      return;
    }
    go.disabled = true;
    statusEl.className = "note";
    statusEl.textContent = "Reading your text and both whole works together. This can take a few minutes.";
    last = { text: text.value, works };
    busy(true);
    try {
      const body = await post(chosen);
      if (body.error) {
        statusEl.className = "note err";
        statusEl.textContent = body.error;
        return;
      }
      statusEl.textContent = "";
      mark("result", chosen);
      note("result", "");
      show($("#result"), $("#meta"), $("#cards"), body, false);
      $("#result").scrollIntoView({ behavior: "smooth" });
    } catch (e) {
      statusEl.className = "note err";
      statusEl.textContent = "The reading could not finish. Your text was not stored.";
    } finally {
      go.disabled = false;
      busy(false);
    }
  });

  count();
  init();
})();
