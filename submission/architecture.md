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

**Inference.** A unit price rounded to a quantum of `q` implies a range of roughly `q/2` on either side. Dividing by list price turns it into a share interval. Intersections yield a bundle observation. For each candidate deadline and curve shape, predicted share is linear in the opening share and eventual reservation. Intersecting each observation's two inequalities clips a polygon of feasible parameters. A second family covers noisy and shaded bids. Recent rejected quotes constrain the forecasts.

**Decision.** The planner compares a verified bid with the expected profit of countering, accounting for early exits and deadlocks. When a rounded bid sequence fits a curve, a forecast at the next likely exit limits premature markdowns. For irregular bids, selected prices hold for a second turn. Rapidly rising bids can bring forward a concession. After an irregular bidder rejects the floor, the seller can accept a verified final bid or walk. Repeating a bundle quote preserves every unit price exactly.

**Binding gate.** Verify known unique SKUs, positive whole quantities, demand and stock bounds, and finite prices within list, discount and category margin limits. Check the entire bid before accepting it. The seller will not accept an earlier bid after an unpriced turn. Outbound dialogue uses three fixed templates.

**Operating scope.** Business rules and catalogue are supplied by the host. Each active conversation has its own session. Driver software must reserve live inventory and perform checkout if the seller is used in a store. The published replay uses generated evaluation records.
