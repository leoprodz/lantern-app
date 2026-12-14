# New research shelf: 71 recent papers (2026-12-13), round one

71 papers from 12 fields, all licensed CC BY 4.0, submitted between 2026-10-14 and 2026-12-13. The provider counted 907,718 tokens for the whole corpus. Round two (connections drawn from the paper bodies) was inconclusive and is summarized at the end.

## Method
Same prompt for every arm, 3 runs per arm, 5 connections asked per run. A connection counts as verified only if every quote is exact text of the cited paragraph, no passage is reused, the first two quotes come from different papers, and those papers are in different fields. A blind rater from a different model family scored real shared idea (a), non-obvious to a researcher (b) and quote support (c), from 1 to 5.

## Per-arm table
| Arm | prompt tokens per run | verified total | rated (n) | idea (a) | non-obvious (b) | support (c) |
|---|---|---|---|---|---|---|
| WHOLE (all 71 papers) | 907,718 | 6 | 6 | 2.00 | 3.00 | 1.83 |
| ABSTRACTS only | 21,523 | 12 | 12 | 2.42 | 2.42 | 2.75 |
| SLICES-128K (abstract plus start of introduction) | 100,110 | 13 | 13 | 2.31 | 2.31 | 2.46 |
| MEMORY (titles only) | 4,331 | 0 | 0 | n/a | n/a | n/a |

The whole read returned fewer verified connections than the short arms and was higher only on non-obviousness. No verified connection had both quotes deeper than the introduction.

## Limits
One corpus, 3 runs per arm, one rater, small samples. Differences of 0.1 to 0.4 points are within noise. Asking for 5 per run caps each run at 5. "Verified" proves location, not that the idea is right or new. Nobody has tested whether researchers find these useful.

## Round two (inconclusive)
Question: can a whole read find connections whose evidence is in the body of the papers? Only two arms finished, one run each. The whole read returned 8 connections, 2 verified, both from paper bodies. Abstracts only returned 6 verified, none from paper bodies, as expected. Two rated connections are too few to say whether the whole read is better. A slice arm and a map-and-reduce pipeline did not finish: requests at maximum reasoning effort timed out. Nothing here shows an advantage or a disadvantage.
