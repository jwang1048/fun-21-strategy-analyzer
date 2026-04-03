import itertools
import sys
import multiprocessing
import io
import os
from functools import lru_cache

# Configuration
NUM_DECKS = 6

RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T']
RANK_VALUES = {
    0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 8, 8: 9, 9: 10
}

multi_seed = 0

def initial_deck(tc=0):
    if NUM_DECKS == 0:
        return (1, 1, 1, 1, 1, 1, 1, 1, 1, 3)
    cards_per_rank = 4 * NUM_DECKS
    tens_per_deck = 12 * NUM_DECKS
    base = [cards_per_rank] * 9 + [tens_per_deck]
    if tc == 0:
        return tuple(base)
    
    rc = int(round(tc * NUM_DECKS)) # Approximate remaining decks as full shoe
    d = list(base)
    high_idx = [0, 9]
    low_idx = [2, 3, 4, 5]
    global multi_seed
    
    # Positive RC means we have removed MORE low cards.
    # Negative RC means we have removed MORE high cards.
    for _ in range(abs(rc)):
        if rc > 0:
            i_l = low_idx[multi_seed % len(low_idx)]
            if d[i_l] > 0:
                d[i_l] -= 1
        else:
            i_h = high_idx[multi_seed % len(high_idx)]
            if d[i_h] > 0:
                d[i_h] -= 1
        multi_seed += 1
    return tuple(d)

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
    ts = sum(deck_state)
    for i in range(10):
        c = deck_state[i]
        if c == 0:
            continue
        p = c / ts
        nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
        v = RANK_VALUES[i]
        nt, ns = total + v, is_soft
        if i == 0 and not is_soft and nt <= 11:
            nt += 10
            ns = True
        sub = get_dealer_probs(nt, ns, nd)
        for o in res:
            res[o] += p * sub[o]
    dealer_memo[state] = res
    return res

dealer_upcard_probs_cache = {}

def get_dealer_probs_given_upcard(upcard_idx, deck_state):
    state = (upcard_idx, deck_state)
    if state in dealer_upcard_probs_cache:
        return dealer_upcard_probs_cache[state]
    res = {'Bust': 0.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
    ts = sum(deck_state)
    uv = RANK_VALUES[upcard_idx]
    if upcard_idx == 0:
        vs = ts - deck_state[9]
        if vs > 0:
            for i in range(9):
                c = deck_state[i]
                if c == 0:
                    continue
                p = c / vs
                nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
                sub = get_dealer_probs(11 + RANK_VALUES[i], True, nd)
                for o in res:
                    res[o] += p * sub[o]
    elif upcard_idx == 9:
        vs = ts - deck_state[0]
        if vs > 0:
            for i in range(1, 10):
                c = deck_state[i]
                if c == 0:
                    continue
                p = c / vs
                nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
                sub = get_dealer_probs(10 + RANK_VALUES[i], False, nd)
                for o in res:
                    res[o] += p * sub[o]
    else:
        for i in range(10):
            c = deck_state[i]
            if c == 0:
                continue
            p = c / ts
            nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
            nt, ns = uv + RANK_VALUES[i], (i == 0)
            if ns:
                nt += 10
            sub = get_dealer_probs(nt, ns, nd)
            for o in res:
                res[o] += p * sub[o]
    dealer_upcard_probs_cache[state] = res
    return res

play_memo = {}

def get_hand_total(hand):
    val = sum(RANK_VALUES[i] for i in hand)
    is_soft = (0 in hand and val <= 11)
    if is_soft:
        val += 10
    return val, is_soft

def ev_stand(hand, upcard_idx, num_splits, deck_state, is_doubled=False):
    val, _ = get_hand_total(hand)
    if val > 21:
        return -1.0
    if val == 21:
        if len(hand) == 2 and num_splits == 0 and not is_doubled:
            return 1.5
        if len(hand) >= 5 and num_splits == 0 and not is_doubled:
            return 1.5
        sh = tuple(sorted(hand))
        if (sh == (5, 6, 7) or sh == (6, 6, 6)) and num_splits == 0 and not is_doubled:
            return 1.5 
        return 1.0 
    dist = get_dealer_probs_given_upcard(upcard_idx, deck_state)
    ev = dist['Bust'] * 1.0
    for dv in range(17, 22):
        if dv < val:
            ev += dist[dv] * 1.0
        elif dv > val:
            ev += dist[dv] * -1.0
    return ev

def ev_play(hand, upcard_idx, num_splits, deck_state, can_surr=True):
    state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surr, deck_state)
    if state in play_memo:
        return play_memo[state]
    val, _ = get_hand_total(hand)
    if val >= 21:
        ev_st = ev_stand(hand, upcard_idx, num_splits, deck_state)
        return (ev_st, "Stand", {"Stand": ev_st}, {"Stand": ev_st})
    evs = {}
    evs["Stand"] = ev_stand(hand, upcard_idx, num_splits, deck_state)
    ts = sum(deck_state)
    hev = 0.0
    for i in range(10):
        c = deck_state[i]
        if c == 0:
            continue
        p = c / ts
        nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
        se, _, _, _ = ev_play(hand + (i,), upcard_idx, num_splits, nd, False)
        hev += p * se
    evs["Hit"] = hev
    dev = 0.0
    for i in range(10):
        c = deck_state[i]
        if c == 0:
            continue
        p = c / ts
        nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
        nh = hand + (i,)
        vn, _ = get_hand_total(nh)
        if vn > 21:
            dev += p * (-2.0)
        else:
            se = ev_stand(nh, upcard_idx, num_splits, nd, True)
            dev += p * max(se * 2.0, -1.0)
    evs["Double"] = dev
    if len(hand) == 2 and hand[0] == hand[1] and num_splits < 4:
        c = hand[0]
        ohev = 0.0
        for i in range(10):
            ci = deck_state[i]
            if ci == 0:
                continue
            p = ci / ts
            di = (deck_state[:i] + (ci - 1,) + deck_state[i+1:])
            e, _, _, _ = ev_play((c, i), upcard_idx, num_splits + 1, di, False)
            ohev += p * e
        evs["Split"] = 2.0 * ohev
    ba = max(evs, key=evs.get)
    bev = evs[ba]
    if len(hand) == 2 and num_splits == 0:
        pbj = (deck_state[9]/ts if upcard_idx==0 else (deck_state[0]/ts if upcard_idx==9 else 0.0))
        is_pbj = (val == 21)
        ev_dbj = 1.5 if is_pbj else -1.0
        evi = {k: pbj * ev_dbj + (1.0 - pbj) * v for k, v in evs.items()}
        if can_surr:
            es_ev = -0.5
            ls_ev = pbj * (-1.0) + (1.0 - pbj) * (-0.5)
            evi["LateSurrender"] = ls_ev
            evi["EarlySurrender"] = es_ev
            
            if bev < -0.5:
                # Indicates player should BOTH Early and Late Surrender (R)
                res = (es_ev, "LateSurrender", evs, evi)
                play_memo[state] = res
                return res
            elif evi[ba] < -0.5:
                # Indicates Early Surrender Only (r)
                res = (es_ev, "EarlySurrender", evs, evi)
                play_memo[state] = res
                return res
        res = (evi[ba], ba, evs, evi)
        play_memo[state] = res
        return res
    res = (bev, ba, evs, evs)
    play_memo[state] = res
    return res

def char_a(action):
    if action == "Stand": return "S"
    if action == "Hit": return "H"
    if action == "Double": return "D"
    if action == "LateSurrender": return "R"
    if action == "EarlySurrender": return "r"
    if action == "Split": return "P"
    return "?"

def get_notation_from_acts(acts):
    # acts = [a2_surr, a2_nosurr, a3, a4, a5, a6]
    a2_s = acts[0]
    a2_ns = acts[1]
    
    if a2_s in ["LateSurrender", "EarlySurrender"]:
        base = f"{char_a(a2_s)}{char_a(a2_ns).lower()}"
    else:
        base = char_a(a2_s)
        if a2_s == "Split":
            base = "P"

    cidx = -1
    for i in range(2, 6):
        if acts[i] != a2_ns:
            cidx = i
            break
            
    if cidx == -1:
        return base
        
    act_c = char_a(acts[cidx]).lower()
    return f"{base}{act_c}{cidx+1}"

def generate_hard_hand(val, length):
    for comb in itertools.combinations_with_replacement(range(10), length):
        v, s = get_hand_total(comb)
        if v == val and not s:
            return comb
    return None

from math import factorial as _fact

def weighted_soft_action(v, n, up_idx, dk):
    """Return the probability-weighted best action for an n-card soft-v hand.

    Enumerates ALL valid n-card soft-v compositions, weights each by
    the probability of being dealt that composition given the current shoe,
    then returns the action that maximises the weighted expected value.
    This avoids the bias of picking a single canonical composition.
    """
    dk_no_up = deck_remove(dk, (up_idx,))
    ds_no_up = sum(dk_no_up)

    weighted_evs = {}   # action -> sum of P(comp) * EV(action | comp)
    total_weight = 0.0

    for h in itertools.combinations_with_replacement(range(10), n):
        ht, hs = get_hand_total(h)
        if ht != v or not hs:
            continue

        # --- Probability of this unordered composition ---
        deck_copy = list(dk_no_up)
        prob = 1.0
        ds = ds_no_up
        valid = True
        for card in h:
            if deck_copy[card] <= 0:
                valid = False
                break
            prob *= deck_copy[card] / ds
            deck_copy[card] -= 1
            ds -= 1
        if not valid or prob <= 0.0:
            continue

        # Multinomial coefficient: n! / (k1! * k2! * ...)
        counts = {}
        for c in h:
            counts[c] = counts.get(c, 0) + 1
        multi = _fact(n)
        for cnt in counts.values():
            multi //= _fact(cnt)
        prob *= multi

        # --- EVs for each action via ev_play ---
        dk_hand = deck_remove(dk_no_up, h)
        _, _, pre_bj_evs, _ = ev_play(h, up_idx, 0, dk_hand, False)
        # pre_bj_evs keys: 'Stand', 'Hit', 'Double' (no Split for non-pairs, no Surr for n>2)
        for action, ev in pre_bj_evs.items():
            if action in ('Stand', 'Hit', 'Double'):
                weighted_evs[action] = weighted_evs.get(action, 0.0) + prob * ev

        total_weight += prob

    if total_weight <= 0.0 or not weighted_evs:
        return None

    best = max(weighted_evs, key=lambda a: weighted_evs[a] / total_weight)
    return best


def weighted_hard_2card(v, up_idx, dk):
    """Probability-weighted actions and EV dicts for a 2-card hard-v hand.

    Returns (a_with_surr, a_no_surr, pre_bj_evs, post_bj_evs) where the EVs
    are probability-weighted averages across all valid 2-card hard-v compositions.
    """
    dk_no_up = deck_remove(dk, (up_idx,))
    ds_no_up = sum(dk_no_up)
    pre_evs_w = {}   # Hand action EVs before BJ adjustment (Stand/Hit/Double/Split)
    post_evs_w = {}  # BJ-adjusted EVs including surrender options
    total_weight = 0.0

    for h in itertools.combinations_with_replacement(range(10), 2):
        ht, hs = get_hand_total(h)
        if ht != v or hs:  # must be a hard total
            continue
        if h[0] == h[1]:    # pairs are handled by the separate pairs table
            continue
        # Bonus-eligible hands get their own h67/h68/h78 annotation and must be
        # excluded here so their inflated hit EV (from the 6-7-8 bonus payout)
        # doesn't corrupt the base weighted action.
        if v == 13 and h == (5, 6):   # 6+7 → h67 bonus
            continue
        if v == 14 and h == (5, 7):   # 6+8 → h68 bonus
            continue
        if v == 15 and h == (6, 7):   # 7+8 → h78 bonus
            continue

        deck_copy = list(dk_no_up)
        prob = 1.0
        ds = ds_no_up
        valid = True
        for card in h:
            if deck_copy[card] <= 0:
                valid = False
                break
            prob *= deck_copy[card] / ds
            deck_copy[card] -= 1
            ds -= 1
        if not valid or prob <= 0.0:
            continue

        # 2-card multinomial: 2 orderings if distinct, 1 if pair
        prob *= 1 if h[0] == h[1] else 2

        dk_hand = deck_remove(dk_no_up, h)
        _, _, pre_evs, post_evs = ev_play(h, up_idx, 0, dk_hand, True)

        for action, ev in pre_evs.items():
            pre_evs_w[action] = pre_evs_w.get(action, 0.0) + prob * ev
        for action, ev in post_evs.items():
            post_evs_w[action] = post_evs_w.get(action, 0.0) + prob * ev

        total_weight += prob

    if total_weight <= 0.0:
        return 'Hit', 'Hit', {}, {}

    for a in pre_evs_w:
        pre_evs_w[a] /= total_weight
    for a in post_evs_w:
        post_evs_w[a] /= total_weight

    # --- Determine actions, mirroring ev_play's surrender threshold logic ---
    # Best non-surrender action from weighted pre-BJ EVs
    non_surr_pre = {a: e for a, e in pre_evs_w.items()
                    if a not in ('LateSurrender', 'EarlySurrender')}
    if not non_surr_pre:
        return 'Hit', 'Hit', pre_evs_w, post_evs_w

    a_no_surr = max(non_surr_pre, key=lambda a: non_surr_pre[a])
    best_pre_bj_ev   = non_surr_pre[a_no_surr]
    # BJ-adjusted EV for that same action (from weighted post_evs)
    best_post_bj_ev  = post_evs_w.get(a_no_surr, best_pre_bj_ev)

    # Apply the same -0.5 thresholds ev_play uses
    if best_pre_bj_ev < -0.5:
        a_surr = 'LateSurrender'       # R: surrender even without BJ
    elif best_post_bj_ev < -0.5:
        a_surr = 'EarlySurrender'      # r: surrender only to avoid BJ risk
    else:
        a_surr = a_no_surr

    return a_surr, a_no_surr, pre_evs_w, post_evs_w


def weighted_hard_action(v, n, up_idx, dk):
    """Probability-weighted best action for an n-card (n>=3) hard-v hand.

    Mirrors weighted_soft_action but filters for hard (non-soft) totals.
    """
    dk_no_up = deck_remove(dk, (up_idx,))
    ds_no_up = sum(dk_no_up)
    weighted_evs = {}
    total_weight = 0.0

    for h in itertools.combinations_with_replacement(range(10), n):
        ht, hs = get_hand_total(h)
        if ht != v or hs:  # must be hard
            continue

        deck_copy = list(dk_no_up)
        prob = 1.0
        ds = ds_no_up
        valid = True
        for card in h:
            if deck_copy[card] <= 0:
                valid = False
                break
            prob *= deck_copy[card] / ds
            deck_copy[card] -= 1
            ds -= 1
        if not valid or prob <= 0.0:
            continue

        counts = {}
        for c in h:
            counts[c] = counts.get(c, 0) + 1
        multi = _fact(n)
        for cnt in counts.values():
            multi //= _fact(cnt)
        prob *= multi

        dk_hand = deck_remove(dk_no_up, h)
        _, _, pre_evs, _ = ev_play(h, up_idx, 0, dk_hand, False)

        for action, ev in pre_evs.items():
            if action in ('Stand', 'Hit', 'Double'):
                weighted_evs[action] = weighted_evs.get(action, 0.0) + prob * ev

        total_weight += prob

    if total_weight <= 0.0 or not weighted_evs:
        return None

    return max(weighted_evs, key=lambda a: weighted_evs[a] / total_weight)

chart_fun21_memo = {}
def chart_fun21_ev(hand, upcard_idx, num_splits, deck_state, lookup, can_surrender=True):
    state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surrender, deck_state)
    if state in chart_fun21_memo:
        return chart_fun21_memo[state]
    val, is_soft = get_hand_total(hand)
    if val >= 21:
        res_ev = ev_stand(hand, upcard_idx, num_splits, deck_state)
        chart_fun21_memo[state] = res_ev
        return res_ev
    
    num_cards = len(hand)
    if num_cards == 2 and hand[0] == hand[1] and num_splits < 4:
        key = f"pair_{RANKS[hand[0]]}"
    elif is_soft:
        key = f"soft_{val}"
    else:
        key = f"hard_{val}"

    act = lookup[upcard_idx].get(key, "Hit").strip()
    
    sh = tuple(sorted(hand))
    force_bonus_hit = False
    if "h67" in act and sh == (5, 6): force_bonus_hit = True
    if "h68" in act and sh == (5, 7): force_bonus_hit = True
    if "h78" in act and sh == (6, 7): force_bonus_hit = True
    
    act_parse = act.replace("h67", "").replace("h68", "").replace("h78", "")

    primary_act = 'H'
    fallback_act = None
    thresh_act = None
    thresh_val = 99
    
    i = 0
    if i < len(act_parse):
        primary_act = act_parse[i]
        i += 1
        
    if primary_act in ['R', 'r']:
        if i < len(act_parse) and act_parse[i].isalpha() and act_parse[i].islower():
            fallback_act = act_parse[i]
            i += 1
            
    if i < len(act_parse) and act_parse[i].isalpha() and act_parse[i].islower():
        thresh_act = act_parse[i]
        i += 1
        if i < len(act_parse) and act_parse[i].isdigit():
            thresh_val = int(act_parse[i:])
            
    if force_bonus_hit:
        act_char = 'H'
    elif thresh_act and num_cards >= thresh_val:
        act_char = thresh_act.upper()
    else:
        if primary_act in ['R', 'r']:
            if can_surrender:
                act_char = primary_act.upper()
            else:
                act_char = fallback_act.upper() if fallback_act else 'H'
        else:
            act_char = primary_act.upper()

    if act_char == 'P': action = "Split"
    elif act_char == 'S': action = "Stand"
    elif act_char == 'D': action = "Double"
    elif act_char == 'R': action = "Surrender"
    else: action = "Hit"

    deck_size = sum(deck_state)
    if action == "Surrender":
        res = -0.5
    elif action == "Stand":
        res = ev_stand(hand, upcard_idx, num_splits, deck_state)
    elif action == "Hit":
        res = 0.0
        for i in range(10):
            c = deck_state[i]
            if c == 0:
                continue
            p = c / deck_size
            nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
            res += p * chart_fun21_ev(hand + (i,), upcard_idx, num_splits, nd, lookup, False)
    elif action == "Double":
        res = 0.0
        for i in range(10):
            c = deck_state[i]
            if c == 0:
                continue
            p = c / deck_size
            nd = (deck_state[:i] + (c - 1,) + deck_state[i+1:])
            nh = hand + (i,)
            nv, _ = get_hand_total(nh)
            if nv > 21:
                res += p * (-2.0)
            else:
                res += p * max(ev_stand(nh, upcard_idx, num_splits, nd, True) * 2.0, -1.0)
    elif action == "Split":
        res = 0.0
        c = hand[0]
        for i in range(10):
            count = deck_state[i]
            if count == 0:
                continue
            p = count / deck_size
            nd = (deck_state[:i] + (count - 1,) + deck_state[i+1:])
            res += p * chart_fun21_ev((c, i), upcard_idx, num_splits + 1, nd, lookup, False)
        res *= 2.0
    else:
        res = ev_stand(hand, upcard_idx, num_splits, deck_state)
    
    if len(hand) == 2 and num_splits == 0:
        ts = sum(deck_state)
        pbj = (deck_state[9]/ts if upcard_idx==0 else (deck_state[0]/ts if upcard_idx==9 else 0.0))
        is_pbj = (val == 21)
        ev_dbj = 1.5 if is_pbj else -1.0
        
        if action == "Surrender" and (act_char == 'R' or act_char == 'r'):
            res = -0.5
        else:
            res = pbj * ev_dbj + (1.0 - pbj) * res

    chart_fun21_memo[state] = res
    return res

def deck_remove(deck, indices):
    if not deck: return deck
    l = list(deck)
    for i in indices:
        l[i] = max(0, l[i] - 1)
    return tuple(l)

def compute_column(args):
    up_idx, tc = args
    dk = initial_deck(tc)
    results = {'evs': {}, 'ev_init': {}}
    for v in range(5, 21):
        acts = []
        a2_s, a2_ns, pre_evs, post_evs = weighted_hard_2card(v, up_idx, dk)
        acts.extend([a2_s, a2_ns])
        results['evs'][f'hard_{v}'] = pre_evs
        results['ev_init'][f'hard_{v}'] = post_evs

        for n in range(3, 7):
            a = weighted_hard_action(v, n, up_idx, dk)
            acts.append(a if a is not None else acts[-1])
            
        base_not = get_notation_from_acts(acts)
        bonus_not = ""
        if v == 13:
            h67 = (5, 6)
            _, a_67, _, _ = ev_play(h67, up_idx, 0, deck_remove(dk, h67 + (up_idx,)), False)
            if a_67 == "Hit" and not base_not.startswith("H") and not base_not.endswith("H") and not acts[1] == "Hit":
                bonus_not = "h67"
        elif v == 14:
            h68 = (5, 7)
            _, a_68, _, _ = ev_play(h68, up_idx, 0, deck_remove(dk, h68 + (up_idx,)), False)
            if a_68 == "Hit" and not base_not.startswith("H") and not base_not.endswith("H") and not acts[1] == "Hit":
                bonus_not = "h68"
        elif v == 15:
            h78 = (6, 7)
            _, a_78, _, _ = ev_play(h78, up_idx, 0, deck_remove(dk, h78 + (up_idx,)), False)
            if a_78 == "Hit" and not base_not.startswith("H") and not base_not.endswith("H") and not acts[1] == "Hit":
                bonus_not = "h78"
                
        results[f'hard_{v}'] = (base_not + bonus_not).center(7)

    for v in range(13, 21):
        acts = []
        h2 = (0, v-12)
        d2 = deck_remove(dk, h2 + (up_idx,))
        _, a2_s, _, _ = ev_play(h2, up_idx, 0, d2, True)
        _, a2_ns, p, i = ev_play(h2, up_idx, 0, d2, False)
        acts.extend([a2_s, a2_ns])
        results['evs'][f'soft_{v}'], results['ev_init'][f'soft_{v}'] = p, i
        
        for n in range(3, 7):
            a = weighted_soft_action(v, n, up_idx, dk)
            acts.append(a if a is not None else acts[-1])
        results[f'soft_{v}'] = get_notation_from_acts(acts).center(7)

    for pidx in range(10):
        h = (pidx, pidx)
        d_pair = deck_remove(dk, h + (up_idx,))
        _, a2_s, _, _ = ev_play(h, up_idx, 0, d_pair, True)
        _, a2_ns, p, i = ev_play(h, up_idx, 0, d_pair, False)
        
        if a2_s in ["LateSurrender", "EarlySurrender"]:
            res_str = f"{char_a(a2_s)}{char_a(a2_ns).lower()}"
        else:
            res_str = char_a(a2_ns)
            if a2_ns == "Split":
                res_str = "P"
                
        results[f'pair_{RANKS[pidx]}'] = res_str.center(7)
        results['evs'][f'pair_{RANKS[pidx]}'], results['ev_init'][f'pair_{RANKS[pidx]}'] = p, i
    for v in range(12, 18):
        # h is T (idx 9) + card that makes total v. T=10, so other card value = v-10.
        # RANK_VALUES: index 0=A(1), 1=2(2), ..., idx k = k+1 for k>=1. So index = v-10-1 = v-11.
        h = (9, v - 11)
        d_res = deck_remove(dk, h + (up_idx,))
        st_ev = ev_stand(h, up_idx, 0, d_res, is_doubled=True)
        results[f'rescue_{v}'] = ("Rescue" if st_ev < -0.5 else "Stand").center(7)
    return up_idx, results

def generate_report(tc, fn):
    global play_memo, dealer_memo, dealer_upcard_probs_cache, chart_fun21_memo
    play_memo = {}; dealer_memo = {}; dealer_upcard_probs_cache = {}; chart_fun21_memo = {}
    print(f"Generating TC {tc:+.1f}...")
    u_idxes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
    with multiprocessing.Pool(processes=10) as pool:
        all_res = dict(pool.map(compute_column, [(u, tc) for u in u_idxes]))
    
    print(f"Calculating House Edge for TC {tc:+.1f}...")
    dk_start = initial_deck(tc)
    ts = sum(dk_start)
    optimal_ev = 0.0
    chart_ev_f = 0.0
    
    for c1 in range(10):
        p1 = dk_start[c1] / ts
        if p1 == 0: continue
        dk1 = dk_start if NUM_DECKS == 0 else (dk_start[:c1] + (dk_start[c1] - 1,) + dk_start[c1+1:])
        for c2 in range(10):
            p2 = dk1[c2] / (ts - 1)
            if p2 == 0: continue
            dk2 = dk1 if NUM_DECKS == 0 else (dk1[:c2] + (dk1[c2] - 1,) + dk1[c2+1:])
            for up in range(10):
                pup = dk2[up] / (ts - 2)
                if pup == 0: continue
                dk3 = dk2 if NUM_DECKS == 0 else (dk2[:up] + (dk2[up] - 1,) + dk2[up+1:])
                prob = p1 * p2 * pup
                ev_opt, _, _, _ = ev_play((c1, c2), up, 0, dk3, True)
                optimal_ev += prob * ev_opt
                ev_ch = chart_fun21_ev((c1, c2), up, 0, dk3, all_res, True)
                chart_ev_f += prob * ev_ch

    out = io.StringIO()
    old_s = sys.stdout
    sys.stdout = out
    try:
        print("="*80 + f"\n  BASIC STRATEGY (TC {tc:+.1f})\n" + "="*80)
        hdr = "   | " + " ".join(f"{RANKS[u]:^7}" for u in u_idxes)
        print("\nHard Totals:\n" + hdr)
        for v in range(5, 21):
            print(f"{v:>2} | " + " ".join(all_res[u][f'hard_{v}'] for u in u_idxes))
        print("\nSoft Totals:\n" + hdr)
        for v in range(13, 21):
            print(f"A,{v-11} | " + " ".join(all_res[u][f'soft_{v}'] for u in u_idxes))
        print("\nPairs:\n" + hdr)
        for p in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
            print(f"{RANKS[p]},{RANKS[p]} | " + " ".join(all_res[u][f'pair_{RANKS[p]}'] for u in u_idxes))
        print("\nDouble Down Rescue:\n" + hdr)
        for v in range(12, 18):
            print(f"{v:>2} | " + " ".join(all_res[u][f'rescue_{v}'] for u in u_idxes))
        h_ev = "   | " + " ".join(f"{h:^7}" for h in ["2","3","4","5","6","7","8","9","T","Ti","A","Ai"])
        for ty, lbl in [("hard_", "HARD TOTALS"), ("soft_", "SOFT TOTALS"), ("pair_", "PAIRS")]:
            print("\n" + "="*80 + f"\n  {lbl} - ACTION EVs\n" + "="*80)
            for act in (["Hit", "Stand", "Double", "Split"] if ty=="pair_" else ["Hit", "Stand", "Double"]):
                print(f"\n{act}:\n" + h_ev)
                for h in (range(5, 21) if ty=="hard_" else (range(13, 21) if ty=="soft_" else [RANKS[i] for i in [1,2,3,4,5,6,7,8,9,0]])):
                    row = (f"A,{h-11}" if ty=="soft_" else (f"{h},{h}" if ty=="pair_" else f"{h:>2}")).center(3) + " | "
                    for rl in [1,2,3,4,5,6,7,8,9,"Ti",0,"Ai"]:
                        ei = (9 if rl=="Ti" else (0 if rl=="Ai" else rl))
                        ed = all_res[ei]['ev_init' if (rl in ['Ti','Ai']) else 'evs'].get(f'{ty}{h}', {})
                        row += f"{ed.get(act, -9.0):+.3f}".center(7) + " "
                    print(row)
        print("\nHOUSE EDGE:\n" + "="*80)
        print(f"Optimal House Edge: {-optimal_ev*100:.6f}%")
        print(f"Fun 21 Chart House Edge: {-chart_ev_f*100:.6f}%")
        print(f"\nCost of Following Chart vs Optimal: {(chart_ev_f - optimal_ev)*10000:.4f} bps")
    finally:
        sys.stdout = old_s
    with open(fn, 'w', encoding='utf-8') as f:
        f.write(out.getvalue())
    print(f"Saved {fn}")

if __name__ == '__main__':
    for t in [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0]:
        generate_report(t, f"strategy_6_deck_TC{t:.1f}.txt")
