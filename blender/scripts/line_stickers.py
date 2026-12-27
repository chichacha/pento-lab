"""
Pento Lab: LINE stickers from your characters, for Blender (written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Stickers" tab.
2. Set "Repo folder" to your pento-lab folder. Choose Japanese or English. Build all stickers.
3. Every sticker is its own Scene (scene menu, top right). Change anything you like:
     the words        click the text, press Tab, type
     the pose         click "Pose" (or F, X...) in the Outliner, then R or G
4. "Save all stickers" renders every scene as it is now, adds the white edge, and makes a ZIP
   with 01.png, 02.png ... main.png and tab.png.

Only Build replaces your changes. Save never does.
"""
import math
import os
import zipfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME: YOUR STICKERS
# LINE accepts sets of 8, 16, 24, 32 or 40.
# who:   the letters, side by side
# pose:  roll (lean sideways), turn (look aside), bow (lean forward), in degrees
# extra: HEART HEARTS ZZZ QUESTION EXCLAIM STAR STARS SWEAT NOTE, or nothing
# prop:  True brings the prop they own
# hug:   True puts the second one into the first one's gap. X's arm fits U exactly!
STICKERS = [
    dict(who="N", ja="了解！", en="Got it!", roll=-8, extra="EXCLAIM"),
    dict(who="P", ja="ありがとう", en="Thank you", turn=-14, extra="HEART", prop=True),
    dict(who="U", ja="ぎゅー", en="Hug!", extra="HEARTS"),
    dict(who="I", ja="ごめんね", en="Sorry...", roll=28, extra="SWEAT"),
    dict(who="W", ja="おつかれさま", en="Good work", turn=-14, extra="STAR"),
    dict(who="Z", ja="おやすみ", en="Good night", roll=10, extra="ZZZ"),
    dict(who="L", ja="あとちょっと！", en="Almost there!", roll=-8, extra="STAR"),
    dict(who="Y", ja="寄り道中〜", en="Taking a detour", turn=-20, extra="NOTE", prop=True),
    dict(who="X", ja="ここにいるよ", en="I'm right here", turn=14),
    dict(who="F", ja="どれにしよう？", en="Hmm, which one?", roll=12, extra="QUESTION"),
    dict(who="T", ja="集合！", en="Line up!", extra="EXCLAIM", prop=True),
    dict(who="V", ja="落ち着く〜", en="So cozy", turn=12, extra="NOTE"),
    dict(who="I", ja="ひとやすみ", en="Taking a rest", roll=90, extra="ZZZ"),
    dict(who="UX", ja="大好き", en="Love you", extra="HEARTS", hug=True),
    dict(who="F", ja="おめでとう！", en="Congrats!", roll=-14, extra="STARS"),
    dict(who="TUZ", ja="いってらっしゃい", en="Have a good day!"),
    # ---- 17 to 32. Delete from here down to "]" for a set of 16.
    dict(who="L", ja="おはよう", en="Good morning", turn=12, extra="STAR"),
    dict(who="Y", ja="ただいま", en="I'm home", roll=8, extra="NOTE"),
    dict(who="U", ja="おかえり", en="Welcome home", turn=-14, extra="HEART"),
    dict(who="N", ja="いいね！", en="Nice!", roll=12, extra="STAR"),
    dict(who="L", ja="すごい！", en="Wow!", roll=12, extra="STARS"),
    dict(who="W", ja="がんばって！", en="You can do it!", roll=-8, extra="EXCLAIM"),
    dict(who="P", ja="お誕生日おめでとう", en="Happy birthday", extra="STARS", prop=True),
    dict(who="F", ja="やったー！", en="Yay!", roll=22, extra="STARS"),
    dict(who="I", ja="うーん…", en="Hmm...", roll=-14, extra="QUESTION"),
    dict(who="T", ja="ちょっと待って", en="Wait a moment", turn=-16, extra="SWEAT"),
    dict(who="Y", ja="遅れます", en="Running late", roll=-18, extra="SWEAT"),
    dict(who="X", ja="ひみつ", en="It's a secret", turn=180, extra="HEART"),        # his second face!
    dict(who="V", ja="おまかせ！", en="Leave it to me!", turn=165, extra="EXCLAIM"),  # her cape
    dict(who="Z", ja="会いたいな", en="Miss you", turn=14, extra="HEART"),
    dict(who="F", ja="いま行く！", en="On my way!", turn=180, roll=-14, extra="NOTE"),  # her wings
    dict(who="FY", ja="なかよし", en="Best friends", extra="HEARTS"),
]
MAIN = dict(who="UX", extra="HEART", hug=True)  # the big picture in the shop
TAB = dict(who="X", cube=True)        # the tiny one in the chat keyboard: just a face
SIZES = {"sticker": (370, 320), "main": (240, 240), "tab": (96, 74)}
EDGE = 5  # white edge in pixels, so stickers show up on dark backgrounds too

COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")
INK, WHITE, PINK, STEEL, LEAD = "#22356F", "#FFFFFF", "#FF6F91", "#B9C3D6", "#3A3A48"
GOLD, SKY = "#F5C542", "#6FC4EE"
LIBRARY = "PentoOGP_Library"  # shared with the thumbnail and reel scripts


# ------------------------------------------------------------------ BUILDING BLOCKS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def material(hex_colour):
    """A matt colour with a slightly handmade surface, like the characters."""
    name = f"Prop_{hex_colour}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color = rgba(hex_colour)
    bsdf.inputs["Roughness"].default_value = 0.35 if hex_colour == STEEL else 0.85
    if hex_colour not in (STEEL, INK, WHITE):
        coords, noise, bump = (nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "TexNoise", "Bump"))
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 5, 5
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.4, 0.06
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


class Builder:
    """Collects simple parts into one mesh. x is right, z is up, and the front faces -y."""

    def __init__(self):
        self.bm, self.colours = bmesh.new(), []
        self.place = Matrix()  # moves everything added after it is set

    def merge(self, part, colour, smooth):
        """Add a small bmesh to the prop in one colour."""
        if colour not in self.colours:
            self.colours.append(colour)
        for face in part.faces:
            face.material_index, face.smooth = self.colours.index(colour), smooth
        part.transform(self.place)
        mesh = bpy.data.meshes.new("part")
        part.to_mesh(mesh)
        part.free()
        self.bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)

    def curve(self, curve, colour, y=0.0, smooth=False, move=(0, 0)):
        """Turn a flat curve or text into mesh, standing up."""
        obj = bpy.data.objects.new("curve", curve)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
        part = bmesh.new()
        part.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
        bmesh.ops.transform(part, verts=part.verts,
                            matrix=Matrix.Translation((move[0], y, move[1])) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        self.merge(part, colour, smooth)

    def box(self, size, centre, colour, soft=0.05):
        part = bmesh.new()
        bmesh.ops.create_cube(part, size=1)
        bmesh.ops.transform(part, matrix=Matrix.Diagonal((*size, 1)), verts=part.verts)
        if soft:
            bmesh.ops.bevel(part, geom=part.edges[:], offset=soft, segments=3, profile=0.5, affect="EDGES")
        bmesh.ops.translate(part, vec=centre, verts=part.verts)
        self.merge(part, colour, False)

    def ball(self, size, centre, colour):
        part = bmesh.new()
        bmesh.ops.create_uvsphere(part, u_segments=20, v_segments=12, radius=0.5)
        bmesh.ops.transform(part, matrix=Matrix.Diagonal((*size, 1)), verts=part.verts)
        bmesh.ops.translate(part, vec=centre, verts=part.verts)
        self.merge(part, colour, True)

    def rod(self, start, end, radius, colour, end_radius=None, sides=20):
        """A cylinder between two points, or a cone if end_radius is different."""
        start, end = Vector(start), Vector(end)
        part = bmesh.new()
        bmesh.ops.create_cone(part, cap_ends=True, segments=sides, radius1=radius,
                              radius2=radius if end_radius is None else end_radius, depth=(end - start).length)
        turn = (end - start).to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(part, matrix=Matrix.Translation((start + end) / 2) @ turn, verts=part.verts)
        self.merge(part, colour, sides > 8)

    def plate(self, loops, thick, colour, soft=0.04):
        """A flat shape with holes: the first loop is the outline, the others are cut out."""
        curve = bpy.data.curves.new("plate", "CURVE")
        curve.dimensions, curve.fill_mode = "2D", "BOTH"
        curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.offset = thick / 2 - soft, soft, 2, -soft
        for loop in loops:
            spline = curve.splines.new("POLY")
            spline.points.add(len(loop) - 1)
            for point, (x, z) in zip(spline.points, loop):
                point.co = (x, z, 0, 1)
            spline.use_cyclic_u = True
        self.curve(curve, colour)

    def tube(self, points, radius, colour):
        curve = bpy.data.curves.new("tube", "CURVE")
        curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", radius, 4, True
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for point, (x, y, z) in zip(spline.points, points):
            point.co = (x, z, -y, 1)  # the curve is stood up afterwards
        self.curve(curve, colour, smooth=True)


    def finish(self, name, on_floor=True):
        if on_floor:
            low = min(v.co.z for v in self.bm.verts)
            bmesh.ops.translate(self.bm, vec=(0, 0, -low), verts=self.bm.verts)
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for colour in self.colours:
            mesh.materials.append(material(colour))
        return bpy.data.objects.new(name, mesh)


# ------------------------------------------------------------------ THE MODELS FOLDER
def data_folder(s):
    """Accepts the repo folder, its data folder or the models folder."""
    start = bpy.path.abspath(s.repo) if s.repo else ""
    for folder in (start, os.path.join(start, "data"), os.path.dirname(start.rstrip("/\\"))):
        if folder and os.path.isfile(os.path.join(folder, "models", "kit.glb")):
            return folder
    raise ValueError("Set Repo folder to your pento-lab folder (data/models/kit.glb was not found)")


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
        return colour.startswith("PC_#") and colour[3:10].upper() in (darker(COLOURS[letter], 0.22), darker(COLOURS[letter], 0.2199))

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


def darker(hex_colour, amount):
    h = hex_colour.lstrip("#")
    return "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - amount)):02X}" for i in (0, 2, 4))


# ------------------------------------------------------------------ LITTLE EXTRAS
def heart(b, x, z, k):
    points = [(x + k * 0.034 * 16 * math.sin(a) ** 3,
               z + k * 0.034 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)))
              for a in (math.tau * i / 48 for i in range(48))]
    b.plate([points[::-1]], 0.3 * k, PINK, 0.09 * k)


def star(b, x, z, k):
    points = [(x + r * k * math.cos(a), z + r * k * math.sin(a)) for r, a in
              ((0.62 if i % 2 == 0 else 0.3, math.pi / 2 + math.tau * i / 10) for i in range(10))]
    b.plate([points], 0.3 * k, GOLD, 0.06 * k)


def letters(b, body, x, z, size, colour):
    curve = bpy.data.curves.new("extra", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y = body, size, "CENTER", "CENTER"
    curve.extrude, curve.offset, curve.resolution_u = 0.1, size * 0.035, 6
    b.curve(curve, colour, move=(x, z))


def draw_extra(b, kind):
    """Drawn around (0, 0), about one and a half units across."""
    if kind == "HEART":
        heart(b, 0, 0, 1.2)
    elif kind == "HEARTS":
        heart(b, -0.25, -0.2, 1.1)
        heart(b, 0.5, 0.6, 0.65)
    elif kind == "STAR":
        star(b, 0, 0, 1.2)
    elif kind == "STARS":
        star(b, -0.2, 0.1, 1.1)
        star(b, 0.6, 0.75, 0.6)
        star(b, 0.55, -0.65, 0.5)
    elif kind == "ZZZ":
        for i, size in enumerate((0.75, 1.0, 1.3)):
            letters(b, "z", -0.55 + i * 0.5, -0.45 + i * 0.45, size, INK)
    elif kind in ("QUESTION", "EXCLAIM"):
        letters(b, "?" if kind == "QUESTION" else "!", 0, 0, 2.1, PINK)
    elif kind == "SWEAT":
        for x, z, k in ((-0.2, 0, 1), (0.4, 0.45, 0.65)):
            b.ball((0.5 * k, 0.4 * k, 0.55 * k), (x, 0, z), SKY)
            b.rod((x, 0, z + 0.1 * k), (x, 0, z + 0.65 * k), 0.23 * k, SKY, 0.01)
    elif kind == "NOTE":
        for x in (-0.35, 0.4):
            b.ball((0.45, 0.25, 0.34), (x - 0.14, 0, -0.45 + (x > 0) * 0.12), INK)
            b.rod((x + 0.04, 0, -0.45 + (x > 0) * 0.12), (x + 0.04, 0, 0.5 + (x > 0) * 0.12), 0.05, INK)
        b.rod((-0.31, 0, 0.47), (0.44, 0, 0.59), 0.1, INK)


# ------------------------------------------------------------------ BUILD ONE STICKER
def scene_name(number):
    return f"Sticker {number:02d}" if isinstance(number, int) else f"Sticker {number}"


def points_under(st, top):
    """Every corner under an object, as (right, up) in the picture."""
    layer = st.scene.view_layers[0]
    layer.update()
    return [(p.x, p.z) for o in top.children_recursive if o.type == "MESH"
            for p in (o.matrix_world @ v.co for v in o.data.vertices)]


def box_around(points):
    xs, zs = [p[0] for p in points], [p[1] for p in points]
    return min(xs), max(xs), min(zs), max(zs)


def build(number, card, kind, source):
    data_folder(source)  # complain before anything is cleared
    name = scene_name(number)
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj)
    s = scene.pento_stickers
    if s != source:
        for key in source.bl_rna.properties.keys():
            if key not in ("rna_type", "name"):
                setattr(s, key, getattr(source, key))
    pixels = SIZES[kind]
    high = 10.0  # the picture is 10 units tall
    wide = high * pixels[0] / pixels[1]
    unit = high / pixels[1]
    margin = (11 + EDGE if kind == "sticker" else 3 + EDGE * (kind == "main") + 2) * unit
    left, right, bottom, top = -wide / 2 + margin, wide / 2 - margin, -high / 2 + margin, high / 2 - margin

    st = Studio(scene, s)
    st.art.name = "Pose"
    # ---- the words, along the bottom
    words = card.get("ja" if s.language == "JA" else "en", "") if kind == "sticker" else ""
    if words and s.show_words:
        curve = bpy.data.curves.new("Words", "FONT")
        curve.body, curve.size, curve.align_x = words, 2.1, "CENTER"
        if s.font:
            curve.font = bpy.data.fonts.load(bpy.path.abspath(s.font), check_existing=True)
        else:
            curve.offset = 0.055  # Blender's own font is thin, so make it bolder
        curve.materials.append(flat_ink(darker(COLOURS[card["who"][0]], 0.62)))
        text = st.add(bpy.data.objects.new("Words", curve), None)
        text.rotation_euler.x = math.pi / 2
        layer = scene.view_layers[0]
        layer.update()
        corners = [Vector(c) for c in text.evaluated_get(layer.depsgraph).bound_box]
        x0, x1 = min(c.x for c in corners), max(c.x for c in corners)
        y0, y1 = min(c.y for c in corners), max(c.y for c in corners)
        k = min(1, (right - left) / (x1 - x0))
        text.scale = (k,) * 3
        text.location = (-(x0 + x1) / 2 * k, -20, bottom - y0 * k)
        text.visible_shadow = False
        bottom += (y1 - y0) * k + 0.35

    # ---- the characters
    x = 0.0
    if card.get("cube"):
        kit = st.model("kit")
        letter = card["who"][0]
        handle = st.empty(letter, st.art)
        for part in ("cube", "face"):
            st.copy(kit[f"{part}_{letter}"], handle, letter).location = (0, 0, 0)
        handle.rotation_euler.z = math.radians(-14)
    elif card.get("hug"):
        for up, letter in enumerate(card["who"][:2]):
            st.character(letter, (0, 0, up))
    else:
        for letter in card["who"]:
            handle = st.character(letter, prop=card.get("prop", False))
            x0, x1, _, _ = box_around(points_under(st, handle))
            handle.location.x = x - x0
            x += x1 - x0 + 0.25
        for handle in list(st.art.children):
            handle.location.x -= (x - 0.25) / 2
    st.art.rotation_euler = [math.radians(a) for a in (card.get("bow", 0) + 6, card.get("roll", 0), card.get("turn", 0))]

    # ---- fit them in, leaving a corner for the extra
    extra = card.get("extra")
    x0, x1, z0, z1 = box_around(points_under(st, st.art))
    room = (right - left) - (2.0 if extra else 0)
    k = min(room / (x1 - x0), (top - bottom) / (z1 - z0))
    st.art.scale = (k,) * 3
    centre = (left + right - (1.3 if extra else 0)) / 2
    st.art.location = (centre - k * (x0 + x1) / 2, 0, (top + bottom) / 2 - k * (z0 + z1) / 2)
    if extra:
        builder = Builder()
        draw_extra(builder, extra)
        obj = st.add(builder.finish("Extra", False), None)
        obj.location = (min(right - 1.0, centre + k * (x1 - x0) / 2 + 0.75), -4, min(top - 1.15, (top + bottom) / 2 + k * (z1 - z0) / 2 - 0.7))
        obj.visible_shadow = False

    # ---- camera, light and settings
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale = "ORTHO", max(wide, high)
    camera = st.add(bpy.data.objects.new("Camera", cam), None, (0, -60, 0))
    camera.rotation_euler.x = math.pi / 2
    scene.camera = camera
    for label, energy, turn in (("Sun", 2.3, (50, 0, -35)), ("Fill", 0.7, (70, 0, 45))):
        light = bpy.data.lights.new(label, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(25), (1, 0.97, 0.93)
        st.add(bpy.data.objects.new(label, light), None, (-8, -8, 8)).rotation_euler = [math.radians(a) for a in turn]
    world = scene.world = scene.world or bpy.data.worlds.new("Sticker_World")
    if world.node_tree is None:
        world.use_nodes = True
    sky = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if sky:
        sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.85, 0.85, 0.87, 1), 0.8
    r = scene.render
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 64
    r.resolution_x, r.resolution_y = pixels
    r.resolution_percentage = 100
    r.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.image_settings.color_depth = "8"
    scene.frame_start = scene.frame_end = 1
    return scene


def flat_ink(hex_colour):
    """A colour that ignores the lights, for words."""
    name = f"Sticker_ink_{hex_colour}"
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0, 0, 0, 1), 1
        bsdf.inputs["Specular IOR Level"].default_value = 0
        bsdf.inputs["Emission Color"].default_value = mat.diffuse_color = rgba(hex_colour)
        bsdf.inputs["Emission Strength"].default_value = 1
    return mat


# ------------------------------------------------------------------ SAVE
def add_edge(path, width):
    """A white edge around everything that is not transparent."""
    image = bpy.data.images.load(path, check_existing=False)
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    pixels = pixels.reshape(h, w, 4)
    solid = pixels[..., 3]
    padded = np.pad(solid, width)
    spread = np.zeros_like(solid)
    for dy in range(-width, width + 1):
        for dx in range(-width, width + 1):
            if dx * dx + dy * dy <= width * width + 1:
                spread = np.maximum(spread, padded[width + dy:width + dy + h, width + dx:width + dx + w])
    alpha = solid + spread * (1 - solid)
    colour = (pixels[..., :3] * solid[..., None] + (spread * (1 - solid))[..., None]) / np.maximum(alpha, 1e-6)[..., None]
    result = np.dstack([np.where(alpha[..., None] > 0, colour, 1), alpha]).astype(np.float32)
    new = bpy.data.images.new("sticker", w, h, alpha=True)
    new.pixels.foreach_set(result.ravel())
    new.file_format, new.filepath_raw = "PNG", path
    new.save()
    bpy.data.images.remove(new)


def save(scene, folder):
    label = scene.name.split(" ", 1)[1]
    path = os.path.join(folder, f"{label}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    if label != "tab":
        add_edge(path, EDGE)
    return path


# ------------------------------------------------------------------ PANEL
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


def sticker_items():
    return [(str(i + 1), f"{i + 1:02d}  {c['who']}  {c.get('ja', '')} / {c.get('en', '')}", "") for i, c in enumerate(STICKERS)]


class PentoStickerSettings(bpy.types.PropertyGroup):
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    out: bpy.props.StringProperty(name="Sticker folder", subtype="DIR_PATH", default="//stickers/", **RELATIVE)
    language: bpy.props.EnumProperty(name="Words", items=[("JA", "日本語", ""), ("EN", "English", "")])
    show_words: bpy.props.BoolProperty(name="Show words", default=True)
    font: bpy.props.StringProperty(name="Font file", subtype="FILE_PATH", description="A .ttf or .otf file", **RELATIVE)
    letters: bpy.props.BoolProperty(name="Letter stamps", default=False)
    one: bpy.props.EnumProperty(name="Sticker", items=sticker_items())


class PENTO_OT_sticker_build(bpy.types.Operator):
    bl_idname = "pento_stickers.build"
    bl_label = "Build (replaces manual changes in the stickers it builds)"
    bl_options = {"REGISTER", "UNDO"}
    every: bpy.props.BoolProperty()

    def invoke(self, context, event):
        names = [scene_name(i + 1) for i in range(len(STICKERS))] if self.every else [scene_name(int(context.scene.pento_stickers.one))]
        if any(n in bpy.data.scenes for n in names):
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        s = context.scene.pento_stickers
        number = int(s.one)
        try:
            if self.every:
                scenes = [build(i + 1, card, "sticker", s) for i, card in enumerate(STICKERS)]
                build("main", MAIN, "main", s)
                build("tab", TAB, "tab", s)
            else:
                scenes = [build(number, STICKERS[number - 1], "sticker", s)]
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            self.report({"ERROR"}, f"Pento Stickers: {err}")
            return {"CANCELLED"}
        if context.window:
            context.window.scene = scenes[0]
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.type = "RENDERED"
        return {"FINISHED"}


class PENTO_OT_sticker_save(bpy.types.Operator):
    bl_idname = "pento_stickers.save"
    bl_label = "Save stickers"
    bl_description = "Renders the scenes exactly as they are now. Blender pauses while it works"
    every: bpy.props.BoolProperty()

    def execute(self, context):
        s = context.scene.pento_stickers
        if s.out.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a sticker folder")
            return {"CANCELLED"}
        wanted = [scene_name(i + 1) for i in range(len(STICKERS))] + [scene_name("main"), scene_name("tab")]
        if self.every:
            missing = [n for n in wanted if n not in bpy.data.scenes]
            if missing:
                self.report({"ERROR"}, f"Build all stickers first. Missing: {', '.join(missing[:4])}")
                return {"CANCELLED"}
            scenes = [bpy.data.scenes[n] for n in wanted]
        elif context.scene.name in wanted:
            scenes = [context.scene]
        else:
            self.report({"ERROR"}, "Open one of the sticker scenes first")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.out)
        os.makedirs(folder, exist_ok=True)
        paths = [save(scene, folder) for scene in scenes]
        if self.every:
            with zipfile.ZipFile(os.path.join(folder, "line_stickers.zip"), "w", zipfile.ZIP_DEFLATED) as pack:
                for path in paths:
                    pack.write(path, os.path.basename(path))
            if len(STICKERS) not in (8, 16, 24, 32, 40):
                self.report({"WARNING"}, f"You have {len(STICKERS)} stickers. LINE wants 8, 16, 24, 32 or 40")
        self.report({"INFO"}, f"Saved {len(paths)} pictures to {folder}")
        return {"FINISHED"}


class PENTO_PT_stickers(bpy.types.Panel):
    bl_label = "LINE stickers"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Stickers"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_stickers
        for name in ("repo", "out", "show_words", "language", "font", "letters"):
            layout.prop(s, name)
        layout.operator("pento_stickers.build", text="Build all stickers").every = True
        layout.separator()
        layout.prop(s, "one")
        layout.operator("pento_stickers.build", text="Build just this one").every = False
        layout.separator()
        layout.operator("pento_stickers.save", text="Save the one I'm looking at").every = False
        layout.operator("pento_stickers.save", text="Save all stickers + ZIP").every = True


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


CLASSES = (PentoStickerSettings, PENTO_OT_sticker_build, PENTO_OT_sticker_save, PENTO_PT_stickers)


def register():
    if hasattr(bpy.types.Scene, "pento_stickers"):
        del bpy.types.Scene.pento_stickers
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_stickers = bpy.props.PointerProperty(type=PentoStickerSettings)


if __name__ == "__main__":
    register()
    if not bpy.context.scene.pento_stickers.repo:
        bpy.context.scene.pento_stickers.repo = guess_repo()