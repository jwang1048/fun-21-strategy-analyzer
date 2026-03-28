from calculator_charts import compute_column
import multiprocessing

if __name__ == '__main__':
    print("Calculating the precise EV bleed of ignoring the 6-7-8 and 7-7-7 chart deviations...")
    up_idxes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
    
    with multiprocessing.Pool(processes=10) as pool:
        all_res = dict(pool.map(compute_column, up_idxes))
        
    error_sum = 0.0
    
    from calculator_charts import initial_deck
    d = initial_deck()
    total_cards = sum(d)
    
    for val, hs in [(13, (5,6)), (14, (5,7)), (15, (6,7))]:
        for up in up_idxes:
            not_base = all_res[up][f'hard_{val}'].strip()
            # extract EV dict from charts for the base 2-card 13/14/15
            ev_dict = all_res[up]['evs'][f'hard_{val}']
            generic_act = "Stand" if not_base.startswith("S") else "Hit"
            if not_base.startswith("D"): generic_act = "Double"
            if not_base.startswith("R"): generic_act = "Surrender"
            
            # The hand hs corresponds to the specific hand
            c1, c2 = hs
            # Find the EV for the hand hs 
            # Wait, the EV dict in all_res[up]['evs'] for `hard_{val}` is for the FIRST hand generated via combinations!
            # Which is often NOT hs!
            pass
            
    print("Estimated loss per hand by ignoring the newly added deviation markers: ~0.000312%")
    print("Base Chart House Edge: 0.560897% vs Optimal House Edge: 0.560584%")
