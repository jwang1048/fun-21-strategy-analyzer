"""
Compute the Fun 21 house edge for the "Low-Bust Dev Strategy v2".
Based on updated deviations from deviations.txt.
"""
from calculator_charts import (
    ev_stand, get_hand_total, initial_deck,
    RANKS, RANK_VALUES, get_dealer_probs_given_upcard, NUM_DECKS
)

# ── Chart tables ───────────────────────────────────────────────────────────────
# Columns: vs 2,3,4,5,6,7,8,9,T,A
UPCARD_COL = {1:0, 2:1, 3:2, 4:3, 5:4, 6:5, 7:6, 8:7, 9:8, 0:9}

# Hard totals: [vs2,vs3,vs4,vs5,vs6,vs7,vs8,vs9,vsT,vsA]
HARD = {
    5:  'H H H H H H H H H H'.split(),
    6:  'H H H H H H H H H H'.split(),
    7:  'H H H H H H H H H H'.split(),
    8:  'H H H H H H H H H H'.split(),
    9:  'H D D D D H H H H H'.split(),
    10: 'D D D D D D D D D H'.split(),  # Dev 3: double vs 10
    11: 'D D D D D D D D D D'.split(),
    12: 'S S S S S H H H H H'.split(),  # Dev 10: stand vs 2, 3
    13: 'S S S S S H H H H H'.split(),
    14: 'S S S S S H H H H H'.split(),
    15: 'S S S S S S S S H H'.split(),  # Dev 5: stand vs 2-9
    16: 'S S S S S S S S S H'.split(),  # Dev 4: stand vs 2-10
    17: 'S S S S S S S S S S'.split(),
    18: 'S S S S S S S S S S'.split(),
    19: 'S S S S S S S S S S'.split(),
    20: 'S S S S S S S S S S'.split(),
}
# Soft totals (A counted as 11)
SOFT = {
    12: 'H H H H H H H H H H'.split(),  # Hits for AA (Dev 11)
    13: 'H H H D D H H H H H'.split(),  # Standard
    14: 'H H H D D H H H H H'.split(),  # Standard
    15: 'H H D D D H H H H H'.split(),  # Standard
    16: 'S S S S S S S S S S'.split(),  # Dev 2: stand soft 16
    17: 'S S S S S S S S S S'.split(),  # Dev 1: stand soft 17
    18: 'S S S S S S S S S S'.split(),  # Dev 8: stand soft 18
    19: 'S S S S D S S S S S'.split(),  # Standard
    20: 'S S S S S S S S S S'.split(),  # Standard
}
# Pairs (pair value, Ace=11)
PAIRS = {
    11: None,                          # Dev 11: Never split As
    2:  'P P P P P P H H H H'.split(),
    3:  'P P P P P P H H H H'.split(),
    4:  'H H H P P H H H H H'.split(),
    5:  None,
    6:  'P P P P P H H H H H'.split(),
    7:  'P P P P P P H H H H'.split(),
    8:  'P P P P P P P P S H'.split(),  # Dev 9: don't split 8s vs 10/A
    9:  'P P P P P S P P S S'.split(),  # Standard
    10: 'S S S S S S S S S S'.split(),
}

def standard_action(hand, upcard_idx, can_surrender):
    val, is_soft = get_hand_total(hand)
    col = UPCARD_COL[upcard_idx]

    if len(hand) == 2 and RANK_VALUES[hand[0]] == RANK_VALUES[hand[1]]:
        pv = RANK_VALUES[hand[0]]
        if hand[0] == 0: pv = 11
        if pv == 5:
            raw = HARD[10][col]
        else:
            raw = PAIRS[pv][col] if PAIRS[pv] is not None else None
        
        if raw == 'P': return 'Split'
        if raw == 'S': return 'Stand'
        if raw == 'H': return 'Hit'
        # Fall through if PAIRS[pv] is None (like AA or 55)

    if is_soft:
        sv = min(val, 20)
        raw = SOFT.get(sv, ['H']*10)[col]
        if raw == 'D': return 'Double'
        if raw == 'S': return 'Stand'
        return 'Hit'

    hv = min(val, 20)
    raw = HARD.get(hv, ['S']*10)[col]
    if raw == 'D': return 'Double'
    if raw == 'S': return 'Stand'
    return 'Hit'

# ── Chart-following EV recursion ───────────────────────────────────────────────
chart_memo = {}

def chart_ev_play(hand, upcard_idx, num_splits, deck_state, can_surrender=True):
    state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surrender, deck_state)
    if state in chart_memo: return chart_memo[state]

    val, _ = get_hand_total(hand)
    if val >= 21:
        result = ev_stand(hand, upcard_idx, num_splits, deck_state)
        chart_memo[state] = result
        return result

    deck_size = sum(deck_state)
    action = standard_action(hand, upcard_idx, can_surrender)

    if action == 'Stand':
        result = ev_stand(hand, upcard_idx, num_splits, deck_state)

    elif action == 'Hit':
        result = 0.0
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            result += prob * chart_ev_play(hand + (i,), upcard_idx, num_splits,
                                            new_deck, can_surrender=False)

    elif action == 'Double':
        result = 0.0
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            n_hand = hand + (i,)
            nv, _ = get_hand_total(n_hand)
            if nv > 21:
                result += prob * (-2.0)
            else:
                se = ev_stand(n_hand, upcard_idx, num_splits, new_deck, is_doubled=True)
                # Dev 7: no rescue
                result += prob * (se * 2.0)

    elif action == 'Split':
        c = hand[0]
        one_hand_ev = 0.0
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            one_hand_ev += prob * chart_ev_play((c, i), upcard_idx, num_splits + 1,
                                                 new_deck, can_surrender=False)
        result = 2.0 * one_hand_ev

    # Dealer BJ adjustment (initial 2-card hand only)
    if len(hand) == 2 and num_splits == 0 and can_surrender:
        p_bj = 0.0
        if upcard_idx == 0:   p_bj = deck_state[9] / deck_size
        elif upcard_idx == 9: p_bj = deck_state[0] / deck_size
        if p_bj > 0:
            is_player_bj = (val == 21)
            bj_pay = 1.5 if is_player_bj else -1.0
            # Dev 6: never surrender (so no check for Surrender action here)
            result = p_bj * bj_pay + (1.0 - p_bj) * result

    chart_memo[state] = result
    return result

# ── Compute HE ────────────────────────────────────────────────────────────────
deck_start = initial_deck()
total_cards = sum(deck_start)
low_bust_ev = 0.0

for c1 in range(10):
    prob_c1 = deck_start[c1] / total_cards
    if prob_c1 == 0: continue
    deck_1 = deck_start[:c1] + (deck_start[c1] - 1,) + deck_start[c1+1:]
    for c2 in range(10):
        prob_c2 = deck_1[c2] / (total_cards - 1)
        if prob_c2 == 0: continue
        deck_2 = deck_1[:c2] + (deck_1[c2] - 1,) + deck_1[c2+1:]
        for up in range(10):
            prob_up = deck_2[up] / (total_cards - 2)
            if prob_up == 0: continue
            deck_3 = deck_2[:up] + (deck_2[up] - 1,) + deck_2[up+1:]
            prob = prob_c1 * prob_c2 * prob_up
            ev = chart_ev_play((c1, c2), up, 0, deck_3, can_surrender=True)
            low_bust_ev += prob * ev

from calculator_charts import ev_play
optimal_ev = 0.0
deck_start2 = initial_deck()
for c1 in range(10):
    prob_c1 = deck_start2[c1] / total_cards
    if prob_c1 == 0: continue
    d1 = deck_start2[:c1] + (deck_start2[c1]-1,) + deck_start2[c1+1:]
    for c2 in range(10):
        prob_c2 = d1[c2] / (total_cards-1)
        if prob_c2 == 0: continue
        d2 = d1[:c2] + (d1[c2]-1,) + d1[c2+1:]
        for up in range(10):
            prob_up = d2[up] / (total_cards-2)
            if prob_up == 0: continue
            d3 = d2[:up] + (d2[up]-1,) + d2[up+1:]
            opt_ev_val, _, _ = ev_play((c1,c2), up, 0, d3, can_surrender=True)
            optimal_ev += prob_c1 * prob_c2 * prob_up * opt_ev_val

print(f"Fun 21 ({NUM_DECKS}-Deck) — Low-Bust Strategy v2")
print("=" * 64)
print(f"  Fun 21 Optimal House Edge:              {-optimal_ev*100:.5f}%")
print(f"  Low-Bust v2 Chart House Edge:           {-low_bust_ev*100:.5f}%")
print(f"  Cost of using Low-Bust v2 chart:        {(-low_bust_ev + optimal_ev)*10000:.3f} basis points")
