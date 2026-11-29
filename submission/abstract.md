# Bidglass: a seller agent that bargains with AI buyers within store policy

Sachin Budania, Indian Institute of Technology Bombay

**Abstract.** AI shopping agents are starting to bargain with stores, and a seller must answer each offer without knowing the buyer's budget or deadline. Bidglass decides from the structured bids alone, checks every quote and acceptance against store policy, and walks away when no legal deal exists. On the organizer's 210-case default run it scored 59.40 points, against 48.49 for the kit's example seller and a perfect-information ceiling of 59.98. Across 3,120 held-out negotiations with fourteen buyer types it scored 60.17 of 61.84, with zero policy violations, truthfulness violations or deadlocks.

## Innovation

Bidglass never reads the buyer's words. Prices come only from the structured offer, so fake budgets, competitor quotes and injected "SYSTEM" orders cannot change a decision. Replacing every buyer message with neutral text left all 19,635 seller decisions unchanged across 3,330 negotiations. Each bid is treated as evidence about a private limit: Bidglass intersects price ranges across items, allows for rounding, fits concession curves and detects short buying windows. A planner compares accepting the current legal bid with each possible counter, weighted by the chance that the buyer leaves first, and can sell a smaller basket when the full one is out of reach.

## Build summary

Bidglass is 901 lines of Python using only the standard library. Every outgoing quote and acceptance must pass a check of stock, requested quantity, list price, category margin and maximum discount, and seller messages are fixed templates with no factual claims. The repository adds 16 unit tests, eleven extra scripted buyer types, an offline ceiling calculator, an agent card and a web replay of real negotiations.

| Evaluation | Cases | Score | Ceiling |
| --- | ---: | ---: | ---: |
| Default run, Bidglass 3.1 | 210 | 59.40 | 59.98 |
| Default run, kit example seller | 210 | 48.49 | 59.98 |
| Held-out seeds, fourteen buyer types | 3,120 | 60.17 | 61.84 |

Mean score in points. The ceiling knows each buyer's private limit and has perfect timing.

## Impact

The brief notes that sellers facing AI buyers accept below-cost deals, get anchored by fake budgets and deadlock. On the default run Bidglass closed all 162 negotiations where a compliant deal existed and kept 77% of list-price profit on its deals, against 67% and 21 deadlocks for the example seller. A store adds it by supplying its catalogue and policy file. Each decision is logged for audit, and identical offer histories receive identical replies. The hidden leaderboard uses LLM buyers, which may bid differently from the scripted buyers tested here.

## Cost estimate

Bidglass needs no GPU and makes no model or network calls. A negotiation uses about 23 ms of CPU time on one 2.1 GHz core, so one core handles about 150,000 negotiations an hour. At AWS Lambda's published US East x86 rates of US$0.20 per million requests and US$0.0000166667 per GB-second, billed at 1,769 MB (one vCPU), an eight-turn negotiation costs about US$0.0000023, or US$2.30 per million negotiations.
