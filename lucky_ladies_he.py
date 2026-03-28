"""
Lucky Ladies side bet house edge calculator for Fun 21 (Spanish deck, no Kings).
Confirmed: 8-2, 7-3 do NOT make 20 (they make 10).
Only 10-10, A-9, and J-Q etc. count.

Deck: 6 × 48-card Spanish decks (no Kings). 
Total cards: 288.
"""
from math import comb

NUM_DECKS = 6
CARDS_PER_DECK = 48
TOTAL_CARDS = NUM_DECKS * CARDS_PER_DECK  # 288
COPIES_PER_RANK_SUIT = NUM_DECKS  # 6

# Total 2-card combinations
TOTAL_COMBOS = comb(TOTAL_CARDS, 2)  # 41,328

# ── Ways to make 20 (2-card) ──────────────────────────────────────────────────
# 1. (10-rank, 10-rank): 10, J, Q. (3 ranks, NOT 4 like standard deck)
# 2. (A, 9): A=11, 9=9.

def get_ways():
    qhqh = 0
    matched = 0
    suited = 0
    unsuited = 0
    
    # 1. Total Matched 20s (Same Rank, Same Suit):
    # (10,10), (J,J), (Q,Q).
    for r in ['10', 'J', 'Q']:
        for s in ['H', 'S', 'D', 'C']:
            ways = comb(6, 2) # 15
            if r == 'Q' and s == 'H':
                qhqh += ways
            else:
                matched += ways
                
    # 2. Total Suited (Same Suit, Different Rank):
    # Tens: (10,J), (10,Q), (J,Q).
    # A-9: (A,9).
    pairs = [('10','J'), ('10','Q'), ('J','Q'), ('A','9')]
    for r1, r2 in pairs:
        for s in ['H', 'S', 'D', 'C']:
            ways = 6 * 6 # 36
            suited += ways
            
    # 3. Total Unsuited 20s:
    # A. Same Rank, Different Suit: (10, J, Q).
    for r in ['10', 'J', 'Q']:
        unsuited += 6 * 36 # 216
        
    # B. Different Rank, Different Suit:
    for r1, r2 in pairs:
        unsuited += 432
        
    return qhqh, matched, suited, unsuited

qhqh, matched, suited, unsuited = get_ways()
total_wins = qhqh + matched + suited + unsuited

print(f"Fun 21 Lucky Ladies — 6-Deck Spanish Shoe (Final Re-Verification)")
print("=" * 80)
print(f"  Winning Combos (Total 20): {total_wins:,} (Prob: {total_wins/TOTAL_COMBOS*100:.4f}%)")
print(f"    - QhQh: {qhqh}")
print(f"    - Matched: {matched} (Prob: {matched/TOTAL_COMBOS*100:.4f}%)")
print(f"    - Suited: {suited} (Prob: {suited/TOTAL_COMBOS*100:.4f}%)")
print(f"    - Unsuited: {unsuited} (Prob: {unsuited/TOTAL_COMBOS*100:.4f}%)")
print()

remaining = TOTAL_CARDS - 2
remaining_combos = comb(remaining, 2)
# Spanish deck Dealer BJ: A + T/J/Q (No K)
hearts_aces = 6
hearts_tens_remaining = 3 * 6 - 2 # 16
ways_hearts_bj = hearts_aces * hearts_tens_remaining
ways_suited_bj_not_hearts = 3 * 6 * (3 * 6) # 324
total_aces = 24
total_tens_remaining = 3 * 4 * 6 - 2 # 70
ways_any_bj = total_aces * total_tens_remaining

p_hearts_bj = ways_hearts_bj / remaining_combos
p_suited_bj_no_h = ways_suited_bj_not_hearts / remaining_combos
p_unsuited_bj = (ways_any_bj - ways_hearts_bj - ways_suited_bj_not_hearts) / remaining_combos
p_no_bj = 1.0 - (ways_any_bj / remaining_combos)

def calculate_scenario(bet, hearts_jackpot):
    print(f"--- Scenario: ${bet} Bet (${hearts_jackpot:,.2f} Jackpot) ---")
    p_qhqh = qhqh / TOTAL_COMBOS
    
    table = [
        ("QhQh + Hearts BJ", hearts_jackpot, p_qhqh * p_hearts_bj),
        ("QhQh + Suited BJ", bet * 5000, p_qhqh * p_suited_bj_no_h),
        ("QhQh + Unsuited BJ", bet * 1000, p_qhqh * p_unsuited_bj),
        ("QhQh (No BJ)", bet * 125, p_qhqh * p_no_bj),
        ("Matched 20", bet * 19, matched / TOTAL_COMBOS),
        ("Suited 20", bet * 9, suited / TOTAL_COMBOS),
        ("Any other 20", bet * 4, unsuited / TOTAL_COMBOS),
    ]
    
    total_ret = 0
    print(f"  Outcome               |  Payout ($) | Prob (%) |   Odds (1/X) | Ret ($)")
    for name, pay, p in table:
        ret = pay * p
        total_ret += ret
        print(f"  {name:21} | {pay:11,.2f} | {p*100:8.6f}% | {f'1/{round(1/p):,}':>12} | {ret:8.4f}")
    
    he = (1.0 - (total_ret / bet)) * 100
    print(f"  HOUSE EDGE: {he:.4f}%")
    print()

calculate_scenario(5, 73285.10)
calculate_scenario(10, 261343.50)
