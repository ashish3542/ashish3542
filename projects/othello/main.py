"""Graphical Othello with minimax and alpha-beta pruning.

Author: Ashish Ghimire
Date: November 16, 2026
"""


import os
import queue
import tempfile
import threading
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime

from board import (BLACK, WHITE, EMPTY, initial_board, legal_moves, opponent,
                   apply_move, game_over, score, render, move_name)
from ai import choose_move

CELL = 58
MARGIN = 28
COLORS = {BLACK: 'Black', WHITE: 'White'}


def effective_depth(board, selected_depth, solve_endgame):
    """With eight or fewer empty squares, search every remaining placement.

    This is still minimax, just with enough depth to reach a real final result.
    Passes do not consume placement depth, so they cannot spoil an exact solve.
    """
    counts = score(board)
    empty_count = 64 - counts[BLACK] - counts[WHITE]
    if solve_endgame and empty_count <= 8:
        return max(selected_depth, empty_count, 1)
    return selected_depth


class OthelloGame:
    """Keep window widgets and the current game together in one ordinary class."""

    def __init__(self, window):
        """Create the controls, board canvas, history box, and first game."""
        self.window = window
        window.title('Othello | Human & Computer')
        window.geometry('1030x810')
        window.minsize(970, 790)
        self.busy = False
        self.closed = False
        self.results = queue.Queue()
        self.trace_file = None
        self.turn_job = None
        self.black_control = tk.StringVar(value='Human')
        self.white_control = tk.StringVar(value='Computer')
        self.depth = tk.IntVar(value=4)
        self.pruning = tk.BooleanVar(value=True)
        self.debug = tk.BooleanVar(value=False)
        self.auto = tk.BooleanVar(value=True)
        self.endgame = tk.BooleanVar(value=True)
        self.status = tk.StringVar()
        self.counts = tk.StringVar()
        self.last_play = tk.StringVar(value='Last move: none yet')
        self.hint_summary = tk.StringVar()
        self.statistics = tk.StringVar(value='States examined: —')
        self.locked_widgets = []

        outer = ttk.Frame(window, padding=16)
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text='OTHELLO', font=('Segoe UI', 24, 'bold')).pack(anchor='w')
        ttk.Label(outer, text='Click a green hint to place a disc. Black moves first.').pack(anchor='w')
        body = ttk.Frame(outer)
        body.pack(fill='both', expand=True, pady=12)
        left = ttk.Frame(body)
        left.pack(side='left', anchor='n')
        # A separate turn banner stays visible even if an error/help message changes.
        self.turn_banner = tk.Label(left, font=('Segoe UI', 15, 'bold'), pady=7)
        self.turn_banner.pack(fill='x', pady=(0, 6))
        players = ttk.Frame(left)
        players.pack(fill='x')
        self.player_buttons = {}
        for color in (BLACK, WHITE):
            # Default argument remembers this button's color, rather than the last
            # color visited by the loop. The click only shows hints, never a turn switch.
            button = tk.Button(players, command=lambda chosen=color: self.show_legal_moves(chosen),
                               font=('Segoe UI', 10, 'bold'), pady=5)
            button.pack(side='left', fill='x', expand=True)
            self.player_buttons[color] = button
        ttk.Label(left, textvariable=self.hint_summary, wraplength=510).pack(anchor='w', pady=5)
        size = MARGIN * 2 + CELL * 8
        self.canvas = tk.Canvas(left, width=size, height=size, bg='#eee9dc', highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind('<Button-1>', self.board_clicked)
        ttk.Label(left, textvariable=self.status, wraplength=510, font=('Segoe UI', 11)).pack(anchor='w', pady=8)
        ttk.Label(left, textvariable=self.statistics, wraplength=510).pack(anchor='w')

        right = ttk.Frame(body, padding=(18, 0, 0, 0))
        right.pack(side='left', fill='both', expand=True)
        # Game score counts real discs. It is NOT the AI's heuristic estimate.
        ttk.Label(right, text='GAME SCORE — number of discs', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        self.score_label = ttk.Label(right, textvariable=self.counts, font=('Segoe UI', 20, 'bold'))
        self.score_label.pack(anchor='w', pady=(2, 5))
        ttk.Label(right, textvariable=self.last_play, wraplength=360).pack(anchor='w', pady=(0, 8))
        ttk.Label(right, text='Players & search', font=('Segoe UI', 14, 'bold')).pack(anchor='w')
        for label, variable in [('Black', self.black_control), ('White', self.white_control)]:
            row = ttk.Frame(right)
            row.pack(fill='x', pady=4)
            ttk.Label(row, text=label, width=9).pack(side='left')
            box = ttk.Combobox(row, textvariable=variable, values=['Human', 'Computer'], state='readonly', width=16)
            box.pack(side='left')
            color = BLACK if label == 'Black' else WHITE
            box.bind('<Button-1>', lambda event, chosen=color: self.show_legal_moves(chosen))
            box.bind('<<ComboboxSelected>>', self.settings_changed)
            self.locked_widgets.append(box)
        row = ttk.Frame(right)
        row.pack(fill='x', pady=4)
        ttk.Label(row, text='Depth', width=9).pack(side='left')
        depth_box = ttk.Combobox(row, textvariable=self.depth, values=list(range(1, 9)), state='readonly', width=5)
        depth_box.pack(side='left')
        depth_box.bind('<<ComboboxSelected>>', self.settings_changed)
        self.locked_widgets.append(depth_box)
        for label, variable in [('Alpha-beta pruning', self.pruning),
                                ('Debug: trace searched sequences', self.debug),
                                ('Auto-play computer turns', self.auto),
                                ('Solve endgame (8 empty or fewer)', self.endgame)]:
            check = ttk.Checkbutton(right, text=label, variable=variable, command=self.settings_changed)
            check.pack(anchor='w', pady=3)
            self.locked_widgets.append(check)
        for label, command in [('Computer move for this turn', self.computer_move),
                               ('Compare pruning on / off', self.compare_pruning),
                               ('New game', self.new_game)]:
            button = ttk.Button(right, text=label, command=command)
            button.pack(fill='x', pady=3)
            self.locked_widgets.append(button)
        ttk.Button(right, text='Save game record', command=self.save_game).pack(fill='x', pady=3)
        ttk.Button(right, text='Save full debug trace', command=self.save_trace).pack(fill='x', pady=3)
        # Keep detailed search output separate from the normal game display. The
        # board, score, last move, and search count remain visible.
        self.debug_area = ttk.Frame(right)
        ttk.Label(self.debug_area, text='Debug details', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        log_frame = ttk.Frame(self.debug_area)
        log_frame.pack(fill='both', expand=True)
        self.history = tk.Text(log_frame, width=43, height=6, wrap='word', state='disabled', font=('Consolas', 9))
        scrollbar = ttk.Scrollbar(log_frame, command=self.history.yview)
        self.history.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.history.pack(fill='both', expand=True)
        window.protocol('WM_DELETE_WINDOW', self.close)
        self.new_game()
        window.after(100, self.check_search)

    def log(self, text):
        """Append a readable message to the window; the full record is separate."""
        self.history.configure(state='normal')
        self.history.insert('end', text + '\n')
        # Limit just the preview so deep debug runs do not slow the window.
        if int(self.history.index('end-1c').split('.')[0]) > 600:
            self.history.delete('1.0', '200.0')
        self.history.see('end')
        self.history.configure(state='disabled')

    def new_game(self):
        """Reset play and the full record; offer to save any previous game first."""
        if self.busy:
            return
        if hasattr(self, 'record') and len(self.record) > 2:
            answer = messagebox.askyesnocancel('New game', 'Save the current game record before starting over?')
            if answer is None or (answer and not self.save_game()):
                return
        if self.turn_job:
            self.window.after_cancel(self.turn_job)
            self.turn_job = None
        if self.trace_file:
            self.trace_file.close()
            self.trace_file = None
        self.board = initial_board()
        self.turn = BLACK
        self.last_move = None
        self.finished = False
        self.history.configure(state='normal')
        self.history.delete('1.0', 'end')
        self.history.configure(state='disabled')
        self.record = [f'Othello game started {datetime.now().isoformat(timespec="seconds")}', render(self.board),
                       f'Initial controllers: Black={self.black_control.get()}, White={self.white_control.get()}']
        self.statistics.set('States examined: —')
        self.log('New game. Black begins. Green dots are legal squares.')
        self.update_turn()
        self.last_play.set('Last move: none yet')
        self.update_debug_view()

    def update_debug_view(self):
        """Show the long trace panel only when the Debug checkbox is selected."""
        if self.debug.get():
            self.debug_area.pack(fill='both', expand=True)
        else:
            self.debug_area.pack_forget()

    def settings_changed(self, event=None):
        """Changing a checkbox does not consume a turn; it affects the next search."""
        if not self.busy:
            self.update_debug_view()
            self.record.append(f'Settings: Black={self.black_control.get()}, White={self.white_control.get()}, '
                               f'depth={self.depth.get()}, pruning={self.pruning.get()}, debug={self.debug.get()}, '
                               f'auto={self.auto.get()}, endgame={self.endgame.get()}')
            self.update_turn()

    def draw_board(self):
        """Redraw squares, coordinates, discs, legal hints, and last-move outline."""
        self.canvas.delete('all')
        moves = legal_moves(self.board, self.turn) if not self.finished else {}
        for index in range(8):
            center = MARGIN + index * CELL + CELL / 2
            self.canvas.create_text(center, 13, text=chr(65 + index), font=('Segoe UI', 11, 'bold'))
            self.canvas.create_text(13, center, text=str(index + 1), font=('Segoe UI', 11, 'bold'))
        for row in range(8):
            for col in range(8):
                x, y = MARGIN + col * CELL, MARGIN + row * CELL
                self.canvas.create_rectangle(x, y, x + CELL, y + CELL, fill='#176a49', outline='#104c36')
                disc = self.board[row][col]
                if disc != EMPTY:
                    color = '#17211e' if disc == BLACK else '#fffaf0'
                    self.canvas.create_oval(x + 6, y + 6, x + CELL - 6, y + CELL - 6,
                                            fill=color, outline='#b4c5b4', width=1)
                elif (row, col) in moves:
                    self.canvas.create_oval(x + 20, y + 20, x + 38, y + 38,
                                            fill='#8ee5a0', outline='#c8ffd2')
                    self.canvas.create_text(x + CELL / 2, y + CELL / 2, text='+',
                                            fill='#104c36', font=('Segoe UI', 12, 'bold'))
                if (row, col) == self.last_move:
                    self.canvas.create_rectangle(x + 2, y + 2, x + CELL - 2, y + CELL - 2,
                                                 outline='#ffd56b', width=3)
        counts = score(self.board)
        self.counts.set(f'Black  {counts[BLACK]}     White  {counts[WHITE]}')
        # Use the same turn value for the banner, active player, and legal hints.
        
        controller = self.black_control.get() if self.turn == BLACK else self.white_control.get()
        if self.finished:
            self.turn_banner.configure(text='GAME OVER', bg='#ead4a0', fg='#202820')
            self.hint_summary.set('No more moves. See the result below the board.')
        else:
            color_name = COLORS[self.turn]
            background = '#17211e' if self.turn == BLACK else '#fffaf0'
            foreground = '#ffffff' if self.turn == BLACK else '#17211e'
            self.turn_banner.configure(text=f'{color_name.upper()}\'S TURN — {controller}',
                                       bg=background, fg=foreground)
            names = ', '.join(move_name(move) for move in moves)
            self.hint_summary.set(f'{color_name} can play: {names}. Click a green dot.')
        for color, button in self.player_buttons.items():
            control = self.black_control.get() if color == BLACK else self.white_control.get()
            text = f'{COLORS[color]} · {control} · {counts[color]} discs'
            if color == self.turn and not self.finished:
                text += '  ← TURN'
            button.configure(text=text, relief='sunken' if color == self.turn and not self.finished else 'raised')

    def show_legal_moves(self, color):
        """Click a player card/disc to explain whose legal placements are shown."""
        if self.busy:
            self.status.set(f'{COLORS[self.turn]} is thinking. Please wait for the search.')
            return
        if self.finished:
            self.status.set('The game is over. Choose New game to play again.')
            return
        # Looking at another player's card must never let them move out of turn.
        if color != self.turn:
            self.status.set(f'It is {COLORS[self.turn]}\'s turn. {COLORS[color]} must wait. '
                            f'Green dots show {COLORS[self.turn]}\'s legal moves.')
        elif self.is_computer_turn():
            self.status.set(f'Green dots show {COLORS[color]}\'s legal moves. This color is controlled by the computer.')
        else:
            self.status.set(f'You are playing {COLORS[color]}. Click any green dot to place your disc.')
        self.draw_board()

    def is_computer_turn(self):
        """Look up this color's selected controller (either color may be AI)."""
        control = self.black_control if self.turn == BLACK else self.white_control
        return control.get() == 'Computer'

    def update_turn(self):
        """Handle finish/pass rules before offering a human or computer turn."""
        if self.turn_job:
            self.window.after_cancel(self.turn_job)
            self.turn_job = None
        if game_over(self.board):
            self.finished = True
            counts = score(self.board)
            difference = counts[BLACK] - counts[WHITE]
            result = 'Draw!' if difference == 0 else f'{COLORS[BLACK if difference > 0 else WHITE]} wins by {abs(difference)} discs!'
            self.status.set(result)
            self.record.append(f'FINAL: Black {counts[BLACK]}, White {counts[WHITE]}. {result}')
            self.log(result)
        else:
            if not legal_moves(self.board, self.turn):
                text = f'{COLORS[self.turn]} must pass: no legal moves.'
                self.log(text)
                self.record.append(text)
                self.turn = opponent(self.turn)
            if self.is_computer_turn():
                self.status.set(f'{COLORS[self.turn]}: computer turn. Adjust settings, or press Computer move.')
                if self.auto.get():
                    self.turn_job = self.window.after(600, self.computer_move)
            else:
                self.status.set(f'{COLORS[self.turn]}: click a legal square, or ask the computer to play this turn.')
        self.draw_board()

    def board_clicked(self, event):
        """Translate a mouse click to a row/column and reject illegal moves."""
        if self.busy or self.finished:
            return
        col = (event.x - MARGIN) // CELL
        row = (event.y - MARGIN) // CELL
        if 0 <= row < 8 and 0 <= col < 8 and self.board[row][col] != EMPTY:
            self.show_legal_moves(self.board[row][col])
            return
        if self.is_computer_turn():
            self.status.set(f'It is {COLORS[self.turn]}\'s computer turn. Wait, or press Computer move.')
            return
        if (row, col) not in legal_moves(self.board, self.turn):
            self.status.set('That square is not legal. Click one of the green dots.')
            return
        self.make_move((row, col), 'Human')

    def make_move(self, move, source):
        """Apply one legal placement, record it, then switch turns."""
        color = self.turn
        self.board = apply_move(self.board, color, move)
        self.last_move = move
        text = f'{COLORS[color]} ({source}) plays {move_name(move)}'
        self.last_play.set(f'Last move: {COLORS[color]} ({source}) → {move_name(move)}')
        self.log(text)
        self.record.extend([text, render(self.board)])
        self.turn = opponent(color)
        self.update_turn()

    def computer_move(self):
        """Ask minimax to play for the current color, even if it is a human color."""
        self.start_search(compare=False)

    def compare_pruning(self):
        """Compare two searches of the SAME board; do not make either move."""
        self.start_search(compare=True)

    def start_search(self, compare):
        """Take a snapshot and launch search without blocking window repainting."""
        if self.busy or self.finished:
            return
        if self.turn_job:
            self.window.after_cancel(self.turn_job)
            self.turn_job = None
        self.busy = True
        for widget in self.locked_widgets:
            widget.configure(state='disabled')
        self.status.set('Comparing the same position...' if compare else f'{COLORS[self.turn]} is thinking...')
        depth = effective_depth(self.board, self.depth.get(), self.endgame.get())
        settings = f'Search {COLORS[self.turn]}: selected depth={self.depth.get()}, effective depth={depth}, pruning={self.pruning.get()}, debug={self.debug.get()}'
        self.record.append(settings)
        if self.debug.get():
            # Show the current search alone so old debug=False entries are not
            # mistaken for settings of the new trace. The game record is intact.
            self.history.configure(state='normal')
            self.history.delete('1.0', 'end')
            self.history.configure(state='disabled')
        self.log(settings)
        # Tkinter belongs to the main thread. The worker gets plain Python values,
        # then sends its result through a queue. It never touches a widget.
        worker = threading.Thread(target=self.search_worker,
                                  args=([row[:] for row in self.board], self.turn, depth,
                                        self.pruning.get(), self.debug.get(), compare), daemon=True)
        worker.start()

    def search_worker(self, board, turn, depth, pruning, debug, compare):
        """Run the slow calculation; stream every debug line to a temporary file."""
        trace = tempfile.TemporaryFile(mode='w+t', encoding='utf-8')
        try:
            def write_trace(line):
                """Write one searched path without keeping an enormous list in memory."""
                trace.write(line + '\n')
            if debug:
                write_trace(f'SEARCH root={turn} ({COLORS[turn]}), effective depth={depth}')
                write_trace('All values below are from this root color\'s perspective.')
                write_trace(render(board))
            if compare:
                if debug:
                    write_trace('=== PLAIN MINIMAX: PRUNING OFF ===')
                plain = choose_move(board, turn, depth, False, debug, write_trace)
                if debug:
                    write_trace('=== ALPHA-BETA: PRUNING ON (SAME BOARD AND DEPTH) ===')
                pruned = choose_move(board, turn, depth, True, debug, write_trace)
                result = (plain, pruned)
            else:
                if debug:
                    write_trace(f'=== PRUNING {"ON" if pruning else "OFF"} ===')
                result = choose_move(board, turn, depth, pruning, debug, write_trace)
            trace.seek(0)
            if self.closed:
                trace.close()
                return
            self.results.put((compare, result, trace, None))
        except Exception as error:
            trace.close()
            self.results.put((compare, None, None, str(error)))

    def check_search(self):
        """Poll results on the GUI thread; show counts BEFORE applying the move."""
        if self.closed:
            return
        try:
            compare, result, trace, error = self.results.get_nowait()
        except queue.Empty:
            self.window.after(100, self.check_search)
            return
        self.busy = False
        if compare or error:
            for widget in self.locked_widgets:
                widget.configure(state='readonly' if isinstance(widget, ttk.Combobox) else 'normal')
        if error:
            self.status.set('Search stopped. Try a lower depth.')
            messagebox.showerror('Search error', error)
        else:
            if self.trace_file:
                self.trace_file.close()
            self.trace_file = trace
            preview = []
            for _ in range(150):
                line = trace.readline()
                if not line:
                    break
                preview.append(line.rstrip())
            if preview:
                self.log('\n'.join(preview))
                self.log('[Trace preview: first 150 lines. Full trace available for export.]')
            trace.seek(0)
            if compare:
                plain, pruned = result
                text = (f'Same board, depth: {effective_depth(self.board, self.depth.get(), self.endgame.get())}\n'
                        f'Pruning OFF: {plain.states} states, move {move_name(plain.move)}, score {plain.value}\n'
                        f'Pruning ON: {pruned.states} states, move {move_name(pruned.move)}, score {pruned.value}\n'
                        f'States saved: {plain.states - pruned.states}')
                self.log(text)
                self.record.append(text)
                self.statistics.set(text)
                self.status.set('Comparison finished. Board unchanged. Choose your next action.')
                # Deliberately pause here to allow inspection of comparison results.
            else:
                text = f'States examined: {result.states} | Cutoffs: {result.cutoffs} | AI estimate: {result.value}'
                self.log(text)
                self.record.append(text)
                self.statistics.set(text)
                self.draw_board()
                # Give the display time to show statistics before the AI places its disc.
                self.busy = True
                self.window.after(200, lambda: self.finish_computer_move(result.move))
        self.window.after(100, self.check_search)

    def finish_computer_move(self, move):
        """Commit the already calculated move; release the brief display lock."""
        self.busy = False
        for widget in self.locked_widgets:
            widget.configure(state='readonly' if isinstance(widget, ttk.Combobox) else 'normal')
        self.make_move(move, 'Computer')

    def save_game(self):
        """Save the game history, including moves, boards, search settings and result."""
        filename = filedialog.asksaveasfilename(title='Save game record', defaultextension='.txt',
                                               initialfile='othello_game.txt', filetypes=[('Text file', '*.txt')])
        if not filename:
            return False
        try:
            with open(filename, 'w', encoding='utf-8') as file:
                file.write('\n\n'.join(self.record))
                if not self.finished:
                    file.write('\n\nGame still in progress; no final winner declared.\n')
            self.log('Game record saved.')
            return True
        except OSError as error:
            messagebox.showerror('Could not save', str(error))
            return False

    def save_trace(self):
        """Export every line from the latest completed search, beyond the preview."""
        if not self.trace_file:
            messagebox.showinfo('Debug trace', 'Enable Debug and make a computer move first.')
            return
        filename = filedialog.asksaveasfilename(title='Save latest full search trace', defaultextension='.txt',
                                               initialfile='othello_debug.txt', filetypes=[('Text file', '*.txt')])
        if filename:
            try:
                self.trace_file.seek(0)
                with open(filename, 'w', encoding='utf-8') as file:
                    for line in self.trace_file:
                        file.write(line)
                self.trace_file.seek(0)
                self.log('Full debug trace saved.')
            except OSError as error:
                messagebox.showerror('Could not save', str(error))

    def close(self):
        """Offer a record save, release the trace, and close the window."""
        answer = messagebox.askyesnocancel('Close Othello', 'Save the game record before closing?')
        if answer is None or (answer and not self.save_game()):
            return
        self.closed = True
        if self.trace_file:
            self.trace_file.close()
        self.window.destroy()


def create_window():

    import sys
    try:
        return tk.Tk(), None
    except tk.TclError:
        source = Path(sys.executable).parent / 'tcl'
        if not (source / 'tcl8.6' / 'init.tcl').exists():
            raise
        temporary = tempfile.TemporaryDirectory(prefix='othello_tk_')
        target = Path(temporary.name)
        for folder in ('tcl8.6', 'tk8.6'):
            shutil.copytree(source / folder, target / folder)
        os.environ['TCL_LIBRARY'] = str(target / 'tcl8.6')
        os.environ['TK_LIBRARY'] = str(target / 'tk8.6')
        return tk.Tk(), temporary


def main():
    """Start the graphical app when VS Code runs this file."""
    window, temporary = create_window()
    OthelloGame(window)
    window.mainloop()
    if temporary:
        temporary.cleanup()


if __name__ == '__main__':
    main()
