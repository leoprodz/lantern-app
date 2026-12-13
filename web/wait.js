"use strict";

window.renderReadingPreview = function (box, reading, ctx) {
  const { el, action, original, catalog, savePending, spanish } = ctx;
  const card = reading.cards?.[0];
  if (!card) return;
  const sources = reading.other ? card.sources : [card];
  const ids = [reading.world, reading.other].filter(Boolean);
  if (
    sources?.length !== ids.length ||
    !sources.every((s, i) => s?.world === ids[i] && s.unit_id && s.quote)
  )
    return;
  const panel = el("article", "", "wait-card");
  const books = ids.map((id) => catalog.get(id));
  const names = books.map((book) => book.title);
  const paired = sources.length === 2;
  const index = paired ? Math.floor(reading.started) % 2 : 0;
  const other = 1 - index;
  const quote = (i, expanded = false) => {
    const text = el("blockquote", sources[i].quote, "wait-quote");
    text.lang = books[i].language || "en";
    const { context, quote } = sources[i];
    if (expanded && context?.includes(quote)) {
      const at = context.indexOf(quote);
      text.prepend(el("span", context.slice(0, at), "wait-aside"));
      text.append(el("span", context.slice(at + quote.length), "wait-aside"));
    }
    return text;
  };
  const context = (i) => {
    const s = sources[i];
    action(
      panel,
      (s.label.startsWith(names[i]) ? s.label : names[i] + " · " + s.label) +
        " ↗",
      () => original(s.world, s.unit_id),
      "wait-context",
    );
  };
  const label = el(
    "div",
    spanish ? "Un fragmento de tu lectura" : "From your reading",
    "wait-label",
  );
  const first = quote(index);
  panel.append(label, first);
  box.append(panel);
  if (!paired) return context(index);
  const prompt = el("div", "", "wait-prompt");
  const result = el("div", "", "wait-result");
  result.setAttribute("role", "status");
  panel.append(prompt, result);
  const reveal = (guess) => {
    if (!reading.previewGuess) {
      reading.previewGuess = guess;
      savePending();
    }
    prompt.remove();
    label.textContent = names[index];
    first.replaceWith(quote(index, true));
    const chosen = guess === ids[index];
    result.textContent =
      guess === "skip"
        ? ""
        : spanish
          ? chosen
            ? "Acertaste."
            : "La frase aparece en " + names[index] + "."
          : chosen
            ? "You got it."
            : "The passage is in " + names[index] + ".";
    context(index);
    const second = quote(other, true);
    panel.append(el("div", names[other], "wait-label wait-more"), second);
    context(other);
    panel.prepend(result);
  };
  if (reading.previewGuess) return reveal(reading.previewGuess);
  label.textContent = spanish
    ? "¿En qué edición aparece esta frase?"
    : "Which book is this from?";
  for (const [i, id] of ids.entries()) {
    const choice = action(prompt, "", () => reveal(id), "wait-choice");
    choice.append(el("span", names[i]), el("small", books[i].author));
  }
  action(
    prompt,
    spanish ? "Ver los dos pasajes →" : "Show both passages →",
    () => reveal("skip"),
    "wait-reveal",
  );
};
