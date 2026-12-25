# Stage 20's free look: what might a light-eater be given of its own?

study: protocell-stage20-look
written: 2026-12-25
seen: D147 to D153 and their data: the same questions asked of the hunter (stages 18 and 19), the light-eater 18121 and the hunter 19011 as they are. Of the light-eater with a nose, a hushed scent or a dial: only tests a few hundred ticks long.
searched: no: the claims are about this project's own cells
runs: experiments/stage20_traits.py --part look -> docs/data/stage20/traits/look.log

The owner's word (D154): a free look at what a few things of their own would be worth to the light-eaters against the hunter that lives on them
now, set by hand, before anything is paid for. The settings are in `experiments/stage20_traits.py`: a keener nose for the hunter; scent that comes
only of swimming; a dial on its speed, held still or turned up or down by how near the hunter smells; and some of them together. 96 pools
a setting (24 in each trained world, seed 7202, which nothing has used), on the searches' kernel. (Sealed twice, before anything was run: the
first named seed 2002, which stage 1 had used.)

It is a guide for a choice, not a result: one light-eater, one hunter that has not learned to meet it, and settings made by hand. The guesses
below are to learn how good my picture is. "The best" of a group is the setting of it that scores highest.

### G1 guess p=85
claim: with the best of the dials the hunter no longer makes a living
type: rate
test: hunter_lives_that_last_percent < 50
data: the 96 pools of the dial setting (held or turned) in which the light-eaters score highest
fresh: no light-eater with a dial has lived a whole life
null: the light-eater as it is, on the same 96 pools: keeps the pools, the luck and the hunter, takes the dial away
null_value: 96
new: open
if_fails: amend - speed for speed is then not what decides this contest, as D153 has it

### G2 guess p=85
claim: a dial is worth more to the light-eaters than a keener nose
type: rate
test: best_dial_less_best_nose > 0.05
data: the best of six dials and the best of three noses, 96 pools each
fresh: neither has lived a whole life against this hunter
null: the light-eater as it is on one half of the pools less itself on the other half: keeps everything but a difference
null_value: 0
new: open
if_fails: amend - warning would then matter more than speed

### G3 guess p=65
claim: with scent that comes only of swimming, stopping when the hunter is near is worth more than going on as today
type: rate
test: hiding_less_hushed_scent_alone > 0.05
data: the better of two hiding settings (stopping from 370 R or from 900 R) and the hushed scent alone, 96 pools each
fresh: no light-eater has lived a whole life with either
null: the same stopping by a light-eater that is smelled as ever, less the light-eater as it is: keeps the stopping, takes the hiding away
null_value: -0.03
new: open
if_fails: drop - hiding would not be a way out that a light-eater can take by stopping alone

### G4 guess p=75
claim: a dial that is turned up only when the hunter is near beats the best one held still
type: rate
test: best_turned_less_best_held > 0.03
data: the best of three turned dials and the best of three held ones, 96 pools each
fresh: neither has lived a whole life
null: the light-eater as it is on one half of the pools less itself on the other half
null_value: 0
new: open
if_fails: amend - then a light-eater's dial would become a setting too, as the hunters' did (D153)

### G5 guess p=55
claim: some setting gives the light-eaters more than two thirds of what they have with no hunter about
type: rate
test: best_score_of_all >= 0.40
data: the best of the 18 settings with something of its own, 96 pools
fresh: none of them has lived a whole life
null: the light-eater as it is, on the same pools
null_value: 0.11
new: open
if_fails: amend - being hunted at all costs more than any of these can win back
