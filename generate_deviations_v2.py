import sys
import os

# Ensure we can import from the current directory
sys.path.append(os.getcwd())

import calculator_charts as cc

# Configure calculator_charts for infinite deck mode to use weights (True Count approximation)
cc.NUM_DECKS = 0 

# Modified Hi-Lo Count:
# High: A, J, Q, K (-1)
# Neutral: 2, 7, 8, 9 (0)
# Low: 3, 4, 5, 6 (+1)

COUNT_WEIGHTS = {
    0: -1, # A
    1:  0, # 2
    2: +1, # 3
    3: +1, # 4
    4: +1, # 5
    5: +1, # 6
    6:  0, # 7
    7:  0, # 8
    8:  0, # 9
    9: -1  # T (J, Q, K)
}

def get_deck_at_tc(tc):
    """
    Generate a 6-deck shoe state (288 cards for Spanish 21) at a given True Count.
    """
    # Spanish 21 basic counts (6-deck):
    # A..9: 24 each, T(JQK): 72 each. Total = 288.
    base_n_h = 24 + 72 # 96
    base_n_l = 24 * 4 # 96
    base_n_n = 24 * 4 # 96
    
    # RC = TC * DesksRemaining. Assume 6 decks for beginning-of-shoe indices.
    rc = int(round(tc * 6.0))
    
    # Correct Hi-Lo: Positive RC means High cards (A, T) are RICH in the remaining deck.
    # N_H - N_L = RC
    # N_H + N_L = 192
    # 2*N_H = 192 + rc
    n_h = (192 + rc) // 2
    n_l = 192 - n_h
    n_n = 96
    
    # Distribute within categories (proportionally)
    # High: A (1/4), T (3/4)
    # Low: 3,4,5,6 (1/4 each)
    # Neutral: 2,7,8,9 (1/4 each)
    
    deck = [0] * 10
    
    # Indices: 0:A, 1:2, 2:3, 3:4, 4:5, 5:6, 6:7, 7:8, 8:9, 9:T
    deck[0] = n_h // 4
    deck[9] = n_h - deck[0]
    
    low_each = n_l // 4
    for i in [2, 3, 4, 5]: deck[i] = low_each
    deck[5] += (n_l - 4 * low_each) # remainder to 6s
    
    neutral_each = n_n // 4
    for i in [1, 6, 7, 8]: deck[i] = neutral_each
    # remainder to 9s
    deck[8] += (n_n - 4 * neutral_each)
    
    return tuple(deck)

def find_index(hand_val, is_soft, upcard_idx, action_a, action_b):
    if is_soft:
        hand = (0, hand_val - 11)
    else:
        if hand_val > 10: hand = (9, hand_val - 10)
        else: hand = (hand_val // 2, hand_val - hand_val // 2)

    # CSM range: -2 to +2 in 0.5 steps
    tc_range = [i * 0.5 for i in range(-4, 5)] 
    results = []
    for tc in tc_range:
        deck_state = get_deck_at_tc(tc)
        _, _, evs, evs_bj = cc.ev_play(hand, upcard_idx, 0, deck_state, can_surrender=True)
        ev_a = evs_bj.get(action_a, -99)
        ev_b = evs_bj.get(action_b, -99)
        results.append((tc, ev_a, ev_b))

    for i in range(len(results) - 1):
        tc_curr, a1, b1 = results[i]
        tc_next, a2, b2 = results[i+1]
        
        # Look for the crossover point
        if b1 <= a1 and b2 > a2: # Became better
            return tc_next
        if b1 >= a1 and b2 < a2: # Became worse
            return tc_next
            
    return None

if __name__ == "__main__":
    print("Generating Fun 21 Deviations by reusing calculator_charts.py logic...")
    print("Rules: Player 21 wins, Pay 3:2, etc.")
    print("Count: 3-6 (+1), 2/7-9 (0), 10-A (-1)")
    print("-" * 60)
    
    # Hard Totals
    # (HandVal, Soft), Upcard, ActionA (Basic), ActionB (Deviation)
    tests = [
        ((16, False), 9, "Hit", "Stand"),
        ((16, False), 0, "Hit", "Stand"),
        ((15, False), 9, "Hit", "Stand"),
        ((15, False), 0, "Hit", "Stand"),
        ((13, False), 1, "Stand", "Hit"), 
        ((12, False), 2, "Hit", "Stand"), 
        ((12, False), 3, "Hit", "Stand"),
        ((10, False), 9, "Double", "Hit"),
        ((11, False), 0, "Double", "Hit"),
    ]
    
    # Soft Totals
    soft_tests = [
        ((18, True), 1, "Stand", "Double"), # S18 vs 2
        ((18, True), 2, "Stand", "Double"), # S18 vs 3
        ((18, True), 3, "Double", "Stand"), # S18 vs 4
        ((18, True), 4, "Double", "Stand"), # S18 vs 5
        ((18, True), 5, "Double", "Stand"), # S18 vs 6
        ((19, True), 5, "Stand", "Double"), # Deviate to Double vs 6
    ]
    
    # Pairs (compare Split vs Hit/Stand)
    pair_tests = [
        ((8, 8), 9, "Split", "Hit"), # 8,8 vs T
        ((8, 8), 0, "Split", "Hit"), # 8,8 vs A
        ((7, 7), 9, "Hit", "Split"), # 7,7 vs T (Deviate to Split)
        ((10, 10), 4, "Stand", "Split"), # 10s vs 5
        ((10, 10), 5, "Stand", "Split"), # 10s vs 6
    ]

    print(f"{'Hand':<10} | {'Dealer':<8} | {'Basic':<10} | {'Deviate to':<12} | {'Index'}")
    print("-" * 65)
    for (h_val, is_soft), up, act_a, act_b in tests + soft_tests:
        idx = find_index(h_val, is_soft, up, act_a, act_b)
        h_str = f"S{h_val}" if is_soft else str(h_val)
        up_str = cc.RANKS[up]
        print(f"{h_str:<10} | {up_str:<8} | {act_a:<10} | {act_b:<12} | {idx if idx is not None else 'N/A'}")

    print(f"\n{'Pair':<10} | {'Dealer':<8} | {'Basic':<10} | {'Deviate to':<12} | {'Index'}")
    print("-" * 65)
    for (c1, c2), up, act_a, act_b in pair_tests:
        # Special handling for pairs in find_index-like logic
        results = []
        for tc in range(-10, 21):
            deck_state = get_deck_at_tc(tc)
            _, _, evs, evs_bj = cc.ev_play((c1-1 if c1<=9 else 9, c2-1 if c2<=9 else 9), up, 0, deck_state, can_surrender=True)
            results.append((tc, evs_bj.get(act_a, -99), evs_bj.get(act_b, -99)))
        
        idx = None
        for i in range(len(results) - 1):
            if results[i+1][2] > results[i+1][1] and results[i][2] <= results[i][1]:
                idx = results[i+1][0]
                break
        
        c_str = f"{c1},{c2}"
        up_str = cc.RANKS[up]
        print(f"{c_str:<10} | {up_str:<8} | {act_a:<10} | {act_b:<12} | {idx if idx is not None else 'N/A'}")

    print("\nHard Totals Deviation Table (Stand Index vs Hit):")
    hdr = "   | " + " ".join(f"{cc.RANKS[u]:>4}" for u in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0])
    print(hdr)
    for val in range(12, 17):
        row = f"{val:>2} | "
        for up in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
            idx = find_index(val, False, up, "Hit", "Stand")
            if idx is None:
                # Check if Stand is already basic
                deck_0 = get_deck_at_tc(0)
                _, act0, evs0, _ = cc.ev_play(((9, val-10) if val > 10 else (val//2, val-val//2)), up, 0, deck_0)
                if evs0.get("Stand", -1) >= evs0.get("Hit", -1):
                    row += "  BS "
                else:
                    row += "  >10"
            else:
                row += f"{idx:>4} "
        print(row)
