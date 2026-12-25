# protocell-stage20-look: results

marked: 2026-12-25 22:16 UTC
predictions: stage20-look.md sha256 dc17b31b7fc6548bff22b48cadb332918deafe1328d3cecbaefc1bf1e7839f49
outputs: /home/michael/Documents/dev/protocell-s20/docs/data/stage20/traits/look/look.log

## Marks (written by loop.py, do not edit)

### G1 guess p=85
status: held
value: 8.3333   test: hunter_lives_that_last_percent < 50   control 97.9167
cause: 

### G2 guess p=85
status: held
value: 0.0967   test: best_dial_less_best_nose > 0.05   control -0.0076
cause: 

### G3 guess p=65
status: held
value: 0.0638   test: hiding_less_hushed_scent_alone > 0.05   control -0.0477
cause: 

### G4 guess p=75
status: held
value: 0.0373   test: best_turned_less_best_held > 0.03   control -0.0076
cause: 

### G5 guess p=55
status: failed
value: 0.3709   test: best_score_of_all >= 0.40   control 0.1064
cause: world - being hunted still costs feeding time: 46% of the best setting's lives starve, and it reaches 0.371 of the 0.564 it has with no hunter about, just under two thirds

## Looks (a look has no status)

### L1 look
claim: scent that comes only of swimming starves this hunter by itself, whatever the light-eater does: 0% of its lives last, where 98% did
promote: yes

### L2 look
claim: a nose twice to eight times as keen is worth nothing to the light-eater as it is (-0.018 to -0.001)
promote: no

### L3 look
claim: run or hide, the light-eater pays for getting away in hunger: under every setting in which none of the hunter's lives last, 38% to 84% of its own starve
promote: no

## Prose

The table and what it means for the owner's choice are in `docs/decisions.md`, D154. The marks above are the script's, untouched but for the cause
of the one that failed. Four of five held, at stated odds of 85, 85, 65, 75 and 55 (the last is the one that failed).
