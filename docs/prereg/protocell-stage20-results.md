# protocell-stage20: results

marked: 2026-12-26 15:30 UTC
predictions: stage20-guesses.md sha256 719511a4113d5275587cbca29f0b0209a1d2006bd9d2ba6a82646eeaee3bd9d2
outputs: /home/michael/Documents/dev/protocell-s20/docs/data/stage20/read.log

## Marks (written by loop.py, do not edit)

### G1 guess p=85
status: held
value: 0.277   test: grown_less_what_it_began_as >= 0.05   control 0.0332
cause: 

### G2 guess p=75
status: held
value: 0.2695   test: bolted_less_what_it_began_as >= 0.03   control -0.0239
cause: 

### G3 guess p=85
status: held
value: 0.0441   test: low_end_of_twin_less_what_it_began_as > 0   control -0.0113
cause: 

### G4 guess p=75
status: held
value: 0.0005   test: low_end_of_grown_less_bolted > 0   control -0.0099
cause: 

### G5 guess p=65
status: failed
value: -0.0229   test: lowest_of_the_three_low_ends > 0   control -0.0242
cause: world - nothing in the body had to change to hide, so there was no new swimmer for a keeper to fit: the bolted one's keeper does as well or better on either

### G6 guess p=85
status: held
value: 0.443   test: what_holding_it_still_costs >= 0.05   control -0.0051
cause: 

### G7 guess p=65
status: failed
value: 0.997   test: dial_within_400_R_over_dial_beyond_1000_R <= 0.8   control 1
cause: world - it does slow down near the hunter, from 7.7 R a tick to 3.4, but with its valves and its swimmer; its dial stands at 1.15 near and far. The bolted one, whose swimmer cannot change, does it with the dial (0.38 near, 1.03 far)

### G8 guess p=55
status: held
value: 0.5789   test: grown_score >= 0.42   control 0.3019
cause: 

### G9 guess p=55
status: not severe
value: 0.2234   test: worth_after_evolving_less_worth_before > 0.02   the control also passes (0.0212): scored as a design failure
cause: design - the control passed the test too

## Looks (a look has no status)

### L1 look
claim: growing together beats bolting on when the finished part itself has to change, and only then: it won where the swimmer had to become faster or be remade for a dial (D148, D150, D153), and was level or behind where only the keeper had something to learn (D143, this stage)
promote: yes

### L2 look
claim: what the two learned is partly fitted to the hunter they met: none of six hunters can live on them, but two they had never met catch about a quarter of them
promote: no

## Prose

The outcome in full is `docs/prereg/stage20.md` §10. Of nine guesses six held, two failed and one is void: for G9 my control was a coin on differences so
large (0.22 a pool) that it strayed past the mark by chance (0.0212 against 0.02). The interval says what the guess could not: +0.223 [+0.204, +0.243].

G4 held by its letter and no further. On the 100 judging pools the grown one is ahead by 0.007 [+0.000, +0.016]; on the 1,000 other pools of this stage it is
behind, by 0.015 [0.011, 0.019]. The mark stands as the script wrote it. What it was meant to say, that growing together wins again, is not so.
