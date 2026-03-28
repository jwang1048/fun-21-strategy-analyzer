import re
import os

def parse_charts(filename):
    if not os.path.exists(filename):
        return None
        
    with open(filename, 'r', encoding='utf-16') as f:
        content = f.read()
        
    sections = {}
    
    # Simple regex-based parsing for the tables
    # Hard Totals
    hard_match = re.search(r"Hard Totals:\n(.*?)\n\n", content, re.DOTALL)
    if hard_match:
        sections['hard'] = parse_table(hard_match.group(1))
        
    # Soft Totals
    soft_match = re.search(r"Soft Totals:\n(.*?)\n\n", content, re.DOTALL)
    if soft_match:
        sections['soft'] = parse_table(soft_match.group(1))
        
    # Pairs
    pair_match = re.search(r"Pairs:\n(.*?)\n\n", content, re.DOTALL)
    if pair_match:
        sections['pair'] = parse_table(pair_match.group(1))
        
    # Rescue
    rescue_match = re.search(r"Double Down Rescue:\n(.*?)\n\n", content, re.DOTALL)
    if rescue_match:
        sections['rescue'] = parse_table(rescue_match.group(1))
        
    # EV Tables
    for act in ["Hit", "Stand", "Double", "Split"]:
        ev_match = re.search(f"{act}:\n(.*?)\n\n", content, re.DOTALL)
        if ev_match:
            sections[f'ev_{act.lower()}'] = parse_table(ev_match.group(1))
            
    # House Edge
    he_match = re.search(r"HOUSE EDGE.*?\n(.*?)$", content, re.DOTALL)
    if he_match:
        sections['he_info'] = he_match.group(1).strip()
        
    return sections

def parse_table(table_str):
    lines = table_str.strip().split('\n')
    if not lines: return None
    
    # First line is header
    header = [x.strip() for x in lines[0].split('|')[1].split()]
    
    data = []
    for line in lines[1:]:
        parts = line.split('|')
        if len(parts) < 2: continue
        label = parts[0].strip()
        cells = [x.strip() for x in parts[1].split()]
        data.append({'label': label, 'cells': cells})
        
    return {'header': header, 'rows': data}

def get_action_class(cell_text):
    text = cell_text.strip().upper()
    if not text: return ""
    if text.startswith('S'): return "act-stand"
    if text.startswith('H'): return "act-hit"
    if text.startswith('D'): return "act-double"
    if text.startswith('P'): return "act-split"
    if text.startswith('R'): return "act-surrender"
    return ""

def generate_html():
    charts_6 = parse_charts("dev_charts_6deck.txt")
    charts_8 = parse_charts("dev_charts_8deck.txt")
    charts_inf = parse_charts("dev_charts_infinite.txt")
    
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Blackjack Strategy Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #0f172a;
            --card-bg: rgba(30, 41, 59, 0.7);
            --header-bg: #1e293b;
            --text: #f8fafc;
            --accent: #38bdf8;
            
            --hit: #22c55e;
            --stand: #ef4444;
            --double: #3b82f6;
            --split: #a855f7;
            --surrender: #f59e0b;
            --rescue: #64748b;
        }}
        
        body {{
            font-family: 'Outfit', sans-serif;
            background-color: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 2rem;
            line-height: 1.5;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        h1 {{
            text-align: center;
            font-size: 3rem;
            margin-bottom: 2rem;
            background: linear-gradient(to right, #38bdf8, #818cf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        
        .tabs {{
            display: flex;
            justify-content: center;
            gap: 1rem;
            margin-bottom: 2rem;
        }}
        
        .tab-btn {{
            padding: 0.75rem 1.5rem;
            background: var(--card-bg);
            border: 1px solid rgba(255, 255, 255, 0.1);
            color: var(--text);
            cursor: pointer;
            border-radius: 0.5rem;
            font-weight: 600;
            transition: all 0.3s ease;
        }}
        
        .tab-btn.active {{
            background: var(--accent);
            color: var(--bg);
            box-shadow: 0 0 20px rgba(56, 189, 248, 0.4);
        }}
        
        .chart-section {{
            display: none;
            animation: fadeIn 0.5s ease;
        }}
        
        .chart-section.active {{
            display: block;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(10px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .card {{
            background: var(--card-bg);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 1rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        }}
        
        h2 {{
            margin-top: 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding-bottom: 0.5rem;
            color: var(--accent);
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
            font-size: 0.9rem;
        }}
        
        th, td {{
            padding: 0.5rem;
            text-align: center;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }}
        
        th {{
            background: rgba(0, 0, 0, 0.2);
            color: #94a3b8;
        }}
        
        .label-cell {{
            font-weight: 600;
            text-align: left;
            background: rgba(0, 0, 0, 0.1);
            width: 80px;
        }}
        
        .act-hit {{ background-color: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid rgba(34, 197, 94, 0.4); }}
        .act-stand {{ background-color: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); }}
        .act-double {{ background-color: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); }}
        .act-split {{ background-color: rgba(168, 85, 247, 0.2); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.4); }}
        .act-surrender {{ background-color: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }}
        
        .ev-cell {{
            font-family: monospace;
            font-size: 0.8rem;
        }}
        
        .legend {{
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
            margin-bottom: 1rem;
            font-size: 0.8rem;
        }}
        
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        
        .swatch {{
            width: 1rem;
            height: 1rem;
            border-radius: 0.2rem;
        }}
        
        pre {{
            background: rgba(0, 0, 0, 0.3);
            padding: 1rem;
            border-radius: 0.5rem;
            font-size: 0.8rem;
            overflow-x: auto;
            color: #cbd5e1;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Blackjack Strategy Explorer</h1>
        
        <div class="tabs">
            <button class="tab-btn active" onclick="showSection('deck6')">6-Deck Shoe</button>
            <button class="tab-btn" onclick="showSection('deck8')">8-Deck Shoe</button>
            <button class="tab-btn" onclick="showSection('infinite')">Infinite Deck</button>
        </div>
        
        <div id="deck6" class="chart-section active">
            {render_charts(charts_6)}
        </div>
        
        <div id="deck8" class="chart-section">
            {render_charts(charts_8)}
        </div>
        
        <div id="infinite" class="chart-section">
            {render_charts(charts_inf)}
        </div>
    </div>
    
    <script>
        function showSection(id) {{
            document.querySelectorAll('.chart-section').forEach(s => s.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.getElementById(id).classList.add('active');
            
            // Find the button that was clicked
            const btn = Array.from(document.querySelectorAll('.tab-btn')).find(b => b.onclick.toString().includes(id));
            if (btn) btn.classList.add('active');
        }}
    </script>
</body>
</html>
"""
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Dashboard generated successfully!")

def render_charts(charts):
    if not charts: return "<p>Data not found.</p>"
    
    html = ""
    
    # Legend
    html += """
    <div class="legend">
        <div class="legend-item"><div class="swatch" style="background: var(--hit)"></div> Hit (H)</div>
        <div class="legend-item"><div class="swatch" style="background: var(--stand)"></div> Stand (S)</div>
        <div class="legend-item"><div class="swatch" style="background: var(--double)"></div> Double (D)</div>
        <div class="legend-item"><div class="swatch" style="background: var(--split)"></div> Split (P)</div>
        <div class="legend-item"><div class="swatch" style="background: var(--surrender)"></div> Surrender (R)</div>
    </div>
    """
    
    # Basic Strategy Table (Combined)
    html += render_table_card("Hard Totals", charts.get('hard'))
    html += render_table_card("Soft Totals", charts.get('soft'))
    html += render_table_card("Pairs", charts.get('pair'))
    html += render_table_card("Double Down Rescue", charts.get('rescue'))
    
    # House Edge Info
    if 'he_info' in charts:
        html += f'<div class="card"><h2>House Edge Statistics</h2><pre>{charts["he_info"]}</pre></div>'
        
    return html

def render_table_card(title, table):
    if not table: return ""
    
    html = f'<div class="card"><h2>{title}</h2><table><thead><tr><th>Hand</th>'
    for h in table['header']:
        html += f'<th>{h}</th>'
    html += '</tr></thead><tbody>'
    
    for row in table['rows']:
        html += f'<tr><td class="label-cell">{row["label"]}</td>'
        for cell in row['cells']:
            cls = get_action_class(cell)
            html += f'<td class="{cls}">{cell}</td>'
        html += '</tr>'
        
    html += '</tbody></table></div>'
    return html

if __name__ == "__main__":
    generate_html()
