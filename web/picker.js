/* Lantern's world pair picker. Loaded before app.js and intentionally has no dependencies. */
(function () {
  "use strict";

  const clean = (value) =>
    String(value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, " ")
      .trim();

  function matchesWorld(item, text) {
    const query = clean(text);
    if (!query) return true;
    const fields = clean(
      [
        item.title,
        item.author,
        item.category,
        item.about,
        item.aliases,
        ...item.sections,
        ...Object.values(item.sectionLabels || {}),
      ].join(" "),
    );
    return query.split(" ").every((word) => fields.includes(word));
  }
  window.matchesWorld = matchesWorld;

  const pairKey = "lantern.worldPair.v1";

  function make(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function createWorldPicker(container, catalog, onChange) {
    if (!container) throw new Error("World picker needs a container");
    const source = Array.isArray(catalog) ? catalog : [];
    const byId = new Map(source.map((item) => [item.id, item]));
    const categories = [
      "All worlds",
      ...new Set(source.map((item) => item.category).filter(Boolean)),
    ];
    const state = {
      values: restorePair() || dailyPair(),
      side: null,
      query: "",
      category: "All worlds",
    };

    function validPair(pair) {
      return (
        Array.isArray(pair) &&
        pair.length === 2 &&
        pair[0] !== pair[1] &&
        pair.every((id) => byId.has(id))
      );
    }

    function restorePair() {
      try {
        const pair = JSON.parse(window.sessionStorage.getItem(pairKey));
        return validPair(pair) ? pair : null;
      } catch {
        return null;
      }
    }

    function dailyPair() {
      const day = Math.floor(Date.now() / 86400000);
      const first = source[day % source.length];
      const partners = source.filter(
        (item) =>
          item.id !== first.id &&
          item.category !== first.category &&
          first.tokens + item.tokens <= 4000000,
      );
      return [
        first.id,
        (
          partners[day % partners.length] ||
          source.find((item) => item.id !== first.id)
        ).id,
      ];
    }

    function selected(side) {
      return byId.get(state.values[side]) || null;
    }

    function notify() {
      if (validPair(state.values)) {
        try {
          window.sessionStorage.setItem(pairKey, JSON.stringify(state.values));
        } catch {
          // Selection still works when browser storage is unavailable.
        }
      }
      if (
        typeof onChange === "function" &&
        state.values[0] &&
        state.values[1]
      ) {
        onChange(state.values[0], state.values[1]);
      }
    }

    function searchMatches(item) {
      return (
        (state.category === "All worlds" || item.category === state.category) &&
        matchesWorld(item, state.query)
      );
    }

    function label(item) {
      return item.title || item.id;
    }

    function scope(item) {
      const units = Number(item.units || item.unit_count || 0);
      const tokens = Number(item.tokens || item.token_estimate || 0);
      if (tokens >= 1000000)
        return `≈ ${(tokens / 1000000).toFixed(1)}M tokens`;
      if (tokens >= 1000) return `≈ ${Math.round(tokens / 1000)}k tokens`;
      if (units) return `${units.toLocaleString()} passages`;
      if (Array.isArray(item.sections) && item.sections.length) {
        return `${item.sections.length} sections`;
      }
      return "Full work";
    }

    function selectedCard(item, side) {
      const card = make("button", "world-picker__selected");
      card.type = "button";
      card.setAttribute(
        "aria-label",
        item
          ? `Change world ${side + 1}, currently ${label(item)}`
          : `Choose world ${side + 1}`,
      );
      if (!item) {
        card.append(make("div", "world-picker__empty", "Choose a world"));
        return card;
      }
      const index = make("span", "world-picker__number", `0${side + 1}`);
      const details = make("div", "world-picker__selected-details");
      details.append(
        make("strong", "world-picker__selected-title", label(item)),
        make(
          "span",
          "world-picker__selected-author",
          item.author || "Unknown author",
        ),
      );
      const metadata = make("div", "world-picker__metadata");
      metadata.append(
        make("span", "world-picker__category", item.category || "World"),
        make("span", "world-picker__scope", scope(item)),
      );
      details.append(metadata);
      card.append(
        index,
        details,
        make("span", "world-picker__change", "Change"),
      );
      return card;
    }

    function renderResults(list, side) {
      list.replaceChildren();
      const eligible = source.filter((item) => searchMatches(item));
      if (!eligible.length) {
        const empty = make("div", "world-picker__no-results");
        empty.append(
          make("strong", "", "No world found"),
          make("span", "", "Try an author, a title, or a theme."),
        );
        list.append(empty);
        return;
      }
      eligible.forEach((item) => {
        const option = make("button", "world-picker__result");
        option.type = "button";
        option.dataset.worldId = item.id;
        const swap = state.values[1 - side] === item.id;
        option.setAttribute(
          "aria-pressed",
          String(item.id === state.values[side]),
        );
        option.setAttribute(
          "aria-label",
          `${label(item)} by ${item.author || "unknown author"}`,
        );
        const title = make("span", "world-picker__result-title", label(item));
        const author = make(
          "span",
          "world-picker__result-author",
          item.author || "",
        );
        const meta = make(
          "span",
          "world-picker__result-meta",
          `${item.category || "World"} · ${scope(item)}`,
        );
        const about = item.about
          ? make(
              "span",
              "world-picker__result-about",
              String(item.about).trim(),
            )
          : null;
        if (swap) meta.textContent += " · Swap worlds";
        if (state.values[side] === item.id) meta.textContent += " · Selected";
        option.append(title, author, meta);
        if (about) option.append(about);
        option.onclick = () => {
          if (swap) state.values[1 - side] = state.values[side];
          state.values[side] = item.id;
          state.side = null;
          state.query = "";
          render();
          notify();
        };
        list.append(option);
      });
    }

    function slot(side) {
      const item = selected(side);
      const panel = make("section", "world-picker__slot");
      panel.dataset.side = String(side);
      panel.setAttribute("aria-label", `World ${side + 1}`);
      const header = make("div", "world-picker__slot-head");
      header.append(
        make("span", "world-picker__slot-label", `World ${side + 1}`),
      );
      const card = selectedCard(item, side);
      panel.append(header, card);
      card.setAttribute("aria-expanded", String(state.side === side));
      card.onclick = () => {
        if (state.side !== side) return openSide(side);
        state.side = null;
        render();
      };
      if (state.side !== side) return panel;

      const results = make("div", "world-picker__results");
      const toolbar = make("div", "world-picker__toolbar");
      const search = make("input", "world-picker__search");
      search.type = "search";
      search.placeholder = "Search author, title, theme…";
      search.value = state.query;
      search.setAttribute("aria-label", `Search world ${side + 1}`);
      search.onkeydown = (event) => {
        if (event.isComposing || event.keyCode === 229) return;
        if (event.key === "Enter") {
          event.preventDefault();
          event.stopPropagation();
          if (clean(search.value)) {
            results.querySelector(".world-picker__result")?.click();
          }
        } else if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          state.query = "";
          state.side = null;
          render();
        }
      };
      search.oninput = () => {
        state.query = search.value;
        search.setCustomValidity(
          state.query.trim()
            ? "Choose a world from the results or clear your search."
            : "",
        );
        renderResults(results, side);
        results.scrollTop = 0;
      };
      const clear = make("button", "world-picker__clear", "Clear");
      clear.type = "button";
      clear.onclick = () => {
        search.value = "";
        search.oninput();
        search.focus();
      };
      toolbar.append(search, clear);
      const filter = make("div", "world-picker__filters");
      categories.forEach((category) => {
        const button = make("button", "world-picker__filter", category);
        button.type = "button";
        button.classList.toggle("is-active", state.category === category);
        button.onclick = () => {
          state.category = category;
          render();
        };
        filter.append(button);
      });
      search.oninput();
      panel.append(toolbar, filter, results);
      return panel;
    }

    function openSide(side) {
      state.side = side;
      state.query = "";
      state.category = "All worlds";
      render();
      container
        .querySelector(
          `.world-picker__slot[data-side="${side}"] .world-picker__search`,
        )
        ?.focus();
    }

    function shuffle() {
      if (source.length < 2) return;
      let first = source[Math.floor(Math.random() * source.length)];
      let second = source[Math.floor(Math.random() * source.length)];
      while (second.id === first.id)
        second = source[Math.floor(Math.random() * source.length)];
      state.values = [first.id, second.id];
      state.side = null;
      render();
      notify();
    }

    function render() {
      container.replaceChildren();
      const heading = make("div", "world-picker__heading");
      heading.append(make("div", "world-picker__title", "Choose two worlds."));
      const controls = make("div", "world-picker__controls");
      const count = make(
        "span",
        "world-picker__count",
        `${source.length} worlds in the library`,
      );
      const random = make(
        "button",
        "world-picker__shuffle",
        "Surprise me with a pair ↗",
      );
      random.type = "button";
      random.onclick = shuffle;
      controls.append(count, random);
      const slots = make("div", "world-picker__slots");
      slots.append(
        slot(0),
        make("div", "world-picker__collision", "×"),
        slot(1),
      );
      container.append(heading, controls, slots);
    }

    render();
    notify();
    return {
      show(picks) {
        if (!picks.length) return openSide(0);
        const [first, second] = picks;
        state.values = [
          first,
          second || state.values.find((id) => id !== first),
        ];
        if (second) {
          state.side = null;
          render();
        } else {
          openSide(1);
        }
        notify();
      },
      value: () => [...state.values],
      render,
      catalog: source,
    };
  }

  window.createWorldPicker = createWorldPicker;
})();
