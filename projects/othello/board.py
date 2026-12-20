"""Othello rules and ASCII display, independent of input and AI."""

EMPTY, BLACK, WHITE = '.', 'B', 'W'
DIRECTIONS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
              if (dr, dc) != (0, 0)]
CORNERS = ((0, 0), (0, 7), (7, 0), (7, 7))


def opponent(player):
    """Return the other color; reject invalid colors."""
    if player not in (BLACK, WHITE):
        raise ValueError('Color must be B or W.')
    return WHITE if player == BLACK else BLACK


def initial_board():
    """Build a fresh board: White D4/E5, Black E4/D5."""
    board = [[EMPTY] * 8 for _ in range(8)]
    board[3][3] = board[4][4] = WHITE
    board[3][4] = board[4][3] = BLACK
    return board


def inside(row, col):
    """Check bounds before indexing (Python negative indices wrap around)."""
    return 0 <= row < 8 and 0 <= col < 8


def flips_for_move(board, player, move):
    """Collect contiguous opponent runs bracketed by the new disc and our disc."""
    enemy = opponent(player)
    row, col = move
    if not inside(row, col) or board[row][col] != EMPTY:
        return []
    flips = []
    for dr, dc in DIRECTIONS:
        r, c = row + dr, col + dc
        line = []
        while inside(r, c) and board[r][c] == enemy:
            line.append((r, c))
            r, c = r + dr, c + dc
        # An empty square or board edge cannot close a bracket.
        if line and inside(r, c) and board[r][c] == player:
            flips.extend(line)
    return flips


def legal_moves(board, player):
    """Return row-major legal moves mapped to all discs they flip."""
    # A legal move must flip at least one opposing disc.
    moves = {}
    for row in range(8):
        for col in range(8):
            flips = flips_for_move(board, player, (row, col))
            if len(flips) > 0:
                moves[(row, col)] = flips
    return moves


def apply_move(board, player, move):
    """Validate a placement and return a copy; never mutate the search parent."""
    flips = flips_for_move(board, player, move)
    if not flips:
        raise ValueError('Illegal move: place on an empty square and flip a disc.')
    result = [row[:] for row in board]
    for r, c in [move] + flips:
        result[r][c] = player
    return result


def game_over(board):
    """End only when neither color can move, even if squares remain empty."""
    return not legal_moves(board, BLACK) and not legal_moves(board, WHITE)


def score(board):
    """Count actual discs; empty squares do not count for either player."""
    return {p: sum(row.count(p) for row in board) for p in (BLACK, WHITE)}


def move_name(move):
    """Convert zero-based (row, column) to the rulebook's letter-number format."""
    return 'PASS' if move is None else chr(65 + move[1]) + str(move[0] + 1)


def parse_move(text):
    """Accept A1 through H8, ignoring surrounding whitespace and letter case."""
    text = text.strip().upper()
    if len(text) != 2 or text[0] not in 'ABCDEFGH' or text[1] not in '12345678':
        raise ValueError('Enter a square such as C4.')
    return int(text[1]) - 1, ord(text[0]) - 65


def render(board, moves=()):
    """Display discs, coordinates, legal-move stars, and current score."""
    lines = ['  A B C D E F G H']
    for r in range(8):
        lines.append(str(r + 1) + ' ' + ' '.join(
            '*' if (r, c) in moves and board[r][c] == EMPTY else board[r][c]
            for c in range(8)))
    counts = score(board)
    return '\n'.join(lines) + f"\nBlack: {counts[BLACK]}  White: {counts[WHITE]}"
