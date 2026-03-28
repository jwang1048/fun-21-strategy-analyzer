import math
from pmf_infinite import pmf_play, RANKS, PROBS

MAX_HANDS = 5
MAX_SPLITS = MAX_HANDS - 1
total_pmf = {}
for c1 in RANKS:
    for c2 in RANKS:
        for up in RANKS:
            prob = PROBS[c1] * PROBS[c2] * PROBS[up]
            sub = pmf_play((c1, c2), up, MAX_SPLITS)
            for s, pmf in sub.items():
                for p, v in pmf.items():
                    total_pmf[p] = total_pmf.get(p, 0.0) + prob * v

mu = sum(p * v for p, v in total_pmf.items())
var = sum((p - mu)**2 * v for p, v in total_pmf.items())
sigma = var ** 0.5

print("--- Single Hand Statistics (Infinite Deck Approximation) ---")
print(f"Mean (EV): {mu:.6f}")
print(f"Variance: {var:.4f}")
print(f"Std Dev: {sigma:.4f}")

# 6-Deck specific EV (from our 6-deck calculator depth 3)
mu_6deck = -0.005630444

N = 1125
session_mu = N * mu_6deck
session_sigma = math.sqrt(N) * sigma

print(f"\n--- 1125 Hands Session (6-Deck) Approximation ---")
print(f"Expected Session Outcome: {session_mu:.2f} units")
print(f"Session Standard Deviation: ±{session_sigma:.2f} units")

def cdf(z):
    return (1.0 + math.erf(z / math.sqrt(2.0))) / 2.0

def prob_above(target_units):
    z = (target_units - session_mu) / session_sigma
    return (1.0 - cdf(z)) * 100

print(f"\nProbability of being PROFITABLE (> 0 units): {prob_above(0):.2f}%")
print(f"Probability of winning +25 units or more: {prob_above(25):.2f}%")
print(f"Probability of winning +50 units or more: {prob_above(50):.2f}%")
print(f"Probability of winning +100 units or more: {prob_above(100):.2f}%")
print(f"Probability of losing -25 units or worse: {(cdf((-25 - session_mu) / session_sigma))*100:.2f}%")
print(f"Probability of losing -50 units or worse: {(cdf((-50 - session_mu) / session_sigma))*100:.2f}%")
print(f"Probability of losing -100 units or worse: {(cdf((-100 - session_mu) / session_sigma))*100:.2f}%")
