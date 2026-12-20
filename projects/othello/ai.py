"""Plain minimax with optional alpha-beta pruning and streamed search traces."""
from dataclasses import dataclass
from math import inf
from board import (BLACK, WHITE, EMPTY, CORNERS, DIRECTIONS, opponent, inside,
                   legal_moves, apply_move, score, move_name)


@dataclass
class SearchResult:
    """One search's chosen move, root-perspective value, and measured work."""
    move: tuple | None
    value: float
    states: int
    cutoffs: int


def evaluate(board, root):
    """Score corners, mobility, frontier exposure, corner danger, and late discs."""
    enemy = opponent(root)
    counts = score(board)
    ours, theirs = legal_moves(board, root), legal_moves(board, enemy)
    difference = counts[root] - counts[enemy]
    if not ours and not theirs:
        # A guaranteed result always outweighs every nonterminal estimate.
        return (100000 if difference > 0 else -100000 if difference < 0 else 0) + difference
    value = 25 * (len(ours) - len(theirs))
    for r, c in CORNERS:
        if board[r][c] != EMPTY:
            value += 800 * (1 if board[r][c] == root else -1)
        else:
            # Avoid giving access to an empty corner via its three neighbors.
            for nr in (r, 1 if r == 0 else 6):
                for nc in (c, 1 if c == 0 else 6):
                    if (nr, nc) != (r, c) and board[nr][nc] != EMPTY:
                        value -= 120 * (1 if board[nr][nc] == root else -1)
    for r in range(8):
        for c in range(8):
            if board[r][c] != EMPTY and any(
                    inside(r + dr, c + dc) and board[r + dr][c + dc] == EMPTY
                    for dr, dc in DIRECTIONS):
                value -= 8 * (1 if board[r][c] == root else -1)
    empties = 64 - counts[BLACK] - counts[WHITE]
    return value + (15 if empties <= 12 else 1) * difference


def ordered_moves(moves):
    """Try corners first, then row-major order, identically in both modes."""
    return sorted(moves, key=lambda m: (m not in CORNERS, m))


def choose_move(board, player, depth=3, pruning=True, debug=False, emit=print):
    """Search depth placements; passes change player without consuming depth.

    Count every recursive entry, including root, passes and leaves. Debug emits
    every visited path and its returned score; pruned paths were never searched.
    Bound-labeled scores at cutoffs are not necessarily exact minimax values.
    """
    opponent(player)
    if type(depth) is not int or depth < 1:
        raise ValueError('Depth must be a positive integer.')
    states = cutoffs = 0

    def visit(position, turn, remaining, alpha, beta, path):
        """Back up maxima for root and minima for its adversary."""
        nonlocal states, cutoffs
        states += 1
        moves = legal_moves(position, turn)
        terminal = not moves and not legal_moves(position, opponent(turn))
        label = ' -> '.join(path) or 'ROOT'
        if debug:
            role = 'MAX' if turn == player else 'MIN'
            emit(f'VISIT {label} (to move {turn}, {role}, remaining depth {remaining}, '
                 f'alpha={alpha}, beta={beta})')
        if terminal or remaining == 0:
            value = evaluate(position, player)
            if debug:
                emit(f'LEAF {label}: {value} ({"terminal" if terminal else "heuristic"})')
            return value, None
        if not moves:
            value, _ = visit(position, opponent(turn), remaining, alpha, beta,
                             path + [f'{turn}:PASS'])
            if debug:
                emit(f'RETURN {label}: {value} (pass; inherited value/bound)')
            return value, None
        maximizing = turn == player
        # MAX is the color requesting this search; it is not always Black.
        best, best_move = (-inf if maximizing else inf), None
        for move in ordered_moves(moves):
            value, _ = visit(apply_move(position, turn, move), opponent(turn),
                             remaining - 1, alpha, beta,
                             path + [f'{turn}:{move_name(move)}'])
            better_move = best_move is None
            if maximizing and value > best:
                better_move = True
            if not maximizing and value < best:
                better_move = True
            if better_move:
                best, best_move = value, move
            if maximizing:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            if pruning and alpha >= beta:
                # This branch cannot improve the choice higher in the tree.
                # Stop exploring these siblings; the root choice cannot improve.
                cutoffs += 1
                if debug:
                    emit(f'CUTOFF {label}: {best} '
                         f'({"lower" if maximizing else "upper"} bound); remaining siblings unsearched')
                break
        if debug:
            role = 'MAX' if maximizing else 'MIN'
            emit(f'RETURN {label}: {best} ({role} selects {turn}:{move_name(best_move)}; backed-up value/bound)')
        return best, best_move

    value, move = visit(board, player, depth, -inf, inf, [])
    if debug:
        emit(f'RESULT root={player}: move={move_name(move)}, minimax value={value}, '
             f'states={states}, cutoffs={cutoffs}')
    return SearchResult(move, value, states, cutoffs)
