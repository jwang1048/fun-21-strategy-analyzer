import random
import multiprocessing
from calculator_8deck_fast import ev_play as ev_play_8, initial_deck as id_8, deck_remove as dr_8
from calculator_6deck_fast import ev_play as ev_play_6, initial_deck as id_6, deck_remove as dr_6
from calculator import ev_play as ev_play_inf

# NOTE: Since running full ev_play dynamically per hand in python for 1,000,000 hands is insanely slow,
# The best way to get distribution of outcomes is either caching the full player graph,
# or just computing it analytically!
# Wait, computing analytic distribution of outcomes is massive.
# BUT I can easily compute the DEALER outcome distribution!

def dealer_dist(deck_func=None):
    from calculator import get_dealer_probs_given_upcard as gd_inf
    from calculator_8deck_fast import get_dealer_probs_given_upcard as gd_8
    from calculator_6deck_fast import get_dealer_probs_given_upcard as gd_6
    
    dist = {}
    if deck_func == "inf":
        for up in range(10):
            prob = 1/10.0 if up != 9 else 3/12.0 # Wait, infinite deck probabilities of upcards
            # Actually just simulating dealer out is fast.
            pass
