"""Column widths for the course report tables: short columns never wrap, long ones share the rest."""

import random
import re

from PIL import ImageFont

PT_TO_CM = 2.54 / 72
PAD_CM = 0.5  # cell margins (100 dxa each side) plus a little air
_fonts = {}


def _words(line):
    """Word breaks at spaces, after hyphens only in long tokens (node paths), never inside an ID like TC-HD-01,
    and at zero-width spaces put after the underscores of long identifiers."""
    out = []
    for token in line.split():
        if "\u200b" in token:  # a long identifier marked with break points after its underscores
            out += re.findall(r"[^\u200b]+\u200b?", token)
        else:
            out += re.findall(r"[^-]+-?", token) if len(token) > 12 else [token]
    return out


def _font(bold, size):
    key = (bold, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf", size)
    return _fonts[key]


def _lines(text, width_cm, font):
    """Lines Word needs for text in a cell of width_cm: greedy wrap at spaces and after hyphens."""
    room = max((width_cm - PAD_CM) / PT_TO_CM, 1.0)
    total = 0
    for para in str(text).split("\n"):
        count, used = 1, 0.0
        for word in _words(para):
            size = font.getlength(word)
            if used and used + size > room:
                count, used = count + 1, 0.0
            while size > room:  # a word wider than the cell is cut, like Word does
                count, size = count + 1, size - room
            used += size + (0 if word.endswith(("-", "\u200b")) else font.getlength(" "))
        total += count
    return total


def _cost(rows, widths, size):
    """Table height, plus squared line counts so no cell turns into a thin tower of one-word lines."""
    height = towers = 0
    for i, row in enumerate(rows):
        font = _font(i == 0, size)
        counts = [_lines(text, w, font) for text, w in zip(row, widths)]
        height += max(counts)
        towers += sum(c * c for c in counts)
    return height * 3 + towers / len(widths)


def fit_widths(rows, total_cm, size=12):
    """rows: cell texts, header first. Returns widths in cm that sum to total_cm and keep the table shortest."""
    first, least = _start(rows, total_cm, size)
    if sum(least) > total_cm:  # some word must be cut anyway: shrink every floor alike
        least = [m * total_cm / sum(least) for m in least]
    spare = max(total_cm - sum(least), 0.0)
    rng = random.Random(7)  # fixed seed: the same document every build
    starts = [first, [m + spare / len(least) for m in least]]
    for _ in range(6):  # a few random starts: one climb alone sticks in a poor local minimum
        cut = sorted(rng.random() for _ in range(len(least) - 1))
        parts = [b - a for a, b in zip([0.0, *cut], [*cut, 1.0])]
        starts.append([m + spare * f for m, f in zip(least, parts)])
    result = None
    for widths in starts:
        best = _cost(rows, widths, size)
        for step in (1.0, 0.5, 0.25, 0.1, 0.05):  # hill-climb: move width to wherever it saves lines
            widths, best = _climb(rows, widths, least, best, step, size)
        if result is None or best < result[0]:
            result = (best, widths)
    return result[1]


def _climb(rows, widths, least, best, step, size):
    n = len(widths)
    for _ in range(500):
        move = None
        for a in range(n):
            for b in range(n):
                if a == b or widths[b] - step < least[b]:  # never cut a word
                    continue
                trial = widths[:]
                trial[a] += step
                trial[b] -= step
                cost = _cost(rows, trial, size)
                if cost < best:
                    best, move = cost, trial
        if move is None:
            break
        widths = move
    return widths, best


def _start(rows, total_cm, size=12, keep_short=True):
    """First guess by water-filling, and each column's narrowest width that cuts no word."""
    n = len(rows[0])
    least, want = [0.0] * n, [0.0] * n
    for i, row in enumerate(rows):
        font = _font(i == 0, size)
        for j, text in enumerate(row):
            for line in str(text).split("\n"):
                # a short cell ("Luật 2", "Hoàn thành") never wraps, unless that leaves too little room for words
                words = [line] if keep_short and len(line) <= 14 else _words(line)
                least[j] = max(least[j], max((font.getlength(w) for w in words), default=0) * PT_TO_CM + PAD_CM)
                want[j] = max(want[j], font.getlength(line) * PT_TO_CM + PAD_CM)
    if keep_short and sum(least) > total_cm:
        return _start(rows, total_cm, size, keep_short=False)
    if sum(want) <= total_cm:  # everything fits on one line: spread the spare width evenly
        spare = (total_cm - sum(want)) / n
        return [w + spare for w in want], least
    widths = least[:]
    open_cols = set(range(n))
    while open_cols:  # water-fill: columns that fit whole get their width, the rest share by need
        left = total_cm - sum(widths[j] for j in range(n) if j not in open_cols)
        need = {j: want[j] for j in open_cols}
        share = {j: max(least[j], left * need[j] / sum(need.values())) for j in open_cols}
        done = [j for j in open_cols if share[j] >= want[j]]
        if not done:
            scale = (left - sum(least[j] for j in open_cols)) / sum(want[j] - least[j] for j in open_cols)
            for j in open_cols:
                widths[j] = least[j] + (want[j] - least[j]) * scale
            break
        for j in done:
            widths[j] = want[j]
            open_cols.discard(j)
    scale = total_cm / sum(widths)
    return [w * scale for w in widths], [min(m, m * scale) for m in least]


if __name__ == "__main__":
    w = fit_widths([["STT", "Nội dung", "Kết quả"], ["1", "một câu dài " * 20, "409 already_has_home"]], 15.9)
    assert abs(sum(w) - 15.9) < 1e-6 and w[0] < 1.5 and w[1] > w[2], w
    print([round(x, 2) for x in w])
    assert _words("test_\u200ba_\u200bb x") == ["test_\u200b", "a_\u200b", "b", "x"]
