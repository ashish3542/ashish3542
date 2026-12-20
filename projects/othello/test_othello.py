"""Regression checks for the board and search. No display required."""
import unittest

from ai import choose_move
from board import (BLACK, WHITE, apply_move, game_over, initial_board,
                   legal_moves, move_name, parse_move, score)


class OthelloTests(unittest.TestCase):
    def test_opening(self):
        moves = legal_moves(initial_board(), BLACK)
        self.assertEqual({move_name(m) for m in moves}, {'C4', 'D3', 'E6', 'F5'})

    def test_capture_preserves_parent(self):
        board = initial_board()
        child = apply_move(board, BLACK, parse_move('D3'))
        self.assertEqual(score(child), {BLACK: 4, WHITE: 1})
        self.assertEqual(board, initial_board())

    def test_illegal_moves(self):
        for move in [(0, 0), (3, 3), (-1, 2), (8, 4)]:
            with self.subTest(move=move), self.assertRaises(ValueError):
                apply_move(initial_board(), BLACK, move)

    def test_pass_then_game_over(self):
        board = [list('BW.BBBBB')] + [list('BBBBBBBB') for _ in range(7)]
        self.assertFalse(legal_moves(board, WHITE))
        self.assertFalse(game_over(board))
        self.assertTrue(game_over(apply_move(board, BLACK, (0, 2))))

    def test_pruning_preserves_decision(self):
        board = initial_board()
        plain = choose_move(board, BLACK, 4, pruning=False)
        pruned = choose_move(board, BLACK, 4, pruning=True)
        self.assertEqual((plain.move, plain.value), (pruned.move, pruned.value))
        self.assertEqual(move_name(plain.move), 'D3')
        self.assertLess(pruned.states, plain.states)


if __name__ == '__main__':
    unittest.main()
