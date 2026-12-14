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
  function renderCard(c) {
    const box = el("article", "wcard");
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
    if (saved) bits.push("Saved example, not a read of your text");
    if (names) bits.push("Your text with " + names);
    if (r.seconds) bits.push(r.seconds + " seconds");
    bits.push(r.cards.length + " card" + (r.cards.length === 1 ? "" : "s") + " kept");
    bits.push(r.dropped + " dropped because a quote did not check out");
    return bits.join(" · ");
  }
  function show(box, metaEl, cardsEl, r, saved) {
    metaEl.textContent = meta(r, saved);
    const t = metaEl.id === "meta" ? $("#tokens") : $("#example-tokens");
    t.textContent = "Read together: " + nf.format(r.tokens) + " tokens, one request";
    cardsEl.replaceChildren(...r.cards.map(renderCard));
    box.hidden = false;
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
      const [worlds, ex] = await Promise.all([
        fetch("/api/worlds").then((r) => r.json()),
        fetch("/api/worktable/example").then((r) => r.json()),
      ]);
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
    try {
      const res = await fetch("/api/worktable", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text.value, works }),
      });
      const body = await res.json();
      if (!res.ok) {
        const d = body.detail;
        if (d && typeof d === "object" && d.message) {
          statusEl.className = "note err";
          statusEl.textContent = d.message;
          if (d.example && d.example.cards) {
            show($("#example-box"), $("#example-note"), $("#example-cards"), d.example, true);
            $("#example-note").textContent = (d.example.note ? d.example.note + " " : "") + meta(d.example, true);
          }
        } else {
          statusEl.className = "note err";
          statusEl.textContent = typeof d === "string" ? d : "The reading could not finish.";
        }
        return;
      }
      statusEl.textContent = "";
      show($("#result"), $("#meta"), $("#cards"), body, false);
      $("#result").scrollIntoView({ behavior: "smooth" });
    } catch (e) {
      statusEl.className = "note err";
      statusEl.textContent = "The reading could not finish. Your text was not stored.";
    } finally {
      go.disabled = false;
    }
  });

  count();
  init();
})();
