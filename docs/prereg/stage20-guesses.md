# Stage 20: guesses, sealed before any of its runs

study: protocell-stage20
written: 2026-12-26
seen: D147 to D154 and their data; this stage's step probes and yardsticks (docs/data/stage20/step-probe, yardsticks): the cell the arms begin as, unevolved, with its scent hushed and with its dial set by hand.
searched: no: the claims are about this project's own cells
runs: experiments/stage20_look.py --part read -> docs/data/stage20/read.log

The plan is `docs/prereg/stage20.md`. "Began as" is, for the two arms that can hide, the light-eater 18121 with its scent hushed, which has learned nothing; for the
third, 18121 as it is. Every measure is over the 100 judging pools on the reference, unless it says otherwise. The usual control is a coin: the same
differences, pool by pool, each with its sign drawn at random, which keeps how large they are and destroys which way they go.

### G1 guess p=85
claim: grown together to hide or run, the light-eater learns to do better than hiding does by itself
type: rate
test: grown_less_what_it_began_as >= 0.05
data: hide-grown 20011 and the cell it began as, the same 100 pools
fresh: no light-eater has been evolved with any of this
null: the coin: the same 100 differences with their signs drawn at random
null_value: 0
new: open
if_fails: drop - that a light-eater can learn to use what it was given

### G2 guess p=75
claim: so does the one whose keeper alone may learn
type: rate
test: bolted_less_what_it_began_as >= 0.03
data: hide-bolted 20021 and the cell it began as, the same 100 pools
fresh: no light-eater has been evolved with any of this
null: the coin
null_value: 0
new: open
if_fails: amend - the dial would then be worth nothing to the swimmer as it is, against what D154 found by hand

### G3 guess p=85
claim: the light-eater with nothing of its own gets better too
type: rate
test: low_end_of_twin_less_what_it_began_as > 0
data: twin-grown 20031 and 18121 as it is, the same 100 pools; the low end of the 95% interval
fresh: no light-eater has been evolved against this hunter
null: the coin; the low end of the interval of the same differences with random signs
null_value: -0.01
new: open
if_fails: amend - against a hunter this fast nothing would be left to learn without something of its own

### G4 guess p=75
claim: growing together is ahead of bolting on, for the fourth turn running
type: rate
test: low_end_of_grown_less_bolted > 0
data: hide-grown 20011 and hide-bolted 20021, the same 100 pools; the low end of the 95% interval
fresh: neither exists yet
null: the coin; the low end
null_value: -0.02
new: open
if_fails: drop - that growing together wins under these rules whenever the body has something to learn

### G5 guess p=65
claim: the grown one's swimmer and keeper fit one another: both of D150's marks hold
type: rate
test: lowest_of_the_three_low_ends > 0
data: the six swapped cells on 400 other pools (seed 7205), on the compiled pool
fresh: neither the cells nor the pools have been lived
null: the coin, on each of the three differences; the lowest of their low ends
null_value: -0.02
new: open
if_fails: amend - D150's fit would not be the rule for a light-eater grown together

### G6 guess p=85
claim: the grown one's keeper is at work from moment to moment: held still it is missed
type: rate
test: what_holding_it_still_costs >= 0.05
data: hide-grown 20011 as it is and with its dial and valves held at their averages, on 200 other pools (seed 7206)
fresh: neither the cell nor the pools have been lived
null: the hunter 19011 held the same way on the same pools, whose keeper is known to be a setting (D153)
null_value: 0.01
new: open
if_fails: drop - that having to choose between hiding and running keeps a second system at work

### G7 guess p=65
claim: it hides more than it runs: its dial stands lower when the hunter is near
type: rate
test: dial_within_400_R_over_dial_beyond_1000_R <= 0.8
data: hide-grown 20011's dial over the 100 pools
fresh: no dial has been evolved in a light-eater
null: the same ratio in the cell it began as, whose dial is at rest
null_value: 1
new: open
if_fails: amend - running, or a dial that is not turned, would then be what evolution makes of it

### G8 guess p=55
claim: it wins back three quarters of what it has with no hunter about
type: rate
test: grown_score >= 0.42
data: hide-grown 20011 over the 100 pools
fresh: it does not exist yet
null: the cell it began as, with its scent hushed, on the same pools
null_value: 0.29
new: open
if_fails: amend - being hunted would cost more than this much learning can win back

### G9 guess p=55
claim: something of its own is worth more to a light-eater that can evolve than to one that cannot
type: rate
test: worth_after_evolving_less_worth_before > 0.02
data: (hide-grown less twin-grown) less (hushed less as it is), the same 100 pools
fresh: neither champion exists yet
null: the coin
null_value: 0
new: open
if_fails: amend - what is given would then be worth what it is worth by itself, and learning adds as much without it
