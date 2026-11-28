# Accord Seller Architecture

Accord uses structured negotiation evidence to choose an action, then verifies the exact terms before they can bind. The buyer's text stays outside the seller's decision path.

| Stage | Input | Output |
| --- | --- | --- |
| Basket and ledger | Request, store catalogue, policy | Canonical stock-capped basket, list, cost, floor, active quote |
| Bid observation | Comparable structured lines and previous rejection | Price-share interval and timestamp |
| Buyer forecast | Intervals, timing, rejections | Weighted concession trajectories and private-budget alternatives |
| Price planner | Forecasts, current binding bid, rounds left | Accept, quote a monotone price ladder step, or walk |
| Policy certificate | Exact binding lines | Verified quantities and prices, or a policy reason |
| Replay | Action and evaluated candidates | Local audit record and browser replay |

**Inference.** Divide each structured unit price by its list price and intersect the ranges across comparable items. Candidate concession curves constrain the opening price and eventual limit to a polygon. For discounted opening bids the seller also fits a rising curve with a temporary markdown. Its reserve estimates depend only on bids, their timing and its own prior quotes. The curve shapes and deadlines are calibrated on local simulations.

**Decision.** A buyer who raises a bid in regular steps supplies different evidence from one who repeats a price. The seller compares accepting a legal bid with posting another quote, keeps room for late concessions and brings a quote forward when a short buying window is plausible. When there is support for only part of a basket at the deadline, it compares legal subsets. The online search enumerates up to 512 quantity combinations, then falls back to single-product baskets for larger requests. The offline oracle used in evaluation exhaustively enumerates the bounded test baskets.

**Binding gate.** Verify unique catalogue SKUs, positive whole quantities, demand, stock, finite prices, list caps, category margins and maximum discounts. Every outgoing quote passes the same checks. Only the current priced bid can be accepted. Fixed seller messages contain no extra factual claims.

**Operations.** Keep one instance per negotiation. The host supplies the catalogue and policy, reserves inventory and completes checkout. The public replay was reconstructed from evaluator logs and checked against a second run with neutral buyer wording and reversed item order.
