# Lantern
**Ideas you didn't know to look for.**

*For people who make things (writers, designers, filmmakers, musicians, strategists) who want pairings from works they have not read.* Everyone has the same AI, so ideas come out the same. Insight comes from collisions between distant bodies of work, and nobody can say in advance which page will meet which.

Lantern is a discovery worktable. Each card is an insight found across massive amounts of information: a pairing across whole bodies of work, with exact quotes checked by code, where it breaks, and the question it opens. You put your own notes, draft or manuscript beside two whole worlds, two complete works from distant fields, and Lantern returns insights. Each card pairs one exact quote from each of the three, checked by code against the source, then says where the pairing breaks and the question it opens. Eight operations (contrast, invert, estrange, and five more) re-read the same three sources to open a different question.

![Two small planets, one of theatre masks and one of gears and coins, collide above a maker's desk in a burst of confetti](docs/lantern-creatives-share.jpg)

A chatbot answers the question you bring. Lantern is for the question you don't have yet.

**Why one request.** Nobody can say in advance which page of one work will meet which page of the other, so Lantern reads your notes and both whole works in one request, with no search step choosing passages first.

Size is counted in tokens, which are smaller than words: the saved Worktable example is 2,169,598 tokens, which is 1,369,348 words by a count of the texts.

![The worktable: your notes, two whole worlds and a lantern that shows where they collide](docs/lantern-creatives-how.jpg)

Researchers: the same worktable with your lab's whole body of work as World 1 and another field's as World 2 is on the landing page for researchers: https://lantern-showcase-production.up.railway.app/researchers/

Landing page: https://lantern-showcase-production.up.railway.app/
Live app: https://lantern-production-61d8abac.up.railway.app/

## Who it is for

People who make things: writers, designers, filmmakers, musicians, strategists, anyone who publishes. Your edge is the pairings only you would make, and you can only pair what you have read and still remember. Lantern puts passages from works you have not read in front of you: it reads whole works side by side and brings you the pairing, where it breaks, and the question that follows. It is a worktable, not a ghostwriter. The AI is a sparring partner, and you are the author.

The idea is montage: two unrelated things side by side, with a third meaning appearing that neither holds alone, as when the same face reads as grief or as hunger depending on the shot next to it.

## Worked example: your object, World 1, World 2

The Worktable reads three parts together in one request: your object (your own notes, draft or manuscript), World 1 and World 2 (two complete, distant works). Each card is a three-way pairing with one exact quote from each of the three, checked by code. Then it shows where the pairing breaks, the question it leaves you, and three moves to push it further.

**Example, card one.** A public example: 25,032 words of Leonardo da Vinci's notebooks stand in for a maker's own material, read with the complete works of Shakespeare and The Wealth of Nations: 2,169,598 prompt tokens in one request, 141.7 seconds, 3 cards, all quotes verified.

- Your object (Leonardo): "like the sound of bells in whose jangle you may find any name or word you choose to imagine"
- World 1 (Hamlet, 19.0% into the complete works): "Our thoughts are ours, their ends none of our own."
- World 2 (Adam Smith, 45.3% into the book): "led by an invisible hand to promote an end which was no part of his intention"
- Where it breaks (Hamlet): "there is nothing either good or bad but thinking makes it so"
- Question: When your stains resolve into landscapes, who is doing the resolving: the wall, the eye, or the economy you hope is hidden there?

**Try it.** Hosted demo (shows a saved example; live reads need your own key locally): https://lantern-production-61d8abac.up.railway.app/worktable . Locally, set `SUBQ_API_KEY` (see "Quick start" below), run `make fetch` and `make run`, then open `/worktable`. Paste your text (200 to 1,500,000 characters), pick two complete works far from each other (or press "Surprise me"), and Lantern reads all three together. Code drops any card whose quote fails the check; the page shows how many were dropped, how many tokens were read, and how deep into each source every quote sits. Your text is sent to the SubQ model API with your key for that one request, and the server stores nothing. The saved example is `web/data/worktable-example.json`; rebuild it with `scripts/make_worktable_example.py`.

## What you see

The first screen is a map of ideas. Each work is a dot on a ring. Each line is one connection found by reading two or more whole works together in one request. A brighter line means the pairing ranks further down a keyword search. Below the map is the shelf: 34 saved discoveries. Pick a line or a card.

![The map of ideas](docs/map.png)

A card shows the two fields, the two works with their authors, the exact lines, where the connection breaks, a follow-up question, how many tokens Savant read, and a search-rank line (BM25 and one small embedding model). This card pairs Shakespeare's Timon of Athens with Adam Smith. Savant read 2,138,987 tokens in that request and nobody gave it a topic. Keyword search (BM25) would rank this pairing #306 of 2,377 passages.

![An open card](docs/card.png)

### One complete connection

**Timon of Athens and The Wealth of Nations** (drama and economics). Read together in one request, 2,138,987 tokens, no topic given.

- Question: Why does Timon's gold both make and unmake men?
- Idea: Timon digs gold and lists its power to invert values; Smith separates "value in use" from "value in exchange" with water and diamonds. Both show worth is relational, not lodged in the object.
- Quote 1, Shakespeare, The Life Of Timon Of Athens, paragraph 33710: "Gold? Yellow, glittering, precious gold?"
- Quote 2, Adam Smith, The Wealth of Nations, paragraph 66: "A diamond, on the contrary, has scarce any value in use"
- Where it breaks (quote 3, Adam Smith, The Wealth of Nations, paragraph 835): "It is a very valuable part of the capital of the country, which produces nothing to the country." Smith then calls circulating gold "dead stock" that produces nothing; Timon's gold can destroy only when others use it, so its power is social, not mineral.
- Question that follows: What turns dead stock into active stock: Timon's gift or the receiver's trade?

## How this uses Savant

One request holds two or more complete works. That is about 1 to 3.5 million tokens. The largest was 3,548,431 tokens: Darwin's ten books, the King James Bible and the Federalist Papers, in 202 seconds, with 5 connections, all quotes verified.

Savant gets the works whole. Nothing is summarized first and nothing is chosen in advance.

The request asks for connections with exact quotes, and for a passage that challenges each connection.

Code checks every quote against the source. In the Dec 13 mining (20 requests, 32,865,077 tokens read) 74 connections came back and 54 passed the check. A quote passes only if it is an exact piece of the cited passage and the passages come from the works that were requested.

Each card also shows how a keyword search (BM25) and one small embedding model (bge-small-en-v1.5) ranked its two passages. For 56 of 79 measured connections the partner passage is outside the top 10 of both.

Snap picks the follow-up questions.

The per-request numbers are in `results/mining-totals.json`. Full results and run logs: `results/`.

### How the counts fit together

- 74 connections were returned and 54 verified in the Dec 13 mining.
- 79 connections were measured for search rank. That set draws on verified connections from the Dec 13 mining, earlier whole reads and the published items, counted once each.
- 34 are shown on the shelf, chosen by a written rule (`src/lantern/shelf.py`, `web/data/shelf-hidden.json`).

## Quick start

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/leoprodz/lantern-app
cd lantern-app
uv sync --frozen
make check
make run
```

`make check` runs the tests with no API key and no downloads. `make run` serves http://127.0.0.1:8766 . The first screen (the map and the saved discoveries) works with no API key.

Live reads need a key and the texts:

```sh
export SUBQ_API_KEY=...        # or put SUBQ_API_KEY=... in a file named .env in this folder
make fetch                     # downloads works from Project Gutenberg into library/
make run
```

The key is read only from the environment or from `.env`, on the server. It is never sent to the browser. Set `LANTERN_LIVE_READS=0` to pause live reads; visitors then see saved reads.

`make fetch` rebuilds a work only if its text matches the digest in `library/index.tsv`. It rebuilds 18 of the 100 works (including the Bible, the Federalist Papers, Holmes and Darwin). Live reads work on the works that were rebuilt. The saved shelf does not need any text.

## Operations on the Worktable

A card is a three-way pairing: one exact quote from your object and one from each of two whole works, where it breaks, and a question. Operations make the questions come more easily. Pick one of eight ways of reading the same three sources and Lantern re-reads them in one request, returning new cards (same shape, same exact-quote check) whose question follows from the operation. You can pick an operation before the first read or after the cards come back. Each card carries an `operation` field.

| Operation | What it does |
|---|---|
| Bring together | Pair two things from contexts that never meet. |
| Contrast | Show where the sources contradict or resist each other. |
| Contaminate | Let the logic, rhythm or vocabulary of one source take over the other. |
| Displace | Take a passage out of the setting that gives it its meaning and put it in the other world. |
| Invert | Reverse the roles, the cause and effect, or the value judgment. |
| Exaggerate | Push one feature of the pairing until it breaks, and say where. |
| Subtract | Remove the element everything seems to depend on and see what remains. |
| Estrange | Describe the familiar passage as if seen for the first time by someone from the other world. |

You stay the author. The prompt keeps the rule that the model never writes your piece, and code drops any card whose quote is not an exact span of your text or of the works.

```
lantern worktable --list-operations
lantern worktable --object draft.txt --world1 ./a --world2 ./b --operation contrast
```

In the hosted app (saved-reads mode, `LANTERN_LIVE_READS=0`) the chips show saved reads of the example for Contrast, Invert and Estrange, and a plain "saved example only" message for the other five. With live reads on, choosing a chip runs a new read of the same three sources.

## Bring your own two worlds (command line)

`lantern worktable --object FILE --world1 DIR --world2 DIR` reads your object (a question or draft, 200 to 1,500,000 characters) and two folders of `.txt` or `.md` files, taken in sorted order and cut into paragraphs. Each passage is cited as `world1/<file>:<paragraph>`, so cards name the file they quote. It prints a token estimate first (`--dry-run` stops there and sends nothing), then sends one request through the same client and the same exact-quote check as above, and prints the cards that passed (`--json` for the full result). It needs your own `SUBQ_API_KEY`, and the two folders together must fit the 4M-token context. It is covered by an offline test with a stubbed client.

## Reproduction

```sh
make check                                   # offline tests, no key
make reach                                   # re-measure the search ranks (needs the texts, numpy, sentence-transformers)
python scripts/project_worktable.py verify   # re-check a saved results table, no key
python scripts/project_summary.py
```

`make reach` measures the discoveries kept in `web/data`. The rank method is `scripts/reach_rank.py`: BM25 and the open-source bge-small-en-v1.5, best rank over both directions and both query forms (the quote, and the whole passage that holds it). Results: `results/reach.json`, `results/reach-summary.md`, `results/reach-headline.json`.

Full results and run logs: `results/`.

## Corpus and credits

What is included: the code, the catalogue of the 100 works (`library/index.tsv`: titles, authors, Project Gutenberg ebook numbers, sizes, digests), the saved discoveries (`web/data`), and the results files (`results/`). What is not included: the text of the works. They are public-domain editions from Project Gutenberg, and the repository does not redistribute them. Public-domain status here is for the United States and can differ in other countries. See `CORPUS_RIGHTS.md` and `docs/methods.md` for editions and translators. The 100 works sit in `library/index.tsv`; the Gutenberg ebook numbers are in its `sources` column.

Other credits:

- Savant (subq-savant-1.4) and Snap are models from SubQ, used through their API with your own key. No SubQ code or weights are included.
- Embedding model for the rank check: BAAI/bge-small-en-v1.5, MIT license.
- Python packages are listed in `uv.lock`. See `NOTICE`.

## License

MIT, copyright Lantern contributors. See `LICENSE`. The texts keep their own status.
