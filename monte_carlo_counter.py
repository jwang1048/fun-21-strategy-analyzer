import random

# Fun 21 Deck: A, 2, 3, 4, 5, 6, 7, 8, 9, T (Kings removed, T represents 10, J, Q)
# 48 cards per deck. 8 decks = 384 cards.
# Tags for Fun-Lo:
TAGS = {
    1: -1,  # A 
    2:  0,  # 2
    3:  1,  # 3
    4:  1,  # 4
    5:  1,  # 5
    6:  1,  # 6
    7:  0,  # 7
    8:  0,  # 8
    9:  0,  # 9
    10: -1  # T, J, Q
}

def create_shoe():
    shoe = []
    # 8 decks
    for _ in range(8):
        for rank in [1, 2, 3, 4, 5, 6, 7, 8, 9]:
            for _ in range(4):
                shoe.append(rank)
        # 12 Ten-valued cards per deck
        for _ in range(12):
            shoe.append(10)
    random.shuffle(shoe)
    return shoe

def bet_spread(tc):
    if tc <= 1: return 1
    if tc == 2: return 2
    if tc == 3: return 4
    if tc == 4: return 8
    return 10

def simulate_shoes_chunk(n_shoes):
    total_wagered = 0.0
    total_expected_profit = 0.0
    
    base_ev = -0.0058235
    ev_per_tc = 0.006216
    
    hands_played = 0
    hands_at_tc = {i: 0 for i in range(-10, 11)}
    
    for i in range(n_shoes):
        shoe = create_shoe()
        rc = 0
        
        cards_played = 0
        cut_card = 384 - 72
        
        while cards_played < cut_card:
            remaining = 384 - cards_played
            decks_remaining = remaining / 48.0
            
            tc = int(rc / decks_remaining) if decks_remaining > 0 else 0
            
            player_ev = base_ev + (ev_per_tc * tc)
            bet = bet_spread(tc)
            
            total_wagered += bet
            total_expected_profit += bet * player_ev
            
            hands_played += 1
            idx = max(-10, min(10, tc))
            hands_at_tc[idx] += 1
            
            cards_to_draw = min(6, 384 - cards_played)
            for _ in range(cards_to_draw):
                card = shoe[cards_played]
                rc += TAGS[card]
                cards_played += 1
                
    return total_wagered, total_expected_profit, hands_played, hands_at_tc

import multiprocessing

def run_parallel_simulation(total_shoes, num_processes=10):
    chunk_size = total_shoes // num_processes
    tasks = [chunk_size] * num_processes
    
    # Add any remainder to the first task
    tasks[0] += total_shoes % num_processes
    
    with multiprocessing.Pool(processes=num_processes) as pool:
        results = pool.map(simulate_shoes_chunk, tasks)
        
    final_wagered = sum(r[0] for r in results)
    final_profit = sum(r[1] for r in results)
    final_hands = sum(r[2] for r in results)
    
    final_tc_dist = {i: 0 for i in range(-10, 11)}
    for r in results:
        for idx, count in r[3].items():
            final_tc_dist[idx] += count
            
    return final_wagered, final_profit, final_hands, final_tc_dist

if __name__ == '__main__':
    print("Running Fun-Lo Monte Carlo Simulator (1-to-10 Bet Spread, Parallel execution)...")
    shoes = 1_000_000
    wagered, profit, hands, tc_dist = run_parallel_simulation(shoes)
    
    print(f"\nSimulation Results ({shoes:,} shoes, {hands:,} hands played):")
    print(f"Total Units Wagered:     {wagered:,.2f}")
    print(f"Total Expected Profit:   {profit:,.2f} units")
    print(f"Player Advantage (Edge): {(profit / wagered) * 100:.3f}%")
    print(f"Profit per 100 Hands:    {(profit / hands) * 100:.3f} units")
    
    print("\nHand Distribution by True Count:")
    for tc in range(0, 6):
        print(f"TC +{tc}: {tc_dist[tc]:>10,} hands  (Bet: {bet_spread(tc):>2} units, EV: {-0.582 + (0.6216 * tc):+.3f}%)")
