"""
Pento Lab: printable fridge magnets of the twelve characters and their six flipped twins
(for Blender, written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Magnets" tab.
2. Set "Repo folder" to your pento-lab folder. Choose the paper and the size of one square.
3. Build the sheets. Each page is its own Scene. Move or change anything you like: to move
   a magnet, select its letter in the Outliner, and its cutting line comes along.
4. Save for printing. You get
     pento_magnets.pdf   print at 100 % ("actual size"), never "fit to page"
     cut_1.svg, ...      the cutting lines, in real millimetres, for a cutting machine

Safety: use flat, flexible magnet sheet. Do not glue small strong magnets on the back:
they are very dangerous if a child swallows them.

The 18 magnets are every five-square shape there is when nothing may be flipped over.
"""
import math
import os

import bpy
from mathutils import Vector

# ------------------------------------------------------------------ EDIT ME
BUBBLES = ["こんにちは！", "どこかな？", "あと1つ！", "できた！"]  # speech bubble magnets
LOGO = "PENTO LAB"
CUT = 0.3    # millimetres taken off every edge, so the last piece still slides in
BLEED = 1.5  # millimetres of extra colour outside the cut, in case the scissors slip
ROUND = 1.2  # millimetres of rounding on the corners
PAPERS = {"A4": (210, 297), "LETTER": (215.9, 279.4)}
COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")
SHAPES = {  # (column, row), row 0 is the top
    "F": [(1, 0), (2, 0), (0, 1), (1, 1), (1, 2)], "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)], "N": [(1, 0), (1, 1), (0, 2), (1, 2), (0, 3)],
    "P": [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], "T": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)],
    "U": [(0, 0), (2, 0), (0, 1), (1, 1), (2, 1)], "V": [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)],
    "W": [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)], "X": [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
    "Y": [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)], "Z": [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)],
}
FACE_ON = dict(U=3, V=2, X=2)  # these keep their face on this square of the list above, counted from 0
TWINS = "FLNPYZ"  # the others look the same in a mirror
INK, WHITE, PAPER = "#22356F", "#FFFFFF", "#F4F7FC"
LIBRARY = "PentoOGP_Library"  # shared with the other Pento Lab scripts


# ------------------------------------------------------------------ COLOUR
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def flat(hex_colour):
    """A colour that ignores the lights, so it prints exactly as chosen."""
    name = f"Magnet_{hex_colour}"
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

    def piece(self, letter, cells, taken=(), parent=None):
        """A puzzle piece from kit.glb. cells are (x, up, towards viewer), like PentoStack."""
        kit = self.model("kit")
        cells = [tuple(c) for c in cells]
        middle = [sum(c[i] for c in cells) / len(cells) for i in range(3)]
        blocked = set(taken) | set(cells)
        clear = [c for c in cells if (c[0], c[1], c[2] + 1) not in blocked]
        face = min(clear, key=lambda c: (-c[1], abs(c[0] - middle[0]), c[0])) if clear else None
        if letter in FACE_ON:
            face = cells[FACE_ON[letter]]
        handle = self.empty(letter, parent or self.art, (middle[0], -middle[2], middle[1] + 0.5))
        for cell in cells:
            x, up, near = (a - b for a, b in zip(cell, middle))
            cube = self.copy(kit[f"cube_{letter}"], handle, letter)
            cube.location = (x, -near, up)
            extra = "face" if cell == face else "letter"
            if extra == "face" or self.s.letters:
                self.copy(kit[f"{extra}_{letter}"], cube, letter).location = (0, 0, 0)
        return handle


def darker(hex_colour, amount):
    h = hex_colour.lstrip("#")
    return "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - amount)):02X}" for i in (0, 2, 4))


# ------------------------------------------------------------------ OUTLINES
def outline(cells):
    """The corners around a group of squares, in order, as (x, up). Each square is 1 x 1."""
    cells = set(cells)
    edges = {}
    for x, z in cells:  # keep the inside on the left
        for a, b, other in (((x, z), (x + 1, z), (x, z - 1)), ((x + 1, z), (x + 1, z + 1), (x + 1, z)),
                            ((x + 1, z + 1), (x, z + 1), (x, z + 1)), ((x, z + 1), (x, z), (x - 1, z))):
            if other not in cells:
                edges[a] = b
    start = min(edges)
    path = [start]
    while edges[path[-1]] != start:
        path.append(edges[path[-1]])
    # keep only the real corners
    return [p for i, p in enumerate(path)
            if (p[0] - path[i - 1][0]) * (path[(i + 1) % len(path)][1] - p[1])
            != (p[1] - path[i - 1][1]) * (path[(i + 1) % len(path)][0] - p[0])]


def grow(corners, amount):
    """Move every edge outwards (or inwards, if negative). Edges are level or upright."""
    result = []
    for i, p in enumerate(corners):
        before, after = corners[i - 1], corners[(i + 1) % len(corners)]
        shift = [0.0, 0.0]
        for a, b in ((before, p), (p, after)):
            dx, dz = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dz)
            shift[0] += dz / length * amount
            shift[1] -= dx / length * amount
        result.append((p[0] + shift[0], p[1] + shift[1]))
    return result


def soften(corners, radius, steps=6):
    """Round the corners off."""
    result = []
    for i, p in enumerate(corners):
        p, a, b = Vector(p), Vector(corners[i - 1]), Vector(corners[(i + 1) % len(corners)])
        r = min(radius, (a - p).length / 2.1, (b - p).length / 2.1)
        start, end = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        for k in range(steps + 1):
            t = k / steps
            result.append(tuple((1 - t) ** 2 * start + 2 * t * (1 - t) * p + t * t * end))
    return result


def sheet(st, name, points, colour, parent, depth):
    """A flat filled shape facing the camera. Larger depth is further back."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, (x, z) in zip(spline.points, points):
        point.co = (x, z, 0, 1)
    spline.use_cyclic_u = True
    curve.materials.append(flat(colour))
    obj = st.add(bpy.data.objects.new(name, curve), parent, (0, depth, 0))
    obj.rotation_euler.x = math.pi / 2
    return obj


def line(st, name, points, mm, colour, parent, depth, closed=True):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", mm / st.s.square / 2, 0
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, (x, z) in zip(spline.points, points):
        point.co = (x, 0, z, 1)
    spline.use_cyclic_u = closed
    curve.materials.append(flat(colour))
    return st.add(bpy.data.objects.new(name, curve), parent, (0, depth, 0))


def words(st, body, size, colour, parent, place, room=None):
    curve = bpy.data.curves.new("Words", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y = body, size, "CENTER", "CENTER"
    if st.s.font:
        curve.font = bpy.data.fonts.load(bpy.path.abspath(st.s.font), check_existing=True)
    else:
        curve.offset = size * 0.022
    curve.materials.append(flat(colour))
    obj = st.add(bpy.data.objects.new("Words", curve), parent, place)
    obj.rotation_euler.x = math.pi / 2
    layer = st.scene.view_layers[0]
    layer.update()
    xs = [c[0] for c in obj.evaluated_get(layer.depsgraph).bound_box]
    if room and max(xs) - min(xs) > room:
        obj.scale = (room / (max(xs) - min(xs)),) * 3
    return obj


# ------------------------------------------------------------------ THE MAGNETS
def magnet_piece(st, letter, twin, place):
    """A character with its colour underneath and its cutting line on top."""
    mm = 1 / st.s.square
    high = max(r for _, r in SHAPES[letter]) + 1
    wide = max(c for c, _ in SHAPES[letter]) + 1
    # measured from the middle of the piece, so it turns nicely
    cells = [(c - wide / 2, high / 2 - 1 - r) for c, r in SHAPES[letter]]
    handle = st.empty(letter + (" twin" if twin else ""), st.art, (place[0], 0, place[1]))
    corners = outline(cells)
    sheet(st, "Colour", soften(grow(corners, BLEED * mm), ROUND * mm), darker(COLOURS[letter], 0.1), handle, 0.7)
    st.piece(letter, [(x + 0.5, z, 0) for x, z in cells], parent=handle)
    if st.s.cut_lines:
        line(st, "Cut line", soften(grow(corners, -CUT * mm), ROUND * mm), 0.25, "#7C8496", handle, -1)
    if twin:
        handle.scale.x = -1  # a mirror image: shape, face and letter
    return handle


def magnet_bubble(st, body, place, logo=False):
    mm = 1 / st.s.square
    handle = st.empty("Logo" if logo else "Bubble", st.art, (place[0], 0, place[1]))
    x, z = (2.0, 0.55) if logo else (1.6, 0.55)
    corners = ([(-x, -z), (x, -z), (x, z), (-x, z)] if logo
               else [(-x, -z + 0.25), (-0.75, -z + 0.25), (-0.95, -z - 0.15), (-0.25, -z + 0.25), (x, -z + 0.25), (x, z + 0.1), (-x, z + 0.1)])
    cut = soften(corners, 0.3 if not logo else 0.2)
    centre = 0 if logo else 0.17
    big = [(p[0] * (1 + BLEED * mm / x), centre + (p[1] - centre) * (1 + BLEED * mm / z)) for p in cut]
    sheet(st, "Colour", big, INK if logo else WHITE, handle, 0.7)
    if not logo:
        line(st, "Edge", [(p[0] * 0.955, centre + (p[1] - centre) * 0.9) for p in cut], 0.7, INK, handle, 0.5)
    words(st, body, 0.62, WHITE if logo else INK, handle, (0, -0.2, centre), 2 * x - 0.9)
    if st.s.cut_lines:
        line(st, "Cut line", cut, 0.25, "#7C8496", handle, -1)
    return handle


# ------------------------------------------------------------------ FITTING THEM ON THE PAPER
Q = 4  # steps per square


def arrange(items, wide, high):
    """First free place for each item, page after page. items: (item, squares, width, height)."""
    pages = []
    columns, rows = int(wide * Q), int(high * Q)
    for item, squares, w, h in items:
        spots = {(int((c + i / Q) * Q), int((r + j / Q) * Q)) for c, r in squares for i in range(Q) for j in range(Q)}
        near = {(x + dx, y + dy) for x, y in spots for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        iw, ih = math.ceil(w * Q), math.ceil(h * Q)
        if iw > columns or ih > rows:
            raise ValueError("One square is too big for this paper. Choose a smaller size")
        for page in pages + [None]:
            if page is None:
                page = {"full": set(), "items": []}
                pages.append(page)
            found = next(((x, y) for y in range(rows - ih + 1) for x in range(columns - iw + 1)
                          if not any((a + x, b + y) in page["full"] for a, b in near)), None)
            if found:
                x, y = found
                page["full"] |= {(a + x, b + y) for a, b in spots}
                page["items"].append((item, x / Q + w / 2, y / Q + h / 2))
                break
    return pages


def catalogue(s):
    """Everything to print, tallest first because that packs best."""
    items = []
    for letter, cells in SHAPES.items():
        for twin in ((False, True) if s.twins and letter in TWINS else (False,)):
            wide, high = max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1
            squares = [(wide - 1 - c, r) for c, r in cells] if twin else cells
            items.append((("piece", letter, twin), squares, wide, high))
    items.sort(key=lambda item: -item[3])
    if s.bubbles:
        block = lambda w, h: [(i / 2, j / 2) for i in range(int(w * 2) - 1) for j in range(int(h * 2) - 1)]
        items.append((("logo", LOGO), block(4, 1.5), 4, 1.5))
        items += [(("bubble", body), block(3.5, 1.5), 3.5, 1.5) for body in BUBBLES]
    return items


# ------------------------------------------------------------------ PAGES
def new_page(name, source):
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj)
    s = scene.pento_magnets
    if s != source:
        for key in source.bl_rna.properties.keys():
            if key not in ("rna_type", "name"):
                setattr(s, key, getattr(source, key))
    st = Studio(scene, s)
    st.art.name = "Magnets"
    wide, high = (v / s.square for v in PAPERS[s.paper])
    sheet(st, "Paper", [(-wide, -high), (wide, -high), (wide, high), (-wide, high)], WHITE, None, 3)
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale = "ORTHO", max(wide, high)
    camera = st.add(bpy.data.objects.new("Camera", cam), None, (0, -50, 0))
    camera.rotation_euler.x = math.pi / 2
    scene.camera = camera
    for label, energy, turn in (("Sun", 1.9, (62, 0, -28)), ("Fill", 0.8, (80, 0, 35))):
        light = bpy.data.lights.new(label, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(30), (1, 0.98, 0.95)
        st.add(bpy.data.objects.new(label, light), None, (0, -10, 0)).rotation_euler = [math.radians(a) for a in turn]
    world = scene.world = scene.world or bpy.data.worlds.new("Magnet_World")
    if world.node_tree is None:
        world.use_nodes = True
    sky = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if sky:
        sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.9, 0.9, 0.9, 1), 0.75
    r = scene.render
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    r.resolution_x, r.resolution_y = (round(v / 25.4 * s.dpi) for v in PAPERS[s.paper])
    r.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.quality = "JPEG", "RGB", 95
    scene.frame_start = scene.frame_end = 1
    return st, wide, high


def ruler(st, wide, high):
    """Five centimetres to check with a real ruler after printing."""
    cm = 10 / st.s.square
    z = -high / 2 + 0.75 * cm
    line(st, "Check line", [(-wide / 2 + cm, z + 0.15 * cm), (-wide / 2 + cm, z), (-wide / 2 + 6 * cm, z),
                            (-wide / 2 + 6 * cm, z + 0.15 * cm)], 0.3, INK, None, 0, closed=False)
    words(st, "This line should be 5 cm. If not, print at 100 %", 0.32 * cm, INK, None, (-wide / 2 + 10.3 * cm, 0, z + 0.05 * cm))


def build_sheets(source):
    data_folder(source)  # complain before anything is cleared
    wide, high = (v / source.square for v in PAPERS[source.paper])
    edge, foot = 8 / source.square, 13 / source.square  # room that printers cannot reach, and the ruler
    pages = arrange(catalogue(source), wide - 2 * edge, high - edge - foot)
    scenes = []
    for number, page in enumerate(pages, 1):
        st, _, _ = new_page(f"Magnets {number}", source)
        for (kind, body, *twin), x, y in page["items"]:
            place = (x - wide / 2 + edge, high / 2 - edge - y)
            if kind == "piece":
                magnet_piece(st, body, twin[0], place)
            else:
                magnet_bubble(st, body, place, kind == "logo")
        ruler(st, wide, high)
        scenes.append(st.scene)
    if source.board:
        scenes.append(build_board(source, len(pages) + 1))
    for scene in [c for c in bpy.data.scenes if c.name.startswith("Magnets ") and c not in scenes]:
        bpy.data.scenes.remove(scene)  # pages left over from a longer print
    return scenes


def build_board(source, number):
    """The 6 x 10 play area on paper. The magnets hold it to the fridge."""
    st, wide, high = new_page(f"Magnets {number}", source)
    if wide < 6.3 or high < 10.8:
        raise ValueError("The play board does not fit on this paper. Choose smaller squares, or turn Play board off")
    lift = 0.15
    for c in range(6):
        for r in range(10):
            x, z = c - 3, 4 - r + lift
            sheet(st, "Square", [(x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1)], PAPER if (c + r) % 2 else WHITE, st.art, 1)
    for i in range(1, 6):
        line(st, "Grid", [(i - 3, -5 + lift), (i - 3, 5 + lift)], 0.25, "#C3CCDF", st.art, 0.5, False)
    for i in range(1, 10):
        line(st, "Grid", [(-3, i - 5 + lift), (3, i - 5 + lift)], 0.25, "#C3CCDF", st.art, 0.5, False)
    line(st, "Frame", [(-3.02, -5.02 + lift), (3.02, -5.02 + lift), (3.02, 5.02 + lift), (-3.02, 5.02 + lift)], 1.0, INK, st.art, 0)
    ruler(st, wide, high)
    return st.scene


# ------------------------------------------------------------------ SAVE
def write_pdf(path, pictures, size_mm, pixels):
    """A small PDF with one JPEG per page, at the exact paper size."""
    w, h = (v / 25.4 * 72 for v in size_mm)
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", None]
    pages = []
    for jpeg in pictures:
        first = len(objects) + 1
        pages.append(f"{first} 0 R")
        draw = f"q {w:.3f} 0 0 {h:.3f} 0 0 cm /Im Do Q".encode()
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.3f} {h:.3f}] /Contents {first + 1} 0 R "
                       f"/Resources << /XObject << /Im {first + 2} 0 R >> >> >>".encode())
        objects.append(b"<< /Length %d >>\nstream\n" % len(draw) + draw + b"\nendstream")
        objects.append(f"<< /Type /XObject /Subtype /Image /Width {pixels[0]} /Height {pixels[1]} /ColorSpace /DeviceRGB "
                       f"/BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpeg)} >>\nstream\n".encode() + jpeg + b"\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(pages)}] /Count {len(pages)} >>".encode()
    out, places = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    table = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % p for p in places)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, table)
    with open(path, "wb") as fh:
        fh.write(out)


def write_cuts(path, scene, size_mm, square):
    """The cutting lines where they are now, in millimetres. Returns how many there are."""
    scene.view_layers[0].update()
    shapes = []
    for obj in scene.collection.all_objects:
        if obj.type == "CURVE" and obj.name.startswith("Cut line"):
            points = [obj.matrix_world @ p.co.to_3d() for p in obj.data.splines[0].points]
            shapes.append("M" + " L".join(f"{p.x * square + size_mm[0] / 2:.3f},{size_mm[1] / 2 - p.z * square:.3f}"
                                          for p in points) + " Z")
    if shapes:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm[0]}mm" height="{size_mm[1]}mm" '
                     f'viewBox="0 0 {size_mm[0]} {size_mm[1]}">\n<g fill="none" stroke="#FF0000" stroke-width="0.1">\n'
                     + "\n".join(f'<path d="{d}"/>' for d in shapes) + "\n</g>\n</svg>\n")
    return len(shapes)


# ------------------------------------------------------------------ PANEL
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


class PentoMagnetSettings(bpy.types.PropertyGroup):
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    out: bpy.props.StringProperty(name="Print folder", subtype="DIR_PATH", default="//magnets/", **RELATIVE)
    paper: bpy.props.EnumProperty(name="Paper", items=[("LETTER", "Letter", ""), ("A4", "A4", "")])
    square: bpy.props.FloatProperty(name="One square (mm)", default=25, min=12, max=35)
    twins: bpy.props.BoolProperty(name="Flipped twins (6 more)", default=True)
    bubbles: bpy.props.BoolProperty(name="Speech bubbles and logo", default=True)
    board: bpy.props.BoolProperty(name="Play board (6 x 10)", default=True)
    cut_lines: bpy.props.BoolProperty(name="Cutting lines", default=True)
    letters: bpy.props.BoolProperty(name="Letter stamps", default=True)
    font: bpy.props.StringProperty(name="Font file", subtype="FILE_PATH", description="A .ttf or .otf file", **RELATIVE)
    dpi: bpy.props.IntProperty(name="Print quality (dpi)", default=300, min=72, max=600)


class PENTO_OT_magnet_build(bpy.types.Operator):
    bl_idname = "pento_magnets.build"
    bl_label = "Build the sheets (replaces manual changes on the pages)"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if any(c.name.startswith("Magnets ") for c in bpy.data.scenes):
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        try:
            scenes = build_sheets(context.scene.pento_magnets)
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            self.report({"ERROR"}, f"Pento Magnets: {err}")
            return {"CANCELLED"}
        if context.window:
            context.window.scene = scenes[0]
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.type = "RENDERED"
        self.report({"INFO"}, f"{len(scenes)} pages: see the scene menu at the top right")
        return {"FINISHED"}


class PENTO_OT_magnet_save(bpy.types.Operator):
    bl_idname = "pento_magnets.save"
    bl_label = "Save for printing"
    bl_description = "One PDF, and the cutting lines as SVG, from the pages exactly as they are now"

    def execute(self, context):
        s = context.scene.pento_magnets
        scenes = sorted((c for c in bpy.data.scenes if c.name.startswith("Magnets ")), key=lambda c: c.name)
        if not scenes:
            self.report({"ERROR"}, "Build the sheets first")
            return {"CANCELLED"}
        if s.out.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a print folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.out)
        os.makedirs(folder, exist_ok=True)
        made = scenes[0].pento_magnets  # the settings the pages were built with
        size, pictures = PAPERS[made.paper], []
        for number, scene in enumerate(scenes, 1):
            path = os.path.join(folder, f"page_{number}.jpg")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True, scene=scene.name)
            with open(path, "rb") as fh:
                pictures.append(fh.read())
            write_cuts(os.path.join(folder, f"cut_{number}.svg"), scene, size, made.square)
        r = scenes[0].render
        write_pdf(os.path.join(folder, "pento_magnets.pdf"), pictures, size, (r.resolution_x, r.resolution_y))
        self.report({"INFO"}, f"Saved {len(scenes)} pages to {folder}. Print at 100 %")
        return {"FINISHED"}


class PENTO_PT_magnets(bpy.types.Panel):
    bl_label = "Fridge magnets"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Magnets"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_magnets
        for name in ("repo", "out", "paper", "square"):
            layout.prop(s, name)
        layout.label(text=f"The puzzle will be {s.square:g} x {s.square * 0.6:g} cm")
        for name in ("twins", "bubbles", "board", "cut_lines", "letters", "font", "dpi"):
            layout.prop(s, name)
        layout.operator("pento_magnets.build", text="Build the sheets")
        layout.operator("pento_magnets.save")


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


CLASSES = (PentoMagnetSettings, PENTO_OT_magnet_build, PENTO_OT_magnet_save, PENTO_PT_magnets)


def register():
    if hasattr(bpy.types.Scene, "pento_magnets"):
        del bpy.types.Scene.pento_magnets
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_magnets = bpy.props.PointerProperty(type=PentoMagnetSettings)


if __name__ == "__main__":
    register()
    if not bpy.context.scene.pento_magnets.repo:
        bpy.context.scene.pento_magnets.repo = guess_repo()