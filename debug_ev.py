from calculator import ev_play as evi, RANKS, PROBS
from pmf_infinite import pmf_play

print("Comparing EV for each state...")
for c1 in RANKS:
    for c2 in RANKS:
        for up in RANKS:
            pmf = pmf_play((c1, c2), up, 0)
            pmf_ev = sum(p * v for p, v in pmf.items())
            base_ev, action = evi((c1, c2), up, 0)
            
            if abs(pmf_ev - base_ev) > 0.00001:
                print(f"Mismatch: Hand ({c1}, {c2}) vs {up} -> Action {action}. PMF EV: {pmf_ev:.5f} | Base EV: {base_ev:.5f}")
                
print("Check Complete.")
