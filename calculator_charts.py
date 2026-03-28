import itertools
import sys
import multiprocessing
from functools import lru_cache

# Configuration
NUM_DECKS = 6  # Default
if len(sys.argv) > 1:
    try:
        NUM_DECKS = int(sys.argv[1])
    except ValueError:
        pass

RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T']
RANK_VALUES = {
    0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 8, 8: 9, 9: 10
}

def initial_deck():
    if NUM_DECKS == 0:
        # Relative counts for Infinite Deck (No 10s/Kings variant)
        # Ranks A, 2, 3, 4, 5, 6, 7, 8, 9, T(3 cards J,Q,K? wait, no Kings)
        # 1 each for A-9, 3 for T-valued cards
        return (1, 1, 1, 1, 1, 1, 1, 1, 1, 3)
    cards_per_rank = 4 * NUM_DECKS
    tens_per_deck = 4 * 3  # T, J, Q (no 10s in Spanish 21)
    return tuple([cards_per_rank] * 9 + [tens_per_deck * NUM_DECKS])

dealer_memo = {}

def get_dealer_probs(total, is_soft, deck_state):
    if is_soft and total > 21:
        total -= 10
        is_soft = False

    if total > 21:
        return {'Bust': 1.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
    
    if total >= 17:
        if not is_soft or total >= 18:
            res = {'Bust': 0.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
            res[total] = 1.0
            return res

    state = (total, is_soft, deck_state)
    if state in dealer_memo:
        return dealer_memo[state]

    res = {'Bust': 0.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
    deck_size = sum(deck_state)
    
    for i in range(10):
        count = deck_state[i]
        if count == 0: continue
        prob = count / deck_size
        
        new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
        
        val = RANK_VALUES[i]
        new_total = total + val
        new_is_soft = is_soft
        if i == 0:
            if not is_soft and new_total <= 11:
                new_total += 10
                new_is_soft = True
                
        sub = get_dealer_probs(new_total, new_is_soft, new_deck)
        for outcome in res:
            res[outcome] += prob * sub[outcome]

    dealer_memo[state] = res
    return res

dealer_upcard_probs_cache = {}

def get_dealer_probs_given_upcard(upcard_idx, deck_state):
    state = (upcard_idx, deck_state)
    if state in dealer_upcard_probs_cache:
        return dealer_upcard_probs_cache[state]
        
    res = {'Bust': 0.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
    deck_size = sum(deck_state)
    up_val = RANK_VALUES[upcard_idx]
    
    if upcard_idx == 0: 
        valid_space = deck_size - deck_state[9]
        if valid_space > 0:
            for i in range(9):
                count = deck_state[i]
                if count == 0: continue
                prob = count / valid_space
                
                new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
                
                new_total = 11 + RANK_VALUES[i]
                sub = get_dealer_probs(new_total, True, new_deck)
                for outcome in res:
                    res[outcome] += prob * sub[outcome]
    elif upcard_idx == 9: 
        valid_space = deck_size - deck_state[0]
        if valid_space > 0:
            for i in range(1, 10):
                count = deck_state[i]
                if count == 0: continue
                prob = count / valid_space
                
                new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
                
                new_total = 10 + RANK_VALUES[i]
                sub = get_dealer_probs(new_total, False, new_deck)
                for outcome in res:
                    res[outcome] += prob * sub[outcome]
    else:
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            
            new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
            
            val = RANK_VALUES[i]
            new_total = up_val + val
            new_is_soft = (i == 0)
            if new_is_soft:
                new_total += 10
            sub = get_dealer_probs(new_total, new_is_soft, new_deck)
            for outcome in res:
                res[outcome] += prob * sub[outcome]
                
    dealer_upcard_probs_cache[state] = res
    return res

play_memo = {}

def get_hand_total(hand):
    val = sum(RANK_VALUES[i] for i in hand)
    is_soft = False
    if 0 in hand and val <= 11:
        val += 10
        is_soft = True
    return val, is_soft

def ev_stand(hand, upcard_idx, num_splits, deck_state, is_doubled=False):
    val, is_soft = get_hand_total(hand)
    if val > 21: return -1.0
    if val == 21:
        if len(hand) == 2 and num_splits == 0 and not is_doubled: return 1.5
        if len(hand) >= 5 and num_splits == 0 and not is_doubled: return 1.5
        s_hand = tuple(sorted(hand))
        if s_hand == (5, 6, 7) and num_splits == 0 and not is_doubled: return 1.5 
        if s_hand == (6, 6, 6) and num_splits == 0 and not is_doubled: return 1.5 
        return 1.0 
        
    dealer_dist = get_dealer_probs_given_upcard(upcard_idx, deck_state)
    ev = dealer_dist['Bust'] * 1.0
    for d_val in range(17, 22):
        if d_val < val: ev += dealer_dist[d_val] * 1.0
        elif d_val > val: ev += dealer_dist[d_val] * -1.0
    return ev

def ev_play(hand, upcard_idx, num_splits, deck_state, can_surrender=True):
    state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surrender, deck_state)
    if state in play_memo: return play_memo[state]
    
    val, _ = get_hand_total(hand)
    if val >= 21:
        ev_st = ev_stand(hand, upcard_idx, num_splits, deck_state)
        ans = (ev_st, "Stand", {"Stand": ev_st}, {"Stand": ev_st})
        play_memo[state] = ans
        return ans

    evs = {}
    evs["Stand"] = ev_stand(hand, upcard_idx, num_splits, deck_state)
    
    deck_size = sum(deck_state)
    
    hit_ev = 0.0
    for i in range(10):
        count = deck_state[i]
        if count == 0: continue
        prob = count / deck_size
        new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
        
        sub_ev, _, _, _ = ev_play(hand + (i,), upcard_idx, num_splits, new_deck)
        hit_ev += prob * sub_ev
    evs["Hit"] = hit_ev

    double_ev = 0.0
    for i in range(10):
        count = deck_state[i]
        if count == 0: continue
        prob = count / deck_size
        new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
        
        new_hand = hand + (i,)
        val_new, _ = get_hand_total(new_hand)
        if val_new > 21:
            double_ev += prob * (-2.0)
        else:
            stand_ev_new = ev_stand(new_hand, upcard_idx, num_splits, new_deck, is_doubled=True)
            double_ev += prob * max(stand_ev_new * 2.0, -1.0)
    evs["Double"] = double_ev

    can_split = len(hand) == 2 and hand[0] == hand[1]
    if can_split and num_splits < 4:
        c = hand[0]
        one_hand_ev = 0.0
        for i in range(10):
            ci = deck_state[i]
            if ci == 0: continue
            prob = ci / deck_size
            deck_i = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (ci - 1,) + deck_state[i+1:])
            ev, _, _, _ = ev_play((c, i), upcard_idx, num_splits + 1, deck_i)
            one_hand_ev += prob * ev
        split_ev = 2.0 * one_hand_ev
        evs["Split"] = split_ev

    best_no_bj_action = max(evs, key=evs.get)
    best_no_bj_ev = evs[best_no_bj_action]

    if len(hand) == 2 and num_splits == 0:
        p_bj = 0.0
        if upcard_idx == 0:
            p_bj = deck_state[9] / deck_size
        elif upcard_idx == 9:
            p_bj = deck_state[0] / deck_size
            
        is_player_bj = (val == 21)
        ev_if_dealer_bj = 1.5 if is_player_bj else -1.0
        
        # Build adjusted EVs for ES context
        evs_with_bj = {k: p_bj * ev_if_dealer_bj + (1.0 - p_bj) * v for k, v in evs.items()}
        
        if can_surrender:
            # Late Surrender: Better than playing even without considering dealer BJ check
            if best_no_bj_ev < -0.5:
                ans = (-0.5, "LateSurrender", evs, evs_with_bj)
                play_memo[state] = ans
                return ans
            # Early Surrender: Better than playing only when dealer BJ risk is included
            best_with_bj_action = max(evs_with_bj, key=evs_with_bj.get)
            best_with_bj_ev = evs_with_bj[best_with_bj_action]
            if best_with_bj_ev < -0.5:
                ans = (-0.5, "EarlySurrender", evs, evs_with_bj)
                play_memo[state] = ans
                return ans
        
        # No surrender
        best_with_bj_action = max(evs_with_bj, key=evs_with_bj.get)
        best_with_bj_ev = evs_with_bj[best_with_bj_action]
        ans = (best_with_bj_ev, best_with_bj_action, evs, evs_with_bj)
        play_memo[state] = ans
        return ans
    
    ans = (best_no_bj_ev, best_no_bj_action, evs, evs)
    play_memo[state] = ans
    return ans

def char_a(action):
    if action == "Stand": return "S"
    if action == "Hit": return "H"
    if action == "Double": return "D"
    if action == "LateSurrender": return "R"
    if action == "EarlySurrender": return "r"
    if action == "Split": return "P"
    return "?"

def get_notation_from_acts(acts):
    a2 = acts[0]
    change_idx = -1
    for i in range(1, 5):
        if acts[i] != a2:
            change_idx = i
            break
    if change_idx == -1: return char_a(a2)
    changed_to = acts[change_idx]
    return f"{char_a(a2)}{char_a(changed_to).lower()}{change_idx+2}"

def deck_remove(deck, indices):
    l = list(deck)
    for i in indices:
        l[i] -= 1
    return tuple(l)

def generate_hard_hand(val, length):
    for comb in itertools.combinations_with_replacement(range(10), length):
        h_val, h_soft = get_hand_total(comb)
        if h_val == val and not h_soft: return comb
    for comb in itertools.combinations_with_replacement(range(10), length):
        h_val, h_soft = get_hand_total(comb)
        if h_val == val: return comb
    return None

def generate_soft_hand(val, length):
    for comb in itertools.combinations_with_replacement(range(10), length):
        h_val, h_soft = get_hand_total(comb)
        if h_val == val and h_soft: return comb
    return None

def compute_column(up_idx):
    results = {}
    
    # Store complete EV dictionaries for 2-card hands to print later
    results['evs'] = {}
    results['ev_init'] = {}
    
    # Hard
    for val in range(5, 21):
        acts = []
        for n in range(2, 7):
            hand = generate_hard_hand(val, n)
            if not hand:
                acts.append(acts[-1] if acts else "Hit")
            else:
                dstate = deck_remove(initial_deck(), hand + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
                _, a, _, _ = ev_play(hand, up_idx, 0, dstate, can_surrender=False)
                acts.append(a)
        
        base_not = get_notation_from_acts(acts)
        
        hand2 = generate_hard_hand(val, 2)
        if hand2:
            dstate2 = deck_remove(initial_deck(), hand2 + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
            _, a2_true, evs_post, evs_init = ev_play(hand2, up_idx, 0, dstate2, can_surrender=True)
            results['evs'][f'hard_{val}'] = evs_post
            results['ev_init'][f'hard_{val}'] = evs_init
        else:
            a2_true = acts[0]
            
        if a2_true == "LateSurrender":
            notation = f"R{base_not.lower()}"
        elif a2_true == "EarlySurrender":
            notation = f"r{base_not.lower()}"
        else:
            notation = base_not
        
        # 6-7-8 and 7-7-7 variation mapping
        if val == 13:
            sh = (5, 6) # 6-7
            dstate_sh = deck_remove(initial_deck(), sh + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
            _, a_sh, _, _ = ev_play(sh, up_idx, 0, dstate_sh, can_surrender=True)
            if a_sh != a2_true:
                notation += f"{char_a(a_sh).lower()}67"
        elif val == 14:
            sh = (5, 7) # 6-8
            dstate_sh = deck_remove(initial_deck(), sh + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
            _, a_sh, _, _ = ev_play(sh, up_idx, 0, dstate_sh, can_surrender=True)
            if a_sh != a2_true:
                notation += f"{char_a(a_sh).lower()}68"
        elif val == 15:
            sh = (6, 7) # 7-8
            dstate_sh = deck_remove(initial_deck(), sh + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
            _, a_sh, _, _ = ev_play(sh, up_idx, 0, dstate_sh, can_surrender=True)
            if a_sh != a2_true:
                notation += f"{char_a(a_sh).lower()}78"

        results[f'hard_{val}'] = notation.center(7)
            
    # Soft
    for val in range(13, 21):
        acts = []
        for n in range(2, 7):
            hand = generate_soft_hand(val, n)
            if not hand:
                acts.append(acts[-1] if acts else "Hit")
            else:
                dstate = deck_remove(initial_deck(), hand + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
                _, a, _, _ = ev_play(hand, up_idx, 0, dstate, can_surrender=False)
                acts.append(a)
        
        base_not = get_notation_from_acts(acts)
        
        hand2 = generate_soft_hand(val, 2)
        if hand2:
            dstate2 = deck_remove(initial_deck(), hand2 + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
            _, a2_true, evs_post, evs_init = ev_play(hand2, up_idx, 0, dstate2, can_surrender=True)
            results['evs'][f'soft_{val}'] = evs_post
            results['ev_init'][f'soft_{val}'] = evs_init
        else:
            a2_true = acts[0]
            
        if a2_true == "LateSurrender":
            notation = f"R{base_not.lower()}"
        elif a2_true == "EarlySurrender":
            notation = f"r{base_not.lower()}"
        else:
            notation = base_not
        results[f'soft_{val}'] = notation.center(7)

    # Pairs
    for p_idx in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
        hand = (p_idx, p_idx)
        dstate = deck_remove(initial_deck(), hand + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
        _, action, evs_post, evs_init = ev_play(hand, up_idx, 0, dstate, can_surrender=True)
        results['evs'][f'pair_{RANKS[p_idx]}'] = evs_post
        results['ev_init'][f'pair_{RANKS[p_idx]}'] = evs_init
        
        if action == "Split":
            notation = "P"
        elif action == "LateSurrender":
            _, a_no, _, _ = ev_play(hand, up_idx, 0, dstate, can_surrender=False)
            notation = f"R{char_a(a_no).lower()}"
        elif action == "EarlySurrender":
            _, a_no, _, _ = ev_play(hand, up_idx, 0, dstate, can_surrender=False)
            notation = f"r{char_a(a_no).lower()}"
        else:
            notation = char_a(action)
            
        results[f'pair_{RANKS[p_idx]}'] = notation.center(7)

    # Rescue
    for val in range(12, 18):
        hand = generate_hard_hand(val, 3) 
        if not hand:
            results[f'rescue_{val}'] = "Stand".center(7)
            continue
        dstate = deck_remove(initial_deck(), hand + (up_idx,)) if NUM_DECKS > 0 else initial_deck()
        st_ev = ev_stand(hand, up_idx, 0, dstate, is_doubled=True)
        if st_ev < -0.5:
            results[f'rescue_{val}'] = "Rescue".center(7)
        else:
            results[f'rescue_{val}'] = "Stand".center(7)

    return up_idx, results

if __name__ == '__main__':
    print(f"Computing comprehensive basic strategy for Fun 21 ({NUM_DECKS}-Deck Shoe)...\n")
    up_idxes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
    
    with multiprocessing.Pool(processes=10) as pool:
        all_res = dict(pool.map(compute_column, up_idxes))

    hdr_strat = "   | " + " ".join(f"{RANKS[u]:^7}" for u in up_idxes)
    hdr_ev    = "   | " + " ".join(f"{RANKS[u]:^7}" for u in up_idxes[:8]) + " " + "T".center(7) + " " + "A".center(7) + " " + "Ti".center(7) + " " + "Ai".center(7)

    def ev_cell(evs, act):
        v = evs.get(act, None)
        return f"{v:+.3f}".center(7) if v is not None else "  --- ".center(7)

    # ── STRATEGY TABLES ──────────────────────────────────────────────────────
    print("=" * 80)
    print(f"  BASIC STRATEGY ({NUM_DECKS}-DECK SHOE)")
    print("=" * 80)

    print("\nHard Totals:")
    print(hdr_strat)
    for val in range(5, 21):
        row = f"{val:>2} | "
        for up in up_idxes: row += all_res[up][f'hard_{val}'] + " "
        print(row)

    print("\nSoft Totals:")
    print("    | " + " ".join(f"{RANKS[u]:^7}" for u in up_idxes))
    for val in range(13, 21):
        row = f"A,{val-11} | "
        for up in up_idxes: row += all_res[up][f'soft_{val}'] + " "
        print(row)

    print("\nPairs:")
    print("    | " + " ".join(f"{RANKS[u]:^7}" for u in up_idxes))
    for p_idx in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
        row = f"{RANKS[p_idx]},{RANKS[p_idx]} | "
        for up in up_idxes: row += all_res[up][f'pair_{RANKS[p_idx]}'] + " "
        print(row)

    print("\nDouble Down Rescue:")
    print("    | " + " ".join(f"{RANKS[u]:^7}" for u in up_idxes))
    for val in range(12, 18):
        row = f"{val:>2} | "
        for up in up_idxes:
            row += all_res[up][f'rescue_{val}'] + " "
        print(row)

    # ── HARD TOTALS EVs ───────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print(f"  HARD TOTALS - ACTION EVs ({NUM_DECKS}-DECK SHOE)")
    print("=" * 80)
    for act in ["Hit", "Stand", "Double"]:
        print(f"\n{act}:")
        print(hdr_ev)
        for val in range(5, 21):
            row = f"{val:>2} | "
            for up in up_idxes[:8]:
                row += ev_cell(all_res[up]['evs'].get(f'hard_{val}', {}), act) + " "
            row += ev_cell(all_res[9]['evs'].get(f'hard_{val}', {}), act) + " "
            row += ev_cell(all_res[0]['evs'].get(f'hard_{val}', {}), act) + " "
            row += ev_cell(all_res[9]['ev_init'].get(f'hard_{val}', {}), act) + " "
            row += ev_cell(all_res[0]['ev_init'].get(f'hard_{val}', {}), act) + " "
            print(row)

    # ── SOFT TOTALS EVs ───────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print(f"  SOFT TOTALS - ACTION EVs ({NUM_DECKS}-DECK SHOE)")
    print("=" * 80)
    for act in ["Hit", "Stand", "Double"]:
        print(f"\n{act}:")
        print(hdr_ev)
        for val in range(13, 21):
            row = f"A,{val-11} | "
            for up in up_idxes[:8]:
                row += ev_cell(all_res[up]['evs'].get(f'soft_{val}', {}), act) + " "
            row += ev_cell(all_res[9]['evs'].get(f'soft_{val}', {}), act) + " "
            row += ev_cell(all_res[0]['evs'].get(f'soft_{val}', {}), act) + " "
            row += ev_cell(all_res[9]['ev_init'].get(f'soft_{val}', {}), act) + " "
            row += ev_cell(all_res[0]['ev_init'].get(f'soft_{val}', {}), act) + " "
            print(row)

    # ── PAIRS EVs ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print(f"  PAIRS - ACTION EVs ({NUM_DECKS}-DECK SHOE)")
    print("=" * 80)
    for act in ["Hit", "Stand", "Double", "Split"]:
        print(f"\n{act}:")
        print(hdr_ev)
        for p_idx in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
            row = f"{RANKS[p_idx]},{RANKS[p_idx]} | "
            for up in up_idxes[:8]:
                row += ev_cell(all_res[up]['evs'].get(f'pair_{RANKS[p_idx]}', {}), act) + " "
            row += ev_cell(all_res[9]['evs'].get(f'pair_{RANKS[p_idx]}', {}), act) + " "
            row += ev_cell(all_res[0]['evs'].get(f'pair_{RANKS[p_idx]}', {}), act) + " "
            row += ev_cell(all_res[9]['ev_init'].get(f'pair_{RANKS[p_idx]}', {}), act) + " "
            row += ev_cell(all_res[0]['ev_init'].get(f'pair_{RANKS[p_idx]}', {}), act) + " "
            print(row)

    # ── HOUSE EDGE ────────────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print(f"  HOUSE EDGE ({NUM_DECKS}-DECK SHOE)")
    print("=" * 80)

    # ── Parse chart notation into (card_count_threshold, action) step lists ──
    _CHAR_TO_ACT = {
        'S': 'Stand', 'H': 'Hit', 'D': 'Double', 'R': 'LateSurrender', 'r': 'EarlySurrender', 'P': 'Split',
        's': 'Stand', 'h': 'Hit', 'd': 'Double', 'p': 'Split', 'S': 'Stand', 'H': 'Hit'
    }

    def parse_notation(notation):
        """Return sorted list of (from_num_cards, action) for a notation string."""
        notation = notation.strip()
        if not notation: return [(2, 'Hit')]
        base = _CHAR_TO_ACT.get(notation[0], 'Hit')
        steps = [(2, base)]
        i = 1
        while i < len(notation):
            c = notation[i]
            if c.islower() and c in _CHAR_TO_ACT:
                fallback = _CHAR_TO_ACT[c]
                j = i + 1
                while j < len(notation) and notation[j].isdigit():
                    j += 1
                if j > i + 1:
                    steps.append((int(notation[i+1:j]), fallback))
                i = j
                while i < len(notation) and (notation[i].isalpha() and not notation[i].isupper()):
                    i += 1
            else:
                i += 1
        return sorted(steps)

    def action_for_n(steps, num_cards, can_surrender):
        """Return chart action given parsed steps, card count, and surrender availability."""
        act = steps[0][1]
        for threshold, a in steps:
            if num_cards >= threshold:
                act = a
        if (act == 'LateSurrender' or act == 'EarlySurrender') and not can_surrender:
            # Fall to next step beyond 2-card threshold, or default Hit
            act = 'Hit'
            for threshold, a in steps:
                if threshold > 2:
                    act = a
                    break
        if act == 'Split' and num_cards > 2:
            act = 'Hit'
        return act

    # Build lookup: (val, is_soft, pair_rank_or_None, upcard_idx) → steps
    chart_lookup = {}
    for up in up_idxes:
        res = all_res[up]
        for val in range(5, 21):
            s = parse_notation(res.get(f'hard_{val}', 'H'))
            chart_lookup[(val, False, None, up)] = s
        for val in range(13, 21):
            s = parse_notation(res.get(f'soft_{val}', 'H'))
            chart_lookup[(val, True, None, up)] = s
        for p in RANKS:
            s = parse_notation(res.get(f'pair_{p}', 'H'))
            chart_lookup[('pair', p, up)] = s

    # ── Chart-following recursive EV ─────────────────────────────────────────
    chart_fun21_memo = {}

    def chart_fun21_ev(hand, upcard_idx, num_splits, deck_state, can_surrender=True):
        state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surrender, deck_state)
        if state in chart_fun21_memo: return chart_fun21_memo[state]

        val, is_soft = get_hand_total(hand)
        if val >= 21:
            res_ev = ev_stand(hand, upcard_idx, num_splits, deck_state)
            chart_fun21_memo[state] = res_ev
            return res_ev

        deck_size = sum(deck_state)
        num_cards = len(hand)

        # Determine chart action
        # Only consider pair splitting if we haven't hit the split limit (max 5 hands = 4 splits)
        is_pair = (num_cards == 2 and RANK_VALUES[hand[0]] == RANK_VALUES[hand[1]]
                   and num_splits < 4)
        if is_pair:
            pair_rank = RANKS[hand[0]]
            steps = chart_lookup.get(('pair', pair_rank, upcard_idx), [(2,'Hit')])
        elif is_soft:
            steps = chart_lookup.get((val, True, None, upcard_idx), [(2,'Hit')])
        else:
            steps = chart_lookup.get((min(val,20), False, None, upcard_idx), [(2,'Hit')])

        action = action_for_n(steps, num_cards, can_surrender)
        # Enforce split limit safety net
        if action == 'Split' and num_splits >= 4:
            action = 'Hit'

        if action == 'LateSurrender' or action == 'EarlySurrender':
            result = -0.5
        elif action == 'Stand':
            result = ev_stand(hand, upcard_idx, num_splits, deck_state)
        elif action == 'Hit':
            result = 0.0
            for i in range(10):
                count = deck_state[i]
                if count == 0: continue
                prob = count / deck_size
                new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
                result += prob * chart_fun21_ev(hand + (i,), upcard_idx, num_splits,
                                                  new_deck, can_surrender=False)
        elif action == 'Double':
            result = 0.0
            for i in range(10):
                count = deck_state[i]
                if count == 0: continue
                prob = count / deck_size
                new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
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
                new_deck = deck_state if NUM_DECKS == 0 else (deck_state[:i] + (count - 1,) + deck_state[i+1:])
                one_hand_ev += prob * chart_fun21_ev((c, i), upcard_idx, num_splits + 1,
                                                      new_deck, can_surrender=False)
            result = 2.0 * one_hand_ev
        else:
            result = ev_stand(hand, upcard_idx, num_splits, deck_state)

        # Dealer BJ adjustment (initial 2-card root hand only)
        if num_cards == 2 and num_splits == 0 and can_surrender:
            p_bj = 0.0
            if upcard_idx == 0:   p_bj = deck_state[9] / deck_size
            elif upcard_idx == 9: p_bj = deck_state[0] / deck_size
            if p_bj > 0:
                is_player_bj = (val == 21)
                bj_pay = 1.5 if is_player_bj else -1.0
                if action != 'LateSurrender' and action != 'EarlySurrender':
                    result = p_bj * bj_pay + (1.0 - p_bj) * result

        chart_fun21_memo[state] = result
        return result

    # ── Compute optimal and chart HEs ─────────────────────────────────────────
    deck_start = initial_deck()
    total_cards = sum(deck_start)
    optimal_ev = 0.0
    chart_ev_full = 0.0

    for c1 in range(10):
        prob_c1 = deck_start[c1] / total_cards
        if prob_c1 == 0: continue
        deck_1 = deck_start if NUM_DECKS == 0 else (deck_start[:c1] + (deck_start[c1] - 1,) + deck_start[c1+1:])
        for c2 in range(10):
            prob_c2 = deck_1[c2] / (total_cards - (1 if NUM_DECKS > 0 else 0))
            if prob_c2 == 0: continue
            deck_2 = deck_1 if NUM_DECKS == 0 else (deck_1[:c2] + (deck_1[c2] - 1,) + deck_1[c2+1:])
            for up in range(10):
                prob_up = deck_2[up] / (total_cards - (2 if NUM_DECKS > 0 else 0))
                if prob_up == 0: continue
                deck_3 = deck_2 if NUM_DECKS == 0 else (deck_2[:up] + (deck_2[up] - 1,) + deck_2[up+1:])
                prob = prob_c1 * prob_c2 * prob_up
                opt_ev_val, _, _, _ = ev_play((c1, c2), up, 0, deck_3, can_surrender=True)
                optimal_ev += prob * opt_ev_val
                c_ev_val = chart_fun21_ev((c1, c2), up, 0, deck_3, can_surrender=True)
                chart_ev_full += prob * c_ev_val

    opt_he   = -optimal_ev * 100
    chart_he = -chart_ev_full * 100

    print(f"  Optimal House Edge:                         {opt_he:.6f}%")
    print(f"  Fun 21 Chart House Edge:                    {chart_he:.6f}%")
    print(f"\n  Cost of Following Chart vs Optimal:         {(chart_he - opt_he)*100:.4f} basis points")
