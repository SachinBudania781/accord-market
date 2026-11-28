# Accord Demo Transcript

**0:00 · The problem.** How much profit can a seller earn when the buyer hides its budget? On the default test, even a seller told every buyer’s spending limit in advance has an upper bound just below sixty points. Forty-eight of the two hundred and ten cases cannot yield a profitable legal sale.

**0:22 · Price intervals.** A rounded bid gives us a range. A buyer offers sixteen hundred for an item listed at two thousand, and twenty-four hundred for an item listed at three thousand. Their implied price shares overlap. Using both lines narrows the estimate. We track how this overlap moves from round to round. A buyer who waits and then raises a bid in steps gives different evidence from a buyer who steadily concedes.

**0:49 · Planner and gate.** Accord estimates what a shopper may pay before leaving. When the next bid is uncertain, it can try a price and learn from the response. It checks stock, quantities, discount and margin before a quote or acceptance can bind. A smaller basket can still be worth selling when the full order is unaffordable.

**1:15 · Negotiation replay.** Follow this recorded negotiation. The buyer asks for two products. One counter asks for more units than the store has in stock. Accord rejects that counter as a binding offer. It can still use comparable prices to decide what to quote. Switch to the neutral message. The price and the action stay the same. The final screen shows the amount that actually changed hands in the simulation.

**1:59 · Evidence.** We evaluated each buyer against its own ceiling. On the stress set where the previous seller scored fifty-six, the new policy passed sixty-two. Random buying windows posed a harder test. We recorded the first blind run, revised the early-exit decision, and scored both releases on three further seeds. The dashboard shows the raw scores and how far each buyer type fell below its ceiling. The hidden leaderboard is still unknown.

**2:33 · Run it.** Open the public replay to choose a negotiation, inspect the price and read the policy check. The repository has the seller, its tests, the evaluator commands and the per-seed results. The seller runs offline. A live store would supply inventory and checkout.
