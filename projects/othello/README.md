# Othello

**Author:** Ashish Ghimire  
**Date:** November 16, 2026  
**Language:** Python 3.10 or newer

A graphical Othello game for two human players or a human and computer. The
computer can play either color and uses minimax with optional alpha-beta pruning.
The interface includes legal-move hints, turn indicators, disc counts, search
statistics, debug traces, and text-file game records.

## Run locally

From this directory, run `python main.py` with Python 3.10+ and Tkinter installed.
Use `python -m tkinter` to check GUI support. No third-party packages are required.

## Compare the searches

Start a new game, choose depth 4 and click **Compare pruning on / off** before playing a move.

| Opening search | Move | Value | States examined |
| --- | --- | ---: | ---: |
| Minimax | D3 | -25 | 317 |
| With alpha-beta pruning | D3 | -25 | 137 |

Pruning skipped 180 states (57%) on this board. The savings vary by position and search depth.
Run `python -m unittest -v` to check the rules and search without opening a window.

## Playing

Black moves first. Columns are A–H and rows are 1–8. Click a green plus mark to
place a disc. The banner identifies the current color and whether it is controlled
by a human or computer. The player cards show disc counts, and the yellow outline
marks the latest placement. A separate score display shows both players' totals.

A placement must trap at least one continuous line of opposing discs between
the new disc and an existing friendly disc. Captures may be horizontal, vertical
or diagonal. Every captured line flips. Gaps, jumping over friendly discs, and
chain-reaction captures are not allowed.

Clicking a player card or an existing disc explains the current legal placements;
it does not switch turns. An invalid placement leaves the board unchanged.
A player with no legal placements passes automatically. The game ends when
neither player can move, even if empty squares remain. The player with more discs
wins; equal disc counts produce a draw. Empty squares count for neither player.

## Controls

| Control | Function |
|---|---|
| Black / White | Select Human or Computer for each color |
| Depth | Set the number of future placements searched, from 1 to 8 |
| Alpha-beta pruning | Enable or disable pruning for subsequent searches |
| Debug | Enable detailed search traces; off initially |
| Auto-play computer turns | Play computer-controlled turns automatically; when off, wait for the Computer move button |
| Solve endgame | Search to the end when eight or fewer empty squares remain |
| Computer move for this turn | Let the computer play the current turn, regardless of its selected controller |
| Compare pruning on / off | Search the current board with both modes without placing a disc |
| New game | Start a new game, with an option to save the current record |
| Save game record | Export moves, boards, passes, settings, search counts, and final result |
| Save full debug trace | Export the latest completed search trace |

Settings can be changed between moves and persist until changed again. They do
not consume a turn. Controls are locked during a running search. With automatic
computer play disabled, search settings can be changed before pressing Computer
move. Higher depth, exhaustive searches without pruning, and large debug traces
can take longer to complete.

## Search

Minimax evaluates possible futures from the requesting color's perspective.
That color's turns maximize the value; the opponent's turns minimize it. Depth
counts disc placements, including the proposed move. Forced passes change the
player without using placement depth. Terminal positions stop immediately;
nonterminal positions at depth zero use the heuristic.

The heuristic combines mobility, corner ownership, risk around empty corners,
frontier exposure, and disc difference with greater weight late in the game.
Terminal wins and losses use values that dominate nonterminal estimates. These
weights are hand-chosen and do not guarantee a win against every opponent.

The endgame option raises effective depth to at least the number of empty
squares when eight or fewer remain. Selected and effective depth are recorded
separately. With this option disabled, searches use the selected depth.

Alpha-beta skips branches when alpha is at least beta. Both search modes use
the same heuristic and ordering: corners first, then row-major order. Ties keep
the first move. The comparison operation runs both modes on the same board at
the same effective depth, reports their chosen moves, values and state counts,
and leaves the board unchanged. It pauses automatic play after comparison.

The states-examined count includes every recursive entry: root, leaves, passes,
terminal positions and repeated positions. Helper calculations inside a heuristic
evaluation are not additional search states. Counts appear before an ordinary
computer move is placed. The AI estimate is distinct from the actual disc score.
