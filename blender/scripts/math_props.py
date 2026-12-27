"""
Pento Lab: maths stationery props for Blender (written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Props" tab.
2. Choose a prop. Tick "Animated" if you want it to perform.
3. Then either:
     Add this prop     puts it in the scene you are in, at the 3D cursor
     Build a stage     makes a new scene just for it, with camera, light and backdrop

A still prop is ONE object: click it and press G to move, R to turn, S to scale.
An animated prop is several parts under one empty with the prop's name. Move the empty
(it is selected right after adding, or click its name in the Outliner).
Every routine loops for as long as you like.

In a scene built by pento_ogp.py or pento_reels.py, props match the size of the characters
and stand on the same floor. Building that scene again removes them, so add props last.

Everything is measured in cubes: 1 Blender unit = 1 cube of a pentomino.
"""
import math
import os
import random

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


LEG = 4.2


def compass_leg(b, colour, side):
    """Hangs straight down from the hinge: the needle (-1) or the pencil (1)."""
    def rod(start, end, radius, paint_with, end_radius=None, sides=20):
        b.rod((0, 0, -LEG * start), (0, 0, -LEG * end), radius, paint_with, end_radius, sides)

    if side < 0:
        rod(0, 0.86, 0.17, colour)
        rod(0.86, 1, 0.07, STEEL, 0.008)
    else:
        rod(0, 0.72, 0.17, colour)
        rod(0.64, 0.72, 0.24, STEEL)
        rod(0.72, 0.88, 0.15, "#F5C542", sides=6)
        rod(0.88, 0.97, 0.14, WOOD, 0.04)
        rod(0.97, 1, 0.04, LEAD, 0.008)


def compass_head(b, colour, s):
    b.ball((0.95, 0.6, 0.95), (0, 0, 0), colour)
    b.rod((0, 0, 0.4), (0, 0, 0.95), 0.13, STEEL)
    if s.face:
        b.face(0, 0, -0.29, 0.75)


def compass(b, colour, s):
    half = math.radians(s.opening / 2)
    hinge = Matrix.Translation((0, 0, LEG * math.cos(half)))
    for side in (-1, 1):
        b.place = hinge @ Matrix.Rotation(-side * half, 4, "Y")
        compass_leg(b, colour, side)
    b.place = hinge
    compass_head(b, colour, s)


def notebook_page(b, s, top):
    """One sheet of 60 squares, hanging from the height given by top."""
    b.box((6.3, 0.05, 10.55), (0, -0.2, top - 5.45), WHITE, 0.015)
    y = -0.226
    for i in range(7):
        b.line((i - 3, top - 10.65), (i - 3, top - 0.65), 0.03, y, GRID)
    for i in range(11):
        b.line((-3, top - 10.65 + i), (3, top - 10.65 + i), 0.03, y, GRID)
    if s.face:
        b.face(0, top - 5.8, y, 2.2)


def notebook(b, colour, s):
    b.plate([rounded(-3.35, 3.35, 0, 11.2, 0.25)], 0.2, colour)
    b.box((6.3, 0.1, 10.65), (0, -0.13, 5.6), "#F4F1EA", 0.03)
    notebook_page(b, s, 11)
    for i in range(12):  # spiral binding along the top
        x = -2.75 + i * 0.5
        b.tube([(x, 0.3 * math.cos(a) - 0.05, 11.05 + 0.3 * math.sin(a))
                for a in (math.tau * k / 20 for k in range(21))], 0.05, STEEL)


def paperclip(b, colour, s):  # too thin for a face
    path = ([(-0.35, 1)] + arc(0.05, 2.2, 0.4, 180, 0, 14) + arc(-0.15, 0.6, 0.6, 0, -180, 14)
            + arc(0, 2.7, 0.75, 180, 0, 14) + [(0.75, 1)])
    b.tube([(x, 0, z + 0.1) for x, z in path], 0.1, colour)


def soroban_frame(b, colour):
    for x in (-2.3, 2.3):
        b.box((0.3, 0.6, 3.6), (x, 0, 1.8), colour)
    for z, thick in ((0.15, 0.3), (3.45, 0.3), (2.35, 0.2)):
        b.box((4.6, 0.56, thick), (0, 0, z), colour)
    for i in range(5):
        x = -1.64 + i * 0.82
        b.rod((x, 0, 0.2), (x, 0, 3.4), 0.05, WOOD)


def soroban_bead(b, five):
    for way in (-1, 1):
        b.rod((0, 0, 0), (0, 0, way * 0.17), 0.36, "#FF8FA8" if five else "#F5C542", 0.13)


def soroban_places(number):
    """Where the 25 beads go. Beads touching the bar are counted."""
    places = []
    for i, digit in enumerate(f"{number:05d}"[-5:]):
        x, digit = -1.64 + i * 0.82, int(digit)
        places.append((x, 0, 2.63 if digit >= 5 else 3.12))
        places += [(x, 0, 2.07 - k * 0.36 if k < digit % 5 else 0.48 + (3 - k) * 0.36) for k in range(4)]
    return places


def soroban(b, colour, s):  # the beads are the characters here, so no face
    """One bead worth 5 on top, four worth 1 below."""
    soroban_frame(b, colour)
    for i, place in enumerate(soroban_places(s.number)):
        b.place = Matrix.Translation(place)
        soroban_bead(b, i % 5 == 0)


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


KEYS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
            U="#85D7EF", V="#FFFFFF", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")


def calculator_body(b, colour, s):
    b.box((3, 0.5, 4.2), (0, 0, 2.1), colour, 0.14)
    b.box((2.5, 0.1, 1), (0, -0.24, 3.4), "#E6F1D0", 0.03)
    if s.face:
        b.face(0, 3.42, -0.29, 1.15)
    else:
        b.text("5 x 12 = 60", 0, 3.38, 0.42, -0.295)


def calculator_key(b, name):
    b.box((0.52, 0.24, 0.62), (0, 0, 0), KEYS[name], 0.06)
    b.text(name, 0, 0, 0.32, -0.125)


def key_place(i):
    return -0.96 + i % 4 * 0.64, -0.28, 2.4 - i // 4 * 0.8


def calculator(b, colour, s):
    calculator_body(b, colour, s)
    for i, name in enumerate(KEYS):
        b.place = Matrix.Translation(key_place(i))
        calculator_key(b, name)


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


def scissor_half(b, colour, side):
    """One blade and its handle, closed, with the screw at the middle of the world."""
    y = side * 0.07
    blade = [(x * side, z) for x, z in ((-0.2, -0.45), (0.2, -0.45), (0.2, 0.3), (-0.12, 2.7), (-0.2, 2.7))]
    place = b.place
    b.place = place @ Matrix.Translation((0, y, 0))
    b.plate([blade if side > 0 else blade[::-1]], 0.12, STEEL, 0.02)
    b.place = place
    b.tube([(-side * 0.42 + 0.42 * math.cos(a), y, -1.35 + 0.6 * math.sin(a))
            for a in (math.tau * i / 32 for i in range(33))], 0.13, colour)
    b.rod((0, y, -0.35), (-side * 0.25, y, -0.85), 0.17, colour)


def scissors(b, colour, s):  # too thin for a face
    for side in (-1, 1):
        b.place = Matrix.Translation((0, 0, 2.1)) @ Matrix.Rotation(side * math.radians(s.opening / 4), 4, "Y")
        scissor_half(b, colour, side)
    b.place = Matrix()
    b.rod((0, -0.2, 2.1), (0, 0.2, 2.1), 0.13, "#F5C542")


def glue_stick(b):
    b.rod((0, 0, 1.3), (0, 0, 2.55), 0.46, WHITE)
    b.rod((0, 0, 2.55), (0, 0, 2.95), 0.38, "#FFF6DC")


def glue_tube(b, colour, s):
    b.rod((0, 0, 0), (0, 0, 0.4), 0.55, INK)
    b.rod((0, 0, 0.4), (0, 0, 2.3), 0.52, colour)
    if s.face:
        b.face(0, 1.5, -0.49, 0.85)
    else:
        b.box((0.62, 0.04, 0.8), (0, -0.52, 1.4), WHITE, 0.01)


def glue(b, colour, s):
    glue_tube(b, colour, s)
    glue_stick(b)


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


# ------------------------------------------------------------------ MOVING
def frame_at(scene, seconds):
    return 1 + round(seconds * scene.render.fps / scene.render.fps_base)


def curves_of(obj):
    """The animation curves of an object, in any Blender version."""
    data = obj.animation_data
    if not data or not data.action:
        return []
    if hasattr(data.action, "layers"):  # Blender 4.4 and later
        return [c for layer in data.action.layers for strip in layer.strips
                for bag in strip.channelbags if bag.slot == data.action_slot for c in bag.fcurves]
    return list(data.action.fcurves)


def smooth(t, *points):
    """A value that eases between (seconds, value) points."""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return v0 + (v1 - v0) * k * k * (3 - 2 * k)
    return points[-1][1]


class Rig:
    """An animated prop: an empty with the prop's name, and moving parts under it."""

    def __init__(self, scene, kind, s):
        self.scene, self.kind, self.s, self.colour = scene, kind, s, PROPS[kind][1]
        self.handle = self.empty(kind.replace("_", " ").capitalize(), None)

    def link(self, obj, parent, place):
        self.scene.collection.objects.link(obj)
        obj.parent, obj.location = parent, place
        return obj

    def empty(self, name, parent, place=(0, 0, 0)):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_size = 0.5
        return self.link(obj, parent, place)

    def part(self, name, draw, parent=None, place=(0, 0, 0), on_floor=False):
        """draw is a function that fills a Builder."""
        builder = Builder()
        draw(builder)
        return self.link(builder.finish(name, on_floor), parent or self.handle, place)

    def whole(self, kind=None, parent=None, place=(0, 0, 0), colour=None):
        """A complete prop as one part, standing on the floor."""
        kind = kind or self.kind
        return self.part(kind.capitalize(), lambda b: MAKERS[kind](b, colour or PROPS[kind][1], self.s),
                         parent, place, True)

    # ---- three ways to animate
    def key(self, obj, path, seconds, value, ease="SINE", way="EASE_IN_OUT"):
        """One keyframe. ease and way describe the move from here to the next keyframe."""
        setattr(obj, path, value)
        frame = frame_at(self.scene, seconds)
        obj.keyframe_insert(path, frame=frame)
        for curve in curves_of(obj):
            if curve.data_path == path:
                for point in curve.keyframe_points:
                    if abs(point.co.x - frame) < 0.01:
                        point.interpolation, point.easing = ease, way

    def bake(self, obj, path, move, seconds):
        """Follow a formula: move(t) gives the value at t seconds. A key on every second frame."""
        last = frame_at(self.scene, seconds)
        for frame in sorted({*range(1, last, 2), last}):
            setattr(obj, path, move((frame - 1) / (last - 1) * seconds))
            obj.keyframe_insert(path, frame=frame)

    def hop(self, obj, start, height, length=0.5, home=(0, 0, 0), squash=0.15):
        home = Vector(home)
        self.key(obj, "location", start, home, "QUAD", "EASE_OUT")
        self.key(obj, "location", start + length / 2, home + Vector((0, 0, height)), "QUAD", "EASE_IN")
        self.key(obj, "location", start + length, home)
        self.squash(obj, start + length, squash)

    def squash(self, obj, when, amount=0.15):
        for shift, k in ((-0.04, 0), (0.07, 1), (0.18, -0.4), (0.3, 0)):
            self.key(obj, "scale", when + shift, (1 + k * amount / 2, 1 + k * amount / 2, 1 - k * amount))

    def waddle(self, obj, half, seconds, angle=12, steps=4, home=0.0):
        """Walk on the spot, rocking from one bottom corner to the other."""
        def lean(t):
            return math.radians(angle) * math.sin(math.tau * steps / 2 * t / seconds)

        def place(t):
            a = lean(t)
            corner = half if a > 0 else -half
            return home + corner - corner * math.cos(a), 0, corner * math.sin(a)

        self.bake(obj, "rotation_euler", lambda t: (0, lean(t), 0), seconds)
        self.bake(obj, "location", place, seconds)

    def bits(self, colour, times, places, gone, size=0.16):
        """Crumbs and shavings: they pop up one by one and vanish together."""
        for when, place in zip(times, places):
            bit = self.part("Bit", lambda b: b.ball((size, size, size * 0.7), (0, 0, size * 0.35), colour), place=place)
            for seconds, scale in ((0, 0.001), (when, 0.001), (when + 0.12, 1), (gone, 1), (gone + 0.25, 0.001)):
                self.key(bit, "scale", seconds, (scale,) * 3)

    def loop(self, seconds):
        """End every curve where it began, then repeat it for ever."""
        last = frame_at(self.scene, seconds)
        for obj in self.handle.children_recursive:
            for curve in curves_of(obj):
                points = curve.keyframe_points
                first = points[0].co.y
                if points[0].co.x > 1:
                    points.insert(1, first)
                if points[-1].co.x < last:
                    points.insert(last, first)
                curve.update()
                curve.modifiers.new("CYCLES")


# ------------------------------------------------------------------ THE ROUTINES
# One function per prop. Each returns how many seconds one round takes.
# Change the numbers and press Add again: that is the best way to learn animation.
def dance_pencil(r):
    """Sways, then jumps into a twirl."""
    body = r.whole()
    for t, lean in ((0, 0), (0.4, 9), (0.8, -9), (1.2, 9), (1.7, 0)):
        r.key(body, "rotation_euler", t, (0, math.radians(lean), 0))
    r.key(body, "rotation_euler", 1.9, (0, 0, 0))
    r.key(body, "rotation_euler", 2.7, (0, 0, math.tau), "CONSTANT")
    r.key(body, "rotation_euler", 3.5, (0, 0, 0))  # a whole turn looks the same as none
    r.hop(body, 1.9, 1.6, 0.8)
    return 3.5


def dance_eraser(r):
    """Rubs itself away to almost nothing, leaves crumbs, and pops back."""
    body = r.whole()
    rub = 3.0

    def across(t):
        return 1.1 * math.sin(math.tau * 5 * t / rub) if t < rub else 0

    r.bake(body, "location", lambda t: (across(t), 0, 0), 4.4)
    r.bake(body, "rotation_euler", lambda t: (0, 0.05 * math.cos(math.tau * 5 * t / rub) * (0.2 < t < rub - 0.2), 0), 4.4)
    r.key(body, "scale", 0, (1, 1, 1), "LINEAR")
    r.key(body, "scale", rub, (0.25,) * 3)
    r.key(body, "scale", rub + 0.7, (0.25,) * 3, "ELASTIC", "EASE_OUT")
    r.key(body, "scale", rub + 1.4, (1, 1, 1))
    dice_roll = random.Random(5)
    times = [0.3 + i * 0.19 for i in range(14)]
    r.bits("#C9D3E6", times, [(across(t) * 1.3, dice_roll.uniform(-1.3, -0.6), 0) for t in times], rub + 0.75)
    return 4.4


def dance_ruler(r):
    """Too stiff to bend, so it marches from corner to corner."""
    r.waddle(r.whole(), 2.8, 3.2, 9)
    return 3.2


def dance_set_square(r):
    """Its partner arrives, and two sides that are equally long finally meet."""
    a = r.whole("SET_SQUARE")
    b = r.whole("SET_SQUARE_60")
    wide = 4 * math.sqrt(2) / math.sqrt(3) / 2
    apart, touch = Vector((-2.6, 0, 0)), Vector((-math.sqrt(2) - 0.02, 0, math.sqrt(2)))
    r.key(a, "location", 0, apart)
    r.key(a, "location", 0.8, apart, "QUAD", "EASE_OUT")
    r.key(a, "location", 1.15, (apart + touch) / 2 + Vector((-0.4, 0, 1.6)), "QUAD", "EASE_IN")
    r.key(a, "location", 1.6, touch)
    r.key(a, "location", 3.6, touch)
    r.key(a, "location", 4.2, apart)
    for t, turn in ((0, 0), (0.8, 0), (1.6, 45), (3.6, 45), (4.2, 0)):
        r.key(a, "rotation_euler", t, (0, math.radians(turn), 0))
    for t, x in ((0, 1.2), (0.8, 1.2), (1.6, 0), (3.6, 0), (4.2, 1.2)):
        r.key(b, "location", t, (wide + x, 0, 0))
    for t in (2.0, 2.6):  # one happy hop each, together
        for obj, home in ((a, touch), (b, Vector((wide, 0, 0)))):
            r.key(obj, "location", t, home, "QUAD", "EASE_OUT")
            r.key(obj, "location", t + 0.2, home + Vector((0, 0, 0.5)), "QUAD", "EASE_IN")
            r.key(obj, "location", t + 0.4, home)
    return 4.8


def dance_set_square_60(r):
    r.waddle(r.whole(), 1.63, 2.4, 10)
    return 2.4


def dance_protractor(r):
    """The sun rises at 0 degrees, sets at 180, and comes back."""
    r.squash(r.whole(), 2.5, 0.1)
    sun = r.part("Sun", lambda b: b.ball((0.7,) * 3, (0, 0, 0), "#F5C542"))

    def path(t):
        angle = math.pi * smooth(t, (0.2, 0), (2.4, 1), (2.7, 1), (4.8, 0))
        return 3.05 * math.cos(angle), 0, 0.45 + 3.05 * math.sin(angle)

    r.bake(sun, "location", path, 5)
    return 5


def tutu(b):
    """Props can have props."""
    part = bmesh.new()
    count = 72
    rings = []
    for radius, drop, wave in ((0.2, 0, 0), (0.75, -0.04, 0.05), (1.3, -0.16, 0.15)):
        rings.append([part.verts.new((radius * math.cos(a), radius * math.sin(a), drop + wave * math.sin(a * 12)))
                      for a in (math.tau * i / count for i in range(count))])
    for inner, outer in zip(rings, rings[1:]):
        for i in range(count):
            j = (i + 1) % count
            part.faces.new((inner[i], outer[i], outer[j], inner[j]))
    b.merge(part, PINK, True)


def dance_compass(r):
    """The ballet: up on the needle, one leg out, and three pirouettes."""
    seconds, half = 6.0, 22.5
    foot = -LEG * math.sin(math.radians(half))

    def needle(t):
        return math.radians(smooth(t, (0.4, half), (1.1, 0), (4.7, 0), (5.4, half)))

    def pencil_leg(t):
        return -math.radians(smooth(t, (0.4, half), (1.1, 35), (1.8, 92), (2.5, 92), (3.0, 25),
                                    (3.5, 25), (4.1, 92), (4.7, 45), (5.4, half)))

    turn = r.empty("Pirouette", r.handle, (foot, 0, 0))  # turns on the needle point
    hinge = r.empty("Hinge", turn)
    r.part("Head", lambda b: compass_head(b, r.colour, r.s), hinge)
    r.part("Tutu", tutu, hinge, (0, 0, -0.62))
    legs = [r.part(name, lambda b, side=side: compass_leg(b, r.colour, side), hinge)
            for name, side in (("Needle leg", -1), ("Pencil leg", 1))]
    r.bake(hinge, "location", lambda t: (LEG * math.sin(needle(t)), 0, LEG * math.cos(needle(t))), seconds)
    r.bake(legs[0], "rotation_euler", lambda t: (0, needle(t), 0), seconds)
    r.bake(legs[1], "rotation_euler", lambda t: (0, pencil_leg(t), 0), seconds)
    r.bake(turn, "rotation_euler", lambda t: (0, 0, math.tau * smooth(t, (1.2, 0), (4.7, 3)) if t < seconds else 0), seconds)
    return seconds


def dance_notebook(r):
    """The page turns, and there is always another one."""
    r.whole()
    top = 11.05
    page = r.part("Page", lambda b: (setattr(b, "place", Matrix.Translation((0, -0.04, 0))),
                                     notebook_page(b, r.s, -0.05)), place=(0, 0, top))
    r.key(page, "rotation_euler", 0, (0, 0, 0))
    r.key(page, "rotation_euler", 1.0, (0, 0, 0), "SINE")
    r.key(page, "rotation_euler", 2.6, (math.radians(-355), 0, 0), "CONSTANT")
    r.key(page, "rotation_euler", 3.2, (0, 0, 0))
    return 3.2


def dance_paperclip(r):
    """Pure bounce."""
    body = r.whole()
    for start, height, length in ((0, 1.0, 0.5), (0.8, 1.0, 0.5), (1.6, 2.6, 0.9)):
        r.hop(body, start, height, length, squash=0.38)
    r.key(body, "rotation_euler", 1.6, (0, 0, 0))
    r.key(body, "rotation_euler", 2.5, (0, 0, math.tau), "CONSTANT")
    r.key(body, "rotation_euler", 3.2, (0, 0, 0))  # a whole turn looks the same as none
    return 3.2


def dance_soroban(r):
    """Counts through your numbers, one rod after another."""
    numbers = [int(n) for n in "".join(c if c.isdigit() else " " for c in r.s.counting).split()] or [2339]
    r.part("Frame", lambda b: soroban_frame(b, r.colour))
    beads = [r.part("Bead", lambda b, i=i: soroban_bead(b, i % 5 == 0), place=place)
             for i, place in enumerate(soroban_places(0))]
    each = 1.6
    steps = [0] + [n % 100000 for n in numbers] + [0]
    for i, bead in enumerate(beads):
        late = (4 - i // 5) * 0.12  # from the ones on the right to the big numbers on the left
        for n, (now, later) in enumerate(zip(steps, steps[1:])):
            start = n * each + 0.5 + late
            a, b = soroban_places(now)[i], soroban_places(later)[i]
            r.key(bead, "location", start, a, "BACK" if a != b else "SINE", "EASE_OUT")
            r.key(bead, "location", start + 0.3, b)
    return each * (len(steps) - 1)


def rose(b):
    b.rod((-0.75, 0, 0), (0.6, 0, 0.08), 0.035, "#4F9D4A")
    b.ball((0.3, 0.12, 0.08), (-0.1, 0, 0.1), "#4F9D4A")
    b.ball((0.42, 0.42, 0.42), (0.75, 0, 0.1), "#D94452")
    b.ball((0.24, 0.24, 0.24), (0.83, -0.12, 0.2), "#FF8FA8")


def dance_dice(r):
    """Tango for two: steps, a turn, and a very dramatic dip."""
    seconds = 8.0
    for side, colour in ((-1, "#FFFFFF"), (1, "#FFAFD0")):
        die = r.whole("DICE", colour=colour)
        if side < 0:
            r.part("Rose", rose, die, (0.05, -0.93, 0.52))

        def around(t):
            return math.tau * smooth(t, (3.6, 0), (5.6, 1))

        def lean(t, side=side):
            dip = smooth(t, (5.8, 0), (6.4, 1), (7.1, 1), (7.6, 0))
            rock = 0.13 * math.sin(math.tau * t) * (1 - dip) * (t < 5.8)
            return rock + dip * (0.6 if side > 0 else 0.25)

        def place(t, side=side):
            stroll = smooth(t, (0, 0), (0.9, 1.2), (1.4, 1.2), (2.3, -1.2), (2.8, -1.2), (3.5, 0))
            reach = 1.0 + 0.12 * smooth(t, (5.8, 0), (6.4, 1), (7.1, 1), (7.6, 0))
            a = around(t)
            tilt = lean(t)
            hop = 0.22 * abs(math.sin(math.tau * t)) * (t < 3.5)
            lift = 0.75 * abs(math.sin(tilt)) if side < 0 else 0.75 * math.sin(abs(tilt))
            return stroll + side * reach * math.cos(a), side * reach * math.sin(a), hop + lift

        r.bake(die, "location", place, seconds)
        r.bake(die, "rotation_euler", lambda t, side=side: (0, lean(t, side), -side * 0.45 + around(t) * (t < seconds)
                                                            - math.tau * (t >= 5.6)), seconds)
    return seconds


def dance_calculator(r):
    """Every piece gets its turn."""
    r.part("Body", lambda b: calculator_body(b, r.colour, r.s))
    for i, name in enumerate(KEYS):
        x, y, z = key_place(i)
        button = r.part(f"Key {name}", lambda b, name=name: calculator_key(b, name), place=(x, y, z))
        for start in (0.2 + i * 0.22, 3.2 + (i % 4) * 0.08):
            for shift, push in ((0, 0), (0.07, 0.15), (0.24, 0)):
                r.key(button, "location", start + shift, (x, y + push, z))
    return 4


def dance_magnifier(r):
    """Looks left, looks right, then has a good look at you."""
    body = r.whole()
    for t, x, lean, turn, size in ((0, 0, 0, 0, 1), (0.6, -1.3, -16, 18, 1), (1.2, -1.3, -16, 18, 1), (1.9, 1.3, 16, -18, 1),
                                   (2.5, 1.3, 16, -18, 1), (3.1, 0, 0, 0, 1.3), (3.8, 0, 0, 0, 1.3), (4.3, 0, 0, 0, 1)):
        r.key(body, "location", t, (x, 0, 0), "BACK")
        r.key(body, "rotation_euler", t, (0, math.radians(lean), math.radians(turn)), "BACK")
        r.key(body, "scale", t, (size,) * 3, "BACK")
    return 4.5


def dance_scissors(r):
    """Snip, snip, kick! A can-can on two loops."""
    body = r.empty("Dancer", r.handle)
    screw = r.empty("Screw", body, (0, 0, 2.1))
    r.part("Pin", lambda b: b.rod((0, -0.2, 0), (0, 0.2, 0), 0.13, "#F5C542"), screw)
    seconds = 4.0

    def open_by(t):
        return math.radians(13 - 10 * math.cos(math.tau * 2 * t))

    for side in (-1, 1):
        half = r.part("Blade", lambda b, side=side: scissor_half(b, r.colour, side), screw)
        r.bake(half, "rotation_euler", lambda t, side=side: (0, side * open_by(t), 0), seconds)
    r.bake(body, "rotation_euler", lambda t: (0, 0.3 * math.sin(math.tau * t / 2), 0.35 * math.sin(math.tau * t / 4)), seconds)
    r.bake(body, "location", lambda t: (0.8 * math.sin(math.tau * t / 4), 0, 0.15 + 0.55 * abs(math.sin(math.tau * t))), seconds)
    return seconds


def dance_glue(r):
    """Up, up, up... and shy again."""
    body = r.empty("Body", r.handle)
    r.part("Tube", lambda b: glue_tube(b, r.colour, r.s), body)
    stick = r.part("Stick", glue_stick, body)
    for t, up in ((0, -0.6), (0.5, -0.6), (0.8, -0.2), (1.1, -0.2), (1.4, 0.2), (1.7, 0.2), (2.0, 0.6), (3.0, 0.6), (3.3, -0.6)):
        r.key(stick, "location", t, (0, 0, up), "BACK", "EASE_OUT")
    for t in (0.6, 1.2, 1.8):
        r.squash(body, t, 0.1)
    r.hop(body, 2.3, 0.7, 0.5)
    return 3.8


def dance_sharpener(r):
    """A pencil visits. It tickles."""
    body = r.whole()
    slide = r.empty("Visit", r.handle, (6, 0, 0.5))
    twist = r.empty("Twist", slide)
    twist.scale = (0.6,) * 3
    twist.rotation_euler = (0, -math.pi / 2, 0)  # lying down, tip to the left
    pencil_part = r.whole("PENCIL", twist, (0, 0, 0))
    seconds = 5.0
    away, inside = 5.2, 3.3
    for t, x in ((0, away), (0.3, away), (1.0, inside), (3.4, inside), (4.1, away)):
        r.key(slide, "location", t, (x, 0, 0.5))
    r.key(pencil_part, "rotation_euler", 1.1, (0, 0, 0), "SINE")
    r.key(pencil_part, "rotation_euler", 3.3, (0, 0, math.tau * 4), "CONSTANT")
    r.key(pencil_part, "rotation_euler", seconds, (0, 0, 0))
    r.bake(body, "rotation_euler", lambda t: (0, 0.05 * math.sin(math.tau * 6 * t) * (1.1 < t < 3.3), 0), seconds)
    chance = random.Random(2)
    r.bits(WOOD, [1.3 + i * 0.17 for i in range(12)],
           [(chance.uniform(-1.2, 0.9), chance.uniform(-1.4, -0.7), 0) for _ in range(12)], 4.3, 0.22)
    return seconds


DANCES = {name[6:].upper(): f for name, f in list(globals().items()) if name.startswith("dance_")}
# how much room a routine needs when they are lined up, in cubes
STAGE_WIDTH = dict(PENCIL=2, RULER=6, SET_SQUARE=9, SET_SQUARE_60=4, PROTRACTOR=7, COMPASS=10, NOTEBOOK=7,
                   PAPERCLIP=2.5, SOROBAN=5, DICE=6.5, CALCULATOR=3.2, SCISSORS=5, GLUE=1.6, SHARPENER=8)


def perform(scene, kind, s):
    """Add a prop with its routine. Returns its empty and the seconds one round takes."""
    rig = Rig(scene, kind, s)
    seconds = DANCES[kind](rig)
    rig.loop(seconds)
    return rig.handle, seconds


def clear(objects):
    datas = {o.data for o in objects if o.data}
    actions = {o.animation_data.action for o in objects if o.animation_data and o.animation_data.action}
    for obj in objects:
        bpy.data.objects.remove(obj)
    bpy.data.batch_remove([d for d in datas | actions if d.users == 0])


# ------------------------------------------------------------------ STAGE
SIZES = {"TALL": (1080, 1920), "WIDE": (1920, 1080), "SQUARE": (1080, 1080)}


def backdrop_material(colour, size, grid):
    mat = bpy.data.materials.new("Prop_backdrop")
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color = colour
    bsdf.inputs["Roughness"].default_value = 1
    if not grid:
        return mat

    def sums(kind, a, b=0.0):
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
    lines = [sums("LESS_THAN", sums("FRACT", sums("MULTIPLY", split.outputs[i], size[i] / 60)), 0.045) for i in (0, 1)]
    mix = nodes.new("ShaderNodeMixRGB")
    links.new(sums("MAXIMUM", *lines), mix.inputs[0])
    mix.inputs[1].default_value = colour
    mix.inputs[2].default_value = (colour[0] * 0.72, colour[1] * 0.78, colour[2] * 0.9, 1)
    links.new(mix.outputs[0], bsdf.inputs["Base Color"])
    return mat


def build_stage(kind, source):
    """A scene of its own for one prop, framed so the whole routine stays in the picture."""
    name = f"Prop {PROPS[kind][0].split(' (')[0]}"
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    clear(list(scene.collection.all_objects))
    s = scene.pento_props
    if s != source:
        for item in source.bl_rna.properties.keys():
            if item not in ("rna_type", "name"):
                setattr(s, item, getattr(source, item))
    s.kind = kind
    r = scene.render
    r.fps, r.fps_base = 30, 1
    r.resolution_x, r.resolution_y = size = SIZES[s.shape]
    r.resolution_percentage = 100
    if s.animated:
        top, seconds = perform(scene, kind, s)
        scene.frame_start, scene.frame_end = 1, frame_at(scene, seconds) - 1  # the next frame equals the first
    else:
        top = make(kind, s)
        scene.collection.objects.link(top)
        scene.frame_start = scene.frame_end = 1

    # look at the whole routine to find how much room it needs
    tilt = math.radians(9)
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    xs, ys = [], []
    for step in range(13):
        layer = scene.view_layers[0]
        scene.frame_set(1 + round((scene.frame_end - 1) * step / 12))
        layer.update()
        for obj in [top] + top.children_recursive:
            if obj.type == "MESH":
                ready = obj.evaluated_get(layer.depsgraph)
                for corner in obj.bound_box:
                    point = ready.matrix_world @ Vector(corner)
                    xs.append(point.x)
                    ys.append(point.dot(up))
    scene.frame_set(1)
    unit = max((max(xs) - min(xs)) / (size[0] * 0.78), (max(ys) - min(ys)) / (size[1] * (0.55 if s.shape == "TALL" else 0.74)))
    middle = Vector(((min(xs) + max(xs)) / 2, 0, 0)) + up * (min(ys) + max(ys)) / 2

    def add(label, data, place, turn=(0, 0, 0)):
        obj = bpy.data.objects.new(label, data)
        scene.collection.objects.link(obj)
        obj.location, obj.rotation_euler = place, turn
        return obj

    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", unit * max(size), 600
    scene.camera = add("Camera", cam, middle + Vector((0, -math.cos(tilt), math.sin(tilt))) * 150, (math.pi / 2 - tilt, 0, 0))
    for label, energy, turn in (("Sun", 2.0, (50, 0, -35)), ("Fill", 0.6, (70, 0, 45))):
        light = bpy.data.lights.new(label, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(30), (1, 0.96, 0.92)
        add(label, light, (-6, -8, 12), [math.radians(a) for a in turn])
    colour = rgba("#85D7EF" if PROPS[kind][1] == WHITE else PROPS[kind][1])
    colour = (*[(c + (1 - c) * 0.6) * 0.93 for c in colour[:3]], 1)
    bend = [(8 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(25))]
    outline = [(-200, 0)] + bend + [(14, 200)]
    mesh = bpy.data.meshes.new("Backdrop")
    mesh.from_pydata([(x, y, z) for y, z in outline for x in (-200, 200)], [],
                     [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(outline) - 1)])
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.materials.append(backdrop_material(colour, size, s.grid))
    add("Backdrop", mesh, (0, 0, 0))

    world = scene.world = scene.world or bpy.data.worlds.new("Prop_World")
    if world.node_tree is None:
        world.use_nodes = True
    sky = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if sky:
        sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.8, 0.8, 0.82, 1), 0.75
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    r.filepath = os.path.join(s.frames, kind.lower(), "frame_")
    return scene


# ------------------------------------------------------------------ PANEL
def stage_of(scene):
    """The floor height and scale of a scene made by the thumbnail or reel script."""
    art = next((o for o in scene.collection.all_objects
                if o.type == "EMPTY" and o.name.split(".")[0] == "Art"), None)
    return (art.location.z, art.scale.x) if art else (0.0, 1.0)


class PentoPropSettings(bpy.types.PropertyGroup):
    kind: bpy.props.EnumProperty(name="Prop", items=[(k, v[0], "") for k, v in PROPS.items()])
    animated: bpy.props.BoolProperty(name="Animated", default=True, description="Add it with its looping routine")
    counting: bpy.props.StringProperty(name="Counts", default="5 12 60 2339",
                                       description="Numbers the animated soroban shows, one after another")
    shape: bpy.props.EnumProperty(name="Picture", items=[("TALL", "Tall 1080 x 1920", ""), ("WIDE", "Wide 1920 x 1080", ""),
                                                         ("SQUARE", "Square 1080 x 1080", "")])
    grid: bpy.props.BoolProperty(name="Notebook grid", default=True)
    frames: bpy.props.StringProperty(name="Frames folder", subtype="DIR_PATH", default="//prop_frames/",
                                     **({"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}}
                                        if bpy.app.version >= (4, 5, 0) else {}))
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
            if s.animated:
                obj, _ = perform(scene, kind, s)
                wide = STAGE_WIDTH.get(kind, 5.5)
            else:
                obj = make(kind, s)
                scene.collection.objects.link(obj)
                wide = obj.dimensions.x
            half = wide * scale / 2
            if self.every:
                x += half
            obj.location = (x, scene.cursor.location.y, floor)
            obj.scale = (scale,) * 3
            if s.flat and not s.animated:  # on its back, resting on the floor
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
        scene, home = context.scene, (context.scene.frame_start, context.scene.frame_end)
        for kind in PROPS:
            if s.animated:
                top, seconds = perform(scene, kind, s)
                scene.frame_start, scene.frame_end = 1, frame_at(scene, seconds)
            else:
                top = make(kind, s)
                scene.collection.objects.link(top)
            family = [top] + top.children_recursive
            for obj in family:
                obj.select_set(True)
            # one clip called "Scene" holds the whole routine
            extra = {"export_animation_mode": "SCENE", "export_force_sampling": True,
                     "export_anim_scene_split_object": False} if s.animated else {}
            bpy.ops.export_scene.gltf(filepath=os.path.join(folder, f"{kind.lower()}.glb"), export_format="GLB",
                                      use_selection=True, export_animations=s.animated, **extra)
            clear(family)
        scene.frame_start, scene.frame_end = home
        for obj in chosen:
            obj.select_set(True)
        self.report({"INFO"}, f"Saved {len(PROPS)} props to {folder}")
        return {"FINISHED"}


class PENTO_OT_prop_stage(bpy.types.Operator):
    bl_idname = "pento_props.stage"
    bl_label = "Build a stage for this prop"
    bl_description = "A new scene with camera, light and backdrop. Building the same prop again replaces it"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.pento_props
        scene = build_stage(s.kind, s)
        if context.window:
            context.window.scene = scene
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.type = "RENDERED"
        self.report({"INFO"}, f"{scene.frame_end} frames. Press Space to play")
        return {"FINISHED"}


class PENTO_OT_prop_render(bpy.types.Operator):
    bl_idname = "pento_props.render"
    bl_label = "Render frames"
    bl_description = "Saves this stage as it is now, without rebuilding. Esc stops it"

    def execute(self, context):
        scene = context.scene
        if not scene.name.startswith("Prop ") or not scene.camera:
            self.report({"ERROR"}, "Build a stage first")
            return {"CANCELLED"}
        if scene.render.filepath.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a frames folder and build again")
            return {"CANCELLED"}
        if bpy.app.background:
            bpy.ops.render.render(animation=True)
        else:
            bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
        return {"FINISHED"}


class PENTO_PT_props(bpy.types.Panel):
    bl_label = "Pento Lab props"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Props"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_props
        layout.prop(s, "kind")
        layout.prop(s, "animated")
        if s.kind in ("COMPASS", "SCISSORS") and not s.animated:
            layout.prop(s, "opening")
        if s.kind == "SOROBAN":
            layout.prop(s, "counting" if s.animated else "number")
        layout.prop(s, "face")
        if not s.animated:
            layout.prop(s, "flat")
        layout.operator("pento_props.add", text="Add this prop").every = False
        layout.operator("pento_props.add", text="Add all, side by side").every = True
        layout.separator()
        for name in ("shape", "grid", "frames"):
            layout.prop(s, name)
        layout.operator("pento_props.stage")
        layout.operator("pento_props.render")
        layout.separator()
        layout.prop(s, "folder")
        layout.operator("pento_props.export")


CLASSES = (PentoPropSettings, PENTO_OT_prop_add, PENTO_OT_prop_export, PENTO_OT_prop_stage,
           PENTO_OT_prop_render, PENTO_PT_props)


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