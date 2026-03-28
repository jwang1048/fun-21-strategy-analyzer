from calculator import ev_play as evi, ev_stand as esi, get_hand_total as ghi, RANKS, PROBS, generate_hard_hand, get_notation_from_acts, char_a

GLOBAL_CHART = {u: {'hard':{}, 'soft':{}, 'pair':{}, 'rescue':{}} for u in RANKS}

def populate_chart():
    for up in RANKS:
        for val in range(5, 21):
            acts = {}
            for n in range(2, 7):
                h = generate_hard_hand(val, n)
                if not h: acts[n] = acts[n-1] if n>2 else "Hit"
                else: _, a = evi(h, up, 0, can_surrender=False); acts[n] = a
                
            h2 = generate_hard_hand(val, 2)
            if h2: _, a2_true = evi(h2, up, 0, can_surrender=True); acts['surrender'] = (a2_true == "Surrender")
            else: acts['surrender'] = False
            
            if val == 13:
                _, a_sh = evi(('6', '7'), up, 0, can_surrender=True)
                if a_sh != (a2_true if acts['surrender'] else acts[2]): acts['67'] = a_sh
            if val == 14:
                _, a_sh = evi(('6', '8'), up, 0, can_surrender=True)
                if a_sh != (a2_true if acts['surrender'] else acts[2]): acts['68'] = a_sh
            if val == 15:
                _, a_sh = evi(('7', '8'), up, 0, can_surrender=True)
                if a_sh != (a2_true if acts['surrender'] else acts[2]): acts['78'] = a_sh
                
            GLOBAL_CHART[up]['hard'][val] = acts
            
        def gen_s(val, length):
            import itertools
            for comb in itertools.combinations_with_replacement(RANKS, length):
                v, s = ghi(comb)
                if v == val and s: return comb
            return None
            
        for val in range(13, 21):
            acts = {}
            for n in range(2, 7):
                h = gen_s(val, n)
                if not h: acts[n] = acts[n-1] if n>2 else "Hit"
                else: _, a = evi(h, up, 0, can_surrender=False); acts[n] = a
                
            h2 = gen_s(val, 2)
            if h2: _, a2_true = evi(h2, up, 0, can_surrender=True); acts['surrender'] = (a2_true == "Surrender")
            else: acts['surrender'] = False
            GLOBAL_CHART[up]['soft'][val] = acts
            
        for p in RANKS:
            acts = {}
            _, a = evi((p, p), up, 0, can_surrender=True)
            acts[2] = "Split" if a == "Split" else a
            acts['surrender'] = (a == "Surrender")
            if a == "Surrender":
                _, a_no = evi((p, p), up, 0, can_surrender=False)
                acts[2] = a_no
            GLOBAL_CHART[up]['pair'][p] = acts
            
        for val in range(12, 18):
            acts = {}
            h = generate_hard_hand(val, 3)
            if not h: acts['rescue'] = False
            else:
                st = esi(h, up, 0, is_doubled=True)
                acts['rescue'] = (st < -0.5)
            GLOBAL_CHART[up]['rescue'][val] = acts

def get_action_from_chart(hand, upcard, can_surrender, num_splits):
    val, is_soft = ghi(hand)
    n = len(hand)
    s_hand = tuple(sorted(hand))
    c_col = GLOBAL_CHART[upcard]
    can_split = (n == 2 and hand[0] == hand[1] and num_splits < 4)
    
    if can_surrender:
        if can_split and c_col['pair'][hand[0]]['surrender']: return "Surrender"
        elif is_soft and c_col['soft'][val]['surrender']: return "Surrender"
        elif not is_soft and c_col['hard'][val]['surrender']: return "Surrender"
        
    if can_split:
        if c_col['pair'][hand[0]][2] == "Split": return "Split"
        
    if not is_soft:
        if val == 13 and s_hand == ('6', '7') and '67' in c_col['hard'][13]: return c_col['hard'][13]['67']
        if val == 14 and s_hand == ('6', '8') and '68' in c_col['hard'][14]: return c_col['hard'][14]['68']
        if val == 15 and s_hand == ('7', '8') and '78' in c_col['hard'][15]: return c_col['hard'][15]['78']
        
    lookup_n = min(n, 6)
    if is_soft: return c_col['soft'][val][lookup_n]
    else: return c_col['hard'][val][lookup_n]

play_chart_memo = {}
def ev_play_chart(hand, upcard, num_splits, can_surrender=True):
    state = (tuple(sorted(hand)), upcard, num_splits, can_surrender)
    if state in play_chart_memo: return play_chart_memo[state]
    
    val, _ = ghi(hand)
    if val >= 21:
        ans = (esi(hand, upcard, num_splits), "Stand")
        play_chart_memo[state] = ans
        return ans
        
    action = get_action_from_chart(hand, upcard, can_surrender, num_splits)
    
    if action == "Surrender": best_ev = -0.5
    elif action == "Stand": best_ev = esi(hand, upcard, num_splits)
    elif action == "Hit":
        hit_ev = 0.0
        for i in RANKS:
            sub, _ = ev_play_chart(hand + (i,), upcard, num_splits, can_surrender=False)
            hit_ev += PROBS[i] * sub
        best_ev = hit_ev
    elif action == "Double":
        double_ev = 0.0
        for i in RANKS:
            n_hand = hand + (i,)
            nv, _ = ghi(n_hand)
            if nv > 21: double_ev += PROBS[i] * (-2.0)
            else:
                se = esi(n_hand, upcard, num_splits, is_doubled=True)
                if GLOBAL_CHART[upcard]['rescue'].get(nv, {}).get('rescue', False):
                    double_ev += PROBS[i] * (-1.0)
                else: double_ev += PROBS[i] * (se * 2.0)
        best_ev = double_ev
    elif action == "Split":
        one_ev = 0.0
        for i in RANKS:
            sub, _ = ev_play_chart((hand[0], i), upcard, num_splits + 1, can_surrender=False)
            one_ev += PROBS[i] * sub
        best_ev = 2.0 * one_ev
        
    if len(hand) == 2 and num_splits == 0:
        p_bj = PROBS['T'] if upcard == 'A' else (PROBS['A'] if upcard in ['T','J','Q'] else 0.0)
        p_bj = p_bj / (1.0 - PROBS[upcard]) if upcard in ['A','T','J','Q'] else 0.0
        # Wait, infinite deck p_bj is exactly PROBS['T'] or 'A'. Since deck is infinite, withdrawal doesn't change probability!
        # In base calculator: p_bj = PROBS['T'] if upcard == 'A' else ...
        p_bj = 0.0
        if upcard == 'A': p_bj = PROBS['T'] * 3.0 # T, J, Q
        elif upcard in ['T', 'J', 'Q']: p_bj = PROBS['A']
        
        is_player_bj = (val == 21)
        if action != "Surrender":
            best_ev = p_bj * (1.5 if is_player_bj else -1.0) + (1.0 - p_bj) * best_ev
            
    ans = (best_ev, action)
    play_chart_memo[state] = ans
    return ans

if __name__ == '__main__':
    populate_chart()
    print("Evaluating House Edges...")
    opt_ev = 0.0
    cha_ev = 0.0
    
    for c1 in RANKS:
        for c2 in RANKS:
            for up in RANKS:
                prob = PROBS[c1] * PROBS[c2] * PROBS[up]
                up_eff = 'T' if up in ['J', 'Q'] else up
                c1_eff = 'T' if c1 in ['J', 'Q'] else c1
                c2_eff = 'T' if c2 in ['J', 'Q'] else c2
                
                o_ev, _ = evi((c1_eff, c2_eff), up_eff, 0)
                c_ev, _ = ev_play_chart((c1_eff, c2_eff), up_eff, 0)
                
                opt_ev += prob * o_ev
                cha_ev += prob * c_ev
                
    print(f"Optimal House Edge: {-opt_ev*100:.7f}%")
    print(f"Chart House Edge:   {-cha_ev*100:.7f}%")
