# Accord Seller Agent

A buyer can bid far below what it will pay. A seller that accepts too quickly gives away profit. A seller that waits too long may lose the sale. Accord uses the sequence of structured offers and the time remaining to choose between taking a bid, quoting a price and walking away.

When a shopper quotes rounded prices on several items, the ranges of implied discounts can overlap. Accord uses that overlap to narrow the range of plausible prices. It tracks which concession curves still fit, accounts for missing prices, and looks for early discounts, plateaus or periodic jumps. When bids reveal little, the seller tries a sequence of prices. If a full basket is unaffordable, a smaller legal basket may still earn a profit.

Every binding offer passes a check against stock, demand, list price, discount and category margin. Prices are expressed to the nearest paisa or rounded down when a cap applies. A message with duplicate items or an unknown SKU cannot bind. Free text plays no part in setting the price. The replay lets a judge change the wording and inspect the resulting decision.

On the official default set, Accord earned 59.52 points against an optimistic ceiling of 59.98. The ceiling grants advance knowledge of the buyer’s limit and perfect timing for every legal sub-basket. On the prior 1,050-case stress set, the score rose from 56.07 to 62.14, against a ceiling of 63.12. Across 10,580 negotiations the seller recorded 0 policy violations, 0 truthfulness violations and 0 deadlocks.

The final holdout covers fourteen scripted buyer types, including two with randomized buying windows. Results range from 93.48% to 99.94% of each type’s ceiling. The hardest cases hide the budget or deadline. The organizers’ hidden LLM buyers remain unmeasured. The seller runs offline with the Python standard library.
