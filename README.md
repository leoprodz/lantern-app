# Lantern
**Ideas you didn't know to look for.**
Lantern reads whole works from different fields in a single pass, millions of words at once, and brings back the places where they unexpectedly meet. Every line is quoted exactly, so you can check it, argue with it and follow it.
A chatbot answers the question you bring. Lantern is for the question you don't have yet.

**Who it is for.** Curious readers who think across fields and want to be surprised by what two books have to say to each other.

**Why it needs the whole text in one request.** Retrieval starts from a query, and here there is none. Nobody knows in advance which page of Shakespeare answers which page of Adam Smith, so there is nothing to search for. Lantern sends complete works together to Savant, SubQ's long-context model, about 1 to 3.5 million tokens per request. When we checked, for 56 of 79 connections neither keyword search nor meaning search ranks the partner passage in its top 10.

**What a chat window would not give you.** Code checks every quote against the source text and drops what fails: 54 of 74 passed in the last run. Each card shows how far search was from pairing its two passages. And you browse a map of connections. You do not have to think of a question first.

Landing page: https://lantern-showcase-production.up.railway.app/
Live app: https://lantern-production-61d8abac.up.railway.app/

## What you see

The first screen is a map of ideas. Each work is a dot on a ring. Each line is one connection found by reading two whole works together in one request. A brighter line means the pairing sits further out of reach of search. Below the map is the shelf: 34 saved discoveries. Pick a line or a card.

![The map of ideas](docs/map.png)

A card shows the two fields, the two works with their authors, the exact lines, where the connection breaks, a follow-up question, how many tokens Savant read, and a search-rank line. This card pairs Shakespeare's Timon of Athens with Adam Smith. Savant read 2,138,987 tokens in that request and nobody gave it a topic. Keyword search would rank this pairing #306 of 2,377 passages.

![An open card](docs/card.png)

## How this uses Savant

One request holds two or more complete works. That is about 1 to 3.5 million tokens. The largest was 3,548,431 tokens: Darwin's ten books, the King James Bible and the Federalist Papers, in 202 seconds, with 5 connections, all quotes verified.

Nothing is retrieved or summarized first, because there is no query. Savant gets the works whole.

The request asks for connections with exact quotes, and for a passage that challenges each connection.

Code checks every quote against the source. In the Dec 13 mining (20 requests, 32,865,077 tokens read) 74 connections came back and 54 passed the check. The rest were dropped. A quote passes only if it is an exact piece of the cited passage and the passages come from the works that were requested.

Snap picks the follow-up questions.

The per-request numbers are in `results/mining-totals.json`.

## Results and limits

Could you have found these by searching? We took each connection and searched the other work with one of its passages, by keywords and by meaning, and looked for its partner. We measured 79 connections from whole-work reads. For 56 of 79 the partner is outside the top 10 for both kinds of search. The median best rank is 120 for keyword search and 85 for meaning search. The two passages a connection joins sit a median of 890,146 tokens apart in the request.

How the check works: keyword search is BM25. Meaning search uses the open-source bge-small-en-v1.5 embedding model. We take the best rank over both directions and both query forms (the quote, and the whole passage that holds it). That is deliberately generous to search. The code is `scripts/reach_rank.py`. The numbers are in `results/reach.json` (one record per connection), `results/reach-summary.md` and `results/reach-headline.json`.

What this does not show:

- The search ranks say you would not have paired these passages by searching. They do not say a retrieval pipeline cannot make discoveries.
- We built one that needs no question (it picks passages by shared vocabulary) and it also found connections. One non-blind rater scored them about the same.
- It found different ones: 20 of the 24 passages cited by two whole reads never reached its input (`results/dec13-comparison-metrics.json`).
- 23 of the 79 connections do have a partner in some top 10, and the most famous lines are easy for search.
- There is no reader study yet. Who this is for is our hypothesis.
- In the same comparison the whole reads did not return more verified connections than the short-context arms did.
- The rank check uses one small embedding model, English translations, and the paragraph or verse units of this repository. Other models or units would change the ranks.
- Quotes are exact, but "exact" proves location, not that the idea is right. One person rated the connections.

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
