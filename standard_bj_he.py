"""
Compute the Fun 21 house edge when a player follows the standard H17
4-8 deck basic strategy chart at EVERY decision in the hand.

For multi-card hands (after a hit):
  - Surrender not available → Rh resolves to H, Rs resolves to S
  - Splitting not available (3+ cards)
  - Doubling IS available in Fun 21 (any number of cards)
  - Hit/Stand/Double based on chart total lookup
"""
from calculator_charts import (
    ev_stand, get_hand_total, initial_deck,
    RANKS, RANK_VALUES, get_dealer_probs_given_upcard, NUM_DECKS
)

# ── Chart tables ───────────────────────────────────────────────────────────────
# Columns: dealer upcard index 2,3,4,5,6,7,8,9,T,A → RANKS idx 1,2,3,4,5,6,7,8,9,0
# Actions: H=Hit, S=Stand, D=Double, R_H=Surrender→Hit, R_S=Surrender→Stand, P=Split
UPCARD_COL = {1:0, 2:1, 3:2, 4:3, 5:4, 6:5, 7:6, 8:7, 9:8, 0:9}

# Hard totals: [vs2,vs3,vs4,vs5,vs6,vs7,vs8,vs9,vsT,vsA]
HARD = {
    5:  'H H H H H H H H H H'.split(),
    6:  'H H H H H H H H H H'.split(),
    7:  'H H H H H H H H H H'.split(),
    8:  'H H H H H H H H H H'.split(),
    9:  'H D D D D H H H H H'.split(),
    10: 'D D D D D D D D H H'.split(),
    11: 'D D D D D D D D D D'.split(),
    12: 'H H S S S H H H H H'.split(),
    13: 'S S S S S H H H H H'.split(),
    14: 'S S S S S H H H H H'.split(),
    15: 'S S S S S H H H RH RH'.split(),
    16: 'S S S S S H H RH RH RH'.split(),
    17: 'S S S S S S S S S RS'.split(),
    18: 'S S S S S S S S S S'.split(),
    19: 'S S S S S S S S S S'.split(),
    20: 'S S S S S S S S S S'.split(),
}
# Soft totals (A counted as 11, total 13..20)
SOFT = {
    13: 'H H H D D H H H H H'.split(),  # A,2
    14: 'H H H D D H H H H H'.split(),  # A,3
    15: 'H H D D D H H H H H'.split(),  # A,4
    16: 'H H D D D H H H H H'.split(),  # A,5
    17: 'H D D D D H H H H H'.split(),  # A,6
    18: 'D D D D D S S H H H'.split(),  # A,7 (Ds→D since doubling always allowed)
    19: 'S S S S D S S S S S'.split(),  # A,8 (Ds vs 6 only)
    20: 'S S S S S S S S S S'.split(),  # A,9
}
# Pairs (pair value, Ace=11): [vs2..vsA]  Ph→P (DAS allowed), Rp→R
PAIRS = {
    11: 'P P P P P P P P P P'.split(),
    2:  'P P P P P P H H H H'.split(),   # Ph vs 2-3 → P
    3:  'P P P P P P H H H H'.split(),
    4:  'H H H P P H H H H H'.split(),   # Ph vs 5-6 → P
    5:  None,                              # treat as hard 10
    6:  'P P P P P H H H H H'.split(),   # Ph vs 2 → P
    7:  'P P P P P P H H H H'.split(),
    8:  'P P P P P P P P P RP'.split(),  # Rp vs A → R
    9:  'P P P P P S P P S S'.split(),
    10: 'S S S S S S S S S S'.split(),
}

def standard_action(hand, upcard_idx, can_surrender):
    """Return the chart action for the given hand state."""
    val, is_soft = get_hand_total(hand)
    col = UPCARD_COL[upcard_idx]

    # Pairs: only available on 2-card hands
    if len(hand) == 2 and RANK_VALUES[hand[0]] == RANK_VALUES[hand[1]]:
        pv = RANK_VALUES[hand[0]]
        if hand[0] == 0: pv = 11  # Ace
        if pv == 5:
            # Treat pair of 5s as hard 10
            raw = HARD[10][col]
        else:
            raw = PAIRS[pv][col]
        
        if raw == 'P': return 'Split'
        if raw == 'RP':
            return 'Surrender' if can_surrender else 'Split'
        # Fall through to hard/soft for H/S/D

    # Soft totals
    if is_soft:
        sv = min(val, 20)
        raw = SOFT.get(sv, ['S']*10)[col]
        if raw == 'D': return 'Double'
        if raw == 'S': return 'Stand'
        if raw == 'RH': return 'Surrender' if can_surrender else 'Hit'
        if raw == 'RS': return 'Surrender' if can_surrender else 'Stand'
        return 'Hit'

    # Hard totals
    hv = min(val, 20)
    raw = HARD.get(hv, ['S']*10)[col]
    if raw == 'D': return 'Double'
    if raw == 'S': return 'Stand'
    if raw == 'RH': return 'Surrender' if can_surrender else 'Hit'
    if raw == 'RS': return 'Surrender' if can_surrender else 'Stand'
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

    if action == 'Surrender':
        result = -0.5

    elif action == 'Stand':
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
                result += prob * max(se * 2.0, -1.0)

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

    # Dealer BJ adjustment (initial 2-card root hand only)
    if len(hand) == 2 and num_splits == 0 and can_surrender:
        p_bj = 0.0
        if upcard_idx == 0:   p_bj = deck_state[9] / deck_size
        elif upcard_idx == 9: p_bj = deck_state[0] / deck_size
        if p_bj > 0:
            is_player_bj = (val == 21)
            bj_pay = 1.5 if is_player_bj else -1.0
            if action != 'Surrender':
                result = p_bj * bj_pay + (1.0 - p_bj) * result

    chart_memo[state] = result
    return result


# ── Compute HE ────────────────────────────────────────────────────────────────
deck_start = initial_deck()
total_cards = sum(deck_start)

standard_ev = 0.0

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
            standard_ev += prob * ev

# Optimal HE for comparison (use ev_play from calculator_charts)
from calculator_charts import ev_play
chart_memo_opt = {}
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

opt_he = -optimal_ev * 100
std_he = -standard_ev * 100

print(f"Fun 21 ({NUM_DECKS}-Deck) — Standard H17 BJ Chart (Full Hand Application)")
print("=" * 64)
print(f"  Fun 21 Optimal House Edge:              {opt_he:.5f}%")
print(f"  Standard H17 BJ Chart House Edge:       {std_he:.5f}%")
print(f"  Cost of using standard BJ chart:        {(std_he - opt_he)*100:.3f} basis points")
