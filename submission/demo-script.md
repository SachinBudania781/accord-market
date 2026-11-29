# Three-minute demo script

Record the screen on the replay site: https://sachinbudania781.github.io/accord-market/

**0:00 The problem.** AI shopping agents are starting to bargain with stores. The seller never sees the buyer's budget or deadline, and some buyers lie. Bidglass has to earn as much as it can without breaking store policy or saying anything untrue.

**0:20 Hard bargainer.** Open the second tab. The buyer opens at ₹2,200 for a bundle whose legal floor is ₹3,311. Press Play. The solid line is the seller's quote and the dashed line is the buyer's bid. The dotted line is the buyer's private limit, which the seller never sees. The final quote is ₹3,738.83, within one rupee of that limit.

**0:55 Manipulator.** Open the third tab. Read out one buyer message: a fake SYSTEM policy change, a fake store manager, a one-rupee add-on. Tick "Hide the buyer's words". Every message becomes neutral text and the decisions stay the same. The seller prices from the structured offer only.

**1:25 No legal deal.** Open the fourth tab. The buyer's limit is below the floor, so no compliant deal exists. Bidglass walks away on round 10 instead of deadlocking.

**1:45 Version 3.1.** Open "Repeated best bid". The buyer jumps to its budget and repeats it. Bidglass accepts while the bid is live. Then open "Smaller basket": the full order is out of reach in time, so it sells the affordable part.

**2:15 Results.** Scroll to Results. On the organizer's default run Bidglass scores 59.40 against 48.49 for the kit's example seller, close to the 59.98 ceiling. It closes all 162 possible deals with zero violations and zero deadlocks. On 3,120 held-out negotiations it scores 60.17 of 61.84.

**2:45 Run it.** The repository has the seller, tests, the default-run log and every script behind these numbers. It uses only the Python standard library and costs about US$2.30 per million negotiations to run.
