# Bidglass architecture note

Bidglass chooses an action from the structured offer history, then verifies the exact terms before they can bind. The buyer's free text never enters the decision path.

| Stage | Input | Output | Code |
| --- | --- | --- | --- |
| Basket and ledger | Request, catalogue, policy | Stock-capped basket with list total, cost, legal floor and last quote | `seller.py` |
| Bid observation | Comparable structured lines, previous rejection | Interval for the buyer's price share, with its round | `seller.py` |
| Buyer forecast | Intervals, timing, rejected quotes | Weighted concession paths and possible private limits | `forecast.py`, `bid_trend.py` |
| Price planner | Forecasts, current legal bid, rounds left | Accept, quote the next step of a price ladder, offer a smaller basket, or walk away | `planner.py` |
| Policy check | Exact lines of a bid or quote | Verified, or the first failing rule | `seller.py` |
| Audit log | Action, reason and candidate values | One record per turn in `seller.audit` | `seller.py` |

**Inference.** Each structured unit price is divided by its list price, and the ranges are intersected across items, allowing for bids rounded to ₹1 or ₹10. Candidate concession curves bound the buyer's opening and eventual limit. The seller also checks for flat bids, step changes and signs of a short buying window. Estimates use only bids, their timing and the seller's own earlier quotes. Curve shapes were calibrated on local simulations.

**Decision.** The planner compares accepting a legal bid now with each candidate counter, discounted by the chance the buyer leaves first. A legal bid that jumps and then repeats is accepted while it is live (new in 3.1). When only part of the basket is affordable before the buyer's window closes, legal subsets are compared and the most profitable affordable one is offered. If no legal price is likely to be accepted, the seller walks away before the round limit, so it never deadlocks.

**Binding gate.** A bid or quote binds only if every line names a unique catalogue SKU, a whole positive quantity no larger than stock or the original request, and a finite price between the policy floor and list price. The floor is the higher of the category margin and the maximum discount. Only the buyer's current priced bid can be accepted. Seller messages are fixed templates that state no prices, stock levels or deadlines, so they cannot be untruthful.

**Text independence.** `tools/neutral_text_check.py` replays 3,330 negotiations with every buyer message replaced by neutral text and its lines reversed. All 19,635 seller decisions are identical. See `outputs/neutral-text-check.txt`.

**Operations.** Python standard library only, one `Seller(store, policy)` instance per conversation, about 23 ms of CPU time per negotiation on one 2.1 GHz core. The host supplies the catalogue and policy, reserves stock and completes checkout.
