# Accord

Accord is a seller agent for Techfest's **AgentX Challenge 2: Selling to Machines**. It negotiates over price and quantities, compares each legal bid with the expected value of countering, and records the evidence behind its decision. The seller runs offline with the Python standard library.

[Open the interactive replay](https://sachinbudania781.github.io/accord-market/) · [Release 2.0 and three-minute demo](https://github.com/SachinBudania781/accord-market/releases/tag/v2.0.0)

## Results

| Suite | Negotiations | Kit baseline | Accord 1.0 | Accord 2.0 |
| --- | ---: | ---: | ---: | ---: |
| Official default, seed 0 | 210 | 48.49 | 57.62 | **59.35** |
| Official public, six original seeds including seed 0 | 1,260 | 44.52 | 53.87 | **55.62** |
| Independent stress, four original seeds | 1,400 | 49.18 | 49.84 | **54.77** |
| Official public, three fresh seeds | 630 | 46.38 | 55.75 | **57.46** |
| Independent stress, three fresh seeds | 1,050 | 50.41 | 50.92 | **56.07** |

Across 4,340 negotiations, Accord 2.0 recorded zero policy violations, truthfulness violations or deadlocks. It closed all 1,377 feasible public deals and 1,894 of 1,903 feasible stress deals. The fresh seeds use the same buyer families with new baskets and private limits. The hidden LLM buyers remain unmeasured. [Per-seed comparisons](evidence/release-comparison.json) · [Default transcripts](evidence/public-transcripts.jsonl)

**Why the default score tops out near 60.** Each negotiation earns a fraction of the original basket's list-price profit. An offline calculation gives the seller each public buyer's private spending limit, tries every legal sub-basket and grants perfect timing. It allows both the extra rupee on seller quotes and upward rounding of buyer bids. Even under those optimistic conditions, 48 of 210 cases cannot yield a profitable sale. The resulting upper bound is 59.983 points. Accord's measured score is 59.349 points, or 98.94% of that bound. The seller has no access to private limits. [Bound calculation](tools/score_bound.py) · [Results by seed](evidence/public-upper-bound.json)

## What changes the price

1. **Read the structured bid.** Ignore message text and inspect comparable catalogue lines. Where several lines imply the same rounded price share, intersect their intervals. A bundle can therefore provide a sharper estimate than any one line alone.
2. **Update the range of plausible buyer behavior.** Intersect the bid evidence with concession trajectories and recent rejections. Keep alternative forecasts in play for buyers whose stated bids trail their willingness to pay.
3. **Compare three actions.** When rounded bids support a concession curve, reserve room for the price the buyer may reach before its next likely exit. For irregular bids, hold selected offers for a second turn so a buyer can accept the current price. A rapidly rising counter can bring a discount forward. After a rejected floor quote in that fallback, the seller settles a profitable verified final bid or walks away.
4. **Verify binding terms.** Recheck each line from the store and policy, reject duplicate SKUs, and bind only to the actual current bid. Seller text comes from fixed, claim-free templates. The replay shows the action, verification status, and modeled alternatives for each turn.

See the [architecture note](submission/architecture.md), [abstract](submission/abstract.md), and [agent card](agent-card.json).

## Run it

Extract the challenge organizer's starter kit separately. `seller.py`, `forecast.py`, and `planner.py` should stay together. From the project directory, with Python 3.9 or later:

```sh
python -m unittest discover -s tests -v
python tools/evaluate_accord.py --kit /path/to/starter-kit --seeds 0 1 2 3 4 1206
python tools/evaluate_accord.py --kit /path/to/starter-kit --mode stress --count 350 --seeds 307 631 1123 2027
python tools/score_bound.py --kit /path/to/starter-kit --seeds 0 1 2 3 4 1206 8069 44891 93133
python tools/build_replay.py --kit /path/to/starter-kit
```

The wrapper uses the organizers' original `evaluate.run`, `score_one` and `summarise`. It loads the baseline directly to avoid a Windows drive-letter parsing bug in the kit's command-line loader. The kit is an external input. The replay also works locally by opening `docs/index.html`.

To reproduce the fresh comparisons, replace the seed list with `8069 44891 93133` and specify a separate `--output` directory. To score the earlier seller on the same scenarios, add `--seller-directory` pointing at an extracted copy of release 1.0.

The seller implements `Seller(store, policy)`, `start(negotiation_id)`, and `respond(message)`. Instantiate a seller per concurrent session and call `start` before reusing it. For a server integration, the caller supplies catalogue and policy data and owns inventory reservation, persistence, and order fulfillment. `seller.audit` contains an in-memory decision record for the current session.

The code uses a small, weighted family of buyer forecasts and a discrete search over price ladders. Forecast weights and candidate scores are estimates used in the decision, and the method can lose margin or trades when the buyer changes its timing. The stress group is a set of local buyer policies, including a surplus-search agent, with no live LLM calls.
