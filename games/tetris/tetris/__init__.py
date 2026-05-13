import json
import os
import random
import time
from pathlib import Path

import blessed

W, H = 80, 24
BW, BH = 10, 20   # board width/height in cells
CELL = 2           # display chars per cell

BX = 2             # board left border column
BY = 1             # board top border row
# Right panel x: left border + 1 cell border + cells + right border + gap
PX = BX + 1 + BW * CELL + 1 + 2   # = 26

LINE_SCORES = [0, 40, 100, 300, 1200]


def fall_speed(level):
    return max(0.05, 0.8 - (level - 1) * 0.05)


# Each piece: 4 rotation states, each a list of (row, col) offsets from origin.
PIECES = [
    # 0: I — cyan
    {'color': 'cyan', 'rotations': [
        [(0, 0), (0, 1), (0, 2), (0, 3)],
        [(0, 2), (1, 2), (2, 2), (3, 2)],
        [(2, 0), (2, 1), (2, 2), (2, 3)],
        [(0, 1), (1, 1), (2, 1), (3, 1)],
    ]},
    # 1: O — yellow
    {'color': 'yellow', 'rotations': [
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
        [(0, 0), (0, 1), (1, 0), (1, 1)],
    ]},
    # 2: T — magenta
    {'color': 'magenta', 'rotations': [
        [(0, 1), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (1, 0), (1, 1), (2, 0)],
        [(0, 0), (0, 1), (0, 2), (1, 1)],
        [(0, 1), (1, 0), (1, 1), (2, 1)],
    ]},
    # 3: S — green
    {'color': 'green', 'rotations': [
        [(0, 1), (0, 2), (1, 0), (1, 1)],
        [(0, 0), (1, 0), (1, 1), (2, 1)],
        [(0, 1), (0, 2), (1, 0), (1, 1)],
        [(0, 0), (1, 0), (1, 1), (2, 1)],
    ]},
    # 4: Z — red
    {'color': 'red', 'rotations': [
        [(0, 0), (0, 1), (1, 1), (1, 2)],
        [(0, 1), (1, 0), (1, 1), (2, 0)],
        [(0, 0), (0, 1), (1, 1), (1, 2)],
        [(0, 1), (1, 0), (1, 1), (2, 0)],
    ]},
    # 5: J — blue
    {'color': 'blue', 'rotations': [
        [(0, 0), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (0, 1), (1, 0), (2, 0)],
        [(0, 0), (0, 1), (0, 2), (1, 2)],
        [(0, 1), (1, 1), (2, 0), (2, 1)],
    ]},
    # 6: L — white (bright)
    {'color': 'white', 'rotations': [
        [(0, 2), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (1, 0), (2, 0), (2, 1)],
        [(0, 0), (0, 1), (0, 2), (1, 0)],
        [(0, 0), (0, 1), (1, 1), (2, 1)],
    ]},
]

SPAWN_COL = 3


def main():
    term = blessed.Terminal()

    left_key  = os.environ.get('RETRO_KEY_LEFT',  'KEY_LEFT')
    right_key = os.environ.get('RETRO_KEY_RIGHT', 'KEY_RIGHT')
    up_key    = os.environ.get('RETRO_KEY_UP',    'KEY_UP')
    down_key  = os.environ.get('RETRO_KEY_DOWN',  'KEY_DOWN')
    a_key     = os.environ.get('RETRO_KEY_A',     'z')   # hard drop
    b_key     = os.environ.get('RETRO_KEY_B',     'x')   # hold
    c_key     = os.environ.get('RETRO_KEY_C',     'c')   # rotate

    def _at(x, y):
        ox = max(0, (term.width  - W) // 2)
        oy = max(0, (term.height - H) // 2)
        return term.move_xy(ox + x, oy + y)

    def _col(name):
        return {
            'cyan':    term.cyan,
            'yellow':  term.yellow,
            'magenta': term.magenta,
            'green':   term.green,
            'red':     term.red,
            'blue':    term.blue,
            'white':   term.white,
        }.get(name, '')

    # ── game state ──────────────────────────────────────────────────────────
    board  = [[None] * BW for _ in range(BH)]
    score  = 0
    high   = 0
    lines  = 0
    level  = 1
    held   = None
    hold_used = False

    bag = []

    def _next_piece():
        nonlocal bag
        if not bag:
            bag = list(range(len(PIECES)))
            random.shuffle(bag)
        return bag.pop()

    # Seed the next queue with two pieces
    next_type = _next_piece()

    def _spawn():
        t = next_type
        return t, 0, 0, SPAWN_COL

    piece_type, piece_rot, piece_row, piece_col = _spawn()
    next_type = _next_piece()

    # ── helpers ─────────────────────────────────────────────────────────────

    def _cells(ptype, rot, pr, pc):
        return [(pr + dr, pc + dc) for dr, dc in PIECES[ptype]['rotations'][rot]]

    def _valid(ptype, rot, pr, pc):
        for r, c in _cells(ptype, rot, pr, pc):
            if c < 0 or c >= BW or r >= BH:
                return False
            if r >= 0 and board[r][c] is not None:
                return False
        return True

    def _ghost_row(ptype, rot, pr, pc):
        gr = pr
        while _valid(ptype, rot, gr + 1, pc):
            gr += 1
        return gr

    def _lock(ptype, rot, pr, pc):
        color = PIECES[ptype]['color']
        for r, c in _cells(ptype, rot, pr, pc):
            if 0 <= r < BH:
                board[r][c] = color

    def _clear_lines():
        nonlocal board, score, lines, level, high
        full = [r for r in range(BH) if all(board[r][c] is not None for c in range(BW))]
        if not full:
            return 0
        for r in full:
            del board[r]
            board.insert(0, [None] * BW)
        n = len(full)
        lines  += n
        gained  = LINE_SCORES[n] * level
        score  += gained
        high    = max(high, score)
        level   = lines // 10 + 1
        return n

    # ── drawing ─────────────────────────────────────────────────────────────

    def _draw_board():
        out = []
        out.append(_at(BX, BY) + '╔' + '═' * (BW * CELL) + '╗')
        for r in range(BH):
            out.append(_at(BX, BY + 1 + r) + '║')
            for c in range(BW):
                cell = board[r][c]
                if cell:
                    out.append(_col(cell) + '▓▓' + term.normal)
                else:
                    out.append(term.dim + '··' + term.normal)
            out.append('║')
        out.append(_at(BX, BY + 1 + BH) + '╚' + '═' * (BW * CELL) + '╝')
        print(''.join(out), end='', flush=True)

    def _draw_cells(ptype, rot, pr, pc, ghost=False):
        color = PIECES[ptype]['color']
        out = []
        for r, c in _cells(ptype, rot, pr, pc):
            if 0 <= r < BH and 0 <= c < BW:
                x = BX + 1 + c * CELL
                y = BY + 1 + r
                if ghost:
                    out.append(_at(x, y) + term.dim + '░░' + term.normal)
                else:
                    out.append(_at(x, y) + _col(color) + '▓▓' + term.normal)
        if out:
            print(''.join(out), end='', flush=True)

    def _draw_mini(ptype, panel_y, label):
        """Draw a 4×2 piece preview in the right panel."""
        out = [_at(PX, panel_y) + term.bold + label + term.normal]
        # Clear a 4-wide, 4-tall area
        for dy in range(4):
            out.append(_at(PX, panel_y + 1 + dy) + '        ')
        color = PIECES[ptype]['color']
        for dr, dc in PIECES[ptype]['rotations'][0]:
            out.append(_at(PX + dc * 2, panel_y + 1 + dr) + _col(color) + '▓▓' + term.normal)
        print(''.join(out), end='', flush=True)

    def _draw_panel():
        out = []
        def _label(txt, y):
            out.append(_at(PX, y) + term.bold + txt + term.normal)
        def _value(txt, y):
            out.append(_at(PX, y) + txt.ljust(12))

        _label('SCORE',  BY + 1)
        _value(str(score), BY + 2)
        _label('LEVEL',  BY + 4)
        _value(str(level), BY + 5)
        _label('LINES',  BY + 7)
        _value(str(lines), BY + 8)

        print(''.join(out), end='', flush=True)
        _draw_mini(next_type, BY + 10, 'NEXT')
        if held is not None:
            _draw_mini(held, BY + 16, 'HOLD')
        else:
            out2 = [_at(PX, BY + 16) + term.bold + 'HOLD' + term.normal]
            for dy in range(4):
                out2.append(_at(PX, BY + 17 + dy) + '        ')
            print(''.join(out2), end='', flush=True)

        hint = 'Q:quit'
        print(_at(PX, BY + BH - 1) + term.dim + hint + term.normal, end='', flush=True)

    def _full_redraw():
        title = 'T E T R I S'
        out = [_at((W - len(title)) // 2, 0) + term.bold + title + term.normal]
        print(''.join(out), end='', flush=True)
        _draw_board()
        _draw_panel()
        gr = _ghost_row(piece_type, piece_rot, piece_row, piece_col)
        if gr != piece_row:
            _draw_cells(piece_type, piece_rot, gr, piece_col, ghost=True)
        _draw_cells(piece_type, piece_rot, piece_row, piece_col)

    # ── main loop ────────────────────────────────────────────────────────────
    print(term.home + term.clear + term.hide_cursor, end='', flush=True)
    _full_redraw()
    last_fall = time.time()
    game_over = False

    while not game_over:
        now = time.time()
        interval = fall_speed(level)
        elapsed  = now - last_fall
        timeout  = max(0.0, interval - elapsed)

        with term.cbreak():
            key = term.inkey(timeout=timeout)

        moved = False

        if key:
            k = key.name if key.is_sequence else str(key)

            if k in ('q', 'Q', 'KEY_ESCAPE'):
                break

            elif k in (left_key, 'KEY_LEFT'):
                if _valid(piece_type, piece_rot, piece_row, piece_col - 1):
                    piece_col -= 1
                    moved = True

            elif k in (right_key, 'KEY_RIGHT'):
                if _valid(piece_type, piece_rot, piece_row, piece_col + 1):
                    piece_col += 1
                    moved = True

            elif k in (up_key, 'KEY_UP', c_key):
                new_rot = (piece_rot + 1) % 4
                # Try plain rotation, then wall-kick offsets
                kicked = False
                for dc in (0, -1, 1, -2, 2):
                    if _valid(piece_type, new_rot, piece_row, piece_col + dc):
                        piece_rot = new_rot
                        piece_col += dc
                        moved = True
                        kicked = True
                        break

            elif k in (down_key, 'KEY_DOWN'):
                if _valid(piece_type, piece_rot, piece_row + 1, piece_col):
                    piece_row += 1
                    score += 1
                    high = max(high, score)
                    last_fall = time.time()
                    moved = True

            elif k in (a_key,):
                # Hard drop
                gr = _ghost_row(piece_type, piece_rot, piece_row, piece_col)
                score += 2 * (gr - piece_row)
                high = max(high, score)
                piece_row = gr
                _lock(piece_type, piece_rot, piece_row, piece_col)
                _clear_lines()
                piece_type, piece_rot, piece_row, piece_col = _spawn()
                next_type = _next_piece()
                hold_used = False
                last_fall = time.time()
                if not _valid(piece_type, piece_rot, piece_row, piece_col):
                    game_over = True
                moved = True

            elif k in (b_key,):
                # Hold
                if not hold_used:
                    if held is None:
                        held = piece_type
                        piece_type, piece_rot, piece_row, piece_col = _spawn()
                        next_type = _next_piece()
                    else:
                        piece_type, held = held, piece_type
                        piece_rot, piece_row, piece_col = 0, 0, SPAWN_COL
                    hold_used = True
                    if not _valid(piece_type, piece_rot, piece_row, piece_col):
                        game_over = True
                    moved = True

        # Gravity
        if time.time() - last_fall >= interval:
            if _valid(piece_type, piece_rot, piece_row + 1, piece_col):
                piece_row += 1
            else:
                _lock(piece_type, piece_rot, piece_row, piece_col)
                _clear_lines()
                piece_type, piece_rot, piece_row, piece_col = _spawn()
                next_type = _next_piece()
                hold_used = False
                if not _valid(piece_type, piece_rot, piece_row, piece_col):
                    game_over = True
            last_fall = time.time()
            moved = True

        if moved and not game_over:
            _full_redraw()

    # ── game over screen ─────────────────────────────────────────────────────
    Path('result.json').write_text(json.dumps({'score': high}))

    print(term.home + term.clear + term.normal_cursor, end='', flush=True)
    msgs = [
        'G A M E  O V E R',
        '',
        f'Score : {score}',
        f'Lines : {lines}',
        f'Level : {level}',
    ]
    sy = (H - len(msgs)) // 2
    for i, m in enumerate(msgs):
        style = term.bold if i == 0 else ''
        print(_at((W - len(m)) // 2, sy + i) + style + m + term.normal, end='', flush=True)
    time.sleep(3)


if __name__ == '__main__':
    main()
