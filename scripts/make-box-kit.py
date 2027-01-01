"""Make the paper box kit: one page to print for each friend, as SVG and PDF.

  python3 scripts/make-box-kit.py          (needs Google Chrome for the PDFs)

Eight friends fold into a box without a lid. Each box is numbered like Mike the die: the face is
where 5 would be, and opposite sides add up to 7. A box has five sides, so one number is missing.
The pages fit both A4 and US Letter. Everything is measured in millimetres.
"""
import base64
import itertools
import json
import os
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "box-kit")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SQUARE, TAB, SLANT = 46, 11, 7       # one side of the box, and how big the glue tabs are
SMALL = 26                           # the squares of the four who can't be a box
WIDTH, HEIGHT = 190, 256             # the drawing; it fits on A4 and on Letter
PAPERS = {"a4": (210, 297), "letter": (215.9, 279.4)}
INK, RED, CUT = "#22356f", "#d94452", "#3a3a48"
FONT = "'Hiragino Maru Gothic ProN','Zen Maru Gothic','BIZ UDPGothic',Meiryo,sans-serif"
ORDER = "XTLWZNFY"                   # the easiest first
CANNOT = "IPUV"

FRIENDS = {c["shape"]: c for c in json.load(open(os.path.join(ROOT, "data", "characters.json"), encoding="utf-8"))}
FACES = json.load(open(os.path.join(OUT, "faces.json")))


# ------------------------------------------------------------------ FOLDING
def minus(v):
    return tuple(-a for a in v)


def fold(cells, face):
    """Where each square goes on the box: (outwards, right, up), with the picture on the outside."""
    place, queue = {face: ((0, -1, 0), (1, 0, 0), (0, 0, 1))}, [face]
    for cell in queue:
        out, right, up = place[cell]
        for (dc, dr), turned in {(1, 0): (right, minus(out), up), (-1, 0): (minus(right), out, up),
                                 (0, -1): (up, right, minus(out)), (0, 1): (minus(up), right, out)}.items():
            n = (cell[0] + dc, cell[1] + dr)
            if n in cells and n not in place:
                place[n] = turned
                queue.append(n)
    return place


# Mike, seen from the front: 5 is his face, 1 on top, 3 on the left
MIKE = {(0, -1, 0): 5, (0, 1, 0): 2, (0, 0, 1): 1, (0, 0, -1): 6, (-1, 0, 0): 3, (1, 0, 0): 4}
SIDES = {(1, 0): lambda r, u: r, (-1, 0): lambda r, u: minus(r), (0, -1): lambda r, u: u, (0, 1): lambda r, u: minus(u)}


def seams(cells, place):
    """Pairs of edges that meet when the box is folded: these need glue."""
    meet = {}
    for cell in cells:
        out, right, up = place[cell]
        for (dc, dr), direction in SIDES.items():
            if (cell[0] + dc, cell[1] + dr) not in cells:
                edge = tuple(a + b for a, b in zip(out, direction(right, up)))
                meet.setdefault(edge, []).append((cell, (dc, dr)))
    return [pair for pair in meet.values() if len(pair) == 2]


def tab_shape(cell, side):
    """A glue tab on one edge of a square, as four corners (the first and last are on the fold)."""
    (c, r), (dc, dr) = cell, side
    mx, my = (c + 0.5 + dc / 2) * SQUARE, (r + 0.5 + dr / 2) * SQUARE
    ax, ay, half = -dr, dc, SQUARE / 2  # along the edge
    return [(mx - ax * half, my - ay * half),
            (mx - ax * (half - SLANT) + dc * TAB, my - ay * (half - SLANT) + dr * TAB),
            (mx + ax * (half - SLANT) + dc * TAB, my + ay * (half - SLANT) + dr * TAB),
            (mx + ax * half, my + ay * half)]


def overlap(a, b):
    """Do two convex shapes share any paper? Touching is fine."""
    for shape in (a, b):
        for (x1, y1), (x2, y2) in zip(shape, shape[1:] + shape[:1]):
            nx, ny = y2 - y1, x1 - x2
            pa, pb = [[nx * x + ny * y for x, y in s] for s in (a, b)]
            if max(pa) <= min(pb) + 1e-6 or max(pb) <= min(pa) + 1e-6:
                return False
    return True


def tabs_for(cells, place):
    """One tab for each seam, never on top of another tab or a square, on as little paper as possible."""
    squares = [[(x * SQUARE, y * SQUARE) for x, y in ((c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1))] for c, r in cells]
    best = None
    for choice in itertools.product(*seams(cells, place)):
        shapes = [tab_shape(*edge) for edge in choice]
        if any(overlap(a, b) for a, b in itertools.combinations(shapes, 2)):
            continue
        if any(overlap(a, b) for a in shapes for b in squares):
            continue
        xs, ys = [[p[i] for s in shapes + squares for p in s] for i in (0, 1)]
        most = max(sum(cell == c for cell, _ in choice) for c in cells)  # not all on the same square
        score = (max(ys) - min(ys), max(xs) - min(xs), most)
        if best is None or score < best[0]:
            best = score, list(choice), (min(xs), min(ys), max(xs), max(ys))
    return best[1], best[2]


# ------------------------------------------------------------------ DRAWING
def words(x, y, text, size, colour=INK, anchor="middle", weight=700, extra=""):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{colour}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {extra}>{text}</text>')


DOTS = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],  # only for the four who can't: the face is a 5 too
        6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}


def dots(number, size, colouring):
    drawing = ""
    for x, y in DOTS[number]:
        radius = size * (0.13 if number == 1 else 0.078)
        colour = RED if number == 1 else INK
        style = f'fill="#fff" stroke="{CUT}" stroke-width=".4"' if colouring else f'fill="{colour}"'
        drawing += f'<circle cx="{x * size * .24:.2f}" cy="{y * size * .24:.2f}" r="{radius:.2f}" {style}/>'
    return drawing


def face(letter, size, colouring):
    pencil = any(a["id"] == "pencil" for a in FRIENDS[letter]["design"]["accessories"])
    drawing = ""
    for part in FACES[letter]:
        points = [p for loop in part["loops"] for p in loop]
        if pencil and min(x for x, _ in points) > 0.14 and max(y for _, y in points) < -0.1 and part["colour"] != "#FFFFFF":
            continue  # the pencil behind the ear would cover an eye
        path = "".join("M" + " ".join(f"{x * size:.2f},{y * size:.2f}" for x, y in loop) + "Z" for loop in part["loops"])
        dark = part["colour"].upper() == "#22222B"
        style = f'fill="{part["colour"]}"' if dark or not colouring else f'fill="#fff" stroke="{CUT}" stroke-width=".35"'
        drawing += f'<path d="{path}" fill-rule="evenodd" {style}/>'
    return drawing


def net(letter, size, place, colouring):
    """The five squares with their dots, the lines to cut and the lines to fold."""
    cells = [tuple(c) for c in FRIENDS[letter]["design"]["cells"]]
    fill = "#fff" if colouring else FRIENDS[letter]["color"]
    squares = lines = ""
    for c, r in cells:
        squares += f'<rect x="{c * size}" y="{r * size}" width="{size}" height="{size}" fill="{fill}"/>'
        number = MIKE[place[c, r][0]]
        inside = face(letter, size, colouring) if (c, r) == tuple(FRIENDS[letter]["design"]["face"]["cell"]) \
            else dots(number, size, colouring)
        squares += (f'<svg x="{c * size}" y="{r * size}" width="{size}" height="{size}" '
                    f'viewBox="{-size / 2} {-size / 2} {size} {size}">{inside}</svg>')
        for (dc, dr) in SIDES:
            if (c + dc, r + dr) in cells and (dc, dr) in ((1, 0), (0, 1)):
                x, y = (c + (dc == 1)) * size, (r + (dr == 1)) * size
                lines += fold_line(x, y, x + (dr == 1) * size, y + (dc == 1) * size)
    return squares, lines


def cut_line(points):
    return ('<polyline points="' + " ".join(f"{x:g},{y:g}" for x, y in points) +
            f'" fill="none" stroke="{CUT}" stroke-width=".6" stroke-linecap="round" stroke-linejoin="round"/>')


def fold_line(x1, y1, x2, y2):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{CUT}" stroke-width=".4" stroke-dasharray="2 1.6"/>'


def edges(cells, size, leave=()):
    drawing = ""
    for c, r in cells:
        for dc, dr in SIDES:
            if (c + dc, r + dr) in cells or ((c, r), (dc, dr)) in leave:
                continue
            x, y = (c + (dc == 1)) * size, (r + (dr == 1)) * size
            drawing += cut_line([(x, y), (x + abs(dr) * size, y + abs(dc) * size)])
    return drawing


def picture(name):
    with open(os.path.join(OUT, f"{name}.png"), "rb") as file:
        return "data:image/png;base64," + base64.b64encode(file.read()).decode()


def page(title, sub, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}mm" height="{HEIGHT}mm" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="{FONT}">'
            + words(2, 9, title, 8.5, anchor="start", weight=900) + words(2, 15.5, sub, 4.2, anchor="start")
            + words(188, 254.5, "Pento Lab · shonan-mlab.com/prom", 2.9, "#7b7f92", "end") + body + "</svg>")


def steps(y):
    """Cut, fold, glue."""
    drawing = (f'<image href="{picture("scissors")}" x="-3" y="{y - 11}" width="18" height="18"/>'
               f'<image href="{picture("glue")}" x="119" y="{y - 11}" width="18" height="18"/>')
    drawing += cut_line([(15, y - 5), (25, y - 5)]) + fold_line(65, y - 5, 75, y - 5)
    for x, ja, en in ((15, "① きる", "Cut"), (65, "② やまおりに する", "Fold, picture outside"),
                      (137, "③ のりしろを はる", "Glue the tabs inside")):
        drawing += words(x, y, ja, 4, anchor="start") + words(x, y + 4, en, 2.9, anchor="start", weight=500)
    return drawing


def box_page(letter, colouring):
    friend = FRIENDS[letter]
    cells = [tuple(c) for c in friend["design"]["cells"]]
    place = fold(cells, tuple(friend["design"]["face"]["cell"]))
    numbers = [MIKE[place[c][0]] for c in cells]
    missing = ({1, 2, 3, 4, 5, 6} - set(numbers)).pop()
    chosen, (x1, y1, x2, y2) = tabs_for(cells, place)
    squares, lines = net(letter, SQUARE, place, colouring)
    tabs = ""
    for cell, side in chosen:
        shape = tab_shape(cell, side)
        mx, my = [sum(p[i] for p in shape) / 4 for i in (0, 1)]
        turn = {(0, -1): 0, (0, 1): 180, (1, 0): 90, (-1, 0): -90}[side]
        tabs += f'<polygon points="{" ".join(f"{x:g},{y:g}" for x, y in shape)}" fill="#fff"/>'
        tabs += cut_line(shape) + fold_line(*shape[0], *shape[3])
        tabs += (f'<g transform="translate({mx:g} {my:g}) rotate({turn})">' + words(0, 0.3, "のりしろ", 3.6, "#7b7f92")
                 + words(0, 3.6, "glue", 2.6, "#7b7f92", weight=500) + "</g>")
    top, bottom = 19, 238
    dx, dy = WIDTH / 2 - (x1 + x2) / 2, top + (bottom - top) / 2 - (y1 + y2) / 2
    assert x2 - x1 <= WIDTH and y2 - y1 <= bottom - top, letter
    body = f'<g transform="translate({dx:g} {dy:g})">{squares}{tabs}{lines}{edges(cells, SQUARE, chosen)}</g>'
    # the puzzle, in the top right corner
    body += (words(188, 7, "はこに ない かずは、いくつ？", 4.6, anchor="end")
             + words(188, 11.6, "Which number is missing?", 3.3, anchor="end", weight=500)
             + words(188, 16.2, "ヒント：むかいあう めんを たすと 7（かおは 5）", 3, "#7b7f92", "end")
             + words(188, 19.8, "Hint: opposite sides add up to 7. The face is 5.", 2.7, "#7b7f92", "end", 500))
    body += steps(247) + words(95, 254.5, f"こたえ Answer: {missing}", 2.6, "#7b7f92", extra='transform="rotate(180 95 253.5)"')
    return page(f'{friend["name_ja"]}の はこ', f'{friend["name_en"]}’s box', body), dict(
        letter=letter, numbers=dict(zip(map(str, cells), numbers)), missing=missing, tabs=chosen)


def cannot_page(colouring):
    body = ""
    for letter, x, y in (("I", 8, 50), ("V", 44, 50), ("P", 132, 50), ("U", 68, 146)):
        friend = FRIENDS[letter]
        cells = [tuple(c) for c in friend["design"]["cells"]]
        place = fold(cells, tuple(friend["design"]["face"]["cell"]))
        squares, lines = net(letter, SMALL, place, colouring)
        wide = (max(c for c, _ in cells) + 1) * SMALL
        name_x = max(x + wide / 2, 20)
        body += (words(name_x, y - 7.5, friend["name_ja"], 3.8) + words(name_x, y - 3.2, friend["name_en"], 2.9, weight=500)
                 + f'<g transform="translate({x} {y})">{squares}{lines}{edges(cells, SMALL)}</g>')
    body += (words(95, 212, "きって、おって みよう。おなじ かずが ふたつ あるのは、どこ？", 4.8)
             + words(95, 218, "Cut them out and fold. Which number appears twice?", 3.6, weight=500)
             + words(95, 226, "おなじ かずの めんは、おなじ ところに かさなるよ。だから、はこに ならないんだ！", 3.6, "#7b7f92")
             + words(95, 231, "Squares with the same number land on the same side, so the box stays open.", 3, "#7b7f92", weight=500))
    return page("はこに なれない 4人", "The four who can’t be a box", body + steps(247).replace("③ のりしろを はる", "のりは いらないよ")
                .replace("Glue the tabs inside", "No glue this time"))


# ------------------------------------------------------------------ SAVE
def save_pdf(html, path):
    """Let Chrome print the page. It sometimes fails on a busy computer, so try three times."""
    for attempt in range(3):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            source, result = os.path.join(folder, "kit.html"), os.path.join(folder, "kit.pdf")
            with open(source, "w", encoding="utf-8") as file:
                file.write(html)
            run = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={folder}/chrome",
                                  "--no-pdf-header-footer", f"--print-to-pdf={result}", f"file://{source}"],
                                 capture_output=True, text=True, timeout=90)
            if run.returncode == 0 and os.path.isfile(result):
                shutil.copyfile(result, path)
                return
    raise SystemExit(f"Chrome could not make {path}:\n{run.stderr[-800:]}")


def save_kit(pages, kind, name, title):
    """Every page as an SVG, and all of them together as a PDF for each paper size."""
    for page_name, drawing in pages:
        with open(os.path.join(OUT, f"{page_name}.svg"), "w", encoding="utf-8") as file:
            file.write(drawing)
    for paper, (w, h) in PAPERS.items():
        html = (f'<!doctype html><meta charset="utf-8"><title>{title}</title><style>@page{{size:{w}mm {h}mm;margin:0}}'
                f'body{{margin:0}}div{{width:{w}mm;height:{h - .2:g}mm;display:grid;place-items:center;break-after:page;overflow:hidden}}'
                'div:last-child{break-after:auto}</style>' + "".join(f"<div>{d}</div>" for _, d in pages))
        save_pdf(html, os.path.join(OUT, f"{name}-{paper}{kind}.pdf"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for colouring in (False, True):
        kind = "-colouring" if colouring else ""
        pages = []
        for letter in ORDER:
            drawing, facts = box_page(letter, colouring)
            pages.append((f"box-{letter}{kind}", drawing))
            if not colouring:
                print(facts)
        pages.append((f"box-not{kind}", cannot_page(colouring)))
        save_kit(pages, kind, "pento-boxes", "Pento Lab paper boxes")
    print("Saved in", OUT)


if __name__ == "__main__":
    main()
