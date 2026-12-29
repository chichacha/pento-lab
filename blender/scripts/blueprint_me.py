"""
Pento Lab: architect's blueprints of the twelve homes, or of anything you select
(for Blender, written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Blueprint" tab.
2. Choose a home and draw it, draw the cover, or draw the whole set. Each drawing is its own Scene.
   Or select something in your own scene (a car, the lighthouse...) and use "Draw what I selected".
3. Change anything you like, then "Save this drawing". Saving never rebuilds.

What to grab in the Outliner:
  Front, Side, Rooms, From above, 3D    each view with its lines: G moves it, S scales it
                                        (upright paper has no From above)
  Words                                 real text. Press Tab to edit it
Handwritten letters: choose a .ttf under "Font file", then draw again. Free ones to try on Google Fonts:
Klee One (pencil), Zen Kurenaido (ballpoint), Yomogi (thin and cute), Yusei Magic (marker pen).
"Paper texture" and "Folds and creases" change every drawing straight away.
Tick "Draw itself" for an animation in which the lines appear one after another.

Language "日本語 + English" puts the Japanese first, with smaller English under it. "English size" sets how much smaller.

"Save home data" writes every home, room and thing in it as JSON and CSV, ready for a web page.
If you renamed a room on a drawing, the data uses your new name.

Room names, things and the little remarks are in the lists below: please make them your own!
"""
import csv
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# ------------------------------------------------------------------ EDIT ME
PAPER, GRID, FADED, LINE = "#1F55A0", "#3E74BE", "#6C97CC", "#F2F7FF"
SHAPES = {  # (column, row), row 0 is the top
    "F": [(1, 0), (2, 0), (0, 1), (1, 1), (1, 2)], "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)], "N": [(1, 0), (1, 1), (0, 2), (1, 2), (0, 3)],
    "P": [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], "T": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)],
    "U": [(0, 0), (2, 0), (0, 1), (1, 1), (2, 1)], "V": [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)],
    "W": [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)], "X": [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
    "Y": [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)], "Z": [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)],
}
# owner, remark, and the five rooms in the order of the squares above. "|" starts a new line
HOMES = {
    "EN": {
        "F": ("Little Fidget", "May look different tomorrow.", ["Wing|room", "Twirl|room", "Other|way", "Thinking|spot", "Hall"]),
        "I": ("Uncle Straight", "Five floors. No corners.", ["Lookout", "Bedroom", "Study", "Kitchen", "Hall"]),
        "L": ("Little Reach", "Stretches one square further.", ["Star|room", "Telescope", "Bedroom", "Hall", "Stretch|room"]),
        "N": ("Nudge", "Slightly out of line, on purpose.", ["Map|room", "Bedroom", "Block|room", "Kitchen", "Hall"]),
        "P": ("Little Squeeze", "Cosy, with one mystery room.", ["Bedroom", "Kitchen", "Living|room", "Cushions", "???"]),
        "T": ("Auntie Tidy", "Everything has its place.", ["Left|things", "Middle|things", "Right|things", "Sorting|room", "Hall"]),
        "U": ("Auntie Hug", "Room for exactly one more square.", ["Bedroom", "Guest|room", "Kitchen", "Hall", "Hug|room"]),
        "V": ("Auntie Corner", "One excellent corner.", ["Cape|closet", "Bedroom", "The|corner", "Hall", "Kitchen"]),
        "W": ("Auntie Step", "Best taken one step at a time.", ["Flower|room", "Bedroom", "Landing", "Hall", "Kitchen"]),
        "X": ("Uncle Center", "The same view from every arm.", ["Attic", "Tea|room", "The|middle", "Mirror|room", "Hall"]),
        "Y": ("Little Detour", "Comes with a scenic route.", ["Balloon|room", "Detour", "Bedroom", "Kitchen", "Hall"]),
        "Z": ("Auntie Link", "Joins this side to that one.", ["Bedroom", "Yarn|room", "Stairs", "Hall", "Kitchen"]),
    },
    "JA": {
        "F": ("くねくねちゃん", "あしたは、ちがう向きかも。", ["はねの|部屋", "くるくる|室", "あっち", "考え中", "玄関"]),
        "I": ("まっすぐおじさん", "5階建て。曲がり角なし。", ["展望室", "寝室", "書斎", "台所", "玄関"]),
        "L": ("のびのびちゃん", "あと1マス、のびています。", ["星の|部屋", "望遠鏡", "寝室", "玄関", "のびのび|室"]),
        "N": ("ずらしくん", "わざと、ちょっとずらしています。", ["地図の|部屋", "寝室", "積み木|室", "台所", "玄関"]),
        "P": ("ぎゅっとくん", "ぎゅっと4部屋、なぞの部屋ひとつ。", ["寝室", "台所", "居間", "クッ|ション", "？？？"]),
        "T": ("しきりやおばさん", "どの部屋も、きちんと定位置。", ["左の|もの", "まんなか|のもの", "右の|もの", "しきり|室", "玄関"]),
        "U": ("ぎゅーおばさん", "まんなかに、1マスぶんの空き。", ["寝室", "お客さま|室", "台所", "玄関", "ぎゅー|室"]),
        "V": ("かどっこおばさん", "とびきりの角、ひとつあり。", ["マント|置き場", "寝室", "いつもの|角", "玄関", "台所"]),
        "W": ("こつこつおばさん", "一段ずつ、どうぞ。", ["花の|部屋", "寝室", "おどり|場", "玄関", "台所"]),
        "X": ("まんなかおじさん", "どっちを向いても、同じながめ。", ["屋根裏", "お茶の|間", "まん|なか", "鏡の|部屋", "玄関"]),
        "Y": ("はみだしくん", "寄り道つき。", ["風船の|部屋", "寄り道", "寝室", "台所", "玄関"]),
        "Z": ("つなぎおばさん", "こっちとあっちを、つなぐ家。", ["寝室", "毛糸の|部屋", "階段", "玄関", "台所"]),
    },
}
# What is in each room, in the same order as the rooms: English=Japanese, with commas between things
THINGS = {
    "F": ["butterfly wings=ちょうの羽, mirror=鏡", "spinning top=こま, round rug=丸いラグ", "two-way signpost=道しるべ, upside-down chair=さかさまのいす",
          "beanbag=ビーズクッション, notebook=ノート", "eight coat hooks=8つのコート掛け, doormat=玄関マット"],
    "I": ["binoculars=双眼鏡, stool=スツール", "long pillow=長いまくら, straight bed=まっすぐなベッド", "ruler=定規, tall bookshelf=高い本棚",
          "long table=長いテーブル, kettle=やかん", "umbrella stand=かさ立て, long rug=長い敷物"],
    "L": ["paper stars=紙の星, star lamp=星のランプ", "telescope=望遠鏡, step stool=踏み台", "extra-long bed=長めのベッド, blanket=毛布",
          "ladder=はしご, rain boots=長ぐつ", "yoga mat=ヨガマット, high shelf=高い棚"],
    "N": ["town map=町の地図, pins=ピン", "bed=ベッド, bedside lamp=ベッドランプ", "wooden blocks=積み木, toy box=おもちゃ箱",
          "small table=小さなテーブル, teapot=ティーポット", "tilted picture=ちょっと傾いた絵, doormat=玄関マット"],
    "P": ["bunk bed=二段ベッド, shared blanket=みんなの毛布", "four mugs=4つのマグカップ, big pot=大きなおなべ", "small sofa=小さなソファ, board game=ボードゲーム",
          "pile of cushions=クッションの山, night light=ナイトライト", "mystery gift=なぞのプレゼント"],
    "T": ["left shoes=左のくつ, labelled boxes=ラベルつきの箱", "clock=時計, desk=机", "right shoes=右のくつ, folded towels=たたんだタオル",
          "sorting trays=仕分けトレイ, broom=ほうき", "rallying flag=旗, row of chairs=一列のいす"],
    "U": ["big quilt=大きなキルト, two pillows=2つのまくら", "spare bed=お客さま用ベッド, flowers=花", "big teapot=大きなティーポット, cookies=クッキー",
          "free hugs sign=フリーハグの看板, bench=ベンチ", "big armchair=大きなひじかけいす, soft blanket=ふわふわの毛布"],
    "V": ["red cape=赤いマント, hangers=ハンガー", "bed=ベッド, reading lamp=読書灯", "corner cushion=角のクッション, favourite book=お気に入りの本",
          "corner shelf=角の棚, doormat=玄関マット", "corner table=角のテーブル, kettle=やかん"],
    "W": ["bouquet=花束, watering can=じょうろ", "low bed=低いベッド, slippers=スリッパ", "three steps=3段の階段, window seat=窓辺のいす",
          "walking shoes=歩きやすいくつ, umbrella=かさ", "stool=スツール, recipe book=レシピ帳"],
    "X": ["photo album=アルバム, old trunk=古いトランク", "favourite mug=お気に入りのマグ, teapot=ティーポット", "round table=丸いテーブル, round rug=丸いラグ",
          "tall mirror=大きな鏡, stool=スツール", "compass=方位磁針, coat stand=コート掛け"],
    "Y": ["balloons=風船, ribbon=リボン", "comfy bench=ひと休みベンチ, question mark=はてなマーク", "bed=ベッド, postcards=絵はがき",
          "picnic basket=ピクニックかご, snacks=おやつ", "walking stick=つえ, scenic route map=寄り道マップ"],
    "Z": ["sleepy pillow=ねむたいまくら, night light=ナイトライト", "yarn=毛糸, knitting needles=編み針", "rope handrail=ロープの手すり, string of flags=つなぎ旗",
          "telephone=電話, doormat=玄関マット", "table for two=ふたり用テーブル, paper chain=紙の輪かざり"],
}
COVER = {  # title, line under it, small line at the bottom
    "EN": ("Pento Town", "Blueprints of twelve homes", "Drawn by Pento Lab"),
    "JA": ("ペントタウン", "12軒の家の図面集", "作図 Pento Lab"),
}
SAY = {
    "EN": dict(home="Home of {}", front="FRONT", back="BACK", side="SIDE", rooms="ROOMS", top="FROM ABOVE", solid="3D", squares="{} squares",
               owner="OWNER", size="DIMENSIONS", details="DETAILS", sheet="SHEET", units="{} wide × {} high|{} deep",
               wide="{} wide × {} high|{} squares deep", inside="{} rooms, {} floors|{} windows, 1 door", town="PENTO TOWN"),
    "JA": dict(home="{} の家", front="正面", back="うしろ", side="横", rooms="間取り", top="上から", solid="立体", squares="{}マス",
               owner="住んでいる人", size="大きさ", details="つくり", sheet="図面", units="幅{} × 高さ{}|奥行き{}",
               wide="幅{} × 高さ{}|奥行き{}マス", inside="{}部屋・{}階建て|窓{}・ドア1", town="ペントタウン"),
}
PICTURES = {"WIDE": ("4K wide 3840 x 2160", 3840, 2160), "TALL": ("Short, tall 1080 x 1920", 1080, 1920),
            "A4": ("Book page, A4 at 300 dpi", 3508, 2480), "A4_TALL": ("Book page, A4 upright", 2480, 3508),
            "A3": ("Poster, A3 at 300 dpi", 4961, 3508), "POST": ("Instagram post 1080 x 1440", 1080, 1440)}
SIZE, DEEP = 1.55, 2.4  # one square of a house, and how deep houses are: the same as in pento_town.py


def pick(table, language, *keys):
    """A text in the chosen language, or (Japanese, English) for bilingual sheets."""
    def one(lang):
        found = table[lang]
        for key in keys:
            found = found[key]
        return found
    return (one("JA"), one("EN")) if language == "BOTH" else one(language)


def fill(text, *values):
    """Puts numbers or letters into the {} gaps, in one language or both."""
    if isinstance(text, tuple):
        return tuple(fill(part, *values) for part in text)
    return text.format(*values).replace("1 squares", "1 square")


def one_line(text):
    return "  ".join(text) if isinstance(text, tuple) else text


# ------------------------------------------------------------------ THE HOUSE, WITH SHARP CORNERS
class Solid:
    """Points and faces of something to draw."""

    def __init__(self):
        self.points, self.faces = [], []

    def add(self, bm):
        start = len(self.points)
        bm.verts.index_update()
        self.points += [v.co.copy() for v in bm.verts]
        self.faces += [[start + v.index for v in f.verts] for f in bm.faces]
        bm.free()

    def box(self, size, centre, turn=0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bm.transform(Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(centre) @ Matrix.Diagonal((*size, 1)))
        self.add(bm)

    def ball(self, size, centre):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=size / 2)
        bm.transform(Matrix.Translation(centre))
        self.add(bm)


def house(letter):
    """The same walls, windows, door and roofs as the home in Pento Town."""
    cells = SHAPES[letter]
    solid, front = Solid(), -DEEP / 2
    wide, high = extent(cells)

    def window(x, z, face, turn=0):
        solid.box((0.92, 0.14, 0.92), (x, face - 0.03, z), turn)
        for i in (-1, 1):  # four panes
            for k in (-1, 1):
                solid.box((0.32, 0.08, 0.32), (x + i * 0.195, face - 0.09, z + k * 0.195), turn)
        solid.box((1.08, 0.24, 0.12), (x, face - 0.09, z - 0.48), turn)

    for c, r in cells:
        x, z = (c - (wide - 1) / 2) * SIZE, (high - r - 0.5) * SIZE
        solid.box((SIZE, DEEP, SIZE), (x, 0, z))
        if (c, r) == entrance(cells):
            solid.box((0.94, 0.14, 1.25), (x, front - 0.03, 0.675))
            solid.box((0.74, 0.12, 1.15), (x, front - 0.08, 0.625))
            solid.ball(0.12, (x + 0.24, front - 0.17, 0.58))
            solid.box((1.1, 0.5, 0.1), (x, front - 0.25, 0.05))
        else:
            window(x, z + 0.04, front)
        for side in (-1, 1):
            if (c + side, r) not in cells:
                window(0, z + 0.04, -(side * x + SIZE / 2) + 0.01, side * math.pi / 2)
    for r in range(high):  # one roof over each run of open squares
        run = []
        for c in range(wide + 1):
            if (c, r) in cells and (c, r - 1) not in cells:
                run.append(c)
            elif run:
                middle = ((run[0] + run[-1]) / 2 - (wide - 1) / 2) * SIZE
                solid.box((len(run) * SIZE + 0.34, DEEP + 0.4, 0.42), (middle, 0, (high - r) * SIZE + 0.12))
                run = []
    return solid


def extent(cells):
    return max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1


def entrance(cells):
    wide, high = extent(cells)
    return min((q for q in cells if q[1] == high - 1), key=lambda q: abs(q[0] - (wide - 1) / 2))


def facts(letter):
    """Everything there is to know about a home, counted from its squares. Used on the sheet and in the data."""
    cells = SHAPES[letter]
    wide, high = extent(cells)
    ids = {cell: f"{letter}{n}" for n, cell in enumerate(cells, 1)}
    rooms = []
    for n, (c, r) in enumerate(cells):
        names = {lang.lower(): room_name(letter, n, lang) for lang in HOMES}
        door = (c, r) == entrance(cells)
        doorways = [ids[q] for q in ((c - 1, r), (c + 1, r)) if q in ids]
        ladders = [ids[q] for q in ((c, r - 1), (c, r + 1)) if q in ids]
        things = [dict(zip(("en", "ja"), (w.strip() for w in thing.split("=")))) for thing in THINGS[letter][n].split(",")]
        rooms.append({"id": ids[c, r], "name": names, "column": c, "row": r, "floor": high - r, "entrance": door,
                      "windows": (not door) + 2 - len(doorways), "doorways_to": doorways, "ladders_to": ladders, "things": things})
    return {
        "id": letter, "sheet": list(SHAPES).index(letter) + 1,
        "owner": {k.lower(): HOMES[k][letter][0] for k in HOMES}, "remark": {k.lower(): HOMES[k][letter][1] for k in HOMES},
        "dimensions": {"width": wide, "height": high, "depth": round(DEEP / SIZE, 1), "outer_walls": sum(4 - len(q["doorways_to"] + q["ladders_to"]) for q in rooms)},
        "counts": {"rooms": len(rooms), "floors": high, "windows": sum(q["windows"] for q in rooms), "doors": 1,
                   "doorways": sum(len(q["doorways_to"]) for q in rooms) // 2, "ladders": sum(len(q["ladders_to"]) for q in rooms) // 2},
        "entrance": ids[entrance(cells)], "rooms": rooms,
    }


def room_name(letter, n, language):
    """The name in the list above, unless you retyped it on the drawing."""
    scene = bpy.data.scenes.get(f"Blueprint {letter}")
    for obj in scene.collection.all_objects if scene else ():
        if obj.get("room") == n and obj.get("language") == language and obj.type == "FONT" and obj.data.body != obj["was"]:
            return joined(obj.data.body, language)
    return joined(HOMES[language][letter][2][n], language)


def joined(name, language):
    return (" " if language == "EN" else "").join(name.replace("|", "\n").split("\n")).strip()


def save_data(folder):
    """pento_homes.json has everything. The two CSVs are the same facts as tables: one row per home, one row per room."""
    os.makedirs(folder, exist_ok=True)
    homes = [facts(k) for k in SHAPES]
    data = {"about": "Pento Town homes. Lengths are in squares. Column 0 is the left, row 0 is the top, floor 1 is the ground.", "homes": homes}
    with open(os.path.join(folder, "pento_homes.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    home_rows, room_rows = [], []
    for h in homes:
        home_rows.append({"home": h["id"], "sheet": h["sheet"], "owner_en": h["owner"]["en"], "owner_ja": h["owner"]["ja"],
                          "remark_en": h["remark"]["en"], "remark_ja": h["remark"]["ja"], **h["dimensions"], **h["counts"], "entrance": h["entrance"]})
        for q in h["rooms"]:
            room_rows.append({"home": h["id"], "room": q["id"], "name_en": q["name"]["en"], "name_ja": q["name"]["ja"], "column": q["column"],
                              "row": q["row"], "floor": q["floor"], "entrance": q["entrance"], "windows": q["windows"],
                              "doorways_to": "; ".join(q["doorways_to"]), "ladders_to": "; ".join(q["ladders_to"]),
                              "things_en": "; ".join(w["en"] for w in q["things"]), "things_ja": "; ".join(w.get("ja", "") for w in q["things"])})
    for name, rows in (("pento_homes.csv", home_rows), ("pento_rooms.csv", room_rows)):
        with open(os.path.join(folder, name), "w", encoding="utf-8-sig", newline="") as f:  # -sig so Excel shows Japanese
            table = csv.DictWriter(f, list(rows[0]))
            table.writeheader()
            table.writerows(rows)


def solid_from(objects, active):
    """Anything in your scene, straightened up as if its front faced you."""
    solid, graph = Solid(), bpy.context.evaluated_depsgraph_get()
    home = active.matrix_world.inverted()
    for obj in objects:
        if obj.type not in {"MESH", "CURVE", "FONT", "SURFACE"}:
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.transform(home @ obj.matrix_world)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        solid.add(bm)
        bpy.data.meshes.remove(mesh)
    if not solid.faces:
        raise ValueError("Select something with a surface first")
    low = min(p.z for p in solid.points)
    middle = [(min(p[i] for p in solid.points) + max(p[i] for p in solid.points)) / 2 for i in (0, 1)]
    solid.points = [p - Vector((*middle, low)) for p in solid.points]
    return solid


# ------------------------------------------------------------------ SEEING LIKE AN ARCHITECT
def looking(turn=0.0, tilt=0.0):
    """Which way to look, in degrees. Gives x to the right, y up and z towards you."""
    return Matrix.Rotation(math.radians(tilt - 90), 3, "X") @ Matrix.Rotation(math.radians(-turn), 3, "Z")


def visible_lines(solid, look, crease=35):
    """The edges a draughtsman would draw, with the hidden parts left out. Returns [((x, y), (x, y))]."""
    points = [look @ p for p in solid.points]
    tree = BVHTree.FromPolygons(points, solid.faces, epsilon=0)
    normals, edges = [], {}
    for n, face in enumerate(solid.faces):
        normal = Vector((0, 0, 0))
        for i in range(len(face)):  # works for faces with any number of corners
            normal += points[face[i - 1]].cross(points[face[i]])
        normals.append(normal.normalized() if normal.length else Vector((0, 0, 1)))
        for i in range(len(face)):
            edges.setdefault(tuple(sorted((face[i - 1], face[i]))), []).append(n)
    size = max(max(p[i] for p in points) - min(p[i] for p in points) for i in (0, 1))
    step, sharp, lines = size / 260, math.cos(math.radians(crease)), set()
    toward = Vector((0, 0, 1))
    for (a, b), faces in edges.items():
        front = [normals[f].z > 1e-4 for f in faces]
        if not any(front):
            continue
        if len(faces) == 2 and all(front) and normals[faces[0]].dot(normals[faces[1]]) > sharp:
            continue  # smooth, so nothing to draw
        a, b = points[a], points[b]
        flat = (b.xy - a.xy).length
        if flat < size / 900:
            continue
        count = max(2, int(flat / step))
        start = None
        for i in range(count + 1):
            seen = False
            if i < count:
                p = a.lerp(b, (i + 0.5) / count) + toward * 0.006
                seen = tree.ray_cast(p, toward)[0] is None
            if seen and start is None:
                start = i
            elif not seen and start is not None:
                ends = [a.lerp(b, k / count) for k in (start, i)]
                lines.add(tuple(sorted((round(e.x, 3), round(e.y, 3)) for e in ends)))
                start = None
    return sorted(lines)


def room_lines(cells):
    """The house cut open from the front: thick walls, doorways and ladders."""
    wide, high = extent(cells)
    wall, thick, thin = 0.07, [], []
    for c, r in cells:
        x, z = (c - wide / 2) * SIZE, (high - 1 - r) * SIZE
        sides = {(1, 0): ((x + SIZE, z), (x + SIZE, z + SIZE)), (-1, 0): ((x, z), (x, z + SIZE)),
                 (0, -1): ((x, z + SIZE), (x + SIZE, z + SIZE)), (0, 1): ((x, z), (x + SIZE, z))}
        for (dx, dy), (p, q) in sides.items():
            inner = (-dx * wall, dy * wall)
            i, j = [(e[0] + inner[0], e[1] + inner[1]) for e in (p, q)]
            if (c + dx, r + dy) not in cells:
                thick.append((p, q))
                thin.append((i, j))
            elif dx:  # a doorway to the next room: wall above, open below
                thin.append(((i[0], z + SIZE * 0.66), j))
                if dx > 0:
                    thin.append(((x + SIZE - wall, z + SIZE * 0.66), (x + SIZE + wall, z + SIZE * 0.66)))
            elif dy < 0:  # a hatch in the ceiling, with a ladder
                left, right = x + SIZE * 0.72, x + SIZE * 0.9
                thin += [((x, z + SIZE), (left - 0.05, z + SIZE)), ((right + 0.05, z + SIZE), (x + SIZE, z + SIZE))]
                thin += [((k, z + wall), (k, z + SIZE + 0.16)) for k in (left, right)]
                thin += [((left, z + 0.2 + n * 0.2), (right, z + 0.2 + n * 0.2)) for n in range(7)]
    return thick, thin


# ------------------------------------------------------------------ PAPER AND INK
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def glowing(name):
    """An empty material that shows its colour as it is, without any lights."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat, None, None, None
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    shine, end = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    links.new(shine.outputs[0], end.inputs[0])
    return mat, nodes, links, shine


def ink():
    """White pencil: a little uneven, as if pressed by hand."""
    mat, nodes, links, shine = glowing("Blueprint ink")
    if nodes:
        noise, mix = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMixRGB")
        noise.inputs["Scale"].default_value = 9
        links.new(nodes.new("ShaderNodeNewGeometry").outputs["Position"], noise.inputs["Vector"])
        links.new(noise.outputs[0], mix.inputs[0])
        mix.inputs[1].default_value, mix.inputs[2].default_value = rgba("#C4D8F2"), rgba("#FFFFFF")
        links.new(mix.outputs[0], shine.inputs["Color"])
        mat.diffuse_color = rgba(LINE)
    return mat


def paper():
    """Blue paper: a faint grid, faded patches, fibres, creases and two folds. All of it is made by nodes, no pictures."""
    mat, nodes, links, shine = glowing("Blueprint paper")
    if not nodes:
        return mat
    where = nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def put(value, socket):
        if isinstance(value, (int, float, tuple)):
            socket.default_value = value
        else:
            links.new(value, socket)

    def sums(kind, a, b=0.0):
        node = nodes.new("ShaderNodeMath")
        node.operation = kind
        for socket, value in zip(node.inputs, (a, b)):
            put(value, socket)
        return node.outputs[0]

    def noise(scale, detail=4, stretch=(1, 1, 1)):
        """Cloudy values around zero."""
        node, size = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeVectorMath")
        size.operation = "MULTIPLY"
        put(where, size.inputs[0])
        put(stretch, size.inputs[1])
        put(size.outputs[0], node.inputs["Vector"])
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, detail
        return sums("SUBTRACT", node.outputs[0], 0.5)

    def total(*values):
        found = values[0]
        for value in values[1:]:
            found = sums("ADD", found, value)
        return found

    def times(a, b):
        return sums("MULTIPLY", a, b)

    def near(value, width):
        """1 on a line, falling to 0 at this distance from it."""
        return sums("MAXIMUM", sums("SUBTRACT", 1, sums("DIVIDE", sums("ABSOLUTE", value), width)), 0)

    dials = {}
    for name in ("Texture", "Creases"):  # the two sliders in the panel turn these
        dials[name] = nodes.new("ShaderNodeValue")
        dials[name].name = dials[name].label = name
        dials[name].outputs[0].default_value = 1
    texture, creases = [dials[name].outputs[0] for name in ("Texture", "Creases")]
    split, sheet = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeSeparateXYZ")
    put(where, split.inputs[0])
    put(nodes.new("ShaderNodeTexCoord").outputs["Generated"], sheet.inputs[0])

    # the printed grid
    def grid(step, width):
        rows = [sums("LESS_THAN", sums("FRACT", sums("DIVIDE", sums("ADD", split.outputs[i], 100), step)), width / step) for i in (0, 2)]
        return sums("MAXIMUM", *rows)

    lines = sums("MAXIMUM", times(grid(0.25, 0.008), 0.35), times(grid(1.25, 0.012), 0.8))

    # the surface: fibres and tooth, crumples, and a fold across the middle each way
    fibres = total(times(noise(5, 5, (1, 1, 14)), 0.010), times(noise(5, 5, (14, 1, 1)), 0.010), times(noise(38, 6), 0.012))
    bent = nodes.new("ShaderNodeVectorMath")
    bent.operation = "ADD"
    shift = nodes.new("ShaderNodeCombineXYZ")
    for i in (0, 2):
        put(times(noise(0.8 + i * 0.1, 3), 1.6), shift.inputs[i])
    put(where, bent.inputs[0])
    put(shift.outputs[0], bent.inputs[1])
    cells = nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "DISTANCE_TO_EDGE"
    cells.inputs["Scale"].default_value = 0.33
    put(bent.outputs[0], cells.inputs["Vector"])
    crumple = times(near(cells.outputs["Distance"], 0.09), times(sums("MAXIMUM", total(noise(0.5, 2), 0.06), 0), 0.10))
    wander = times(noise(1.5, 4), 0.012)
    folds = [near(total(sheet.outputs[i], -0.5, wander), 0.007) for i in (0, 2)]
    fold = sums("MAXIMUM", *folds)
    height = total(times(fibres, texture), times(times(total(crumple, times(fold, 0.022), times(noise(0.45, 3), 0.09)), creases), 1))
    bump, light = nodes.new("ShaderNodeBump"), nodes.new("ShaderNodeVectorMath")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1, 1
    put(height, bump.inputs["Height"])
    light.operation = "DOT_PRODUCT"  # a pretend lamp, up on the left
    put(bump.outputs["Normal"], light.inputs[0])
    light.inputs[1].default_value = (-0.55, 0, 0.6)
    relief = times(light.outputs["Value"], 0.85)

    # colour: washed unevenly, faded towards the edges, worn along the folds
    edge = [sums("ABSOLUTE", sums("SUBTRACT", sheet.outputs[i], 0.5)) for i in (0, 2)]
    rim = times(sums("MAXIMUM", total(sums("MAXIMUM", *edge), times(noise(1.1, 5), 0.10), -0.36), 0), 1.7)
    wash = times(total(times(noise(0.3, 3), 0.55), times(noise(1.6, 6), 0.35), times(noise(70, 3), 0.16)), texture)
    faded = sums("MAXIMUM", total(times(rim, texture), times(times(noise(0.55, 5), 0.35), texture),
                                  times(times(fold, creases), total(0.16, noise(9, 4)))), 0)
    mix, fade, tone = nodes.new("ShaderNodeMixRGB"), nodes.new("ShaderNodeMixRGB"), nodes.new("ShaderNodeHueSaturation")
    put(lines, mix.inputs[0])
    mix.inputs[1].default_value, mix.inputs[2].default_value = rgba(PAPER), rgba(GRID)
    put(sums("MINIMUM", faded, 0.6), fade.inputs[0])
    put(mix.outputs[0], fade.inputs[1])
    fade.inputs[2].default_value = rgba(FADED)
    put(fade.outputs[0], tone.inputs["Color"])
    put(sums("MAXIMUM", total(1.0, wash, relief), 0.3), tone.inputs["Value"])
    put(tone.outputs[0], shine.inputs["Color"])
    mat.diffuse_color = rgba(PAPER)
    return mat


def turn_dials(self, context):
    """Moves the paper's sliders straight away, without redrawing anything."""
    mat = bpy.data.materials.get("Blueprint paper")
    for name, value in (("Texture", self.texture), ("Creases", self.creases)):
        node = mat and mat.node_tree.nodes.get(name)
        if node:
            node.outputs[0].default_value = value


# ------------------------------------------------------------------ THE SHEET
class Sheet:
    """One drawing. The paper lies in x (right) and z (up), 16 units along its longest side."""

    def __init__(self, scene, s):
        self.scene, self.s, self.clock = scene, s, 0.3
        _, w, h = PICTURES[s.shape]
        self.wide, self.high = 16 * w / max(w, h), 16 * h / max(w, h)
        self.chance = random.Random(11)

    def link(self, obj, parent, place=(0, 0, 0)):
        self.scene.collection.objects.link(obj)
        obj.parent, obj.location = parent, place
        return obj

    def view(self, name, x, z):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_size = 0.3
        return self.link(obj, None, (x, 0, z))

    def draw(self, name, lines, parent, weight=0.024, seconds=1.4):
        """Pencil lines, a little wobbly, that may run past the corners like an architect's."""
        hand, parts = self.s.hand, 10 if self.s.draw_itself else 1
        lines = sorted(lines, key=lambda q: min(q[0][1], q[1][1]))
        for part in range(parts):
            some = lines[len(lines) * part // parts:len(lines) * (part + 1) // parts]
            if not some:
                continue
            curve = bpy.data.curves.new(name, "CURVE")
            curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", weight / 2, 1
            for a, b in some:
                a, b = Vector(a), Vector(b)
                along = b - a
                length = along.length
                if length < 1e-4:
                    continue
                along /= length
                if length > 0.25:
                    past = 0.05 * hand * self.chance.random()
                    a, b = a - along * past, b + along * past
                across = Vector((-along.y, along.x))
                count = max(2, min(14, int(length / 0.35) + 2))
                bend, phase = 0.012 * hand * min(1, length), self.chance.uniform(0, 6.3)
                spline = curve.splines.new("POLY")
                spline.points.add(count - 1)
                for i, point in enumerate(spline.points):
                    t = i / (count - 1)
                    p = a.lerp(b, t) + across * bend * math.sin(phase + t * 5)
                    point.co = (p.x, 0, p.y, 1)
            curve.materials.append(ink())
            self.link(bpy.data.objects.new(name, curve), parent, (0, -0.1, 0))
            if self.s.draw_itself:
                start = self.clock + seconds * part / parts
                for when, amount in ((start, 0.0), (start + seconds / parts * 2.2, 1.0)):
                    curve.bevel_factor_end = amount
                    curve.keyframe_insert("bevel_factor_end", frame=self.frame(when))
        if self.s.draw_itself:
            self.clock += seconds * 0.85

    def frame(self, seconds):
        return 1 + round(seconds * self.scene.render.fps)

    def words(self, body, x, z, size, parent=None, align="CENTER", room=None, spacing=0.9):
        """Real text. A (Japanese, English) pair is stacked, with the English smaller. Returns the objects it made."""
        if isinstance(body, tuple):
            sizes = (size, size * self.s.english)
            tall = [(part.count("|") * spacing + 1.12) * k for part, k in zip(body, sizes)]
            top = z + sum(tall) / 2
            return (self.words(body[0], x, top - tall[0] / 2, sizes[0], parent, align, room, spacing)
                    + self.words(body[1], x, top - tall[0] - tall[1] / 2, sizes[1], parent, align, room, spacing))
        curve = bpy.data.curves.new("Words", "FONT")
        curve.body, curve.size, curve.align_x, curve.align_y = body.replace("|", "\n"), size, align, "CENTER"
        curve.space_line, curve.offset = spacing, size * 0.012 * self.s.bolder
        if self.s.font:
            curve.font = bpy.data.fonts.load(bpy.path.abspath(self.s.font), check_existing=True)
        curve.materials.append(ink())
        obj = self.link(bpy.data.objects.new("Words", curve), parent, (x, -0.1, z))
        obj.rotation_euler.x = math.pi / 2
        k = 1
        if room:
            layer = self.scene.view_layers[0]
            layer.update()
            xs = [c[0] for c in obj.evaluated_get(layer.depsgraph).bound_box]
            k = min(1, room / max(max(xs) - min(xs), 0.01))
            obj.scale = (k,) * 3
        if self.s.draw_itself:  # words pop up once their drawing is there
            for when, amount in ((0, 0.001), (self.clock, 0.001), (self.clock + 0.25, k)):
                obj.scale = (amount,) * 3
                obj.keyframe_insert("scale", frame=self.frame(when))
        return [obj]

    def rule(self, a, b, marks, body, parent, along_x):
        """A measuring line with a tick at every mark."""
        lines = [(a, b)]
        for m in marks:
            p = (m, a[1]) if along_x else (a[0], m)
            lines.append(((p[0] - 0.07, p[1] - 0.07), (p[0] + 0.07, p[1] + 0.07)))
        self.draw("Measure", lines, parent, 0.013, 0.3)
        middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        obj, = self.words(one_line(body), middle[0] - (0 if along_x else 0.22), middle[1] - (0.22 if along_x else 0), 0.2, parent)
        if not along_x:
            obj.rotation_euler = (math.pi / 2, -math.pi / 2, 0)


def box_of(lines):
    xs, ys = [p[0] for q in lines for p in q], [p[1] for q in lines for p in q]
    return min(xs), max(xs), min(ys), max(ys)


def spots(wide, high, both):
    """Where everything goes: name -> left, right, bottom, top. Upright sheets keep the titles at the top."""
    l, r, b, t = -wide / 2 + 0.45, wide / 2 - 0.45, -high / 2 + 0.45, high / 2 - 0.45
    if wide > high:
        base = b + (2.3 if both else 1.75)
        a, c, d = l + (r - l) * 0.29, l + (r - l) * 0.49, l + (r - l) * 0.75
        half = base + (t - base) * 0.42
        return dict(front=(l, a, base, t), side=(a, c, base, t), rooms=(c, d, base, t), top=(d, r, base, half),
                    solid=(d, r, half, t), title=(l, r, b, base - 0.2))
    top = t - 0.75 if wide / high < 0.6 else t  # Shorts put buttons at the very top
    line = top - (3.0 if both else 2.5)
    head = line - (1.75 if both else 1.15)
    middle = (b + head) / 2  # no room for "from above" here, so the others can be bigger
    a, c = l + (r - l) * 0.6, l + (r - l) * 0.53
    return dict(front=(l, a, middle, head), side=(a, r, middle, head), rooms=(l, c, b, middle), solid=(c, r, b, middle),
                title=(l, r, line, top), facts=(l, r, head + 0.1, line))


def start(name, source):
    """An empty sheet: its own scene with paper, a double frame and a camera."""
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj)
    scene["pento_blueprint"] = True
    s = scene.pento_blueprint
    if s != source:
        for item in source.bl_rna.properties.keys():
            if item not in ("rna_type", "name"):
                setattr(s, item, getattr(source, item))
    set_up(scene, s)
    sheet = Sheet(scene, s)
    mesh = bpy.data.meshes.new("Paper")
    w, h = sheet.wide / 2 + 0.5, sheet.high / 2 + 0.5
    mesh.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    mesh.materials.append(paper())
    turn_dials(s, None)
    sheet.link(bpy.data.objects.new("Paper", mesh), None, (0, 1, 0))
    frame = sheet.view("Frame", 0, 0)

    def rectangle(l, r, b, t):
        return [((l, b), (r, b)), ((r, b), (r, t)), ((r, t), (l, t)), ((l, t), (l, b))]

    w, h = sheet.wide / 2, sheet.high / 2
    sheet.draw("Frame", rectangle(-w + 0.22, w - 0.22, -h + 0.22, h - 0.22), frame, 0.045, 0.6)
    sheet.draw("Frame", rectangle(-w + 0.31, w - 0.31, -h + 0.31, h - 0.31), frame, 0.012, 0.3)
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale = "ORTHO", 16
    camera = sheet.link(bpy.data.objects.new("Camera", cam), None, (0, -20, 0))
    camera.rotation_euler.x = math.pi / 2
    scene.camera = camera
    return sheet, s


def finish(sheet):
    scene = sheet.scene
    scene.frame_start, scene.frame_end = 1, sheet.frame(sheet.clock + 2) if sheet.s.draw_itself else 1
    scene.frame_set(scene.frame_end)
    return scene


def build_cover(source):
    """The front of the book, or the first picture of a carousel: all twelve homes together."""
    sheet, s = start("Blueprint Cover", source)
    both = s.language == "BOTH"
    big, small, credit = [pick(COVER, s.language, i) for i in range(3)]
    tall = sheet.high > sheet.wide
    short = sheet.wide / sheet.high < 0.6
    l, r, b, t = -sheet.wide / 2 + 0.6, sheet.wide / 2 - 0.6, -sheet.high / 2 + 0.6, sheet.high / 2 - (1.3 if short else 0.55)
    title = sheet.view("Title", 0, 0)
    size = min(1.75, sheet.wide * 0.145) if tall else 1.15
    if both:
        size *= 0.78 if tall else 0.62
        sheet.words(big, 0, t - size * 1.02, size, title, room=r - l - 0.4)
        sheet.words(small, 0, t - size * 2.4, size * 0.34, title, room=r - l - 0.4)
        under = t - size * 2.85
    else:
        sheet.words(big, 0, t - size * 0.62, size, title, room=r - l - 0.4)
        sheet.words(small, 0, t - size * 1.45, size * 0.3, title, room=r - l - 0.4)
        under = t - size * 1.85
    sheet.draw("Title lines", [((l + 0.3, under), (r - 0.3, under))], title, 0.024, 0.3)
    bottom = b + (1.5 if short else 0.55) + (0.1 if both else 0)
    sheet.words(credit, 0, bottom - 0.3, 0.26, title)
    columns = 3 if tall else 6
    rows = 12 // columns
    w, h = (r - l) / columns, (under - bottom - 0.15) / rows
    drawings = {k: visible_lines(house(k), looking(30, 24)) for k in SHAPES}
    boxes = {k: box_of(q) for k, q in drawings.items()}
    fits = {k: min((w - 0.35) / (q[1] - q[0]), (h - (1.0 if both else 0.8)) / (q[3] - q[2])) for k, q in boxes.items()}
    for n, letter in enumerate(SHAPES):
        x0, x1, y0, _ = boxes[letter]
        k = min(fits[letter], 1.45 * min(fits.values()))  # low homes are drawn a little bigger, so they fill the page
        view = sheet.view(f"Home {letter}", l + w * (n % columns + 0.5), under - h * (n // columns + 1) + (0.75 if both else 0.55))
        sheet.draw("3D", [tuple(((p[0] - (x0 + x1) / 2) * k, (p[1] - y0) * k) for p in q) for q in drawings[letter]], view, 0.02, 0.6)
        sheet.words(pick(HOMES, s.language, letter, 0), 0, -0.36 if both else -0.27, 0.24, view, room=w - 0.2)
    return finish(sheet)


def build(name, solid, source, letter=None, label=""):
    """Draw one sheet. letter is set for the twelve homes. Returns the scene."""
    sheet, s = start(name, source)
    both = s.language == "BOTH"
    say = {key: pick(SAY, s.language, key) for key in SAY["EN"]}
    place = spots(sheet.wide, sheet.high, both)
    owner, remark = [pick(HOMES, s.language, letter, i) for i in (0, 1)] if letter else ("", "")

    # ---- the title block
    l, r, b, t = place["title"]
    title = sheet.view("Title", 0, 0)
    tall = sheet.high > sheet.wide
    sheet.draw("Title lines", [((l, b), (r, b))] if tall else [((l, t), (r, t))], title, 0.024, 0.3)
    heading = fill(say["home"], letter) if letter else label
    if letter:
        known = facts(letter)
        size, counts = known["dimensions"], known["counts"]
        table = [(say["size"], fill(say["wide"], size["width"], size["height"], size["depth"])),
                 (say["details"], fill(say["inside"], counts["rooms"], counts["floors"], counts["windows"])),
                 (say["sheet"], f"{known['sheet']} / 12|Pento Lab")]
    else:
        size = [max(p[i] for p in solid.points) - min(p[i] for p in solid.points) for i in (0, 2, 1)]
        table = [(say["size"], fill(say["units"], *[f"{v:.1f}" for v in size])), (say["sheet"], "1 / 1|Pento Lab")]
    if tall:
        sheet.words(one_line(say["town"]), 0, t - 0.2, 0.26, title)
        sheet.words(heading, 0, t - (1.02 if both else 0.88), 0.72 if both else 0.95, title, room=r - l - 0.6)
        if letter:
            sheet.words(one_line(owner), 0, t - (1.92 if both else 1.6), 0.34, title)
            sheet.words(remark, 0, t - (2.47 if both else 2.06), 0.28, title, room=r - l - 0.6)
        fl, fr, fb, ft = place["facts"]
        each = (fr - fl) / len(table)
        sheet.draw("Title lines", [((fl, fb), (fr, fb))] + [((fl + each * i, fb), (fl + each * i, ft)) for i in range(1, len(table))], title, 0.012, 0.3)
        for i, (small, big) in enumerate(table):
            x = fl + each * (i + 0.5)
            sheet.words(one_line(small), x, ft - 0.2, 0.17, title, room=each - 0.2)
            sheet.words(big, x, ft - (0.94 if both else 0.64), 0.25, title, room=each - 0.25, spacing=1.2)
    else:
        middle = (b + t) / 2
        sheet.words(heading, l + 0.1, middle + (0.38 if both else 0.2), 0.62 if both else 0.8, title, "LEFT", room=5.4)
        sheet.words(remark or say["town"], l + 0.14, middle - (0.6 if both else 0.47), 0.27, title, "LEFT", room=5.4)
        if letter:
            table.insert(0, (say["owner"], owner))
        each = 2.35
        left = r - each * len(table)
        for i, (small, big) in enumerate(table):
            x = left + i * each
            sheet.draw("Title lines", [((x, b), (x, t))], title, 0.012, 0.1)
            sheet.words(one_line(small), x + 0.14, middle + (0.8 if both else 0.42), 0.17, title, "LEFT", room=each - 0.26)
            sheet.words(big, x + 0.14, middle - 0.1, 0.27, title, "LEFT", room=each - 0.26, spacing=1.2)

    # ---- the views. Flat ones share one scale, as in a real drawing (upright sheets draw the rooms bigger)
    views = {"front": visible_lines(solid, looking()), "side": visible_lines(solid, looking(90)),
             "top": visible_lines(solid, looking(0, 90)), "solid": visible_lines(solid, looking(30, 24))}
    thick = []
    if letter:
        thick, views["rooms"] = room_lines(SHAPES[letter])
    else:  # no rooms to show, so the back goes there
        views["rooms"] = visible_lines(solid, looking(180))
    views = {key: lines for key, lines in views.items() if key in place}
    boxes = {key: box_of(lines + (thick if key == "rooms" else [])) for key, lines in views.items()}
    extra = 0.15 if both else 0  # two languages need a little more height
    room_x = {"front": 1.15, "side": 0.5, "rooms": 0.5, "top": 0.5, "solid": 0.4}

    def scale(key):
        x0, x1, y0, y1 = boxes[key]
        l, r, b, t = place[key]
        return min((r - l - room_x[key]) / (x1 - x0), (t - b - (1.45 if key in ("front", "side", "rooms") else 0.95) - extra) / (y1 - y0))

    alike = [key for key in ("front", "side", "top") + (() if tall else ("rooms",)) if key in place]
    shared = min(scale(key) for key in alike)
    names = {"front": "Front", "side": "Side", "rooms": "Rooms", "top": "From above", "solid": "3D"}
    for key in [key for key in ("front", "side", "top", "rooms", "solid") if key in place]:
        k = shared if key in alike else scale(key)
        x0, x1, y0, y1 = boxes[key]
        l, r, b, t = place[key]
        floor = b + (1.1 if key in ("front", "side", "rooms") else 0.65) + extra
        if key in ("top", "solid"):  # in the middle of their place
            floor += max(0, (t - 0.2 - floor - (y1 - y0) * k) / 2)
        view = sheet.view(names[key], (l + r) / 2 + (0.2 if key == "front" else 0), floor)
        ground = 0 if key in ("front", "side", "rooms") else y0

        def fit(lines):
            return [tuple(((p[0] - (x0 + x1) / 2) * k, (p[1] - ground) * k) for p in q) for q in lines]

        sheet.draw(names[key], fit(views[key]), view, 0.024 if key != "rooms" else 0.016, 1.5)
        if key == "rooms" and letter:
            sheet.draw("Walls", fit(thick), view, 0.06, 0.6)
            wide, high = extent(SHAPES[letter])
            for n, (c, row) in enumerate(SHAPES[letter]):
                name, z = pick(HOMES, s.language, letter, 2, n), (high - row - 0.5) * SIZE * k
                ladder = (c, row - 1) in SHAPES[letter]
                if wide == 1:  # one square wide: the names go beside the house, where they can be bigger
                    made = sheet.words(name, (SIZE / 2 + 0.25) * k, z, 0.42 * k, view, "LEFT")
                else:
                    x = (c - wide / 2 + (0.38 if ladder else 0.5)) * SIZE - (x0 + x1) / 2
                    made = sheet.words(name, x * k, z, (0.24 if both else 0.27) * k, view, room=SIZE * k * (0.54 if ladder else 0.8))
                for obj, language in zip(made, ("JA", "EN") if both else (s.language,)):
                    obj["room"], obj["language"], obj["was"] = n, language, obj.data.body  # so the data can use your new name
            c, _ = entrance(SHAPES[letter])  # this way in
            x = ((c - wide / 2 + 0.5) * SIZE - (x0 + x1) / 2) * k
            sheet.draw("Way in", [((x - 0.12, -0.32), (x, -0.12)), ((x, -0.12), (x + 0.12, -0.32)), ((x + 0.12, -0.32), (x - 0.12, -0.32))],
                       view, 0.02, 0.1)
        if key in ("front", "side"):  # the ground
            half = (x1 - x0) * k / 2 + 0.22
            sheet.draw("Ground", [((-half, 0), (half, 0))], view, 0.045, 0.2)
        if key == "front":
            if letter:
                wide, high = extent(SHAPES[letter])
                across, up = [(c - wide / 2) * SIZE * k for c in range(wide + 1)], [n * SIZE * k for n in range(high + 1)]
                say_w, say_h = fill(say["squares"], wide), fill(say["squares"], high)
            else:
                across, up = [(x0 - x1) / 2 * k, (x1 - x0) / 2 * k], [y0 * k, y1 * k]
                say_w, say_h = f"{x1 - x0:.1f}", f"{y1 - y0:.1f}"
            sheet.rule((across[0], -0.32), (across[-1], -0.32), across, say_w, view, True)
            left = (x0 - x1) / 2 * k - 0.3
            sheet.rule((left, up[0]), (left, up[-1]), up, say_h, view, False)
        label_text = say["back" if key == "rooms" and not letter else key]
        sheet.words(label_text, 0, b + 0.2 + extra * 0.4 - floor, 0.24, view)

    return finish(sheet)


def set_up(scene, s):
    r = scene.render
    _, r.resolution_x, r.resolution_y = PICTURES[s.shape]
    r.resolution_percentage, r.fps = 100, 30
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"


# ------------------------------------------------------------------ PANEL
LANGUAGE_NAMES = {"BOTH": "ja_en", "JA": "ja", "EN": "en"}  # added to file names
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


class PentoBlueprintSettings(bpy.types.PropertyGroup):
    letter: bpy.props.EnumProperty(name="Home of", items=[(k, f"{k}  {HOMES['EN'][k][0]}", "") for k in SHAPES], default="X")
    language: bpy.props.EnumProperty(name="Language", default="BOTH", items=[
        ("BOTH", "日本語 + English", "Japanese first, with smaller English under it", 2), ("JA", "日本語", "", 1), ("EN", "English", "", 0)])
    english: bpy.props.FloatProperty(name="English size", default=0.72, min=0.4, max=1, description="Compared with the Japanese")
    shape: bpy.props.EnumProperty(name="Paper", items=[(k, v[0], "") for k, v in PICTURES.items()])
    hand: bpy.props.FloatProperty(name="Drawn by hand", default=1, min=0, max=3, description="0 is perfectly straight")
    texture: bpy.props.FloatProperty(name="Paper texture", default=1, min=0, max=3, update=turn_dials, description="Fibres and faded patches. Changes all drawings at once")
    creases: bpy.props.FloatProperty(name="Folds and creases", default=0.6, min=0, max=3, update=turn_dials, description="Changes all drawings at once")
    font: bpy.props.StringProperty(name="Font file", subtype="FILE_PATH", description="A .ttf or .otf file", **RELATIVE)
    bolder: bpy.props.FloatProperty(name="Bolder letters", default=0, min=0, max=2, description="For fonts that are too thin. Draw again to see it")
    draw_itself: bpy.props.BoolProperty(name="Draw itself (animation)")
    label: bpy.props.StringProperty(name="Title", description="For drawings of a selected object. Empty uses its name")
    out: bpy.props.StringProperty(name="Folder", subtype="DIR_PATH", default="//blueprints/", **RELATIVE)


class PENTO_OT_blueprint_build(bpy.types.Operator):
    bl_idname = "pento_blueprint.build"
    bl_label = "Draw (replaces manual changes in the drawings it makes)"
    bl_options = {"REGISTER", "UNDO"}
    what: bpy.props.StringProperty(default="ONE")

    def invoke(self, context, event):
        s = context.scene.pento_blueprint
        names = [f"Blueprint {k}" for k in {"ALL": ["Cover", *SHAPES], "COVER": ["Cover"]}.get(self.what, [s.letter])]
        if self.what != "SELECTED" and any(n in bpy.data.scenes for n in names):
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        s = context.scene.pento_blueprint
        try:
            if self.what == "SELECTED":
                chosen = {o for top in context.selected_objects for o in [top, *top.children_recursive]}
                active = context.active_object
                if not chosen or active not in chosen:
                    raise ValueError("Click the thing you want to draw first")
                label = s.label or active.name.split(".")[0]
                scenes = [build(f"Blueprint of {label}"[:60], solid_from(chosen, active), s, label=label)]
            else:
                scenes = [build_cover(s)] if self.what in ("ALL", "COVER") else []
                if self.what != "COVER":
                    scenes += [build(f"Blueprint {k}", house(k), s, k) for k in (SHAPES if self.what == "ALL" else [s.letter])]
        except (OSError, ValueError, RuntimeError) as err:
            self.report({"ERROR"}, f"Blueprint: {err}")
            return {"CANCELLED"}
        if context.window:
            context.window.scene = scenes[0]
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.type = "RENDERED"
        return {"FINISHED"}


class PENTO_OT_blueprint_save(bpy.types.Operator):
    bl_idname = "pento_blueprint.save"
    bl_label = "Save drawings"
    bl_description = "Saves what you have now, without redrawing anything"
    what: bpy.props.StringProperty(default="ONE")

    def execute(self, context):
        s = context.scene.pento_blueprint
        if s.out.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a folder")
            return {"CANCELLED"}
        if self.what == "DATA":
            try:
                save_data(bpy.path.abspath(s.out))
            except (OSError, IndexError, KeyError) as err:
                self.report({"ERROR"}, f"Home data: {err}. Does every home still have five rooms and five lists of things?")
                return {"CANCELLED"}
            self.report({"INFO"}, f"Saved home data to {bpy.path.abspath(s.out)}")
            return {"FINISHED"}
        scenes = [c for c in bpy.data.scenes if c.get("pento_blueprint")]
        if self.what != "ALL":
            scenes = [c for c in scenes if c == context.scene]
        if not scenes:
            self.report({"ERROR"}, "Make a drawing first")
            return {"CANCELLED"}
        for scene in scenes:
            name = "".join(ch if ch.isalnum() else "_" for ch in scene.name)
            order = ["Blueprint_Cover"] + [f"Blueprint_{k}" for k in SHAPES]
            if name in order:  # numbered, so a carousel stays in order
                name = f"{order.index(name):02}_{name}"
            if self.what == "FRAMES":
                scene.render.filepath = os.path.join(s.out, name, "frame_")
                if bpy.app.background:
                    bpy.ops.render.render(animation=True, scene=scene.name)
                else:
                    bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
                return {"FINISHED"}
            if scene.pento_blueprint.draw_itself:
                scene.frame_set(scene.frame_end)  # the finished drawing
            scene.render.filepath = os.path.join(s.out, f"{name}_{scene.pento_blueprint.shape.lower()}_{LANGUAGE_NAMES[scene.pento_blueprint.language]}.png")
            bpy.ops.render.render(write_still=True, scene=scene.name)
        self.report({"INFO"}, f"Saved {len(scenes)} drawing(s) to {bpy.path.abspath(s.out)}")
        return {"FINISHED"}


class PENTO_PT_blueprint(bpy.types.Panel):
    bl_label = "Blueprints"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Blueprint"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_blueprint

        def button(job, what, text):
            layout.operator(f"pento_blueprint.{job}", text=text).what = what

        for name in ("language", "shape", "hand", "texture", "creases", "font", "bolder", "draw_itself"):
            layout.prop(s, name)
            if name == "language" and s.language == "BOTH":
                layout.prop(s, "english")
        layout.separator()
        layout.prop(s, "letter")
        button("build", "ONE", "Draw this home")
        button("build", "COVER", "Draw the cover")
        button("build", "ALL", "Draw the whole set (cover + 12)")
        layout.separator()
        layout.prop(s, "label")
        button("build", "SELECTED", "Draw what I selected")
        layout.separator()
        layout.prop(s, "out")
        button("save", "ONE", "Save this drawing")
        button("save", "ALL", "Save every drawing")
        button("save", "DATA", "Save home data (JSON + CSV)")
        if s.draw_itself:
            button("save", "FRAMES", "Render frames")


CLASSES = (PentoBlueprintSettings, PENTO_OT_blueprint_build, PENTO_OT_blueprint_save, PENTO_PT_blueprint)


def register():
    if hasattr(bpy.types.Scene, "pento_blueprint"):
        del bpy.types.Scene.pento_blueprint
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_blueprint = bpy.props.PointerProperty(type=PentoBlueprintSettings)


if __name__ == "__main__":
    register()
    for old_name in ("Blueprint paper", "Blueprint ink"):  # fresh colours, in case they were edited above
        if old_name in bpy.data.materials:
            worn = bpy.data.materials[old_name]
            worn.name = "Old " + old_name
            if old_name == "Blueprint paper":  # drawings you already have get the new paper too
                worn.user_remap(paper())
                turn_dials(bpy.context.scene.pento_blueprint, None)