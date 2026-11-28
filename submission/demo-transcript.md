# Accord Demo Transcript

**0:00 · The problem.** How much profit can an honest seller earn when a buyer hides its budget? Accord scored fifty-nine point three five on the default benchmark. Even with advance knowledge of every buyer's spending limit, the upper bound is fifty-nine point nine eight. Forty-eight cases cannot yield a profitable deal.

**0:22 · Price intervals.** A rounded bid is a range. If a buyer bids sixteen hundred for an item listed at two thousand, and twenty-four hundred for an item listed at three thousand, their implied price shares overlap. Taking the intersection yields a narrower range than using the first item alone. We compare how that range moves over time with candidate concession curves. Recent rejections narrow the possibilities, while a separate estimate allows for buyers whose bids understate what they would actually pay.

**0:49 · Planner and gate.** Cutting a price too soon gives away margin, even when a buyer is about to raise its bid. Accord estimates what the buyer might pay before leaving. When bids are irregular, it holds a quote long enough for the buyer to accept it. The policy gate checks prices, stock, and quantities before any trade can bind.

**1:15 · Negotiation replay.** This is a recorded two-product negotiation from the public kit. Follow the buyer's structured prices and the seller's quotes. One counter asks for more units than the store can sell. The gate rejects that entire counter as a binding deal. Comparable lines can still help estimate a price. Switch to a neutral buyer message and the same inputs yield the same quote. The deal closes at one thousand seven hundred thirty-two rupees.

**1:59 · Evidence.** We froze the pricing policy and compared both releases on three fresh seeds. Against the public buyers, Accord averaged fifty-seven point four six and closed every feasible deal. Against independent stress buyers it scored fifty-six point zero seven, up from fifty point nine two. It missed four feasible stress deals. Across both the fresh and original runs, we observed no policy violations, truth violations, or deadlocks. Hidden language model buyer performance is still unknown.

**2:33 · Run it.** Open the replay on GitHub Pages to switch scenarios and inspect the quote, the binding check, and the alternatives. The repository includes the standard-library seller, tests and generated logs. It uses no hosted inference. A store would connect its own inventory and checkout systems before taking real orders.
