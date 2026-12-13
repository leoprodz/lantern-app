/* The small, editable studio for a saved Lantern idea. */
(function () {
  "use strict";

  const styleId = "trail-make-style";
  const styles = `
    .trail-make { display:grid; gap:12px; max-width:760px; margin:0 auto; }
    .trail-make h1 { font:400 clamp(30px,6vw,52px)/1.02 var(--font-serif, Georgia, serif); color:var(--ink-display,#f5f1e9); }
    .trail-make .trail-make-lede { color:var(--ink-secondary,#b1aca2); max-width:52ch; }
    .trail-make label { display:grid; gap:7px; color:var(--amber-core,#ffb55c); font:700 12px/1.3 var(--font-sans,system-ui); letter-spacing:.08em; text-transform:uppercase; }
    .trail-make textarea, .trail-make select { width:100%; min-width:0; color:var(--ink-display,#f5f1e9); background:var(--bg-surface,#111); border:1px solid var(--rule-thread,#6e5540); border-radius:8px; padding:12px; font:18px/1.35 var(--font-serif,Georgia,serif); }
    .trail-make textarea { min-height:94px; resize:vertical; }
    .trail-make select { font:15px/1.35 var(--font-sans,system-ui); }
    .trail-make textarea:focus, .trail-make select:focus, .trail-make button:focus-visible { outline:2px solid var(--amber-core,#ffb55c); outline-offset:2px; }
    .trail-make .trail-make-picker { border:1px solid var(--border-subtle,#222); border-radius:10px; padding:12px; }
    .trail-make .trail-make-picker .world-picker__heading { display:none; }
    .trail-make .trail-make-picker .world-picker__slots { grid-template-columns:1fr; gap:8px; }
    .trail-make .trail-make-picker .world-picker__collision { display:none; }
    .trail-make .trail-make-scope { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
    .trail-make .trail-make-ideas { display:grid; gap:0; }
    .trail-make .trail-make-ideas-title { color:var(--amber-core,#ffb55c); font:700 12px/1.3 var(--font-sans,system-ui); letter-spacing:.08em; text-transform:uppercase; }
    .trail-make .trail-make-idea { display:block; width:100%; border:0; border-top:1px solid var(--rule-thread,#6e5540); padding:12px 4px; color:var(--ink-display,#f5f1e9); text-align:left; background:transparent; font:18px/1.3 var(--font-serif,Georgia,serif); }
    .trail-make .trail-make-idea:hover { color:var(--amber-core,#ffb55c); }
    .trail-make .trail-make-actions { display:flex; flex-wrap:wrap; gap:12px; align-items:center; }
    .trail-make .primary { border-radius:999px; padding:13px 20px; color:#14110d; background:var(--amber-core,#ffb55c); font:700 15px/1.2 var(--font-sans,system-ui); }
    .trail-make .link { color:var(--amber-core,#ffb55c); padding:8px 0; text-decoration:underline; text-underline-offset:4px; font:600 14px/1.2 var(--font-sans,system-ui); }
    .trail-make .trail-make-status { color:var(--ink-secondary,#b1aca2); font:14px/1.4 var(--font-sans,system-ui); }
    .trail-make .trail-make-scope label{min-width:0; word-break:break-word}
    .trail-make .trail-make-scope select{max-width:100%;margin:0}
    .trail-make .trail-make-lede{margin:0;font:16px system-ui}
    .trail-make .trail-make-picker .world-picker__metadata, .trail-make .world-picker__slot-head{display:none}
    .trail-make #worldPicker{gap:10px;margin:0}
    .trail-make .world-picker__slot{padding:0;border:0}
    .trail-make .trail-make-actions button{margin:0}
    .trail-make textarea{text-transform:none;letter-spacing:normal;margin:0}
    @media (max-width:360px){.trail-make .trail-make-scope{grid-template-columns:1fr}}
  `;

  function addStyles() {
    if (document.getElementById(styleId)) return;
    const node = document.createElement("style");
    node.id = styleId;
    node.textContent = styles;
    document.head.append(node);
  }

  function node(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function sectionIndex(row, names) {
    if (
      !row ||
      !Array.isArray(row.sections) ||
      !Array.isArray(names) ||
      !names.length ||
      names.length >= row.sections.length
    )
      return "";
    const indexes = names
      .map((name) => row.sections.indexOf(name))
      .filter((index) => index >= 0);
    return indexes.length ? indexes.join(",") : "";
  }

  function validSections(row, names) {
    return (
      !!row &&
      Array.isArray(row.sections) &&
      Array.isArray(names) &&
      names.length &&
      names.every((name) => row.sections.includes(name))
    );
  }

  async function trailMake(host, draft, save, start) {
    if (!host) throw new Error("trailMake needs a host element");
    const previousCancel = host.__lanternTrailMakeCancel;
    if (typeof previousCancel === "function") previousCancel();
    const instance = {};
    host.__lanternTrailMakeInstance = instance;
    const isCurrent = () =>
      host.isConnected && host.__lanternTrailMakeInstance === instance;
    const state = draft || {};
    const persist = typeof save === "function" ? save : () => {};
    const launch = typeof start === "function" ? start : () => {};
    addStyles();
    host.replaceChildren();
    host.classList.add("trail-make");

    const lede = node(
      "p",
      "trail-make-lede",
      "Pick two books. Ask one question.",
    );
    const pickerHost = node("div", "trail-make-picker");
    const scopeHost = node("div", "trail-make-scope");
    const questionLabel = node("label", "", "Your question");
    const question = document.createElement("textarea");
    question.id = "trailQuestion";
    question.maxLength = 480;
    question.minLength = 3;
    question.placeholder = "What can these two books teach us?";
    questionLabel.htmlFor = question.id;
    questionLabel.append(question);
    const ideasHost = node("div", "trail-make-ideas");
    const status = node("p", "trail-make-status");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    status.setAttribute("aria-atomic", "true");
    const actions = node("div", "trail-make-actions");
    const read = node("button", "primary", "Read both books →");
    read.type = "button";
    actions.append(read);
    host.append(
      lede,
      pickerHost,
      scopeHost,
      questionLabel,
      actions,
      ideasHost,
      status,
    );
    pickerHost.id = "worldPicker";
    read.disabled = true;

    let rows = [];
    let byId = new Map();
    let picker;
    let requestVersion = 0;
    let pickController;

    host.__lanternTrailMakeCancel = () => {
      requestVersion += 1;
      pickController?.abort();
      pickController = undefined;
    };

    function writeDraft() {
      state.question = question.value;
      persist(state);
    }

    function selectedIds() {
      return [state.world, state.other].filter(Boolean);
    }

    function renderScopes() {
      scopeHost.replaceChildren();
      for (const key of [state.world, state.other]) {
        const row = byId.get(key);
        if (!row || row.sections.length < 2) continue;
        const label = node(
          "label",
          "",
          key === state.world ? "First book" : "Next book",
        );
        const select = document.createElement("select");
        select.setAttribute(
          "aria-label",
          `${row.title || row.id} part to read`,
        );
        const all = node("option", "", `All of ${row.title || "this book"}`);
        all.value = "";
        select.append(all);
        row.sections.forEach((name) => {
          const option = node("option", "", name);
          option.value = name;
          select.append(option);
        });
        const chosen =
          state.world === key ? state.sections : state.other_sections;
        if (validSections(row, chosen))
          select.value = chosen.length === 1 ? chosen[0] : "";
        select.onchange = () => {
          const value = select.value ? [select.value] : undefined;
          if (state.world === key) state.sections = value;
          else state.other_sections = value;
          persist(state);
          loadIdeas();
        };
        label.append(select);
        scopeHost.append(label);
      }
    }

    function renderIdeas(questions) {
      ideasHost.replaceChildren();
      if (!Array.isArray(questions) || !questions.length) return;
      ideasHost.append(
        node("p", "trail-make-ideas-title", "Try a question or write your own"),
      );
      for (const text of questions.slice(0, 3)) {
        const button = node("button", "trail-make-idea", text);
        button.type = "button";
        button.onclick = () => {
          question.value = text;
          writeDraft();
          question.focus();
        };
        ideasHost.append(button);
      }
      const pick = node("button", "link", "Pick for me");
      pick.type = "button";
      pick.onclick = async () => {
        if (!isCurrent()) return;
        const version = requestVersion,
          before = question.value;
        pickController?.abort();
        const controller = new AbortController();
        pickController = controller;
        pick.disabled = true;
        status.textContent = "Snap is choosing…";
        try {
          const query = ideaQuery();
          const response = await fetch(
            `/api/ideas/${encodeURIComponent(state.world)}/${encodeURIComponent(state.other)}/pick?${query}`,
            { method: "POST", signal: controller.signal },
          );
          if (!response.ok) throw new Error("Pick failed");
          const result = await response.json();
          if (
            !isCurrent() ||
            version !== requestVersion ||
            before !== question.value
          )
            return;
          const picked = Number.isInteger(result.pick)
            ? result.questions?.[result.pick]
            : "";
          if (picked && questions[result.pick] === picked) {
            if (question.value) {
              const choices = ideasHost.querySelectorAll(".trail-make-idea");
              choices.forEach(
                (b, i) =>
                  (b.textContent =
                    (i === result.pick ? "★ " : "") + questions[i]),
              );
              status.textContent = "Tap the star to use this pick.";
              return;
            }
            question.value = picked;
            writeDraft();
            status.textContent = "Snap picked one to start with.";
          } else
            status.textContent = "No clear pick. Choose the question you like.";
        } catch (error) {
          if (
            error?.name !== "AbortError" &&
            isCurrent() &&
            version === requestVersion
          )
            status.textContent = "Pick a question or write your own.";
        } finally {
          if (pickController === controller) {
            pickController = undefined;
            pick.disabled = false;
          }
        }
      };
      ideasHost.append(pick);
    }

    function ideaQuery() {
      const params = new URLSearchParams();
      const left = byId.get(state.world);
      const right = byId.get(state.other);
      const leftIndex = sectionIndex(left, state.sections);
      const rightIndex = sectionIndex(right, state.other_sections);
      if (leftIndex) params.set("a", leftIndex);
      if (rightIndex) params.set("b", rightIndex);
      return params.toString();
    }

    async function loadIdeas() {
      pickController?.abort();
      pickController = undefined;
      persist();
      const version = ++requestVersion;
      renderScopes();
      renderIdeas([]);
      if (!state.world || !state.other) return;
      status.textContent = "Finding ideas…";
      try {
        const response = await fetch(
          `/api/ideas/${encodeURIComponent(state.world)}/${encodeURIComponent(state.other)}?${ideaQuery()}`,
        );
        if (!response.ok) throw new Error("Ideas failed");
        const result = await response.json();
        if (!isCurrent() || version !== requestVersion) return;
        renderIdeas(result.questions);
        status.textContent =
          "Your question stays yours. Savant reads only after you press Read both books.";
      } catch {
        if (isCurrent() && version === requestVersion)
          status.textContent =
            "Write your own question. You can still read both books.";
      }
    }

    question.value = typeof state.question === "string" ? state.question : "";
    question.oninput = () => {
      question.setCustomValidity("");
      status.textContent = "";
      writeDraft();
    };
    read.onclick = () => {
      const value = question.value.trim();
      if (value.length < 3) {
        question.setCustomValidity("Type at least three letters.");
        question.reportValidity();
        return;
      }
      question.setCustomValidity("");
      writeDraft();
      launch(state);
    };

    try {
      const response = await fetch("/api/worlds");
      if (!response.ok) throw new Error("Worlds failed");
      rows = await response.json();
      if (!isCurrent()) return;
      byId = new Map(rows.map((row) => [row.id, row]));
      const initial = [state.world, state.other].every((key) => byId.has(key))
        ? [state.world, state.other]
        : undefined;
      let loading = true;
      picker = createWorldPicker(pickerHost, rows, (left, right) => {
        if (loading || !isCurrent()) return;
        const changed = state.world !== left || state.other !== right;
        state.world = left;
        state.other = right;
        if (changed) {
          if (!validSections(byId.get(left), state.sections))
            state.sections = undefined;
          if (!validSections(byId.get(right), state.other_sections))
            state.other_sections = undefined;
          persist(state);
        }
        loadIdeas();
      });
      loading = false;
      read.disabled = false;
      picker.show(initial || picker.value());
    } catch {
      if (!isCurrent()) return;
      status.textContent = "The books did not load.";
      const retry = node("button", "link", "Try again");
      retry.onclick = () => trailMake(host, draft, save, start);
      host.append(retry);
    }

    return { draft: state, picker, refresh: loadIdeas };
  }

  window.trailMake = trailMake;
})();
