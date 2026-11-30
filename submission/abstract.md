# Bidglass: a seller agent that bargains with AI buyers within store policy

Sachin Budania and Karthik Patni, Indian Institute of Technology Bombay

Figures are in the [PDF](../paper/Bidglass-abstract.pdf).

**Abstract.** AI shopping agents are starting to bargain with stores, and a store's seller must answer each offer without knowing the buyer's budget or deadline. Bidglass decides from the structured bids alone, checks every quote and acceptance against store policy, and walks away when no legal deal exists. On the organizer's 210-case default run it scored 59.40 points, against 48.49 for the kit's example seller and a perfect-information ceiling of 59.98. Across 3,120 held-out negotiations with fourteen buyer types it scored 60.17 of 61.84, with zero policy violations, truthfulness violations or deadlocks. It runs on the Python standard library at about US$2.30 per million negotiations.

## Problem

In AgentX Challenge 2 a buyer agent requests a basket and the two sides exchange offers for up to ten rounds. The buyer knows its private limit and how long it will stay; the seller knows only the catalogue and the store policy, which sets a floor for each product from its category margin and maximum discount. A deal scores the seller's profit as a share of the profit at list price. Selling below the floor, overselling, untrue claims and deadlocks are penalised, so every round the seller must judge whether the profit on the table beats what it might still win.

## Innovation

**Text-blind pricing.** Bidglass never reads the buyer's words. Prices come only from the structured offer, so fake budgets, competitor quotes and injected "SYSTEM" orders cannot change a decision. When every buyer message was replaced with neutral text and its lines reversed, all 19,635 seller decisions across 3,330 negotiations stayed identical.

**Bids as evidence.** Each priced line is divided by its list price and the ranges are intersected across items, allowing for rounding. Concession curves, flat or stepped bids and signs of a short buying window turn these intervals into a set of possible private limits.

**Profit-weighted timing.** A planner compares accepting the current legal bid with every counter on a finite price ladder, discounted by the chance that the buyer leaves first. A legal bid that jumps and then repeats is accepted while it is live, a smaller basket is offered when the full one is out of reach, and the seller walks away before the last round when no legal price is likely to be accepted.

## Build summary

Bidglass is 975 lines of Python in four modules (Table 1) using only the standard library. Every outgoing quote and acceptance passes a policy check of product, stock, requested quantity, list price and floor before it can bind, and seller messages are fixed templates that state no prices, stock levels or deadlines. The repository adds 22 unit tests, nineteen extra scripted buyer types, the ceiling calculator, an agent card and a web replay of real negotiations.

**Table 1.** Seller modules.

| Module | Role | Lines |
| --- | --- | ---: |
| `seller.py` | Basket, policy check, audit log | 398 |
| `forecast.py` | Buyer limit forecast | 183 |
| `planner.py` | Accept, counter or walk away | 152 |
| `bid_trend.py` | Step and short-window detection | 242 |

## Results

**Table 2.** Mean score and ceiling in points. No row had a policy or truthfulness violation; only the example seller deadlocked (21 times).

| Evaluation | Cases | Score | Ceiling | Share |
| --- | ---: | ---: | ---: | ---: |
| *Organizer's default run* |  |  |  |  |
| Bidglass | 210 | 59.40 | 59.98 | 99.0% |
| Kit example seller | 210 | 48.49 | 59.98 | 80.8% |
| *Held-out seeds* |  |  |  |  |
| Public buyer scenarios | 630 | 57.59 | 58.24 | 98.9% |
| Independent stress buyers | 1,050 | 62.35 | 63.45 | 98.3% |
| Additional buying styles | 720 | 60.99 | 62.24 | 98.0% |
| Randomized buying windows | 720 | 58.45 | 62.24 | 93.9% |
| All held-out | 3,120 | 60.17 | 61.84 | 97.3% |

Table 2 reports the organizer's default run, scored with the unchanged `evaluate.py`, and three held-out seeds. Each is compared with a ceiling: the score of a seller that knew every buyer's limit and had perfect timing. On the default run Bidglass reached 99.0% of the ceiling and closed all 162 negotiations where a compliant deal existed. Its lead over the example seller is largest against the hard bargainer and the manipulator (Figure 2a). On the held-out seeds most of the remaining gap comes from buyers that hide how much they can pay or when they will leave (Figure 2b).

Version 3.1 came from these measurements. When private-window buyers bid their full budget at once, version 3.0 lost 62 held-out sales by asking for more; 3.1 recovered all of them (51.70 to 63.58, ceiling 63.65). The ordinary held-out mean moved from 60.25 to 60.17, because earlier concessions sometimes close below what a buyer would later pay.

## Impact

The brief notes that sellers facing AI buyers accept below-cost deals, get anchored by fake budgets and deadlock. Bidglass rules out all three by construction: no quote can bind below the floor, buyer text never moves the price, and it leaves when no legal deal exists. On the default run it kept 77% of list-price profit on its deals, against 67% and 21 deadlocks for the example seller. A store adds it by supplying its catalogue and policy file. Decision logs support audits, and identical offer histories always receive identical replies.

## Cost estimate

Bidglass runs on CPU alone, with no GPU, model or network calls (Table 3).

**Table 3.** Running cost on one 2.1 GHz core. Lambda uses AWS's US East x86 rates (US$0.20 per million requests, US$0.0000166667 per GB-second) at 1,769 MB.

| Measure | Value |
| --- | ---: |
| CPU time per negotiation | about 23 ms |
| Negotiations per core-hour | about 150,000 |
| Peak memory of the process | under 25 MB |
| Lambda cost per million negotiations | US$2.30 |

## Limitations

All buyers tested here are scripted, and the hidden leaderboard uses LLM buyers. Against eight LLM-style scripted buyers (erratic or falling bids, broken counters, random walk-outs), an off-model guard raises Bidglass from 24.6 to 32.7 (ceiling 60.1) without changing any result above; buyers that bid normally but leave early remain its weakest case. Ignoring buyer text also leaves honest verbal information unused, though any binding change must still arrive as priced lines.
