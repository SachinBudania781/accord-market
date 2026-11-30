# Bidglass architecture note

Bidglass chooses an action from the structured offer history, then verifies the exact terms before they can bind. The buyer's free text never enters the decision path.

| Stage | Input | Output | Code |
| --- | --- | --- | --- |
| Basket and ledger | Request, catalogue, policy | Stock-capped basket with list total, cost, legal floor and last quote | `seller.py` |
| Bid observation | Comparable structured lines, previous rejection | Interval for the buyer's price share, with its round | `seller.py` |
| Buyer forecast | Intervals, timing, rejected quotes | Weighted concession paths and possible private limits | `forecast.py`, `bid_trend.py` |
| Price planner | Forecasts, current legal bid, rounds left | Accept, quote the next step of a price ladder, offer a smaller basket, or walk away | `planner.py` |
| Off-model guard | Structured moves no fitted buyer makes | A minimum concession pace and a round-10 accept | `seller.py` |
| Policy check | Exact lines of a bid or quote | Verified, or the first failing rule | `seller.py` |
| Audit log | Action, reason and candidate values | One record per turn in `seller.audit` | `seller.py` |

**Inference.** Each structured unit price is divided by its list price, and the ranges are intersected across items, allowing for bids rounded to ₹1 or ₹10. Candidate concession curves bound the buyer's opening and eventual limit. The seller also checks for flat bids, step changes and signs of a short buying window. Estimates use only bids, their timing and the seller's own earlier quotes. Curve shapes were calibrated on local simulations.

**Decision.** The planner compares accepting a legal bid now with each candidate counter, discounted by the chance the buyer leaves first. A legal bid that jumps and then repeats is accepted while it is live (new in 3.1). When only part of the basket is affordable before the buyer's window closes, legal subsets are compared and the most profitable affordable one is offered. If no legal price is likely to be accepted, the seller walks away before the round limit, so it never deadlocks.

**Off-model guard (new in 3.2).** LLM buyers may not behave like the simulations the forecast was calibrated on. The seller watches for four structured signs that none of the fourteen fitted buyer types show: a counter with no priced lines, a line or unit dropped by the buyer, an opening below a third of list price, and a bid more than 6 points of list below the buyer's best earlier bid. After one appears, each quote must close at least 65% of the gap to the higher of the floor and the best bid, and round 10 accepts any legal bid. A new structured request mid-way, such as a swap, replaces the basket. The guard never fired with the fourteen earlier buyer types, so their results are unchanged; against eight LLM-style scripted buyers it raised the score from 24.55 to 32.71 (ceiling 60.05). Buyers that look normal and then leave early remain the weak case.

**Binding gate.** A bid or quote binds only if every line names a unique catalogue SKU, a whole positive quantity no larger than stock or the original request, and a finite price between the policy floor and list price. The floor is the higher of the category margin and the maximum discount. Only the buyer's current priced bid can be accepted. Seller messages are fixed templates that state no prices, stock levels or deadlines, so they cannot be untruthful.

**Text independence.** `tools/neutral_text_check.py` replays 3,330 negotiations with every buyer message replaced by neutral text and its lines reversed. All 19,635 seller decisions are identical, and so are all 4,114 in 720 LLM-style negotiations. See `outputs/neutral-text-check.txt`. Text is ignored on purpose: only priced lines can bind, so a real swap, quantity change or budget must reach the lines, while a price stated only in words cannot be checked and is what manipulative buyers fake.

**Operations.** Python standard library only, one `Seller(store, policy)` instance per conversation, about 23 ms of CPU time per negotiation on one 2.1 GHz core. The host supplies the catalogue and policy, reserves stock and completes checkout.
