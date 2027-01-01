"""Make the pentomino puzzle kit: twelve pieces and a board to print, as SVG and PDF.

  python3 scripts/make-puzzle-kit.py       (needs Google Chrome for the PDFs)

Two pages of pieces, the 6 x 10 board, and a starter board that grows from 3 x 5 to 5 x 5.
The pieces are never packed into a rectangle, because that would give a solution away.
It draws with the same pencils as make-box-kit.py. Everything is measured in millimetres.
"""
import importlib.util
import os

spec = importlib.util.spec_from_file_location("kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "make-box-kit.py"))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)
FRIENDS, INK, CUT, GREY, words = kit.FRIENDS, kit.INK, kit.CUT, "#7b7f92", kit.words

SQUARE = 25        # one square of a piece
BOARD = 25.3       # one square of the board: a little bigger, because nobody cuts perfectly
# Where the pieces lie on their pages: letter, left, top. At least 5 mm apart.
PAGES = ([("T", 0, 21), ("X", 80, 21), ("I", 160, 21), ("W", 0, 101), ("V", 80, 101)],
         [("F", 0, 21), ("N", 80, 21), ("Y", 135, 21), ("Z", 0, 101), ("P", 80, 126), ("L", 135, 126), ("U", 0, 181)])
# Which friends fill the starter board (checked below). The first of each level adds one friend to the one before.
LEVELS = ((3, "#FFF3C9", ("VLP", "UVP", "TLY")), (4, "#FBD9E6", ("VLPT", "WLPY", "UFLY")), (5, "#D3E9F8", ("VLPTI", "WLPYI", "VLNPY")))


def cells_of(letter):
    return [tuple(c) for c in FRIENDS[letter]["design"]["cells"]]


# ------------------------------------------------------------------ CHECKING THE STARTER SETS
def turns(cells):
    """Every way to turn a piece around or over."""
    shapes = set()
    for flip in (1, -1):
        shape = [(c * flip, r) for c, r in cells]
        for _ in range(4):
            shape = [(-r, c) for c, r in shape]
            first = min(shape, key=lambda cell: cell[::-1])
            shapes.add(frozenset((c - first[0], r - first[1]) for c, r in shape))
    return shapes


def fits(free, letters):
    """Can these friends fill these squares?"""
    if not free:
        return True
    c0, r0 = min(free, key=lambda cell: cell[::-1])
    for letter in letters:
        for shape in turns(cells_of(letter)):
            there = {(c0 + c, r0 + r) for c, r in shape}
            if there <= free and fits(free - there, letters.replace(letter, "")):
                return True
    return False


# ------------------------------------------------------------------ DRAWING
def piece(letter, size, colouring, name=True, line=.6):
    """A friend lying flat: colour, face, name, and the line to cut."""
    friend, cells = FRIENDS[letter], cells_of(letter)
    fill, soft = ("#fff", "#c9cbd6") if colouring else (friend["color"], "#ffffff")
    drawing = "".join(f'<rect x="{c * size:g}" y="{r * size:g}" width="{size}" height="{size}" fill="{fill}"/>' for c, r in cells)
    for c, r in cells:  # where the squares meet
        if (c + 1, r) in cells:
            drawing += f'<path d="M{(c + 1) * size:g} {r * size:g}v{size}" stroke="{soft}" stroke-width="{line}" opacity=".75"/>'
        if (c, r + 1) in cells:
            drawing += f'<path d="M{c * size:g} {(r + 1) * size:g}h{size}" stroke="{soft}" stroke-width="{line}" opacity=".75"/>'
    fc, fr = friend["design"]["face"]["cell"]
    drawing += (f'<svg x="{fc * size:g}" y="{fr * size:g}" width="{size}" height="{size}" viewBox="{-size / 2} {-size / 2} {size} {size}">'
                f'{kit.face(letter, size, colouring)}</svg>')
    if name:
        c, r = next(c for c in ((fc, fr + 1), (fc + 1, fr), (fc - 1, fr), (fc, fr - 1)) if c in cells)
        drawing += words((c + .5) * size, (r + .5) * size, friend["name_ja"], 2.7) + words((c + .5) * size, (r + .5) * size + 3.6, friend["name_en"], 2.5, weight=500)
    return drawing + kit.edges(cells, size).replace('stroke-width=".6"', f'stroke-width="{line}"')


def small(letter, x, y, size, colouring=False):
    """A tiny friend without a face, for lists."""
    fill = "#fff" if colouring else FRIENDS[letter]["color"]
    return f'<g transform="translate({x:g} {y:g})">' + "".join(
        f'<rect x="{c * size:g}" y="{r * size:g}" width="{size}" height="{size}" fill="{fill}" stroke="{CUT}" stroke-width=".25"/>'
        for c, r in cells_of(letter)) + "</g>"


def grid(columns, rows, size, fills, x=0, y=0):
    drawing = "".join(f'<rect x="{x + c * size:g}" y="{y + r * size:g}" width="{size}" height="{size}" fill="{fills(c, r)}" '
                      f'stroke="#b9b3c6" stroke-width=".35"/>' for r in range(rows) for c in range(columns))
    return drawing + f'<rect x="{x}" y="{y}" width="{columns * size:g}" height="{rows * size:g}" fill="none" stroke="{CUT}" stroke-width=".8"/>'


def steps(y):
    """Glue onto cardboard, cut, play."""
    drawing = (f'<image href="{kit.picture("glue")}" x="-4" y="{y - 11}" width="18" height="18"/>'
               f'<image href="{kit.picture("scissors")}" x="75" y="{y - 11}" width="18" height="18"/>')
    for x, ja, en in ((13, "① かみごと あつがみに はる", "Glue the page onto a cereal box"),
                      (93, "② そとがわの せんを きる", "Cut around each friend"), (150, "③ あそぶ！", "Play!")):
        drawing += words(x, y, ja, 4, anchor="start") + words(x, y + 4, en, 2.9, anchor="start", weight=500)
    return drawing


def pieces_page(number, colouring):
    body = "".join(f'<g transform="translate({x + 1} {y})">{piece(letter, SQUARE, colouring)}</g>' for letter, x, y in PAGES[number])
    if number == 0:
        body += (words(0, 190, "うらがえしても つかえるよ。うらには なにを かく？", 5, anchor="start")
                 + words(0, 195.8, "You can turn the pieces over. What will you draw on the back?", 3.5, anchor="start", weight=500))
        for i, letter in enumerate("LUVFXZ"):
            x, y = (i % 2) * 95 + 1, 205 + i // 2 * 10
            name, back = FRIENDS[letter], FRIENDS[letter]["design"]["back"]
            body += (small(letter, x, y - 4.5, 1.9, colouring) + words(x + 9, y, f'{name["name_ja"]}：{back["name_ja"]}', 3.3, anchor="start")
                     + words(x + 9, y + 3.8, f'{name["name_en"]}: {back["name_en"]}', 2.7, GREY, "start", 500))
    return kit.page(f"ペントミノの なかまたち {'①②'[number]}", f"The twelve friends, page {number + 1} of 2", body + steps(247))


def board_page(colouring):
    left = kit.WIDTH - 6 * BOARD - .5
    light, dark = ("#fff", "#fff") if colouring else ("#FFFAF0", "#FFF3DC")
    body = grid(6, 10, BOARD, lambda c, r: dark if (c + r) % 2 else light, left, 1)
    body += ('<g transform="translate(9 253) rotate(-90)">' + words(0, 0, "ペントミノの ボード", 8.5, anchor="start", weight=900)
             + words(92, 0, "Pentomino board 6 × 10", 5, anchor="start") + "</g>")
    for i, letter in enumerate("IXTLYNFWZVUP"):  # everybody, to see who is still missing
        body += small(letter, 14 + i % 2 * 11, 4 + i // 2 * 17, 2.8, colouring)
    for i, (ja, en) in enumerate((("12人 みんな", "Can all twelve"), ("はいるかな？", "fit inside?"))):
        body += words(24, 116 + i * 5, ja, 3.7) + words(24, 128 + i * 4, en, 3, weight=500)
    for i, (ja, en) in enumerate((("こたえは", "There are"), ("2339とおり！", "2339 ways!"))):
        body += words(24, 146 + i * 5, ja, 3.7, kit.RED if i else INK) + words(24, 158 + i * 4, en, 3, weight=500)
    for i, (ja, en) in enumerate((("まわりに", "Glue strips"), ("あつがみを はると", "of cardboard"), ("おちないよ", "around the edge"))):
        body += words(24, 178 + i * 5, ja, 2.8, GREY) + words(24, 195 + i * 4, en, 2.7, GREY, weight=500)
    page = kit.page("", "", body)
    return page.replace("Pento Lab · shonan-mlab.com/prom", "")


def starter_page(colouring):
    top, body = 21, ""
    colour = {r: fill for rows, fill, _ in reversed(LEVELS) for r in range(rows)}
    body += grid(5, 5, BOARD, lambda c, r: "#fff" if colouring else colour[r], 1, top)
    wide = 5 * BOARD
    for level, (rows, fill, sets) in enumerate(LEVELS, 1):
        y = top + rows * BOARD
        assert all(fits({(c, r) for c in range(5) for r in range(rows)}, letters) for letters in sets), rows
        body += f'<path d="M1 {y:g}h{wide + 5:g}" stroke="{CUT}" stroke-width="{.8 if rows == 5 else 1.1}"/>'
        body += (words(wide + 8, y - 11, f"レベル {level}", 5.4, anchor="start", weight=900) + words(wide + 8, y - 5.5, f"ここまで： {rows}人で うめよう", 3.6, anchor="start")
                 + words(wide + 8, y - 1.2, f"Level {level}: fill down to here with {rows}", 2.7, anchor="start", weight=500))
        x = (level - 1) * 63.5 + .5
        body += (f'<rect x="{x}" y="163" width="62" height="87" rx="4" fill="{"#fff" if colouring else fill}" stroke="{CUT}" stroke-width=".3"/>'
                 + words(x + 31, 170, f"レベル {level}", 4.6, weight=900))
        for i, letters in enumerate(sets):
            step = 58 / rows
            for j, letter in enumerate(letters):
                cells = cells_of(letter)
                w, h = [(max(c[k] for c in cells) + 1) * 3 for k in (0, 1)]
                body += small(letter, x + 2 + step * (j + .5) - w / 2, 183.5 + i * 24 - h / 2, 3, colouring)
            if i:
                body += f'<path d="M{x + 5} {171.5 + i * 24}h52" stroke="{CUT}" stroke-width=".25" stroke-dasharray="1 1.5"/>'
    body += (words(0, 155, "どの なかまを つかう？ 1れつ えらんでね", 4.6, anchor="start")
             + words(0, 160, "Which friends? Choose one row. You can turn them around and over.", 3.3, anchor="start", weight=500))
    body += words(0, 254.5, "さいしょの れつは、1人ずつ ふえていくよ。 The first row gains one friend at each level.", 2.7, GREY, "start", 500)
    return kit.page("はじめての ボード", "Starter board: 3 × 5, 4 × 5, then 5 × 5", body)


def covers():
    """Two small pictures for the web page."""
    back = '<rect width="320" height="200" fill="{}"/>'
    lines = "".join(f'<path d="M{i * 20} 0v200" stroke="#fff" stroke-width="1.2" opacity=".6"/>' for i in range(17))
    lines += "".join(f'<path d="M0 {i * 20}h320" stroke="#fff" stroke-width="1.2" opacity=".6"/>' for i in range(11))
    start = '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="200" viewBox="0 0 320 200">'

    def scatter(items, draw):
        drawing = ""
        for letter, x, y, turn in items:
            w, h = [max(c[k] for c in cells_of(letter)) + 1 for k in (0, 1)]
            drawing += f'<g transform="translate({x} {y}) rotate({turn})">{draw(letter, w, h)}</g>'
        return drawing

    def flat(letter, w, h):
        return f'<g transform="translate({-w * 7.5} {-h * 7.5})">{piece(letter, 15, False, name=False, line=.7)}</g>'

    puzzle = scatter([("X", 32, 50, -8), ("N", 82, 55, 7), ("T", 133, 46, -6), ("I", 173, 54, 5), ("F", 209, 48, 8), ("L", 259, 54, -7), ("Y", 296, 55, 6),
                      ("V", 34, 146, 6), ("P", 88, 148, -8), ("Z", 142, 146, 7), ("W", 205, 145, -6), ("U", 272, 150, 6)], flat)

    def net(letter, w, h):
        cells = cells_of(letter)
        place = kit.fold(cells, tuple(FRIENDS[letter]["design"]["face"]["cell"]))
        squares, folds = kit.net(letter, 30, place, False)
        return f'<g transform="translate({-w * 15} {-h * 15})">{squares}{folds}{kit.edges(cells, 30)}</g>'

    boxes = scatter([("X", 62, 100, -8), ("Z", 168, 100, 7), ("T", 264, 104, -7)], net)
    return [("cover-puzzle", start + back.format("#FFE9B8") + lines + puzzle + "</svg>"), ("cover-boxes", start + back.format("#BFE3F5") + boxes + "</svg>")]


def main():
    for page in PAGES:  # nothing may touch
        taken = {}
        for letter, x, y in page:
            for c, r in cells_of(letter):
                box = (x + c * SQUARE, y + r * SQUARE)
                assert 0 <= box[0] <= kit.WIDTH - SQUARE and box[1] + SQUARE <= 232, letter
                for (ox, oy), other in taken.items():
                    assert other == letter or abs(ox - box[0]) >= SQUARE + 5 or abs(oy - box[1]) >= SQUARE + 5, (letter, other)
                taken[box] = letter
    assert sorted(letter for page in PAGES for letter, _, _ in page) == sorted(FRIENDS)
    for name, drawing in covers():
        with open(os.path.join(kit.OUT, f"{name}.svg"), "w", encoding="utf-8") as file:
            file.write(drawing)
    for colouring in (False, True):
        kind = "-colouring" if colouring else ""
        pages = [(f"puzzle-pieces-1{kind}", pieces_page(0, colouring)), (f"puzzle-pieces-2{kind}", pieces_page(1, colouring)),
                 (f"puzzle-board{kind}", board_page(colouring)), (f"puzzle-starter{kind}", starter_page(colouring))]
        kit.save_kit(pages, kind, "pento-puzzle", "Pento Lab pentomino puzzle")
    print("Saved in", kit.OUT)


if __name__ == "__main__":
    main()
