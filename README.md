# Accord

Accord is a seller agent for Techfest's **AgentX Challenge 2: Selling to Machines**. It negotiates over price and quantities, compares each legal bid with the expected value of countering, and records the evidence behind its decision. The seller runs offline with the Python standard library.

[Open the interactive replay](https://sachinbudania781.github.io/accord-market/) · [Competition package and three-minute demo](https://github.com/SachinBudania781/accord-market/releases/tag/v1.0.0)

## Results

| Suite | Negotiations | Kit baseline | Accord | Accord policy / truth violations | Accord deadlocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Official default, seed 0 | 210 | 48.5 | **57.6** | 0 / 0 | 0 |
| Official public buyers, six seeds including seed 0 | 1,260 | 44.5 | **53.9** | 0 / 0 | 0 |
| Independent stress buyers, four seeds | 1,400 | 49.2 | **49.8** | 0 / 0 | 3 |

Accord closed all 904 feasible deals across the six public seeds. In the stress suite it closed 1,013 of 1,076 feasible deals versus 1,044 for the baseline. It cut stress deadlocks from 91 to 3, with a modest net improvement in the official scoring formula. Hidden LLM buyer results are unmeasured. The generated [public logs](evidence/public-transcripts.jsonl), [public metrics](evidence/public-benchmark.json) and [stress metrics](evidence/stress-benchmark.json) preserve the underlying results.

## What changes the price

1. **Read the structured bid.** Ignore message text and inspect comparable catalogue lines. Where several lines imply the same rounded price share, intersect their intervals. A bundle can therefore provide a sharper estimate than any one line alone.
2. **Update the range of plausible buyer behavior.** Intersect the bid evidence with concession trajectories and recent rejections. Keep alternative forecasts in play for buyers whose stated bids trail their willingness to pay.
3. **Compare three actions.** Take a fresh, legal bid if it beats the projected payoff of countering. Otherwise find a monotone offer, or walk when the final quote carries too much deadlock risk. A fallback concession corridor kicks in when rounded bids give weaker evidence.
4. **Verify binding terms.** Recheck each line from the store and policy, reject duplicate SKUs, and bind only to the actual current bid. Seller text comes from fixed, claim-free templates. The replay shows the action, verification status, and modeled alternatives for each turn.

See the [architecture note](submission/architecture.md), [abstract](submission/abstract.md), and [agent card](agent-card.json).

## Run it

Extract the challenge organizer's starter kit separately. `seller.py`, `forecast.py`, and `planner.py` should stay together. From the project directory, with Python 3.9 or later:

```sh
python -m unittest discover -s tests -v
python tools/evaluate_accord.py --kit /path/to/starter-kit --seeds 0 1 2 3 4 1206
python tools/evaluate_accord.py --kit /path/to/starter-kit --mode stress --count 350 --seeds 307 631 1123 2027
python tools/build_replay.py --kit /path/to/starter-kit
```

The wrapper uses the organizers' original `evaluate.run`, `score_one` and `summarise`. It loads the baseline directly to avoid a Windows drive-letter parsing bug in the kit's command-line loader. The kit is an external input. The replay also works locally by opening `docs/index.html`.

The seller implements `Seller(store, policy)`, `start(negotiation_id)`, and `respond(message)`. Instantiate a seller per concurrent session and call `start` before reusing it. For a server integration, the caller supplies catalogue and policy data and owns inventory reservation, persistence, and order fulfillment. `seller.audit` contains an in-memory decision record for the current session.

The code uses a small, weighted family of buyer forecasts and a discrete search over price ladders. Forecast weights and candidate scores are estimates used in the decision, and the method can lose margin or trades when the buyer changes its timing. The stress group is a set of local buyer policies, including a surplus-search agent, with no live LLM calls.
