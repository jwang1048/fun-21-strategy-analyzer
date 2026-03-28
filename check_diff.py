f1 = open('strategy.txt', encoding='utf-16le').read().splitlines()
f2 = open('strategy_8deck.txt', encoding='utf-16le').read().splitlines()

f1 = [l for l in f1 if '|' in l and not '---' in l and not '====' in l]
f2 = [l for l in f2 if '|' in l and not '---' in l and not '====' in l]

print("Differences between Infinite Deck and 8-Deck:")
for a, b in zip(f1, f2):
    if a.split('|')[0].strip() == b.split('|')[0].strip():
        if a.strip() != b.strip():
            print(f"Hand: {a.split('|')[0].strip()}")
            print(f"INF: {a.strip()}")
            print(f" 8D: {b.strip()}\n")
