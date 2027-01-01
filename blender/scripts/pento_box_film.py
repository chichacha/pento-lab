"""
Pento Lab: "Who will this box become?" - a widescreen film for YouTube and the website
(Blender 4.5 LTS to 5.3, Eevee, 1920 x 1080, about two minutes)

A box without a lid has five sides, so when it opens flat it is a pentomino.
Mike the die shows box after box, and each one opens up and becomes a friend.

1. Save your .blend first. Then Scripting tab > Open > Run Script.
2. In the 3D Viewport press N, and click the "Pento Box" tab.
3. Check "Repo folder" (the pento-lab folder, with index.html in it). Press "Build the film".
4. Press Space to watch it. Then "Test pictures" for a quick look at how it renders.
5. "Render the film" saves one picture per frame. You can stop with Esc and continue later.
6. "Make the video" joins the pictures into one MP4 (with your music, if you chose a file).
7. "Build the thumbnail" makes a separate scene for YouTube's cover picture, rendered with Cycles.
   Move things as you like, then "Render the thumbnail".

The two Build buttons only ever replace their own scenes, "Box film" and "Box thumbnail".
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME
# What the film says: (Japanese, English). "|" is a line break.
WORDS = {
    "title": ("この はこ、ひらくと だあれ？", "Who will this box become?"),
    "again": ("つぎの はこは、だあれ？", "Same box. Who's next?"),
    "more": ("こんどは 5つ！ だれかな？", "Five more! Who are they?"),
    "can't": ("まっすぐおじさんも なれるかな？", "Can Uncle Straight be a box?"),
    "lids": ("あれ？　ふたが ふたつ！", "Oops! Two lids!"),
    "who": ("はこに なれるのは、だあれ？", "Who can be a box?"),
    "count": ("かぞえて みよう！", "Let's count them!"),
    "eight": ("この 8人は、はこに なれる！", "These eight can be a box!"),
    "four": ("この 4人は、かべが かさなっちゃう！", "These four can't: two sides overlap!"),
    "thumbnail": ("このはこ|だあれ？", "Who's in|the box?"),
    "sign 8": ("はこに なれる 8人", "Can be a box"),
    "sign 4": ("なれない 4人", "Can't be a box"),
    "paper": ("かみで つくって みよう！", "Try it with paper!"),
}
NAMES = {
    "X": ("まんなかおじさん", "Uncle Center"), "T": ("しきりやおばさん", "Auntie Tidy"),
    "L": ("のびのびちゃん", "Little Reach"), "W": ("こつこつおばさん", "Auntie Step"),
    "Z": ("つなぎおばさん", "Auntie Link"), "N": ("ずらしくん", "Nudge"),
    "F": ("くねくねちゃん", "Little Fidget"), "Y": ("はみだしくん", "Little Detour"),
    "I": ("まっすぐおじさん", "Uncle Straight"),
}
INK = "#22356f"
PAPER = "#F3E3C8"      # the outside of every box
BACKDROP = {"X": "#BFE3F5", "T": "#FBD3E4", "L": "#C4E3D3", "more": "#B4CDEB", "I": "#D3C6EC", "end": "#BFE3F5"}
FPS = 24
THINK = 5.0            # seconds to guess, before Mike counts 3, 2, 1
GAP = 17               # how far apart the scenes of the film stand on the long stage

# The same cells as data/characters.json: [column, row from the top].
CELLS = {
    "F": [(1, 0), (2, 0), (0, 1), (1, 1), (1, 2)], "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)], "N": [(1, 0), (1, 1), (0, 2), (1, 2), (0, 3)],
    "T": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)], "W": [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)],
    "X": [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)], "Y": [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)],
    "Z": [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)],
}
FACE = {"F": (1, 0), "I": (0, 0), "L": (0, 0), "N": (1, 0), "T": (1, 0), "W": (0, 0), "X": (1, 1),
        "Y": (1, 0), "Z": (1, 0)}

SCENE, COVER = "Box film", "Box thumbnail"
LIBRARY = "PentoBox_Library"
SIDE, THICK = 0.985, 0.06   # one square of a box, and how thick its walls are
SLIM = 0.01                # how flat the cubes are before they puff up


# ------------------------------------------------------------------ COLOURS
def rgba(hex_colour, pale=0.0):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v + (1 - v) * pale for v in c]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def material(name, colour, glow=False):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.95
    mat.diffuse_color = colour
    if glow:  # flat colour that ignores the lights, for the words
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
        bsdf.inputs["Specular IOR Level"].default_value = 0
        bsdf.inputs["Emission Color"].default_value = colour
        bsdf.inputs["Emission Strength"].default_value = 1
    else:
        bsdf.inputs["Base Color"].default_value = colour
    return mat


# ------------------------------------------------------------------ KEYFRAMES
def curves_of(owner):
    """The animation curves of an object, in any Blender version."""
    action = owner.animation_data.action
    if hasattr(action, "layers"):  # Blender 4.4 and later
        slot = owner.animation_data.action_slot
        return [c for layer in action.layers for strip in layer.strips
                for bag in strip.channelbags if bag.slot == slot for c in bag.fcurves]
    return list(action.fcurves)


def frame_at(seconds):
    return 1 + round(seconds * FPS)


def key(obj, path, seconds, value, ease="SINE", way="EASE_IN_OUT"):
    """One keyframe. ease and way describe the move from here to the next keyframe,
    the same choices as pressing T and Ctrl E in the Graph Editor."""
    setattr(obj, path, value)
    frame = frame_at(seconds)
    obj.keyframe_insert(path, frame=frame)
    for curve in curves_of(obj):
        if curve.data_path == path:
            for point in curve.keyframe_points:
                if abs(point.co.x - frame) < 0.01:
                    point.interpolation, point.easing = ease, way


def appear(objects, hidden_at, shown_at):
    """Hidden from one moment, shown from another (both in the viewport and in the render)."""
    for obj in objects:
        for when, hidden in sorted(((hidden_at, True), (shown_at, False))):
            obj.hide_render = obj.hide_viewport = hidden
            for path in ("hide_render", "hide_viewport"):
                obj.keyframe_insert(path, frame=frame_at(when))


def squash(obj, land, amount=0.16, size=1.0):
    for when, a in ((land - 0.04, 0), (land + 0.08, amount), (land + 0.3, 0)):
        key(obj, "scale", when, (size * (1 + a / 2), size * (1 + a / 2), size * (1 - a)))


def leap(obj, start, a, b, height, length=0.6, size=1.0, amount=0.14):
    """A jump from a to b with a squash on landing."""
    a, b = Vector(a), Vector(b)
    key(obj, "location", start, a, "QUAD", "EASE_OUT")
    key(obj, "location", start + length / 2, (a + b) / 2 + Vector((0, 0, height)), "QUAD", "EASE_IN")
    key(obj, "location", start + length, b)
    squash(obj, start + length, amount, size)


def wiggle(obj, start, degrees=6, times=3, beat=0.13):
    """Rock from side to side, for something that is standing up."""
    for i in range(times * 2 + 1):
        lean = (degrees if i % 2 else -degrees) if 0 < i < times * 2 else 0
        key(obj, "rotation_euler", start + i * beat, (0, math.radians(lean), 0))


# ------------------------------------------------------------------ THE STUDIO
class Film:
    """The scene being built, and the models it uses."""

    def __init__(self, scene, settings):
        self.scene, self.s = scene, settings
        self.data = data_folder(settings)
        self.models, self.end = {}, 0.0
        self.marks = []

    def add(self, obj, parent=None, loc=(0, 0, 0)):
        self.scene.collection.objects.link(obj)
        obj.parent, obj.location = parent, loc
        return obj

    def empty(self, name, parent=None, loc=(0, 0, 0)):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_size = 0.3
        return self.add(obj, parent, loc)

    def model(self, path):
        """Import a .glb once and keep it in a hidden library. Gives back its top objects."""
        if path in self.models:
            return self.models[path]
        col = bpy.data.collections.get(LIBRARY) or bpy.data.collections.new(LIBRARY)
        col.use_fake_user = True
        full = os.path.join(self.data, path)
        stamp = f"{full}|{os.path.getmtime(full)}"
        found = [o for o in col.objects if o.get("box_file") == stamp]
        if not found:
            window = bpy.context.window
            current = window.scene if window else None
            before, scenes = set(bpy.data.objects), set(bpy.data.scenes)
            groups = set(bpy.data.collections)
            bpy.ops.import_scene.gltf(filepath=full)
            found = [o for o in bpy.data.objects if o not in before]
            for obj in found:
                for other in list(obj.users_collection):
                    other.objects.unlink(obj)
                col.objects.link(obj)
                obj["box_file"] = stamp
            if window:
                window.scene = current
            for extra in [c for c in bpy.data.scenes if c not in scenes]:
                bpy.data.scenes.remove(extra)
            for extra in [c for c in bpy.data.collections if c not in groups and not c.all_objects]:
                bpy.data.collections.remove(extra)
        self.models[path] = found
        return found

    def copy(self, source, parent):
        """A linked copy of an object and everything under it."""
        obj = source.copy()
        obj.animation_data_clear()
        self.scene.collection.objects.link(obj)
        obj.parent = parent
        for child in [o for o in source.children if o.name in bpy.data.collections[LIBRARY].objects]:
            self.copy(child, obj)
        return obj

    def parts(self, letter):
        """The five cubes of a character, and everything else (face, glasses, letters...)."""
        body = next(o for o in self.model(f"models/{letter}.glb") if not o.parent and o.name.startswith("body"))
        top = list(body.children)
        cubes = [o for o in top if o.type == "MESH" and all(abs(d - 0.96) < 0.02 for d in mesh_size(o))]
        return cubes, [o for o in top if o not in cubes]

    def tool(self, name, loc, height):
        """A prop from data/props-models, standing on the floor and as tall as you say."""
        place = self.empty(name.title(), None, loc)
        inside = self.empty(f"{name.title()} size", place)
        found = [o for o in self.model(f"props-models/{name}.glb")]

        def where(obj):
            return (where(obj.parent) if obj.parent else Matrix()) @ obj.matrix_basis
        corners = [where(o) @ Vector(c) for o in found if o.type == "MESH" for c in o.bound_box]
        low, high = [Vector([pick(p[i] for p in corners) for i in range(3)]) for pick in (min, max)]
        for obj in [o for o in found if not o.parent]:
            self.copy(obj, inside)
        size = height / (high.z - low.z)
        inside.scale = (size,) * 3
        inside.location = -size * Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
        return place

    def slab(self, name, size, mat, parent, loc):
        x, y, z = (v / 2 for v in size)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)], [],
                         [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mesh.materials.append(mat)
        obj = self.add(bpy.data.objects.new(name, mesh), parent, loc)
        bevel = obj.modifiers.new("Soft edge", "BEVEL")
        bevel.width, bevel.segments = min(size) * 0.42, 3
        return obj


def mesh_size(obj):
    points = [v.co for v in obj.data.vertices]
    return [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]


def data_folder(s):
    start = bpy.path.abspath(s.repo) if s.repo else ""
    for folder in (start, os.path.join(start, "data")):
        if folder and os.path.isfile(os.path.join(folder, "models", "kit.glb")):
            return folder
    raise ValueError("Set Repo folder to your pento-lab folder (data/models/kit.glb was not found)")


# ------------------------------------------------------------------ A BOX THAT BECOMES A FRIEND
class Friend:
    """A box whose five sides are the five squares of a character.

    It is built standing up, like the character in the website's .glb: x is left and right,
    z is up, and the face looks towards -y. "Stand" lays it on its back, so that the open box
    sits on the floor and its bottom is one of the five squares.
    """

    def __init__(self, film, letter, x, y=0.0, body=True):
        self.film, self.letter = film, letter
        cells = CELLS[letter]
        rows, cols = max(r for _, r in cells) + 1, max(c for c, _ in cells) + 1
        self.spot = {c: Vector((c[0] - (cols - 1) / 2, 0, rows - c[1] - 0.5)) for c in cells}
        self.bottom, self.rows = self.find_bottom(cells), rows
        middle = self.spot[self.bottom]
        # lying down, "up" in the character becomes "away from the camera"
        self.lying = Vector((x, y - middle.z, 0.5))
        self.centre = Vector((x, y - middle.z + rows / 2, 0))  # the middle of the shape on the floor
        self.standing = Vector((x, y, 0))
        self.stand = film.empty(f"{letter} Stand", None, self.lying)
        self.stand.rotation_euler = (-math.pi / 2, 0, 0)
        self.hinges, self.sides = [], []
        self.make_box()
        if body:
            self.make_body()

    def neighbours(self, cell):
        c, r = cell
        return [n for n in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)) if n in self.spot]

    def find_bottom(self, cells):
        """Roll a die over the squares to see which side of the box each one becomes.
        The bottom is the square across from the side that is missing."""
        across = dict(zip("DUNSEW", "UDSNWE"))
        sides, queue = {cells[0]: ("D", "N", "E")}, [cells[0]]
        for cell in queue:
            down, north, east = sides[cell]
            steps = {(1, 0): (east, north, across[down]), (-1, 0): (across[east], north, down),
                     (0, -1): (north, across[down], east), (0, 1): (across[north], down, east)}
            for (dc, dr), turned in steps.items():
                n = (cell[0] + dc, cell[1] + dr)
                if n in cells and n not in sides:
                    sides[n] = turned
                    queue.append(n)
        missing = set("DUNSEW") - {side[0] for side in sides.values()}
        if len(missing) > 1:  # not a box: start from the middle
            return cells[2]
        return next(c for c, side in sides.items() if side[0] == across[min(missing)])

    def make_box(self):
        inside = Vector((0, 0.5 - THICK, 0))  # the coloured inside of the walls: hinges sit here
        colour = self.film.parts(self.letter)[0][0].data.materials[0]
        paper = material(f"Box paper {PAPER}", rgba(PAPER))

        def wall(cell, parent, offset):
            outer, inner = THICK * 0.7, THICK * 0.34
            self.sides += [
                self.film.slab(f"{self.letter} paper", (SIDE, outer, SIDE), paper, parent,
                               offset + Vector((0, THICK - outer / 2, 0))),
                self.film.slab(f"{self.letter} inside", (SIDE - 0.03, inner, SIDE - 0.03), colour, parent,
                               offset + Vector((0, inner / 2, 0)))]

        root = self.film.empty(f"{self.letter} Box", self.stand, self.spot[self.bottom] + inside)
        wall(self.bottom, root, Vector())
        queue, seen = [(self.bottom, root, self.spot[self.bottom], 1)], {self.bottom}
        for cell, parent, origin, level in queue:
            for n in self.neighbours(cell):
                if n in seen:
                    continue
                seen.add(n)
                step = self.spot[n] - self.spot[cell]
                edge = self.spot[cell] + step / 2
                hinge = self.film.empty(f"{self.letter} Hinge", parent, edge - origin)
                # which way to turn so that this side folds up towards the open top
                folded = (math.copysign(math.pi / 2, step.z), 0, 0) if step.z else \
                         (0, 0, -math.copysign(math.pi / 2, step.x))
                self.hinges.append((hinge, folded, level))
                wall(n, hinge, self.spot[n] - edge)
                queue.append((n, hinge, edge, level + 1))

    def make_body(self):
        cubes, details = self.film.parts(self.letter)
        self.cubes = []
        for cube in cubes:
            # scaled from the back, so the flat square puffs up towards us
            holder = self.film.empty(f"{self.letter} Puff", self.stand, (cube.location.x, 0.5, cube.location.z))
            self.film.copy(cube, holder).location = (0, -0.5, 0)
            self.cubes.append(holder)
        centre = self.spot[FACE[self.letter]]
        self.details = self.film.empty(f"{self.letter} Face", self.stand, centre)
        for part in details:
            obj = self.film.copy(part, self.details)
            obj.location = part.location - centre

    # ---- what it can do, each at a time in seconds
    def start(self, closed=True):
        for hinge, folded, _ in self.hinges:
            key(hinge, "rotation_euler", 0, folded if closed else (0, 0, 0))
        for holder in self.cubes:
            key(holder, "scale", 0, (0.9, SLIM, 0.9), "CONSTANT")
        key(self.details, "scale", 0, (0.001,) * 3, "CONSTANT")
        key(self.stand, "location", 0, self.stand.location)
        key(self.stand, "scale", 0, (1, 1, 1))

    def drop(self, t):
        """Fall in from above and land with a bounce."""
        high = self.lying + Vector((0, 0, 9))
        key(self.stand, "location", 0, high, "CONSTANT")
        key(self.stand, "location", t, high, "QUAD", "EASE_IN")
        key(self.stand, "location", t + 0.55, self.lying, "QUAD", "EASE_OUT")
        key(self.stand, "location", t + 0.72, self.lying + Vector((0, 0, 0.35)), "QUAD", "EASE_IN")
        key(self.stand, "location", t + 0.89, self.lying)

    def knock(self, t):
        """Somebody is inside!"""
        base = self.lying
        for i, dx in enumerate((0, 0.07, -0.07, 0.05, -0.05, 0)):
            key(self.stand, "location", t + i * 0.08, base + Vector((dx, 0, 0.04 if dx else 0)))

    def open(self, t, length=0.9):
        """The sides fall open, the ones next to the floor first."""
        for hinge, folded, level in self.hinges:
            start = t + (level - 1) * 0.22
            key(hinge, "rotation_euler", start, folded, "QUAD", "EASE_IN")
            key(hinge, "rotation_euler", start + length * 0.6, (0, 0, 0), "QUAD", "EASE_OUT")
            key(hinge, "rotation_euler", start + length * 0.76, [a * 0.09 for a in folded], "QUAD", "EASE_IN")
            key(hinge, "rotation_euler", start + length * 0.92, (0, 0, 0))

    def wake(self, t):
        """Puff up, show the face, and jump to its feet."""
        appear([c for holder in self.cubes for c in holder.children], 0, t)  # no peeking before this
        appear(self.details.children_recursive, 0, t + 0.3)
        appear(self.sides, t + 0.5, 0)
        for holder in self.cubes:
            key(holder, "scale", t, (1, THICK, 1), "BACK", "EASE_OUT")
            key(holder, "scale", t + 0.5, (1, 1, 1))
        for side in self.sides:
            key(side, "scale", t, (1, 1, 1))
            key(side, "scale", t + 0.12, (0.85, 0.5, 0.85))
        key(self.details, "scale", t + 0.3, (0.001,) * 3, "BACK", "EASE_OUT")
        key(self.details, "scale", t + 0.75, (1, 1, 1))
        up = t + 1.15
        key(self.stand, "rotation_euler", up, (-math.pi / 2, 0, 0))
        key(self.stand, "rotation_euler", up + 0.6, (0, 0, 0))
        leap(self.stand, up, self.lying, self.standing, 1.5, 0.7)
        return up + 0.7

    def hooray(self, t, height=0.8):
        leap(self.stand, t, self.standing, self.standing, height, 0.5)

    def leave(self, t):
        """Off the stage, once the camera has gone."""
        key(self.stand, "scale", t - 0.05, (1, 1, 1), "CONSTANT")
        key(self.stand, "scale", t, (0.001,) * 3)

    def wave(self, t, degrees=7):
        wiggle(self.stand, t, degrees, 2, 0.22)


class Mike:
    """The host: the white die, with a rose for a microphone."""

    def __init__(self, film, loc, size=0.72):
        # remembered here, because Blender moves animated objects back to the current frame
        self.size, self.place, self.facing = size, tuple(loc), (0, 0, 0)
        die = next(o for o in film.model("props-models/dice.glb") if o.type == "MESH" and any(
            c.type == "MESH" for c in o.children))
        self.body = film.empty("Mike", None, loc)
        obj = self.die = film.copy(die, self.body)
        obj.rotation_mode = "XYZ"
        obj.location, obj.rotation_euler = (0, 0, 0), (0, 0, 0)
        self.body.scale = (size,) * 3
        self.look(0, 22)
        key(self.body, "location", 0, self.place)
        key(self.body, "scale", 0, (size,) * 3)

    def look(self, t, degrees, tip=0):
        """0 looks at the camera, 50 looks at whoever is on the right. tip leans over."""
        self.facing = (0, math.radians(tip), math.radians(degrees))
        key(self.body, "rotation_euler", t, self.facing)

    def turn(self, t, degrees, tip=0, length=0.35):
        key(self.body, "rotation_euler", t, self.facing)
        self.look(t + length, degrees, tip)

    def travel(self, t, to, length=1.2):
        """Hop along with the camera to the next place."""
        key(self.body, "location", t, self.place)
        key(self.body, "location", t + length, to)
        self.place = tuple(to)
        for i in range(3):
            start = t + i * length / 3
            key(self.die, "location", start, (0, 0, 0), "QUAD", "EASE_OUT")
            key(self.die, "location", start + length / 6, (0, 0, 0.7), "QUAD", "EASE_IN")
        key(self.die, "location", t + length, (0, 0, 0))
        squash(self.body, t + length, size=self.size)

    def jump(self, t, height=0.6):
        leap(self.body, t, self.place, self.place, height, 0.5, self.size)


# ------------------------------------------------------------------ STAGE, CAMERA AND WORDS
def add_stage(film, name="Box backdrop", colour="#ffffff"):
    mat = material(name, rgba(colour))
    bend = [(9 + 9 * math.sin(a), 9 - 9 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(25))]
    profile = [(-60, 0)] + bend + [(18, 90)]
    mesh = bpy.data.meshes.new("Backdrop")
    mesh.from_pydata([(x, y, z) for y, z in profile for x in (-80, GAP * 5 + 80)], [],
                     [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(profile) - 1)])
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.materials.append(mat)
    film.add(bpy.data.objects.new("Backdrop", mesh))
    for name, energy, rot in (("Sun", 2.0, (42, 0, -38)), ("Fill", 0.5, (68, 0, 48))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(14), (1.0, 0.96, 0.91)
        film.add(bpy.data.objects.new(name, light), None, (-3, -6, 9)).rotation_euler = [math.radians(a) for a in rot]
    world = film.scene.world = bpy.data.worlds.new("Box film world")
    if world.node_tree is None:
        world.use_nodes = True
    ground = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    ground.inputs["Color"].default_value = (0.82, 0.82, 0.86, 1)
    ground.inputs["Strength"].default_value = 0.6
    return mat


def tint(mat, t, name):
    """The backdrop takes a pale tint of whoever is on stage."""
    socket = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    if t > 0:  # hold the last colour until now, then fade
        socket.keyframe_insert("default_value", frame=frame_at(t - 0.6))
    socket.default_value = rgba(BACKDROP[name], 0.1)
    socket.keyframe_insert("default_value", frame=frame_at(t))


class Camera:
    """Looks at a point on the stage from a distance, a little from above."""

    def __init__(self, film):
        cam = bpy.data.cameras.new("Camera")
        cam.lens, cam.clip_end = 50, 400
        self.target = film.empty("Camera target")
        self.obj = film.add(bpy.data.objects.new("Camera", cam), self.target)
        film.scene.camera = self.obj

    def at(self, t, point, distance, above=24):
        """Be here at this time. Two in a row with the same values hold still."""
        key(self.target, "location", t, point)
        key(self.target, "rotation_euler", t, (math.radians(90 - above), 0, 0))
        key(self.obj, "location", t, (0, 0, distance))


def portrait(friend, x):
    """Where the camera stands for a whole friend, with room for the name below."""
    half = (friend.rows + 0.7) / 1.38
    return (x - 0.4, 0, half * 0.48), half / 0.2025


def font_file(s):
    if s.font:
        return bpy.path.abspath(s.font)
    for path in ("/System/Library/Fonts/ヒラギノ丸ゴ ProN W4.ttc", "C:/Windows/Fonts/meiryob.ttc"):
        if os.path.isfile(path):
            return path
    return ""  # Blender's own font also has Japanese letters


# in the picture: 0, 0 is the middle, 3.6 is the right edge and 2 is the top
PLACES = {"top": (0, 1.48, 0.44), "bottom": (0, -1.5, 0.33), "right": (2.35, -0.55, 1.2), "low": (0, -1.65, 0.95)}


def say(film, camera, t, until, words, place="top"):
    """Words pinned to the camera. They pop in at t, and out again at until.
    place is a name from PLACES, or (left-right, up-down, size)."""
    language = film.s.language
    number = isinstance(words[0], str) and words[0].isdigit()
    if language == "NONE" and not number:
        return
    ja, en = (w.replace("|", "\n") for w in words)
    lines = {"JA": [(ja, 1)], "EN": [(en, 1)], "BOTH": [(ja, 1), (en, 0.62)], "NONE": [(ja, 1)]}[language]
    if number:
        lines = lines[:1]
    across, height, size = PLACES.get(place, place)
    near = 0.35  # close to the camera, so that the floor never covers them
    holder = film.empty(f"Words {lines[0][0][:12]}", camera.obj, (across * near, height * near, -10 * near))
    write(film, holder, lines, size * near)
    pop(holder, t, until)


def write(film, holder, lines, size):
    y = 0.0
    for body, part in lines:
        curve = bpy.data.curves.new("Words", "FONT")
        curve.body, curve.size, curve.align_x = body, size * part, "CENTER"
        path = font_file(film.s)
        if path:
            curve.font = bpy.data.fonts.load(path, check_existing=True)
        curve.offset = size * part * 0.022  # a little bolder
        curve.materials.append(material("Box words", rgba(INK), glow=True))
        obj = film.add(bpy.data.objects.new("Words", curve), holder, (0, y, 0))
        obj.visible_shadow = False
        y -= size * 0.95


def pop(holder, t, until=None):
    """Pop in at t, and out again at until."""
    tiny, full = (0.001,) * 3, (1, 1, 1)
    key(holder, "scale", 0, tiny, "CONSTANT")
    key(holder, "scale", t, tiny, "BACK", "EASE_OUT")
    key(holder, "scale", t + 0.35, full)
    appear(holder.children_recursive, 0, t)
    if until:
        key(holder, "scale", until - 0.2, full, "QUAD", "EASE_IN")
        key(holder, "scale", until, tiny)
        appear(holder.children_recursive, until, t)


def guess(film, camera, mike, t, place="right"):
    """Time to think, and then 3, 2, 1. Gives back the time when the answer comes."""
    if THINK > 3.5:
        mike.jump(t + THINK - 1.6, 0.4)
    for i, number in enumerate("321"):
        start = t + THINK + i
        say(film, camera, start, start + 0.95, (number, number), place)
        mike.jump(start, 0.35)
    return t + THINK + 3


# ------------------------------------------------------------------ THE STORY
def one_box(film, camera, mike, backdrop, letter, x, t, question, first=False):
    """A box lands, Mike asks, it opens, and somebody stands up. Gives back the time it ends."""
    friend = Friend(film, letter, x)
    friend.start()
    host = Vector((x - 2.7, -0.9, 0))
    close = friend.centre + Vector((-0.7, 0, 0.3))
    near = 9 + friend.rows * 1.4
    whole, distance = portrait(friend, x)
    film.marks.append((t, f"Box: {letter}"))
    tint(backdrop, t + (0 if first else 0.9), letter)
    if first:
        camera.at(0, (x - 0.5, 0, 1.0), 10.5)
        t += 0.6
    else:
        friend.drop(t + 0.9)
        camera.at(t + 1.2, (x - 0.5, 0, 1.0), 10.5)
        mike.travel(t, host)
        t += 1.9
    answer = guess(film, camera, mike, t)
    say(film, camera, t, answer - 0.1, WORDS[question])
    mike.turn(t, 8)
    mike.jump(t + 0.3, 0.5)
    friend.knock(t + 1.3)
    mike.turn(t + 1.5, 52)
    friend.knock(t + 2.6)
    friend.knock(t + THINK - 0.9)
    camera.at(answer - 0.5, (x - 0.5, 0, 1.0), 10.5)
    t = answer
    friend.open(t)
    camera.at(t + 1.1, close, near, 44)
    camera.at(t + 2.9, close, near - 0.3, 46)
    up = friend.wake(t + 2.3)
    camera.at(up + 0.2, whole, distance, 14)
    say(film, camera, up + 0.1, up + 3.0, NAMES[letter], "bottom")
    friend.wave(up + 0.7)
    mike.jump(up + 0.4, 0.9)
    friend.hooray(up + 2.0)
    camera.at(up + 3.0, whole, distance * 0.97, 14)
    friend.leave(up + 4.2)
    return up + 3.0


def many_boxes(film, camera, mike, backdrop, x, t):
    """Five boxes that look just the same, and five different friends."""
    film.marks.append((t, "Five boxes"))
    tint(backdrop, t + 0.9, "more")
    spots = {"W": -6.7, "Z": -3.1, "N": 0.0, "F": 3.1, "Y": 6.2}
    friends = []
    for i, (letter, dx) in enumerate(spots.items()):
        friend = Friend(film, letter, x + dx)
        friend.start()
        friend.drop(t + 0.9 + i * 0.16)
        friends.append(friend)
    wide = (x - 1.5, 0.3, 1.5)
    camera.at(t + 1.2, wide, 27.5, 24)
    mike.travel(t, (x - 9.7, -0.6, 0))
    mike.turn(t + 2.2, 52)
    answer = guess(film, camera, mike, t + 2.6, "low")
    say(film, camera, t + 2.0, answer - 0.1, WORDS["more"])
    for i, friend in enumerate(friends):
        friend.knock(t + 2.6 + i * 0.12)
        friend.knock(t + 1.9 + THINK + i * 0.08)
    camera.at(answer - 0.2, wide, 27.5, 24)
    t = answer - 3.6
    camera.at(t + 5.0, (x - 1.5, 0.8, 0.8), 27.5, 48)
    up = 0
    for i, friend in enumerate(friends):
        friend.open(t + 3.6 + i * 0.22)
        up = friend.wake(t + 6.2 + i * 0.28)
    camera.at(t + 6.4, (x - 1.5, 0.8, 0.8), 27.5, 48)
    camera.at(up + 0.2, (x - 1.5, 0, 1.9), 27.5, 13)
    for i, friend in enumerate(friends):
        friend.hooray(up + 0.7 + i * 0.16)
    mike.jump(up + 1.0, 1.0)
    for friend in friends:
        friend.leave(up + 3.8)
    camera.at(up + 2.6, (x - 1.5, 0, 1.9), 27, 13)
    return up + 2.6


def not_a_box(film, camera, mike, backdrop, x, t):
    """Uncle Straight tries. His two ends both become the lid, and two sides stay open."""
    film.marks.append((t, "Two lids"))
    tint(backdrop, t + 0.9, "I")
    friend = Friend(film, "I", x)
    friend.start(closed=False)
    friend.drop(t + 0.9)
    view = (x - 0.3, 0.1, 0.5)
    camera.at(t + 1.2, view, 14, 36)
    mike.travel(t, (x - 2.7, -0.9, 0))
    mike.turn(t + 2.1, 50)
    fold = guess(film, camera, mike, t + 2.5)
    say(film, camera, t + 1.9, fold - 0.1, WORDS["can't"])
    t = fold - 3.5
    camera.at(t + 3.4, view, 14, 36)
    camera.at(t + 5.0, (x - 0.3, 0, 1.0), 11.5, 24)
    ends = 0
    for hinge, folded, level in friend.hinges:
        def part(amount):
            return [a * amount for a in folded]
        key(hinge, "rotation_euler", fold, (0, 0, 0))
        if level == 1:
            key(hinge, "rotation_euler", fold + 1.0, folded)
            key(hinge, "rotation_euler", fold + 4.4, folded, "QUAD", "EASE_IN")
            key(hinge, "rotation_euler", fold + 5.0, (0, 0, 0))
            continue
        # one end closes the lid, and the other one bumps into it, again and again
        rest = 0.97 if ends == 0 else 0.62
        ends += 1
        key(hinge, "rotation_euler", fold + 0.8, (0, 0, 0), "QUAD", "EASE_IN")
        key(hinge, "rotation_euler", fold + 1.7 + ends * 0.25, part(rest), "QUAD", "EASE_OUT")
        if rest < 0.9:
            for i in range(2):
                key(hinge, "rotation_euler", fold + 2.5 + i * 0.5, part(0.42), "QUAD", "EASE_IN")
                key(hinge, "rotation_euler", fold + 2.75 + i * 0.5, part(0.66), "QUAD", "EASE_OUT")
        key(hinge, "rotation_euler", fold + 4.1, part(rest), "QUAD", "EASE_IN")
        key(hinge, "rotation_euler", fold + 4.8, (0, 0, 0))
    say(film, camera, fold + 2.1, fold + 4.6, WORDS["lids"])
    mike.jump(fold + 2.3, 0.8)
    camera.at(fold + 4.0, (x - 0.3, 0, 1.0), 11.2, 24)
    up = friend.wake(fold + 5.2)
    whole, distance = portrait(friend, x)
    camera.at(up + 0.2, whole, distance, 12)
    say(film, camera, up + 0.1, up + 2.6, NAMES["I"], "bottom")
    friend.wave(up + 0.6, 4)
    camera.at(up + 2.6, whole, distance * 0.97, 12)
    friend.leave(up + 3.8)
    return up + 2.6


def everyone(film, camera, mike, backdrop, x, t):
    """Who can be a box? The eight on the left turn into boxes one by one, so we can count them.
    The four on the right are still standing: that is the answer."""
    film.marks.append((t, "Who can be a box?"))
    tint(backdrop, t + 0.9, "end")
    gap, aisle = 3.6, 1.6
    columns = [x + (i - 2.5) * gap + (aisle / 2 if i > 3 else -aisle / 2) for i in range(6)]
    for name, first, last, colour in (("Step 8", 0, 3, "#FFF3C9"), ("Step 4", 4, 5, "#E3E6F0")):
        wide = columns[last] - columns[first] + gap - 0.1
        step = film.slab(name, (wide, 3.2, 3.0), material(f"Box {name}", rgba(colour)), None,
                         ((columns[first] + columns[last]) / 2, 3.2, 1.5))
        step.modifiers[0].width = 0.25
    friends = {}
    for row, y, z in (("LNYFIP", 3.0, 3.0), ("XWZTUV", 0.0, 0.0)):
        for column, letter in zip(columns, row):
            friend = film.empty(f"{letter} Friend", None, (column, y, z))
            cubes, details = film.parts(letter)
            for part in cubes + details:
                film.copy(part, friend)
            key(friend, "scale", 0, (1, 1, 1))
            friends[letter] = (friend, (column, y, z))

    def hop(letter, when, height=0.9):
        friend, spot = friends[letter]
        leap(friend, when, spot, spot, height, 0.55)

    view = (x - 0.9, 0, 4.7)
    camera.at(t + 1.2, view, 42, 10)
    mike.travel(t, (columns[0] - 3.3, -1.2, 0))
    mike.turn(t + 1.5, 25)

    # 1. everybody is standing there: who can be a box?
    answer = guess(film, camera, mike, t + 2.2, "low")
    say(film, camera, t + 1.6, answer - 0.1, WORDS["who"])

    # 2. count the eight as they fold up into boxes
    film.marks.append((answer, "Count the eight"))
    beat, order = 0.9, "LNYFXWZT"
    done = answer + 0.4 + beat * len(order)
    back = done + 4.0
    four = back + 2.0
    end = four + 4.3
    say(film, camera, answer, done - 0.1, WORDS["count"])
    tiny = (0.001,) * 3
    for i, letter in enumerate(order):
        friend, (fx, fy, fz) = friends[letter]
        when = answer + 0.5 + i * beat
        key(friend, "scale", when, (1, 1, 1), "QUAD", "EASE_IN")
        key(friend, "scale", when + 0.22, tiny, "CONSTANT")
        key(friend, "scale", back, tiny, "BACK", "EASE_OUT")
        key(friend, "scale", back + 0.4, (1, 1, 1))
        place = film.empty(f"{letter} Small box", None, (fx, fy, fz))
        box = Friend(film, letter, 0, body=False)
        box.stand.parent = place
        middle = box.spot[box.bottom]
        box.stand.location = (-middle.x, -middle.z, 0.5)
        for hinge, folded, _ in box.hinges:
            hinge.rotation_euler = folded
        big = (1.5,) * 3
        number = film.empty(f"Number {i + 1}", place, (0, -0.2, 1.35))
        number.rotation_euler.x = math.radians(80)
        write(film, number, [(str(i + 1), 1)], 1.0)
        key(place, "scale", 0, tiny, "CONSTANT")
        key(place, "scale", when + 0.15, tiny, "BACK", "EASE_OUT")
        key(place, "scale", when + 0.5, big)
        key(place, "scale", back - 0.1, big, "QUAD", "EASE_IN")
        key(place, "scale", back + 0.1, tiny)
        appear(place.children_recursive, 0, when + 0.15)
        appear(place.children_recursive, back + 0.1, when + 0.15)
    mike.jump(done, 0.9)

    # 3. eight boxes, and four friends still standing
    say(film, camera, done, back + 1.6, WORDS["eight"])
    say(film, camera, done + 0.3, end, WORDS["sign 8"], (-0.82, -1.35, 0.3))
    for i, letter in enumerate(order):
        hop(letter, back + 0.6 + (i % 4) * 0.1)

    # 4. why the others can't
    film.marks.append((four, "The other four"))
    say(film, camera, four, four + 4.0, WORDS["four"])
    say(film, camera, four + 0.3, end, WORDS["sign 4"], (1.95, -1.35, 0.3))
    for i, letter in enumerate("IPUV"):
        wiggle(friends[letter][0], four + 0.6 + i * 0.15, 5, 3, 0.18)
    camera.at(four + 4.0, view, 42, 10)

    # 5. your turn. The last seconds are quiet: room for YouTube's end screen
    say(film, camera, end, end + 8.0, WORDS["paper"])
    mike.jump(end + 0.2, 1.2)
    film.marks.append((end, "Your turn"))
    for i, (name, across, height) in enumerate((("scissors", -1.5, 3.0), ("glue", 1.5, 2.3))):
        spot = (x + across, -7, 0)
        tool = film.tool(name, spot, height)
        pop(tool, end + 0.3 + i * 0.3)
        for beat in (1.6, 4.0):
            leap(tool, end + beat + i * 0.25, spot, spot, 0.7, 0.55)
    for row in ("LNYFIP", "XWZTUV"):
        for i, letter in enumerate(row):
            hop(letter, end + 0.9 + i * 0.12)
    camera.at(end + 7.9, view, 41.4, 10)
    return end + 7.9


def tell_story(film):
    backdrop = add_stage(film)
    camera = Camera(film)
    mike = Mike(film, (-2.7, -0.9, 0))
    t = one_box(film, camera, mike, backdrop, "X", 0, 0, "title", first=True)
    t = one_box(film, camera, mike, backdrop, "T", GAP, t, "again")
    t = one_box(film, camera, mike, backdrop, "L", GAP * 2, t, "again")
    t = many_boxes(film, camera, mike, backdrop, GAP * 3, t)
    t = not_a_box(film, camera, mike, backdrop, GAP * 4, t)
    return everyone(film, camera, mike, backdrop, GAP * 5 + 8, t)


# ------------------------------------------------------------------ BUILD AND RENDER
def fresh_scene(name, settings):
    """An empty scene with this name. It replaces only the one we built before."""
    old = bpy.data.scenes.get(name)
    scene = bpy.data.scenes.new(f"{name} (new)")
    for setting, value in settings_of(settings.id_data).items():
        setattr(scene.pento_box, setting, value)
    if bpy.context.window:
        bpy.context.window.scene = scene
    if old:
        for obj in list(old.collection.all_objects):
            bpy.data.objects.remove(obj)
        bpy.data.scenes.remove(old)
        backdrop = bpy.data.materials.get("Box backdrop" if name == SCENE else "Box cover")
        if backdrop:
            bpy.data.materials.remove(backdrop)
    scene.name = name
    return scene


def build(settings):
    data_folder(settings)  # complain before anything is replaced
    scene = fresh_scene(SCENE, settings)
    film = Film(scene, scene.pento_box)
    end = tell_story(film)
    scene.frame_start, scene.frame_end = 1, frame_at(end)
    for t, name in film.marks:
        scene.timeline_markers.new(name, frame=frame_at(t))
    render_settings(scene)
    scene.frame_set(1)
    return scene


def build_thumbnail(settings):
    """One still picture: Little Reach pops out of a box, and Mike asks who it is."""
    data_folder(settings)
    scene = fresh_scene(COVER, settings)
    film = Film(scene, scene.pento_box)
    add_stage(film, "Box cover", "#8FD3F4")
    for light in [o.data for o in scene.collection.objects if o.type == "LIGHT"]:
        light.energy *= 0.85
    camera = Camera(film)
    camera.target.location, camera.obj.location = (0, 0, 1.5), (0, 0, 9.2)
    camera.target.rotation_euler.x = math.radians(90 - 13)

    place = film.empty("Open box", None, (1.55, 0, 0))
    box = Friend(film, "X", 0, body=False)  # four walls round the bottom, like a flower
    box.stand.parent, middle = place, box.spot[box.bottom]
    box.stand.location = (-middle.x, -middle.z, 0.5)
    place.scale, place.rotation_euler.z = (1.2,) * 3, math.radians(-12)
    for hinge, folded, _ in box.hinges:  # the front stays up, and the others fall open
        front = folded[0] < 0
        hinge.rotation_euler = [a * (0.97 if front else 0.66) for a in folded]
    yellow = film.parts("L")[0][0].data.materials[0]
    for side in box.sides[1::2]:  # the insides
        side.data.materials[0] = yellow
    star = film.empty("Little Reach", place, (0, 0, -1.25 * 0.82))
    star.scale, star.rotation_euler.y = (0.82,) * 3, math.radians(5)
    cubes, details = film.parts("L")
    for part in cubes + details:  # only the top of Little Reach fits in the box
        low = part.location.z < 1.2 and part.location.length > 0
        if not low:
            film.copy(part, star).location.x += 0.5

    mike = Mike(film, (-1.9, -0.45, 0), 0.66)
    mike.body.animation_data_clear()
    mike.body.rotation_euler = (0, math.radians(-4), math.radians(30))

    near = 0.35
    ja, en = WORDS["thumbnail"]
    big = {"JA": ja, "BOTH": ja, "EN": en, "NONE": ""}[scene.pento_box.language].split("|")
    lines = [(big[0], 0.66), (big[1], 0.98)] if len(big) > 1 else [(big[0], 0.5)]
    if scene.pento_box.language == "BOTH":
        lines.append((en.replace("|", " "), 0.4))
    height = 1.86
    for body, size in lines:
        height -= size * 0.9
        # the words, and white copies in a ring behind them: a smooth white edge
        edge = [(math.cos(a) * size * 0.085, math.sin(a) * size * 0.085, -10.05 - i * 0.001, "#ffffff")
                for i, a in enumerate(math.tau * n / 24 for n in range(24))]
        for right, up, depth, colour in [(0, 0, -10, INK)] + edge:
            curve = bpy.data.curves.new("Words", "FONT")
            curve.body, curve.size, curve.align_x = body, size * near, "CENTER"
            if font_file(scene.pento_box):
                curve.font = bpy.data.fonts.load(font_file(scene.pento_box), check_existing=True)
            curve.bevel_depth, curve.bevel_resolution = size * near * 0.014, 2  # a little bolder
            curve.materials.append(material(f"Box words {colour}", rgba(colour), glow=True))
            words = film.add(bpy.data.objects.new("Words", curve), camera.obj, ((right - 1.72) * near, (height + up) * near, depth * near))
            words.visible_shadow = False
        height -= size * 0.18

    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 256, True
    gpu = bpy.context.preferences.addons.get("cycles")
    if gpu and gpu.preferences.compute_device_type != "NONE":
        scene.cycles.device = "GPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.quality = "JPEG", "RGB", 92
    r.filepath = os.path.join(scene.pento_box.out, "thumbnail.jpg")
    return scene


def settings_of(scene):
    s = scene.pento_box
    return {p.identifier: getattr(s, p.identifier) for p in s.bl_rna.properties
            if not p.is_readonly and p.identifier != "name"}


def render_settings(scene):
    r, s = scene.render, scene.pento_box
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.fps, r.fps_base = FPS, 1
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    r.image_settings.compression = 15
    r.use_overwrite = not s.resume
    r.filepath = os.path.join(s.out, "frames", "frame_")


def film_scene(operator):
    """The built scene, or a friendly error."""
    scene = bpy.data.scenes.get(SCENE)
    if not scene:
        operator.report({"ERROR"}, "Press Build the film first")
    elif scene.pento_box.out.startswith("//") and not bpy.data.filepath:
        operator.report({"ERROR"}, "Save your .blend first, so the pictures have a home")
    else:
        return scene
    return None


def frames_of(scene):
    folder = bpy.path.abspath(os.path.join(scene.pento_box.out, "frames"))
    names = [f"frame_{n:04d}.png" for n in range(scene.frame_start, scene.frame_end + 1)]
    return folder, [n for n in names if os.path.isfile(os.path.join(folder, n))], len(names)


def make_video(scene):
    """Join the rendered pictures into an MP4, with music if there is any."""
    s = scene.pento_box
    folder, names, _ = frames_of(scene)
    edit = bpy.data.scenes.new("Box film video")
    try:
        r = edit.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
        r.fps, r.fps_base = FPS, 1
        edit.view_settings.view_transform = "Standard"
        edit.frame_start, edit.frame_end = 1, len(names)
        editor = edit.sequence_editor_create()
        strips = editor.strips if hasattr(editor, "strips") else editor.sequences
        strip = strips.new_image("Film", os.path.join(folder, names[0]), 1, 1)
        for name in names[1:]:
            strip.elements.append(name)
        if hasattr(strip, "colorspace_settings"):
            strip.colorspace_settings.name = "sRGB"
        if s.music:
            strips.new_sound("Music", bpy.path.abspath(s.music), 2, 1)
        if hasattr(r.image_settings, "media_type"):
            r.image_settings.media_type = "VIDEO"
        r.image_settings.file_format = "FFMPEG"
        video = r.ffmpeg
        video.format, video.codec, video.constant_rate_factor = "MPEG4", "H264", "HIGH"
        video.ffmpeg_preset, video.gopsize = "GOOD", FPS
        if s.music:
            video.audio_codec, video.audio_bitrate = "AAC", 256
        path = os.path.join(bpy.path.abspath(s.out), "who-will-this-box-become.mp4")
        r.filepath, r.use_file_extension = path, False
        bpy.ops.render.render(animation=True, scene=edit.name)
    finally:
        bpy.data.scenes.remove(edit)
    return path


# ------------------------------------------------------------------ PANEL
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


class PentoBoxSettings(bpy.types.PropertyGroup):
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH",
                                   description="Your pento-lab folder, the one with index.html in it")
    out: bpy.props.StringProperty(name="Save in", subtype="DIR_PATH", default="//box_film/", **RELATIVE)
    language: bpy.props.EnumProperty(name="Words", default="BOTH", items=[
        ("BOTH", "Japanese + English", ""), ("JA", "Japanese", ""), ("EN", "English", ""),
        ("NONE", "No words", "For adding your own later")])
    font: bpy.props.StringProperty(name="Font", subtype="FILE_PATH", description="Empty: a round Japanese font")
    music: bpy.props.StringProperty(name="Music", subtype="FILE_PATH", description="Optional, used by Make the video")
    resume: bpy.props.BoolProperty(name="Skip pictures already saved", default=True,
                                   description="Continue where you stopped. Turn it off after changing the film")


class PENTO_OT_box_build(bpy.types.Operator):
    bl_idname = "pento_box.build"
    bl_label = "Build the film"
    bl_description = "Make the whole film in its own scene. Replaces the last one you built"

    def execute(self, context):
        try:
            scene = build(context.scene.pento_box)
        except ValueError as problem:
            self.report({"ERROR"}, str(problem))
            return {"CANCELLED"}
        for area in context.window.screen.areas if context.window else []:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.type = "MATERIAL"
        self.report({"INFO"}, f"Built {scene.frame_end} frames, {scene.frame_end / FPS:.0f} seconds. Press Space to play")
        return {"FINISHED"}


class PENTO_OT_box_test(bpy.types.Operator):
    bl_idname = "pento_box.test"
    bl_label = "Test pictures"
    bl_description = "Save 12 small pictures from the whole film, to check it before the long render"

    def execute(self, context):
        scene = film_scene(self)
        if not scene:
            return {"CANCELLED"}
        r, now = scene.render, scene.frame_current
        render_settings(scene)
        r.resolution_percentage, r.use_overwrite = 50, True
        folder = os.path.join(scene.pento_box.out, "test")
        for i in range(12):
            frame = round(scene.frame_end * (i + 0.5) / 12)
            scene.frame_set(frame)
            r.filepath = os.path.join(folder, f"test_{frame:04d}.png")
            bpy.ops.render.render(write_still=True, scene=scene.name)
        render_settings(scene)
        scene.frame_set(now)
        self.report({"INFO"}, f"Saved 12 pictures in {bpy.path.abspath(folder)}")
        return {"FINISHED"}


class PENTO_OT_box_render(bpy.types.Operator):
    bl_idname = "pento_box.render"
    bl_label = "Render the film"
    bl_description = "Save every frame as a picture. Esc stops it; press again to continue"

    def execute(self, context):
        scene = film_scene(self)
        if not scene:
            return {"CANCELLED"}
        render_settings(scene)
        if bpy.app.background:
            bpy.ops.render.render(animation=True, scene=scene.name)
        else:
            context.window.scene = scene
            bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
        return {"FINISHED"}


class PENTO_OT_box_video(bpy.types.Operator):
    bl_idname = "pento_box.video"
    bl_label = "Make the video"
    bl_description = "Join the rendered pictures into one MP4"

    def execute(self, context):
        scene = film_scene(self)
        if not scene:
            return {"CANCELLED"}
        _, names, total = frames_of(scene)
        if len(names) < total:
            self.report({"ERROR"}, f"{total - len(names)} of {total} pictures are still missing. Press Render the film")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Saved {make_video(scene)}")
        return {"FINISHED"}


class PENTO_OT_box_cover(bpy.types.Operator):
    bl_idname = "pento_box.cover"
    bl_label = "Build the thumbnail"
    bl_description = "Make the scene for YouTube's cover picture. Replaces the last one you built"

    def execute(self, context):
        try:
            build_thumbnail(context.scene.pento_box)
        except ValueError as problem:
            self.report({"ERROR"}, str(problem))
            return {"CANCELLED"}
        for area in context.window.screen.areas if context.window else []:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
        return {"FINISHED"}


class PENTO_OT_box_cover_render(bpy.types.Operator):
    bl_idname = "pento_box.cover_render"
    bl_label = "Render the thumbnail"
    bl_description = "Save the cover picture with Cycles, exactly as the scene is now"

    def execute(self, context):
        scene = bpy.data.scenes.get(COVER)
        if not scene:
            self.report({"ERROR"}, "Press Build the thumbnail first")
            return {"CANCELLED"}
        if scene.render.filepath.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save your .blend first, so the picture has a home")
            return {"CANCELLED"}
        bpy.ops.render.render(write_still=True, scene=scene.name)
        self.report({"INFO"}, f"Saved {bpy.path.abspath(scene.render.filepath)}")
        return {"FINISHED"}


class PENTO_PT_box(bpy.types.Panel):
    bl_label = "Who will this box become?"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Box"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_box
        for name in ("repo", "out", "language", "font"):
            layout.prop(s, name)
        layout.operator("pento_box.build", icon="CUBE")
        layout.separator()
        layout.operator("pento_box.test", icon="IMAGE_DATA")
        layout.separator()
        layout.prop(s, "resume")
        layout.operator("pento_box.render", icon="RENDER_ANIMATION")
        layout.separator()
        layout.prop(s, "music")
        layout.operator("pento_box.video", icon="FILE_MOVIE")
        layout.separator()
        layout.operator("pento_box.cover", icon="IMAGE_PLANE")
        layout.operator("pento_box.cover_render", icon="RENDER_STILL")


CLASSES = (PentoBoxSettings, PENTO_OT_box_build, PENTO_OT_box_test, PENTO_OT_box_render, PENTO_OT_box_video,
           PENTO_OT_box_cover, PENTO_OT_box_cover_render, PENTO_PT_box)


def register():
    if hasattr(bpy.types.Scene, "pento_box"):
        del bpy.types.Scene.pento_box
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_box = bpy.props.PointerProperty(type=PentoBoxSettings)


if __name__ == "__main__":
    register()
    if not bpy.context.scene.pento_box.repo:
        bpy.context.scene.pento_box.repo = guess_repo()
