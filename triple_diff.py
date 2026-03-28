def load_strat(file_path):
    lines = open(file_path, encoding='utf-16le').read().splitlines()
    res = {}
    current_section = "Unknown"
    for l in lines:
        if 'Hard Totals:' in l: current_section = "Hard"
        elif 'Soft Totals:' in l: current_section = "Soft"
        elif 'Pairs:' in l: current_section = "Pair"
        elif 'Double Down Rescue:' in l: current_section = "Rescue"
        
        if '|' in l and current_section != "Unknown":
            parts = [p.strip() for p in l.split('|')]
            if len(parts) >= 2 and parts[0]:
                key = f"{current_section}_{parts[0]}"
                res[key] = parts[1]
    return res

f_inf = load_strat('strategy.txt')
f_8 = load_strat('strategy_8deck.txt')
f_6 = load_strat('strategy_6deck.txt')

print("--- Strategy Deviations (Infinite vs 8-Deck vs 6-Deck) ---")
found_any = False

# Consistent order
for section in ["Hard", "Soft", "Pair", "Rescue"]:
    for key in sorted(f_inf.keys()):
        if not key.startswith(section): continue
        if key in f_8 and key in f_6:
            v_inf = f_inf[key]
            v_8 = f_8[key]
            v_6 = f_6[key]
            
            v_inf_cl = ' '.join(v_inf.split())
            v_8_cl = ' '.join(v_8.split())
            v_6_cl = ' '.join(v_6.split())
            
            if v_inf_cl != v_8_cl or v_inf_cl != v_6_cl or v_8_cl != v_6_cl:
                label = key.split('_')[1]
                print(f"\nSection: {section}, Key: {label}")
                print(f" INF: | {v_inf}")
                print(f"  8D: | {v_8}")
                print(f"  6D: | {v_6}")
                found_any = True

if not found_any:
    print("Zero strategy deviations detected across all three bounds!")
