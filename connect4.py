"""Connect 4 — console game with Human/Human and Human/Computer modes.

Board coordinates are zero-based internally: row 0 is the top, row 5 is the bottom.
Players are represented by "X" and "O".
"""
from __future__ import annotations

import math
import random
import time
from typing import Dict, List, Optional, Tuple

ROWS = 6
COLS = 7
CONNECT = 4
WINDOW_SIZE = 4
EMPTY = "."
PLAYER = "X"
AI = "O"
CENTER_FIRST = [3, 2, 4, 1, 5, 0, 6]
WIN_SCORE = 1_000_000

Board = List[List[str]]
SearchStats = Dict[str, int]


def create_board() -> Board:
    """Return a new empty 6x7 board."""
    return [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]


def valid_moves(board: Board) -> List[int]:
    """Return zero-based columns that still have an empty cell."""
    return [col for col in range(COLS) if board[0][col] == EMPTY]


def is_valid_piece(piece: str) -> bool:
    """Return True if the piece belongs to a valid player."""
    return piece in (PLAYER, AI)


def drop_piece(board: Board, col: int, piece: str) -> Optional[int]:
    """Drop a piece into a column; return its row, or None if invalid/full."""
    if not is_valid_piece(piece):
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


def count_direction(
    board: Board, row: int, col: int, dr: int, dc: int, piece: str
) -> int:
    """Count consecutive matching pieces from the adjacent cell in one direction."""
    total = 0
    current_row, current_col = row + dr, col + dc
    while (
        0 <= current_row < ROWS
        and 0 <= current_col < COLS
        and board[current_row][current_col] == piece
    ):
        total += 1
        current_row += dr
        current_col += dc
    return total


def is_winning_move(board: Board, row: int, col: int, piece: str) -> bool:
    """Check only the four lines passing through the last placed piece."""
    directions = [(0, 1), (1, 0), (1, 1), (1, -1)]
    for dr, dc in directions:
        total = 1
        total += count_direction(board, row, col, dr, dc, piece)
        total += count_direction(board, row, col, -dr, -dc, piece)
        if total >= CONNECT:
            return True
    return False


def has_won(board: Board, piece: str) -> bool:
    """Full-board win check, useful for tests and search terminal states."""
    for row in range(ROWS):
        for col in range(COLS):
            if board[row][col] == piece and is_winning_move(board, row, col, piece):
                return True
    return False


def is_draw(board: Board, moves_played: int) -> bool:
    """Return True if the board is full and neither player has won."""
    board_full = moves_played >= ROWS * COLS
    return board_full and not has_won(board, PLAYER) and not has_won(board, AI)


def print_board(board: Board) -> None:
    """Print the current game board with 1-based column numbers."""
    print()
    for row in board:
        print("  " + " ".join(row))
    print("  " + " ".join(str(col + 1) for col in range(COLS)))
    print()


def score_window(window: List[str], piece: str) -> int:
    """Evaluate a four-cell window from the given piece's perspective."""
    opponent = PLAYER if piece == AI else AI
    own = window.count(piece)
    other = window.count(opponent)
    empty = window.count(EMPTY)

    score = 0
    if own == CONNECT:
        score += 100
    elif own == 3 and empty == 1:
        score += 5
    elif own == 2 and empty == 2:
        score += 2

    if other == 3 and empty == 1:
        score -= 4
    return score


def collect_windows(board: Board) -> List[List[str]]:
    """Collect all horizontal, vertical, and diagonal 4-cell windows."""
    windows: List[List[str]] = []

    for row in range(ROWS):
        for col in range(COLS - WINDOW_SIZE + 1):
            windows.append([board[row][col + i] for i in range(WINDOW_SIZE)])

    for row in range(ROWS - WINDOW_SIZE + 1):
        for col in range(COLS):
            windows.append([board[row + i][col] for i in range(WINDOW_SIZE)])

    for row in range(ROWS - WINDOW_SIZE + 1):
        for col in range(COLS - WINDOW_SIZE + 1):
            windows.append([board[row + i][col + i] for i in range(WINDOW_SIZE)])

    for row in range(WINDOW_SIZE - 1, ROWS):
        for col in range(COLS - WINDOW_SIZE + 1):
            windows.append([board[row - i][col + i] for i in range(WINDOW_SIZE)])

    return windows


def evaluate_board(board: Board, piece: str = AI) -> int:
    """Heuristic evaluation of the board for the given piece."""
    center_col = COLS // 2
    center_count = sum(1 for row in range(ROWS) if board[row][center_col] == piece)
    score = center_count * 3

    for window in collect_windows(board):
        score += score_window(window, piece)

    return score


def record_prune(stats: Optional[SearchStats]) -> None:
    """Increment pruning counter when search statistics tracking is enabled."""
    if stats is not None:
        stats["prunes"] = stats.get("prunes", 0) + 1


def minimax(
    board: Board,
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
    moves_played: int,
    use_pruning: bool = True,
    stats: Optional[SearchStats] = None,
    ply: int = 0,
) -> Tuple[Optional[int], int]:
    """Return (best_column, score) using minimax with optional alpha-beta pruning."""
    if stats is not None:
        stats["nodes"] = stats.get("nodes", 0) + 1

    if has_won(board, AI):
        return None, WIN_SCORE - ply
    if has_won(board, PLAYER):
        return None, -WIN_SCORE + ply
    if moves_played >= ROWS * COLS:
        return None, 0
    if depth == 0:
        return None, evaluate_board(board, AI)

    ordered_moves = [col for col in CENTER_FIRST if col in valid_moves(board)]
    if not ordered_moves:
        return None, 0

    best_col = ordered_moves[0]
    if maximizing:
        value = -math.inf
        for col in ordered_moves:
            drop_piece(board, col, AI)
            _, score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                False,
                moves_played + 1,
                use_pruning,
                stats,
                ply + 1,
            )
            undo_move(board, col)
            if score > value:
                value, best_col = score, col
            alpha = max(alpha, value)
            if use_pruning and alpha >= beta:
                record_prune(stats)
                break
        return best_col, int(value)

    value = math.inf
    for col in ordered_moves:
        drop_piece(board, col, PLAYER)
        _, score = minimax(
            board,
            depth - 1,
            alpha,
            beta,
            True,
            moves_played + 1,
            use_pruning,
            stats,
            ply + 1,
        )
        undo_move(board, col)
        if score < value:
            value, best_col = score, col
        beta = min(beta, value)
        if use_pruning and alpha >= beta:
            record_prune(stats)
            break
    return best_col, int(value)


def find_immediate_winning_move(
    board: Board, moves: List[int], piece: str
) -> Optional[int]:
    """Return a column that gives an immediate win for piece, or None."""
    for col in moves:
        row = drop_piece(board, col, piece)
        won = row is not None and is_winning_move(board, row, col, piece)
        undo_move(board, col)
        if won:
            return col
    return None


def choose_ai_move(board: Board, level: int, moves_played: int) -> int:
    """Choose a valid column at difficulty 1, 2, or 3."""
    moves = valid_moves(board)
    if not moves:
        raise ValueError("No legal moves remain")

    if level == 1:
        return random.choice(moves)

    if level == 2:
        winning_move = find_immediate_winning_move(board, moves, AI)
        if winning_move is not None:
            return winning_move

        blocking_move = find_immediate_winning_move(board, moves, PLAYER)
        if blocking_move is not None:
            return blocking_move

        return min(moves, key=lambda col: abs(col - COLS // 2))

    if level == 3:
        best_col, _ = minimax(
            board,
            depth=4,
            alpha=-math.inf,
            beta=math.inf,
            maximizing=True,
            moves_played=moves_played,
        )
        if best_col is None or best_col not in moves:
            return random.choice(moves)
        return best_col

    raise ValueError("Difficulty must be 1, 2 or 3")


def ask_int(prompt: str, low: int, high: int) -> int:
    """Prompt the user until a valid integer within [low, high] is entered."""
    message = f"Please enter a number from {low} to {high}."
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print(message)
            continue
        if low <= value <= high:
            return value
        print(message)


def get_ai_turn_column(board: Board, level: int, moves_played: int) -> int:
    """Compute and display the computer's move and elapsed time."""
    print("Computer is thinking...")
    start = time.perf_counter()
    col = choose_ai_move(board, level, moves_played)
    elapsed = time.perf_counter() - start
    print(f"Computer chooses column {col + 1} ({elapsed:.3f}s)")
    return col


def get_human_turn_column(board: Board, current: str) -> int:
    """Prompt a human player until a non-full column is selected."""
    legal = set(valid_moves(board))
    while True:
        col = ask_int(f"Player {current}, choose column (1-7): ", 1, COLS) - 1
        if col in legal:
            return col
        print("That column is full. Choose another one.")


def play() -> None:
    """Run the main Connect 4 console game loop."""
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
            col = get_ai_turn_column(board, level, moves_played)
        else:
            col = get_human_turn_column(board, current)

        row = drop_piece(board, col, current)
        if row is None:
            print("Invalid move. Try again.")
            continue
        moves_played += 1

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