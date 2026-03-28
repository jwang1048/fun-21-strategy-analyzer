# Blackjack Project File Index

This repository contains tools for calculating basic strategy, house edge, and counting deviations for **Fun 21** (a variant of Spanish 21).

## Core Logic & Calculators
- **[calculator_charts.py](file:///c:/Users/fromt/Documents/projects/blackjack/calculator_charts.py)**: The main engine. Computes optimal basic strategy and EV for every hand/upcard combination. Supports multiple deck configurations (6, 8, infinite).
- **[eor_calculator.py](file:///c:/Users/fromt/Documents/projects/blackjack/eor_calculator.py)**: Calculates the **Effect of Removal (EOR)** for each rank, showing how removing a specific card affects the player's overall EV.
- **[evaluator.py](file:///c:/Users/fromt/Documents/projects/blackjack/evaluator.py)**: A general-purpose hand evaluator and simulator.
- **[pmf_infinite.py](file:///c:/Users/fromt/Documents/projects/blackjack/pmf_infinite.py)**: Calculates probability mass functions for infinite deck scenarios.
- **[standard_bj_he.py](file:///c:/Users/fromt/Documents/projects/blackjack/standard_bj_he.py)**: Computes the house edge of Fun 21 when using a standard H17 Blackjack basic strategy (useful for benchmarking the "cost" of not using the specialized Fun 21 strategy).

## Strategy & Deviation Analysis
- **[generate_deviations_v2.py](file:///c:/Users/fromt/Documents/projects/blackjack/generate_deviations_v2.py)**: (New) Calculates strategy deviation indices (True Count thresholds) for a modified Hi-Lo count (3-6 = +1, 2 = 0).
- **[low_bust_he.py](file:///c:/Users/fromt/Documents/projects/blackjack/low_bust_he.py)**: Evaluates the house edge for a "Low-Bust" deviation strategy (a set of simplified manual deviations).
- **[low_bust_he_v2.py](file:///c:/Users/fromt/Documents/projects/blackjack/low_bust_he_v2.py)**: Version 2 of the Low-Bust strategy evaluator.
- **[deviations.txt](file:///c:/Users/fromt/Documents/projects/blackjack/deviations.txt)**: A list of manual strategy adjustments and rules-of-thumb.

## Simulation & Data Analysis
- **[simulate_session.py](file:///c:/Users/fromt/Documents/projects/blackjack/simulate_session.py)**: Simulates thousands of playing sessions to determine win/loss distributions.
- **[monte_carlo_counter.py](file:///c:/Users/fromt/Documents/projects/blackjack/monte_carlo_counter.py)**: A Monte Carlo simulator for testing card counting effectiveness.
- **[simulate_outcomes.py](file:///c:/Users/fromt/Documents/projects/blackjack/simulate_outcomes.py)**: Quick script for simulating single hand outcomes.
- **[plot_session.py](file:///c:/Users/fromt/Documents/projects/blackjack/plot_session.py)** & **[plot_plotly.py](file:///c:/Users/fromt/Documents/projects/blackjack/plot_plotly.py)**: Data visualization scripts for session results.

## Presentation & Output
- **[generate_html_charts.py](file:///c:/Users/fromt/Documents/projects/blackjack/generate_html_charts.py)**: Generates a comprehensive HTML dashboard (`index.html`) containing strategy tables and action EVs.
- **[generate_printable_chart.py](file:///c:/Users/fromt/Documents/projects/blackjack/generate_printable_chart.py)**: Creates a high-contrast, ink-saving printable strategy card (`strategy_card.html`) optimized for 8.5x11 paper.
- **[dev_charts_6deck.txt](file:///c:/Users/fromt/Documents/projects/blackjack/dev_charts_6deck.txt)** (et al): Text files containing generated strategy and EV data for various deck counts.

## Rules & Configuration
- **[official_rules.txt](file:///c:/Users/fromt/Documents/projects/blackjack/official_rules.txt)**: Detailed game rules for Reference.
- **[rules.txt](file:///c:/Users/fromt/Documents/projects/blackjack/rules.txt)**: Simplified rule summary.
- **[strategy_6_deck.txt](file:///c:/Users/fromt/Documents/projects/blackjack/strategy_6_deck.txt)**: The calculated basic strategy for a 6-deck shoe.

## Side Bets
- **[lucky_ladies_he.py](file:///c:/Users/fromt/Documents/projects/blackjack/lucky_ladies_he.py)**: House edge calculator for the "Lucky Ladies" side bet.
