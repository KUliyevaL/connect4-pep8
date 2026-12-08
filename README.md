# Connect 4 in Python

## Features
- 6 rows × 7 columns, with pieces falling to the lowest empty cell.
- Human vs Human and Human vs Computer modes.
- Three computer levels:
  1. Easy: random legal move.
  2. Medium: win immediately if possible, block an immediate human win, otherwise prefer the center.
  3. Hard: depth-4 minimax with alpha-beta pruning, center-first move ordering, and heuristic evaluation.
- Win checks in horizontal, vertical, and both diagonal directions.
- Draw detection after the 42nd move, after checking for a win.
- Input validation and console display.
- Automated unit tests.

## Requirements
Python 3.9+; no third-party packages required.

## Run
```bash
python connect4.py
```

## Run tests
```bash
python -m unittest -v test_connect4.py
```

## Compare alpha-beta pruning
```bash
python benchmark_pruning.py
```
This runs the same board position at depth 4 with pruning off and on, printing the explored-node counts. The exact counts depend on the implementation and position; use the output produced on your own run in the defense.

## Project files
- `connect4.py` — game, board logic, AI and console interface.
- `test_connect4.py` — automated tests.
- `DEFENSE_GUIDE_AZ.md` — explanation and oral-defense practice.
- `REPORT.md` — short project report.
- `benchmark_pruning.py` — compares explored nodes with alpha-beta pruning on/off.

## Important implementation notes
Board rows are indexed from 0 (top) to 5 (bottom); columns are indexed from 0 to 6.
The user sees columns numbered 1 to 7. The center-first search order is `[3, 2, 4, 1, 5, 0, 6]`, equivalent to displayed columns `4, 3, 5, 2, 6, 1, 7`.

The hard AI uses heuristic weights from the assignment: AI 3 + 1 empty = +5; AI 2 + 2 empty = +2; opponent 3 + 1 empty = -4; center-column pieces receive +3 each. Four-in-a-row terminal states receive a large score; `ply` makes quicker wins preferable and later losses less bad.

## Honest limitation
Depth 4 is the required minimum. Deeper searches may play more strongly but can take longer. A depth-4 heuristic search is not guaranteed to find the globally optimal move in every position. Explain this trade-off during the defense.
