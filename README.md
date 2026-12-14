# Lantern
**Ideas you didn't know to look for.**

Lantern reads whole works from different fields in a single pass, millions of words at once, and brings back the places where they unexpectedly meet. Every line is quoted exactly, so you can check it, argue with it and follow it.

![A worktable with a notebook and two distant books joined by a thread of light](docs/hero-lantern-creatives.jpg)

A chatbot answers the question you bring. Lantern is for the question you don't have yet.

## Why cross two worlds?

You make things with the same tools as everyone else, and those tools are built to return the most probable answer. Ask a chatbot and you get the one it gives everybody. So the work drifts toward the same middle and starts to look like everyone's. What you need is material for an idea nobody else would have.

Ideas do not come from nowhere. They come from montage: put two unrelated things side by side and a third meaning appears that neither holds alone. Film editors know it: the same face reads as grief or as hunger depending on the shot next to it. Darwin found the mechanism of natural selection after reading an economist, Malthus, on population.

Your edge is the pairings only you would make. But you can only pair what you have read and still remember. That is the limit Lantern removes: it reads whole works side by side and brings you the pairing, where it breaks, and the question that follows.

Lantern is the worktable. Every card has three parts: the connection, where it breaks, and the question that follows. It does not give you the idea. The thinking is yours.

**Who it is for.** People who make things: writers, designers, filmmakers, musicians, strategists, anyone who publishes. You need ideas that are your own when everyone has the same AI. Lantern is a worktable, not a ghostwriter. The AI is a sparring partner that brings the pairing, and you are the author.

**What reading everything at once gives, measured.** Lantern sends complete works together to Savant, SubQ's long-context model, about 1 to 3.5 million tokens per request, with nothing chosen in advance. For the Worktable the reason is stricter: your text and both works must be in view at the same moment, and nobody knows in advance which page of each will meet, so nothing can be cut beforehand. We measured what that buys, including two results that did not favor the whole read. See "What reading everything at once gives you, measured" below. On the search side: for 56 of 79 connections the partner passage is outside the top 10 of both a keyword search (BM25) and one small embedding model (bge-small-en-v1.5).

**What a chat window would not give you.** Code checks every quote against the source text and drops what fails: 54 of 74 passed in the last run. Each card shows how a keyword search (BM25) and one small embedding model ranked its two passages. And you browse a map of connections. You do not have to think of a question first.

Landing page: https://lantern-showcase-production.up.railway.app/
For researchers (experiment): https://lantern-showcase-production.up.railway.app/researchers/
Live app: https://lantern-production-61d8abac.up.railway.app/

## Worktable: your object, World 1, World 2

The Worktable reads three parts together in one request: your object (your own notes, draft or manuscript), World 1 and World 2 (two complete, distant works). Each card is a three-way pairing with one exact quote from each of the three, checked by code. Then it shows where the pairing breaks, the question it leaves you, and three moves to push it further. The AI is a sparring partner. You stay the author.

Why this needs a very long context: a three-way pairing needs your text and both works in view at the same moment. Nobody knows in advance which page of each will meet, so nothing can be cut beforehand without deciding the answer.

**Example, card one.** 25,032 words of Leonardo da Vinci's notebooks as your object, read with the complete works of Shakespeare and The Wealth of Nations: 2,169,598 prompt tokens in one request, 141.7 seconds, 3 cards, all quotes verified.

- Your object (Leonardo): "like the sound of bells in whose jangle you may find any name or word you choose to imagine"
- World 1 (Hamlet, 19.0% into the complete works): "Our thoughts are ours, their ends none of our own."
- World 2 (Adam Smith, 45.3% into the book): "led by an invisible hand to promote an end which was no part of his intention"
- Where it breaks (Hamlet): "there is nothing either good or bad but thinking makes it so"
- Question: When your stains resolve into landscapes, who is doing the resolving: the wall, the eye, or the economy you hope is hidden there?

**Control.** The same object with only the first 60,000 tokens of each world (151,594 tokens) also returned 3 verified cards. So a short read still makes cards, but only from the opening pages it was given. The whole read drew on passages 19.0%, 45.3%, 46.1% and 60.1% of the way into the works (Hamlet, the invisible hand, King Lear, A Midsummer Night's Dream), which the short read never saw. This is not "better": the whole shelf is in play, not the first pages. One example, one run each.

**How to run it.** Hosted demo (shows a saved example; live reads need your own key locally): https://lantern-production-61d8abac.up.railway.app/worktable . Locally, set `SUBQ_API_KEY` (see "Run it" below), run `make fetch` and `make run`, then open `/worktable`. Paste your text (200 to 1,500,000 characters), pick two complete works far from each other (or press "Surprise me"), and Lantern reads all three together. Code drops any card whose quote fails the check; the page shows how many were dropped, how many tokens were read, and how deep into each source every quote sits. Your text is sent to the SubQ model API with your key for that one request, and the server stores nothing. The saved example is `web/data/worktable-example.json`; rebuild it with `scripts/make_worktable_example.py`.

## What you see

The first screen is a map of ideas. Each work is a dot on a ring. Each line is one connection found by reading two or more whole works together in one request. A brighter line means the pairing sits further out of reach of search. Below the map is the shelf: 34 saved discoveries. Pick a line or a card.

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

Code checks every quote against the source. In the Dec 13 mining (20 requests, 32,865,077 tokens read) 74 connections came back and 54 passed the check. The rest were dropped. A quote passes only if it is an exact piece of the cited passage and the passages come from the works that were requested.

Snap picks the follow-up questions.

The per-request numbers are in `results/mining-totals.json`.

### How the counts fit together

- 74 connections were returned and 54 verified in the Dec 13 mining.
- 79 connections were measured for search reach. That set draws on verified connections from the Dec 13 mining, earlier whole reads and the published items, counted once each.
- 34 are shown on the shelf. The others are hidden by a written rule (see below).

These are different sets, not one set counted three ways.

## What reading everything at once gives you, measured

We compared the whole read with three other ways of giving Savant the same works. Same model, same prompt, same 18 pairs of classic works, same quote check. A rater from a different model family scored the connections without knowing which way produced them. Details: `results/fair-comparison.md`.

- Without the texts, from titles only, 3 of 35 connections had every quote verified. With the whole works it was 49 of 65.
- A 128K slice chosen without any question matched the whole read on blind-rated quality, and verified slightly more connections per pair. So the whole read is not better on rated quality.
- What differs is where they go. 32 of 44 whole-read connections join passages that both never reached the slice. The whole read reaches other places, in one request, with no pipeline and nothing chosen in advance.
- On 71 recent papers the whole read (907,718 tokens) returned 6 verified cross-field connections in 3 runs. Abstracts only returned 12 and slices returned 13, with similar ratings. There the whole read had no advantage.

### Blind comparison

| Arm | pairs with a result | returned | verified | verified per pair | item pass rate | real idea (mean) | surprise (mean) | support (mean) |
|---|---|---|---|---|---|---|---|---|
| Whole read | 18 of 18 | 65 | 49 | 2.72 | 75% | 2.76 | 2.98 | 2.67 |
| 128K slice, lexical | 16 of 18 | 63 | 51 | 3.19 | 81% | 2.78 | 3.16 | 2.71 |
| 128K slice, embedding | 13 of 18 | 54 | 44 | 3.38 | 82% | 2.73 | 2.91 | 2.82 |
| Titles only | 16 of 18 | 35 | 3 | 0.19 | 9% | 2.33 | 2.00 | 2.00 |

Scores run from 1 to 5. The same rater scored identical items 0.3 to 0.4 points apart, so gaps of 0.1 to 0.2 are noise. One run per pair, one rater.

### New research shelf (experiment)

We also tried Lantern on 71 recent papers from 12 fields, all CC BY 4.0 (907,718 tokens). On this first shelf, reading only the abstracts found more verified connections than reading everything, with similar ratings. This is an experiment, and we make no claim that it helps researchers.

| Arm | tokens per run | verified, 3 runs | real idea | non-obvious | support |
|---|---|---|---|---|---|
| Whole read | 907,718 | 6 | 2.00 | 3.00 | 1.83 |
| Abstracts only | 21,523 | 12 | 2.42 | 2.42 | 2.75 |
| 128K slices | 100,110 | 13 | 2.31 | 2.31 | 2.46 |
| Titles only | 4,331 | 0 | n/a | n/a | n/a |

Method and limits: `results/fresh-papers.md`. A second round, which tested connections drawn from the paper bodies, was inconclusive: one whole read gave 2 verified body connections, abstracts gave 0, and the other arms did not finish. The page for this experiment is https://lantern-showcase-production.up.railway.app/researchers/

## Results and limits

Could you have found these by searching? We took each connection and searched the other work with one of its passages, by keywords and by meaning, and looked for its partner. We measured 79 connections from whole-work reads. For 56 of 79 the partner is outside the top 10 of both a keyword search (BM25) and one small embedding model (bge-small-en-v1.5). The median best rank is 120 for keyword search and 85 for the embedding model. The two passages a connection joins sit a median of 890,146 tokens apart in the request.

How the check works: keyword search is BM25. The embedding model is the open-source bge-small-en-v1.5. We take the best rank over both directions and both query forms (the quote, and the whole passage that holds it). That is deliberately generous to search. The code is `scripts/reach_rank.py`. The numbers are in `results/reach.json` (one record per connection), `results/reach-summary.md` and `results/reach-headline.json`.

What this does not show:

- The ranks come from two specific methods, one small embedding model and a top 10 cut. They do not say search in general could not pair these passages, and they do not say a retrieval pipeline cannot make discoveries.
- A 128K slice picked with no question matched the whole read on blind-rated quality (see above), so this work does not show that the whole read is needed for quality. It shows that the whole read reaches different passages.
- 23 of the 79 connections do have a partner in some top 10, and the most famous lines are easy for search.
- There is no reader study yet. Who this is for is our hypothesis.
- On the 71 recent papers the whole read returned fewer verified connections than the short arms.
- The rank check uses English translations and the paragraph or verse units of this repository. Other models or units would change the ranks.
- Quotes are exact, but "exact" proves location, not that the idea is right. One rater scored the connections.

A targeted test on six questions (Holmes plus the Federalist, 877,969 tokens whole versus a 114,316-token keyword subset, 3 repeats) gave the whole read 3 of 3 against 0 of 3 on four of the marked facts. That test uses questions written in advance, so it is not a discovery test. See `results/targeted-test.md`.

The shelf shows 34 of the saved discoveries. The others are hidden by a written rule (see `src/lantern/shelf.py` and `web/data/shelf-hidden.json`): low rating, a note about a living faith or a dated stereotype, or a loose link.

## Run it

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

`make fetch` rebuilds a work only if its text matches the digest in `library/index.tsv`. It rebuilds 18 of the 100 works (including the Bible, the Federalist Papers, Holmes and Darwin). The other 82 were edited by hand for the original shelf, so a fresh download does not match and is refused. Live reads work on the works that were rebuilt. The saved shelf does not need any text.

`make reach` re-measures the search ranks. It needs the texts and extra packages (`numpy`, `sentence-transformers`). The full set of 79 used mining files that are not in this repository, so this command measures only the discoveries kept in `web/data`.

## Corpus and credits

What is included: the code, the catalogue of the 100 works (`library/index.tsv`: titles, authors, Project Gutenberg ebook numbers, sizes, digests), the saved discoveries (`web/data`), and the results files (`results/`). What is not included: the text of the works. They are public-domain editions from Project Gutenberg, and the repository does not redistribute them. Public-domain status here is for the United States and can differ in other countries. See `CORPUS_RIGHTS.md` and `docs/methods.md` for editions and translators. The 100 works sit in `library/index.tsv`; the Gutenberg ebook numbers are in its `sources` column.

Other credits:

- Savant (subq-savant-1.4) and Snap are models from SubQ, used through their API with your own key. No SubQ code or weights are included.
- Embedding model for the rank check: BAAI/bge-small-en-v1.5, MIT license.
- Python packages are listed in `uv.lock`. See `NOTICE`.

## License

MIT, copyright Lantern contributors. See `LICENSE`. The texts keep their own status.
