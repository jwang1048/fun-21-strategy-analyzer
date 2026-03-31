def get_ll_stats(tc, bet=5):
    from calculator_charts import initial_deck
    try:
        dk = initial_deck(tc)
    except Exception:
        return 'error'

    ts = sum(dk)
    tens = dk[9]
    aces = dk[0]
    nines = dk[8]
    
    n_Qh = tens / 12.0
    cards_per_block = tens / 12.0
    
    matched_tens_pairs = 12 * (cards_per_block * (cards_per_block - 1) / 2.0) if cards_per_block >= 2 else 0
    pairs_Qh = (n_Qh * (n_Qh - 1) / 2.0) if n_Qh >= 2 else 0
    matched_20_pairs = matched_tens_pairs - pairs_Qh
    
    cards_per_suit_tens = tens / 4.0
    suited_tens_pairs = 4 * (cards_per_suit_tens * (cards_per_suit_tens - 1) / 2.0) if cards_per_suit_tens >= 2 else 0
    unmatched_suited_tens = suited_tens_pairs - matched_tens_pairs
    
    aces_per_suit = aces / 4.0
    nines_per_suit = nines / 4.0
    suited_A9_pairs = 4 * (aces_per_suit * nines_per_suit)
    
    suited_20_pairs = unmatched_suited_tens + suited_A9_pairs
    
    total_tens_pairs = tens * (tens - 1) / 2.0 if tens >= 2 else 0
    total_A9_pairs = aces * nines
    total_20s = total_tens_pairs + total_A9_pairs
    unsuited_20_pairs = total_20s - suited_tens_pairs - suited_A9_pairs
    
    total_pairs = ts * (ts - 1) / 2.0
    
    p_QhQh = pairs_Qh / total_pairs
    p_matched = matched_20_pairs / total_pairs
    p_suited = suited_20_pairs / total_pairs
    p_unsuited = unsuited_20_pairs / total_pairs
    
    ts_rem = ts - 2
    Ah_rem = max(0, aces / 4.0)
    val_10_hearts_rem = max(0, (tens / 12.0) * 2 + max(0, (tens / 12.0) - 2))
    p_dlr_heart_bj = 2 * (Ah_rem * val_10_hearts_rem) / (ts_rem * (ts_rem - 1)) if ts_rem >= 2 else 0
    
    p_dlr_suited_bj_other = 3 * (2 * (aces/4.0 * tens/4.0) / (ts_rem * (ts_rem - 1))) if ts_rem >= 2 else 0
    p_dlr_suited_bj_all = p_dlr_heart_bj + p_dlr_suited_bj_other
    
    A_rem_tot = aces
    T_rem_tot = tens - 2
    p_dlr_any_bj = 2 * (A_rem_tot * T_rem_tot) / (ts_rem * (ts_rem - 1)) if ts_rem > 1 else 0
    p_dlr_unsuited_bj = max(0, p_dlr_any_bj - p_dlr_suited_bj_all)
    
    p_no_bj = 1.0 - p_dlr_any_bj
    
    pr_qh_h_bj = p_QhQh * p_dlr_heart_bj
    pr_qh_s_bj = p_QhQh * p_dlr_suited_bj_other
    pr_qh_u_bj = p_QhQh * p_dlr_unsuited_bj
    pr_qh_no = p_QhQh * p_no_bj
    
    # Jackpot is a fixed posted amount, not a bet multiple
    jackpot = 73285.10 if bet == 5 else 261343.50

    # All other payouts scale as multiples of bet (same ratio regardless of bet size)
    p_suited_bj_pay  = bet * 5000
    p_unsuit_bj_pay  = bet * 1000
    p_qh_no_pay      = bet * 125
    p_matched_pay    = bet * 19
    p_suited_pay     = bet * 9
    p_unsuited_pay   = bet * 4

    ev = 0
    ev += pr_qh_h_bj * jackpot
    ev += pr_qh_s_bj * p_suited_bj_pay
    ev += pr_qh_u_bj * p_unsuit_bj_pay
    ev += pr_qh_no   * p_qh_no_pay
    ev += p_matched  * p_matched_pay
    ev += p_suited   * p_suited_pay
    ev += p_unsuited * p_unsuited_pay

    he = (bet - ev) / bet

    def fmt_prob(p):
        if p == 0: return '0'
        num = int(round(1.0 / p))
        return f'1/{num:,}'

    def fmt_ret(pr, pay):
        ret = pr * pay
        return f'${ret:.2f}'

    html = f"""
    <h3>Lucky Ladies Payouts (${bet} Bet)</h3>
    <table class="chart-table" style="font-size:6.8px; table-layout: fixed; margin-top:2px">
        <thead>
            <tr><th style="width:72px; text-align:left; padding-left:3px">Outcome</th><th style="width:38px">Pay (${bet})</th><th style="width:65px">Probability</th><th>Ret ($)</th></tr>
        </thead>
        <tbody>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Hearts BJ</td><td>${jackpot:,.2f}</td><td>{fmt_prob(pr_qh_h_bj)}</td><td>{fmt_ret(pr_qh_h_bj, jackpot)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Suited BJ</td><td>${p_suited_bj_pay:,.0f}</td><td>{fmt_prob(pr_qh_s_bj)}</td><td>{fmt_ret(pr_qh_s_bj, p_suited_bj_pay)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Unsuited BJ</td><td>${p_unsuit_bj_pay:,.0f}</td><td>{fmt_prob(pr_qh_u_bj)}</td><td>{fmt_ret(pr_qh_u_bj, p_unsuit_bj_pay)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh (No Dealer BJ)</td><td>${p_qh_no_pay:,.0f}</td><td>{fmt_prob(pr_qh_no)}</td><td>{fmt_ret(pr_qh_no, p_qh_no_pay)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Matched 20</td><td>${p_matched_pay:,.0f}</td><td>{fmt_prob(p_matched)}</td><td>{fmt_ret(p_matched, p_matched_pay)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Suited 20</td><td>${p_suited_pay:,.0f}</td><td>{fmt_prob(p_suited)}</td><td>{fmt_ret(p_suited, p_suited_pay)}</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Unsuited 20</td><td>${p_unsuited_pay:,.0f}</td><td>{fmt_prob(p_unsuited)}</td><td>{fmt_ret(p_unsuited, p_unsuited_pay)}</td></tr>
            <tr style="background:#f0f0f0; font-weight:800"><td style="text-align:left; padding-left:3px">Total Ret (${bet} Bet)</td><td>--</td><td>--</td><td>${ev:.2f}</td></tr>
        </tbody>
    </table>
    """
    return html, he*100

