# Worktable arms: whole read against a 128K retrieval baseline

Question (the judge's main objection): on the actual three-way Worktable task, does the whole read show an advantage over a strong short-context retrieval-and-exploration baseline?

Short answer: not shown. The retrieval arm returned as many code-verified cards as the whole read. The two arms used different passages. There are no quality ratings, so nothing here says which cards are better.

## Design

- Same object and works as the saved example: 25,032 words of Leonardo da Vinci's notebooks (object), the complete Shakespeare (World 1) and the complete Wealth of Nations (World 2). Same prompt, same exact-quote validator (`src/lantern/worktable.py`), same model (subq-savant-1.4, reasoning effort low).
- Whole arm: run 1 is the saved example (`web/data/worktable-example.json`, 2,169,598 tokens). Run 2 was run again tonight with the same request.
- Retrieval arm, about 128K tokens, 2 runs. Round 1: the object is the query; BM25 (`scripts/reach_rank.py`, k1 1.5, b 0.75) ranks the paragraphs of each work; the best fill the budget for each world, kept in document order; the model returns cards. Exploration: the model, shown that context and its own cards, names 6 to 10 themes or terms to look for in each world. Round 2: BM25 runs once per term, the results are merged round-robin and put first, the budget is topped up with the round 1 passages, and the model returns the final cards. The embedding model was not used: `sentence-transformers` is not installed in this environment and nothing was added.
- Budget note: the character budget was calibrated from the whole run's tokens per character. The real prompts came out smaller than the 128K target (below), so this baseline is a little under 128K.
- Everything is measured by code: cards returned, cards kept by the validator (all quotes verified), the percent depth of each verified quote inside its work, and coverage (how many of the whole arm's verified passages were present anywhere in the retrieval context).

## Commands

```
export LANTERN_LIBRARY=<folder with the work texts>
python scripts/worktable_arms.py whole 2
python scripts/worktable_arms.py retrieval 1
python scripts/worktable_arms.py retrieval 2
python scripts/worktable_arms.py measure     # writes results/worktable-arms/measure.json
```

Raw replies, cards and the retrieved passage ids are in `results/worktable-arms/` (`whole-2.json`, `retrieval-1.json`, `retrieval-2.json`, `measure.json`). The key was read from the environment and never printed.

## Per-run numbers

| Run | Prompt tokens | Cards returned | Cards with all quotes verified | Mean depth of verified work quotes | Depth range |
|---|---|---|---|---|---|
| Whole, run 1 (saved example) | 2,169,598 | 3 | 3 | 23.4% | 1.6% to 60.1% |
| Whole, run 2 | 2,169,598 | 4 | 4 | 21.3% | 0.0% to 90.9% |
| Retrieval run 1, round 1 | 108,681 | 4 | 4 | 49.8% | 0.3% to 98.4% |
| Retrieval run 1, final (after exploration) | 111,790 | 2 | 2 | 32.1% | 0.3% to 69.4% |
| Retrieval run 2, round 1 | 108,681 | 4 | 4 | 39.4% | 0.3% to 98.6% |
| Retrieval run 2, final (after exploration) | 110,592 | 4 | 4 | 27.9% | 0.6% to 61.2% |

Cards were never dropped by the validator in any run. Depth is the position of the quoted passage inside its work, measured by code (Shakespeare and Smith, plus the passage that "breaks" the pairing).

Coverage. The whole arm verified 9 distinct passages in run 1 and 12 in run 2. Retrieval run 1: the final context held 0 of each whole run's passages (2 and 3 counting round 1 as well). Retrieval run 2: the final context held 1 and 1 (3 and 3 counting round 1 as well). So most of what the whole arm used was never in the retrieval arm's context. None of the retrieval arm's final cards used a passage that the whole arm used (0 shared).

## What this shows and does not show

- On the code-measured counts the two arms tie: both returned 2 to 4 verified cards per run with no failures at the validator.
- The retrieval arm did not need the whole arm's passages. It found other quote-verified pairings, so the whole read is not shown to be necessary for getting cards.
- Nothing here shows the retrieval cards are as good or as surprising as the whole-read cards. No ratings were collected.
- One object, one pair of works, two runs for the retrieval arm and two for the whole arm.
- BM25 only; the retrieval arm had no embedding model. A stronger retrieval baseline could do differently.
- The retrieval budget was 108,681 to 111,790 tokens, a little under the 128K target.

## Failures and retries

Round 1 and round 2 requests returned an empty reply at first in two earlier launches of the script (the reply text was empty; I did not record why in that launch); the script retried with backoff and I raised the reply limit from 8,192 to 16,384 tokens before the runs reported here. No run reported here needed a retry (attempts: 1 for every call). The first launch was stopped after several minutes with no result and restarted with logging.

## Per attempted pair, recomputed (blind comparison in `results/fair-comparison.md`)

The "verified per pair" column in the blind comparison divides by the pairs that returned a result (16 and 13 for the two slice arms, 18 for the whole read). Divided by all 18 attempted pairs: whole read 49 / 18 = 2.72, lexical slice 51 / 18 = 2.83, embedding slice 44 / 18 = 2.44, titles only 3 / 18 = 0.17.

## Word counts, computed from the library index

Shakespeare 963,240 words plus Wealth of Nations 381,076 words plus the 25,032-word object = 1,369,348 words in the saved example. That request was 2,169,598 tokens.
