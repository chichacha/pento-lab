"""
Pento Lab: Open Graph thumbnail scenes for Blender 

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento OGP" tab.
2. Set "Repo folder" to your pento-lab folder (the one with index.html in it).
3. Choose a page and a variation, then Build. Every variation is its own Blender Scene
   (scene menu, top right), so your manual changes in one are safe while you work on another.
4. Move, turn, scale, recolour, relight. Then "Render this scene" (or F12, then save).

Only Build replaces things, and only in the scene it is building.

What to grab in the Outliner:
  Art            everything except the text and lights: move or scale it to reframe
  F, X, ...      one empty per character or puzzle piece: move or turn it as a whole
  Title, Subtitle, Mark   real text objects fixed to the camera (Tab to edit the words)
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME
SIZE = (1200, 630)
INK = "#22356f"
COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")

# "|" is a line break when the text sits beside the art.
# Variations: label, function further down, text position, turn and camera tilt in degrees.
PAGES = {
    "home": dict(
        label="Home (index.html)", backdrop="#FBFAF5",
        en=("Pento Lab", "Five squares.|Endless possibilities."),
        ja=("Pento Lab", "5つのマス、|無限の可能性。"),
        variations=[("Three friends", "trio", "SIDE", 0, 8),
                    ("Class photo of all twelve", "class_photo", "TOP", 0, 8),
                    ("Puzzle board and friends", "board_and_friends", "SIDE", -14, 10)]),
    "models": dict(
        label="Meet the twelve (models.html)", backdrop="#F9DDF0",
        en=("Meet the|twelve", "Five squares.|Twelve personalities."),
        ja=("12人の|仲間たち。", "5つのマス、|12の個性。"),
        variations=[("Wall of twelve faces", "face_wall", "SIDE", -12, 8),
                    ("Line-up with their props", "cast_with_props", "TOP", 0, 7),
                    ("Featured character", "featured", "SIDE", 16, 8)]),
    "puzzle": dict(
        label="Solution gallery (puzzle.html)", backdrop="#DCEBFA",
        en=("Solution|gallery", "2,339 ways to fit|twelve pieces"),
        ja=("解の|ギャラリー", "12ピースの|2,339通り"),
        variations=[("Solved board", "board", "SIDE", -20, 14),
                    ("The last piece", "last_piece", "SIDE", -20, 14),
                    ("Two solutions", "two_boards", "SIDE", -16, 10)]),
    "figure": dict(
        label="PentoFigure (gomasu_utility_2d.html)", backdrop="#FFF0C9",
        en=("PentoFigure", "2D illustration"),
        ja=("PentoFigure", "2Dイラスト"),
        variations=[("One picture", "picture", "SIDE", 0, 3),
                    ("Picture gallery", "picture_gallery", "TOP", 0, 3),
                    ("Step by step", "picture_steps", "TOP", 0, 3)]),
    "stack": dict(
        label="PentoStack (gomasu_utility_3d.html)", backdrop="#E6F1D0",
        en=("PentoStack", "3D illustration"),
        ja=("PentoStack", "3Dイラスト"),
        variations=[("Sculpture", "sculpture", "SIDE", 32, 24),
                    ("Dropping the last piece", "stack_drop", "SIDE", 32, 24),
                    ("Floor by floor", "stack_layers", "SIDE", 32, 24)]),
    "extra": dict(  # a spare for a sixth page: type its title in the panel
        label="Sixth page (your own title)", backdrop="#E9E2F8",
        en=("Pento Lab", "Five squares.|Endless possibilities."),
        ja=("Pento Lab", "5つのマス、|無限の可能性。"),
        variations=[("Chosen cast", "cast", "TOP", 0, 7),
                    ("Featured character", "featured", "SIDE", 16, 8),
                    ("Wall of twelve faces", "face_wall", "SIDE", -12, 8)]),
}

# Pictures for PentoFigure: each letter is one cube of that piece, every piece is used once.
PICTURES = {
    "HEART": [".WW..LV.", "WWLLLLVN", "WFFZVVVN", "FFTZZZNN", ".FTTTZN.", "..TPPP..", "...PP..."],
    "CAT": ["I....N", "IZ..NN", "IZZZNY", "IWWZNY", "IPWWYY", "PPTWXY", "PPTXXX", ".TTTX."],
    "FISH": ["...PPP...I", "..ZPPUU.TI", "..ZZZUTTTI", "..NNZUU.TI", "...NNN...I"],
    "HOUSE": ["...N...", ".YNNF..", ".YNFFF.", "YYNFTTT", ".YPZZT.", ".PP.ZT.", ".PP.ZZ."],
    "DINO": ["....LLP", "....LPP", "....LPP", "...FLY.", "TTTFFY.", ".TFFYY.", ".T...Y."],
}
SHAPES = list("FILNPTUVWXYZ")
LIBRARY = "PentoOGP_Library"
WIDE, HIGH = 12.0, 12.0 * SIZE[1] / SIZE[0]  # the picture, in Blender units
# left, right, bottom, top of the space for the art, measured from the middle of the picture
ART_SPACE = {"SIDE": (-0.35, 5.45, -2.65, 2.65), "TOP": (-5.4, 5.4, -2.75, 0.6),
             "NONE": (-5.3, 5.3, -2.7, 2.7)}


# ------------------------------------------------------------------ COLOURS AND MATERIALS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def new_material(name, colour, rough=0.9):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color = colour
    bsdf.inputs["Roughness"].default_value = rough
    return mat, bsdf


def paint(hex_colour):
    """Matt surface that takes light and shadow."""
    name = f"OGP_{hex_colour}"
    return bpy.data.materials.get(name) or new_material(name, rgba(hex_colour))[0]


def ink(hex_colour):
    """Flat colour that ignores the lights: the text looks exactly as chosen."""
    name = f"OGP_ink_{hex_colour}"
    mat = bpy.data.materials.get(name)
    if not mat:
        mat, bsdf = new_material(name, (0, 0, 0, 1), 1.0)
        bsdf.inputs["Specular IOR Level"].default_value = 0
        bsdf.inputs["Emission Color"].default_value = mat.diffuse_color = rgba(hex_colour)
        bsdf.inputs["Emission Strength"].default_value = 1
    return mat


def set_clay(strength):
    """Handmade surface on the matt parts of the imported models. Shared by all scenes."""
    col = bpy.data.collections.get(LIBRARY)
    for mat in {m for o in (col.objects if col else []) if o.data for m in o.data.materials if m}:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf or bsdf.inputs["Roughness"].default_value < 0.7:
            continue
        bump = nodes.get("OGP_clay")
        if not bump:
            coords, info = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeObjectInfo")
            shift, noise = nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeTexNoise")
            bump = nodes.new("ShaderNodeBump")
            bump.name = "OGP_clay"
            noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 5, 5
            bump.inputs["Distance"].default_value = 0.07
            links.new(coords.outputs["Object"], shift.inputs[0])
            links.new(info.outputs["Random"], shift.inputs[1])
            links.new(shift.outputs["Vector"], noise.inputs["Vector"])
            links.new(noise.outputs[0], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        bump.inputs["Strength"].default_value = strength


# ------------------------------------------------------------------ THE MODELS FOLDER
def data_folder(s):
    """Accepts the repo folder, its data folder or the models folder."""
    start = bpy.path.abspath(s.repo) if s.repo else ""
    for folder in (start, os.path.join(start, "data"), os.path.dirname(start.rstrip("/\\"))):
        if folder and os.path.isfile(os.path.join(folder, "models", "kit.glb")):
            return folder
    raise ValueError("Set Repo folder to your pento-lab folder (data/models/kit.glb was not found)")


def read_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


class Studio:
    """Everything one build needs: the scene it fills, settings and imported models."""

    def __init__(self, scene, s):
        self.scene, self.s, self.data = scene, s, data_folder(s)
        self.models, self.children = {}, {}
        self.art = self.empty("Art", None)

    def add(self, obj, parent, loc=(0, 0, 0)):
        self.scene.collection.objects.link(obj)
        obj.parent, obj.location = parent, loc
        return obj

    def empty(self, name, parent, loc=(0, 0, 0)):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_size = 0.4
        return self.add(obj, parent, loc)

    # ---- import once, then reuse the same meshes everywhere
    def model(self, name):
        """The top objects of models/<name>.glb, by name."""
        if name in self.models:
            return self.models[name]
        col = bpy.data.collections.get(LIBRARY)
        if not col:
            col = bpy.data.collections.new(LIBRARY)
            col.use_fake_user = True
        path = os.path.join(self.data, "models", f"{name}.glb")
        stamp = f"{path}|{os.path.getmtime(path)}"  # a re-exported model is imported again
        found = [o for o in col.objects if o.get("ogp_file") == stamp]
        if not found:
            window = bpy.context.window
            current = window.scene if window else None
            before, scenes = set(bpy.data.objects), set(bpy.data.scenes)
            groups = set(bpy.data.collections)
            bpy.ops.import_scene.gltf(filepath=path)
            found = [o for o in bpy.data.objects if o not in before]
            for obj in found:
                for other in list(obj.users_collection):
                    other.objects.unlink(obj)
                col.objects.link(obj)
                obj["ogp_file"] = stamp
            # a .glb can bring empty scenes and collections along: tidy them away
            if window:
                window.scene = current
            for extra in [c for c in bpy.data.scenes if c not in scenes]:
                bpy.data.scenes.remove(extra)
            for extra in [c for c in bpy.data.collections if c not in groups and not c.all_objects]:
                bpy.data.collections.remove(extra)
        for obj in found:
            if obj.parent:
                self.children.setdefault(obj.parent, []).append(obj)
        self.models[name] = {o.name.split(".")[0]: o for o in found if not o.parent}
        return self.models[name]

    def is_stamp(self, obj, letter):
        """The small letters are a darker tone of the piece's colour, thin and flat."""
        if not obj.data or min(obj.dimensions) > 0.02 or max(obj.dimensions) > 0.6:
            return False
        colour = obj.data.materials[0].name if obj.data.materials else ""
        return colour.startswith("PC_#") and colour[3:10].upper() == darker(COLOURS[letter], 0.22)

    def copy(self, source, parent, letter):
        """A linked copy of a model part and everything under it."""
        if not self.s.letters and self.is_stamp(source, letter):
            return None
        obj = source.copy()
        obj.animation_data_clear()
        self.scene.collection.objects.link(obj)
        obj.parent = parent
        for child in self.children.get(source, []):
            self.copy(child, obj, letter)
        return obj

    # ---- things to put in a scene
    def character(self, letter, loc=(0, 0, 0), turn=0, prop=False, parent=None):
        """A whole character from <letter>.glb, standing on z = 0."""
        handle = self.empty(letter, parent or self.art, loc)
        handle.rotation_euler.z = math.radians(turn)
        for name, part in self.model(letter).items():
            if name != "prop" or prop:
                self.copy(part, handle, letter)
        return handle

    def piece(self, letter, cells, taken=(), parent=None):
        """A puzzle piece from kit.glb. cells are (x, up, towards viewer), like PentoStack."""
        kit = self.model("kit")
        cells = [tuple(c) for c in cells]
        middle = [sum(c[i] for c in cells) / len(cells) for i in range(3)]
        blocked = set(taken) | set(cells)
        clear = [c for c in cells if (c[0], c[1], c[2] + 1) not in blocked]
        face = min(clear, key=lambda c: (-c[1], abs(c[0] - middle[0]), c[0])) if clear else None
        handle = self.empty(letter, parent or self.art, (middle[0], -middle[2], middle[1] + 0.5))
        for cell in cells:
            x, up, near = (a - b for a, b in zip(cell, middle))
            cube = self.copy(kit[f"cube_{letter}"], handle, letter)
            cube.location = (x, -near, up)
            extra = "face" if cell == face else "letter"
            if extra == "face" or self.s.letters:
                self.copy(kit[f"{extra}_{letter}"], cube, letter).location = (0, 0, 0)
        return handle

    def pieces(self, items, parent=None):
        taken = {tuple(c) for _, cells in items for c in cells}
        return [self.piece(k, cells, taken, parent) for k, cells in items]

    def box(self, name, size, loc, colour, parent=None, bevel=0.12):
        x, y, z = (v / 2 for v in size)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)], [],
                         [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mesh.materials.append(paint(colour))
        obj = self.add(bpy.data.objects.new(name, mesh), parent or self.art, loc)
        mod = obj.modifiers.new("Soft edge", "BEVEL")
        mod.width, mod.segments = min(bevel, min(size) * 0.4), 3
        return obj


def darker(hex_colour, amount):
    h = hex_colour.lstrip("#")
    return "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - amount)):02X}" for i in (0, 2, 4))


# ------------------------------------------------------------------ ART: characters
def row(st, letters, gap=0.7, prop=False, turns=(0,), loc=(0, 0, 0), parent=None):
    """Characters side by side, spaced by their real width. Returns the handles."""
    handles, x = [], 0.0
    for i, letter in enumerate(letters):
        handle = st.character(letter, turn=turns[i % len(turns)], prop=prop, parent=parent)
        across = [p.x for p in corners(st, [handle])]
        base = handle.matrix_world.translation.x
        handle.location = (x - (min(across) - base), loc[1], loc[2])
        x += max(across) - min(across) + gap
        handles.append(handle)
    for handle in handles:
        handle.location.x += loc[0] - (x - gap) / 2
    return handles


def trio(st):
    """The same three shapes as the drawing on the home page."""
    st.character("I", (-0.2, 1.6, 0), turn=6)
    st.character("X", (-2.1, 0, 0), turn=14)
    st.character("V", (2.0, 0, 0), turn=-10)


def class_photo(st):
    st.box("Bench", (24, 2.2, 1.9), (0, 2.6, 0.95), "#FFFFFF")
    row(st, "NLYITP", 1.5, loc=(0, 2.6, 1.9))
    row(st, "FUXWVZ", 1.0)


def cast_with_props(st):
    row(st, chosen(st, "FXYUPL"), 0.9, prop=True)


def cast(st):
    row(st, chosen(st, "FXYUPL"), 0.8)


def chosen(st, default):
    letters = [ch for ch in dict.fromkeys(st.s.cast.upper()) if ch in SHAPES]
    return letters or default


def featured(st):
    st.character(st.s.star, prop=st.s.star_prop)


def face_wall(st):
    kit = st.model("kit")
    for i, letter in enumerate(SHAPES):
        handle = st.empty(letter, st.art, ((i % 4) * 1.12, 0, (2 - i // 4) * 1.12 + 0.5))
        st.copy(kit[f"cube_{letter}"], handle, letter).location = (0, 0, 0)
        st.copy(kit[f"face_{letter}"], handle, letter).location = (0, 0, 0)


def board_and_friends(st):
    frame = st.empty("Board", st.art, (0, 2.2, 0))
    solution_board(st, st.s.solution, frame)
    for letter, x, turn in (("F", -4.2, 16), ("U", 0.6, 14), ("Y", 5.0, 14)):
        st.character(letter, (x, -1.2, 0), turn)


# ------------------------------------------------------------------ ART: puzzle boards
def solution_board(st, number, parent, floor=0.3):
    file = read_json(os.path.join(st.data, "models", "solutions.json"))
    wide, high = file["width"], file["height"]
    solution = file["solutions"][min(number, len(file["solutions"])) - 1]
    st.box("Tray", (wide + 0.6, 0.4, high + 0.6), (0, 0.72, high / 2 + floor), "#D7C9BD", parent, 0.18)
    items = [(p["id"], [(c % wide - (wide - 1) / 2, high - 1 - c // wide + floor, 0) for c in p["cells"]])
             for p in solution["pieces"]]
    return st.pieces(items, parent)


def board(st):
    solution_board(st, st.s.solution, st.empty("Board", st.art))


def last_piece(st):
    handles = solution_board(st, st.s.solution, st.empty("Board", st.art))
    for handle in handles:
        if handle.name.split(".")[0] == st.s.star:
            handle.location += Vector((0.5, -3.2, 0.9))
            handle.rotation_euler = (0, math.radians(-8), 0)


def two_boards(st):
    count = len(read_json(os.path.join(st.data, "models", "solutions.json"))["solutions"])
    first = min(st.s.solution, count)
    solution_board(st, first, st.empty("Board front", st.art, (-1.4, 0, 0)))
    solution_board(st, (first + count // 2 - 1) % count + 1, st.empty("Board back", st.art, (1.4, 2.4, 4.6)))


# ------------------------------------------------------------------ ART: PentoFigure
def own_picture(st):
    """Your own PentoFigure project if one is chosen, otherwise a built-in picture."""
    if st.s.figure_file:
        d = read_json(bpy.path.abspath(st.s.figure_file))
        if d.get("format") != "pento-figure":
            raise ValueError("Figure JSON is not a PentoFigure project")
        items = [(p["piece"], [(c, r) for r, c in p["cells"]]) for p in d["pieces"]]
        if not items:
            raise ValueError("That PentoFigure project has no pieces on the board")
        return items
    return picture_items(st.s.picture)


def picture_items(name):
    """Pieces in the order you would build them, from the bottom up."""
    cells = {}
    for r, line in enumerate(PICTURES[name]):
        for c, k in enumerate(line):
            if k != ".":
                cells.setdefault(k, []).append((c, r))
    return sorted(cells.items(), key=lambda item: -sum(r for _, r in item[1]))


def easel(st, items, x, show=None):
    """A grid board with a picture on it. show limits how many pieces are in place."""
    every = [c for _, cells in items for c in cells]
    left, top = min(c for c, _ in every) - 1, min(r for _, r in every) - 1
    wide, high = max(c for c, _ in every) - left + 2, max(r for _, r in every) - top + 2
    frame = st.empty("Picture", st.art, (x + wide / 2, 0, 0))
    st.box("Board", (wide + 0.3, 0.3, high + 0.3), (0, 0.8, high / 2 + 0.15), "#BFCBE6", frame, 0.15)
    for c in range(wide):
        for r in range(high):
            st.box("Square", (0.94, 0.1, 0.94), (c - wide / 2 + 0.5, 0.62, r + 0.65), "#FFFFFF", frame, 0.04)
    st.pieces([(k, [(c - left - wide / 2 + 0.5, high - 1 - (r - top) + 0.15, 0) for c, r in cells])
               for k, cells in items[:show]], frame)
    return wide


def picture(st):
    easel(st, own_picture(st), 0)


def picture_gallery(st):
    x = 0
    for name in ("CAT", "HEART", "HOUSE"):
        x += easel(st, picture_items(name), x) + 1


def picture_steps(st):
    items, x = own_picture(st), 0
    for part in (1 / 3, 2 / 3, 1):
        x += easel(st, items, x, max(1, round(len(items) * part))) + 1


# ------------------------------------------------------------------ ART: PentoStack
def own_stack(st, example):
    path = (bpy.path.abspath(st.s.stack_file) if st.s.stack_file
            else os.path.join(st.data, "examples", example))
    d = read_json(path)
    if d.get("format") != "pento-stack":
        raise ValueError("Stack JSON is not a PentoStack project")
    if not d["pieces"]:
        raise ValueError("That PentoStack project has no pieces")
    low = min(c[1] for p in d["pieces"] for c in p["cells"])
    return [(p["piece"], [(x, up - low, near) for x, up, near in p["cells"]]) for p in d["pieces"]]


def sculpture(st):
    st.pieces(own_stack(st, "4x5x3_Solution.json"))


def stack_drop(st):
    items = own_stack(st, "5x6x2_Solution.json")
    # lift the piece that reaches highest and has nothing resting on it
    taken = {c: i for i, (_, cells) in enumerate(items) for c in cells}
    loose = [i for i, (_, cells) in enumerate(items)
             if all(taken.get((x, up, z), i) == i for x, y, z in cells for up in range(y + 1, y + 60))]
    best = max(loose or range(len(items)), key=lambda i: sum(c[1] for c in items[i][1]))
    letter, cells = items.pop(best)
    top = max((c[1] for _, others in items for c in others), default=0)
    st.pieces(items)
    st.piece(letter, cells).location.z += top + 2 - min(c[1] for c in cells)


def stack_layers(st):
    """Cut into floors, like the Layers view. Each floor keeps its pieces' colours."""
    items = own_stack(st, "4x5x3_Solution.json")
    for level in sorted({c[1] for _, cells in items for c in cells}):
        frame = st.empty(f"Floor {level + 1}", st.art, (0, 0, level * 1.5))
        part = [(k, [c for c in cells if c[1] == level]) for k, cells in items]
        st.pieces([(k, cells) for k, cells in part if cells], frame)


# ------------------------------------------------------------------ FRAMING
def corners(st, tops):
    """World positions of every vertex under these objects."""
    st.scene.view_layers[0].update()
    points, todo = [], list(tops)
    family = {}
    for obj in st.scene.collection.objects:
        family.setdefault(obj.parent, []).append(obj)
    while todo:
        obj = todo.pop()
        todo += family.get(obj, [])
        if obj.type == "MESH":
            points += [obj.matrix_world @ v.co for v in obj.data.vertices]
    return points


def fit_art(st, space, turn, tilt):
    """Turn the art, then scale and move it into its part of the picture."""
    left, right, bottom, top = space
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    st.art.rotation_euler.z = math.radians(turn)
    points = corners(st, [st.art])
    xs, ys = [p.x for p in points], [p.dot(up) for p in points]
    scale = min((right - left) / (max(xs) - min(xs)), (top - bottom) / (max(ys) - min(ys)))
    st.art.scale = (scale,) * 3
    st.art.location = (Vector((1, 0, 0)) * ((left + right) / 2 - scale * (min(xs) + max(xs)) / 2)
                       + up * ((bottom + top) / 2 - scale * (min(ys) + max(ys)) / 2))
    return st.art.location.z  # the art stands on z = 0, so this is the floor


# ------------------------------------------------------------------ TEXT
def words(st, name, body, size, camera, align, colour):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.size, curve.align_x = body, size, align
    curve.space_line = 0.95
    if st.s.font:
        curve.font = bpy.data.fonts.load(bpy.path.abspath(st.s.font), check_existing=True)
    else:
        curve.offset = size * 0.018  # Blender's own font is thin, so thicken it a little
    curve.materials.append(ink(colour))
    obj = st.add(bpy.data.objects.new(name, curve), camera)
    obj.visible_shadow = False
    return obj


def box_of(st, obj):
    st.scene.view_layers[0].update()
    ready = obj.evaluated_get(st.scene.view_layers[0].depsgraph)
    points = [Vector(p) for p in ready.bound_box]
    return (min(p.x for p in points), max(p.x for p in points),
            min(p.y for p in points), max(p.y for p in points))


def add_text(st, page, layout, camera):
    s = st.s
    title, subtitle = PAGES[page]["ja" if s.language == "JA" else "en"]
    title, subtitle = s.title or title, s.subtitle or subtitle
    side = layout == "SIDE"
    join = "\n" if side else ("" if s.language == "JA" else " ")
    align = "LEFT" if side else "CENTER"
    room = 4.75 if side else 9.5
    title_size, sub_size = (1.15, 0.4) if side else (0.95, 0.36)
    blocks = []
    if s.mark and (page != "home" or s.title):
        blocks.append((words(st, "Mark", "PENTO LAB", 0.27, camera, align, s_hex(s.text_colour)), 0.32))
    blocks.append((words(st, "Title", title.replace("|", join), title_size, camera, align, s_hex(s.text_colour)), 0.34))
    if subtitle.strip():
        blocks.append((words(st, "Subtitle", subtitle.replace("|", join), sub_size, camera, align, s_hex(s.text_colour)), 0))
    boxes = []
    for obj, _ in blocks:
        x0, x1, y0, y1 = box_of(st, obj)
        shrink = min(1, room / max(x1 - x0, 0.01))
        obj.scale = (shrink,) * 3
        boxes.append([v * shrink for v in (x0, x1, y0, y1)])
    squares = 0.42 if s.squares and side else 0
    total = sum(b[3] - b[2] for b in boxes) + sum(gap for _, gap in blocks[:-1]) + squares * 1.6
    y = total / 2 if side else 2.75
    if squares:  # five squares, in five of the characters' colours
        for i, letter in enumerate("FLTVX"):
            tile = st.box("Five squares", (0.3, 0.3, 0.02), (-5.25 + i * 0.36, y - 0.15, -5), COLOURS[letter], camera, 0.04)
            tile.data.materials[0] = ink(COLOURS[letter])
            tile.visible_shadow = False
        y -= squares * 1.6
    for (obj, gap), (x0, x1, y0, y1) in zip(blocks, boxes):
        obj.location = (-5.4 - x0 if side else -(x0 + x1) / 2, y - y1, -5)
        y -= y1 - y0 + gap
    return y


def s_hex(colour):
    """A colour from the panel as #rrggbb."""
    return "#" + "".join(f"{round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)):02x}"
                         for c in colour[:3])


# ------------------------------------------------------------------ STAGE
def add_stage(st, colour, floor):
    """Curved paper backdrop and three soft lights."""
    s, scene = st.s, st.scene
    # the lights brighten it, so start darker to end up near the chosen colour
    colour = (*[c * 0.93 for c in colour[:3]], 1)
    mat, bsdf = new_material("OGP_backdrop", colour, 1.0)
    if s.grid:  # notebook squares, fixed to the picture like the home page background
        nodes, links = mat.node_tree.nodes, mat.node_tree.links

        def math_node(kind, a, b=0.0):
            node = nodes.new("ShaderNodeMath")
            node.operation = kind
            for socket, value in zip(node.inputs, (a, b)):
                if isinstance(value, (int, float)):
                    socket.default_value = value
                else:
                    links.new(value, socket)
            return node.outputs[0]

        split = nodes.new("ShaderNodeSeparateXYZ")
        links.new(nodes.new("ShaderNodeTexCoord").outputs["Window"], split.inputs[0])
        lines = [math_node("LESS_THAN", math_node("FRACT", math_node("MULTIPLY", split.outputs[i], SIZE[i] / 42)), 0.045)
                 for i in (0, 1)]
        mix = nodes.new("ShaderNodeMixRGB")
        links.new(math_node("MAXIMUM", *lines), mix.inputs[0])
        mix.inputs[1].default_value = colour
        mix.inputs[2].default_value = (colour[0] * 0.72, colour[1] * 0.78, colour[2] * 0.9, 1)
        links.new(mix.outputs[0], bsdf.inputs["Base Color"])
    bend = [(5 + 5 * math.sin(a), 5 - 5 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(25))]
    profile = [(-80, 0)] + bend + [(10, 80)]
    mesh = bpy.data.meshes.new("Backdrop")
    mesh.from_pydata([(x, y, z) for y, z in profile for x in (-80, 80)], [],
                     [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(profile) - 1)])
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.materials.append(mat)
    st.add(bpy.data.objects.new("Backdrop", mesh), None, (0, 0, floor))

    for name, energy, rot in (("Sun", 2.0, (50, 0, -35)), ("Fill", 0.6, (70, 0, 45))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(30), (1.0, 0.96, 0.92)
        st.add(bpy.data.objects.new(name, light), None, (-3, -6, 8)).rotation_euler = [math.radians(a) for a in rot]
    world = scene.world = scene.world or bpy.data.worlds.new("OGP_World")
    if world.node_tree is None:
        world.use_nodes = True
    ground = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if ground:
        ground.inputs["Color"].default_value = (0.8, 0.8, 0.82, 1)
        ground.inputs["Strength"].default_value = 0.4


def add_camera(st, tilt):
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", WIDE, 300
    cam.show_safe_areas = True
    camera = st.add(bpy.data.objects.new("Camera", cam), None,
                    Vector((0, -math.cos(tilt), math.sin(tilt))) * 60)
    camera.rotation_euler = (math.pi / 2 - tilt, 0, 0)
    st.scene.camera = camera
    return camera


def render_settings(st, path):
    scene = st.scene
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 64, True
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, 0.03
    r.resolution_x, r.resolution_y, r.resolution_percentage = *SIZE, 100
    scene.view_settings.view_transform = "Standard"
    scene.frame_start = scene.frame_end = 1
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "JPEG", "RGB"
    r.image_settings.quality = 92
    r.filepath = path


# ------------------------------------------------------------------ BUILD
def scene_name(page, variation):
    return f"OGP {page} {variation + 1}"


def build(page, variation, source):
    """Fill the scene for this page and variation. Returns the scene."""
    data_folder(source)  # complain before anything is cleared
    name = scene_name(page, variation)
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    s = scene.pento_ogp
    if s != source:  # each scene remembers the settings it was built with
        for key in source.bl_rna.properties.keys():
            if key not in ("rna_type", "name", "page", "variation"):
                setattr(s, key, getattr(source, key))
    s.page, s.variation = page, str(variation)
    old = [o.data for o in scene.collection.all_objects if o.data]
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove([d for d in set(old) if d.users == 0])

    info = PAGES[page]
    _, art, layout, turn, tilt = info["variations"][variation]
    if not s.show_text:
        layout = "NONE"
    tilt = math.radians(tilt)
    st = Studio(scene, s)
    ART[art](st)
    set_clay(s.clay)
    camera = add_camera(st, tilt)
    left, right, bottom, top = ART_SPACE[layout]
    if layout != "NONE":
        below = add_text(st, page, layout, camera)
        if layout == "TOP":
            top = below - 0.2
    floor = fit_art(st, (left, right, bottom, top), turn, tilt)
    add_stage(st, (*s.backdrop, 1) if s.own_backdrop else rgba(info["backdrop"]), floor)
    render_settings(st, os.path.join(s.out, f"og-{page}-{variation + 1}.jpg"))
    return scene


ART = {f.__name__: f for f in (trio, class_photo, cast_with_props, cast, featured, face_wall,
                               board_and_friends, board, last_piece, two_boards, picture,
                               picture_gallery, picture_steps, sculpture, stack_drop, stack_layers)}


def show(context, scene):
    """Switch the window to this scene, looking through its camera."""
    if not context.window:
        return
    context.window.scene = scene
    for area in context.window.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.shading.type = "MATERIAL"


# ------------------------------------------------------------------ PANEL
def variation_items(self, context):
    return VARIATION_ITEMS[self.page]


# newer versions want to be told that "//" (next to the .blend) is fine
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


VARIATION_ITEMS = {page: [(str(i), f"{i + 1}. {v[0]}", "") for i, v in enumerate(info["variations"])]
                   for page, info in PAGES.items()}


def guess_repo():
    """The folder above this script or the .blend file, if it is inside the repo."""
    places = [bpy.data.filepath] + [bpy.path.abspath(t.filepath) for t in bpy.data.texts if t.filepath]
    for place in filter(None, places):
        folder = os.path.dirname(place)
        while folder != os.path.dirname(folder):
            if os.path.isfile(os.path.join(folder, "data", "models", "kit.glb")):
                return folder
            folder = os.path.dirname(folder)
    return ""


class PentoOGPSettings(bpy.types.PropertyGroup):
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    out: bpy.props.StringProperty(name="Image folder", subtype="DIR_PATH", **RELATIVE, default="//og/")
    page: bpy.props.EnumProperty(name="Page", items=[(k, v["label"], "") for k, v in PAGES.items()])
    variation: bpy.props.EnumProperty(name="Variation", items=variation_items)
    language: bpy.props.EnumProperty(name="Language", items=[("EN", "English", ""), ("JA", "日本語", "")])
    show_text: bpy.props.BoolProperty(name="Show text", default=True)
    title: bpy.props.StringProperty(name="Title", description="Empty uses the page's own title. | starts a new line")
    subtitle: bpy.props.StringProperty(name="Subtitle", description="Empty uses the page's own. A space hides it")
    font: bpy.props.StringProperty(name="Font file", subtype="FILE_PATH", **RELATIVE, description="A .ttf or .otf file")
    text_colour: bpy.props.FloatVectorProperty(name="Text colour", subtype="COLOR", size=3, min=0, max=1,
                                               default=rgba(INK)[:3])
    mark: bpy.props.BoolProperty(name="Small PENTO LAB", default=True)
    squares: bpy.props.BoolProperty(name="Five squares", default=True)
    grid: bpy.props.BoolProperty(name="Notebook grid", default=True)
    own_backdrop: bpy.props.BoolProperty(name="Use my background colour")
    backdrop: bpy.props.FloatVectorProperty(name="Background", subtype="COLOR", size=3, min=0, max=1,
                                            default=rgba("#FBFAF5")[:3])
    letters: bpy.props.BoolProperty(name="Letter stamps", default=True)
    clay: bpy.props.FloatProperty(name="Clay texture", default=0.5, min=0, max=1,
                                  update=lambda s, context: set_clay(s.clay))
    star: bpy.props.EnumProperty(name="Featured character", items=[(k, k, "") for k in SHAPES], default="X")
    star_prop: bpy.props.BoolProperty(name="With prop", default=True)
    cast: bpy.props.StringProperty(name="Cast", default="FXYUPL", description="Letters of the characters in the line-up")
    solution: bpy.props.IntProperty(name="Solution", default=1, min=1, max=2339)
    picture: bpy.props.EnumProperty(name="Picture", items=[(k, k.title(), "") for k in PICTURES])
    figure_file: bpy.props.StringProperty(name="PentoFigure JSON", subtype="FILE_PATH", **RELATIVE)
    stack_file: bpy.props.StringProperty(name="PentoStack JSON", subtype="FILE_PATH", **RELATIVE)


# which settings matter to which art
OPTIONS = {"cast": ("cast",), "cast_with_props": ("cast",), "featured": ("star", "star_prop"),
           "board_and_friends": ("solution",), "board": ("solution",), "last_piece": ("solution", "star"),
           "two_boards": ("solution",), "picture": ("picture", "figure_file"),
           "picture_steps": ("picture", "figure_file"), "sculpture": ("stack_file",),
           "stack_drop": ("stack_file",), "stack_layers": ("stack_file",)}


def variation_number(s):
    return int(s.variation or 0)


class PENTO_OT_ogp_build(bpy.types.Operator):
    bl_idname = "pento_ogp.build"
    bl_label = "Build (replaces manual changes in the scenes it builds)"
    bl_options = {"REGISTER", "UNDO"}
    what: bpy.props.StringProperty(default="ONE")

    def jobs(self, s):
        if self.what == "ONE":
            return [(s.page, variation_number(s))]
        pages = [s.page] if self.what == "PAGE" else list(PAGES)
        return [(p, i) for p in pages for i in range(len(PAGES[p]["variations"]))]

    def invoke(self, context, event):
        if any(scene_name(*job) in bpy.data.scenes for job in self.jobs(context.scene.pento_ogp)):
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        s = context.scene.pento_ogp
        jobs = self.jobs(s)
        try:
            scenes = [build(page, i, s) for page, i in jobs]
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            self.report({"ERROR"}, f"Pento OGP: {err}")
            return {"CANCELLED"}
        show(context, scenes[0])
        self.report({"INFO"}, f"Built {len(scenes)} scene(s)")
        return {"FINISHED"}


class PENTO_OT_ogp_render(bpy.types.Operator):
    bl_idname = "pento_ogp.render"
    bl_label = "Render without rebuilding"
    bl_description = "Saves the scene exactly as it is now. Blender pauses while it renders"
    every: bpy.props.BoolProperty()

    def execute(self, context):
        scenes = [c for c in bpy.data.scenes if c.name.startswith("OGP ") and c.camera]
        if not self.every:
            scenes = [c for c in scenes if c == context.scene]
        if not scenes:
            self.report({"ERROR"}, "Build a scene first")
            return {"CANCELLED"}
        if any(c.render.filepath.startswith("//") for c in scenes) and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an image folder and build again")
            return {"CANCELLED"}
        for scene in scenes:
            bpy.ops.render.render(write_still=True, scene=scene.name)
        self.report({"INFO"}, f"Saved {len(scenes)} image(s)")
        return {"FINISHED"}


class PENTO_PT_ogp(bpy.types.Panel):
    bl_label = "Pento Lab thumbnails"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento OGP"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_ogp

        def props(*keys):
            for key in keys:
                layout.prop(s, key)

        props("repo", "out")
        layout.separator()
        props("page", "variation")
        props(*OPTIONS.get(PAGES[s.page]["variations"][variation_number(s)][1], ()))
        layout.separator()
        props("show_text")
        if s.show_text:
            props("language", "title", "subtitle", "font", "text_colour", "mark", "squares")
        layout.separator()
        props("grid", "own_backdrop")
        if s.own_backdrop:
            props("backdrop")
        props("letters", "clay")
        layout.separator()
        layout.operator("pento_ogp.build", text="Build this variation").what = "ONE"
        layout.operator("pento_ogp.build", text="Build all 3 for this page").what = "PAGE"
        layout.operator("pento_ogp.build", text="Build every page").what = "ALL"
        layout.separator()
        layout.operator("pento_ogp.render", text="Render this scene").every = False
        layout.operator("pento_ogp.render", text="Render all built scenes").every = True


CLASSES = (PentoOGPSettings, PENTO_OT_ogp_build, PENTO_OT_ogp_render, PENTO_PT_ogp)


def register():
    if hasattr(bpy.types.Scene, "pento_ogp"):
        del bpy.types.Scene.pento_ogp
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_ogp = bpy.props.PointerProperty(type=PentoOGPSettings)


if __name__ == "__main__":
    register()
    if not bpy.context.scene.pento_ogp.repo:
        bpy.context.scene.pento_ogp.repo = guess_repo()
        