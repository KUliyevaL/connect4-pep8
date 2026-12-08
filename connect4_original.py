"""Connect 4 — console game with Human/Human and Human/Computer modes.

Board coordinates are zero-based internally: row 0 is the top, row 5 is the bottom.
Players are represented by "X" and "O".
"""
from __future__ import annotations

import math
import random
import time
from typing import List, Optional, Tuple

ROWS = 6
COLS = 7
CONNECT = 4
EMPTY = "."
PLAYER = "X"
AI = "O"
CENTER_FIRST = [3, 2, 4, 1, 5, 0, 6]  # zero-based: displayed columns 4,3,5,2,6,1,7
WIN_SCORE = 1_000_000


Board = List[List[str]]


def create_board() -> Board:
    """Return a new empty 6x7 board."""
    return [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]


def valid_moves(board: Board) -> List[int]:
    """Return zero-based columns that still have an empty cell."""
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop_piece(board: Board, col: int, piece: str) -> Optional[int]:
    """Drop a piece into a column; return its row, or None for an invalid/full column."""
    if piece not in (PLAYER, AI):
        raise ValueError("piece must be 'X' or 'O'")
    if not 0 <= col < COLS or board[0][col] != EMPTY:
        return None
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            board[row][col] = piece
            return row
    return None


def undo_move(board: Board, col: int) -> None:
    """Undo the topmost piece in a column (used by minimax)."""
    for row in range(ROWS):
        if board[row][col] != EMPTY:
            board[row][col] = EMPTY
            return
    raise ValueError("cannot undo a move in an empty column")


def count_direction(board: Board, row: int, col: int, dr: int, dc: int, piece: str) -> int:
    """Count consecutive matching pieces from the adjacent cell in one direction."""
    total = 0
    r, c = row + dr, col + dc
    while 0 <= r < ROWS and 0 <= c < COLS and board[r][c] == piece:
        total += 1
        r += dr
        c += dc
    return total


def is_winning_move(board: Board, row: int, col: int, piece: str) -> bool:
    """Check only the four lines passing through the last placed piece."""
    # Each pair covers both directions of one line.
    directions = [(0, 1), (1, 0), (1, 1), (1, -1)]
    for dr, dc in directions:
        total = 1
        total += count_direction(board, row, col, dr, dc, piece)
        total += count_direction(board, row, col, -dr, -dc, piece)
        if total >= CONNECT:
            return True
    return False


def has_won(board: Board, piece: str) -> bool:
    """Full-board win check, mainly useful for tests and search terminal states."""
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] == piece and is_winning_move(board, r, c, piece):
                return True
    return False


def is_draw(board: Board, moves_played: int) -> bool:
    """A draw occurs only after win checks and when all 42 moves have been played."""
    return moves_played >= ROWS * COLS and not has_won(board, PLAYER) and not has_won(board, AI)


def print_board(board: Board) -> None:
    print()
    for row in board:
        print("  " + " ".join(row))
    print("  " + " ".join(str(c + 1) for c in range(COLS)))
    print()


def score_window(window: List[str], piece: str) -> int:
    """Evaluate a four-cell window from the AI's point of view."""
    opponent = PLAYER if piece == AI else AI
    own = window.count(piece)
    other = window.count(opponent)
    empty = window.count(EMPTY)

    score = 0
    if own == 4:
        score += 100
    elif own == 3 and empty == 1:
        score += 5
    elif own == 2 and empty == 2:
        score += 2

    # Penalize immediate opponent threats more strongly than rewarding a similar threat.
    if other == 3 and empty == 1:
        score -= 4
    return score


def evaluate_board(board: Board, piece: str = AI) -> int:
    """Heuristic: score all horizontal, vertical and diagonal 4-cell windows."""
    score = 0

    # Center-column preference.
    center_count = sum(1 for r in range(ROWS) if board[r][COLS // 2] == piece)
    score += center_count * 3

    # Horizontal windows.
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r][c + i] for i in range(4)], piece)

    # Vertical windows.
    for r in range(ROWS - 3):
        for c in range(COLS):
            score += score_window([board[r + i][c] for i in range(4)], piece)

    # Diagonal down-right windows.
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += score_window([board[r + i][c + i] for i in range(4)], piece)

    # Diagonal up-right windows.
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r - i][c + i] for i in range(4)], piece)

    return score


def minimax(board: Board, depth: int, alpha: float, beta: float, maximizing: bool,
            moves_played: int, use_pruning: bool = True, stats: Optional[dict] = None,
            ply: int = 0) -> Tuple[Optional[int], int]:
    """Return (best_column, score). Search depth counts future plies."""
    if stats is not None:
        stats["nodes"] = stats.get("nodes", 0) + 1

    # Check terminal states before heuristic cutoff.
    if has_won(board, AI):
        return None, WIN_SCORE - ply
    if has_won(board, PLAYER):
        return None, -WIN_SCORE + ply
    if moves_played >= ROWS * COLS:
        return None, 0
    if depth == 0:
        return None, evaluate_board(board, AI)

    moves = [c for c in CENTER_FIRST if c in valid_moves(board)]
    if not moves:
        return None, 0

    if maximizing:
        value = -math.inf
        best_col = moves[0]
        for col in moves:
            row = drop_piece(board, col, AI)
            score = minimax(board, depth - 1, alpha, beta, False,
                            moves_played + 1, use_pruning, stats, ply + 1)[1]
            undo_move(board, col)
            if score > value:
                value, best_col = score, col
            alpha = max(alpha, value)
            if use_pruning and alpha >= beta:
                if stats is not None:
                    stats["prunes"] = stats.get("prunes", 0) + 1
                break
        return best_col, int(value)

    value = math.inf
    best_col = moves[0]
    for col in moves:
        row = drop_piece(board, col, PLAYER)
        score = minimax(board, depth - 1, alpha, beta, True,
                        moves_played + 1, use_pruning, stats, ply + 1)[1]
        undo_move(board, col)
        if score < value:
            value, best_col = score, col
        beta = min(beta, value)
        if use_pruning and alpha >= beta:
            if stats is not None:
                stats["prunes"] = stats.get("prunes", 0) + 1
            break
    return best_col, int(value)


def choose_ai_move(board: Board, level: int, moves_played: int) -> int:
    """Choose a valid move at difficulty 1, 2 or 3."""
    moves = valid_moves(board)
    if not moves:
        raise ValueError("No legal moves remain")

    if level == 1:
        return random.choice(moves)

    # Level 2: win now, block opponent's immediate win, then prefer center.
    if level == 2:
        for col in moves:
            row = drop_piece(board, col, AI)
            won = is_winning_move(board, row, col, AI)
            undo_move(board, col)
            if won:
                return col
        for col in moves:
            row = drop_piece(board, col, PLAYER)
            opponent_wins = is_winning_move(board, row, col, PLAYER)
            undo_move(board, col)
            if opponent_wins:
                return col
        return min(moves, key=lambda c: abs(c - COLS // 2))

    if level == 3:
        # Prefer a modest, practical default depth; user may change it for the demo.
        _, best_col = None, None
        best_col, _ = minimax(board, depth=4, alpha=-math.inf, beta=math.inf,
                              maximizing=True, moves_played=moves_played)
        if best_col is None or best_col not in moves:
            return random.choice(moves)
        return best_col

    raise ValueError("Difficulty must be 1, 2 or 3")


def ask_int(prompt: str, low: int, high: int) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print(f"Please enter a number from {low} to {high}.")
            continue
        if low <= value <= high:
            return value
        print(f"Please enter a number from {low} to {high}.")


def play() -> None:
    print("=== CONNECT 4 ===")
    print("1. Human vs Human")
    print("2. Human vs Computer")
    mode = ask_int("Choose mode (1-2): ", 1, 2)
    level = 1
    if mode == 2:
        level = ask_int("Computer difficulty (1=Easy, 2=Medium, 3=Hard): ", 1, 3)

    board = create_board()
    moves_played = 0
    current = PLAYER

    while True:
        print_board(board)
        if mode == 2 and current == AI:
            print("Computer is thinking...")
            start = time.perf_counter()
            col = choose_ai_move(board, level, moves_played)
            elapsed = time.perf_counter() - start
            print(f"Computer chooses column {col + 1} ({elapsed:.3f}s)")
        else:
            col = ask_int(f"Player {current}, choose column (1-7): ", 1, COLS) - 1
            if col not in valid_moves(board):
                print("That column is full. Choose another one.")
                continue

        row = drop_piece(board, col, current)
        if row is None:
            print("Invalid move. Try again.")
            continue
        moves_played += 1

        # A win must be checked before the draw condition.
        if is_winning_move(board, row, col, current):
            print_board(board)
            print(f"Player {current} wins!")
            break
        if moves_played == ROWS * COLS:
            print_board(board)
            print("Draw!")
            break

        current = AI if current == PLAYER else PLAYER


if __name__ == "__main__":
    play()
