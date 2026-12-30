# Maintainer spot check of wave 17: `traveling-santa-problem`, rank 27

What was compared: the rank 27 solution entry of
`survey/kaggle_kb/competitions/traveling-santa-problem.json` and the sentences of insights `i1`, `i2` and `i7`
about rank 27, against the README of the repository that the entry cites
(`https://github.com/larose/traveling-santa-problem-solver`).

Why this entry: its only source is a page that can be fetched without the page proxy, three insights name it on
the side of the field, and it belongs to a kind of competition with few records (optimization).

How: one direct fetch of the repository page on 2026-12-30 at about 17:14Z, without the page proxy, after
wave 17 had ended. The fetch tool passes the page to a small model and returns its answer. The call asked ten
questions, each to be answered with a short quote. The maintainer did not read the whole file, so a quote that
the small model got wrong would not have been noticed.

Result: 20 items compared. 16 match the record. 2 are the record's own labels, which the README does not give
(the rank and the medal). 1 matches in substance, with wording that is the record's. 1 was not checked (the
number of commits). None contradicts the record. Nothing in the record was edited.

## The answer of the fetch

1. Entry name: "(IRO on the". The entry is called IRO.
2. Score: "objective value of 6,593,676, which is at 1% of the solution found by the winning team (6,526,972)".
3. Solver: "This heuristic uses Concorde's Lin-Kernighan heuristic as follows:". The README names Concorde and
   its LINKERN program.
4. Language: "This is a heuristic written in Python for the". Scripts shown are `heur.py`,
   `k_nearest_neighbor.py` and `run`.
5. Step 1: "Edge restriction: can used at most n edges from the second path."
6. Step 2: "Edge restriction: can't use any edge from the first path."
7. Neighbour graph: "So I decided to include edges from the k nearest neighbor graph (K-NNG)." The example uses
   k = 200. The reason: "we can't list all edges because there are too many (~11 billions)".
8. Time limits: the example passes 120 and 300, labelled "path1 time limit" and "path2 time limit". No unit.
9. Rank, medal, number of teams: not in the README.
10. Anything that did not work: not in the README.

## The 20 items

| # | The record says | README | Result |
|---|---|---|---|
| 1 | rank 27 | not stated | the record's label, see below |
| 2 | team IRO | "IRO on the" leaderboard | match |
| 3 | medal silver | not stated | the record's label, see below |
| 4 | score 6593676.19449 | "6,593,676" | match to the whole number; the decimals are not in the README |
| 5 | a Python driver | "written in Python" | match |
| 6 | around linkern, the Lin-Kernighan program of Concorde | "Concorde's Lin-Kernighan heuristic", LINKERN | match |
| 7 | treats the task as two TSPs | two steps, one per path | in substance, see below |
| 8 | path 1 may use at most n edges of path 2 | "at most n edges from the second path" | match |
| 9 | path 2 may use no edge of path 1 | "can't use any edge from the first path" | match |
| 10 | the author puts the result at 1% above the winners | "at 1% of the solution found by the winning team" | match |
| 11 | the allowed edges come from a graph of the k nearest neighbours | "edges from the k nearest neighbor graph" | match |
| 12 | k = 200 in the example | k = 200 | match |
| 13 | the full graph has about 11 billion edges | "~11 billions" | match |
| 14 | time limits 120 and 300 per path in the example | 120 and 300, one per path | match |
| 15 | the unit is not stated | no unit | match |
| 16 | 6,526,972 for the winners | "(6,526,972)" | match |
| 17 | nothing listed as not working | nothing in the README | match |
| 18 | stack tokens `python`, `concorde`, `linkern`, `lin-kernighan`, `k-nearest-neighbors`, `edge-ban` | items 5 to 11 | match |
| 19 | the page shows 2 commits without dates | not asked | not checked |
| 20 | insights `i1`, `i2` and `i7`: linkern on path 1 and then on path 2 with every edge of path 1 forbidden; path 1 allowed at most n edges of path 2; time limits of 120 and 300 with no unit | items 8, 9, 14 and 15 | match |

## The items that are not plain matches

- Items 1 and 3, rank and medal: the README gives neither. The record's `27` and `silver` do not come from the
  README. The check did not look up where they come from.
- Item 7, "two TSPs": the README describes two steps, one per path, each run with the Lin-Kernighan program. The
  words "two TSPs" are the record's.
- Item 19: the fetch was not asked about the commits.
