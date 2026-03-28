from calculator_6deck_fast import initial_deck as id6, ev_play as ev6, deck_remove as dr6, ev_stand as es6, get_hand_total as gh6
from calculator_8deck_fast import initial_deck as id8, ev_play as ev8, deck_remove as dr8, ev_stand as es8, get_hand_total as gh8
from calculator import ev_play as evi, ev_stand as esi, get_hand_total as ghi

print("Calculating EV for 10 vs 7 with 4 cards (specifically 2,2,3,3) in 6 Decks and 8 Decks...")

hand = (1, 1, 2, 2) # '2' is 1, '3' is 2
up = '7'
up_idx = 6 # '7' is index 6

def manual_ev(id_f, ev_f, dr_f, es_f, gh_f):
    deck = dr_f(id_f(), hand + (up_idx,))
    d_size = sum(deck)
    
    h_ev = 0.0
    for i in range(10):
        if deck[i] == 0: continue
        prob = deck[i] / d_size
        n_deck = deck[:i] + (deck[i]-1,) + deck[i+1:]
        sub, _ = ev_f(hand + (i,), up_idx, 0, n_deck)
        h_ev += prob * sub
        
    d_ev = 0.0
    for i in range(10):
        if deck[i] == 0: continue
        prob = deck[i] / d_size
        n_deck = deck[:i] + (deck[i]-1,) + deck[i+1:]
        n_hand = hand + (i,)
        val_new, _ = gh_f(n_hand)
        if val_new > 21: d_ev += prob * (-2.0)
        else:
            s_ev = es_f(n_hand, up_idx, 0, n_deck, is_doubled=True)
            d_ev += prob * max(s_ev * 2.0, -1.0)
            
    return h_ev, d_ev

h6, d6 = manual_ev(id6, ev6, dr6, es6, gh6)
h8, d8 = manual_ev(id8, ev8, dr8, es8, gh8)

RANKS_I = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q']
hand_i = ('2', '2', '3', '3')
hi_ev = 0.0
di_ev = 0.0
for c in RANKS_I:
    prob = 1/12.0
    sub, _ = evi(hand_i + (c,), up, 0)
    hi_ev += prob * sub
    
    n_hand = hand_i + (c,)
    val_new, _ = ghi(n_hand)
    if val_new > 21: di_ev += prob * (-2.0)
    else:
        s_ev = esi(n_hand, up, 0, is_doubled=True)
        di_ev += prob * max(s_ev * 2.0, -1.0)

print("\n--- 6-Deck Shoe ---")
print(f"Hit EV:    {h6:+.5f}")
print(f"Double EV: {d6:+.5f}")

print("\n--- 8-Deck Shoe ---")
print(f"Hit EV:    {h8:+.5f}")
print(f"Double EV: {d8:+.5f}")

print("\n--- Infinite Deck ---")
print(f"Hit EV:    {hi_ev:+.5f}")
print(f"Double EV: {di_ev:+.5f}")
