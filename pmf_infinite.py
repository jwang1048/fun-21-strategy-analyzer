from calculator import ev_play as evi, ev_stand as esi, get_hand_total as ghi, get_dealer_probs_given_upcard as gdp, RANKS, PROBS

def pmf_stand(hand, upcard, num_splits, is_doubled=False):
    val, is_soft = ghi(hand)
    pmf = {}
    def add(d, p, v):
        d[p] = d.get(p, 0.0) + v
        
    if val > 21:
        add(pmf, -2.0 if is_doubled else -1.0, 1.0)
        return pmf
    
    pay_win = 1.0
    if val == 21:
        if len(hand) == 2 and num_splits == 0 and not is_doubled: pay_win = 1.5
        elif len(hand) >= 5 and num_splits == 0 and not is_doubled: pay_win = 1.5
        else:
            s_hand = tuple(sorted(hand))
            if s_hand == ('6', '7', '8') and num_splits == 0 and not is_doubled: pay_win = 1.5 
            elif s_hand == ('7', '7', '7') and num_splits == 0 and not is_doubled: pay_win = 1.5 
            else: pay_win = 1.0 
            
    dealer_dist = gdp(upcard)
    pay_loss = -2.0 if is_doubled else -1.0
    pay_win_actual = pay_win * (2.0 if is_doubled else 1.0)
    pay_push = 0.0
    
    prob_win = dealer_dist['Bust']
    prob_loss = 0.0
    prob_push = 0.0
    
    if val == 21: prob_win += sum(dealer_dist[v] for v in range(17, 22))
    else:
        for d_val in range(17, 22):
            if d_val < val: prob_win += dealer_dist[d_val]
            elif d_val > val: prob_loss += dealer_dist[d_val]
            else: prob_push += dealer_dist[d_val]
            
    add(pmf, pay_win_actual, prob_win)
    if prob_loss > 0: add(pmf, pay_loss, prob_loss)
    if prob_push > 0: add(pmf, pay_push, prob_push)
    
    return pmf

memo_pmf = {}
def pmf_play(hand, upcard, num_splits, can_surrender=True):
    state = (tuple(sorted(hand)), upcard, num_splits, can_surrender)
    if state in memo_pmf: return memo_pmf[state]
    
    val, _ = ghi(hand)
    if val >= 21:
        ans = {0: pmf_stand(hand, upcard, num_splits)}
        memo_pmf[state] = ans
        return ans
        
    _, action = evi(hand, upcard, num_splits, can_surrender)
    
    res = {}
    def add_res(s, pmf_add):
        if s not in res: res[s] = {}
        for p, v in pmf_add.items():
            res[s][p] = res[s].get(p, 0.0) + v
            
    if action == "Surrender":
        add_res(0, {-0.5: 1.0})
    elif action == "Stand":
        add_res(0, pmf_stand(hand, upcard, num_splits))
    elif action == "Hit":
        for i in RANKS:
            sub = pmf_play(hand + (i,), upcard, num_splits, can_surrender=False)
            for s, spmf in sub.items():
                for p, v in spmf.items():
                    add_res(s, {p: PROBS[i] * v})
    elif action == "Double":
        for i in RANKS:
            n_hand = hand + (i,)
            nv, _ = ghi(n_hand)
            if nv > 21: add_res(0, {-2.0: PROBS[i]})
            else:
                pmf_s = pmf_stand(n_hand, upcard, num_splits, is_doubled=True)
                if esi(n_hand, upcard, num_splits, is_doubled=True) < -0.5:
                    add_res(0, {-1.0: PROBS[i]}) 
                else:
                    for p, v in pmf_s.items():
                        add_res(0, {p: PROBS[i] * v})
    elif action == "Split":
        for i in RANKS:
            sub1 = pmf_play((hand[0], i), upcard, num_splits + 1, can_surrender=False)
            for s1, pmf1 in sub1.items():
                for j in RANKS:
                    sub2 = pmf_play((hand[1], j), upcard, num_splits + 1 + s1, can_surrender=False)
                    for s2, pmf2 in sub2.items():
                        s_tot = 1 + s1 + s2
                        prob_ij = PROBS[i] * PROBS[j]
                        
                        pmf_comb = {}
                        for p1, v1 in pmf1.items():
                            for p2, v2 in pmf2.items():
                                pmf_comb[p1+p2] = pmf_comb.get(p1+p2, 0.0) + v1*v2
                                
                        for p, v in pmf_comb.items():
                            add_res(s_tot, {p: v * prob_ij})

    if len(hand) == 2 and can_surrender: 
        p_bj = 0.0
        if upcard == 'A': p_bj = PROBS['T'] * 3.0
        elif upcard in ['T', 'J', 'Q']: p_bj = PROBS['A']
        
        is_player_bj = (val == 21)
        if action != "Surrender":
            res_b = {}
            for s, pmf in res.items():
                res_b[s] = {}
                for p, v in pmf.items():
                    res_b[s][p] = res_b[s].get(p, 0.0) + (1.0 - p_bj) * v
                    
            bj_pay = 1.5 if is_player_bj else -1.0
            if 0 not in res_b: res_b[0] = {}
            res_b[0][bj_pay] = res_b[0].get(bj_pay, 0.0) + p_bj
            res = res_b
            
    memo_pmf[state] = res
    return res

if __name__ == '__main__':
    print("Calculating optimal Infinite Deck Win/Loss distribution theoretically (Max 5 Hands Limit)...")
    total_pmf = {}
    MAX_HANDS = 5
    MAX_SPLITS = MAX_HANDS - 1
    
    for c1 in RANKS:
        for c2 in RANKS:
            for up in RANKS:
                prob = PROBS[c1] * PROBS[c2] * PROBS[up]
                sub = pmf_play((c1, c2), up, 0)
                for s, pmf in sub.items():
                    for p, v in pmf.items():
                        total_pmf[p] = total_pmf.get(p, 0.0) + prob * v
                        
    print("\n--- Exact Outcome Matrix (Infinite Deck, 5 Hands Max) ---")
    keys = sorted(total_pmf.keys(), reverse=True)
    
    total_perc = 0.0
    for k in keys:
        if total_pmf[k] >= 0.000000001:
            odds_fraction = 1.0 / total_pmf[k]
            print(f"Payout {k:+.1f} units: 1 in {odds_fraction:,.0f} hands")
            total_perc += total_pmf[k]*100
            
    print(f"\nTotal Probability Mass: {total_perc:.4f}%")
    ev_check = sum(p * v for p, v in total_pmf.items())
    print(f"Verification EV: {ev_check*100:.6f}%")
