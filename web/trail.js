(() => {
  "use strict";
  const $ = (s) => document.querySelector(s),
    scenes = trailScenes,
    ids = ["coat", "dog", "bird", "ward"];
  const screen = $("#screen"),
    notice = $("#notice"),
    dialog = $("dialog"),
    sheet = $("#sheet");
  const paths = {
    home: "M3 10L12 3L21 10V21H15V14H9V21H3Z",
    make: "M12 4V20M4 12H20",
    saved: "M6 3H18V21L12 17L6 21Z",
  };
  function icon(key, on = false) {
    return (
      '<svg width="21" height="21" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" fill="' +
      (on ? "currentColor" : "none") +
      '"><path d="' +
      paths[key] +
      '"/></svg>'
    );
  }
  for (const a of document.querySelectorAll("nav a"))
    a.insertAdjacentHTML("afterbegin", icon(a.hash.slice(1)));
  const today = () => new Date().toDateString();
  let state = { saved: [], readings: [] };
  try {
    Object.assign(state, JSON.parse(localStorage.getItem("lantern.trail.v1")));
  } catch {}
  const pendingKey = "lantern.pending",
    historyKey = "lantern.recent.v1";
  function stored(key, fallback) {
    try {
      return JSON.parse(localStorage.getItem(key)) ?? fallback;
    } catch {
      return fallback;
    }
  }
  function remember(key, value) {
    try {
      if (value) localStorage.setItem(key, JSON.stringify(value));
      else localStorage.removeItem(key);
      return true;
    } catch {
      return false;
    }
  }
  function syncRecent() {
    const entries = stored(historyKey, []);
    if (!Array.isArray(entries)) return;
    const incoming = entries
      .filter((x) => x?.result?.status === "ready" && x.request?.question)
      .map((x) => ({
        id: x.id,
        question: x.request.question,
        idea: x.result.idea,
        tokens: x.result.tokens,
        sources: x.result.sources,
        discovery: x.result.discovery,
        request: x.request,
      }));
    state.readings = [
      ...incoming,
      ...state.readings.filter((r) => !incoming.some((x) => x.id === r.id)),
    ].slice(0, 12);
  }
  syncRecent();
  const existing = stored(pendingKey, null);
  if (existing?.id && /^[a-zA-Z0-9_-]+$/.test(existing.id))
    state.pending = existing;
  if (state.pending && state.readings.some((r) => r.id === state.pending.id))
    delete state.pending;
  function clearPending(id) {
    if (stored(pendingKey, null)?.id === id) remember(pendingKey, null);
    delete state.pending;
  }
  function requestOf(item) {
    const {
      world,
      other,
      question,
      sections = item.scope,
      other_sections = item.otherScope,
    } = item;
    return { world, other, question, sections, other_sections };
  }
  function save() {
    if (!remember("lantern.trail.v1", state)) {
      $("#recent").hidden = false;
      notice.hidden = false;
      notice.textContent = "This tab can’t save your place.";
    }
  }
  function el(tag, text, cls = "") {
    const n = document.createElement(tag);
    n.className = cls;
    n.textContent = text;
    return n;
  }
  function btn(host, text, fn, cls = "link") {
    const b = el("button", text, cls);
    b.type = "button";
    b.onclick = fn;
    host.append(b);
    return b;
  }
  function go(key) {
    if (location.hash === "#" + key) render();
    else location.hash = key;
  }
  function show(title) {
    sheet.replaceChildren(el("h2", title));
    if (!dialog.open) dialog.showModal();
  }
  function sources(rows) {
    show("Read the lines");
    for (const row of rows) {
      const d = el("details", "");
      d.append(el("summary", row.label), el("blockquote", row.quote));
      sheet.append(d);
      const more = btn(d, "Read more", async () => {
        more.disabled = true;
        try {
          const r = await fetch(
            "/api/passage/" +
              encodeURIComponent(row.world) +
              "/" +
              encodeURIComponent(row.unit || row.unit_id),
          );
          if (!r.ok) throw Error();
          const data = await r.json();
          more.replaceWith(
            el(
              "p",
              [data.before, data.text, data.after].filter(Boolean).join("\n\n"),
            ),
          );
        } catch {
          more.textContent = "Try again";
          more.disabled = false;
        }
      });
    }
    const first = sheet.querySelector("details");
    if (first) first.open = true;
  }
  let current,
    sending = false,
    fault = state.fault || "";
  let serial = 0;
  function art(id) {
    const prefix = "scene" + ++serial + "-";
    return trailArt(id)
      .replaceAll('id="', 'id="' + prefix)
      .replaceAll("url(#", "url(#" + prefix);
  }
  function tile(host, id) {
    const b = btn(host, "", () => go(id), "mini"),
      thumb = el("div", "", "thumb");
    thumb.innerHTML = art(id);
    b.append(thumb, el("b", scenes[id].title), el("span", "↗"));
  }
  function shelf(id) {
    const section = el("section", "", "shelf");
    section.append(el("h2", "Try another story"));
    const rail = el("div", "", "rail");
    for (const k of ids.filter((k) => k !== id)) tile(rail, k);
    section.append(rail);
    screen.append(section);
  }
  function share(id) {
    const scene = scenes[id],
      url = new URL(location.href);
    url.search = "";
    url.hash = id;
    show("Ask a friend");
    sheet.append(
      el("p", scene.setup + " " + scene.question),
      el("p", "The link hides the answer and your pick.", "muted"),
    );
    const link = url.href;
    if (navigator.share)
      btn(
        sheet,
        "Share",
        async () => {
          try {
            await navigator.share({
              title: "Lantern",
              text: scene.question,
              url: link,
            });
            dialog.close();
          } catch {}
        },
        "primary",
      );
    const copy = btn(
      sheet,
      "Copy link",
      async () => {
        try {
          await navigator.clipboard.writeText(link);
          copy.textContent = "Link copied";
        } catch {
          const t = el("textarea", link);
          copy.replaceWith(t);
          t.select();
        }
      },
      "choice",
    );
  }
  function pickUp(request, question) {
    if (state.pending || sending) return go("reading");
    state.draft = { ...requestOf(request), question };
    delete state.fault;
    fault = "";
    save();
    go("make");
  }
  function followRead(r) {
    state.follow = {
      day: today(),
      question: r.question,
      request: requestOf(r.request),
      next: r.discovery?.next || r.question,
    };
    save();
    show("Follow this idea");
    sheet.append(
      el("p", r.question),
      el(
        "p",
        "Your next question will be on Home tomorrow. You can also find it in Saved.",
        "muted",
      ),
    );
    btn(
      sheet,
      "See my next question",
      () => {
        dialog.close();
        go("saved");
      },
      "primary",
    );
  }
  function nextQuestion(host) {
    const item = state.follow;
    const box = el("section", "", "follow-up");
    box.append(
      el("div", "You asked", "kicker"),
      el("p", item.question, "setup"),
      el("h2", item.next),
    );
    btn(
      box,
      "Take this to another book →",
      () => pickUp(item.request, item.next),
      "primary",
    );
    btn(box, "Keep my first question", () =>
      pickUp(item.request, item.question),
    );
    host.append(box);
  }
  function follow(id) {
    state.follow = { id, day: today() };
    save();
    show("Follow this idea");
    sheet.append(
      el("p", scenes[id].ask),
      el("p", "Come back tomorrow for a new clue on this device.", "muted"),
    );
    btn(
      sheet,
      "See tomorrow’s clue",
      () => {
        dialog.close();
        go(nextDay(id));
      },
      "primary",
    );
  }
  function nextDay(id) {
    return { coat: "ward", dog: "ward", bird: "dog", ward: "coat" }[id];
  }
  function launch(id) {
    if (state.pending || sending) return go("reading");
    const [world, other] =
      id === "dog" ? ["holmes", "darwin"] : scenes[id].books;
    state.draft = { world, other, question: scenes[id].ask };
    if (id === "dog") {
      state.draft.sections = ["The Memoirs"];
      state.draft.other_sections = ["The Descent of Man"];
    }
    fault = "";
    delete state.fault;
    save();
    go("make");
  }
  function story(id) {
    const s = scenes[id];
    current = id;
    const hero = el("section", "", "hero"),
      left = el("div", ""),
      image = el("div", "", "art");
    image.innerHTML = art(id);
    image.firstElementChild.setAttribute(
      "preserveAspectRatio",
      "xMidYMid slice",
    );
    const pages = el("div", "", "pages");
    for (const k of ids) {
      const b = btn(pages, "", () => go(k), k === id ? "lit" : "");
      b.setAttribute("aria-label", scenes[k].title);
    }
    left.append(image, pages);
    const right = el("div", ""),
      tools = el("div", "", "tools"),
      copy = el("div", "", "copy");
    const bookmark = btn(
      tools,
      "",
      () => {
        state.saved = state.saved.includes(id)
          ? state.saved.filter((k) => k !== id)
          : [id, ...state.saved];
        save();
        paint();
      },
      "icon",
    );
    function paint() {
      const on = state.saved.includes(id);
      bookmark.innerHTML = icon("saved", on);
      bookmark.setAttribute(
        "aria-label",
        on ? "Remove from saved" : "Save story",
      );
      bookmark.setAttribute("aria-pressed", String(on));
      bookmark.classList.toggle("on", on);
    }
    paint();
    tools.prepend(
      el(
        "div",
        [
          "01   /   Genesis",
          "02   /   Sherlock Holmes",
          "03   /   Darwin & Shelley",
          "04   /   Nightingale",
        ][ids.indexOf(id)],
        "kicker",
      ),
    );
    right.append(tools, copy);
    hero.append(left, right);
    screen.append(hero);
    function ask() {
      copy.replaceChildren(el("p", s.setup, "setup"), el("h1", s.question));
      for (const [label, reveal] of s.choices) {
        const b = btn(copy, label, () => revealClue(label, reveal), "choice");
        b.append(el("span", "→"));
        b.setAttribute("aria-label", label);
      }
      btn(copy, "Show me", () => revealClue(), "link skip");
    }
    function revealClue(label, reveal) {
      copy.replaceChildren();
      if (label)
        copy.append(el("small", "You picked “" + label + "”"), el("p", reveal));
      copy.append(el("h2", s.truth), el("p", s.insight));
      const tools = el("div", "", "foot");
      copy.append(tools);
      btn(tools, "Read the lines", () => sources(s.sources));
      btn(tools, "Ask a friend", () => share(id));
      if (id === "coat")
        btn(copy, "What would Holmes check? →", () => go("dog"), "primary");
      else btn(copy, "Try a new book →", () => launch(id), "primary");
      const actions = el("div", "", "foot");
      copy.append(actions);
      btn(actions, "Follow this idea", () => follow(id));
      btn(actions, "Start over", ask);
      if (id === "coat") btn(copy, "Try a new book", () => launch(id));
      if (right.getBoundingClientRect().top < 0)
        right.scrollIntoView({ block: "start" });
    }
    ask();
    shelf(id);
  }
  function single() {
    const group = el("section", "", "single");
    screen.append(group);
    return group;
  }
  function localLink(id) {
    // A link to a local card must never include the server lookup key.
    return "read/" + id.slice(-12);
  }
  function saved() {
    const box = single();
    box.append(el("h1", "Saved"));
    if (state.follow) {
      if (state.follow.request) nextQuestion(box);
      else {
        box.append(
          el("small", "You follow"),
          el("p", scenes[state.follow.id].ask),
        );
        btn(
          box,
          "See the next clue",
          () => go(nextDay(state.follow.id)),
          "primary",
        );
      }
      btn(box, "Stop following", () => {
        delete state.follow;
        save();
        render();
      });
    }
    if (!state.saved.length && !state.readings.length)
      box.append(el("p", "Tap the bookmark on a story to keep it here."));
    state.saved.forEach((k) => tile(box, k));
    for (const r of state.readings)
      btn(box, r.question, () => go(localLink(r.id)), "choice");
    btn(box, "Back home", () => go("home"));
  }
  function result(box, r) {
    if (r.request?.other && r.tokens > 0) {
      const info = el("details");
      const scope = el("div");
      info.append(
        el("summary", "What did Savant read?"),
        scope,
        el(
          "small",
          r.tokens.toLocaleString("en-US") +
            " input tokens. This count includes the task and the text.",
        ),
      );
      box.append(info);
      const { world, other, sections, other_sections } = r.request;
      function list(rows) {
        scope.replaceChildren();
        for (const [id, parts] of [
          [world, sections],
          [other, other_sections],
        ]) {
          const title = rows.find((x) => x.id === id)?.title || id;
          scope.append(
            el(
              "div",
              title + " · " + (parts?.length ? parts.join(", ") : "All parts"),
            ),
          );
        }
      }
      list([]);
      fetch("/api/worlds")
        .then((res) => res.json())
        .then(list)
        .catch(() => {});
    }
    box.append(el("h2", r.question), el("p", r.idea));
    if (r.discovery?.challenge)
      box.append(el("h3", "What did we miss?"), el("p", r.discovery.challenge));
    if (r.sources?.length)
      btn(box, "Read the lines", () => sources(r.sources), "primary");
    if (r.request?.world && r.request?.other) {
      const actions = el("div", "", "foot");
      btn(actions, "Try a new book", () => pickUp(r.request, r.question));
      btn(actions, "Follow this idea", () => followRead(r));
      box.append(actions);
    }
    if (r.discovery?.next)
      btn(
        box,
        r.discovery.next,
        () =>
          pickUp(
            r.request || state.draft || { world: "holmes", other: "bible" },
            r.discovery.next,
          ),
        "choice",
      );
    btn(box, "Back home", () => go("home"));
  }
  $("#toggleRecent").onclick = () => {
    const list = $("#older");
    list.hidden = !list.hidden;
    $("#toggleRecent").setAttribute("aria-expanded", String(!list.hidden));
    $("#toggleRecent").textContent = list.hidden
      ? "Recent reads ▾"
      : "Recent reads ▴";
  };
  function status() {
    const last = state.readings[0],
      busy = state.pending || sending;
    const show = !!(busy || fault || last);
    $("#recent").hidden = !show;
    notice.hidden = !show;
    if (!show) return;
    const text = busy
      ? state.pending?.question || state.draft.question
      : fault
        ? state.draft?.question
        : last.question;
    $("#readState").textContent = busy
      ? "Reading…"
      : fault
        ? "Try again"
        : state.done
          ? "Your story is ready"
          : "Ready";
    notice.replaceChildren(
      el("span", text || "Open your read"),
      el("span", "→"),
    );
    notice.href = busy
      ? "#reading"
      : fault
        ? "#make"
        : state.done
          ? "#reading"
          : "#" + localLink(last.id);
    const list = $("#older");
    list.replaceChildren();
    for (const r of state.readings.slice(busy || fault ? 0 : 1)) {
      const a = el("a", r.question);
      a.href = "#" + localLink(r.id);
      a.onclick = () => {
        if (!list.hidden) $("#toggleRecent").click();
      };
      list.append(a);
    }
    if (!list.children.length) list.append(el("small", "No older reads yet."));
  }
  function reading() {
    const box = single();
    if (state.done) {
      const r = state.readings.find((x) => x.id === state.done);
      delete state.done;
      save();
      status();
      if (r) return result(box, r);
    }
    if (!state.pending && !sending) {
      if (state.readings.length && !fault)
        return result(box, state.readings[0]);
      return go("make");
    }
    box.append(
      el("h2", "Reading both books…"),
      el("p", state.pending?.question || state.draft.question),
      el(
        "p",
        "This can take a few minutes. You can keep looking around.",
        "muted",
      ),
    );
    const pair = [state.pending?.world, state.pending?.other];
    const clue = pair.includes("darwin")
      ? "bird"
      : pair.includes("holmes")
        ? "dog"
        : pair.includes("bible")
          ? "coat"
          : "ward";
    btn(box, "See a clue now", () => go(clue), "primary");
    btn(box, "Back home", () => go("home"));
  }
  async function start() {
    if (sending || state.pending) return go("reading");
    const key = Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
    const payload = requestOf(state.draft);
    sending = true;
    fault = "";
    delete state.fault;
    delete state.done;
    state.pending = { ...payload, id: key, started: Date.now() };
    remember(pendingKey, state.pending);
    save();
    status();
    go("reading");
    try {
      const r = await fetch("/api/read", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...payload, read_key: key }),
        keepalive: true,
        signal: AbortSignal.timeout(20000),
      });
      if (!r.ok && [429, 503].includes(r.status)) {
        const { detail } = await r.json().catch(() => ({}));
        clearPending(key);
        if (detail?.reads) return showPaused(detail, payload);
        fault = state.fault =
          r.status === 429
            ? "All spots are full. Try again later."
            : "Live reads are paused. Try again later.";
        if (location.hash === "#reading") go("make");
      } else if (!r.ok && r.status >= 400 && r.status < 500) {
        clearPending(key);
        fault = state.fault = "Check your question or pick fewer parts.";
        if (location.hash === "#reading") go("make");
      } else if (r.ok) {
        const { id } = await r.json();
        if (id) {
          state.pending.id = id;
          remember(pendingKey, state.pending);
        }
      }
    } catch {
      /* A lost reply does not mean the server missed the request. */
    } finally {
      sending = false;
      save();
      status();
      poll();
    }
  }
  function showPaused(info, request) {
    // The draft stays as it was, so the question and books are not lost.
    state.draft = request;
    state.paused = { ...info, request };
    delete state.pending;
    remember(pendingKey, null);
    save();
    status();
    go("paused");
  }
  function pausedView() {
    const box = single(),
      info = state.paused;
    if (!info) return go("make");
    box.append(el("h2", "Live reads are paused"), el("p", info.message));
    if (info.request?.question)
      box.append(el("small", "Your question"), el("p", info.request.question));
    for (const r of info.reads) {
      box.append(el("small", r.label), el("h3", r.question), el("p", r.idea));
      if (r.discovery?.challenge)
        box.append(el("h3", "What did we miss?"), el("p", r.discovery.challenge));
      if (r.sources?.length)
        btn(box, "Read the lines", () => sources(r.sources), "primary");
    }
    btn(box, "Back to your question", () => go("make"));
    btn(box, "Back home", () => go("home"));
  }
  let polling = false,
    pollTimer;
  async function poll() {
    const pending = state.pending;
    if (!pending || polling || sending) return;
    clearTimeout(pollTimer);
    polling = true;
    try {
      const response = await fetch(
        "/api/reading/" + encodeURIComponent(pending.id),
        { signal: AbortSignal.timeout(20000), cache: "no-store" },
      );
      if (!response.ok && ![404, 410].includes(response.status)) throw Error();
      if (response.status === 404 && Date.now() - pending.started < 12000)
        return;
      const r = response.ok ? await response.json() : { status: "expired" };
      if (r.status === "reading") {
        status();
        return;
      }
      if (r.status === "paused" && r.reads)
        return showPaused(r, requestOf(pending.world ? pending : state.draft));
      const request = requestOf(
        pending.world ? pending : state.draft || pending,
      );
      if (r.status === "ready") {
        const previous = stored(historyKey, []);
        const entry = {
          id: pending.id,
          request,
          result: { ...r, detours: undefined, detour: undefined },
        };
        const all = [
          entry,
          ...(Array.isArray(previous) ? previous : []).filter(
            (x) => x.id !== pending.id,
          ),
        ].slice(0, 12);
        remember(historyKey, all);
        state.readings = [
          {
            id: pending.id,
            question: request.question,
            idea: r.idea,
            tokens: r.tokens,
            sources: r.sources,
            discovery: r.discovery,
            request,
          },
          ...state.readings.filter((x) => x.id !== pending.id),
        ].slice(0, 12);
        state.done = pending.id;
        fault = "";
        delete state.fault;
      } else {
        if (request.world && request.other) state.draft = request;
        fault = state.fault =
          r.status === "interrupted"
            ? "The server stopped. Your question is safe. Tap Read both books to try again."
            : "We could not finish this read. Please try again.";
      }
      clearPending(pending.id);
      save();
      status();
      if (location.hash === "#reading") {
        if (fault) go("make");
        else render();
      } else if (location.hash === "#saved") render();
    } catch {
      $("#readState").textContent = "Trying again…";
    } finally {
      polling = false;
      if (state.pending) pollTimer = setTimeout(poll, 3000);
    }
  }
  window.addEventListener("pageshow", () => {
    if (state.pending) poll();
  });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) poll();
  });
  window.addEventListener("storage", (event) => {
    if (event.key === historyKey) {
      syncRecent();
      status();
      if (location.hash === "#saved") render();
    }
    if (event.key === pendingKey && event.newValue && !state.pending) {
      state.pending = stored(pendingKey, null);
      status();
      poll();
    }
  });
  function render() {
    dialog.close();
    current = null;
    screen.replaceChildren();
    const key = location.hash.slice(1) || "home";
    for (const a of document.querySelectorAll("nav a")) {
      a.removeAttribute("aria-current");
      if (a.hash === "#" + (ids.includes(key) ? "home" : key))
        a.setAttribute("aria-current", "page");
    }
    if (key === "make") {
      const box = single();
      box.append(el("h1", "Make a story"));
      if (fault) box.append(el("p", fault, "muted"));
      if (state.pending || sending) {
        btn(box, "Go to your reading", () => go("reading"), "primary");
      } else {
        state.draft ??= { world: "holmes", other: "bible", question: "" };
        const host = el("div", "", "maker");
        box.append(host);
        trailMake(host, state.draft, save, start).catch(() => {
          host.replaceChildren(el("p", "We could not load the books."));
          btn(host, "Try again", render);
        });
      }
    } else if (key === "saved") saved();
    else if (key === "paused") pausedView();
    else if (key === "reading") reading();
    else if (key.startsWith("read/")) {
      const r = state.readings.find(
        (x) => localLink(x.id) === key || x.id === key.slice(5),
      );
      if (r) result(single(), r);
      else saved();
    } else {
      if (!ids.includes(key) && state.homeDay !== today()) {
        state.homeScene = ids[(ids.indexOf(state.homeScene) + 1) % ids.length];
        state.homeDay = today();
        save();
      }
      const returning =
        !ids.includes(key) && state.follow && state.follow.day !== today();
      if (returning && state.follow.request) nextQuestion(screen);
      else if (returning) {
        const reminder = el("div", "", "return-note");
        reminder.append(
          el("small", "You asked"),
          el("p", scenes[state.follow.id].ask),
        );
        screen.append(reminder);
      }
      story(
        ids.includes(key)
          ? key
          : returning && state.follow.id
            ? nextDay(state.follow.id)
            : state.homeScene || "coat",
      );
    }
    $("#share").style.visibility = current ? "visible" : "hidden";
    window.scrollTo(0, 0);
  }
  $("#share").onclick = () => share(current);
  window.addEventListener("hashchange", render);
  status();
  render();
  poll();
})();
