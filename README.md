# Lantern
**Ideas you didn't know to look for.**

*For people who make things (writers, designers, filmmakers, musicians, strategists) who want pairings from works they have not read.* Everyone has the same AI, so ideas come out the same: that is our argument, not a measurement.

Lantern is a discovery worktable. Each card is an insight found across massive amounts of information: a pairing across whole bodies of work, with exact quotes checked by code, where it breaks, and the question it opens. You put your own notes, draft or manuscript beside two whole worlds, two complete works from distant fields, and Lantern returns insights. Each card pairs one exact quote from each of the three, checked by code against the source, then says where the pairing breaks and the question it opens. Eight operations (contrast, invert, estrange, and five more) re-read the same three sources to open a different question. On the saved example, Contrast and Invert each returned 3 verified cards; Estrange returned 4 and code dropped 2 whose quote from your text was not exact (see "Operations on the Worktable").

![Two small planets, one of theatre masks and one of gears and coins, collide above a maker's desk in a burst of confetti](docs/lantern-creatives-share.jpg)

A chatbot answers the question you bring. Lantern is for the question you don't have yet.

**Why one request.** Nobody can say in advance which page of one work will meet which page of the other, so Lantern reads your notes and both whole works in one request, with no search step choosing passages first. That is a choice with a cost: in our tests, a reader working in small pieces did as well or better on what code could score. Every comparison, including the one the whole read lost, is under "What we measured, including what went against us" below.

Size is counted in tokens, which are smaller than words: the saved Worktable example is 2,169,598 tokens, which is 1,369,348 words by a count of the texts.

![The worktable: your notes, two whole worlds and a lantern that shows where they collide](docs/lantern-creatives-how.jpg)

Researchers: the same worktable with your lab's whole body of work as World 1 and another field's as World 2 is on the landing page for researchers, with its own results: https://lantern-showcase-production.up.railway.app/researchers/

## Why cross two worlds?

*Our argument, not a measurement.*

Our premise: ideas often come from montage, two unrelated things side by side with a third meaning appearing that neither holds alone. Two familiar illustrations are the film editor, for whom the same face reads as grief or as hunger depending on the shot next to it, and the story that Darwin reached natural selection after reading Malthus on population. They illustrate the premise. They are not evidence that Lantern gives this benefit.

Your edge is the pairings only you would make. But you can only pair what you have read and still remember. Lantern is built to put passages from works you have not read in front of you: it reads whole works side by side and brings you the pairing, where it breaks, and the question that follows. We have not measured whether that helps your work.

Lantern is the worktable. Every card has three parts: the connection, where it breaks, and the question that follows. It does not give you the idea. The thinking is yours.

**Who it is for (our hypothesis; there is no reader study yet).** People who make things: writers, designers, filmmakers, musicians, strategists, anyone who publishes, who want pairings from works they have not read. Lantern is a worktable, not a ghostwriter. The AI is a sparring partner that brings the pairing, and you are the author.

**Why whole works.** Lantern sends complete works together to Savant, SubQ's long-context model, about 1 to 3.5 million tokens per request, with nothing chosen in advance. That is a design choice, not a measured need. For 56 of 79 connections the partner passage is outside the top 10 of both a keyword search (BM25) and one small embedding model (bge-small-en-v1.5), which says those two methods would not have paired them, not that retrieval cannot discover.

**What a chat window would not give you.** Code checks every quote against the source text and drops what fails: 54 of 74 passed in the last run. Each card shows how a keyword search (BM25) and one small embedding model ranked its two passages. And you browse a map of connections. You do not have to think of a question first.

Landing page: https://lantern-showcase-production.up.railway.app/
Live app: https://lantern-production-61d8abac.up.railway.app/

## Worktable: your object, World 1, World 2

The Worktable reads three parts together in one request: your object (your own notes, draft or manuscript), World 1 and World 2 (two complete, distant works). Each card is a three-way pairing with one exact quote from each of the three, checked by code. Then it shows where the pairing breaks, the question it leaves you, and three moves to push it further. The AI is a sparring partner. You stay the author.

Why one request: a three-way pairing needs your text and both works in view together. What a retrieval step would lose or keep is tested under "What we measured" below.

**Example, card one.** A public example: 25,032 words of Leonardo da Vinci's notebooks stand in for a maker's own material, read with the complete works of Shakespeare and The Wealth of Nations: 2,169,598 prompt tokens in one request, 141.7 seconds, 3 cards, all quotes verified.

- Your object (Leonardo): "like the sound of bells in whose jangle you may find any name or word you choose to imagine"
- World 1 (Hamlet, 19.0% into the complete works): "Our thoughts are ours, their ends none of our own."
- World 2 (Adam Smith, 45.3% into the book): "led by an invisible hand to promote an end which was no part of his intention"
- Where it breaks (Hamlet): "there is nothing either good or bad but thinking makes it so"
- Question: When your stains resolve into landscapes, who is doing the resolving: the wall, the eye, or the economy you hope is hidden there?

**How to run it.** Hosted demo (shows a saved example; live reads need your own key locally): https://lantern-production-61d8abac.up.railway.app/worktable . Locally, set `SUBQ_API_KEY` (see "Run it" below), run `make fetch` and `make run`, then open `/worktable`. Paste your text (200 to 1,500,000 characters), pick two complete works far from each other (or press "Surprise me"), and Lantern reads all three together. Code drops any card whose quote fails the check; the page shows how many were dropped, how many tokens were read, and how deep into each source every quote sits. Your text is sent to the SubQ model API with your key for that one request, and the server stores nothing. The saved example is `web/data/worktable-example.json`; rebuild it with `scripts/make_worktable_example.py`.

**Bring your own two worlds (command line).** `lantern worktable --object FILE --world1 DIR --world2 DIR` reads your object (a question or draft, 200 to 1,500,000 characters) and two folders of `.txt` or `.md` files, taken in sorted order and cut into paragraphs. Each passage is cited as `world1/<file>:<paragraph>`, so cards name the file they quote. It prints a token estimate first (`--dry-run` stops there and sends nothing), then sends one request through the same client and the same exact-quote check as above, and prints the cards that passed (`--json` for the full result). It needs your own `SUBQ_API_KEY`, and the two folders together must fit the 4M-token context. It is covered by an offline test with a stubbed client. It has not been run on a real lab's material.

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

## What you see

The first screen is a map of ideas. Each work is a dot on a ring. Each line is one connection found by reading two or more whole works together in one request. A brighter line means the pairing sits further out of reach of search. Below the map is the shelf: 34 saved discoveries. The search-reach figures further down use a larger measured set of 79 connections, not the 34 on the shelf. Pick a line or a card.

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

## What we measured, including what went against us

Every comparison we ran is here, the loss first.

### Project histories: the whole read lost to a small-context rival

Frozen before any answer: six decision points from the public histories of this team's three public repositories (two each), each cut at the parent of the commit that made the decision, with the open problem and four constraints scattered through the history, quoted from the files at that point. The same two whole works for every case. Three arms, two repeats each, same model and same quote check: the whole read (about 2.2M tokens), a hierarchical rival (64K per call, 48K blocks with 1K overlap, an index of every block, a planner with eight queries, BM25 over the originals, up to eight reading calls) and a 128K control that is handed the constraints.

| Arm | Valid cards (of 24) | Constraints respected (of 48) | Mean prompt tokens per run | Run failures |
|---|---|---|---|---|
| Whole read | 16 | 17 | 2,223,894 | 0 |
| Hierarchical rival | 22 | 29 | 443,863 | 0 |
| 128K control | 23 | 32 | 114,136 | 0 |

**The whole read was ahead in none of six cases.** Limits: six cases from three histories are not six independent samples; the constraint check is lexical; embeddings were skipped (BM25 only) because no embedding model is installed here; the control saw the constraints; no human ratings were collected (a blinded rating sheet exists for the authors, unfilled); and no author has accepted a change from a card. The whole read also lost cards by citing passage ids without their prefix in 3 of 12 runs, which is part of the result. Everything, including the three arms' prompts, manifests and raw replies: `results/ten/` and `results/project-worktable.md`. Check without an API key: `python scripts/project_worktable.py verify` and `python scripts/project_summary.py`.

### Earlier comparisons: mostly ties

We compared the whole read with three other ways of giving Savant the same works. Same model, same prompt, same 18 pairs of classic works, same quote check. A rater from a different model family scored the connections without knowing which way produced them. Details: `results/fair-comparison.md`.

- Without the texts, from titles only, 3 of 35 connections had every quote verified. With the whole works it was 49 of 65.
- A 128K slice chosen without any question matched the whole read on blind-rated quality. Counted over all 18 attempted pairs, the lexical slice verified 2.83 connections per pair and the embedding slice 2.44, against 2.72 for the whole read: one slice above, one below. So the whole read is not better on rated quality.
- What differs is where they go. 32 of 44 whole-read connections join passages that both never reached the slice. The whole read reaches other places, in one request, with no retrieval step before the read and nothing chosen in advance.
- On 71 recent papers the whole read (907,718 tokens) returned 6 verified cross-field connections in 3 runs. Abstracts only returned 12 and slices returned 13, with similar ratings. There the whole read had no advantage.

#### Blind comparison

| Arm | pairs with a result | returned | verified | verified per pair with a result | verified per attempted pair (of 18) | item pass rate | real idea (mean) | surprise (mean) | support (mean) |
|---|---|---|---|---|---|---|---|---|---|
| Whole read | 18 of 18 | 65 | 49 | 2.72 | 2.72 | 75% | 2.76 | 2.98 | 2.67 |
| 128K slice, lexical | 16 of 18 | 63 | 51 | 3.19 | 2.83 | 81% | 2.78 | 3.16 | 2.71 |
| 128K slice, embedding | 13 of 18 | 54 | 44 | 3.38 | 2.44 | 82% | 2.73 | 2.91 | 2.82 |
| Titles only | 16 of 18 | 35 | 3 | 0.19 | 0.17 | 9% | 2.33 | 2.00 | 2.00 |

Scores run from 1 to 5. The same rater scored identical items 0.3 to 0.4 points apart, so gaps of 0.1 to 0.2 are noise. One run per pair, one rater.

#### New research shelf: 71 recent papers

We also tried Lantern on 71 recent papers from 12 fields, all CC BY 4.0 (907,718 tokens). On this first shelf, reading only the abstracts found more verified connections than reading everything, with similar ratings. We make no claim that it helps researchers.

| Arm | tokens per run | verified, 3 runs | real idea | non-obvious | support |
|---|---|---|---|---|---|
| Whole read | 907,718 | 6 | 2.00 | 3.00 | 1.83 |
| Abstracts only | 21,523 | 12 | 2.42 | 2.42 | 2.75 |
| 128K slices | 100,110 | 13 | 2.31 | 2.31 | 2.46 |
| Titles only | 4,331 | 0 | n/a | n/a | n/a |

Method and limits: `results/fresh-papers.md`. A second round, which tested connections drawn from the paper bodies, was inconclusive: one whole read gave 2 verified body connections, abstracts gave 0, and the other arms did not finish.

### On the Worktable example

**Control.** The same object with only the first 60,000 tokens of each world (151,594 tokens) also returned 3 verified cards. So a short read still makes cards, but only from the opening pages it was given. The whole read drew on passages 19.0%, 45.3%, 46.1% and 60.1% of the way into the works (Hamlet, the invisible hand, King Lear, A Midsummer Night's Dream), which the short read never saw. This is not "better": the whole shelf is in play, not the first pages. One example, one run each.

**Whole read against a short retrieval baseline, same task.** We ran the same object, works, prompt and quote check through a retrieval arm of about 109K to 112K tokens: BM25 ranked paragraphs from each work using your text as the query, the model returned cards, then named what to look for next, we retrieved again and it returned final cards. Two runs each. The whole read returned 3 and 4 verified cards; the retrieval arm returned 4 and 4 in its first round and 2 and 4 in its final round, none dropped. The two arms used different passages (none shared), and most of the passages the whole read used were never in the retrieval context. So this experiment does not show that the whole read is needed to get verified cards, and there are no quality ratings, so it does not say whose cards are better. One example, BM25 only. Details: `results/worktable-arms.md`.

### Search reach and limits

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
