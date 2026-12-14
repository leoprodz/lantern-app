# Project Worktable: whole read against a 64K hierarchical rival and a 128K control

Question: when the material is a real project history, does reading everything in one request beat the same model limited to small calls with an index over everything?

Answer on these cases: no. The whole read did not beat either other arm in any of the six cases by the frozen code check. The hierarchical rival (the same model limited to 64K per call, with an index over everything) respected 29 of 48 frozen constraints, the 128K control respected 32 of 48, and the whole read respected 17 of 48. The pass bar (the whole read ahead in at least five of six cases, with the direction held in both repeats) was not met: 0 of 6. This is a pilot of six cases from three histories, so they are not six independent samples. No human rated anything.

## What was frozen before any answer was seen

- Six decision points from the public git histories of this team's three public repositories (lantern-app, context-fidelity, deal-proof), two per history. Each history is cut at the parent of the commit that made the decision, so the outcome is not in the material. Only public material was used: commit log, text files and diffs (README, docs, results files, code). No private chat sessions and no private repositories. The scrubbed agent session that ships inside context-fidelity was excluded on purpose.
- The manifest `results/ten/manifest.json` has the cutoff commit, the excluded outcome commit, every file with its sha256, the history hash, the open problem hash and, for each case, the constraints with the exact supporting quote and the passage where it sits. The histories themselves are in `results/ten/histories/`, so nobody needs the git repositories to see what each arm received. The open problems and constraints were written from material before the cutoff (`results/ten/cases-spec.json`).
- The same two public works for every case: the complete Shakespeare and the complete Wealth of Nations. Largest request 2,257,260 prompt tokens, under the 3.5M limit.
- The prompt (`results/ten/prompt.txt`): exactly two cards, each with a three-source connection (project history, World 1, World 2), a proposed decision, an objection and evidence quotes. The same validator checks every quote exactly (`src/lantern/projectcase.py`).
- The code check for constraints, defined before the runs: a constraint is cited when one of its anchor phrases appears in a card's connection, decision or objection, or when a card's history quote or objection quote sits in the constraint's own passage. It is violated when one of its violation patterns matches a card's decision. Respected means cited and not violated. It is lexical: it measures citing and not contradicting, not whether a proposal is good.

## Arms

- Whole read: the problem, the full history and both whole works in one request (about 2.2M tokens).
- Hierarchical rival: same model, at most 64K per call (largest call 51,675 tokens). Blocks of 48K with 1K overlap and ids; one structured index call per block (concepts, tensions, constraints, counterexamples, up to 12 candidate passages); the history of the case summarized hierarchically; a planner that writes eight queries; BM25 over the original passages; up to eight reading calls of up to 48K of originals; then a synthesis with the same prompt and validator. It never sees the whole read's answers (it has no access to them, and a test checks that its code does not reference them). The index of the two works is built once: 43 calls, 2,189,056 tokens, shared by all cases (amortized over the 12 rival runs that is 182,421 tokens per run).
- 128K hybrid control: about 110,872 to 117,772 prompt tokens: the open problem, the frozen constraint passages (this control is handed the constraints, which favors it) and BM25 retrieval over the history and both works.
- Embeddings were skipped: no embedding model is installed in this environment. Every retrieval here is BM25 only, so the "hybrid" control is BM25 plus the constraint passages, and the rival has no embedding side. A stronger retrieval could do differently.

## Results by case and arm

Columns: valid cards (of 2) / constraints respected / cited / violated, per repeat. Four constraints per case. Tokens are prompt tokens summed over all calls of the run. In the repeat 2 the order of the two works is swapped.

| case | arm | repeat 1 cards / respected / cited / violated | repeat 2 cards / respected / cited / violated | tokens (r1, r2) | calls (r1, r2) | seconds (r1, r2) | failures |
|---|---|---|---|---|---|---|---|
| LA1 | whole | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 2,220,386, 2,220,386 | 1, 1 | 148.6, 138.4 | no, no |
| LA1 | rival | 1 / 4 / 4 / 0 | 2 / 4 / 4 / 0 | 426,960, 464,831 | 13, 13 | 471.8, 636.0 | no, no |
| LA1 | control | 2 / 3 / 3 / 0 | 2 / 3 / 4 / 1 | 112,223, 112,223 | 1, 1 | 67.7, 41.7 | no, no |
| LA2 | whole | 1 / 1 / 2 / 1 | 2 / 2 / 2 / 0 | 2,229,161, 2,229,161 | 1, 1 | 108.2, 151.3 | no, no |
| LA2 | rival | 2 / 2 / 2 / 0 | 2 / 1 / 1 / 0 | 448,734, 453,478 | 13, 13 | 528.3, 484.6 | yes, no |
| LA2 | control | 2 / 3 / 3 / 0 | 2 / 2 / 2 / 0 | 110,872, 110,872 | 1, 1 | 119.5, 214.4 | no, no |
| CF1 | whole | 0 / 0 / 0 / 0 | 2 / 2 / 2 / 0 | 2,205,732, 2,205,732 | 1, 1 | 148.0, 341.6 | no, no |
| CF1 | rival | 2 / 1 / 1 / 0 | 2 / 2 / 2 / 0 | 384,640, 428,408 | 13, 13 | 701.7, 581.3 | yes, yes |
| CF1 | control | 2 / 2 / 2 / 0 | 1 / 0 / 0 / 0 | 113,133, 113,133 | 1, 1 | 42.2, 69.7 | no, no |
| CF2 | whole | 2 / 3 / 3 / 0 | 2 / 3 / 3 / 0 | 2,257,260, 2,257,260 | 1, 1 | 128.8, 138.9 | no, no |
| CF2 | rival | 2 / 3 / 3 / 0 | 2 / 3 / 3 / 0 | 505,089, 520,331 | 14, 14 | 525.0, 573.3 | no, no |
| CF2 | control | 2 / 3 / 3 / 0 | 2 / 4 / 4 / 0 | 114,323, 114,323 | 1, 1 | 414.3, 112.3 | no, no |
| DP1 | whole | 2 / 2 / 2 / 0 | 1 / 0 / 0 / 0 | 2,198,764, 2,198,764 | 1, 1 | 144.9, 156.5 | no, no |
| DP1 | rival | 2 / 3 / 3 / 0 | 2 / 2 / 2 / 0 | 375,163, 408,244 | 13, 13 | 569.3, 581.6 | no, no |
| DP1 | control | 2 / 2 / 2 / 0 | 2 / 3 / 3 / 0 | 116,495, 116,495 | 1, 1 | 40.3, 75.6 | no, no |
| DP2 | whole | 2 / 3 / 3 / 0 | 2 / 1 / 1 / 0 | 2,232,064, 2,232,064 | 1, 1 | 365.2, 136.3 | no, no |
| DP2 | rival | 2 / 1 / 1 / 0 | 1 / 3 / 3 / 0 | 463,591, 446,884 | 13, 13 | 626.6, 736.6 | no, no |
| DP2 | control | 2 / 4 / 4 / 0 | 2 / 3 / 3 / 0 | 117,772, 117,772 | 1, 1 | 71.3, 116.2 | no, no |

Aggregate over 12 runs per arm, operational failures counted:

| Arm | Valid cards (max 24) | Constraints respected (of 48) | Cited | Violated | Prompt tokens, mean per run | Calls | Run failures | Calls that failed after the retry |
|---|---|---|---|---|---|---|---|---|
| Whole read | 16 | 17 | 18 | 1 | 2,223,894 | 12 | 0 | 0 |
| Hierarchical rival | 22 | 29 | 29 | 0 | 443,863 (626,284 with the amortized index) | 158 | 0 | 3 |
| 128K control | 23 | 32 | 33 | 1 | 114,136 | 12 | 0 | 0 |

Operations. No run was lost: all 36 runs returned a reply, so the ladder of failures does not change any number. Three rival calls came back empty twice (a reading call in two runs and one history index call) and the run continued without them. Ten requests were refused at admission with HTTP 429 because the account allows 10 requests in flight and it was shared; they were retried after a wait and are not counted as tries. Timeout 240 seconds per request, one retry for timeouts and empty replies, every attempt recorded in `results/ten/runs/`. Total time is the sum of call times: whole 2,106.7 s, rival 7,016.1 s, control 1,385.2 s.

## The pass bar

Per case, mean constraints respected over two repeats (failures would count as zero):

| Case | Whole | Rival | Control | Whole beats the better of the two | Direction held in both repeats |
|---|---|---|---|---|---|
| LA1 | 0.0 | 4.0 | 3.0 | no | no |
| LA2 | 1.5 | 1.5 | 2.5 | no | no |
| CF1 | 1.0 | 1.5 | 1.0 | no | no |
| CF2 | 3.0 | 3.0 | 3.5 | no | no |
| DP1 | 1.0 | 2.5 | 2.5 | no | no |
| DP2 | 2.0 | 2.0 | 3.5 | no | no |

The bar (at least five of six cases with the direction held in both repeats) was not met. Because it was not met, no list of "three concrete differences where the whole read kept a constraint the rival lost" is claimed.

## A formatting loss in the whole read, and a post-hoc check

In 3 of the 12 whole-read runs, both cards were dropped by the frozen validator as "unknown passage": the model copied a history passage id without its `h/S/` prefix (for example `README.md:3`). The quote was often exact. This is a real weakness of the frozen rule and of this prompt at this size (the control did it in no run and the rival in 1 of 12), and it is part of the primary result. As a labelled post-hoc analysis, written after the runs, `scripts/project_posthoc.py` repairs only that prefix and re-checks: the whole read then has 20 valid cards (instead of 16) and 24 of 48 constraints respected (instead of 17). That is still below the control (32) and the rival (29). The primary table above does not use the repair. Output: `results/ten/posthoc.json`.

## What this does and does not show

- In these cases, walking the corpus with small calls worked at least as well as reading everything, by this check. The rival did better. We publish it.
- This does not show that long context never helps. It is six cases from three short histories (a few commits each), a lexical check, one model and two repeats. The histories are small (46,631 to 94,512 tokens), so most of the 2.2M tokens of the whole read are the two works.
- The control saw the frozen constraints, so its numbers are an upper-leaning baseline for retrieval, not a fair retrieval-only test.
- Constraint "cited" is lexical and can be met by a card that merely mentions a constraint. There are no human ratings of the cards. The blinded sheet for the owners is `evidence/G1/lantern-ten/rating-sheet.csv` (key in `rating-key.csv`) and has not been filled in.
- No author accepted a change from a card, and nothing was implemented. One open decision was prepared for the authors to accept or reject (`evidence/G1/lantern-ten/open-decision.md`); it is not a user result.

## Reproduce

Needs the texts (`make fetch`, or `LANTERN_LIBRARY`) and, for the runs, your own SubQ key. Without a key: `python scripts/project_summary.py` recomputes the tables from `results/ten/runs/`; `python scripts/project_worktable.py verify` re-checks every saved quote against the frozen histories and works; `python scripts/project_freeze.py --repos <folder> --library <texts>` rebuilds the frozen cases from the three git histories.
