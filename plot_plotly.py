import math
import subprocess
import sys

def install(package):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
except ImportError:
    print("Plotly not found. Installing now...")
    install('plotly')
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

session_mu = -6.33
session_sigma = 36.66

def pdf_val(x):
    return (1.0 / (session_sigma * math.sqrt(2 * math.pi))) * math.exp(-0.5 * ((x - session_mu) / session_sigma)**2)

def cdf_val(x):
    return (1.0 + math.erf((x - session_mu) / (session_sigma * math.sqrt(2.0)))) / 2.0

x_vals = []
y_pdf = []
y_cdf = []

start = session_mu - 4 * session_sigma
end = session_mu + 4 * session_sigma
steps = 500
step_size = (end - start) / steps

for i in range(steps + 1):
    val = start + i * step_size
    x_vals.append(val)
    y_pdf.append(pdf_val(val))
    y_cdf.append(cdf_val(val))

x_loss = [x for x in x_vals if x <= 0]
y_loss = [pdf_val(x) for x in x_loss]
x_profit = [x for x in x_vals if x > 0]
y_profit = [pdf_val(x) for x in x_profit]

fig = make_subplots(rows=1, cols=2, subplot_titles=(
    "Probability Density Function (PDF)", 
    "Cumulative Distribution Function (CDF)"
))

fig.add_trace(go.Scatter(x=x_vals, y=y_pdf, mode='lines', name='PDF', line=dict(color='navy', width=2), hoverinfo='x+y'), row=1, col=1)

if x_loss:
    fig.add_trace(go.Scatter(x=x_loss, y=y_loss, fill='tozeroy', mode='none', fillcolor='rgba(220, 20, 60, 0.4)', name='Loss Region', hoverinfo='none'), row=1, col=1)

if x_profit:
    fig.add_trace(go.Scatter(x=x_profit, y=y_profit, fill='tozeroy', mode='none', fillcolor='rgba(34, 139, 34, 0.4)', name='Profit Region', hoverinfo='none'), row=1, col=1)

fig.add_vline(x=session_mu, line_dash='dash', line_color='black', annotation_text=f'EV: {session_mu}', row=1, col=1)

fig.add_trace(go.Scatter(x=x_vals, y=y_cdf, mode='lines', name='CDF', line=dict(color='darkmagenta', width=2), hoverinfo='x+y'), row=1, col=2)
fig.add_vline(x=0, line_dash='dash', line_color='gray', annotation_text='Breakeven', row=1, col=2)
fig.add_hline(y=cdf_val(0), line_dash='dot', line_color='red', annotation_text=f'Prob of Loss: {cdf_val(0)*100:.1f}% ', annotation_position="top left", row=1, col=2)

fig.update_layout(
    title_text="Fun 21 Blackjack Session Outcomes (1125 Hands / 6-Deck)",
    title_x=0.5,
    showlegend=True,
    height=650,
    width=1200,
    xaxis_title="Net Units Won / Lost",
    yaxis_title="Probability Density",
    xaxis2_title="Net Units Won / Lost",
    yaxis2_title="Cumulative Probability"
)

fig.write_html('session_distribution.html')
print("Plotly HTML successfully saved to session_distribution.html!")
