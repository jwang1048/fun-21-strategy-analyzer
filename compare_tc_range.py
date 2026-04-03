import os

def parse_chart(filename):
    if not os.path.exists(filename):
        return None
    with open(filename, 'r') as f:
        lines = f.readlines()
    data = {}
    for line in lines:
        if "|" in line:
            parts = line.split("|")
            key = parts[0].strip()
            if key and (key[0].isdigit() or key.startswith("A,") or "," in key):
                data[key] = [act.strip() for act in parts[1].split()]
    return data

if __name__ == "__main__":
    # Full sweep range
    tcs = [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    filenames = {tc: f"strategy_6_deck_TC{tc}.txt" for tc in tcs}
    
    headers = ["2", "3", "4", "5", "6", "7", "8", "9", "T", "A"]
    charts = {}
    for tc in tcs:
        charts[tc] = parse_chart(filenames[tc])
    
    print(f"{'Hand':<8} | {'Upcard':<6} | " + " | ".join(f"{tc:>4}" for tc in tcs))
    print("-" * (24 + 7 * len(tcs)))
    
    master_keys = sorted(charts[0.0].keys(), key=lambda x: (',' in x, x))
    
    any_diff = False
    for hand in master_keys:
        for up_idx in range(10):
            acts = [charts[tc][hand][up_idx] for tc in tcs if tc in charts and hand in charts[tc]]
            if len(set(acts)) > 1:
                upcard = headers[up_idx]
                row = f"{hand:<8} | {upcard:<6} | " + " | ".join(f"{a:<5}" for a in acts)
                print(row)
                any_diff = True
                
    if not any_diff:
        print("No strategy changes found in this TC range.")
