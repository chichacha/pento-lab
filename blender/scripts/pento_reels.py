"""
Pento Lab: vertical animations for YouTube Shorts and Instagram Reels
(Blender 4.5 LTS to 5.2 LTS, Eevee, 1080 x 1920, saved as numbered images)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Reels" tab.
2. Set "Repo folder" to your pento-lab folder (the one with index.html in it).
3. Choose a reel, then Build. Each reel is its own Blender Scene. Press Space to play it.
4. Move, retime, recolour. Then "Render frames".

Only Build replaces things, and only in the scene it is building. Your Compositor nodes
survive even that: "Reset compositor" is the only button that replaces them.

What to grab in the Outliner:
  Art          everything except text, camera and lights: move or scale it to reframe
  Turntable    turns the art (it is animated in some reels)
  F, X, ...    one empty per character or piece: this is what carries the keyframes
  Safe area    a guide, never rendered: keep text and faces inside it
"""
import json
import math
import os

import bpy
from mathutils import Vector

# ------------------------------------------------------------------ EDIT ME
SIZE = (1080, 1920)
INK = "#22356f"
COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")

# "|" is a line break, {star} is the featured character's letter.
# art: the function further down. turn and tilt are in degrees.
REELS = {
    "solve": dict(label="Puzzle solves itself", backdrop="#DCEBFA", turn=-14, tilt=10,
                  en="Can you fit|all twelve?", ja="ぜんぶ|入るかな？"),
    "meet": dict(label="Meet the twelve (loops)", backdrop="#F9DDF0", turn=0, tilt=8,
                 en="Meet the|twelve", ja="12人の|仲間たち。"),
    "spin": dict(label="Featured character (loops)", backdrop="#E9E2F8", turn=0, tilt=8,
                 en="Hello,|I'm {star}!", ja="{star}です。|よろしくね！"),
    "stack": dict(label="Stack a sculpture", backdrop="#E6F1D0", turn=32, tilt=22,
                  en="Stack it up", ja="積み上げよう"),
    "picture": dict(label="Build a picture", backdrop="#FFF0C9", turn=0, tilt=7,
                    en="Draw with|pentominoes", ja="ピースで|絵を描こう"),
    "shuffle": dict(label="Solutions shuffle (loops)", backdrop="#FBFAF5", turn=-10, tilt=9,
                    en="2,339|solutions", ja="2,339通りの|並べ方"),
}

# Pictures for PentoFigure: each letter is one cube of that piece, every piece is used once.
PICTURES = {
    "HEART": [".WW..LV.", "WWLLLLVN", "WFFZVVVN", "FFTZZZNN", ".FTTTZN.", "..TPPP..", "...PP..."],
    "CAT": ["I....N", "IZ..NN", "IZZZNY", "IWWZNY", "IPWWYY", "PPTWXY", "PPTXXX", ".TTTX."],
    "FISH": ["...PPP...I", "..ZPPUU.TI", "..ZZZUTTTI", "..NNZUU.TI", "...NNN...I"],
    "HOUSE": ["...N...", ".YNNF..", ".YNFFF.", "YYNFTTT", ".YPZZT.", ".PP.ZT.", ".PP.ZZ."],
    "DINO": ["....LLP", "....LPP", "....LPP", "...FLY.", "TTTFFY.", ".TFFYY.", ".T...Y."],
    "XMAS_TREE": ["....F....", "...FFF...", "..NNNFY..", ".NNWYYYY.", "..WWTTT..", ".WWLITPP.",
                  "LLLLITPPP", "....I....", "....I....", "....I...."],
}
SHAPES = list("FILNPTUVWXYZ")
LIBRARY = "PentoOGP_Library"  # shared with the thumbnail script if both are in one file
WIDE, HIGH = 9.0, 16.0  # the picture in Blender units, so 1 unit is 120 pixels
# kept clear of the buttons and captions of both apps, in pixels: left, right, top, bottom
SAFE_MARGINS = (65, 192, 288, 672)
ART_SPACE = (-3.3, 3.3, -3.9, 2.9)  # left, right, bottom, top, from the middle of the picture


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
        self.table = self.empty("Turntable", self.art)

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
        handle = self.empty(letter, parent or self.table, loc)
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
        handle = self.empty(letter, parent or self.table, (middle[0], -middle[2], middle[1] + 0.5))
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
        obj = self.add(bpy.data.objects.new(name, mesh), parent or self.table, loc)
        mod = obj.modifiers.new("Soft edge", "BEVEL")
        mod.width, mod.segments = min(bevel, min(size) * 0.4), 3
        return obj


def darker(hex_colour, amount):
    h = hex_colour.lstrip("#")
    return "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - amount)):02X}" for i in (0, 2, 4))


# ------------------------------------------------------------------ KEYFRAMES
class Clock:
    """Turns seconds into frames, so the reels keep their timing at any frame rate."""

    def __init__(self, s):
        self.fps, self.speed, self.end = s.fps, s.speed, 1

    def frame(self, seconds):
        frame = 1 + round(seconds * self.fps / self.speed)
        self.end = max(self.end, frame)
        return frame


def curves_of(owner):
    """The animation curves of an object, material or node tree, in any Blender version."""
    action = owner.animation_data.action
    if hasattr(action, "layers"):  # Blender 4.4 and later
        slot = owner.animation_data.action_slot
        return [c for layer in action.layers for strip in layer.strips
                for bag in strip.channelbags if bag.slot == slot for c in bag.fcurves]
    return list(action.fcurves)


def key(st, obj, path, seconds, value, ease="SINE", way="EASE_IN_OUT"):
    """One keyframe. ease and way describe the move from this keyframe to the next one,
    the same choices as pressing T and Ctrl E in the Graph Editor."""
    setattr(obj, path, value)
    frame = st.clock.frame(seconds)
    obj.keyframe_insert(path, frame=frame)
    for curve in curves_of(obj):
        if curve.data_path == path:
            for point in curve.keyframe_points:
                if abs(point.co.x - frame) < 0.01:
                    point.interpolation, point.easing = ease, way


def hop(st, handle, start, height, length=0.5):
    """A jump with a little squash on landing. Works from the handle's resting place."""
    rest, top = st.rest[handle], Vector((0, 0, height))
    key(st, handle, "location", start, rest, "QUAD", "EASE_OUT")
    key(st, handle, "location", start + length / 2, rest + top, "QUAD", "EASE_IN")
    key(st, handle, "location", start + length, rest)
    squash(st, handle, start + length)


def squash(st, handle, land, amount=0.12):
    key(st, handle, "scale", land - 0.04, (1, 1, 1))
    key(st, handle, "scale", land + 0.06, (1 + amount / 2, 1 + amount / 2, 1 - amount))
    key(st, handle, "scale", land + 0.24, (1, 1, 1))


def turn_rotor(st, handle, seconds):
    """F's propeller: whole turns, so loops stay seamless."""
    for part in st.scene.collection.objects:
        if part.parent == handle and part.name.startswith("rotor"):
            part.rotation_mode = "XYZ"
            key(st, part, "rotation_euler", 0, (0, 0, 0), "LINEAR")
            key(st, part, "rotation_euler", seconds, (0, 0, math.tau * round(seconds * 1.5)), "LINEAR")


# ------------------------------------------------------------------ THE REELS
# Each one places the art at rest, then returns a function that adds the keyframes.
# In between, the art is scaled to fit the picture. Times are in seconds.
def solve(st):
    tray = st.empty("Board", st.table)
    st.box("Tray", (6.6, 0.4, 10.6), (0, 0.72, 5.3), "#D7C9BD", tray, 0.18)
    handles = st.pieces([(k, [(x - 2.5, 9 - y + 0.3, 0) for x, y in cells])
                         for k, cells in portrait(st, st.s.solution)], tray)
    # from the bottom up, with the featured piece kept for last
    handles.sort(key=lambda h: (h.name[0] == st.s.star, h.location.z))

    def animate():
        far = st.far
        for i, piece in enumerate(handles):
            home, last = st.rest[piece], i == len(handles) - 1
            start = 0.3 + i * 0.42 + (0.5 if last else 0)
            above = home + Vector((0, -2.2, far))
            front = home + Vector((0, -2.2, 0))
            key(st, piece, "location", 0, above)
            key(st, piece, "location", start, above, "CUBIC", "EASE_OUT")
            key(st, piece, "location", start + 0.55, front)
            wait = 1.0 if last else 0.1  # the last one stops to think
            if last:
                for step, angle in enumerate((0, 9, -9, 6, 0)):
                    key(st, piece, "rotation_euler", start + 0.6 + step * 0.2, (0, math.radians(angle), 0))
            key(st, piece, "location", start + 0.55 + wait, front, "BACK", "EASE_OUT")
            key(st, piece, "location", start + 0.8 + wait, home)
            finish = start + 0.8 + wait
        for piece in handles:  # hooray, as a wave from the bottom up
            hop_start = finish + 0.25 + st.rest[piece].z * 0.05
            home, out = st.rest[piece], st.rest[piece] + Vector((0, -0.8, 0))
            key(st, piece, "location", hop_start, home, "QUAD", "EASE_OUT")
            key(st, piece, "location", hop_start + 0.18, out, "BOUNCE", "EASE_OUT")
            key(st, piece, "location", hop_start + 0.6, home)
        st.clock.frame(finish + 2.4)
    return animate


def meet(st):
    cast = [ch for ch in dict.fromkeys(st.s.cast.upper()) if ch in SHAPES] or SHAPES
    handles = [st.character(k) for k in cast]

    def animate():
        each, far = 1.7, st.far
        total = each * len(handles)
        for i, who in enumerate(handles):
            start, home = i * each, st.rest[who]
            above, away = home + Vector((0, 0, far)), home + Vector((-far * 0.7, 0, 0))
            if i:
                key(st, who, "location", 0, above, "CONSTANT")
                key(st, who, "location", start - 0.3, above, "QUAD", "EASE_IN")
            key(st, who, "location", start, home)
            squash(st, who, start)
            # a full turn, to show the surprise on the back
            key(st, who, "rotation_euler", start + 0.3, (0, 0, 0), "SINE")
            key(st, who, "rotation_euler", start + 1.2, (0, 0, math.tau))
            if len(handles) > 1:
                key(st, who, "location", start + each - 0.35, home, "BACK", "EASE_IN")
                key(st, who, "location", start + each - 0.02, away, "CONSTANT")
            if not i and len(handles) > 1:  # the first one returns at the end, so the video loops
                key(st, who, "location", total - 0.3, above, "QUAD", "EASE_IN")
                key(st, who, "location", total, home)
            turn_rotor(st, who, total)
            if st.s.colour_change:
                st.tints.append((start, start + each - 0.3, who.name[0]))
        st.loop(total)
    return animate


def spin(st):
    who = st.character(st.s.star, prop=st.s.star_prop)

    def animate():
        total = 5.0
        key(st, who, "rotation_euler", 0, (0, 0, 0), "SINE")
        key(st, who, "rotation_euler", 1.0, (0, 0, math.radians(-22)), "SINE")
        key(st, who, "rotation_euler", 1.7, (0, 0, math.radians(18)), "SINE")
        key(st, who, "rotation_euler", 2.3, (0, 0, 0), "SINE")
        key(st, who, "rotation_euler", 4.3, (0, 0, math.tau))
        hop(st, who, 0.35, 0.35, 0.4)
        hop(st, who, 1.75, 0.35, 0.4)
        hop(st, who, 4.25, 0.6, 0.45)
        turn_rotor(st, who, total)
        st.loop(total)
    return animate


def stack(st):
    items = own_stack(st)
    middle = [(min(c[i] for _, cells in items for c in cells) + max(c[i] for _, cells in items for c in cells)) / 2
              for i in (0, 2)]
    items = [(k, [(x - middle[0], up, near - middle[1]) for x, up, near in cells]) for k, cells in items]
    handles = st.pieces(items)

    def animate():
        order = []  # work backwards: lift off whatever has nothing on top of it
        left = dict(enumerate(items))
        while left:
            taken = {c: i for i, (_, cells) in left.items() for c in cells}
            loose = [i for i, (_, cells) in left.items()
                     if all(taken.get((x, up + n, z), i) == i for x, up, z in cells for n in range(1, 40))]
            pick = max(loose or left, key=lambda i: sum(c[1] for c in left[i][1]))
            order.insert(0, pick)
            del left[pick]
        for step, i in enumerate(order):
            piece, start = handles[i], 0.1 + step * 0.5
            above = st.rest[piece] + Vector((0, 0, st.far))
            key(st, piece, "location", 0, above)
            key(st, piece, "location", start, above, "BOUNCE", "EASE_OUT")
            key(st, piece, "location", start + 0.8, st.rest[piece])
        built = 0.1 + len(order) * 0.5 + 0.4
        key(st, st.table, "rotation_euler", 0, (0, 0, math.radians(-50)), "SINE", "EASE_OUT")
        key(st, st.table, "rotation_euler", built, (0, 0, 0), "SINE")
        key(st, st.table, "rotation_euler", built + 3.2, (0, 0, math.tau))
        st.clock.frame(built + 4.2)
    return animate


def picture(st):
    items = own_picture(st)
    every = [c for _, cells in items for c in cells]
    left, top = min(c for c, _ in every) - 1, min(r for _, r in every) - 1
    wide, high = max(c for c, _ in every) - left + 2, max(r for _, r in every) - top + 2
    st.box("Board", (wide + 0.3, 0.3, high + 0.3), (0, 0.8, high / 2 + 0.15), "#BFCBE6", bevel=0.15)
    for c in range(wide):
        for r in range(high):
            st.box("Square", (0.94, 0.1, 0.94), (c - wide / 2 + 0.5, 0.62, r + 0.65), "#FFFFFF", bevel=0.04)
    handles = st.pieces([(k, [(c - left - wide / 2 + 0.5, high - 1 - (r - top) + 0.15, 0) for c, r in cells])
                         for k, cells in items])

    def animate():
        for i, piece in enumerate(handles):
            start, side = 0.3 + i * 0.45, 1 if i % 2 else -1
            out = st.rest[piece] + Vector((side * st.far * 0.6, -2.5, 1.5))
            key(st, piece, "location", 0, out)
            key(st, piece, "location", start, out, "BACK", "EASE_OUT")
            key(st, piece, "location", start + 0.7, st.rest[piece])
            key(st, piece, "rotation_euler", start, (0, side * math.pi, 0), "BACK", "EASE_OUT")
            key(st, piece, "rotation_euler", start + 0.7, (0, 0, 0))
        built = 0.3 + len(handles) * 0.45 + 0.6
        middle = Vector((0, 0, high / 2 + 0.15))
        for beat in range(3):  # two quick beats and a rest, like a heart
            for part, size in ((0, 1.09), (0.22, 1.05)):
                at = built + beat * 0.85 + part
                for piece in handles:
                    home = st.rest[piece]
                    grown = middle + (home - middle) * size + Vector((0, -0.25, 0))
                    for when, place, scale in ((at, home, 1), (at + 0.08, grown, size), (at + 0.2, home, 1)):
                        key(st, piece, "location", when, place)
                        key(st, piece, "scale", when, (scale,) * 3)
        st.clock.frame(built + 3.2)
    return animate


def shuffle(st):
    """The sixty cubes fly from one solution to the next, and back to the first."""
    count = len(solutions(st)["solutions"])
    first = min(st.s.solution, count) - 1
    # a big stride, because neighbours in the list look almost the same
    numbers = [(first + i * 487) % count + 1 for i in range(st.s.how_many)]
    tray = st.empty("Board", st.table)
    st.box("Tray", (6.6, 0.4, 10.6), (0, 0.72, 5.3), "#D7C9BD", tray, 0.18)
    boards = [dict(portrait(st, n)) for n in numbers]
    kit, cubes = st.model("kit"), {}

    def places(cells):
        """Face cube first: the highest one, as near the middle as possible."""
        middle = sum(x for x, _ in cells) / 5
        cells = sorted(cells, key=lambda c: (c[1], abs(c[0] - middle), c[0]))
        cells = cells[:1] + sorted(cells[1:])
        return [Vector((x - 2.5, 0, 9 - y + 0.8)) for x, y in cells]

    for letter in SHAPES:
        for i, place in enumerate(places(boards[0][letter])):
            handle = st.empty(f"{letter}{i + 1}", tray, place)
            cube = st.copy(kit[f"cube_{letter}"], handle, letter)
            cube.location = (0, 0, 0)
            if i == 0 or st.s.letters:
                st.copy(kit[f"{'letter' if i else 'face'}_{letter}"], cube, letter).location = (0, 0, 0)
            cubes[letter, i] = handle

    def animate():
        hold, fly = 1.0, 0.9
        for index, letter in enumerate(SHAPES):
            route = [places(b[letter]) for b in boards + boards[:1]]
            for i in range(5):
                handle = cubes[letter, i]
                for n in range(len(boards)):
                    start = n * (hold + fly) + hold / 2
                    here, there = route[n][i], route[n + 1][i]
                    # each piece keeps to its own distance from the board, so they never collide
                    out = (here + there) / 2 + Vector((0, -1.3 - index * 0.35, 0))
                    key(st, handle, "location", start, here)
                    key(st, handle, "location", start + fly / 2, out)
                    key(st, handle, "location", start + fly, there)
        st.loop(len(boards) * (hold + fly))
    return animate


ART = {f.__name__: f for f in (solve, meet, spin, stack, picture, shuffle)}


# ------------------------------------------------------------------ DATA FOR THE REELS
def solutions(st):
    return read_json(os.path.join(st.data, "models", "solutions.json"))


def portrait(st, number):
    """A solution turned to stand 6 wide and 10 tall: [(letter, [(column, row) x5])]."""
    file = solutions(st)
    solution = file["solutions"][min(number, len(file["solutions"])) - 1]
    return [(p["id"], [(file["height"] - 1 - c // file["width"], c % file["width"]) for c in p["cells"]])
            for p in solution["pieces"]]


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


def own_stack(st, example="4x5x3_Solution.json"):
    path = (bpy.path.abspath(st.s.stack_file) if st.s.stack_file
            else os.path.join(st.data, "examples", example))
    d = read_json(path)
    if d.get("format") != "pento-stack":
        raise ValueError("Stack JSON is not a PentoStack project")
    if not d["pieces"]:
        raise ValueError("That PentoStack project has no pieces")
    low = min(c[1] for p in d["pieces"] for c in p["cells"])
    return [(p["piece"], [(x, up - low, near) for x, up, near in p["cells"]]) for p in d["pieces"]]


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


# ------------------------------------------------------------------ TEXT AND STAGE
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


def s_hex(colour):
    """A colour from the panel as #rrggbb."""
    return "#" + "".join(f"{round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)):02x}"
                         for c in colour[:3])


def add_text(st, camera):
    s, reel = st.s, REELS[st.reel]
    title = (s.title or reel["ja" if s.language == "JA" else "en"]).replace("{star}", s.star).replace("|", "\n")
    y = HIGH / 2 - SAFE_MARGINS[2] / 120
    for name, body, size, gap in (("Mark", "PENTO LAB", 0.3, 0.3), ("Title", title, 1.0, 0)):
        if name == "Mark" and not s.mark:
            continue
        obj = words(st, name, body, size, camera, "CENTER", s_hex(s.text_colour))
        x0, x1, y0, y1 = box_of(st, obj)
        shrink = min(1, 5.6 / max(x1 - x0, 0.01))
        obj.scale = (shrink,) * 3
        obj.location = (-(x0 + x1) / 2 * shrink, y - y1 * shrink, -5)
        y -= (y1 - y0) * shrink + gap
    return y


def add_stage(st, colour, floor):
    """Curved paper backdrop and three soft lights."""
    s, scene = st.s, st.scene
    # the lights brighten it, so start darker to end up near the chosen colour
    colour = (*[c * 0.93 for c in colour[:3]], 1)
    mat, bsdf = new_material("OGP_backdrop", colour, 1.0)
    colour_input = bsdf.inputs["Base Color"]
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
        lines = [math_node("LESS_THAN", math_node("FRACT", math_node("MULTIPLY", split.outputs[i], SIZE[i] / 60)), 0.045)
                 for i in (0, 1)]
        mix = nodes.new("ShaderNodeMixRGB")
        links.new(math_node("MAXIMUM", *lines), mix.inputs[0])
        mix.inputs[1].default_value = colour
        mix.inputs[2].default_value = (colour[0] * 0.72, colour[1] * 0.78, colour[2] * 0.9, 1)
        links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        colour_input = mix.inputs[1]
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
    world = scene.world = scene.world or bpy.data.worlds.new("Reel_World")
    if world.node_tree is None:
        world.use_nodes = True
    ground = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if ground:
        ground.inputs["Color"].default_value = (0.8, 0.8, 0.82, 1)
        ground.inputs["Strength"].default_value = 0.75  # Eevee has less bounced light than Cycles
    return mat, colour_input


def add_camera(st, tilt):
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.sensor_fit, cam.ortho_scale, cam.clip_end = "ORTHO", "VERTICAL", HIGH, 300
    camera = st.add(bpy.data.objects.new("Camera", cam), None,
                    Vector((0, -math.cos(tilt), math.sin(tilt))) * 80)
    camera.rotation_euler = (math.pi / 2 - tilt, 0, 0)
    st.scene.camera = camera
    # the guide: an outline that you see while working but that never renders
    left, right, top, bottom = (v / 120 for v in SAFE_MARGINS)
    x0, x1, y0, y1 = left - WIDE / 2, WIDE / 2 - right, bottom - HIGH / 2, HIGH / 2 - top
    mesh = bpy.data.meshes.new("Safe area")
    mesh.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1), (1, 2), (2, 3), (3, 0)], [])
    guide = st.add(bpy.data.objects.new("Safe area", mesh), camera, (0, 0, -4))
    guide.hide_render = True
    return camera


def tint_backdrop(st, mat, socket):
    """Fade the backdrop to a pale tint of whoever is on stage."""
    if not st.tints:
        return
    path = f'nodes["{socket.node.name}"].inputs[{list(socket.node.inputs).index(socket)}].default_value'
    first = st.tints[0]
    total = st.tints[-1][1] + 0.3
    for start, end, letter in st.tints + [(total, total, first[2])]:
        colour = rgba(COLOURS[letter])
        socket.default_value = (*[(c + (1 - c) * 0.55) * 0.93 for c in colour[:3]], 1)
        for when in {start, end}:
            mat.node_tree.keyframe_insert(path, frame=st.clock.frame(when))


def render_settings(st):
    scene, s = st.scene, st.s
    r = scene.render
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    r.resolution_x, r.resolution_y, r.resolution_percentage = *SIZE, 100
    r.fps, r.fps_base = s.fps, 1
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = s.file_format, "RGB"
    r.image_settings.quality = 95
    r.image_settings.compression = 15
    r.filepath = os.path.join(s.out, st.reel, "frame_")  # Blender adds 0001, 0002, ...


# ------------------------------------------------------------------ COMPOSITOR
# What happens after each frame is rendered. Open the Compositing workspace to see it:
#
#   1 Render > 2 Glow > 3 Colour > 4 Vignette > 5 Final
#
# Select a node and press M to switch it off and on. That is the quickest way to learn
# what it does. Every slider can be changed; the 3D Viewport shows the result live.
def new_tree(scene):
    """An empty compositor for this scene, and its last node."""
    if hasattr(scene, "compositing_node_group"):  # Blender 5
        old = scene.compositing_node_group
        tree = bpy.data.node_groups.new(f"Compositor {scene.name}", "CompositorNodeTree")
        tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = tree
        if old and not old.users:
            bpy.data.node_groups.remove(old)
        return tree, tree.nodes.new("NodeGroupOutput")
    scene.use_nodes = True
    scene.node_tree.nodes.clear()
    return scene.node_tree, scene.node_tree.nodes.new("CompositorNodeComposite")


def tune(node, **values):
    """Set sliders by name. Some were options on the node itself in older versions."""
    for name, value in values.items():
        label = name.replace("_", " ")
        socket = next((i for i in node.inputs if i.name == label), None)
        if socket:
            socket.default_value = value
        elif hasattr(node, name.lower()):
            setattr(node, name.lower(), value)


def add_compositor(scene):
    tree, final = new_tree(scene)
    nodes, links = tree.nodes, tree.links

    def step(title, x, note, *kinds):
        """A labelled frame with its nodes inside, side by side or stacked."""
        frame = nodes.new("NodeFrame")
        frame.label, frame.use_custom_color, frame.color = f"{title}: {note}", True, (0.2, 0.26, 0.4)
        made = []
        for i, kind in enumerate(kinds):
            node = final if kind == "FINAL" else nodes.new(kind)
            node.location, node.parent = (x + i * 220, 0), frame
            made.append(node)
        return made

    layers, = step("1 Render", 0, "the frame from Eevee", "CompositorNodeRLayers")
    layers.scene = scene
    glow, = step("2 Glow", 330, "bright parts spill light", "CompositorNodeGlare")
    if hasattr(glow, "glare_type"):
        glow.glare_type = "BLOOM"
    tune(glow, Type="Bloom", Threshold=0.95, Strength=0.18, Size=0.45)
    colour, contrast = step("3 Colour", 660, "richer colour, more punch",
                            "CompositorNodeHueSat", "CompositorNodeBrightContrast")
    tune(colour, Saturation=1.12)
    tune(contrast, Contrast=1.5)
    mix_kind = "ShaderNodeMix" if hasattr(scene, "compositing_node_group") else "CompositorNodeMixRGB"
    mask, soft, darken = step("4 Vignette", 1210, "darker corners: an ellipse, blurred, multiplied on top",
                              "CompositorNodeEllipseMask", "CompositorNodeBlur", mix_kind)
    if "Size" in mask.inputs:
        mask.inputs["Size"].default_value = (0.75, 1.5)
    else:
        mask.width, mask.height = 0.75, 1.5
    try:  # one size socket for both directions, except in older versions
        soft.inputs["Size"].default_value = (420, 420)
    except (TypeError, ValueError):
        soft.size_x = soft.size_y = 420
        soft.inputs["Size"].default_value = 1
    darken.blend_type = "MULTIPLY"
    if mix_kind == "ShaderNodeMix":
        darken.data_type = "RGBA"
        amount, picture_in, mask_in = (next(i for i in darken.inputs if i.enabled and i.name == n)
                                       for n in ("Factor", "A", "B"))
        out = next(o for o in darken.outputs if o.enabled)
    else:
        amount, picture_in, mask_in = darken.inputs
        out = darken.outputs[0]
    amount.default_value = 0.16
    step("5 Final", 1980, "what gets saved", "FINAL")

    links.new(layers.outputs["Image"], glow.inputs["Image"])
    links.new(glow.outputs["Image"], colour.inputs["Image"])
    links.new(colour.outputs["Image"], contrast.inputs["Image"])
    links.new(contrast.outputs["Image"], picture_in)
    links.new(mask.outputs[0], soft.inputs["Image"])
    links.new(soft.outputs["Image"], mask_in)
    links.new(out, final.inputs[0])
    scene["pento_compositor"] = True


# ------------------------------------------------------------------ BUILD
def scene_name(reel):
    return f"Reel {reel}"


def build(reel, source):
    """Fill the scene for this reel. Returns the scene."""
    data_folder(source)  # complain before anything is cleared
    scene = bpy.data.scenes.get(scene_name(reel)) or bpy.data.scenes.new(scene_name(reel))
    s = scene.pento_reels
    if s != source:  # each scene remembers the settings it was built with
        for name in source.bl_rna.properties.keys():
            if name not in ("rna_type", "name", "reel"):
                setattr(s, name, getattr(source, name))
    s.reel = reel
    old = [o.data for o in scene.collection.all_objects if o.data]
    actions = [o.animation_data.action for o in scene.collection.all_objects
               if o.animation_data and o.animation_data.action]
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove([d for d in set(old + actions) if d.users == 0])

    info = REELS[reel]
    tilt = math.radians(info["tilt"])
    st = Studio(scene, s)
    st.reel, st.clock, st.tints, st.loops = reel, Clock(s), [], False

    def loop(seconds):
        """The last frame would equal the first, so leave it out."""
        st.clock.frame(seconds)
        st.loops = True

    st.loop = loop
    animate = ART[reel](st)
    set_clay(s.clay)
    camera = add_camera(st, tilt)
    left, right, bottom, top = ART_SPACE
    if s.show_text:
        top = min(top, add_text(st, camera) - 0.45)
    floor = fit_art(st, (left, right, bottom, top), info["turn"], tilt)
    # far enough to be out of the picture, in the art's own units
    st.far = HIGH / st.art.scale.x * 0.85
    st.rest = {o: o.location.copy() for o in scene.collection.objects}
    animate()
    mat, socket = add_stage(st, (*s.backdrop, 1) if s.own_backdrop else rgba(info["backdrop"]), floor)
    tint_backdrop(st, mat, socket)
    render_settings(st)
    if not scene.get("pento_compositor"):
        add_compositor(scene)
    scene.frame_start, scene.frame_end = 1, st.clock.end - (1 if st.loops else 0)
    scene.frame_set(1)
    return scene


def show(context, scene):
    """Switch the window to this scene, looking through its camera with the compositor on."""
    if not context.window:
        return
    context.window.scene = scene
    for area in context.window.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.shading.type = "RENDERED"
            space.shading.use_compositor = "CAMERA"


# ------------------------------------------------------------------ PANEL
# newer versions want to be told that "//" (next to the .blend) is fine
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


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


class PentoReelSettings(bpy.types.PropertyGroup):
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    out: bpy.props.StringProperty(name="Frames folder", subtype="DIR_PATH", **RELATIVE, default="//reels/")
    reel: bpy.props.EnumProperty(name="Reel", items=[(k, v["label"], "") for k, v in REELS.items()])
    fps: bpy.props.IntProperty(name="Frames per second", default=30, min=12, max=60)
    speed: bpy.props.FloatProperty(name="Speed", default=1, min=0.4, max=2.5, description="2 is twice as fast")
    file_format: bpy.props.EnumProperty(name="Save as", items=[("PNG", "PNG", ""), ("JPEG", "JPEG", "")])
    resume: bpy.props.BoolProperty(name="Skip frames already saved",
                                   description="Continue a render that was stopped. Turn off after changing anything")
    language: bpy.props.EnumProperty(name="Language", items=[("EN", "English", ""), ("JA", "日本語", "")])
    show_text: bpy.props.BoolProperty(name="Show text", default=True)
    title: bpy.props.StringProperty(name="Title", description="Empty uses the reel's own title. | starts a new line")
    font: bpy.props.StringProperty(name="Font file", subtype="FILE_PATH", **RELATIVE, description="A .ttf or .otf file")
    text_colour: bpy.props.FloatVectorProperty(name="Text colour", subtype="COLOR", size=3, min=0, max=1,
                                               default=rgba(INK)[:3])
    mark: bpy.props.BoolProperty(name="Small PENTO LAB", default=True)
    grid: bpy.props.BoolProperty(name="Notebook grid", default=True)
    own_backdrop: bpy.props.BoolProperty(name="Use my background colour")
    backdrop: bpy.props.FloatVectorProperty(name="Background", subtype="COLOR", size=3, min=0, max=1,
                                            default=rgba("#FBFAF5")[:3])
    letters: bpy.props.BoolProperty(name="Letter stamps", default=True)
    clay: bpy.props.FloatProperty(name="Clay texture", default=0.5, min=0, max=1,
                                  update=lambda s, context: set_clay(s.clay))
    star: bpy.props.EnumProperty(name="Featured character", items=[(k, k, "") for k in SHAPES], default="X")
    star_prop: bpy.props.BoolProperty(name="With prop")
    cast: bpy.props.StringProperty(name="Cast", default="FILNPTUVWXYZ", description="Who appears, in this order")
    colour_change: bpy.props.BoolProperty(name="Background follows the character", default=True)
    solution: bpy.props.IntProperty(name="Solution", default=1, min=1, max=2339)
    how_many: bpy.props.IntProperty(name="How many solutions", default=4, min=2, max=12)
    picture: bpy.props.EnumProperty(name="Picture", items=[(k, k.title(), "") for k in PICTURES])
    figure_file: bpy.props.StringProperty(name="PentoFigure JSON", subtype="FILE_PATH", **RELATIVE)
    stack_file: bpy.props.StringProperty(name="PentoStack JSON", subtype="FILE_PATH", **RELATIVE)


# which settings matter to which reel
OPTIONS = {"solve": ("solution", "star"), "meet": ("cast", "colour_change"), "spin": ("star", "star_prop"),
           "stack": ("stack_file",), "picture": ("picture", "figure_file"), "shuffle": ("solution", "how_many")}


class PENTO_OT_reel_build(bpy.types.Operator):
    bl_idname = "pento_reels.build"
    bl_label = "Build (replaces manual changes in this reel's scene)"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if scene_name(context.scene.pento_reels.reel) in bpy.data.scenes:
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        s = context.scene.pento_reels
        try:
            scene = build(s.reel, s)
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            self.report({"ERROR"}, f"Pento Reels: {err}")
            return {"CANCELLED"}
        show(context, scene)
        self.report({"INFO"}, f"{scene.frame_end} frames, {scene.frame_end / s.fps:.1f} seconds")
        return {"FINISHED"}


class PENTO_OT_reel_compositor(bpy.types.Operator):
    bl_idname = "pento_reels.compositor"
    bl_label = "Reset compositor"
    bl_description = "Put this scene's Compositor nodes back to how they started"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if not context.scene.name.startswith("Reel "):
            self.report({"ERROR"}, "Build a reel first")
            return {"CANCELLED"}
        add_compositor(context.scene)
        return {"FINISHED"}


class PENTO_OT_reel_render(bpy.types.Operator):
    bl_idname = "pento_reels.render"
    bl_label = "Render frames"
    bl_description = "Saves every frame of this scene as it is now, without rebuilding. Esc stops it"

    def execute(self, context):
        scene = context.scene
        if not scene.name.startswith("Reel ") or not scene.camera:
            self.report({"ERROR"}, "Build a reel first")
            return {"CANCELLED"}
        if scene.render.filepath.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a frames folder and build again")
            return {"CANCELLED"}
        scene.render.use_overwrite = not scene.pento_reels.resume
        folder = os.path.dirname(bpy.path.abspath(scene.render.filepath))
        extra = [f for f in (os.listdir(folder) if os.path.isdir(folder) else [])
                 if f.startswith("frame_") and f[6:].split(".")[0].isdigit()
                 and int(f[6:].split(".")[0]) > scene.frame_end]
        if extra:  # they would end up in the video
            self.report({"WARNING"}, f"{len(extra)} older frames after {scene.frame_end} are still in {folder}")
        if bpy.app.background:
            bpy.ops.render.render(animation=True)
        else:
            bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
        return {"FINISHED"}


class PENTO_PT_reels(bpy.types.Panel):
    bl_label = "Pento Lab reels"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Reels"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_reels

        def props(*names):
            for name in names:
                layout.prop(s, name)

        props("repo", "out")
        layout.separator()
        props("reel", *OPTIONS[s.reel], "fps", "speed")
        layout.separator()
        props("show_text")
        if s.show_text:
            props("language", "title", "font", "text_colour", "mark")
        layout.separator()
        props("grid", "own_backdrop")
        if s.own_backdrop:
            props("backdrop")
        props("letters", "clay")
        layout.separator()
        layout.operator("pento_reels.build", text="Build this reel")
        layout.operator("pento_reels.compositor")
        layout.separator()
        props("file_format", "resume")
        layout.operator("pento_reels.render")


CLASSES = (PentoReelSettings, PENTO_OT_reel_build, PENTO_OT_reel_compositor, PENTO_OT_reel_render, PENTO_PT_reels)


def register():
    if hasattr(bpy.types.Scene, "pento_reels"):
        del bpy.types.Scene.pento_reels
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_reels = bpy.props.PointerProperty(type=PentoReelSettings)


if __name__ == "__main__":
    register()
    if not bpy.context.scene.pento_reels.repo:
        bpy.context.scene.pento_reels.repo = guess_repo()