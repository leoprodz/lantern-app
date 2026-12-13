### Per arm (best over all cross-work pairs, both query variants, both directions)

| Arm | n | kw median (Q1-Q3) | meaning median (Q1-Q3) | outside top 10 (both) | top 50 (both) | top 100 (both) |
|---|---:|---|---|---|---|---|
| full:pair | 68 | 129.5 (25-357.8) | 98 (13.5-267.8) | 51/68 (75%) | 36/68 (53%) | 23/68 (34%) |
| full:multi-work | 10 | 13.5 (3.2-111.2) | 32.5 (22.8-50.5) | 4/10 (40%) | 0/10 (0%) | 0/10 (0%) |
| published | 54 | 148 (38.5-435.2) | 100.5 (19.2-364.2) | 43/54 (80%) | 31/54 (57%) | 21/54 (39%) |
| short:condensed | 8 | 370.5 (50.5-2025) | 134 (40.8-637.8) | 7/8 (88%) | 5/8 (62%) | 4/8 (50%) |
| short:retrieval-overlap | 12 | 32.5 (14.2-78.5) | 134 (56.2-237) | 10/12 (83%) | 3/12 (25%) | 2/12 (17%) |
| short:retrieval-naive | 12 | 77 (23.5-262.8) | 208.5 (77.5-749.2) | 10/12 (83%) | 5/12 (42%) | 5/12 (42%) |
| FULL READ, all unique | 79 | 120 (18.5-362) | 85 (14-249) | 56/79 (71%) | 37/79 (47%) | 24/79 (30%) |

### Per arm, main pair only (quote 1 vs quote 2, the two quotes from different works)

| Arm | n | kw median | meaning median | outside top 100 (both) |
|---|---:|---|---|---|
| full:pair | 68 | 217 | 127.5 | 30/68 (44%) |
| full:multi-work | 10 | 56 | 37.5 | 1/10 (10%) |
| published | 54 | 256 | 206.5 | 26/54 (48%) |
| short:condensed | 8 | 981.5 | 356 | 5/8 (62%) |
| short:retrieval-overlap | 12 | 113 | 149.5 | 5/12 (42%) |
| short:retrieval-naive | 12 | 139.5 | 278.5 | 5/12 (42%) |

### Median best rank as a share of the searched work (rank / units), per arm

| Arm | n | kw median % of pool | meaning median % of pool | median units searched | median shared content words (quotes+units) | median token distance (est, full arms) |
|---|---:|---|---|---:|---:|---:|
| full:pair | 68 | 3.54% | 3.10% | 2810 | 2 | 887643 |
| full:multi-work | 10 | 0.22% | 0.87% | 2232 | 1.5 | 1125651 |
| published | 54 | 5.00% | 3.61% | 2844 | 1 | 892141 |
| short:condensed | 8 | 3.98% | 2.24% | 16389 | 1.5 | - |
| short:retrieval-overlap | 12 | 0.81% | 0.73% | 16389 | 4 | - |
| short:retrieval-naive | 12 | 1.07% | 3.88% | 31102 | 1.5 | - |
| FULL READ, all unique | 79 | 3.10% | 2.09% | 2810 | 2 | 890146 |

### Full-read connections by pair of works (published items counted once)

| Pair of works | n | kw median (Q1-Q3) | meaning median (Q1-Q3) | outside top 10 (both) | top 50 (both) | top 100 (both) |
|---|---:|---|---|---|---|---|
| aquinas x herodotus | 4 | 82 (20.2-201.8) | 153 (58.5-387.8) | 3/4 (75%) | 2/4 (50%) | 1/4 (25%) |
| aquinas x leonardo | 1 | 150 (150-150) | 317 (317-317) | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| aquinas x melville | 2 | 93 (48-138) | 558.5 (282.2-834.8) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |
| bible x darwin | 6 | 14 (4.2-115.2) | 15.5 (5.2-96.2) | 3/6 (50%) | 1/6 (17%) | 1/6 (17%) |
| bible x federalist | 5 | 52 (3-119) | 101 (87-102) | 3/5 (60%) | 3/5 (60%) | 2/5 (40%) |
| bible x holmes | 1 | 3072 (3072-3072) | 617 (617-617) | 1/1 (100%) | 1/1 (100%) | 1/1 (100%) |
| bible x kant | 3 | 697 (349-795.5) | 449 (225-495.5) | 2/3 (67%) | 2/3 (67%) | 2/3 (67%) |
| bible x leonardo | 2 | 1315 (779-1851) | 106.5 (94.2-118.8) | 2/2 (100%) | 2/2 (100%) | 1/2 (50%) |
| darwin x dostoevsky | 2 | 250 (242-258) | 89.5 (50.8-128.2) | 2/2 (100%) | 1/2 (50%) | 1/2 (50%) |
| darwin x federalist | 5 | 50 (4-51) | 35 (5-40) | 2/5 (40%) | 1/5 (20%) | 0/5 (0%) |
| darwin x hobbes | 4 | 144.5 (109.2-285.8) | 4 (2.5-6.8) | 1/4 (25%) | 0/4 (0%) | 0/4 (0%) |
| darwin x quran | 3 | 19 (10.5-3147) | 32 (30.5-314.5) | 2/3 (67%) | 1/3 (33%) | 1/3 (33%) |
| dostoevsky x hobbes | 1 | 25 (25-25) | 1 (1-1) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| faraday x james | 1 | 377 (377-377) | 30 (30-30) | 1/1 (100%) | 0/1 (0%) | 0/1 (0%) |
| faraday x montaigne | 1 | 18 (18-18) | 1 (1-1) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| federalist x holmes | 8 | 100.5 (36.2-239.2) | 153 (46.5-241) | 7/8 (88%) | 4/8 (50%) | 2/8 (25%) |
| freud x shakespeare | 3 | 329 (202.5-386.5) | 122 (118.5-158.5) | 3/3 (100%) | 3/3 (100%) | 2/3 (67%) |
| gita x homer | 1 | 7 (7-7) | 1 (1-1) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| hippocrates x tolstoy | 3 | 38 (27.5-183) | 14 (7.5-197) | 2/3 (67%) | 1/3 (33%) | 1/3 (33%) |
| hobbes x thucydides | 1 | 1 (1-1) | 21 (21-21) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) |
| homer x james | 2 | 550 (316-784) | 331.5 (215.8-447.2) | 2/2 (100%) | 2/2 (100%) | 1/2 (50%) |
| james x ramayana | 3 | 115 (98-313) | 276 (229-333.5) | 3/3 (100%) | 3/3 (100%) | 2/3 (67%) |
| james x tocqueville | 4 | 113 (21.2-235.2) | 149 (78.2-306.8) | 3/4 (75%) | 2/4 (50%) | 2/4 (50%) |
| montaigne x ramayana | 3 | 177 (130.5-460) | 37 (25.5-54.5) | 3/3 (100%) | 1/3 (33%) | 0/3 (0%) |
| poincare x tolstoy | 2 | 1470.5 (1051.2-1889.8) | 306 (172-440) | 2/2 (100%) | 1/2 (50%) | 1/2 (50%) |
| poincare x zhuangzi | 1 | 728 (728-728) | 28 (28-28) | 1/1 (100%) | 0/1 (0%) | 0/1 (0%) |
| shakespeare x smith | 4 | 108.5 (76-132.5) | 164 (94-419) | 4/4 (100%) | 3/4 (75%) | 1/4 (25%) |
| shakespeare x zhuangzi | 3 | 409 (213-506.5) | 62 (32-388) | 2/3 (67%) | 1/3 (33%) | 0/3 (0%) |

### Short-context arms by pair of works

| Pair of works | n | kw median (Q1-Q3) | meaning median (Q1-Q3) | outside top 10 (both) | top 50 (both) | top 100 (both) |
|---|---:|---|---|---|---|---|
| bible x darwin | 17 | 259 (44-1402) | 267 (66-1423) | 15/17 (88%) | 12/17 (71%) | 10/17 (59%) |
| darwin x federalist | 15 | 24 (14-34.5) | 111 (35.5-209) | 12/15 (80%) | 1/15 (7%) | 1/15 (7%) |

### 12 deepest connections (largest of: smaller of best keyword and best meaning rank), all arms

| ids | arm | works | quotes (1 / 2) | best kw rank | best meaning rank | units searched |
|---|---|---|---|---:|---:|---:|
| 2485.223 / bible:ecc:12:12 / bible:2ti:4:13 | short:condensed | darwin x bible | "I counted ninety-four of these beautifully constructed little hooks" / "of making many books there is no end" | 3894 | 7098 | 31102 |
| 2485.299 / bible:psa:2:3 / bible:isa:54:2 | short:retrieval-naive | darwin x bible | "there are as many turns in the one direction as in the other" / "Let us break their bands asunder, and cast away their cords from us." | 3785 | 1974 | 31102 |
| 2485.284 / bible:jhn:8:6 / 5765.1157 | short:condensed | darwin x bible | "A single delicate touch on the concave surface of the tip soon caused one to curve" / "Jesus stooped down, and with his finger wrote on the ground" | 4002 | 1423 | 31102 |
| 834.639 / bible:gen:27:22 / bible:gen:27:35 | published | holmes x bible | "his second tooth upon the left-hand side had been very badly stuffed with gold" / "The voice is Jacob’s voice, but the hands are the hands of Esau" | 3072 | 617 | 31102 |
| 3807.305 / 2800.6268 / 2800.7950 | full:pair | darwin x quran | "the stigmas of each form being almost powerless on their own pollen" / "Marry not idolatresses until they believe; a slave who believeth is better than an idolatress" | 6275 | 597 | 15407 |
| 3807.305 / 2800.6268 / 2800.7950 | published | darwin x quran | "the stigmas of each form being almost powerless on their own pollen" / "Marry not idolatresses until they believe; a slave who believeth is better than an idolatress" | 6275 | 597 | 15407 |
| 2600.6534 / 39713.2242 / 39713.2244 | full:pair | tolstoy x poincare | "the more evident is the predestination and inevitability of his every action" / "there is no absolute space; these two contradictory propositions" | 2309 | 574 | 12138 |
| 2600.6534 / 39713.2242 / 39713.2244 | published | tolstoy x poincare | "the more evident is the predestination and inevitability of his every action" / "there is no absolute space; these two contradictory propositions" | 2309 | 574 | 12138 |
| 57628.972 / 1727.783 / 1727.893 | full:pair | james x homer | "the only name we have for all its shadings is 'sense of familiarity.'" / "There was not a wild beast in the forest that could get away from him" | 1018 | 563 | 5278 |
| 57628.972 / 1727.783 / 1727.893 | published | james x homer | "the only name we have for all its shadings is 'sense of familiarity.'" / "There was not a wild beast in the forest that could get away from him" | 1018 | 563 | 5278 |
| bible:jdg:17:6 / 4280.735 / bible:pro:14:12 | full:pair | bible x kant | "every man did that which was right in his own eyes" / "subjective necessity of a certain connection of our conceptions, is regarded as an objective necessity" | 894 | 542 | 31102 |
| bible:jdg:17:6 / 4280.735 / bible:pro:14:12 | published | bible x kant | "every man did that which was right in his own eyes" / "subjective necessity of a certain connection of our conceptions, is regarded as an objective necessity" | 894 | 542 | 31102 |

### 5 shallowest full-read connections

| ids | arm | works | quotes (1 / 2) | best kw rank | best meaning rank | units searched |
|---|---|---|---|---:|---:|---:|
| 2009.396 / bible:psa:94:9 / 2009.437 | full:pair | darwin x bible | "seems, I freely confess, absurd in the highest degree" / "he that formed the eye, shall he not see?" | 3 | 1 | 31102 |
| 2300.304 / federalist:p0627 / 2300.302 | full:pair | darwin x federalist | "the finest young men are taken by the conscription or are enlisted" / "If standing armies are dangerous to liberty, an efficacious power over the militia" | 4 | 1 | 15407 |
| 108.2317 / federalist:p1155 / 834.1708 | full:pair | holmes x federalist | "peace or war may hang upon the issue" / "perfect SECRECY and immediate DESPATCH are sometimes requisite" | 25 | 1 | 10423 |
| bible:psa:19:1 / federalist:p0009 / 2087.1006 | full:multi-work | bible x federalist | "The heavens declare the glory of God; and the firmament sheweth his handywork." / "whether societies of men are really capable or not of establishing good government from reflection and choice" | 1 | 102 | 31102 |
| bible:gen:11:4 / 4280.1327 / bible:act:2:6 | full:pair | bible x kant | "let us build us a city and a tower, whose top may reach unto heaven" / "we had purposed to build for ourselves a tower which should reach to Heaven" | 1 | 1 | 31102 |
