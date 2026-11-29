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

## Earlier versions

Version 3.0 scored 59.52 on the default run. Version 3.1 accepts a legal bid that jumps and then repeats, chooses smaller baskets earlier and handles short buying windows better. When private-window buyers bid their full budget at once, 3.1 recovered all 62 held-out sales that 3.0 had lost (score 51.70 to 63.58, ceiling 63.65). On ordinary held-out negotiations the mean moved from 60.25 to 60.17, because earlier concessions sometimes close below what the buyer would later have paid. Case-by-case pairs are in [`evidence/repair-pairs.csv`](evidence/repair-pairs.csv). Earlier releases and their demo videos are on the [releases page](https://github.com/SachinBudania781/accord-market/releases).
