# Fair comparison on 18 classic pairs (2026-12-13)

One run per pair per arm, one rater. Same model (subq-savant-1.4), same prompt, same focus, same verification code, same 18 pairs of public-domain works.

## Arms
- WHOLE: both complete works in one request (about 1 to 3.5 million tokens).
- SLICES-128K lexical: a slice chosen with no question. Terms of 4 or more letters that appear in at least 5 paragraphs of both works are weighted, paragraphs are scored by those weights, and the top ones are filled in with one neighbour each side, about 62K tokens per work. Prompts were 108K to 120K tokens.
- SLICES-EMB: each paragraph scored by its best cosine to any paragraph of the other work (bge-small-en-v1.5), same fill and budget. Run only until the time box.
- MEMORY: titles and authors only, no text. Each quote is looked up by exact substring in the real work, then the normal check runs.

## Rating
Blind: the arm label was removed and items were shuffled. One rater from a different model family scored three questions from 1 to 5: is there a real shared idea (not a shared word), would a well-read person be surprised, do the quotes support the idea. The same rater re-scored 15 identical items 0.3 to 0.4 points apart, so differences of 0.1 to 0.2 between arms are noise.

## Table
| Arm | pairs with a result | returned | verified (all quotes) | verified per pair with a result | verified per attempted pair (of 18) | item pass rate | real idea mean | surprise mean | support mean |
|---|---|---|---|---|---|---|---|---|---|
| WHOLE | 18 of 18 | 65 | 49 | 2.72 | 2.72 | 75% | 2.76 | 2.98 | 2.67 |
| SLICES-128K lexical | 16 of 18 | 63 | 51 | 3.19 | 2.83 | 81% | 2.78 | 3.16 | 2.71 |
| SLICES-EMB | 13 of 18 | 54 | 44 | 3.38 | 2.44 | 82% | 2.73 | 2.91 | 2.82 |
| MEMORY | 16 of 18 | 35 | 3 | 0.19 | 0.17 | 9% | 2.33 | 2.00 | 2.00 |

On the 16 pairs where lexical slices ran, they verified more connections than the whole read in 9 pairs, tied in 2 and verified fewer in 5. Missing pairs are time-outs, counted as no result.

## Headlines
- Titles only: 3 of 35 returned connections had every quote verified. Whole read: 49 of 65.
- 128K slice with no question: 51 verified connections over the 18 attempted pairs (2.83 per attempted pair; the slice returned a result on 16 of them, the rest timed out), against 49 over 18 attempted pairs (2.72) for the whole read. Rates per pair with a result (3.19 and 2.72) leave out the pairs that timed out and are not comparable.

## What differs
Among the whole-read connections on the pairs where lexical slices ran, 32 of 44 join two passages that the slice never contained. The slices found other connections of equal rated quality.

## Limits
One run per cell, one rater, 44 to 51 connections per arm from famous books, and the rater may know these books. MEMORY's quote test is strict, so its low pass rate partly measures edition differences. "Verified" means the quote exists in the cited passage, not that the idea is right.
