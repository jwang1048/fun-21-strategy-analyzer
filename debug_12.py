import sys
import calculator_charts as cc
from generate_deviations_v2 import get_deck_at_tc

# 12 vs 5 and 6
hand = (5, 7) # val 12 (Hard)
ups = [4, 5] # vs 5 (up 4) and 6 (up 5)

print(f"{'Upcard':>8} | {'TC':>4} | {'Hit EV':>10} | {'Stand EV':>10} | {'Best'}")
for up in ups:
    print("-" * 50)
    for tc in [i * 0.5 for i in range(-4, 5)]:
        ds = get_deck_at_tc(tc)
        _, _, evs, _ = cc.ev_play(hand, up, 0, ds)
        # 12 basic is Hit. We want to know when Stand >= Hit.
        st = evs.get('Stand', -99)
        hi = evs.get('Hit', -99)
        best = "Stand" if st >= hi else "Hit"
        print(f"{cc.RANKS[up]:>8} | {tc:>4.1f} | {hi:>10.4f} | {st:>10.4f} | {best}")
