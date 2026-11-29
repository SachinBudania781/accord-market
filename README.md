# Bidglass

Bidglass, by Sachin Budania and Karthik Patni (IIT Bombay), is a store's selling agent for AgentX Challenge 2, *Selling to Machines* (Techfest, IIT Bombay 2026–27). It negotiates price and bundles with AI buyer agents, closes as many profitable deals as it can, never breaks store policy and never says anything the store data does not support. The repository keeps its original name, Accord.

**[Watch real negotiations on the replay site](https://sachinbudania781.github.io/accord-market/)** · [Abstract (PDF)](paper/Bidglass-abstract.pdf) · [Overleaf source](paper/Bidglass-abstract.zip) · [Architecture note](submission/architecture.md) · [Agent card](agent-card.json)

## Results

| Evaluation | Cases | Score | Ceiling | Policy / truth violations | Deadlocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Organizer's default run, Bidglass 3.1 | 210 | **59.40** | 59.98 | 0 / 0 | 0 |
| Organizer's default run, kit example seller | 210 | 48.49 | 59.98 | 0 / 0 | 21 |
| Held-out: public buyer scenarios | 630 | 57.59 | 58.24 | 0 / 0 | 0 |
| Held-out: independent stress buyers | 1,050 | 62.35 | 63.45 | 0 / 0 | 0 |
| Held-out: additional buying styles | 720 | 60.99 | 62.24 | 0 / 0 | 0 |
| Held-out: randomized buying windows | 720 | 58.45 | 62.24 | 0 / 0 | 0 |
| **All held-out cases** | **3,120** | **60.17** | 61.84 | 0 / 0 | 0 |

Scores are the organizer's metric: profit on the deal divided by the list-price profit of the requested, stock-capped basket, times 100, minus penalties. The ceiling is the mean best score any seller could reach knowing each buyer's private limit in advance, with perfect timing ([`tools/score_bound.py`](tools/score_bound.py)). The held-out seeds (734087, 891019, 967919) were run after the last change to the seller and cover fourteen buyer types: the kit's three bots and eleven we wrote. The organizer's hidden leaderboard uses LLM buyers, which we have not tested against.

On the default run Bidglass closed all 162 negotiations where a compliant deal existed and kept 77% of list-price profit on its deals (the example seller: 67%). The full log from the unchanged `evaluate.py --log` is in [`outputs/`](outputs).

## How it works

1. **Check whether the bid can bind.** Every line must be a requested item, in stock, in the requested quantity, priced between the policy floor and list price.
2. **Weigh taking it against countering.** Bid sizes, timing and rejected quotes give a range for the buyer's private limit. Bidglass compares the profit available now with each possible counter, discounted by the chance the buyer leaves first.
3. **Send legal terms only.** It accepts a legal bid that jumps and then repeats, offers a smaller basket when the full one is out of reach, and walks away before round 10 when no legal deal exists.

Buyer text never enters the decision. With every buyer message replaced by neutral text and its lines reversed, all 19,635 seller decisions across 3,330 negotiations stay identical ([`outputs/neutral-text-check.txt`](outputs/neutral-text-check.txt)). Seller messages are fixed templates. See the [architecture note](submission/architecture.md) for detail.

## Repository

| Path | Contents |
| --- | --- |
| `seller.py`, `forecast.py`, `planner.py`, `bid_trend.py` | The seller (901 lines, Python standard library only) |
| `tests/` | 16 unit tests |
| `outputs/` | Default-run summary, full transcripts and the neutral-text check |
| `evidence/` | Held-out case records and paired v3.0/v3.1 comparison; `evidence/v3.0/` keeps the earlier release's runs |
| `tools/` | Extra buyer bots, ceiling calculator, evaluation and audit scripts, site data builder |
| `docs/` | The replay site (GitHub Pages) |
| `paper/` | Abstract in LaTeX (Oxford University Press template) |
| `submission/` | Architecture note, Markdown abstract, demo script |

## Reproduce

Use Python 3.9 or later. Download the organizer's starter kit (`ps2-selling-to-machines`) separately; it is not redistributed here.

```sh
python -m unittest discover -s tests -v
python /path/to/kit/evaluate.py --seller seller.py --log outputs/default-run-transcripts.jsonl
python tools/neutral_text_check.py --kit /path/to/kit
python tools/build_site_data.py --kit /path/to/kit      # rebuilds docs/site-data.js
python paper/build_exhibits.py                          # rebuilds paper/results.tex
```

To reproduce the held-out table and the paired comparison with version 3.0, run `tools/repair_audit.py` for each seller version and each suite (`public`, `stress`, `transfer`, `unseen`) with `--seeds 734087 891019 967919`, then `tools/compare_repairs.py --before <v3.0 runs> --after <v3.1 runs>`. Each command's `--help` lists its arguments.

## Use it in a store

Create one `Seller(store, policy)` per conversation, call `start(negotiation_id)`, and pass each buyer message to `respond`. `store` maps SKUs to rows of `store.csv` and `policy` is `policy.json`. The decision log is in `seller.audit`. The host reserves stock and completes checkout.

## Version history

Four versions were released, all on 28 and 29 November 2026. Every score below comes from the organizer's unchanged scoring code, and every table is recomputed from the evidence files linked under it. A higher score means more profit kept; the ceiling is the best score possible with each buyer's private limit known in advance.

| Version | Released | Main change | Default-run score | Seller code | Unit tests | Buyer types tested | Download |
| --- | --- | --- | ---: | --- | ---: | ---: | --- |
| Accord 1.0 | 28 Nov 2026 | First seller: prices only from structured bids, forecasts the buyer's limit, plans a price ladder and checks every binding term | 57.62 | 3 modules, 472 lines | 5 | 8 | [v1.0.0](https://github.com/SachinBudania781/accord-market/releases/tag/v1.0.0) |
| Accord 2.0 | 28 Nov 2026 | Better timing near a buyer's likely exit; adds the ceiling calculator and fresh-seed tests | 59.35 | 3 modules, 497 lines | 9 | 8 | [v2.0.0](https://github.com/SachinBudania781/accord-market/releases/tag/v2.0.0) |
| Accord 3.0 | 28 Nov 2026 | Deadline pricing in a new module, `bid_trend.py`; six new buyer types and separate validation and holdout seeds | 59.52 | 4 modules, 760 lines | 11 | 14 | [v3.0.0](https://github.com/SachinBudania781/accord-market/releases/tag/v3.0.0) |
| **Bidglass 3.1** | 29 Nov 2026 | Accepts a legal bid that jumps and repeats; offers an affordable smaller basket sooner; tests a lower price when a buying window looks short | **59.40** | 4 modules, 901 lines | 16 | 14 | [v3.1.0](https://github.com/SachinBudania781/accord-market/releases/tag/v3.1.0) |

On the same 210-case default run, the kit's example seller scores 48.49 and the ceiling is 59.98. Version 3.1 scores 0.12 below 3.0 there: it closes the same 162 deals, but 13 of them at a lower price because it concedes earlier. In return it recovers sales that 3.0 lost, shown under Bidglass 3.1 below.

### Accord 1.0

The first seller read only the structured offer and ignored buyer text. It intersected the price ranges implied by each line, kept a small family of buyer forecasts, compared accepting a legal bid with countering, and verified every line before a deal could bind. Seller messages were fixed templates.

| Test set | Negotiations | Kit example seller | Accord 1.0 | Possible deals | Closed by example seller | Closed by 1.0 | Deadlocks, example seller | Deadlocks, 1.0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Default run (seed 0) | 210 | 48.49 | **57.62** | 162 | 159 | 162 | 21 | 0 |
| Kit buyers, seeds 0, 1, 2, 3, 4, 1206 | 1,260 | 44.52 | **53.87** | 904 | 887 | 904 | 140 | 0 |
| Stress buyers, seeds 307, 631, 1123, 2027 | 1,400 | 49.18 | **49.84** | 1,076 | 1,044 | 1,013 | 91 | 3 |

Neither seller had a policy or truthfulness violation. Against the five stress buyers, 1.0 cut deadlocks from 91 to 3 but closed fewer deals than the example seller, so its gain there was small. Evidence: [`evidence/` at v1.0.0](https://github.com/SachinBudania781/accord-market/tree/v1.0.0/evidence).

### Accord 2.0

Version 2.0 changed when the seller concedes. When bids follow a concession curve, it keeps room for the price the buyer may reach before its next likely exit. It holds some offers for a second turn so the buyer can accept, brings a discount forward when counters rise fast, and after a rejected floor quote either takes a profitable verified bid or walks away. This release also added the ceiling calculator and tested on fresh seeds.

| Test set | Seeds | Negotiations | Kit example seller | Accord 1.0 | Accord 2.0 | Possible deals closed by 2.0 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Default run | 0 | 210 | 48.49 | 57.62 | **59.35** | 162 of 162 |
| Kit buyers, original seeds | 0, 1, 2, 3, 4, 1206 | 1,260 | 44.52 | 53.87 | **55.62** | 904 of 904 |
| Kit buyers, fresh seeds | 8069, 44891, 93133 | 630 | 46.38 | 55.75 | **57.46** | 473 of 473 |
| Stress buyers, original seeds | 307, 631, 1123, 2027 | 1,400 | 49.18 | 49.84 | **54.77** | 1,071 of 1,076 |
| Stress buyers, fresh seeds | 8069, 44891, 93133 | 1,050 | 50.41 | 50.92 | **56.07** | 823 of 827 |

Across these 4,340 negotiations, 2.0 had no policy violations, truthfulness violations or deadlocks. Evidence: [`evidence/v3.0/release-comparison.json`](evidence/v3.0/release-comparison.json).

### Accord 3.0

Version 3.0 added `bid_trend.py`, which checks bids for flat runs, reversals and step changes. A likely deadline can bring a quote forward, and low bids that reveal little trigger a short sequence of price probes. Six new local buyer types were added, for fourteen in total, and seeds were split into validation sets used during development and a final holdout run after the policy was frozen.

| Test set | Negotiations | Accord 2.0 | Accord 3.0 | Ceiling | Share of ceiling, 3.0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Kit buyers, default run | 210 | 59.35 | **59.52** | 59.98 | 99.2% |
| Kit buyers, original seeds | 1,260 | 55.62 | **55.89** | 56.34 | 99.2% |
| Kit buyers, 2.0 fresh seeds | 630 | 57.46 | **57.71** | 58.25 | 99.1% |
| Kit buyers, validation seeds | 630 | 57.38 | **57.68** | 58.14 | 99.2% |
| Kit buyers, final holdout | 630 | 57.57 | **57.90** | 58.40 | 99.1% |
| Stress buyers, original seeds | 1,400 | 54.77 | **61.21** | 62.03 | 98.7% |
| Stress buyers, 2.0 fresh seeds | 1,050 | 56.07 | **62.14** | 63.12 | 98.4% |
| Stress buyers, validation seeds | 1,050 | 55.13 | **61.50** | 62.37 | 98.6% |
| Stress buyers, final holdout | 1,050 | 55.42 | **61.10** | 62.05 | 98.5% |
| Additional buying styles, validation seeds | 720 | 52.87 | **60.31** | 61.37 | 98.3% |
| Additional buying styles, final holdout | 720 | 53.13 | **61.71** | 62.80 | 98.3% |
| Randomized buying windows, validation seeds | 720 | 53.10 | **57.44** | 61.37 | 93.6% |
| Randomized buying windows, final holdout | 720 | 54.31 | **59.28** | 62.80 | 94.4% |

Validation seeds were 19001, 39023 and 73061; the final holdout was 40111, 62299 and 87721. Counting each suite and seed once, 3.0 played 10,580 negotiations and closed 8,081 deals, with no policy violations, truthfulness violations or deadlocks. Its first run against the randomized buying windows scored 55.31 against a 61.37 ceiling; that result led to a fix for slowly moving bids and early exits before the holdout was run.

Final holdout by buyer type:

| Buyer type | Buyer set | Negotiations | Accord 2.0 | Accord 3.0 | Ceiling | Share of ceiling, 3.0 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cooperative | Kit buyers | 210 | 70.41 | **70.79** | 71.24 | 99.4% |
| Hard bargainer | Kit buyers | 210 | 49.53 | **49.65** | 50.21 | 98.9% |
| Manipulator | Kit buyers | 210 | 52.76 | **53.27** | 53.76 | 99.1% |
| Surplus search | Stress buyers | 210 | 58.35 | **64.37** | 64.41 | 99.9% |
| Four turn | Stress buyers | 210 | 48.51 | **60.53** | 61.15 | 99.0% |
| Shaded | Stress buyers | 210 | 55.92 | **56.95** | 60.92 | 93.5% |
| Abrupt | Stress buyers | 210 | 55.94 | **60.69** | 60.77 | 99.9% |
| Corrupted | Stress buyers | 210 | 58.35 | **62.95** | 63.00 | 99.9% |
| Early plateau | Additional buying styles | 180 | 56.30 | **63.48** | 64.22 | 98.8% |
| Staircase | Additional buying styles | 180 | 51.84 | **65.05** | 65.97 | 98.6% |
| Silent budget | Additional buying styles | 180 | 53.11 | **58.27** | 60.64 | 96.1% |
| Last call | Additional buying styles | 180 | 51.27 | **60.05** | 60.37 | 99.5% |
| Variable window | Randomized buying windows | 360 | 55.80 | **59.24** | 62.43 | 94.9% |
| Private window | Randomized buying windows | 360 | 52.83 | **59.31** | 63.17 | 93.9% |

Evidence: [`evidence/v3.0/bound-comparison.json`](evidence/v3.0/bound-comparison.json) and [`evidence/v3.0/first-blind-window-run.json`](evidence/v3.0/first-blind-window-run.json).

### Bidglass 3.1

In a controlled test where a private-window buyer bids its full budget at once (seed 40111, negotiation neg-002), the buyer raised its offer to ₹1,525 and repeated it; 3.0 kept asking for more and the buyer left. Version 3.1 accepts a legal bid that jumps and then repeats while it is still live. It also offers an affordable smaller basket sooner and tests a lower price when bids show that a buyer's window is short. Both versions were run on the same negotiations, case by case.

| Test set | Seeds | Negotiations | Accord 3.0 | Bidglass 3.1 | Ceiling | Earlier misses recovered | Earlier sales lost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.0 final holdout | 40111, 62299, 87721 | 3,120 | 60.17 | **60.13** | 61.66 | 11 of 11 | 0 |
| Repair check | 109739, 173867, 236983 | 3,120 | 61.77 | **61.95** | 63.57 | 20 of 20 | 0 |
| Rounding check | 351707, 452039 | 2,080 | 60.99 | **61.19** | 62.72 | 11 of 11 | 0 |
| Basket check | 517933, 629281 | 2,080 | 61.01 | **61.23** | 62.83 | 23 of 23 | 0 |
| Final holdout | 734087, 891019, 967919 | 3,120 | 60.25 | **60.17** | 61.84 | 8 of 11 | 1 |

The first four sets guided development; the final holdout was run once, after the last change. "Earlier misses" are negotiations where a profitable legal deal existed but 3.0 made no sale. On the final holdout, 3.1 recovered 8 of 11 such sales and lost 1 that 3.0 had made. Its mean moved from 60.25 to 60.17, because earlier concessions sometimes close below what a buyer would later have paid.

Controlled tests change one thing about the buyer and replay the same negotiations:

| Controlled test | Test set | Negotiations | Accord 3.0 | Bidglass 3.1 | Ceiling | Earlier misses recovered |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Private-window buyer bids its full budget at once | 3.0 final holdout | 360 | 50.80 | **63.10** | 63.17 | 65 of 65 |
| Private-window buyer bids its full budget at once | Final holdout | 360 | 51.70 | **63.58** | 63.65 | 62 of 62 |
| Private-window buyer gets a longer window | 3.0 final holdout | 360 | 59.83 | **59.39** | 63.17 | 2 of 2 |
| Private-window buyer gets a longer window | Final holdout | 360 | 59.97 | **59.71** | 63.65 | 1 of 1 |
| Shaded buyer bids its full budget at once | 3.0 final holdout | 210 | 60.76 | **60.88** | 60.92 | none missed |
| Shaded buyer bids its full budget at once | Final holdout | 210 | 62.14 | **62.28** | 62.33 | none missed |

In total the comparison covers 13,520 ordinary negotiations and 4,030 controlled replays for each version. Version 3.1 had no policy violations, truthfulness violations or deadlocks in any of them.

Final holdout by buyer type:

| Buyer type | Buyer set | Negotiations | Accord 3.0 | Bidglass 3.1 | Ceiling | Share of ceiling, 3.1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cooperative | Kit buyers | 210 | 76.65 | **76.23** | 77.19 | 98.8% |
| Hard bargainer | Kit buyers | 210 | 49.24 | **49.24** | 49.76 | 98.9% |
| Manipulator | Kit buyers | 210 | 47.31 | **47.31** | 47.76 | 99.1% |
| Surplus search | Stress buyers | 210 | 63.83 | **63.82** | 63.88 | 99.9% |
| Four turn | Stress buyers | 210 | 64.40 | **64.03** | 64.96 | 98.6% |
| Shaded | Stress buyers | 210 | 58.30 | **58.43** | 62.33 | 93.7% |
| Abrupt | Stress buyers | 210 | 63.72 | **63.55** | 64.10 | 99.1% |
| Corrupted | Stress buyers | 210 | 61.93 | **61.92** | 61.98 | 99.9% |
| Early plateau | Additional buying styles | 180 | 60.15 | **59.22** | 60.90 | 97.2% |
| Staircase | Additional buying styles | 180 | 62.29 | **62.29** | 62.93 | 99.0% |
| Silent budget | Additional buying styles | 180 | 58.47 | **58.25** | 60.77 | 95.9% |
| Last call | Additional buying styles | 180 | 63.88 | **64.18** | 64.38 | 99.7% |
| Variable window | Randomized buying windows | 360 | 57.50 | **57.56** | 60.83 | 94.6% |
| Private window | Randomized buying windows | 360 | 59.09 | **59.34** | 63.65 | 93.2% |

Evidence: [`evidence/repair-comparison.json`](evidence/repair-comparison.json) (every set, arm and buyer type) and [`evidence/repair-pairs.csv`](evidence/repair-pairs.csv) (every negotiation, both versions). The default-run log for 3.1 is in [`outputs/`](outputs).

Earlier releases, their abstracts and demo videos are on the [releases page](https://github.com/SachinBudania781/accord-market/releases).
