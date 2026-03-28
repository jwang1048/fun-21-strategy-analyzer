import itertools
import sys
import multiprocessing
import time

RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T']
RANK_VALUES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

def initial_deck():
    return (32, 32, 32, 32, 32, 32, 32, 32, 32, 96)

def deck_remove(deck, indices):
    l = list(deck)
    for i in indices:
        l[i] -= 1
    return tuple(l)

def get_hand_total(hand):
    val = sum(RANK_VALUES[i] for i in hand)
    is_soft = False
    if 0 in hand and val <= 11:
        val += 10
        is_soft = True
    return val, is_soft

class Calculator:
    def __init__(self):
        self.dealer_memo = {}
        self.dealer_upcard_probs_cache = {}
        self.play_memo = {}

    def get_dealer_probs(self, total, is_soft, deck_state):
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
        if state in self.dealer_memo:
            return self.dealer_memo[state]

        res = {'Bust': 0.0, 17: 0.0, 18: 0.0, 19: 0.0, 20: 0.0, 21: 0.0}
        deck_size = sum(deck_state)
        
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            
            val = RANK_VALUES[i]
            new_total = total + val
            new_is_soft = is_soft
            if i == 0:
                if not is_soft and new_total <= 11:
                    new_total += 10
                    new_is_soft = True
                    
            sub = self.get_dealer_probs(new_total, new_is_soft, new_deck)
            for outcome in res:
                res[outcome] += prob * sub[outcome]

        self.dealer_memo[state] = res
        return res

    def get_dealer_probs_given_upcard(self, upcard_idx, deck_state):
        state = (upcard_idx, deck_state)
        if state in self.dealer_upcard_probs_cache:
            return self.dealer_upcard_probs_cache[state]
            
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
                    
                    new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
                    
                    new_total = 11 + RANK_VALUES[i]
                    sub = self.get_dealer_probs(new_total, True, new_deck)
                    for outcome in res:
                        res[outcome] += prob * sub[outcome]
        elif upcard_idx == 9: 
            valid_space = deck_size - deck_state[0]
            if valid_space > 0:
                for i in range(1, 10):
                    count = deck_state[i]
                    if count == 0: continue
                    prob = count / valid_space
                    
                    new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
                    
                    new_total = 10 + RANK_VALUES[i]
                    sub = self.get_dealer_probs(new_total, False, new_deck)
                    for outcome in res:
                        res[outcome] += prob * sub[outcome]
        else:
            for i in range(10):
                count = deck_state[i]
                if count == 0: continue
                prob = count / deck_size
                
                new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
                
                val = RANK_VALUES[i]
                new_total = up_val + val
                new_is_soft = (i == 0)
                if new_is_soft:
                    new_total += 10
                sub = self.get_dealer_probs(new_total, new_is_soft, new_deck)
                for outcome in res:
                    res[outcome] += prob * sub[outcome]
                    
        self.dealer_upcard_probs_cache[state] = res
        return res

    def ev_stand(self, hand, upcard_idx, num_splits, deck_state, is_doubled=False):
        val, is_soft = get_hand_total(hand)
        if val > 21: return -1.0
        if val == 21:
            if len(hand) == 2 and num_splits == 0 and not is_doubled: return 1.5
            if len(hand) >= 5 and not is_doubled: return 1.5
            s_hand = tuple(sorted(hand))
            if s_hand == (5, 6, 7) and num_splits == 0 and not is_doubled: return 1.5 
            if s_hand == (6, 6, 6) and num_splits == 0 and not is_doubled: return 1.5 
            return 1.0 
            
        dealer_dist = self.get_dealer_probs_given_upcard(upcard_idx, deck_state)
        ev = dealer_dist['Bust'] * 1.0
        for d_val in range(17, 22):
            if d_val < val: ev += dealer_dist[d_val] * 1.0
            elif d_val > val: ev += dealer_dist[d_val] * -1.0
        return ev

    def ev_play(self, hand, upcard_idx, num_splits, deck_state, can_surrender=True):
        state = (tuple(sorted(hand)), upcard_idx, num_splits, can_surrender, deck_state)
        if state in self.play_memo: return self.play_memo[state]
        
        val, _ = get_hand_total(hand)
        if val >= 21:
            ans = (self.ev_stand(hand, upcard_idx, num_splits, deck_state), "Stand")
            self.play_memo[state] = ans
            return ans

        best_ev = self.ev_stand(hand, upcard_idx, num_splits, deck_state)
        best_action = "Stand"
        
        deck_size = sum(deck_state)
        
        hit_ev = 0.0
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            
            sub_ev, _ = self.ev_play(hand + (i,), upcard_idx, num_splits, new_deck)
            hit_ev += prob * sub_ev
            
        if hit_ev > best_ev:
            best_ev = hit_ev
            best_action = "Hit"

        double_ev = 0.0
        for i in range(10):
            count = deck_state[i]
            if count == 0: continue
            prob = count / deck_size
            new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
            
            new_hand = hand + (i,)
            val_new, _ = get_hand_total(new_hand)
            if val_new > 21:
                double_ev += prob * (-2.0)
            else:
                stand_ev_new = self.ev_stand(new_hand, upcard_idx, num_splits, new_deck, is_doubled=True)
                double_ev += prob * max(stand_ev_new * 2.0, -1.0)
                
        if double_ev > best_ev:
            best_ev = double_ev
            best_action = "Double"

        can_split = len(hand) == 2 and hand[0] == hand[1]
        if can_split and num_splits < 4:
            c = hand[0]
            one_hand_ev = 0.0
            for i in range(10):
                count = deck_state[i]
                if count == 0: continue
                prob = count / deck_size
                new_deck = deck_state[:i] + (count - 1,) + deck_state[i+1:]
                
                sub_ev, _ = self.ev_play((c, i), upcard_idx, num_splits + 1, new_deck)
                one_hand_ev += prob * sub_ev
            split_ev = 2.0 * one_hand_ev
            if split_ev > best_ev:
                best_ev = split_ev
                best_action = "Split"

        if len(hand) == 2 and num_splits == 0:
            p_bj = 0.0
            if upcard_idx == 0:
                p_bj = deck_state[9] / deck_size
            elif upcard_idx == 9:
                p_bj = deck_state[0] / deck_size
                
            is_player_bj = (val == 21)
            ev_if_dealer_bj = 1.5 if is_player_bj else -1.0
            
            best_ev = p_bj * ev_if_dealer_bj + (1.0 - p_bj) * best_ev
            
            if can_surrender:
                if -0.5 > best_ev:
                    best_ev = -0.5
                    best_action = "Surrender"
                    
        ans = (best_ev, best_action)
        self.play_memo[state] = ans
        return ans

def compute_eor_worker(removed_rank_idx):
    calc = Calculator()
    
    deck_start = initial_deck()
    if removed_rank_idx is not None:
        deck_start = deck_remove(deck_start, [removed_rank_idx])
        
    total_cards = sum(deck_start)
    overall_ev = 0.0
    
    for c1 in range(10):
        prob_c1 = deck_start[c1] / total_cards
        if prob_c1 == 0: continue
        deck_1 = deck_remove(deck_start, [c1])
        
        for c2 in range(10):
            prob_c2 = deck_1[c2] / (total_cards - 1)
            if prob_c2 == 0: continue
            deck_2 = deck_remove(deck_1, [c2])
            
            for up in range(10):
                prob_up = deck_2[up] / (total_cards - 2)
                if prob_up == 0: continue
                deck_3 = deck_remove(deck_2, [up])
                
                ev, _ = calc.ev_play((c1, c2), up, 0, deck_3, can_surrender=True)
                overall_ev += prob_c1 * prob_c2 * prob_up * ev
                
    result_ev = overall_ev * 100
    if removed_rank_idx is None:
        print(f"Base EV completed: {result_ev:.7f}%", flush=True)
    else:
        print(f"Rank {RANKS[removed_rank_idx]} removal completed: {result_ev:.7f}%", flush=True)
        
    return removed_rank_idx, result_ev

if __name__ == '__main__':
    print("Computing Effect of Removal (EOR) for each rank in 8-Deck Fun 21...\n")
    
    tasks = [None] + list(range(10))
    
    with multiprocessing.Pool(processes=11) as pool:
        results = dict(pool.map(compute_eor_worker, tasks))
        
    base_ev = results[None]
    
    print("\n" + "="*45)
    print(f"{'Removed Card':<15} | {'Player EV':<12} | {'EOR (Shift)':<12}")
    print("-" * 45)
    print(f"{'None (Base)':<15} | {base_ev:>11.7f}% | {'0.0000000%':>12}")
    
    for r_idx in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]:
        new_ev = results[r_idx]
        eor = new_ev - base_ev
        print(f"{RANKS[r_idx]:<15} | {new_ev:>11.7f}% | {eor:>11.7f}%")
