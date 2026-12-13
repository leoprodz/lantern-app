"use strict";
const $ = (id) => document.getElementById(id),
  modal = $("reader"),
  content = $("content");
const worlds = {
  holmes: [
    "Sherlock Holmes",
    "Arthur Conan Doyle",
    "Six books · 1905",
    0,
    "The observer under observation",
  ],
  early: [
    "Sherlock Holmes",
    "Arthur Conan Doyle",
    "Two novels · 1890",
    0,
    "The limits of selective attention",
  ],
  darwin: [
    "Charles Darwin",
    "Charles Darwin & editors",
    "Ten volumes",
    2,
    "The naturalist’s blind spot",
  ],
  federalist: [
    "The Federalist Papers",
    "Publius",
    "1787–88",
    4,
    "The limits of a political theory",
  ],
  bible: [
    "The Bible · KJV",
    "King James Version",
    "66 books",
    4,
    "The audience for a good deed",
  ],
  echo: [
    "Holmes × Darwin",
    "Doyle & Darwin",
    "Paired passages",
    2,
    "One word and a notebook",
  ],
  marks: [
    "Darwin × Genesis",
    "Darwin & Genesis",
    "Joint reading",
    2,
    "The ink blot and the striped flock",
  ],
  silence: [
    "Holmes × The Federalist",
    "Doyle & Publius",
    "Joint reading",
    0,
    "The evidence of silence",
  ],
  bridge: [
    "Holmes × Darwin",
    "Doyle & Darwin",
    "Joint reading",
    2,
    "Two ways of seeing",
  ],
};
const drafts = new Map();
let library,
  key,
  idx,
  route,
  revision = 0,
  saved = JSON.parse(localStorage.getItem("lantern.saved") || "[]"),
  run = null,
  userBrowsing = localStorage.getItem("lantern.browseWhileWaiting") === "1";
localStorage.removeItem("lantern.browseWhileWaiting");
const RECENT_KEY = "lantern.recent.v1";
const RETRY_KEY = "lantern.retry.v1";

function recentReadings() {
  try {
    const list = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
    return Array.isArray(list) ? list.slice(0, 12) : [];
  } catch {
    return [];
  }
}

function writeRecent(item) {
  const list = recentReadings().filter((entry) => entry.id !== item.id);
  list.unshift(item);
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, 12)));
  } catch {}
}

function retryReading() {
  try {
    const item = JSON.parse(localStorage.getItem(RETRY_KEY) || "null");
    return item?.request?.world && item?.request?.question ? item : null;
  } catch {
    return null;
  }
}

function writeRetry(reading, result) {
  try {
    localStorage.setItem(
      RETRY_KEY,
      JSON.stringify({
        request: requestFor(reading),
        message: result?.message || "This reading stopped before it was ready.",
      }),
    );
  } catch {}
}

function clearRetry() {
  localStorage.removeItem(RETRY_KEY);
}

function readKey() {
  try {
    if (crypto.randomUUID) return crypto.randomUUID();
    const bytes = new Uint8Array(24);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join(
      "",
    );
  } catch {
    throw new Error("Secure storage is not available in this browser.");
  }
}

function requestFor(reading) {
  const request = {
    world: reading.world,
    question: reading.question,
  };
  if (reading.other) request.other = reading.other;
  if (reading.scope || reading.sections)
    request.sections = reading.scope || reading.sections;
  if (reading.otherScope || reading.other_sections)
    request.other_sections = reading.otherScope || reading.other_sections;
  if (reading.early) request.early = reading.early;
  if (reading.read_key) request.read_key = reading.read_key;
  return request;
}

function cacheReading(reading, result) {
  if (!reading?.id || result?.status !== "ready") return;
  writeRecent({
    id: reading.id,
    request: requestFor(reading),
    result: { ...result, detours: undefined, detour: undefined },
  });
}

function openCachedReading(item) {
  if (!item?.result || !item?.request) return;
  showAnswer(item.result, {
    ...item.request,
    scope: item.request.sections,
    otherScope: item.request.other_sections,
    id: item.id,
  });
}
const base = (k) => (k === "early" ? "holmes" : k);
function el(tag, text, cls = "") {
  const n = document.createElement(tag);
  n.textContent = text;
  n.className = cls;
  return n;
}
function action(parent, text, fn, cls = "entry") {
  const b = el("button", text, cls);
  b.type = "button";
  b.onclick = fn;
  parent.append(b);
  return b;
}
let refreshReadingControls;
function panel(title) {
  refreshReadingControls = null;
  const heading = el("h2", title);
  heading.id = "panelTitle";
  heading.tabIndex = -1;
  modal.setAttribute("aria-labelledby", heading.id);
  content.replaceChildren(heading);
  if (!modal.open) modal.showModal();
  heading.focus({ preventScroll: true });
  modal.scrollTop = 0;
}
$("close").onclick = () => modal.close();
async function api(path, options) {
  const res = await fetch(path, options);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const error = new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Unable to load this reading.",
    );
    error.status = res.status;
    throw error;
  }
  return res.json();
}
const get = (w, id) => api("/api/passage/" + w + "/" + encodeURIComponent(id));
const address = () => key + "/" + idx;
const source = (k) => [route[k + "World"] || base(key), route[k]];
function refreshSave() {
  const on = saved.includes(address());
  $("savedCount").textContent = saved.length + liveList().length;
  $("saveThreadBtn").classList.toggle("is-saved", on);
  $("saveThreadBtn").title = on
    ? "Remove from collection"
    : "Save to collection";
  $("saveThreadBtn").setAttribute("aria-pressed", on);
  $("saveThreadBtn").setAttribute("aria-label", $("saveThreadBtn").title);
}
$("saveThreadBtn").onclick = () => {
  saved = saved.includes(address())
    ? saved.filter((x) => x !== address())
    : [address(), ...saved];
  localStorage.setItem("lantern.saved", JSON.stringify(saved));
  refreshSave();
};
function navigate(k, i = 0) {
  modal.close();
  if (location.hash === "#" + k + "/" + i) fromHash();
  else location.hash = k + "/" + i;
}
function fromHash() {
  const home = !location.hash || ["#top", "#home"].includes(location.hash);
  document.body.classList.toggle("discovering", home);
  document
    .querySelector('[data-nav="home"]')
    .classList.toggle("is-active", home);
  document.title = home
    ? "Lantern — Follow an idea anywhere"
    : "Lantern — Reader";
  if (!home) $("askForm").after($("status"), $("detour"));
  if (home) {
    revision++;
    browse();
    showHome();
    return;
  }
  document.body.classList.remove("unrevealed");

  const [k, i] = location.hash.slice(1).split("/");
  if (k === "discover") return openDiscovery(i);
  if (!Object.hasOwn(library, k)) {
    location.replace("#home");
    return;
  }
  key = k;
  idx = Number.isInteger(+i) && library[key].routes[+i] ? +i : 0;
  rememberStory();
  render().catch((e) => ($("status").textContent = e.message));
}
window.onhashchange = () => {
  if (library) fromHash();
};
async function original(w, id) {
  panel("Opening source…");
  const loading = content.firstChild;
  try {
    const u = await get(w, id);
    if (!modal.open || content.firstChild !== loading) return;
    panel(u.label);
    content.append(
      el("p", u.before, "secondary"),
      el("p", u.text, "evidence"),
      el("p", u.after, "secondary"),
    );
    const link = el("a", "Open full edition ↗");
    link.target = "_blank";
    link.rel = "noopener";
    link.href =
      "https://www.gutenberg.org/ebooks/" +
      (w === "federalist" ? 18 : w === "bible" ? 10 : id.split(".")[0]);
    content.append(link);
    content.querySelector(".evidence").scrollIntoView({ block: "center" });
  } catch (e) {
    if (modal.open && content.firstChild === loading) panel(e.message);
  }
}
function pick(k) {
  panel(worlds[k][0]);
  content.append(el("p", library[k].model + " · " + worlds[k][2], "secondary"));
  library[k].routes.forEach((r, i) =>
    action(content, r.question, () => navigate(k, i)),
  );
  action(content, "View included works", () => {
    panel(worlds[k][0]);
    for (const s of library[k].sections || [])
      content.append(el("p", sectionLabel(s)));
  });
}
function comparison() {
  panel("What did the shorter reading miss?");
  content.append(
    el("p", "What should Watson say when Holmes becomes overconfident?"),
  );
  content.append(
    el(
      "p",
      "114,316 input tokens · Lexical retrieval with adjacent paragraphs",
      "secondary",
    ),
    el(
      "p",
      "Savant suggested handing Holmes an encyclopedia. That is the wrong incident.",
    ),
  );
  content.append(
    el(
      "p",
      "877,969 input tokens · Six books and The Federalist Papers",
      "secondary",
    ),
    el(
      "p",
      "Savant found “Norbury”. It gave the preceding paragraph as the source. Open both to check.",
    ),
  );
  action(content, "Inspect the cited paragraph · 834.522", () =>
    original("holmes", "834.522"),
  );
  action(content, "Read the actual request · 834.523", () =>
    original("holmes", "834.523"),
  );
  content.append(
    el(
      "p",
      "That was the first run. In three repeats with the same six questions, the full reading found Norbury and 834.523 three times. The shorter reading never did. Its keyword selector left out that paragraph. One full reading also confused two characters.",
      "secondary",
    ),
  );
}
function atlas() {
  panel("Your Atlas");
  if (discoveries.size) {
    action(content, "Browse all crossings →", () => browseDiscoveries());
    const current = discoveries.get(idx);
    const origin =
      current ||
      discoveries.get(
        (localStorage.getItem("lantern.continue") || "").split("/")[1],
      ) ||
      discoveries.values().next().value;
    content.append(
      el("p", "Follow an idea from " + pairName(origin), "secondary"),
    );
    discoveryLink(content, origin);
    relatedItems(origin).forEach((item) =>
      discoveryLink(content, item, [origin.id]),
    );
  }
  for (const item of liveList())
    trail(content, [
      ...(item.steps || []),
      { id: item.id, label: item.job.discovery?.hinge || item.question },
    ]);
  const ids = new Set();
  for (const item of liveList())
    for (const w of [item.world, item.other]) if (w) ids.add(w);
  for (const ref of [
    ...saved,
    ...JSON.parse(localStorage.getItem("lantern.seen") || "[]").reverse(),
  ]) {
    const [k, i] = ref.split("/");
    const r = library[k]?.routes[i];
    const linked =
      k === "discover"
        ? discoveries.get(i)?.worlds
        : r
          ? [r.aWorld || base(k), r.bWorld || base(k)]
          : [];
    for (const w of linked || []) ids.add(w);
  }
  if (ids.size) {
    content.append(el("p", "Worlds you’ve explored", "secondary"));
    for (const w of ids)
      if (allWorlds.has(w)) action(content, worlds[w][0], () => configure(w));
  }
  content.append(el("p", "Published readings", "secondary"));
  for (const [k, data] of Object.entries(library)) {
    if (!data.routes.length) continue;
    action(
      content,
      worlds[k][0] + " · " + worlds[k][2] + " · " + data.routes[0].question,
      () => navigate(k),
    ).dataset.published = k;
  }
  action(content, "Browse all worlds →", gather);
}
$("openAtlas").onclick = atlas;
function collect() {
  panel("Saved readings");
  function row(title, meta, open, remove) {
    const line = el("div", "", "saved-row");
    const button = action(line, "", open);
    button.append(el("small", meta), el("span", title));
    action(
      line,
      "Remove",
      () => {
        remove();
        refreshSave();
        collect();
      },
      "citation-toggle",
    ).setAttribute("aria-label", "Remove " + title);
    content.append(line);
  }
  for (const item of liveList()) {
    const meta = [item.world, item.other]
      .filter(Boolean)
      .map((id) => worlds[id]?.[0] || id)
      .join(" × ");
    row(
      item.question,
      meta,
      () => showAnswer(item.job, item),
      () => {
        localStorage.setItem(
          "lantern.readings",
          JSON.stringify(liveList().filter((x) => x.id !== item.id)),
        );
      },
    );
  }
  if (!saved.length && !liveList().length)
    content.append(
      el("p", "Save a story or live reading to find it here on this device."),
    );
  for (const a of saved) {
    const [k, i] = a.split("/");
    const item = k === "discover" ? discoveries.get(i) : library[k]?.routes[i];
    const meta =
      k === "discover" && item
        ? pairName(item)
        : worlds[k] && worlds[k][0] + " · " + worlds[k][2];
    row(
      item?.question || "Reading unavailable",
      meta || "Saved reading",
      () => item && navigate(k, i),
      () => {
        saved = saved.filter((x) => x !== a);
        localStorage.setItem("lantern.saved", JSON.stringify(saved));
      },
    );
    if (k === "discover" && item)
      content.lastChild.firstChild.dataset.discovery = i;
  }
}
function catalogList(parent, exclude) {
  const input = el("input", "", "catalog-search");
  input.type = "search";
  input.placeholder = "Search author, work or topic";
  input.setAttribute("aria-label", input.placeholder);
  const count = el("span", "", "catalog-count");
  count.setAttribute("role", "status");
  const list = el("div", "", "catalog-results");
  parent.append(input, count, list);
  const entries = new Map();
  for (const row of allWorlds.values()) {
    if (row.id === exclude) continue;
    const button = el("button", "", "entry");
    button.type = "button";
    list.append(button);
    button.dataset.catalog = row.id;
    button.append(
      el("span", row.title),
      el("small", row.author + " · " + row.category),
    );
    entries.set(row.id, button);
  }
  input.oninput = () => {
    input.setCustomValidity("");
    let visible = 0;
    for (const [id, button] of entries) {
      button.hidden = !matchesWorld(allWorlds.get(id), input.value);
      if (!button.hidden) visible++;
    }
    count.textContent = visible
      ? visible + " of " + entries.size + " worlds"
      : "No matches. Try another author or work.";
    list.scrollTop = 0;
  };
  input.onkeydown = (e) => {
    if (e.key === "Enter" && !e.isComposing) {
      e.preventDefault();
      const matches = list.querySelectorAll("button:not([hidden])");
      if (matches.length === 1) matches[0].click();
      else if (matches.length) matches[0].focus();
    }
  };
  input.oninput();
  return entries;
}

function sectionLabel(code) {
  return code === "body"
    ? "Full text"
    : allWorlds.get("bible")?.sectionLabels?.[code] || code;
}

function readingGuard(launch, valid, alternate) {
  const hint = el("p", "", "secondary");
  launch.before(hint);
  function refresh() {
    hint.hidden = !run;
    hint.textContent = run
      ? "A reading is in progress. You can prepare the next one here."
      : "";
    launch.disabled = !!run || !valid();
    if (alternate) alternate.disabled = launch.disabled;
  }
  refreshReadingControls = refresh;
  refresh();
  return refresh;
}
function pendingReading() {
  try {
    const pending = JSON.parse(localStorage.getItem("lantern.pending"));
    if (
      typeof pending?.id === "string" &&
      /^[a-zA-Z0-9_-]+$/.test(pending.id) &&
      typeof pending.question === "string" &&
      allWorlds.has(pending.world) &&
      (!pending.other || allWorlds.has(pending.other)) &&
      (!pending.read_key || pending.read_key.length >= 32)
    )
      return pending;
  } catch {}
  localStorage.removeItem("lantern.pending");
  return null;
}
let retryTimer;
function readingFinished() {
  clearTimeout(retryTimer);
  clearInterval(elapsedTimer);
  if (run?.id && pendingReading()?.id === run.id)
    localStorage.removeItem("lantern.pending");
  run = null;
  $("askForm").querySelector("button").disabled = false;
  refreshReadingControls?.();
  renderHomeReadingStatus?.();
}
function configure(k, question = "", selected = null, back = gather) {
  const row = allWorlds.get(k);
  panel(row.title);
  const backButton = action(
    content,
    "← Back to worlds",
    back,
    "citation-toggle",
  );
  backButton.dataset.backResults = "";
  content.prepend(backButton);
  content.append(el("p", row.author + " · " + row.category, "secondary"));
  const form = el("form");
  const label = el("label", "Ask about this world");
  const input = el("textarea", "", "live-input");
  input.rows = 2;
  input.maxLength = 480;
  input.required = true;
  input.minLength = 3;
  input.placeholder = "What would you like to know?";
  input.value = question;
  label.append(input);
  form.append(label);
  const works = el("details", "", "scene");
  const title = el("summary");
  const list = el("div", "", "section-list");
  const toggle = action(
    works,
    "Clear all",
    () => {
      const on = !boxes.some((box) => box.checked);
      boxes.forEach((box) => (box.checked = on));
      update();
    },
    "citation-toggle",
  );
  toggle.type = "button";
  works.prepend(title);
  works.append(list);
  const boxes = row.sections.map((name) => {
    const line = el("label", "", "entry"),
      box = el("input");
    box.type = "checkbox";
    box.checked = !selected || selected.includes(name);
    box.value = name;
    box.onchange = update;
    line.append(box, document.createTextNode(sectionLabel(name)));
    list.append(line);
    return box;
  });
  if (boxes.length > 1) form.append(works);
  const launch = el("button", "Start a live reading →", "primary-action");
  launch.type = "submit";
  form.append(launch);
  function update() {
    const n = boxes.filter((b) => b.checked).length;
    title.textContent =
      n === boxes.length
        ? "All " + n + " sections · Change"
        : n + " of " + boxes.length + " sections";
    toggle.textContent = n ? "Clear all" : "Select all";
    cross.disabled = !n;
    refresh();
  }
  input.oninput = () => input.setCustomValidity("");
  form.onsubmit = (e) => {
    e.preventDefault();
    if (run || launch.disabled) return;
    if (input.value.trim().length < 3) {
      input.setCustomValidity("Enter at least three characters.");
      input.reportValidity();
      return;
    }
    const chosen = boxes.filter((b) => b.checked).map((b) => b.value);
    modal.close();
    begin({
      world: k,
      question: input.value.trim(),
      scope: chosen.length === boxes.length ? undefined : chosen,
      steps: [],
    });
  };
  content.append(form);
  const cross = action(content, "Cross with another world →", () => {
    const chosen = boxes.filter((b) => b.checked).map((b) => b.value);
    overlaps({
      first: k,
      question: input.value.trim(),
      selected: chosen,
      back: () => configure(k, input.value, chosen, back),
    });
  });
  const refresh = readingGuard(launch, () => boxes.some((b) => b.checked));
  update();
  if (library[k]?.routes)
    action(content, "Read published stories →", () => pick(k));
  if (question) input.focus();
}

function gather() {
  const title = "Browse " + allWorlds.size + " worlds";
  panel(title);
  const body = el("div");
  content.append(body);
  body.append(
    el(
      "p",
      "Choose one world to ask a question or add a second world.",
      "secondary",
    ),
  );
  for (const [id, button] of catalogList(body))
    button.onclick = () => {
      const list = body.querySelector(".catalog-results");
      const top = list.scrollTop;
      configure(id, "", null, () => {
        panel(title);
        content.append(body);
        list.scrollTop = top;
        button.focus({ preventScroll: true });
      });
    };
}
$("gather").onclick = gather;
function activeWorlds(ids, label) {
  const box = $("activeWorlds");
  box.replaceChildren();
  $("activeLabel").textContent = label;
  for (const id of new Set(ids)) {
    const row = allWorlds.get(id);
    if (!row) continue;
    const button = action(box, "", () => configure(id), "world-item-btn");
    button.dataset.world = id;
    button.append(
      el("span", "", "world-dot"),
      el("span", row.author + " · " + row.title),
    );
  }
}
function openPicker(picks, question = "") {
  modal.close();
  if (run) return waitView();
  if (question) {
    liveQuestion.value = question;
    liveQuestion.oninput();
  }
  if (location.hash !== "#home") location.hash = "home";
  fromHash();
  picker.show(picks);
  $("worldPicker").scrollIntoView({ block: "nearest" });
}

document
  .querySelectorAll("[data-time]")
  .forEach((b) => (b.onclick = () => navigate(b.dataset.time)));
$("compare").onclick = () => {
  panel("One question, two editions");
  content.append(el("p", library.early.routes[0].question));
  for (const k of ["early", "holmes"]) {
    const r = library[k].routes[0];
    action(
      content,
      worlds[k][2] + " · " + library[k].tokens.toLocaleString() + " tokens",
      () => navigate(k),
    );
    content.append(el("p", r.idea));
    action(
      content,
      "Read the evidence ↗",
      () => original("holmes", r.a),
      "citation-toggle",
    );
  }
  content.append(
    el(
      "p",
      "These are independent readings of different selections. The dates mark publication cutoffs, not changes in the author’s beliefs.",
      "secondary",
    ),
  );
};
document.querySelectorAll("[data-nav]").forEach(
  (b) =>
    (b.onclick = () =>
      ({
        home: () => {
          if (location.hash === "#home") fromHash();
          else location.hash = "home";
        },
        ask: () => {
          if (run) return waitView();
          if (document.body.matches(".discovering,.unrevealed"))
            return gather();
          $("askInput").focus();
        },
        collect,
        atlas,
      })[b.dataset.nav]()),
);
$("btnOriginal").onclick = $("togglePassageBtn").onclick = () =>
  original(...source("a"));
$("btnChallenge").onclick = () => {
  const open = $("challengePanel").classList.toggle("is-open");
  $("btnChallenge").classList.toggle("is-active", open);
  if (open) $("challengePanel").scrollIntoView({ block: "center" });
};
$("btnSomewhereElse").onclick = () => {
  panel("Take this idea somewhere else");
  content.append(el("p", route.next));
  if (["early", "holmes", "darwin"].includes(key))
    action(content, library.echo.routes[0].question, () => navigate("echo"));
  if (library.bridge && ["holmes", "early", "darwin"].includes(key))
    action(
      content,
      "Holmes × Darwin · " + library.bridge.routes[0].question,
      () => navigate("bridge"),
    );
  action(content, "Follow this question into another world →", () =>
    carry(source("a")[0], route.question + " " + route.idea, [
      { address: address(), label: route.question },
    ]),
  );
};
async function render() {
  browse();
  $("togglePassageBtn").onclick = () => original(...source("a"));
  const stamp = ++revision;
  const w = worlds[key],
    data = library[key];
  route = data.routes[idx];
  const readingWorlds = [
    ...new Set(["a", "b", "c"].map((letter) => source(letter)[0])),
  ];
  activeWorlds(readingWorlds, "In this reading");
  $("atlasLinks").replaceChildren();
  for (const id of readingWorlds)
    action(
      $("atlasLinks"),
      worlds[id][0] + " ↗",
      () => configure(id),
      "citation-toggle",
    );
  const linked = [...discoveries.values()].filter((item) =>
    item.worlds.some((id) => readingWorlds.includes(id)),
  );
  for (const item of linked.slice(0, 2)) discoveryLink($("atlasLinks"), item);
  document.querySelector(".time-card").hidden = base(key) !== "holmes";
  const ask = $("askInput");
  if (ask.dataset.address !== address()) {
    if (ask.dataset.address) drafts.set(ask.dataset.address, ask.value);
    ask.value = drafts.get(address()) || "";
    ask.dataset.address = address();
  }
  window.scrollTo(0, 0);
  refreshSave();
  $("worldEyebrow").textContent = "World · " + w[0];
  $("eraTag").textContent = w[2];
  $("questionHeadline").textContent = route.question;
  const origin = source("a")[0];
  const path = $("path");
  path.replaceChildren();
  const steps = [{ address: address(), label: route.question }];
  if (key === "echo" || key === "bridge") {
    trail(path, [
      { address: "holmes/0", label: "Holmes" },
      {
        address: address(),
        label:
          key === "silence" ? "Silence → The Federalist" : "Memory → Darwin",
      },
    ]);
  }
  action(
    path,
    "Follow this idea into another world →",
    () => carry(origin, route.question + " " + route.idea, steps),
    "citation-toggle",
  );
  if (key === "silence")
    silenceWalk(
      [0, 1, 2].includes(+location.hash.split("/")[2])
        ? +location.hash.split("/")[2]
        : 0,
    );
  if (key === "marks") {
    const card = el("section", "", "experiment");
    card.append(
      el("small", "Genesis 30 · A letter to J. D. Hooker", "sceneLabel"),
      el(
        "h2",
        "Jacob peeled stripes into sticks and set them in front of his flock. The young were born striped and spotted. What else did he do?",
      ),
    );
    action(card, "Look closer at the flock →", () => {
      card.replaceChildren(
        el(
          "p",
          "He put the sticks out when the stronger animals bred and held them back for the weaker ones. That makes it hard to tell what the sticks did.",
        ),
      );
      action(
        card,
        "Read Genesis 30:41–42 ↗",
        () => original("bible", "bible:gen:30:41"),
        "citation-toggle",
      );
      card.append(
        el(
          "p",
          "In a letter to Hooker, Darwin discusses a mother who linked a birthmark to an ink blot. He recounts W. Hunter’s way to check such stories. Ask the mother before the birth, record her prediction, then compare it with what actually happened.",
        ),
      );
      action(
        card,
        "Read Darwin’s letter ↗",
        () => original("darwin", "2087.1095"),
        "citation-toggle",
      );
      action(
        card,
        "Who else wrote things down to catch their own mistakes? →",
        () => navigate("echo"),
      );
    });
    path.prepend(card);
  }
  if (key === "holmes")
    action(
      path,
      "When is silence evidence?  Holmes → Hamilton → Darwin",
      () => navigate("silence"),
      "citation-toggle",
    );
  $("threadTitle").textContent =
    key === "bible" && idx === 1
      ? "A word at the moment of betrayal"
      : idx
        ? "A different reading"
        : w[4];
  $("threadLead").textContent = route.idea;
  $("threadArt").src = "/art/" + w[3] + ".jpg";
  $("threadArt").alt = w[0] + " illustration";
  $("bylinePortrait").src = "/art/" + (w[3] + 1) + ".jpg";
  $("bylinePortrait").alt = "";
  $("challengePanel").classList.remove("is-open");
  $("btnChallenge").classList.remove("is-active");
  $("challengeText").textContent = route.challenge + " ";
  action(
    $("challengeText"),
    "Read the counterexample ↗",
    () => original(...source("c")),
    "citation-toggle",
  );
  $("bylineAuthor").textContent = ["silence", "marks"].includes(key)
    ? "Savant 1.4 · Edited joint reading"
    : data.tokens
      ? "Savant 1.4 · Saved reading"
      : "Editorial reading";
  $("bylineMeta").textContent = data.tokens
    ? data.tokens.toLocaleString() +
      " input tokens · Interpretation with linked passages"
    : "Interpretation with linked passages";
  $("timeEraLabel").textContent = "Holmes · publication cutoffs";
  $("extras").replaceChildren();
  action(
    $("extras"),
    "More questions",
    () => pick(route.aWorld || key),
    "citation-toggle",
  );
  addNextStory($("extras"));
  action($("extras"), "Why long context?", comparison, "citation-toggle");
  action(
    $("extras"),
    "Copy link",
    async () => {
      try {
        await navigator.clipboard.writeText(location.origin + "/#" + address());
        $("toast").textContent = "Reading link copied";
        $("toast").classList.add("is-visible");
        setTimeout(() => $("toast").classList.remove("is-visible"), 1800);
      } catch {
        panel("Reading link");
        content.append(el("p", location.origin + "/#" + address()));
      }
    },
    "citation-toggle",
  );
  document
    .querySelectorAll("[data-world]")
    .forEach((b) =>
      b.classList.toggle("is-active", b.dataset.world === base(key)),
    );
  document
    .querySelectorAll("[data-time]")
    .forEach((b) => b.classList.toggle("is-active", b.dataset.time === key));
  $("threadPara1").replaceChildren();
  $("threadPara2").replaceChildren();
  $("citAuthor").textContent = worlds[origin][1];
  $("citTitle").textContent = "";
  $("citFull").textContent = "";
  $("citDate").textContent = worlds[key === "early" ? key : origin][2];
  const [a, b] = await Promise.all(["a", "b"].map((x) => get(...source(x))));
  if (stamp !== revision) return;
  $("citTitle").textContent = a.section;
  $("citFull").textContent = a.label;
  $("originalExcerpt").textContent = a.text;
  for (const [u, x, id] of [
    [a, "a", "threadPara1"],
    [b, "b", "threadPara2"],
  ]) {
    const node = $(id);
    const offset =
      key === "marks" && x === "b"
        ? u.text.indexOf("I have attended to the several statements")
        : 0;
    if (offset > 0) u.text = "…" + u.text.slice(offset);
    node.textContent =
      u.text.length > 270
        ? u.text.slice(0, 265).replace(/\s+\S*$/, "") + "… "
        : u.text + " ";
    action(
      node,
      u.label + " ↗",
      () => original(...source(x)),
      "citation-toggle",
    );
  }
  action(
    $("extras"),
    route.next,
    () => {
      $("askInput").value = route.next;
      $("askInput").focus();
    },
    "citation-toggle",
  );
}
function passageRow(c, world) {
  const row = el("details", "", "scene"),
    label = el("summary", "");
  label.append(
    el(
      "small",
      (c.world ? worlds[c.world][0] + " · " : "") +
        (c.label || c.unit_id) +
        " · Context",
      "sceneLabel",
    ),
    el("span", "“" + c.quote + "”"),
  );
  row.append(label);

  row.ontoggle = async () => {
    if (!row.open || row.childElementCount > 1) return;
    const context = el("div", "Opening source…");
    row.append(context);
    try {
      const u = await get(c.world || world, c.unit_id);
      context.replaceChildren(
        el("p", u.before, "secondary"),
        el("p", u.text, "evidence"),
        el("p", u.after, "secondary"),
      );
    } catch {
      context.textContent = "Source unavailable. Reopen to retry.";
      row.addEventListener("toggle", () => context.remove(), { once: true });
    }
  };
  return row;
}
function showAnswer(job, reading = run) {
  if (job.items?.length) return showLiveDiscoveries(job, reading);
  const { question, world, scope, early } = reading,
    d = job.discovery;
  const es = /[¿¡áéíóúñ]/i.test(question + job.idea);
  const title = question;
  panel(title);
  const root = content;
  const id = reading.id || question;
  const steps = [...(reading.steps || []), { id, label: title }];
  if (reading.steps?.length) trail(root, steps);
  if (reading.vote)
    root.append(el("div", "Your prediction · " + reading.vote, "secondary"));
  root.append(
    el(
      "small",
      [worlds[world][0], ...(scope || []).map(sectionLabel)].join(" · "),
      "secondary",
    ),
    el("p", job.idea, "readerThought"),
  );
  if (d) {
    const counter = el("details", "", "scene");
    counter.append(
      el("summary", es ? "Otra forma de verlo" : "Another reading"),
      el("p", d.challenge),
    );
    root.append(counter);
    if (d.hinge) root.append(el("p", d.hinge, "readerTurn"));
  }
  const pair = el("details", "", "liveEvidence");
  pair.append(
    el("summary", es ? "Ver pasajes originales" : "Read original passages"),
  );
  for (const c of job.sources) pair.append(passageRow(c, world));
  root.append(pair);
  if (d) {
    action(root, d.next + " ↗", () => {
      if (!early) return configure(world, d.next, scope);
      modal.close();
      drafts.set("early/0", d.next);
      navigate("early");
      if (key === "early" && idx === 0) $("askInput").value = d.next;
      $("askInput").focus();
    });
  }
  const save = action(
    root,
    es ? "Guardar esta lectura" : "Save this reading",
    () => {
      const list = JSON.parse(
        localStorage.getItem("lantern.readings") || "[]",
      ).filter((x) => x.id !== id);
      list.unshift({
        id,
        question,
        world,
        scope,
        early,
        steps: reading.steps,
        other: reading.other,
        otherScope: reading.otherScope,
        vote: reading.vote,
        job: {
          idea: job.idea,
          sources: job.sources,
          discovery: d,
          tokens: job.tokens,
        },
      });
      localStorage.setItem("lantern.readings", JSON.stringify(list));
      save.textContent = es
        ? "Guardado en este dispositivo"
        : "Saved on this device";
      refreshSave();
    },
    "citation-toggle",
  );
  action(
    root,
    es
      ? "Llevar la pregunta a otro mundo →"
      : "Follow this idea into another world →",
    () => {
      save.click();
      carry(reading.other || world, d?.next || question, steps);
    },
    "entry",
  );
  root.append(
    el(
      "p",
      "Savant · " +
        job.tokens.toLocaleString() +
        (es
          ? " tokens de entrada · Interpretación con citas verificadas"
          : " input tokens · Interpretation with checked quotations"),
      "secondary",
    ),
  );
}
function overlaps({
  first,
  question = liveQuestion.value,
  selected,
  back,
} = {}) {
  const picks = first ? [first] : [];
  const draft = new Map();
  if (first) draft.set(first, selected);
  const focus = el("textarea", "", "live-input");
  focus.rows = 2;
  focus.placeholder = "Optional question";
  focus.maxLength = 480;
  focus.setAttribute("aria-label", "Idea to follow");
  focus.value = question;
  focus.oninput = () => {
    delete focus.dataset.idea;
    focus.setCustomValidity("");
  };
  function commit() {
    for (const id of picks) if (draft.has(id)) saveScope(id, draft.get(id));
  }
  function choose(slot) {
    panel(slot === 0 ? "Choose the first world" : "Choose the second world");
    const other = picks[1 - slot];
    if (other) {
      const fixed = allWorlds.get(other);
      action(
        content,
        "← " + fixed.author + " · " + fixed.title,
        () => {
          if (picks.length === 2) return review();
          if (back) return back();
          picks.pop();
          choose(0);
        },
        "pair-back",
      );
    } else
      content.append(
        el(
          "p",
          "Pick two worlds. Try a question or write your own.",
          "secondary",
        ),
      );
    for (const [id, button] of catalogList(content, other)) {
      button.dataset.pair = id;
      button.onclick = () => {
        picks[slot] = id;
        if (picks.length === 2) review();
        else choose(1);
      };
    }
    if (picks.length === 2)
      action(content, "Cancel change", review, "citation-toggle");
    else if (picks.length) {
      const home = action(
        content,
        "Continue on Home →",
        () => {
          commit();
          openPicker(picks, focus.value.trim());
        },
        "citation-toggle",
      );
      readingGuard(home, () => true);
    } else
      action(
        content,
        "Browse published crossings →",
        () => browseDiscoveries(),
        "citation-toggle",
      );
  }
  function review() {
    panel("Cross two worlds");
    const options = el("div", "", "pair-options");
    const published = el("div");
    published.id = "pairDiscoveries";
    const ideas = el("div", "", "ideas");
    let mounted = false;
    content.append(options, focus);
    const launch = action(
      content,
      "Start a live reading →",
      () => {
        if (launch.disabled || run) return;
        const value = (focus.value || focus.placeholder).trim();
        if (focus.value && value.length < 3) {
          focus.setCustomValidity(
            "Enter at least three characters or leave this blank.",
          );
          return focus.reportValidity();
        }
        if (
          picks.every(
            (id) => draft.get(id).length === allWorlds.get(id).sections.length,
          ) &&
          picks.reduce((sum, id) => sum + allWorlds.get(id).tokens, 0) > 4000000
        ) {
          warning.hidden = false;
          warning.scrollIntoView({ block: "nearest" });
          return;
        }
        commit();
        modal.close();
        picker.show(picks);
        liveQuestion.value = value;
        liveQuestion.oninput();
        startPair(
          ...picks,
          value || undefined,
          [],
          ...picks.map((id) => scopes.get(id)),
        );
      },
      "primary-action",
    );
    launch.id = "launchPair";
    const warning = el(
      "p",
      "These books may be too long. Pick fewer parts.",
      "secondary",
    );
    warning.setAttribute("role", "alert");
    warning.hidden = true;
    launch.before(warning);
    const home = action(
      content,
      "Continue on Home →",
      () => {
        commit();
        liveQuestion.value = focus.value.trim();
        liveQuestion.oninput();
        openPicker(picks);
      },
      "citation-toggle",
    );
    const valid = () => picks.every((id) => draft.get(id)?.length);
    const refresh = readingGuard(launch, valid, home);
    for (const [slot, id] of picks.entries()) {
      const row = allWorlds.get(id);
      const change = action(options, "", () => choose(slot), "pair-change");
      change.dataset.changeSlot = slot;
      change.append(
        el("span", row.author + " · " + row.title),
        el("small", "Change"),
      );
      if (!draft.has(id)) draft.set(id, scopes.get(id) || row.sections);
      if (row.sections.length < 2) continue;
      const group = el("details", "", "scene");
      const label = el("summary");
      const list = el("div", "", "section-list");
      options.append(group);
      group.append(label);
      const toggle = action(
        group,
        "",
        () => {
          const on = !boxes.some((b) => b.checked);
          boxes.forEach((b) => (b.checked = on));
          update();
        },
        "citation-toggle",
      );
      group.append(list);
      const boxes = row.sections.map((name) => {
        const line = el("label", "", "entry");
        const box = el("input");
        box.type = "checkbox";
        box.value = name;
        box.checked = draft.get(id).includes(name);
        box.onchange = update;
        line.append(box, document.createTextNode(sectionLabel(name)));
        list.append(line);
        return box;
      });
      function update() {
        const selected = boxes.filter((b) => b.checked).map((b) => b.value);
        warning.hidden = true;
        draft.set(id, selected);
        if (mounted) offerIdeas(ideas, focus, picks, draft);
        label.textContent =
          selected.length + " of " + boxes.length + " sections · Edit ▾";
        toggle.textContent = selected.length ? "Clear all" : "Select all";
        refresh();
      }
      update();
    }
    refresh();
    content.append(ideas, published);
    mounted = true;
    offerIdeas(ideas, focus, picks, draft);
    const matches = [...discoveries.values()].filter((item) =>
      picks.every((id) => item.worlds.includes(id)),
    );
    if (matches.length) {
      published.append(
        el("p", "From these collections · read instantly", "secondary"),
      );
      matches.slice(0, 2).forEach((item) => discoveryLink(published, item));
      if (matches.length > 2)
        action(
          published,
          "All " + matches.length + " discoveries ↗",
          () => browseDiscoveries(matches),
          "citation-toggle",
        );
    }
  }
  choose(picks.length);
}
$("cross").onclick = () => overlaps();
const liveList = () =>
  JSON.parse(localStorage.getItem("lantern.readings") || "[]");
const busy = () => $("askForm").querySelector("button").disabled;
function trail(parent, steps) {
  const nav = el("nav", "", "trail");
  nav.setAttribute("aria-label", "Your path");
  for (const s of steps) {
    if (nav.children.length) nav.append(el("span", "→"));
    action(
      nav,
      s.label,
      () => {
        if (s.address) {
          modal.close();
          location.hash = s.address;
        } else {
          const item = liveList().find((x) => x.id === s.id);
          if (item) showAnswer(item.job, item);
        }
      },
      "citation-toggle",
    );
  }
  parent.append(nav);
}
function carry(first, idea, steps) {
  const es = /[¿¡áéíóúñ]/i.test(idea);
  panel(es ? "¿Adónde llevamos esta pregunta?" : "Where should this idea go?");
  const select = el("select", "");
  select.setAttribute("aria-label", es ? "Segundo mundo" : "Second world");
  for (const row of allWorlds.values()) {
    if (row.id !== first)
      select.add(new Option(row.author + " · " + row.title, row.id));
  }
  content.append(el("p", idea), el("p", worlds[first][0] + " ×"), select);
  action(
    content,
    es ? "Leer las dos ediciones completas →" : "Read both complete editions →",
    () => {
      modal.close();
      startPair(first, select.value, idea, steps);
    },
  );
}
function startPair(
  world,
  other,
  question = "What unexpected connection links these worlds, and where does it break?",
  steps = [],
  scope,
  otherScope,
) {
  begin({
    world,
    other,
    scope,
    otherScope,
    question: question.slice(0, 480),
    steps,
  });
}
let picker;
const liveQuestion = $("liveQuestion");
const scopes = new Map();
const allWorlds = new Map();
function saveScope(id, values) {
  const sections = allWorlds.get(id).sections;
  const chosen =
    values.length && values.length < sections.length ? values : undefined;
  scopes.set(id, chosen);
  try {
    sessionStorage.setItem("lantern.scope." + id, JSON.stringify(chosen || []));
  } catch {}
}
function offerIdeas(host, field, ids, selection) {
  const params = new URLSearchParams();
  const keys = ids.slice();
  const ready = keys.every((id, i) => {
    const names = selection.get(id) || allWorlds.get(id).sections;
    if (!names.length) return false;
    const all = allWorlds.get(id).sections;
    if (names.length < all.length)
      params.set(i ? "b" : "a", names.map((n) => all.indexOf(n)).join(","));
    return true;
  });
  const path = "/api/ideas/" + keys.join("/");
  const token = Symbol();
  field.ideaToken = token;
  host.replaceChildren();
  if (
    field.dataset.idea &&
    field.value === field.dataset.idea &&
    field.dataset.source !== path + "?" + params
  ) {
    field.value = "";
    field.oninput();
  }
  field.placeholder = "What can these two books teach us?";
  if (!ready) return;
  const active = () => field.ideaToken === token && host.isConnected;
  const note = el("span", "Finding ideas…", "secondary");
  note.setAttribute("role", "status");
  host.append(note);
  fetch(path + "?" + params)
    .then((r) => r.json())
    .then(({ questions }) => {
      if (!active()) return;
      if (!questions?.length) throw Error();
      field.placeholder = questions[0];
      const bar = el("div", "", "idea-bar");
      host.replaceChildren(bar);
      note.textContent = "Try a question";
      bar.append(note);
      const fill = (q) => {
        field.value = q;
        field.oninput();
        field.dataset.idea = q;
        field.dataset.source = path + "?" + params;
        field.focus();
        field.setSelectionRange(0, 0);
      };
      const pick = action(
        bar,
        "Pick for me",
        async () => {
          pick.disabled = true;
          note.textContent = "Snap is picking…";
          const before = field.value;
          let changed = false;
          const mark = () => {
            changed = true;
          };
          field.addEventListener("input", mark);
          try {
            const r = await fetch(path + "/pick?" + params, { method: "POST" });
            const data = await r.json();
            if (!active()) return;
            const i = data.pick;
            if (
              !Number.isInteger(i) ||
              !questions[i] ||
              questions[i] !== data.questions[i]
            )
              throw Error();
            buttons.forEach((btn, j) => btn.classList.toggle("best", i === j));
            note.textContent = "Snap’s pick";
            if (!changed && !before && !field.value) fill(questions[i]);
          } catch {
            if (active()) note.textContent = "No top pick. Try any one.";
          } finally {
            field.removeEventListener("input", mark);
            pick.disabled = false;
          }
        },
        "pick-idea",
      );
      const buttons = questions.map((q, i) => {
        const btn = action(host, q, () => fill(q), "idea");
        btn.dataset.idea = i;
        return btn;
      });
    })
    .catch(() => {
      if (active()) note.textContent = "No ideas yet. Write your own question.";
    });
}

function updatePair(first, second) {
  activeWorlds([first, second], "Selected worlds");
  const box = $("readScope");
  box.replaceChildren();
  for (const id of [first, second]) {
    const entry = allWorlds.get(id);
    if (entry.sections.length <= 1) continue;
    const select = el("select", "");
    select.dataset.scope = id;
    select.setAttribute("aria-label", "Reading scope · " + entry.title);
    select.add(
      new Option(
        "All " +
          entry.sections.length +
          ({
            plato: " dialogues",
            shakespeare: " works",
            bible: " books",
            holmes: " books",
            darwin: " volumes",
          }[id] || " sections"),
        "",
      ),
    );
    for (const name of entry.sections)
      select.add(new Option(sectionLabel(name), name));
    if (!scopes.has(id)) {
      try {
        const raw = sessionStorage.getItem("lantern.scope." + id);
        const values = entry.sections.includes(raw) ? [raw] : JSON.parse(raw);
        if (
          Array.isArray(values) &&
          values.length &&
          values.every((name) => entry.sections.includes(name))
        )
          scopes.set(id, values);
      } catch {}
    }
    const chosen = scopes.get(id) || [];
    if (chosen.length > 1) {
      const subset = new Option(
        chosen.length + " selected · " + chosen.map(sectionLabel).join(", "),
        "__subset",
      );
      select.add(subset);
      select.value = subset.value;
    } else select.value = chosen[0] || "";
    select.onchange = () =>
      saveScope(
        id,
        select.value === "__subset"
          ? chosen
          : select.value
            ? [select.value]
            : [],
      );
    box.append(select);
  }
  box.onchange = () =>
    offerIdeas($("homeIdeas"), liveQuestion, [first, second], scopes);
  box.onchange();
}
function setupCatalog(rows) {
  for (const row of rows) {
    allWorlds.set(row.id, row);
    if (!worlds[row.id])
      worlds[row.id] = [
        row.author + " · " + row.title,
        row.author,
        row.category,
        0,
        row.about,
      ];
  }
  $("gather").textContent = "Browse " + allWorlds.size + " worlds";
  picker = createWorldPicker($("worldPicker"), rows, updatePair);
}
try {
  liveQuestion.value = sessionStorage.getItem("lantern.questionDraft") || "";
} catch {}
liveQuestion.oninput = () => {
  delete liveQuestion.dataset.idea;
  liveQuestion.setCustomValidity("");
  try {
    sessionStorage.setItem("lantern.questionDraft", liveQuestion.value);
  } catch {}
};
$("liveHome").onsubmit = (event) => {
  event.preventDefault();
  if (run) return waitView();
  if (!picker) return;
  const question = (liveQuestion.value || liveQuestion.placeholder).trim();
  if (question.length < 3) {
    liveQuestion.setCustomValidity("Enter at least three characters.");
    return liveQuestion.reportValidity();
  }
  const [a, b] = picker.value();
  const scope = (id) => scopes.get(id);
  if (
    !scope(a) &&
    !scope(b) &&
    allWorlds.get(a).tokens + allWorlds.get(b).tokens > 4000000
  ) {
    return alert("These books may be too long. Pick fewer parts.");
  }
  startPair(a, b, question, [], scope(a), scope(b));
};
let elapsedTimer;
function waitView() {
  userBrowsing = false;
  localStorage.removeItem("lantern.browseWhileWaiting");
  const r = run;
  if (!r) return;
  activeWorlds([r.world, r.other], "Reading now");
  document.body.classList.remove("discovering", "unrevealed");
  $("askForm").after($("status"), $("detour"));
  document.body.classList.add("following");
  $("worldEyebrow").textContent = [r.world, r.other]
    .filter(Boolean)
    .map((k) => worlds[k][0])
    .join(" × ");
  $("questionHeadline").textContent = r.question;
  $("eraTag").textContent = "";
  $("liveHome").hidden = true;
  const spanish = /[¿¡áéíóúñ]/i.test(r.question);
  const names = [r.scope, r.otherScope]
    .filter(Boolean)
    .map((group) => group.map(sectionLabel).join(", "));
  const updateTime = () => {
    const seconds = Math.max(0, Math.floor((Date.now() - r.started) / 1000));
    $("status").textContent =
      (spanish
        ? r.id
          ? "Savant está leyendo "
          : "Enviando a Savant · "
        : r.id
          ? "Savant is reading "
          : "Sending to Savant · ") +
      (names.length && (!r.other || (r.scope && r.otherScope))
        ? names.join(" × ")
        : r.other
          ? spanish
            ? "las dos colecciones"
            : "both collections"
          : spanish
            ? "tu selección"
            : "your selection") +
      " · " +
      Math.floor(seconds / 60) +
      ":" +
      String(seconds % 60).padStart(2, "0");
  };
  r.started ||= Date.now();
  clearInterval(elapsedTimer);
  updateTime();
  elapsedTimer = setInterval(updateTime, 1000);
  const box = $("detour");
  box.replaceChildren();
  trail(box, r.steps || []);
  window.renderReadingPreview(box, r, {
    el,
    action,
    original,
    savePending,
    catalog: allWorlds,
    spanish,
  });
  action(
    box,
    spanish
      ? "Seguir explorando mientras Savant lee →"
      : "Browse while you wait ↗",
    () => {
      userBrowsing = true;
      localStorage.setItem("lantern.browseWhileWaiting", "1");
      fromHash();
    },
    "wait-browse",
  );
}
function savePending() {
  if (run?.id) {
    try {
      localStorage.setItem("lantern.pending", JSON.stringify(run));
    } catch {
      const { cards, ...small } = run;
      localStorage.setItem("lantern.pending", JSON.stringify(small));
    }
  }
}

function browse() {
  clearInterval(elapsedTimer);
  $("liveHome").hidden = !!run;
  if (run)
    $("status").textContent = "Live reading in progress · " + run.question;
  document.body.classList.remove("following");
  $("detour").replaceChildren();
  if (run)
    action(
      $("detour"),
      "Return to your question →",
      waitView,
      "citation-toggle",
    );
}
async function poll() {
  const active = run;
  if (!active?.id) return;
  try {
    clearTimeout(retryTimer);

    const j = await api("/api/reading/" + active.id, {
      cache: "no-store",
      signal: AbortSignal.timeout(20000),
    }).catch((error) => {
      if (
        error.status === 404 &&
        active.read_key &&
        !active.server_id &&
        Date.now() - active.started < 12000
      )
        return { status: "reading" };
      if (error.status === 404 || error.status === 410)
        return {
          status: "expired",
          message: "This reading expired. You can start a new one.",
        };
      throw error;
    });
    if (active !== run) return;
    const here = document.body.classList.contains("following");
    if (active.error) {
      delete active.error;
      savePending();
      renderHomeReadingStatus();
    }
    if (j.status === "reading") {
      if (
        (!run.cards?.length && j.detours?.length) ||
        (j.snap && j.snap !== "pending" && j.snap !== active.snap)
      ) {
        run.snap = j.snap;
        run.cards = j.detours;
        savePending();
        if (here) waitView();
      }
      retryTimer = setTimeout(poll, 2200);
      return;
    }
    if (j.status === "ready") cacheReading(active, j);
    const canRetry =
      (active.read_key || active.other) &&
      ["failed", "unsupported", "expired", "interrupted"].includes(j.status);
    if (canRetry) {
      writeRetry(active, j);
    }
    readingFinished();
    $("status").replaceChildren();
    browse();
    renderHomeReadingStatus();
    if (here) fromHash();
    if (j.status === "ready") {
      const done = {
        ...active,
        job: {
          items: j.items,
          idea: j.idea,
          sources: j.sources,
          discovery: j.discovery,
          tokens: j.tokens,
        },
      };
      action(
        $("status"),
        "Open your reading · " + done.question,
        () => showAnswer(done.job, done),
        "citation-toggle",
      );
      if (here && !modal.open) showAnswer(done.job, done);
    } else {
      $("status").textContent = j.message;
      const cards = j.detours?.length ? j.detours : active.cards;
      if (j.status === "unsupported" && cards?.length) {
        const spanish = /[¿¡áéíóúñ]/i.test(active.question);
        const title = spanish
          ? "Pasajes de la vista previa"
          : "Preview passages";
        const link = action(
          $("status"),
          title + " ↗",
          () => {
            panel(title);
            content.append(el("p", active.question, "secondary"));
            window.renderReadingPreview(
              content,
              { ...active, cards, previewGuess: "skip" },
              { el, action, original, catalog: allWorlds, spanish },
            );
          },
          "citation-toggle",
        );
        link.style.display = "block";
      }
      if (here && $("homeScreen").offsetWidth)
        $("status").scrollIntoView({ block: "center" });
    }
  } catch (e) {
    if (active !== run) return;
    clearInterval(elapsedTimer);
    retryTimer = setTimeout(poll, 10000);
    active.error = "We lost the link. We’ll check again.";
    savePending();
    renderHomeReadingStatus();
    $("status").textContent = e.message;
    action(
      $("status"),
      "Resume reading",
      () => {
        waitView();
        poll();
      },
      "citation-toggle",
    );
    action(
      $("status"),
      "Back home",
      () => {
        userBrowsing = true;
        localStorage.setItem("lantern.browseWhileWaiting", "1");
        fromHash();
      },
      "citation-toggle",
    );
  }
}
async function begin(data) {
  if (busy()) {
    waitView();
    return;
  }
  const btn = $("askForm").querySelector("button");
  btn.disabled = true;
  clearRetry();
  userBrowsing = false;
  localStorage.removeItem("lantern.browseWhileWaiting");
  run = {
    ...data,
    read_key: data.read_key || readKey(),
    server_id: false,
  };
  run.started = Date.now();
  run.id = run.read_key;
  savePending();
  waitView();
  window.scrollTo(0, 0);
  try {
    const j = await api("/api/read", {
      signal: AbortSignal.timeout(30000),
      method: "POST",
      headers: { "Content-Type": "application/json" },
      keepalive: true,
      body: JSON.stringify(requestFor(run)),
    });
    run.id = j.id;
    run.server_id = true;
    delete run.error;
    savePending();
    poll();
  } catch (err) {
    if (err.status === 422 || err.status === 429) {
      readingFinished();
      fromHash();
    } else {
      savePending();
      renderHomeReadingStatus();
      poll();
    }
    $("status").textContent = err.message;
    $("status").scrollIntoView({ block: "center" });
  }
}
$("askForm").onsubmit = (e) => {
  e.preventDefault();
  const question = $("askInput").value.trim();
  if (question.length < 3) return;
  if (key === "marks")
    return startPair("darwin", "bible", question, [
      { address: address(), label: route.question },
    ]);
  if (["bridge", "echo", "silence"].includes(key))
    return startPair(
      "holmes",
      key === "silence" ? "federalist" : "darwin",
      question,
      [{ address: address(), label: route.question }],
    );
  begin({
    question,
    world: base(key),
    early: key === "early",
    steps: [],
  });
};
const editionControls = document.querySelectorAll(
  '#cross, #gather, [data-nav="atlas"], [data-nav="collect"], #compare, #btnChallenge',
);
editionControls.forEach((button) => (button.disabled = true));
Promise.all([api("/api/library"), api("/api/worlds")])
  .then(([data, rows]) => {
    setupCatalog(rows);
    library = data;
    $("launchLive").disabled = false;
    editionControls.forEach((button) => (button.disabled = false));
    fromHash();
    run = pendingReading();
    if (run) {
      $("askForm").querySelector("button").disabled = true;
      if (!userBrowsing) waitView();
      else browse();
      renderHomeReadingStatus();
      poll();
    }
  })
  .catch((e) => {
    $("homeStatus").append($("status"));
    $("status").textContent = "Could not open the library. " + e.message;
    action($("status"), "Retry", () => location.reload(), "citation-toggle");
  });

const silenceScenes = [
  [
    "The dog",
    "holmes",
    "834.224",
    "Someone led a racehorse out of the stable at night. The dog never barked. Who would you question first?",
    ["A stranger", "Someone the dog knew"],
    "Holmes already knows someone took the horse. The silence narrows who it could have been. His inference depends on the dog normally barking at strangers.",
    "What if the dog slept through the theft?",
    "Silver Blaze",
  ],
  [
    "The jury",
    "federalist",
    "federalist:p1580",
    "The Constitution requires juries in criminal trials. It says nothing here about civil trials. What follows?",
    ["Civil juries are forbidden", "Lawmakers can choose"],
    "Hamilton argues that a missing obligation leaves discretion. The dog had a habit. A constitution has rules about who may act. You cannot transfer Holmes’s inference unchanged.",
    "What if the legislature never had that power to begin with?",
    "Federalist No. 83",
  ],
  [
    "The fossils",
    "darwin",
    "1228.294",
    "If species changed gradually, why aren’t the rocks full of every intermediate form?",
    ["The changes never happened", "The record missed them"],
    "Darwin questions the archive. A creature has to die in the right place, be buried and survive as a fossil. A gap means less when evidence rarely survives.",
    "Which discovery would make the gap harder to explain?",
    "On the Origin of Species",
  ],
];
function silenceWalk(step) {
  const box = $("path");
  $("questionHeadline").textContent = [
    "Why didn’t the dog bark?",
    "Can you still ask for a jury?",
    "Where are the missing fossils?",
  ][step];
  $("worldEyebrow").textContent = [
    "Silver Blaze · Sherlock Holmes",
    "Federalist No. 83 · Alexander Hamilton",
    "On the Origin of Species · Charles Darwin",
  ][step];
  $("eraTag").textContent = "Follow the idea";
  document.body.classList.add("unrevealed");
  box.replaceChildren();
  const tabs = el("nav", "", "trail");
  box.append(tabs);
  for (const [i, scene] of silenceScenes.entries()) {
    if (i) tabs.append(el("span", "→"));
    const t = action(
      tabs,
      scene[0],
      () => navigate("silence", "0/" + i),
      "citation-toggle",
    );
    t.setAttribute("aria-current", i === step ? "step" : "false");
  }
  const [label, w, id, prompt, opts, explanation, doubt, edition] =
    silenceScenes[step];
  const card = el("section", "", "experiment");
  box.append(card);
  card.append(
    el(
      "small",
      step +
        1 +
        " / 3 · " +
        worlds[w][0] +
        (step === 2
          ? " · Editorial extension"
          : " · Savant connection, edited"),
      "sceneLabel",
    ),
    el("h2", prompt),
  );
  const answers = el("div", "", "choices"),
    reveal = el("div", "", "reveal");
  card.append(answers, reveal);
  const choiceKey = "lantern.silence.v2." + step;
  function chooseScene(ix) {
    localStorage.setItem(choiceKey, String(ix));
    if (step === 0)
      card.querySelector("h2").textContent =
        "A racehorse was stolen in the night. You suspect…";
    for (const [i, b] of [...answers.children].entries())
      b.setAttribute("aria-pressed", i === ix);
    if (step === 2) document.body.classList.remove("unrevealed");
    reveal.replaceChildren(
      el(
        "p",
        step === 0
          ? (ix === 0
              ? "A stranger might have made the dog bark. "
              : "That was Holmes’s hunch. ") +
              "Someone took the horse without waking the stable boys. Holmes suspects a visitor the dog knew well."
          : explanation,
      ),
    );
    if (step === 0)
      reveal.append(
        el(
          "p",
          "Now try the same reasoning in court. If a law leaves something out, can you tell what the lawmakers intended?",
        ),
      );
    action(
      reveal,
      "Read the original · " + edition + " ↗",
      () => original(w, id),
      "citation-toggle",
    );
    reveal.append(el("p", doubt, "doubt"));
    if (step < 2)
      action(
        reveal,
        step === 0
          ? "Try the case of the missing jury →"
          : "Try Darwin’s missing fossils →",
        () => navigate("silence", "0/" + (step + 1)),
        "entry",
      );
    else {
      action(
        reveal,
        "Why did Jacob put striped sticks in front of his flock? →",
        () => navigate("marks"),
      );
      reveal.append(
        el(
          "p",
          "A clue, a choice, a gap. Before you trust silence, ask what would have made a sound.",
        ),
      );
      action(
        reveal,
        "Take silence into another world →",
        () =>
          carry(
            "darwin",
            "When is missing evidence a clue, and when is it a gap in the record?",
            silenceScenes.map((s, i) => ({
              address: "silence/0/" + i,
              label: s[0],
            })),
          ),
        "entry",
      );
    }
  }
  opts.forEach((o, i) => action(answers, o, () => chooseScene(i), "entry"));
  const old = localStorage.getItem(choiceKey);
  if (old === "0" || old === "1") chooseScene(+old);
  action(box, "Surprise me again ↗", surprise, "citation-toggle");
  action(
    box,
    "Copy this step ↗",
    async () => {
      try {
        await navigator.clipboard.writeText(
          location.origin + "/#silence/0/" + step,
        );
        $("stepCopy").textContent = "Link copied";
      } catch {
        panel("Share this step");
        content.append(el("p", location.href));
      }
    },
    "citation-toggle",
  ).id = "stepCopy";
}
const stories = [
  ["silence/0", "Who stole the racehorse?"],
  ["marks/0", "Could striped sticks give a lamb stripes?"],
  ["bible/1", "Why call Judas a friend?"],
  ["echo/0", "Why did Holmes ask Watson to whisper one word?"],
  ["holmes/2", "Why would Holmes let a criminal go?"],
  ["darwin/0", "Which facts did Darwin rush to write down?"],
  ["federalist/1", "How much freedom would you trade for safety?"],
  ["holmes/0", "Who was watching Sherlock Holmes?"],
  ["bible/0", "Who should see a good deed?"],
];
function rememberStory() {
  const a = address();
  if (key !== "discover" && !library[key]?.routes[idx]) return;
  const step =
    key === "silence" && ["1", "2"].includes(location.hash.split("/")[2])
      ? "/" + location.hash.split("/")[2]
      : "";
  localStorage.setItem(
    "lantern.continue",
    key === "discover" ? location.hash.slice(1) : a + step,
  );
  const history = JSON.parse(localStorage.getItem("lantern.seen") || "[]");
  if (!history.includes(a))
    localStorage.setItem("lantern.seen", JSON.stringify([...history, a]));
}
function surprise() {
  const seen = JSON.parse(localStorage.getItem("lantern.seen") || "[]");
  const previous = (localStorage.getItem("lantern.continue") || "")
    .split("/")
    .slice(0, 2)
    .join("/");
  let options = stories.filter(([a]) => !seen.includes(a) && a !== previous);
  if (!options.length) {
    options = stories.filter(([a]) => a !== previous);
    localStorage.setItem("lantern.seen", JSON.stringify([]));
  }
  modal.close();
  location.hash = options[Math.floor(Math.random() * options.length)][0];
}
function addNextStory(box) {
  const links = {
    "marks/0": 3,
    "echo/0": 5,
    "darwin/0": 1,
    "holmes/0": 3,
    "holmes/2": 6,
    "federalist/1": 4,
    "bible/0": 2,
    "bible/1": 4,
    "silence/0": 1,
  };
  const linked = discoveries.get(entrypoints[address()]);
  const next = linked
    ? ["discover/" + linked.id, linked.question]
    : stories[links[address()] ?? 0];
  action(
    box,
    "Up next · " + next[1],
    () => {
      location.hash = next[0];
    },
    "citation-toggle",
  );
  action(box, "Surprise me", surprise, "citation-toggle");
}

function readingPair(reading) {
  return [reading.world, reading.other]
    .filter(Boolean)
    .map((id) => worlds[id]?.[0] || id)
    .join(" × ");
}

function renderHomeReadingStatus() {
  const host = $("homeReadings");
  if (!host) return;
  host.replaceChildren();
  const pending = pendingReading();
  const retry = pending ? null : retryReading();
  const recent = recentReadings();
  if (pending) {
    const card = el("section", "", "home-reading-card home-reading-pending");
    card.dataset.readingState = pending.error ? "retry" : "reading";
    card.append(
      el(
        "small",
        pending.error ? "READING NEEDS YOUR ATTENTION" : "READING IN PROGRESS",
      ),
      el("h2", pending.question),
      el(
        "p",
        readingPair(pending) +
          (pending.error
            ? " · Your question is safe. Try again when you are ready."
            : " · You can leave this page. We will keep checking."),
        "secondary",
      ),
    );
    action(
      card,
      "Resume this reading →",
      () => {
        if (!run) {
          run = pending;
          run.started ||= Date.now();
        }
        waitView();
        poll();
      },
      "continue-btn",
    );
    host.append(card);
  }
  if (retry) {
    const card = el("section", "", "home-reading-card home-reading-pending");
    card.dataset.readingState = "retry";
    card.append(
      el("small", "READING DID NOT FINISH"),
      el("h2", retry.request.question),
      el(
        "p",
        readingPair(retry.request) +
          " · Your question is safe. You can try once more.",
        "secondary",
      ),
    );
    action(
      card,
      "Retry this reading →",
      () => {
        const request = retry.request;
        begin({
          world: request.world,
          other: request.other,
          question: request.question,
          scope: request.sections,
          otherScope: request.other_sections,
          early: request.early,
          steps: [],
        });
      },
      "continue-btn",
    );
    host.append(card);
  }
  if (recent.length) {
    const section = el("section", "", "home-reading-card home-reading-recent");
    section.append(el("small", "Recent reads"));
    const latest = recent[0];
    const latestButton = action(
      section,
      latest.request.question,
      () => openCachedReading(latest),
      "home-reading-link",
    );
    latestButton.dataset.recentId = latest.id;
    section.append(
      el(
        "p",
        readingPair(latest.request) + " · Ready on this device",
        "secondary",
      ),
    );
    if (recent.length > 1) {
      const more = el("details", "", "home-reading-more");
      more.append(el("summary", "Older reads · " + (recent.length - 1)));
      recent.slice(1).forEach((item) => {
        const button = action(
          more,
          item.request.question,
          () => openCachedReading(item),
          "home-reading-link",
        );
        button.dataset.recentId = item.id;
        more.append(el("small", readingPair(item.request), "secondary"));
      });
      section.append(more);
    }
    host.append(section);
  }
  host.hidden = !host.children.length;
}

function showHome() {
  window.scrollTo(0, 0);
  document.body.classList.remove("unrevealed");
  key = null;
  idx = 0;
  route = null;
  activeWorlds(picker.value(), "Selected worlds");
  $("homeStatus").append($("status"), $("detour"));
  refreshSave();
  renderHomeReadingStatus();
  document
    .querySelectorAll("[data-world]")
    .forEach((b) => b.classList.remove("is-active"));
  const resume = $("resume");
  resume.hidden = true;
  const last = localStorage.getItem("lantern.continue");
  if (last) {
    const [k, i, step] = last.split("/");
    const lastItem = k === "discover" ? discoveries.get(i) : null;
    const title =
      lastItem?.question ||
      (k === "silence"
        ? silenceScenes[+step || 0]?.[0]
        : library[k]?.routes[i]?.question);
    if (title) {
      resume.hidden = false;
      $("continueTitle").textContent = title;
      $("continueSub").textContent = lastItem
        ? pairName(lastItem)
        : k === "silence"
          ? "The silent dog · Step " + (Number(step || 0) + 1) + " of 3"
          : worlds[k][0];
      $("continueThumb").src =
        "/art/" + worlds[lastItem?.worlds[0] || k][3] + ".jpg";
      $("continueBtn").onclick = () => {
        location.hash = last;
      };
    }
  }
}
$("surpriseBtn").onclick = surprise;
document.querySelectorAll("[data-story]").forEach(
  (card) =>
    (card.onclick = () => {
      location.hash = stories[Number(card.dataset.story)][0];
    }),
);

const discoveries = new Map();
let entrypoints = {};
const pairName = (item) => item.worlds.map((w) => worlds[w][0]).join(" × ");
const pairKey = (item) => [...item.worlds].sort().join("/");
const relatedItems = (item) =>
  (item.related || [])
    .map((id) => discoveries.get(id))
    .filter((candidate) => candidate && candidate.id !== item.id);
let catalogReady = false;

function discoveryLink(parent, item, history = []) {
  const ancestry = history.filter((id) => id !== item.id).slice(-8);
  const button = action(parent, item.question, () =>
    navigate("discover", [item.id, ...ancestry].join("/")),
  );
  button.dataset.discovery = item.id;
  button.prepend(el("span", pairName(item), "discoveryKind"));
  return button;
}
function browseDiscoveries(items = [...discoveries.values()]) {
  panel("What nobody asked");
  const list = el("div", "");
  const pairs = new Map(items.map((item) => [pairKey(item), pairName(item)]));
  if (pairs.size > 1) {
    const filters = el("div", "", "choices");
    function choose(value) {
      list.replaceChildren();
      for (const b of filters.children)
        b.setAttribute("aria-pressed", b.dataset.filter === value);
      items
        .filter((item) => !value || pairKey(item) === value)
        .forEach((item) => discoveryLink(list, item));
    }
    for (const [value, label] of [["", "All"], ...pairs])
      action(filters, label, () => choose(value)).dataset.filter = value;
    content.append(filters);
    choose("");
  } else items.forEach((item) => discoveryLink(list, item));
  content.append(list);
}

function discoveryBody(item, live = false) {
  const body = el("section", "", "discoveryBody");
  const [left, right, third] = item.sources;
  if (live) {
    const es = /[¿¡áéíóúñ]/i.test(item.idea + item.next);
    const evidence = el("details", "", "liveEvidence");
    evidence.append(
      el(
        "summary",
        es
          ? "Ver los tres pasajes originales"
          : "Read all three original passages",
      ),
      ...item.sources.map((source) => passageRow(source)),
    );
    body.append(
      el("p", item.idea, "readerThought"),
      el("p", item.challenge),
      el("p", item.next, "readerTurn"),
      evidence,
      el(
        "div",
        "Savant · " +
          item.tokens.toLocaleString() +
          (es
            ? " tokens de entrada · Interpretación con citas verificadas"
            : " input tokens · Interpretation with checked quotations"),
        "secondary",
      ),
    );
    return body;
  }
  body.append(passageRow(left), passageRow(right), el("p", item.idea));
  const caveat = el("details", "", "missing");
  if (!live) caveat.id = "missingPiece";
  caveat.append(
    el("summary", "The missing piece"),
    passageRow(third),
    el("p", item.challenge),
  );
  body.append(
    caveat,
    el(
      "div",
      [
        "Savant · " +
          (live ? "Live" : item.edited ? "Edited" : "Published") +
          " joint reading",
        ...(item.sections
          ? [item.sections.map((s) => s.join(", ")).join(" × ")]
          : []),
        item.tokens.toLocaleString() + " input tokens",
        "Quotes checked against both editions. Interpretations can be challenged.",
      ].join(" · "),
      "secondary",
    ),
  );
  return body;
}

function openDiscovery(id) {
  ++revision;
  browse();
  key = "discover";
  idx = id;
  route = discoveries.get(id);
  document.body.classList.add("unrevealed");
  document
    .querySelectorAll("[data-world]")
    .forEach((b) => b.classList.remove("is-active"));
  window.scrollTo(0, 0);
  const path = $("path");
  path.replaceChildren();
  $("eraTag").textContent = "";
  $("worldEyebrow").textContent = "What nobody asked";
  if (!route) {
    $("questionHeadline").textContent = catalogReady
      ? "This discovery is unavailable."
      : "Opening discovery…";
    action(
      path,
      "Return home →",
      () => {
        location.hash = "home";
      },
      "citation-toggle",
    );
    return;
  }
  const item = route;
  activeWorlds(item.worlds, "In this discovery");
  rememberStory();
  refreshSave();
  const chain = location.hash
    .split("/")
    .slice(2, 10)
    .filter((k) => discoveries.has(k) && k !== id);
  const steps = chain.map((k, i) => ({
    address: ["discover", k, ...chain.slice(0, i)].join("/"),
    label: discoveries.get(k).question,
  }));
  if (steps.length) trail(path, steps);
  document.title = item.question + " · Lantern";
  $("worldEyebrow").textContent = pairName(item);
  $("questionHeadline").textContent = item.question;
  const controls = el("div", "", "extras");
  const update = () =>
    saved.includes(address()) ? "Remove from collection" : "Save discovery";
  const save = action(
    controls,
    update(),
    () => {
      $("saveThreadBtn").click();
      save.textContent = update();
    },
    "citation-toggle",
  );
  save.id = "saveDiscovery";
  const share = action(
    controls,
    "Copy link ↗",
    async () => {
      const url = location.href;
      try {
        await navigator.clipboard.writeText(url);
        share.textContent = "Link copied";
      } catch {
        panel("Reading link");
        content.append(el("p", url));
      }
    },
    "citation-toggle",
  );
  share.id = "shareDiscovery";
  action(
    controls,
    "All discoveries",
    () => browseDiscoveries(),
    "citation-toggle",
  );
  path.append(controls, discoveryBody(item));
  const related = el("section", "", "experiment");
  related.id = "related";
  const options = relatedItems(item).filter(
    (candidate) => !chain.includes(candidate.id),
  );
  if (options.length) {
    related.append(
      el("h2", "Follow the idea"),
      el(
        "div",
        item.routing === "snap" && options[0].id === item.related[0]
          ? "First suggestion selected by Snap"
          : "Related readings",
        "secondary",
      ),
    );
    for (const target of options)
      discoveryLink(related, target, [...chain, id]);
  }
  path.append(related);
  const next = action(related, "Explore a new crossing → " + item.next, () =>
    carry(item.worlds[1], item.next, [
      ...steps,
      { address: location.hash.slice(1), label: item.question },
    ]),
  );
  next.id = "freshCross";
  action(path, "Surprise me again ↗", surprise, "citation-toggle");
}

function showLiveDiscoveries(job, reading, index = job.openIndex || 0) {
  const item = job.items[index];
  panel(reading.question);
  const es = /[¿¡áéíóúñ]/i.test(reading.question + item.next);
  const { scope, otherScope, steps = [] } = reading;
  if (steps.length) trail(content, steps);
  const list = el("nav", "", "extras");
  list.id = "liveDiscoveries";
  job.items.forEach((lead, i) => {
    const choice = action(
      list,
      (es ? "Lectura " : "Discovery ") + (i + 1),
      () => showLiveDiscoveries(job, reading, i),
      "citation-toggle",
    );
    choice.setAttribute("aria-label", lead.question);
    choice.setAttribute("aria-pressed", i === index);
  });
  content.append(
    el(
      "div",
      [
        pairName(item),
        ...(scope || []).map(sectionLabel),
        ...(otherScope || []).map(sectionLabel),
      ].join(" · "),
      "secondary",
    ),

    list,
  );

  content.append(discoveryBody(item, true));
  const save = action(
    content,
    es ? "Guardar esta lectura" : "Save this collection",
    () => {
      const previous = liveList().filter((x) => x.id !== reading.id);
      const savedReading = { ...reading, job: { ...job, openIndex: index } };
      localStorage.setItem(
        "lantern.readings",
        JSON.stringify([savedReading, ...previous]),
      );
      save.textContent = es
        ? "Guardado en este dispositivo"
        : "Saved on this device";
      refreshSave();
    },
    "citation-toggle",
  );
  action(
    content,
    es ? "Llevar la pregunta a otro mundo →" : "Follow into another world →",
    () => {
      save.click();
      carry(item.worlds[1], item.next, [
        ...steps,
        { id: reading.id, label: item.question },
      ]);
    },
  );
}
$("browseDiscoveries").onclick = () => browseDiscoveries();
api("/api/discoveries")
  .then(({ items, entries }) => {
    entrypoints = entries || {};
    const displayed = new Set();
    const eligible = items.filter(
      (item) =>
        item.worlds?.length === 2 &&
        item.worlds.every((w) => Object.hasOwn(worlds, w)) &&
        item.sources?.length === 3 &&
        item.sources.every((c) => item.worlds.includes(c.world)) &&
        /^[a-zA-Z0-9-]+$/.test(item.id) &&
        Number.isFinite(item.tokens),
    );
    for (const item of eligible) {
      if (discoveries.has(item.id)) continue;
      discoveries.set(item.id, item);
      stories.push(["discover/" + item.id, item.question]);
      if (displayed.size < 3 && !displayed.has(pairKey(item))) {
        displayed.add(pairKey(item));
        discoveryLink($("discoveryPicks"), item);
      }
    }
    $("discoveryShelf").hidden = !discoveries.size;
    $("browseDiscoveries").textContent =
      "Browse all " + discoveries.size + " ↗";
  })
  .catch(() => {})
  .finally(() => {
    catalogReady = true;
    if (!library || document.body.classList.contains("following")) return;
    if (location.hash.startsWith("#discover/")) fromHash();
    else if (
      document.body.classList.contains("discovering") &&
      localStorage.getItem("lantern.continue")?.startsWith("discover/")
    )
      showHome();
  });
