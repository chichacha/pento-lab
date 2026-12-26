"""
Pento Lab: maths stationery props for Blender (written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Props" tab.
2. Choose a prop and click Add. Each prop is ONE object, so just click it and press
   G to move, R to turn, S to scale.

In a scene built by pento_ogp.py or pento_reels.py, props match the size of the characters
and stand on the same floor. Building that scene again removes them, so add props last.

Everything is measured in cubes: 1 Blender unit = 1 cube of a pentomino.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME
INK, WHITE, PINK, STEEL = "#22356F", "#FFFFFF", "#FF8FA8", "#B9C3D6"
WOOD, LEAD, GRID = "#F3D3A6", "#3A3A48", "#A9C7E9"
# name: (label, main colour)
PROPS = {
    "PENCIL": ("Pencil (5 cubes tall)", "#F5C542"),
    "ERASER": ("Eraser", "#85D7EF"),
    "RULER": ("Ruler (measures 5 cubes)", "#FEE1A7"),
    "SET_SQUARE": ("Set square 45-45-90", "#76E1D7"),
    "SET_SQUARE_60": ("Set square 30-60-90 (its partner)", "#FDCFAB"),
    "PROTRACTOR": ("Protractor", "#FFAFD0"),
    "COMPASS": ("Compass", "#CBBBE8"),
    "NOTEBOOK": ("Notebook (6 x 10 = 60 squares)", "#FFADA6"),
    "PAPERCLIP": ("Paper clip", "#6BB091"),
    "SOROBAN": ("Soroban (5 beads on each of 5 rods)", "#C98F5E"),
    "DICE": ("Dice", "#FFFFFF"),
    "CALCULATOR": ("Calculator (12 pieces as buttons)", "#A9C7E9"),
    "MAGNIFIER": ("Magnifying glass", "#F0B6DF"),
    "SCISSORS": ("Scissors", "#FF8FA8"),
    "GLUE": ("Glue stick", "#D2E3AD"),
    "SHARPENER": ("Pencil sharpener", "#CBBBE8"),
}


# ------------------------------------------------------------------ MATERIALS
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


# ------------------------------------------------------------------ BUILDING BLOCKS
class Builder:
    """Collects simple parts into one mesh. x is right, z is up, and the front faces -y."""

    def __init__(self):
        self.bm, self.colours = bmesh.new(), []

    def merge(self, part, colour, smooth):
        """Add a small bmesh to the prop in one colour."""
        if colour not in self.colours:
            self.colours.append(colour)
        for face in part.faces:
            face.material_index, face.smooth = self.colours.index(colour), smooth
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

    def text(self, body, x, z, size, y):
        curve = bpy.data.curves.new("text", "FONT")
        curve.body, curve.size, curve.align_x, curve.align_y = body, size, "CENTER", "CENTER"
        curve.extrude, curve.offset, curve.resolution_u = 0.01, size * 0.02, 4
        self.curve(curve, INK, y, move=(x, z))

    def line(self, start, end, wide, y, colour=INK):
        """A printed line on the front, from (x, z) to (x, z)."""
        a, b = Vector((start[0], y, start[1])), Vector((end[0], y, end[1]))
        side = Vector((-(b - a).z, 0, (b - a).x)).normalized() * wide / 2
        part = bmesh.new()
        lift = Vector((0, -0.012, 0))
        low = [part.verts.new(p) for p in (a - side, b - side, b + side, a + side)]
        high = [part.verts.new(v.co + lift) for v in low]
        part.faces.new(high)
        for i in range(4):
            part.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]))
        bmesh.ops.recalc_face_normals(part, faces=part.faces)
        self.merge(part, colour, False)

    def face(self, x, z, y, size=1.0):
        """Eyes, cheeks and a smile, in the same style as the characters."""
        k = size
        for side in (-1, 1):
            self.ball((0.25 * k, 0.1 * k, 0.28 * k), (x + side * 0.2 * k, y, z + 0.1 * k), WHITE)
            self.ball((0.13 * k, 0.06 * k, 0.16 * k), (x + side * 0.2 * k, y - 0.05 * k, z + 0.08 * k), LEAD)
            self.ball((0.045 * k,) * 3, (x + (side * 0.2 + 0.03) * k, y - 0.085 * k, z + 0.13 * k), WHITE)
            self.ball((0.13 * k, 0.03 * k, 0.08 * k), (x + side * 0.36 * k, y, z - 0.1 * k), PINK)
        smile = [math.radians(200 + 140 * i / 14) for i in range(15)]
        self.tube([(x + 0.14 * k * math.cos(a), y - 0.02 * k, z + (-0.1 + 0.12 * math.sin(a)) * k) for a in smile],
                  0.024 * k, LEAD)

    def finish(self, name):
        # stand exactly on the floor
        low = min(v.co.z for v in self.bm.verts)
        bmesh.ops.translate(self.bm, vec=(0, 0, -low), verts=self.bm.verts)
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for colour in self.colours:
            mesh.materials.append(material(colour))
        return bpy.data.objects.new(name, mesh)


def arc(cx, cz, radius, start, end, steps=48):
    """Points around a circle, in degrees."""
    angles = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    return [(cx + radius * math.cos(a), cz + radius * math.sin(a)) for a in angles]


def rounded(left, right, bottom, top, r):
    return (arc(right - r, top - r, r, 0, 90, 6) + arc(left + r, top - r, r, 90, 180, 6)
            + arc(left + r, bottom + r, r, 180, 270, 6) + arc(right - r, bottom + r, r, 270, 360, 6))


# ------------------------------------------------------------------ THE PROPS
# To invent your own: write a function here, then add its name to PROPS at the top.
# Every prop stands on z = 0 with its middle at x = 0.
def pencil(b, colour, s):
    b.rod((0, 0, 0), (0, 0, 0.45), 0.33, PINK)
    b.rod((0, 0, 0.45), (0, 0, 0.8), 0.36, STEEL)
    b.rod((0, 0, 0.8), (0, 0, 4.1), 0.38, colour, sides=6)
    b.rod((0, 0, 4.1), (0, 0, 4.75), 0.36, WOOD, 0.1)
    b.rod((0, 0, 4.75), (0, 0, 5), 0.1, LEAD, 0.015)
    if s.face:
        b.face(0, 3.2, -0.34, 0.72)


def eraser(b, colour, s):
    b.box((2, 0.7, 1.1), (0, 0, 0.55), WHITE, 0.14)
    b.box((1.35, 0.76, 1.16), (-0.36, 0, 0.58), colour, 0.04)
    b.box((0.16, 0.78, 1.17), (0.1, 0, 0.585), INK, 0.02)
    if s.face:
        b.face(-0.45, 0.62, -0.39, 0.95)


def ruler(b, colour, s):
    b.plate([rounded(-2.8, 2.8, 0, 1.1, 0.12)], 0.16, colour)
    for i in range(51):  # tenths, halves and whole cubes
        length = 0.4 if i % 10 == 0 else 0.28 if i % 5 == 0 else 0.17
        x = -2.5 + i / 10
        b.line((x, 1.06), (x, 1.06 - length), 0.035 if i % 10 == 0 else 0.02, -0.08)
    for i in range(6):
        b.text(str(i), -2.5 + i, 0.48, 0.28, -0.085)
    if s.face:
        b.face(0, 0.36, -0.08, 0.62)


def triangle(b, colour, s, wide, high):
    """A right-angled ruler with a matching hole, marked in cubes on both short sides."""
    left, band = -wide / 2, 0.75
    shrink = 1 - band * math.hypot(wide, high) / (wide * high)
    hole = [(left + band, band), (left + wide * (shrink - band / high), band),
            (left + band, high * (shrink - band / wide))]
    b.plate([[(left, 0), (left + wide, 0), (left, high)], hole], 0.16, colour)
    for size, across in ((wide, True), (high, False)):
        for i in range(1, int(size * 10) - 4):
            length = 0.3 if i % 10 == 0 else 0.22 if i % 5 == 0 else 0.13
            thick = 0.035 if i % 10 == 0 else 0.02
            if across:
                b.line((left + i / 10, 0.05), (left + i / 10, 0.05 + length), thick, -0.08)
            else:
                b.line((left + 0.05, i / 10), (left + 0.05 + length, i / 10), thick, -0.08)
    if s.face:
        b.face(left + wide * 0.4, 0.52, -0.08, 0.55)


def set_square(b, colour, s):
    triangle(b, colour, s, 4, 4)


def set_square_60(b, colour, s):
    """Like a real pair: its tall side is as long as the slanted side of the other one."""
    high = 4 * math.sqrt(2)
    triangle(b, colour, s, high / math.sqrt(3), high)


def protractor(b, colour, s):
    base = 0.45
    b.plate([[(-2.6, 0), (2.6, 0)] + arc(0, base, 2.6, 0, 180), arc(0, base + 0.35, 1.15, 0, 180)], 0.16, colour)
    for angle in range(0, 181, 5):
        length = 0.3 if angle % 30 == 0 else 0.22 if angle % 10 == 0 else 0.13
        a = math.radians(angle)
        inner, outer = 2.52 - length, 2.52
        b.line((inner * math.cos(a), base + inner * math.sin(a)), (outer * math.cos(a), base + outer * math.sin(a)),
               0.035 if angle % 30 == 0 else 0.02, -0.08)
    for angle in range(30, 180, 30):
        if angle == 90 and s.face:
            continue  # the face sits here
        a = math.radians(angle)
        b.text(str(angle), 1.93 * math.cos(a), base + 1.93 * math.sin(a), 0.27, -0.085)
    b.line((-0.12, base), (0.12, base), 0.03, -0.08)
    b.line((0, base - 0.12), (0, base + 0.12), 0.03, -0.08)
    if s.face:
        b.face(0, base + 1.85, -0.08, 0.6)


def compass(b, colour, s):
    half = math.radians(s.opening / 2)
    length = 4.2
    top = length * math.cos(half)
    foot = length * math.sin(half)
    pivot = Vector((0, 0, top))

    def along(side, part):
        return pivot.lerp(Vector((side * foot, 0, 0)), part)

    b.rod(along(-1, 0), along(-1, 0.86), 0.17, colour)
    b.rod(along(-1, 0.86), along(-1, 1), 0.07, STEEL, 0.008)
    b.rod(along(1, 0), along(1, 0.72), 0.17, colour)
    b.rod(along(1, 0.64), along(1, 0.72), 0.24, STEEL)
    b.rod(along(1, 0.72), along(1, 0.88), 0.15, "#F5C542", sides=6)
    b.rod(along(1, 0.88), along(1, 0.97), 0.14, WOOD, 0.04)
    b.rod(along(1, 0.97), along(1, 1), 0.04, LEAD, 0.008)
    b.ball((0.95, 0.6, 0.95), pivot, colour)
    b.rod(pivot + Vector((0, 0, 0.4)), pivot + Vector((0, 0, 0.95)), 0.13, STEEL)
    if s.face:
        b.face(0, top, -0.29, 0.75)


def notebook(b, colour, s):
    b.plate([rounded(-3.35, 3.35, 0, 11.2, 0.25)], 0.2, colour)
    b.box((6.3, 0.16, 10.8), (0, -0.14, 5.55), WHITE, 0.05)
    y = -0.22
    for i in range(7):
        b.line((i - 3, 0.35), (i - 3, 10.35), 0.03, y, GRID)
    for i in range(11):
        b.line((-3, i + 0.35), (3, i + 0.35), 0.03, y, GRID)
    for i in range(12):  # spiral binding along the top
        x = -2.75 + i * 0.5
        b.tube([(x, 0.3 * math.cos(a) - 0.05, 11.05 + 0.3 * math.sin(a))
                for a in (math.tau * k / 20 for k in range(21))], 0.05, STEEL)
    if s.face:
        b.face(0, 5.2, y, 2.2)


def paperclip(b, colour, s):  # too thin for a face
    path = ([(-0.35, 1)] + arc(0.05, 2.2, 0.4, 180, 0, 14) + arc(-0.15, 0.6, 0.6, 0, -180, 14)
            + arc(0, 2.7, 0.75, 180, 0, 14) + [(0.75, 1)])
    b.tube([(x, 0, z + 0.1) for x, z in path], 0.1, colour)


def soroban(b, colour, s):  # the beads are the characters here, so no face
    """One bead worth 5 on top, four worth 1 below. Beads touching the bar are counted."""
    for x in (-2.3, 2.3):
        b.box((0.3, 0.6, 3.6), (x, 0, 1.8), colour)
    for z, thick in ((0.15, 0.3), (3.45, 0.3), (2.35, 0.2)):
        b.box((4.6, 0.56, thick), (0, 0, z), colour)

    def bead(x, z, bead_colour):
        for way in (-1, 1):
            b.rod((x, 0, z), (x, 0, z + way * 0.17), 0.36, bead_colour, 0.13)

    for i, digit in enumerate(f"{s.number:05d}"):
        x, digit = -1.64 + i * 0.82, int(digit)
        b.rod((x, 0, 0.2), (x, 0, 3.4), 0.05, WOOD)
        bead(x, 2.63 if digit >= 5 else 3.12, "#FF8FA8")
        for k in range(4):
            bead(x, 2.07 - k * 0.36 if k < digit % 5 else 0.48 + (3 - k) * 0.36, "#F5C542")


def dice(b, colour, s):
    """Opposite sides add up to 7, and the 1 is red, as on Japanese dice."""
    b.box((1.5, 1.5, 1.5), (0, 0, 0.75), colour, 0.2)
    d = 0.4
    spots = {1: [(0, 0)], 2: [(-d, d), (d, -d)], 3: [(-d, d), (0, 0), (d, -d)],
             4: [(x, z) for x in (-d, d) for z in (-d, d)]}
    spots[5] = spots[4] + [(0, 0)]
    spots[6] = [(x, z) for x in (-d, d) for z in (-d, 0, d)]
    for count, axis, side in ((5, 1, -1), (2, 1, 1), (1, 2, 1), (6, 2, -1), (4, 0, 1), (3, 0, -1)):
        if count == 5 and s.face:
            continue  # the face looks out from here instead
        big = 0.42 if count == 1 else 0.27
        for u, v in spots[count]:
            place, size = [u, v], [big, big]
            place.insert(axis, side * 0.745)
            size.insert(axis, 0.05)
            b.ball(size, (place[0], place[1], place[2] + 0.75), "#D94452" if count == 1 else INK)
    if s.face:
        b.face(0, 0.75, -0.75, 1.3)


def calculator(b, colour, s):
    b.box((3, 0.5, 4.2), (0, 0, 2.1), colour, 0.14)
    b.box((2.5, 0.1, 1), (0, -0.24, 3.4), "#E6F1D0", 0.03)
    if s.face:
        b.face(0, 3.42, -0.29, 1.15)
    else:
        b.text("5 x 12 = 60", 0, 3.38, 0.42, -0.295)
    pieces = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
                  U="#85D7EF", V="#FFFFFF", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")
    for i, (name, key) in enumerate(pieces.items()):
        x, z = -0.96 + i % 4 * 0.64, 2.4 - i // 4 * 0.8
        b.box((0.52, 0.24, 0.62), (x, -0.28, z), key, 0.06)
        b.text(name, x, z, 0.32, -0.405)


def magnifier(b, colour, s):
    """With a face it has a lens. Without one the ring is open, so you can look through it."""
    middle = 3.4
    b.rod((0, 0, 0.17), (0, 0, 1.75), 0.2, "#F5C542")
    b.ball((0.4, 0.4, 0.4), (0, 0, 0.2), "#F5C542")
    b.rod((0, 0, 1.7), (0, 0, 2.1), 0.13, STEEL)
    b.plate([arc(0, middle, 1.4, 0, 355, 71), arc(0, middle, 1.12, 0, 355, 71)], 0.36, colour, 0.08)
    if s.face:
        b.plate([arc(0, middle, 1.2, 0, 355, 71)], 0.12, "#E3F4FB")
        b.face(0, middle, -0.07, 1.7)


def scissors(b, colour, s):  # too thin for a face
    half = math.radians(s.opening / 4)
    pivot = 2.1
    for side in (-1, 1):
        def swing(x, z):
            """Turn a point around the screw."""
            return (x * math.cos(side * half) + z * math.sin(side * half),
                    pivot - x * math.sin(side * half) + z * math.cos(side * half))
        y = side * 0.07
        blade = [swing(x * side, z) for x, z in ((-0.2, -0.45), (0.2, -0.45), (0.2, 0.3), (-0.12, 2.7), (-0.2, 2.7))]
        if side < 0:
            blade.reverse()
        before = len(b.bm.verts)
        b.plate([blade], 0.12, STEEL, 0.02)
        b.bm.verts.ensure_lookup_table()
        bmesh.ops.translate(b.bm, vec=(0, y, 0), verts=b.bm.verts[before:])
        ring = [swing(-side * 0.42 + 0.42 * math.cos(a), -1.35 + 0.6 * math.sin(a))
                for a in (math.tau * i / 32 for i in range(33))]
        b.tube([(x, y, z) for x, z in ring], 0.13, colour)
        start, end = swing(0, -0.35), swing(-side * 0.25, -0.85)
        b.rod((start[0], y, start[1]), (end[0], y, end[1]), 0.17, colour)
    b.rod((0, -0.2, pivot), (0, 0.2, pivot), 0.13, "#F5C542")


def glue(b, colour, s):
    b.rod((0, 0, 0), (0, 0, 0.4), 0.55, INK)
    b.rod((0, 0, 0.4), (0, 0, 2.3), 0.52, colour)
    b.rod((0, 0, 2.3), (0, 0, 2.55), 0.46, WHITE)
    b.rod((0, 0, 2.55), (0, 0, 2.95), 0.38, "#FFF6DC")
    if s.face:
        b.face(0, 1.5, -0.49, 0.85)
    else:
        b.box((0.62, 0.04, 0.8), (0, -0.52, 1.4), WHITE, 0.01)


def sharpener(b, colour, s):
    b.box((1.6, 0.9, 1), (0, 0, 0.5), colour, 0.1)
    b.rod((0.72, 0, 0.5), (0.815, 0, 0.5), 0.3, INK)  # where the pencil goes in
    b.box((1.25, 0.5, 0.08), (0, 0, 1.02), STEEL, 0.02)
    b.rod((0, 0, 1.02), (0, 0, 1.12), 0.13, "#F5C542")
    if s.face:
        b.face(-0.1, 0.5, -0.45, 1)


MAKERS = {f.__name__.upper(): f for f in (pencil, eraser, ruler, set_square, protractor, compass, notebook, paperclip,
                                          set_square_60, soroban, dice, calculator, magnifier, scissors, glue, sharpener)}


def make(kind, s):
    builder = Builder()
    MAKERS[kind](builder, PROPS[kind][1], s)
    return builder.finish(kind.replace("_", " ").capitalize())


# ------------------------------------------------------------------ PANEL
def stage_of(scene):
    """The floor height and scale of a scene made by the thumbnail or reel script."""
    art = next((o for o in scene.collection.all_objects
                if o.type == "EMPTY" and o.name.split(".")[0] == "Art"), None)
    return (art.location.z, art.scale.x) if art else (0.0, 1.0)


class PentoPropSettings(bpy.types.PropertyGroup):
    kind: bpy.props.EnumProperty(name="Prop", items=[(k, v[0], "") for k, v in PROPS.items()])
    face: bpy.props.BoolProperty(name="Give it a face", default=True)
    flat: bpy.props.BoolProperty(name="Lying on the floor")
    opening: bpy.props.FloatProperty(name="Opening", default=45, min=10, max=120, description="In degrees")
    number: bpy.props.IntProperty(name="Number on the soroban", default=2339, min=0, max=99999)
    folder: bpy.props.StringProperty(name="Export folder", subtype="DIR_PATH", default="//props/",
                                     **({"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}}
                                        if bpy.app.version >= (4, 5, 0) else {}))


class PENTO_OT_prop_add(bpy.types.Operator):
    bl_idname = "pento_props.add"
    bl_label = "Add prop"
    bl_description = "Added at the 3D cursor (Shift + right click moves it)"
    bl_options = {"REGISTER", "UNDO"}
    every: bpy.props.BoolProperty()

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"ERROR"}, "Press Tab to leave Edit Mode first")
            return {"CANCELLED"}
        scene, s = context.scene, context.scene.pento_props
        floor, scale = stage_of(scene)
        for obj in context.selected_objects:
            obj.select_set(False)
        x = scene.cursor.location.x
        for kind in (PROPS if self.every else [s.kind]):
            obj = make(kind, s)
            scene.collection.objects.link(obj)
            half = obj.dimensions.x * scale / 2
            if self.every:
                x += half
            obj.location = (x, scene.cursor.location.y, floor)
            obj.scale = (scale,) * 3
            if s.flat:  # on its back, resting on the floor
                obj.rotation_euler.x = -math.pi / 2
                obj.location.z += scale * max(v.co.y for v in obj.data.vertices)
            if self.every:
                x += half + 0.6 * scale
            obj.select_set(True)
            context.view_layer.objects.active = obj
        return {"FINISHED"}


class PENTO_OT_prop_export(bpy.types.Operator):
    bl_idname = "pento_props.export"
    bl_label = "Export all as GLB"
    bl_description = "One .glb file per prop, for the website"

    def execute(self, context):
        s = context.scene.pento_props
        if s.folder.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.folder)
        os.makedirs(folder, exist_ok=True)
        chosen = list(context.selected_objects)
        for obj in chosen:
            obj.select_set(False)
        for kind in PROPS:
            obj = make(kind, s)
            context.scene.collection.objects.link(obj)
            obj.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(folder, f"{kind.lower()}.glb"), export_format="GLB",
                                      use_selection=True, export_animations=False)
            mesh = obj.data
            bpy.data.objects.remove(obj)
            bpy.data.meshes.remove(mesh)
        for obj in chosen:
            obj.select_set(True)
        self.report({"INFO"}, f"Saved {len(PROPS)} props to {folder}")
        return {"FINISHED"}


class PENTO_PT_props(bpy.types.Panel):
    bl_label = "Pento Lab props"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Props"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_props
        layout.prop(s, "kind")
        if s.kind in ("COMPASS", "SCISSORS"):
            layout.prop(s, "opening")
        if s.kind == "SOROBAN":
            layout.prop(s, "number")
        layout.prop(s, "face")
        layout.prop(s, "flat")
        layout.operator("pento_props.add", text="Add this prop").every = False
        layout.operator("pento_props.add", text="Add all, side by side").every = True
        layout.separator()
        layout.prop(s, "folder")
        layout.operator("pento_props.export")


CLASSES = (PentoPropSettings, PENTO_OT_prop_add, PENTO_OT_prop_export, PENTO_PT_props)


def register():
    if hasattr(bpy.types.Scene, "pento_props"):
        del bpy.types.Scene.pento_props
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_props = bpy.props.PointerProperty(type=PentoPropSettings)


if __name__ == "__main__":
    register()