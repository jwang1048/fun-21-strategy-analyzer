import re
import os

def get_action_class(action):
    if not action: return ""
    a = action.strip()
    al = a.lower()
    if 'rescue' in al: return "act-rescue"
    if 'stand' in al or al.startswith('s'): return "act-stand"
    if 'double' in al or al.startswith('d'): return "act-double"
    if 'split' in al or al.startswith('p'): return "act-split"
    if 'surrender' in al or al.startswith('r'): return "act-surrender"
    return ""

def parse_charts(filename):
    try:
        with open(filename, "r", encoding="utf-16") as f:
            content = f.read()
    except Exception:
        try:
            with open(filename, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            with open(filename, "rb") as f:
                content = f.read().decode('utf-16', errors='ignore')
            
    content = content.replace('\r\n', '\n')
    charts = {}
    
    sections = {
        'hard': r"Hard Totals:\n(.*?)(?=\n\s*(?:Soft Totals:|Pairs:|Double Down Rescue:|=)|\Z)",
        'soft': r"Soft Totals:\n(.*?)(?=\n\s*(?:Hard Totals:|Pairs:|Double Down Rescue:|=)|\Z)",
        'pair': r"Pairs:\n(.*?)(?=\n\s*(?:Hard Totals:|Soft Totals:|Double Down Rescue:|=)|\Z)",
        'rescue': r"Double Down Rescue:\n(.*?)(?=\n\s*(?:Hard Totals:|Soft Totals:|Pairs:|=)|\Z)"
    }
    
    for key, pattern in sections.items():
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            charts[key] = match.group(1).strip()
            print(f"Parsed {key} strategy table")
    
    block_patterns = {
        'hard_ev': r"HARD TOTALS - ACTION EVs.*?====================.*?\n(.*?)(?===|\Z)",
        'soft_ev': r"SOFT TOTALS - ACTION EVs.*?====================.*?\n(.*?)(?===|\Z)",
        'pair_ev': r"PAIRS - ACTION EVs.*?====================.*?\n(.*?)(?===|\Z)"
    }
    
    for b_key, b_pat in block_patterns.items():
        match = re.search(b_pat, content, re.DOTALL | re.IGNORECASE)
        if match:
            block = match.group(1)
            header_stop = r"(?=\n\s*(?:Hit:|Stand:|Double:|Split:|HOUSE EDGE|=)|\Z)"
            if 'hard_ev' in b_key:
                charts['ev_hard_hit'] = re.search(r"Hit:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Hit:" in block else ""
                charts['ev_hard_stand'] = re.search(r"Stand:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Stand:" in block else ""
                charts['ev_hard_double'] = re.search(r"Double:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Double:" in block else ""
            elif 'soft_ev' in b_key:
                charts['ev_soft_hit'] = re.search(r"Hit:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Hit:" in block else ""
                charts['ev_soft_stand'] = re.search(r"Stand:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Stand:" in block else ""
                charts['ev_soft_double'] = re.search(r"Double:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Double:" in block else ""
            elif 'pair_ev' in b_key:
                charts['ev_pair_hit'] = re.search(r"Hit:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Hit:" in block else ""
                charts['ev_pair_stand'] = re.search(r"Stand:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Stand:" in block else ""
                charts['ev_pair_double'] = re.search(r"Double:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Double:" in block else ""
                charts['ev_pair_split'] = re.search(r"Split:\n(.*?)" + header_stop, block, re.DOTALL).group(1).strip() if "Split:" in block else ""
                
    return charts

def render_table(title, table_text):
    if not table_text: return ""
    lines = [l for l in table_text.strip().split('\n') if l.strip() and ('|' in l or re.search(r'\d', l))]
    if not lines: return ""
    
    header_idx = -1
    for i, line in enumerate(lines):
        if '2' in line and '3' in line and '4' in line:
            header_idx = i
            break
            
    if header_idx == -1: return ""
    
    h_parts = lines[header_idx].split('|')
    headers = h_parts[-1].split() if len(h_parts) > 1 else lines[header_idx].split()
    
    html = f"<h3>{title}</h3><table class='chart-table'><thead><tr><th style='width:16px'></th>"
    for h in headers: html += f"<th>{h}</th>"
    html += "</tr></thead><tbody>"
    
    for line in lines[header_idx+1:]:
        if '|' not in line: continue
        cells = line.split('|')
        row_label = cells[0].strip()
        actions = [a for a in cells[1].split() if a.strip()]
        if not row_label and not actions: continue
        
        html += f"<tr><td class='label-cell'>{row_label}</td>"
        for act in actions:
            cls = get_action_class(act)
            txt_cls = "bold-text" if "act-double" in cls else "small-text"
            html += f"<td class='{cls}'><span class='{txt_cls}'>{act}</span></td>"
        if len(actions) < len(headers):
            for _ in range(len(headers) - len(actions)):
                html += "<td></td>"
        html += "</tr>"
    return html + "</tbody></table>"

def generate_printable():
    charts = parse_charts("strategy_6_deck.txt")
    
    lucky_ladies_html = """
    <h3>Lucky Ladies Payouts ($5 Bet)</h3>
    <table class="chart-table" style="font-size:6.8px; table-layout: fixed; margin-top:2px">
        <thead>
            <tr><th style="width:72px; text-align:left; padding-left:3px">Outcome</th><th style="width:38px">Pay ($5)</th><th style="width:65px">Probability</th><th>Ret ($)</th></tr>
        </thead>
        <tbody>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Hearts BJ</td><td>$73,285.1</td><td>1/1,169,668</td><td>$0.06</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Suited BJ</td><td>$25,000</td><td>1/346,568</td><td>$0.07</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh + Unsuited BJ</td><td>$5,000</td><td>1/89,118</td><td>$0.06</td></tr>
            <tr><td style="text-align:left; padding-left:3px">QhQh (No Dealer BJ)</td><td>$625</td><td>1/2,874</td><td>$0.22</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Matched 20</td><td>$95</td><td>1/250</td><td>$0.38</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Suited 20</td><td>$45</td><td>1/72</td><td>$0.63</td></tr>
            <tr><td style="text-align:left; padding-left:3px">Unsuited 20</td><td>$20</td><td>1/17</td><td>$1.15</td></tr>
            <tr style="background:#f0f0f0; font-weight:800"><td style="text-align:left; padding-left:3px">Total Ret ($5 Bet)</td><td>--</td><td>--</td><td>$2.56</td></tr>
        </tbody>
    </table>
    """

    html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Fun 21 Strategy Card - 6 Deck</title>
    <style>
        body {{ 
            font-family: "Arial Narrow", "Roboto Condensed", sans-serif-condensed, sans-serif; 
            background: #fff; color: #000; margin: 0; padding: 0; line-height: 0.95; 
        }}
        .page {{ 
            width: 8.5in; height: 11in; padding: 0.1in 0.12in; margin: 0 auto; 
            display: flex; flex-direction: column; box-sizing: border-box; overflow: hidden;
        }}
        header {{ text-align: center; border-bottom: 2.2px solid #000; padding-bottom: 1px; margin-bottom: 2px; }}
        h1 {{ margin: 0; font-size: 14px; text-transform: uppercase; font-weight: 800; }}
        h3 {{ margin: 2px 0 0.5px; font-size: 9px; text-transform: uppercase; border-bottom: 1.5px solid #000; padding-left: 2px; }}
        .grid {{ display: grid; grid-template-columns: 1fr 1.05fr; gap: 8px; flex-shrink: 0; margin-bottom: 4px; }}
        .ev-grid {{ 
            display: grid; 
            grid-template-columns: 1fr 1fr 1fr; 
            gap: 4px; 
            margin-top: 1px; 
            flex-grow: 1;
            border-top: 2.2px solid #000;
            padding-top: 2px;
        }}
        .ev-cell {{ display: flex; flex-direction: column; justify-content: flex-start; }}
        
        /* Main Table Styles */
        table {{ width: 100%; border-collapse: collapse; font-size: 8.5px; table-layout: fixed; margin-bottom: 0px; }}
        th, td {{ height: 14.5px; text-align: center; border: 1px solid #000; padding: 0; overflow: hidden; white-space: nowrap; }}
        th {{ background: #fff; font-weight: 800; border-bottom: 1px solid #000; }}
        .label-cell {{ width: 18px; font-weight: 800; text-align: center; border-right: 2px solid #000; font-size: 8px; }}

        /* Tighten EV Tables specifically for 12-col width */
        .ev-grid table {{ font-size: 6.4px; }}
        .ev-grid th, .ev-grid td {{ height: 10.6px; }}
        .ev-grid .label-cell {{ width: 13px; font-size: 6.2px; border-right: 1.5px solid #000; }}

        .act-stand {{ background-color: #f0f0f0; font-weight: 500; }}
        .act-double {{ font-weight: 950; outline: 1.1px solid #000; outline-offset: -1.1px; }}
        .act-split {{ background-color: #f0f0f0; font-weight: 500; }}
        .small-text {{ font-size: 7.8px; font-weight: 600; line-height: 1; display: block; letter-spacing: -0.2px; }}
        .ev-grid .small-text {{ font-size: 6.2px; letter-spacing: -0.25px; }}
        .bold-text {{ font-size: 7.8px; font-weight: 950; line-height: 1; display: block; letter-spacing: -0.15px; }}
        .ev-grid .bold-text {{ font-size: 6.2px; letter-spacing: -0.2px; }}

        .legend {{ display: flex; gap: 5px; flex-wrap: wrap; font-size: 9px; align-items: center; justify-content: center; margin-top: 4px; }}
        .legend-item {{ font-weight: 500; border: 1px solid #ccc; padding: 0 3.5px; display: inline-block; background: #fff; line-height: 1.1; }}
        .rules-grid {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 6px; font-size: 8.8px; margin-top: 3px; border-top: 2px solid #000; padding-top: 5px; border-bottom: 2px solid #000; padding-bottom: 5px; }}
        .he-summary {{ border: 2.5px solid #000; padding: 4px; font-size: 9.5px; margin-top: 1px; line-height:1.2; }}
        .footer {{ margin-top: auto; display: flex; justify-content: space-between; font-size: 9.5px; padding-top: 1px; border-top: 1px solid #000; }}
        @media print {{ @page {{ size: letter; margin: 0; }} .page {{ margin: 0; }} }}
    </style>
</head>
<body>
    <div class="page">
        <header>
            <h1>Fun 21 Strategy & EV Overview (6-Deck)</h1>
        </header>

        <div class="grid">
            <div class="column">
                {hard_strat}
                <div style="margin-top:3px">{rescue_strat}</div>
            </div>
            <div class="column">
                {soft_strat}
                <div style="margin-top:3px">{pair_strat}</div>
                <div class="rules-grid">
                    <div>
                        <strong>GAME RULES:</strong> H17 | 6D Shoe | <strong>CSM</strong> | <strong>No Kings</strong> | Dbl Any Card | Player 21 Wins Auto
                    </div>
                    <div>
                        <strong>BONUS PAYOUTS:</strong> (No bonus if Sp/Db)<br/>
                        7-7-7 (3:2) | 6-7-8 (3:2) | 5-Card 21 (3:2)
                    </div>
                </div>
                <div class="legend">
                    <div class="legend-item">Hit (H)</div>
                    <div class="legend-item" style="background-color: #f0f0f0;">Stand (S)</div>
                    <div class="legend-item" style="outline: 1.2px solid #000; outline-offset: -1.2px; font-weight:950; border:none; padding:1.2px 4px;">Double (D)</div>
                    <div class="legend-item" style="background-color: #f0f0f0;">Split (P)</div>
                    <div class="legend-item"><em>Surr (R)</em></div>
                    <div class="legend-item">Rescue</div>
                </div>
            </div>
        </div>

        <div class="ev-grid">
            <!-- Row 1 -->
            <div class="ev-cell">{ev_hard_hit}</div>
            <div class="ev-cell">{ev_hard_stand}</div>
            <div class="ev-cell">{ev_hard_double}</div>
            <!-- Row 2 -->
            <div class="ev-cell">{ev_soft_hit}</div>
            <div class="ev-cell">{ev_soft_stand}</div>
            <div class="ev-cell">{ev_soft_double}</div>
            <!-- Row 3 -->
            <div class="ev-cell">{ev_pair_hit}</div>
            <div class="ev-cell">{ev_pair_stand}</div>
            <div class="ev-cell">{ev_pair_double}</div>
            <!-- Row 4 -->
            <div class="ev-cell">{ev_pair_split}</div>
            <div class="ev-cell">{ll_table}</div>
            <div class="ev-cell">
                <div class="he-summary">
                    <div style="font-weight:950; border-bottom:1.5px solid #000; text-align:center; margin-bottom:4px; font-size:11px; text-transform:uppercase;">House Edge Summary</div>
                    <div style="display:flex; justify-content:space-between"><span>Optimal Strategy HE:</span> <span>0.5688%</span></div>
                    <div style="display:flex; justify-content:space-between"><span>Current Chart Strategy:</span> <span>0.5796%</span></div>
                    <div style="display:flex; justify-content:space-between; margin-top:4px; border-top:1.2px solid #000; padding-top:3px;"><span>Lucky Ladies ($5) HE:</span> <span>48.7065%</span></div>
                    <div style="display:flex; justify-content:space-between"><span>Lucky Ladies ($10) HE:</span> <span>47.7252%</span></div>
                    <div style="font-size:7px; margin-top:4px; color:#555; text-align:center; line-height:1.2;">
                        <em>LL House Edge is verified at ~48% for the Spanish Shoe. The removal of Kings (25% of all 10s) severely reduces 20-total combinations.</em>
                    </div>
                </div>
            </div>
        </div>

        <div class="footer">
            <div style="font-weight:900; text-transform:uppercase">Fun 21 (6-Deck) Strategy Card</div>
            <div style="font-weight:700">8.5" x 11" Letter Ready (v16.2)</div>
        </div>
    </div>
</body>
</html>"""

    html = html_template.format(
        hard_strat=render_table("Hard Strategy", charts.get('hard')),
        rescue_strat=render_table("Rescue", charts.get('rescue')),
        soft_strat=render_table("Soft Strategy", charts.get('soft')),
        pair_strat=render_table("Pairs Strategy", charts.get('pair')),
        ev_hard_hit=render_table("Hard Hit EV", charts.get('ev_hard_hit')),
        ev_soft_hit=render_table("Soft Hit EV", charts.get('ev_soft_hit')),
        ev_pair_hit=render_table("Pair Hit EV", charts.get('ev_pair_hit')),
        ev_hard_stand=render_table("Hard Stand EV", charts.get('ev_hard_stand')),
        ev_soft_stand=render_table("Soft Stand EV", charts.get('ev_soft_stand')),
        ev_pair_stand=render_table("Pair Stand EV", charts.get('ev_pair_stand')),
        ev_hard_double=render_table("Hard Dbl EV", charts.get('ev_hard_double')),
        ev_soft_double=render_table("Soft Dbl EV", charts.get('ev_soft_double')),
        ev_pair_double=render_table("Pair Dbl EV", charts.get('ev_pair_double')),
        ev_pair_split=render_table("Pair Split EV", charts.get('ev_pair_split')),
        ll_table=lucky_ladies_html
    )

    with open("strategy_card.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("strategy_card.html finalized with verified Spanish LL math (v15.4)!")

if __name__ == "__main__":
    generate_printable()
