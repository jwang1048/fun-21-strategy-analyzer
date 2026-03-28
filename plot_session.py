import math
import subprocess
import sys

def install(package):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

try:
    import matplotlib.pyplot as plt
except ImportError:
    print("Matplotlib not found. Installing now...")
    install('matplotlib')
    import matplotlib.pyplot as plt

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

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

ax1.plot(x_vals, y_pdf, color='navy', lw=2)
x_loss = [x for x in x_vals if x <= 0]
y_loss = [y_pdf[i] for i, x in enumerate(x_vals) if x <= 0]
x_profit = [x for x in x_vals if x > 0]
y_profit = [y_pdf[i] for i, x in enumerate(x_vals) if x > 0]

if x_loss:
    ax1.fill_between(x_loss, y_loss, color='crimson', alpha=0.3, label='Loss Region (<0)')
if x_profit:
    ax1.fill_between(x_profit, y_profit, color='forestgreen', alpha=0.3, label='Profit Region (>0)')

ax1.axvline(session_mu, color='black', linestyle='--', label=f'Expected Mean: {session_mu} units')
ax1.set_title('Probability Density Function (PDF)\n1125 Hands of Fun 21 (6-Deck Shoe)', fontsize=12)
ax1.set_xlabel('Net Units Won / Lost', fontsize=11)
ax1.set_ylabel('Probability Density', fontsize=11)
ax1.legend(loc='upper right')
ax1.grid(True, alpha=0.2)

ax2.plot(x_vals, y_cdf, color='darkmagenta', lw=2)
ax2.axvline(0, color='gray', linestyle='--', label='Breakeven Boundary')
ax2.axhline(cdf_val(0), color='crimson', linestyle=':', label=f'Probability of Loss: {cdf_val(0)*100:.1f}%')
ax2.set_title('Cumulative Distribution Function (CDF)\n1125 Hands of Fun 21 (6-Deck Shoe)', fontsize=12)
ax2.set_xlabel('Net Units Won / Lost', fontsize=11)
ax2.set_ylabel('Cumulative Probability %', fontsize=11)
ax2.legend(loc='upper left')
ax2.grid(True, alpha=0.2)

plt.tight_layout()
plt.savefig('session_distribution.png', dpi=300)
print("Distribution plot successfully saved natively to session_distribution.png!")
