# Step 5 · The Magic Quadrant

**Project Work · Innovation Management · A.Y. 2026/27 · Team 30 · Quantum computing for Dell**

Notebook: `notebooks/STEP5_magic_quadrant.ipynb` (no PATSTAT query: it reads the CSV files of Steps 3 and 4). Outputs in `notebooks/outputs/step5/`.

## How the map is built

| | |
|---|---|
| **y: ability to execute** | joint present score of Step 3 (RRF on the 21 firms, incumbents and entrants on one scale) |
| **x: completeness of vision** | future score of Step 4 (rule-based recipe, 100 = average firm) |
| **Split** | medians of the 21 firms: present 72.0, future 102.5 |
| **Bubble** | families in the Step 3 window (2010-2018) |
| **Colour** | incumbent / entrant |
| **Deal tag for Dell** | `partner` for the large groups (the tutorial's `LARGE`), `restricted` for the Chinese firms (US outbound investment rules, in force since January 2025), `candidate` for the others |

## What it shows

| Quadrant | Firms |
|---|---|
| **Leaders** | Northrop Grumman, IBM, Google, IonQ, D-Wave, Intel, Microsoft, 1QBit, PsiQuantum, Toshiba (on the present median) |
| **Challengers** | Rigetti |
| **Visionaries** | Origin Quantum (exactly on the future median) |
| **Niche players** | Wells Fargo, Bull, and the Chinese quantum-communication firms (QuantumCTek, Ruban, Shenzhou, State Grid, Anhui Qasky, Hengtong Wentian, Zhejiang Quantum) |

Ten of the eleven firms above the present median are also above the future median: the map splits the sector in two blocks more than in four quadrants.

## Robustness

Six maps: present score with and without volume × future score rule-based, prediction-based and combined.

- 9 of the 10 Leaders are Leaders in all six maps; Rigetti is a Challenger in all six; no Chinese firm is ever a Leader.
- Only three positions move: Toshiba (Leader in 3/6, only when volume is in the present score), Origin Quantum (future above median in 2/6), State Grid (future above median in 4/6, always below the present median).
- IonQ is exactly the median firm of the prediction-based future score, so it stays a Leader by the smallest margin there; with the other two scores it is clearly above.

**The shortlist does not depend on the method.**

## Shortlist for Step 6

- **Candidates**: IonQ, D-Wave, 1QBit, PsiQuantum (Leaders), Rigetti (Challenger).
- **Partners, not targets**: IBM, Google, Microsoft, Intel, Northrop Grumman, Toshiba, Wells Fargo, Bull.
- **Out of reach**: the Chinese firms.

No reachable Visionary: every firm Dell can deal with is already strong today, and priced accordingly. Step 6 (`STEP6_dell_portfolio_fit.ipynb`, `docs/step6_dell_strategy.md`) chooses among the five.
