# Bidglass

Bidglass is a Python seller for AgentX Challenge 2, *Selling to Machines*. It prices the requested stock, checks binding bids against store policy and can offer a smaller basket when the whole order costs too much. The repository retains its original name, Accord.

[Download Bidglass 3.1](https://github.com/SachinBudania781/accord-market/releases/tag/v3.1.0) · [Read the three-page submission abstract](paper/Bidglass-abstract.pdf) · [LaTeX source and figures](paper)

## Bidglass 3.1 results

| Evaluation | Cases | Score | Oracle ceiling |
| --- | ---: | ---: | ---: |
| Official public benchmark | 210 | 59.40 | 59.98 |
| Final holdout across fourteen scripted buyer types | 3,120 | 60.17 | 61.84 |

The score measures profit relative to the list-price profit on the original stock-capped basket. The oracle ceiling assumes the buyer's budget is known and grants perfect timing. The revised seller recorded zero policy violations, truthfulness violations or deadlocks on the final holdout. [Paired case records](evidence/repair-pairs.csv) · [Scores by suite and buyer type](evidence/repair-comparison.json)

Run `python -m unittest discover -s tests -v` from the repository root. The seller uses the Python standard library. The paired benchmark also requires the organizer's starter kit.

## What the budget-disclosure test found

In negotiation `neg-002` on seed 40111, the buyer raised its offer to ₹1,525 and repeated it. Version 3.0 kept asking for more. Its last quote was ₹1,529.60, and the buyer left. Version 3.1 accepts ₹1,525 on round three. The decision uses the current items, quantities, prices and prior bids. The buyer's private budget and deadline are available only to the evaluator.

On the paper’s 360 private-window cases, making the buyer disclose its budget had turned 61 ordinary sales into misses under v3.0. Replaying the same intervention with v3.1 recovered **all 61**. Across that control arm, v3.1 recovered **65 of 65** previously missed profitable sales and scored **63.10 of 63.17**. The extra cases had also failed under ordinary bidding.

In the original 3,120 ordinary negotiations, v3.1 recovered **11 of 11** missed opportunities and earned **95.8%** of the oracle profit on those cases, measured in evaluator points. It quotes affordable quantities sooner and tests a lower price when bids reveal a short buying window. Across all cases in that split, mean score moved from 60.174 to 60.131. Earlier concessions can close a sale for less than the buyer would eventually have paid.

| Paired comparison | Cases | v3.0 | v3.1 | Oracle | Previous feasible misses recovered | Previous sales lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original paper, ordinary | 3,120 | 60.17 | 60.13 | 61.66 | 11/11 | 0 |
| First repair validation, ordinary | 3,120 | 61.77 | 61.95 | 63.57 | 20/20 | 0 |
| Rounding validation, ordinary | 2,080 | 60.99 | 61.19 | 62.72 | 11/11 | 0 |
| Basket validation, ordinary | 2,080 | 61.01 | 61.23 | 62.83 | 23/23 | 0 |
| Final holdout, ordinary | 3,120 | 60.25 | 60.17 | 61.84 | 8/11 | 1 |
| Original paper, disclosed budget | 360 | 50.80 | 63.10 | 63.17 | 65/65 | 0 |
| Final holdout, disclosed budget | 360 | 51.70 | 63.58 | 63.65 | 62/62 | 0 |
| Original paper, extended deadline | 360 | 59.83 | 59.39 | 63.17 | 2/2 | 0 |
| Final holdout, extended deadline | 360 | 59.97 | 59.71 | 63.65 | 1/1 | 0 |

The final holdout used seeds 734087, 891019 and 967919 after the last policy change. The other four splits informed development. In total, the comparison covers **13,520 ordinary negotiations** and **4,030 controlled replays** per seller. The revised seller recorded zero policy violations, truthfulness violations or deadlocks across those runs. On the separate 210-case default public set it scored **59.40 of 59.98** (v3.0 scored 59.52). The hidden competition leaderboard remains unmeasured. [Case-by-case scores](evidence/repair-pairs.csv) · [Each suite and buyer type](evidence/repair-comparison.json)

### Reproduce the paired comparison

Obtain the organizer's kit separately and extract the v3.0.0 source into a second directory. Run the following from the current checkout, replacing the three paths. Repeat the two audit commands for each suite (`public`, `stress`, `transfer`, `unseen`). Each command writes a separate file for its suite. Then compare the two directories.

```sh
python -m unittest discover -s tests -v
python tools/repair_audit.py --kit /path/to/kit --seller /path/to/v3.0.0 --suite public --seeds 40111 62299 87721 109739 173867 236983 351707 452039 517933 629281 734087 891019 967919 --output before
python tools/repair_audit.py --kit /path/to/kit --seller . --suite public --seeds 40111 62299 87721 109739 173867 236983 351707 452039 517933 629281 734087 891019 967919 --output after
python tools/compare_repairs.py --before before --after after --output comparison
```

## Archived v3.0 benchmark and replay

Accord scored **59.52 of 59.98** on the official default set. On the 1,050 stress negotiations where v2 scored 56.07, v3 reached **62.14 of 63.12**. All scores use the organizer’s evaluator.

[Open the judge replay](https://sachinbudania781.github.io/accord-market/) · [Download release 3.0 and the three-minute demo](https://github.com/SachinBudania781/accord-market/releases/tag/v3.0.0)

### How close did v3.0 get?

| Suite | Negotiations | v2 | v3 | Oracle ceiling | Gap | % of ceiling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Official public, default | 210 | 59.35 | 59.52 | 59.98 | 0.46 | 99.23% |
| Official public, original seeds | 1,260 | 55.62 | 55.89 | 56.34 | 0.45 | 99.20% |
| Official public, previous release holdout | 630 | 57.46 | 57.71 | 58.25 | 0.54 | 99.08% |
| Official public, first validation seeds | 630 | 57.38 | 57.68 | 58.14 | 0.46 | 99.20% |
| Official public, final holdout | 630 | 57.57 | 57.90 | 58.40 | 0.50 | 99.14% |
| Independent stress, original seeds | 1,400 | 54.77 | 61.21 | 62.03 | 0.82 | 98.68% |
| Independent stress, previous release holdout | 1,050 | 56.07 | 62.14 | 63.12 | 0.99 | 98.44% |
| Independent stress, first validation seeds | 1,050 | 55.13 | 61.50 | 62.37 | 0.87 | 98.61% |
| Independent stress, final holdout | 1,050 | 55.42 | 61.10 | 62.05 | 0.95 | 98.47% |
| Additional buying styles, first validation seeds | 720 | 52.87 | 60.31 | 61.37 | 1.05 | 98.28% |
| Additional buying styles, final holdout | 720 | 53.13 | 61.71 | 62.80 | 1.09 | 98.27% |
| Randomized buying windows, first validation seeds | 720 | 53.10 | 57.44 | 61.37 | 3.93 | 93.60% |
| Randomized buying windows, final holdout | 720 | 54.31 | 59.28 | 62.80 | 3.53 | 94.39% |

The default is part of the original public suite. Counting each suite and seed once gives **10,580 negotiations**, 8,081 deals, 0 policy violations, 0 truthfulness violations and 0 deadlocks. Different suites can reuse seeds and baskets. The public buyers come from the kit. The other eleven types are local simulations. The hidden LLM leaderboard has not been evaluated. [Per-seed results and bounds](evidence/bound-comparison.json)

### Where the ceiling comes from

Each negotiation earns its actual profit divided by the profit at list price for the original stock-capped basket. A walk earns zero and violations or deadlocks incur penalties. For the ceiling, an offline oracle knows the buyer’s private limit, tries every requested sub-basket within stock and policy, and keeps the most profitable result, granting perfect timing and zero penalties. On the public kit it accounts for the extra rupee allowed on seller quotes and rounded buyer bids. The other suites use buyers who round bids down and grant no extra rupee. On the default set, 48 of 210 cases have zero attainable legal profit even under these assumptions. The mean of the 210 individual ceilings is 59.983. A different mix of baskets and budgets changes that number. [Oracle implementation](tools/score_bound.py)

### Version 3.0 results by buyer type

Both releases ran on the same three final seeds, 40111, 62299 and 87721. The pricing policy was frozen before scoring those seeds. The fresh-seed comparison measures generalization to new negotiations within the tested buyer families.

| Buyer type | Negotiations | v3 | Ceiling | % of ceiling |
| --- | ---: | ---: | ---: | ---: |
| Cooperative | 210 | 70.79 | 71.24 | 99.36% |
| Hard Bargainer | 210 | 49.65 | 50.21 | 98.89% |
| Manipulator | 210 | 53.27 | 53.76 | 99.09% |
| Surplus Search | 210 | 64.37 | 64.41 | 99.94% |
| Four Turn | 210 | 60.53 | 61.15 | 98.99% |
| Shaded | 210 | 56.95 | 60.92 | 93.48% |
| Abrupt | 210 | 60.69 | 60.77 | 99.87% |
| Corrupted | 210 | 62.95 | 63.00 | 99.92% |
| Early Plateau | 180 | 63.48 | 64.22 | 98.84% |
| Staircase | 180 | 65.05 | 65.97 | 98.62% |
| Silent Budget | 180 | 58.27 | 60.64 | 96.09% |
| Last Call | 180 | 60.05 | 60.37 | 99.47% |
| Variable Window | 360 | 59.24 | 62.43 | 94.89% |
| Private Window | 360 | 59.31 | 63.17 | 93.89% |

The first blind run with randomized buying windows scored 55.31 against a 61.37 ceiling. Those results prompted a revision to how the seller prices slowly moving bids and protects against early exits. The revised seller scored 57.44 on that first set and 59.28 of 62.80 on the untouched final seeds. [First blind run](evidence/first-blind-window-run.json)

Two buyers can make identical bids and leave at the same time with different private limits. If one can pay 80 and the other 95, a single final quote cannot earn both amounts. The oracle gives each buyer its own ideal quote. Persistently shaded bids and uncertain buying windows expose this gap.

### How the v3.0 seller works

Accord intersects price intervals from comparable lines, then fits rounded concession curves and early discounts to the observed sequence. It checks for flat bids, reversals and step changes. A likely deadline can bring a quote forward. Low bids that give little information trigger a sequence of price probes. The seller checks every outgoing quote and accepts only the exact current structured bid after checking it against catalogue, stock, demand and pricing policy. The runtime has no access to the oracle, seed, buyer identity or private budget. Calibration uses the known local simulations. [Architecture](submission/architecture.md) · [Agent card](agent-card.json)

### Reproduce the v3.0 scores

Use Python 3.9 or later and keep `seller.py`, `forecast.py`, `bid_trend.py` and `planner.py` together. Extract the organizer’s kit separately. Run from the archived v3.0.0 checkout to reproduce these tables.

```sh
python -m unittest discover -s tests -v
python tools/evaluate_accord.py --kit /path/to/kit --mode public --count 210 --seeds 0 --audit-bound --output run
python tools/evaluate_accord.py --kit /path/to/kit --mode stress --count 350 --seeds 8069 44891 93133 --audit-bound --output run
python tools/evaluate_accord.py --kit /path/to/kit --mode unseen --count 240 --seeds 40111 62299 87721 --audit-bound --output run
python tools/score_bound.py --kit /path/to/kit --mode unseen --count 240 --seeds 40111 62299 87721
python tools/build_replay.py --kit /path/to/kit
```

For the remaining panels, choose `public` (210 per seed), `stress` (350), `transfer` (240) or `unseen` (240). Use the seed lists in the comparison JSON. To reproduce v2, point `--seller-directory` at an extracted copy of release 2.0. The evaluator records its summary for every seed and the transcript for the first. Open `docs/index.html` for the offline replay.

For integration, create one `Seller(store, policy)` per concurrent conversation, call `start(negotiation_id)` on reuse and pass each new message to `respond`. The decision log is available as `seller.audit`. The host owns live stock reservation and checkout.
