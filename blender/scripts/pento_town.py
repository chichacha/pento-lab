"""
Pento Town: reusable town pieces for Blender (written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Town" tab.
2. Choose what you need:
     Add this piece        one object at the 3D cursor. G moves, R turns, S scales.
     Build the map         a new scene made from one of the maps below. Change a map, build again!
     Shots                 one camera for every nice spot. Click a name to look through it.
     Time of day           day, sunset or night, without building again
     Look closer           a new camera for whatever you have selected
     Render this still     a big, sharp picture of what the camera sees
     Make asset library    every piece in Blender's Asset Browser, to drag into any scene
     Export for the web    one .glb per piece, plus town.json describing them all

Sizes that hold the town together (please keep them, so everything always fits):
     1 unit = 1 cube of a character
     1 tile = 5 x 5 cubes, and the canal is one tile wide, so Uncle Straight can be a bridge
     streets are at z = 0, and every piece has its origin on the ground in its middle
     doors face -y, the same way as the characters' faces
"""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME: THE MAPS
# One sign is one tile. Neighbouring road signs join up by themselves.
#   .  grass          *  trees          +  square         o  fountain
#   #  road           %  crossing       =  bridge         ~  canal
#   h  house          s  shop           H  town house     A  cafe
#   B  bus stop       K  park path      Q  balloon tree   J  playground
#   C  clock tower    D  the workshop   M  windmill       a space is the sea
#   F I L N P T U V W X Y Z   that character's home
#   f i l n p t u v w x y z   the coast: five signs in that character's shape make a cape
ISLAND = [
    "            uu  w      ",
    "vvv     pp   u  ww  i  ",
    "  v    ppp  uu   ww i  ",
    "  v*I.*#F*H~*U*#T.**i  ",
    "   h.*h#..s~s..#..h*i  ",
    "t  *HHA#HH.~.HH#HH..i  ",
    "ttt####%#B#=###%####   ",
    "t  L.*h#++C~KKK#.V.*   ",
    "   *P.s#+o+~KQK#s.h.   ",
    " y .*hH#+++~KKK#H*W*   ",
    " y N.**#D.*~*.J#.*.h x ",
    " yy####%###~###%####xxx",
    " y *h.X#.H*~*s.#Y.h* x ",
    "   .**.#*h.~.h*#.**M   ",
    "   ..Z*#*..~..*#*..*   ",
    "  ff    l    zz   nnn  ",
    " ff  llll    z      nn ",
    "  f         zz         ",
]
TOWN = [
    "*h*#T*~U*#h",
    "F.s#..~..#s",
    "####%#=#%##",
    "I.*#V*~W.#Y",
    "*h.#..~.*#.",
    "s+o#L.~N.#+",
    "P.*#.*~*.#Z",
    "#####%~%###",  # the missing bridge!
    "*h.X.*~.h*s",
]
# A solved 10 x 6 puzzle as a town: every neighbourhood is one piece.
PUZZLE = ["PPIIIIINNN", "PPPZZXNNWW", "TTTZXXXWWL", "VTZZFXUWUL", "VTFFFYUUUL", "VVVFYYYYLL"]

TILE = 5.0
COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1")
ROOFS = {"TEAL": "#45AF9C", "ORANGE": "#FBB040", "CORAL": "#EF7B62", "PURPLE": "#8F73C4"}
LEAVES = {"GREEN": "#6DAF48", "DEEP": "#2F9272", "YELLOW": "#D8CF4C"}
GRASS, ASPHALT, PAVING, KERB = "#A3CF6E", "#97929B", "#F5D29B", "#FFF3DC"
WATER, FOAM, BANK, WALL = "#50BFBA", "#A9E3DC", "#BC8862", "#F5CFA2"
GLASS, METAL, WOOD, RED = "#47708C", "#23595B", "#A5673F", "#E2503F"
WHITE, INK, GOLD = "#FFFFFF", "#33323F", "#F6BC36"
SAND, SEA, LIGHT, LAMP, MOON = "#F7DDA6", "#3FA9B3", "#FFDC8C", "#FFE9A8", "#FFF0C4"
SHAPES = {  # (column, row), row 0 is the top
    "F": [(1, 0), (2, 0), (0, 1), (1, 1), (1, 2)], "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)], "N": [(1, 0), (1, 1), (0, 2), (1, 2), (0, 3)],
    "P": [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)], "T": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)],
    "U": [(0, 0), (2, 0), (0, 1), (1, 1), (2, 1)], "V": [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)],
    "W": [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)], "X": [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
    "Y": [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)], "Z": [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)],
}


# ------------------------------------------------------------------ BUILDING BLOCKS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def darker(hex_colour, amount):
    h = hex_colour.lstrip("#")
    return "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - amount)):02X}" for i in (0, 2, 4))


def blend(a, b, k):
    """A colour between two others."""
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02X}" for i in (0, 2, 4))


CLAY = {"dents": (1.1, 0.16, 0.55), "thumbs": (4.5, 0.045, 0.7), "grain": (38.0, 0.005, 0.8)}  # scale, depth, strength


def clay(mat, is_ground, deep=1.0):
    """Makes a plain material look modelled by hand: soft dents, thumb marks, grain and uneven colour."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf or nodes.get("Clay shade") or bsdf.inputs["Roughness"].default_value < 0.5:
        return
    if is_ground:  # one skin over all the tiles, so no seams show
        where = nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    else:  # a different patch for every object, so no two are alike
        shift = nodes.new("ShaderNodeVectorMath")
        far = nodes.new("ShaderNodeMath")
        far.operation, far.inputs[1].default_value = "MULTIPLY", 60
        links.new(nodes.new("ShaderNodeObjectInfo").outputs["Random"], far.inputs[0])
        links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], shift.inputs[0])
        links.new(far.outputs[0], shift.inputs[1])
        where = shift.outputs[0]

    def noise(scale):
        node = nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = scale, 3
        links.new(where, node.inputs["Vector"])
        return node.outputs[0]

    normal = None
    for name, (scale, depth, _) in CLAY.items():
        bump = nodes.new("ShaderNodeBump")
        bump.name = f"Clay {name}"
        bump.inputs["Distance"].default_value = depth * deep
        links.new(noise(scale), bump.inputs["Height"])
        if normal:
            links.new(normal, bump.inputs["Normal"])
        normal = bump.outputs["Normal"]
    links.new(normal, bsdf.inputs["Normal"])
    shade = nodes.new("ShaderNodeMapRange")
    shade.name = "Clay shade"
    shade.inputs["From Min"].default_value, shade.inputs["From Max"].default_value = 0.3, 0.7
    tone = nodes.new("ShaderNodeHueSaturation")
    tone.name = "Clay tone"
    tone.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
    links.new(noise(0.35 if is_ground else 1.3), shade.inputs["Value"])
    links.new(shade.outputs[0], tone.inputs["Value"])
    links.new(tone.outputs[0], bsdf.inputs["Base Color"])
    set_clay_on(mat, next((c.pento_town.clay for c in bpy.data.scenes if hasattr(c, "pento_town")), 1))


def set_clay_on(mat, strength):
    nodes = mat.node_tree.nodes if mat.node_tree else {}
    if "Clay shade" in nodes:
        for name, (_, _, most) in CLAY.items():
            nodes[f"Clay {name}"].inputs["Strength"].default_value = min(1, most * strength)
        nodes["Clay shade"].inputs["To Min"].default_value = 1 - 0.09 * strength
        nodes["Clay shade"].inputs["To Max"].default_value = 1 + 0.07 * strength


def plain_colours(on):
    """glTF files cannot hold the clay, so it is unplugged while exporting."""
    for mat in bpy.data.materials:
        nodes = mat.node_tree.nodes if mat.node_tree else {}
        if "Window light" in nodes:
            glow = next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
            for old in list(glow.links):
                mat.node_tree.links.remove(old)
            if not on:
                mat.node_tree.links.new(nodes["Window light"].outputs[0], glow)
        if "Clay tone" in nodes:
            bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            for socket, node, out in (("Base Color", "Clay tone", 0), ("Normal", "Clay grain", "Normal")):
                for old in list(bsdf.inputs[socket].links):
                    mat.node_tree.links.remove(old)
                if not on:
                    mat.node_tree.links.new(nodes[node].outputs[out], bsdf.inputs[socket])


def material(hex_colour):
    """One colour of clay. Change Town_#... in the Material tab and the whole town follows."""
    name = f"Town_{hex_colour}"
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = mat.diffuse_color = rgba(hex_colour)
        bsdf.inputs["Roughness"].default_value = 0.25 if hex_colour == GLASS else 0.55 if hex_colour in (WATER, SEA, FOAM) else 0.85
        if hex_colour in (LIGHT, LAMP, MOON):
            bsdf.inputs["Emission Color"].default_value = rgba(hex_colour)
            bsdf.inputs["Emission Strength"].default_value = {LIGHT: 0.9, MOON: 0.92}.get(hex_colour, 0)
        if hex_colour == GLASS:  # after dark most houses have their lights on, and some are asleep
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            awake, bright = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
            awake.operation, bright.operation, bright.name = "GREATER_THAN", "MULTIPLY", "Window light"
            awake.inputs[1].default_value, bright.inputs[1].default_value = 0.3, 0
            links.new(nodes.new("ShaderNodeObjectInfo").outputs["Random"], awake.inputs[0])
            links.new(awake.outputs[0], bright.inputs[0])
            links.new(bright.outputs[0], bsdf.inputs["Emission Strength"])
            bsdf.inputs["Emission Color"].default_value = rgba("#FFC766")
            bsdf.inputs["Emission Strength"].default_value = 0
        clay(mat, hex_colour in (GRASS, ASPHALT, PAVING, WATER, SEA, FOAM, BANK))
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


def window(b, x, z, front, wide=0.8, high=0.8):
    """On a wall that faces -y. front is where the wall is."""
    b.box((wide + 0.2, 0.14, high + 0.2), (x, front - 0.03, z), KERB, 0.03)
    b.box((wide, 0.08, high), (x, front - 0.09, z), GLASS, 0.02)
    b.box((0.07, 0.06, high), (x, front - 0.13, z), KERB, 0)
    b.box((wide, 0.06, 0.07), (x, front - 0.13, z), KERB, 0)
    b.box((wide + 0.36, 0.24, 0.12), (x, front - 0.09, z - high / 2 - 0.12), KERB, 0.03)


def door(b, x, front, colour, high=1.15):
    b.box((0.94, 0.14, high + 0.1), (x, front - 0.03, high / 2 + 0.05), KERB, 0.03)
    b.box((0.74, 0.12, high), (x, front - 0.08, high / 2), colour, 0.04)
    b.ball((0.11,) * 3, (x + 0.22, front - 0.17, high * 0.48), GOLD)
    b.box((1.1, 0.5, 0.1), (x, front - 0.25, 0.05), KERB, 0.03)


def facing(b, side):
    """Draw the next parts on the right (1) or left (-1) wall, as if it were the front."""
    b.place = Matrix.Rotation(side * math.pi / 2, 4, "Z")


# ------------------------------------------------------------------ PIECES: GROUND
def ground(b, top, sides=BANK):
    b.box((TILE, TILE, 1.4), (0, 0, -0.7), sides, 0)
    b.box((TILE, TILE, 0.12), (0, 0, -0.05), top, 0)


def tile_grass(b, s):
    ground(b, GRASS)


def tile_plaza(b, s):
    """25 paving stones: five squares by five squares, of course."""
    ground(b, darker(PAVING, 0.1))
    for i in range(5):
        for j in range(5):
            b.box((0.94, 0.94, 0.12), (i - 2, j - 2, 0.03), PAVING if (i + j) % 2 else KERB, 0.03)


def tile_canal(b, s):
    b.box((TILE, TILE, 0.4), (0, 0, -1.2), WATER, 0)
    chance = random.Random(4)
    for _ in range(9):
        x, y = chance.uniform(-2.2, 2.2), chance.uniform(-2, 2)
        b.box((0.06, chance.uniform(0.35, 0.9), 0.02), (x, y, -0.995), FOAM, 0)


def road(b, arms):
    """arms: which sides the road leaves by, out of N, E, S and W."""
    ground(b, ASPHALT)
    place = b.place.copy()
    for i, side in enumerate("NWSE"):  # each step is a quarter turn to the left
        b.place = place @ Matrix.Rotation(i * math.pi / 2, 4, "Z")
        if side in arms:
            for y in (1.0, 2.0):
                b.box((0.12, 0.55, 0.02), (0, y, 0.012), KERB, 0)
        else:
            b.box((3, 1, 0.16), (0, 2, 0.08), PAVING, 0)
            b.box((3.0, 0.16, 0.2), (0, 1.48, 0.1), KERB, 0)
        b.box((1, 1, 0.16), (2, 2, 0.08), PAVING, 0)
        if side in arms:
            for x in (-1.48, 1.48):
                b.box((0.16, 1.08, 0.2), (x, 1.96, 0.1), KERB, 0)
    b.place = place


def road_straight(b, s):
    road(b, "NS")


def road_corner(b, s):
    road(b, "NE")


def road_junction(b, s):
    road(b, "NES")


def road_crossroads(b, s):
    road(b, "NESW")


def road_end(b, s):
    road(b, "N")


def road_crossing(b, s):
    ground(b, ASPHALT)
    for x in (-2, 2):
        b.box((1, TILE, 0.16), (x, 0, 0.08), PAVING, 0)
        b.box((0.16, TILE, 0.2), (x * 0.74, 0, 0.1), KERB, 0)
    for i in range(5):  # five stripes
        b.box((0.36, 1.7, 0.02), ((i - 2) * 0.58, 0, 0.012), KERB, 0)


def bridge(b, s):
    """For the days Uncle Straight is having a rest. Runs from south to north."""
    tile_canal(b, s)
    b.box((3.6, TILE, 0.3), (0, 0, -0.15), ASPHALT, 0)
    for x in (-1.75, 1.75):
        b.box((0.5, TILE, 0.4), (x, 0, 0.05), PAVING, 0)
        for y in range(-2, 3):  # five posts
            b.box((0.24, 0.24, 0.8), (x, y, 0.6), WHITE, 0.05)
        b.box((0.3, TILE, 0.18), (x, 0, 1.02), RED, 0.05)
    for y in (-1.6, 0, 1.6):
        b.box((0.12, 0.6, 0.02), (0, y, 0.012), KERB, 0)
    for y in (-1.4, 1.4):
        b.box((3.2, 0.5, 0.9), (0, y, -0.7), BANK, 0.05)


# ------------------------------------------------------------------ PIECES: BUILDINGS
def home(b, letter):
    """A house in the shape of the one who lives there. Fits on one tile."""
    size, deep = 1.55, 2.4
    cells, colour = SHAPES[letter], COLOURS[letter]
    wide, high = max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1
    bottom = [c for c, r in cells if r == high - 1]
    entry = min(bottom, key=lambda c: abs(c - (wide - 1) / 2))
    front = -deep / 2
    for c, r in cells:
        x, z = (c - (wide - 1) / 2) * size, (high - r - 0.5) * size
        b.box((size * 0.985, deep, size * 0.985), (x, 0, z), colour, 0.1)
        if r == high - 1 and c == entry:
            door(b, x, front, darker(colour, 0.45))
        else:
            window(b, x, z + 0.04, front, 0.72, 0.72)
        for side in (-1, 1):
            if (c + side, r) not in cells:
                facing(b, side)
                window(b, 0, z + 0.04, -(side * x + size / 2) + 0.01, 0.72, 0.72)
                b.place = Matrix()
        if (c, r - 1) not in cells:  # open to the sky: a chunky roof
            top = z + size / 2
            b.box((size + 0.34, deep + 0.4, 0.42), (x, 0, top + 0.12), darker(colour, 0.3), 0.16)
    # the owner's letter, on a sign beside the door
    x = (entry - (wide - 1) / 2) * size + 0.9
    b.rod((x, front - 0.75, 0), (x, front - 0.75, 0.75), 0.05, WOOD)
    b.box((0.62, 0.12, 0.56), (x, front - 0.77, 0.95), KERB, 0.05)
    b.text(letter, x, 0.95, 0.46, front - 0.84)


def building(b, s, roof):
    b.box((3.9, 3.1, 2.7), (0, 0, 1.35), WALL, 0.12)
    b.box((4.0, 3.2, 0.3), (0, 0, 0.15), darker(WALL, 0.18), 0.06)
    b.box((4.5, 3.7, 0.62), (0, 0, 2.95), roof, 0.26)
    b.box((3.3, 1.5, 0.4), (0, 0.65, 3.35), roof, 0.18)  # an L of five squares would fit here too
    b.box((1.5, 2.6, 0.4), (-0.9, 0.1, 3.35), roof, 0.18)
    b.box((0.55, 0.55, 0.9), (1.45, 0.9, 3.6), WALL, 0.06)
    b.box((0.75, 0.75, 0.2), (1.45, 0.9, 4.1), roof, 0.07)
    for side in (-1, 1):
        facing(b, side)
        for x in (-0.75, 0.75):
            window(b, x, 1.6, -1.95)
        b.place = Matrix()


def house(b, s):
    roof = ROOFS[s.roof]
    building(b, s, roof)
    door(b, 0, -1.55, darker(roof, 0.25), 1.35)
    for x in (-1.25, 1.25):
        window(b, x, 1.6, -1.55)
        b.box((1.05, 0.3, 0.26), (x, -1.75, 0.98), WOOD, 0.05)
        for i in range(3):
            b.ball((0.26,) * 3, (x - 0.32 + i * 0.32, -1.78, 1.16), (WHITE, RED, GOLD)[i])


def shop(b, s):
    roof = ROOFS[s.roof]
    building(b, s, roof)
    door(b, -1.2, -1.55, darker(roof, 0.25), 1.35)
    b.box((2.0, 0.14, 1.3), (0.65, -1.58, 1.0), KERB, 0.04)
    b.box((1.8, 0.1, 1.1), (0.65, -1.64, 1.0), GLASS, 0.02)
    b.place = Matrix.Translation((0, -1.5, 2.25)) @ Matrix.Rotation(math.radians(28), 4, "X")
    for i in range(9):  # a striped awning
        b.box((0.42, 1.2, 0.12), ((i - 4) * 0.42, -0.6, 0), roof if i % 2 else WHITE, 0.03)
    b.place = Matrix()


# ------------------------------------------------------------------ PIECES: NATURE
def tree_round(b, s):
    leaf = LEAVES[s.leaf]
    b.rod((0, 0, 0), (0, 0, 1.2), 0.2, WOOD, 0.15)
    b.ball((2.3, 2.3, 2.9), (0, 0, 2.35), leaf)


def tree_tall(b, s):
    """A pudding of a tree, like the ones by the canal."""
    leaf = LEAVES[s.leaf]
    b.rod((0, 0, 0), (0, 0, 1), 0.2, WOOD)
    b.rod((0, 0, 1.35), (0, 0, 2.5), 0.95, leaf, sides=32)
    b.ball((1.9, 1.9, 1.3), (0, 0, 1.35), leaf)
    b.ball((1.9, 1.9, 1.6), (0, 0, 2.5), leaf)


def tree_pento(b, s):
    """A topiary of five cubes. The gardener is very proud."""
    leaf = LEAVES[s.leaf]
    b.rod((0, 0, 0), (0, 0, 0.7), 0.16, WOOD)
    for x, z in ((0, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
        b.box((0.88, 0.88, 0.88), (x * 0.86, 0, 1.05 + z * 0.86), leaf, 0.16)


def bush(b, s):
    leaf = LEAVES[s.leaf]
    lumps = ((-0.55, 0, 0.9), (0.5, 0.1, 1.05), (0, -0.4, 0.85), (0.05, 0.4, 0.95))
    for x, y, size in lumps:
        b.ball((size, size, size * 0.85), (x, y, size * 0.36), leaf)
    for x, y, z in ((-0.7, -0.33, 0.55), (-0.35, -0.3, 0.68), (0.1, -0.78, 0.5), (0.45, -0.35, 0.72), (0.85, -0.22, 0.6)):
        b.ball((0.2, 0.2, 0.2), (x, y, z), KERB)


def flowerbed(b, s):
    b.box((3.4, 1.0, 0.3), (0, 0, 0.15), KERB, 0.08)
    b.box((3.1, 0.72, 0.2), (0, 0, 0.26), BANK, 0.03)
    for i in range(10):
        x, y = -1.35 + i * 0.3, 0.16 if i % 2 else -0.16
        b.ball((0.42, 0.42, 0.36), (x, y, 0.42), LEAVES["GREEN"])
        b.ball((0.22, 0.22, 0.2), (x, y - 0.06, 0.64), (RED, GOLD, WHITE, "#FF8FA8", "#CBBBE8")[i % 5])


# ------------------------------------------------------------------ PIECES: STREET
def lamp(b, s):
    b.box((0.5, 0.5, 0.3), (0, 0, 0.15), METAL, 0.06)
    b.rod((0, 0, 0.3), (0, 0, 2.6), 0.08, METAL)
    b.box((0.46, 0.46, 0.55), (0, 0, 2.87), LAMP, 0.05)
    b.box((0.74, 0.74, 0.16), (0, 0, 3.2), METAL, 0.05)
    b.box((0.3, 0.3, 0.16), (0, 0, 3.34), METAL, 0.05)


def bollard(b, s):
    b.box((0.4, 0.4, 0.95), (0, 0, 0.47), WHITE, 0.07)
    b.box((0.43, 0.43, 0.2), (0, 0, 0.6), RED, 0.03)


def bench(b, s):
    for i in range(5):  # one seat for each square
        b.box((0.46, 0.7, 0.12), ((i - 2) * 0.48, 0, 0.55), WOOD, 0.03)
        b.box((0.46, 0.12, 0.6), ((i - 2) * 0.48, 0.38, 0.95), WOOD, 0.03)
    for x in (-0.95, 0.95):
        b.box((0.14, 0.66, 0.5), (x, 0, 0.25), METAL, 0.03)


def signpost(b, s):
    b.rod((0, 0, 0), (0, 0, 1.5), 0.07, WOOD)
    b.box((0.8, 0.14, 0.7), (0, -0.05, 1.7), GOLD, 0.06)
    b.line((0, 1.48), (0, 1.86), 0.08, -0.12, INK)
    b.line((0.02, 1.9), (-0.2, 1.7), 0.08, -0.12, INK)
    b.line((-0.02, 1.9), (0.2, 1.7), 0.08, -0.12, INK)


def fence(b, s):
    """One tile long, with five pickets, so fences always join up."""
    for z in (0.35, 0.7):
        b.box((TILE, 0.1, 0.12), (0, 0.06, z), WHITE, 0.02)
    for i in range(5):
        b.box((0.4, 0.14, 0.95), (i - 2, -0.04, 0.48), WHITE, 0.06)


def mailbox(b, s):
    b.rod((0, 0, 0), (0, 0, 1.15), 0.32, RED)
    b.ball((0.72, 0.72, 0.5), (0, 0, 1.18), RED)
    b.box((0.4, 0.06, 0.08), (0, -0.32, 0.95), INK, 0.01)
    b.box((0.36, 0.05, 0.3), (0, -0.31, 0.62), WHITE, 0.01)


def fountain(b, s):
    b.rod((0, 0, 0), (0, 0, 0.55), 2.0, KERB, sides=40)
    b.rod((0, 0, 0.5), (0, 0, 0.57), 1.75, WATER, sides=40)
    b.rod((0, 0, 0.5), (0, 0, 1.5), 0.22, KERB)
    b.rod((0, 0, 1.4), (0, 0, 1.65), 0.5, KERB, 0.95, 32)
    b.rod((0, 0, 1.62), (0, 0, 1.67), 0.8, WATER, sides=32)
    for i in range(5):  # five streams
        a = math.tau * i / 5 + 0.3
        for k in range(5):
            r = 0.85 + k * 0.13
            b.ball((0.17, 0.17, 0.26), (r * math.cos(a), r * math.sin(a), 1.65 - 0.06 * k * k), FOAM)
    b.ball((0.4, 0.4, 0.55), (0, 0, 1.95), FOAM)


def car(b, s):
    """Drives towards -y, so its face is at the front."""
    paint = ROOFS[s.roof] if s.roof != "CORAL" else RED
    b.box((1.45, 2.3, 0.6), (0, 0, 0.62), paint, 0.18)
    b.box((1.25, 1.35, 0.6), (0, 0.15, 1.14), KERB, 0.16)
    b.box((1.05, 0.08, 0.36), (0, -0.52, 1.14), GLASS, 0.03)
    b.box((1.05, 0.08, 0.36), (0, 0.82, 1.14), GLASS, 0.03)
    for side in (-1, 1):
        b.box((0.08, 0.95, 0.34), (side * 0.61, 0.15, 1.14), GLASS, 0.03)
        for y in (-0.7, 0.75):
            b.rod((side * 0.55, y, 0.33), (side * 0.8, y, 0.33), 0.33, INK, sides=24)
            b.rod((side * 0.78, y, 0.33), (side * 0.83, y, 0.33), 0.15, KERB)
        b.ball((0.3, 0.14, 0.3), (side * 0.42, -1.14, 0.72), WHITE)
        b.ball((0.15, 0.08, 0.18), (side * 0.42, -1.2, 0.72), INK)
    b.tube([(0.16 * math.cos(a), -1.17, 0.55 + 0.1 * math.sin(a))
            for a in (math.radians(200 + 14 * i) for i in range(11))], 0.025, INK)
    b.box((0.75, 0.55, 0.28), (0, 0.2, 1.58), WOOD, 0.08)
    b.box((0.1, 0.58, 0.3), (0, 0.2, 1.58), GOLD, 0.02)


def duck(b, s):
    """Its origin is at the waterline."""
    b.ball((0.62, 0.85, 0.5), (0, 0.05, 0.12), WHITE)
    b.ball((0.3, 0.3, 0.22), (0, 0.48, 0.28), WHITE)
    b.ball((0.46, 0.46, 0.46), (0, -0.28, 0.5), GOLD)
    b.ball((0.2, 0.24, 0.1), (0, -0.55, 0.46), "#EF7B62")
    for side in (-1, 1):
        b.ball((0.07,) * 3, (side * 0.13, -0.47, 0.57), INK)


def boat(b, s):
    b.plate([[(-1.5, 0.75), (-1.0, 0), (1.0, 0), (1.5, 0.75)]], 1.2, WOOD, 0.1)
    b.box((2.3, 0.9, 0.1), (0, 0, 0.72), KERB, 0.02)
    b.rod((0, 0, 0.7), (0, 0, 2.9), 0.06, WOOD)
    b.plate([[(0.1, 0.95), (1.25, 0.95), (0.1, 2.8)]], 0.08, ROOFS[s.roof], 0.02)
    b.plate([[(-0.1, 0.95), (-0.1, 2.4), (-0.9, 0.95)]], 0.08, WHITE, 0.02)


# ------------------------------------------------------------------ PIECES: PLACES FROM THE STORIES
def townhouse(b, s):
    """Two floors and a shop below, like the row behind the bus stop."""
    roof = ROOFS[s.roof]
    b.box((4.5, 3.2, 4.6), (0, 0, 2.3), WALL, 0.12)
    b.box((4.6, 3.3, 0.3), (0, 0, 0.15), darker(WALL, 0.18), 0.06)
    b.box((4.95, 3.75, 0.6), (0, 0, 4.85), roof, 0.26)
    b.box((4.0, 2.6, 0.55), (0, 0.15, 5.25), roof, 0.24)
    b.box((2.4, 1.6, 0.4), (-0.6, 0.35, 5.6), roof, 0.18)
    b.box((0.6, 0.6, 1.2), (1.5, 0.7, 5.75), WALL, 0.06)
    b.box((0.82, 0.82, 0.22), (1.5, 0.7, 6.4), roof, 0.08)
    for x in (-1.4, 0, 1.4):
        window(b, x, 3.55, -1.6, 0.85, 1.0)
    door(b, 0, -1.6, darker(roof, 0.25), 1.5)
    for x in (-1.45, 1.45):
        b.box((1.3, 0.14, 0.95), (x, -1.62, 0.95), KERB, 0.04)
        b.box((1.12, 0.1, 0.77), (x, -1.68, 0.95), GLASS, 0.02)
    place = b.place.copy()
    b.place = place @ Matrix.Translation((0, -1.55, 2.55)) @ Matrix.Rotation(math.radians(30), 4, "X")
    for i in range(9):
        b.box((0.5, 1.1, 0.12), ((i - 4) * 0.5, -0.55, 0), roof if i % 2 else KERB, 0.04)
    b.place = place
    for side in (-1, 1):
        facing(b, side)
        for z in (1.4, 3.55):
            window(b, 0, z, -2.25, 0.85, 1.0)
        b.place = Matrix()


def cafe(b, s):
    """Two tables outside, and a very large cup on the roof."""
    roof = ROOFS[s.roof]
    shop(b, s)
    b.rod((-0.9, -0.3, 3.5), (-0.9, -0.3, 4.6), 0.5, WHITE, 0.62, 32)
    b.rod((-0.9, -0.3, 4.56), (-0.9, -0.3, 4.62), 0.54, "#7A4A30", sides=32)
    b.tube([(-0.3 + 0.3 * math.cos(a), -0.3, 4.1 + 0.3 * math.sin(a)) for a in (math.radians(-90 + 15 * i) for i in range(13))], 0.08, WHITE)
    for x in (-1.3, 1.3):
        b.rod((x, -2.6, 0), (x, -2.6, 1.9), 0.05, WOOD)
        b.rod((x, -2.6, 0.62), (x, -2.6, 0.72), 0.5, KERB, sides=32)
        b.rod((x, -2.6, 1.65), (x, -2.6, 2.1), 0.85, roof, 0.05, 10)
        for side in (-1, 1):
            b.box((0.36, 0.36, 0.4), (x + side * 0.72, -2.6, 0.2), WOOD, 0.08)


def workshop(b, s):
    """Where the pieces were first made. The light is always on."""
    b.box((4.2, 3.0, 2.9), (0, 0, 1.45), "#C97B5A", 0.12)
    for i in range(3):  # a saw-tooth roof, like an old workshop
        x = -1.4 + i * 1.4
        b.box((1.36, 3.3, 0.5), (x, 0, 3.05), METAL, 0.12)
        b.box((0.5, 3.3, 1.0), (x - 0.4, 0, 3.4), METAL, 0.14)
    b.box((2.5, 0.16, 1.5), (0.6, -1.52, 1.5), KERB, 0.04)
    b.box((2.3, 0.1, 1.3), (0.6, -1.58, 1.5), LIGHT, 0.02)
    for x in (-0.17, 0.6, 1.37):
        b.box((0.07, 0.08, 1.3), (x, -1.63, 1.5), KERB, 0)
    door(b, -1.4, -1.5, METAL, 1.6)
    b.box((2.6, 0.7, 0.14), (0.6, -2.3, 0.72), WOOD, 0.04)  # today's work, on a bench outside
    for x in (-0.5, 1.7):
        b.box((0.16, 0.6, 0.66), (x, -2.3, 0.33), WOOD, 0.03)
    for letter, x0, k in (("T", -0.35, 0.24), ("U", 0.55, 0.24), ("P", 1.4, 0.24)):
        high = max(r for _, r in SHAPES[letter]) + 1
        for c, r in SHAPES[letter]:
            b.box((k * 0.96,) * 3, (x0 + c * k, -2.3, 0.79 + (high - r - 0.5) * k), COLOURS[letter], 0.03)
    b.rod((1.5, 0.9, 3), (1.5, 0.9, 4.7), 0.24, "#C97B5A")
    for i, k in enumerate((0.45, 0.6, 0.8)):
        b.ball((k,) * 3, (1.5 + i * 0.28, 0.9, 5.05 + i * 0.5), WHITE)


def clocktower(b, s):
    """It is always five o'clock."""
    b.box((2.6, 2.6, 0.4), (0, 0, 0.2), KERB, 0.1)
    b.box((2.0, 2.0, 5.4), (0, 0, 3.0), WALL, 0.14)
    b.box((2.4, 2.4, 0.35), (0, 0, 4.2), KERB, 0.1)
    b.box((2.4, 2.4, 0.35), (0, 0, 6.6), KERB, 0.1)
    b.rod((0, 0, 6.7), (0, 0, 8.3), 1.6, ROOFS["TEAL"], 0.1, 4)
    b.ball((0.35,) * 3, (0, 0, 8.4), GOLD)
    door(b, 0, -1.0, METAL, 1.5)
    window(b, 0, 2.9, -1.0)
    for side in range(4):
        b.place = Matrix.Rotation(side * math.pi / 2, 4, "Z")
        b.rod((0, -0.95, 5.4), (0, -1.1, 5.4), 0.82, KERB, sides=32)
        b.rod((0, -1.0, 5.4), (0, -1.14, 5.4), 0.7, WHITE, sides=32)
        for i in range(12):
            a = math.tau * i / 12
            b.ball((0.08, 0.05, 0.08), (0.56 * math.sin(a), -1.15, 5.4 + 0.56 * math.cos(a)), INK)
        b.line((0, 5.4), (0, 5.88), 0.08, -1.14, INK)
        a = math.radians(150)
        b.line((0, 5.4), (0.34 * math.sin(a), 5.4 + 0.34 * math.cos(a)), 0.1, -1.14, INK)
    b.place = Matrix()


def windmill(b, s):
    """Five sails, naturally."""
    b.rod((0, 0, 0), (0, 0, 5), 1.7, KERB, 1.1, 32)
    b.ball((2.5, 2.5, 1.9), (0, 0, 5), ROOFS[s.roof])
    door(b, 0, -1.62, darker(ROOFS[s.roof], 0.25), 1.4)
    window(b, 0, 2.9, -1.36)
    b.rod((0, -0.8, 4.9), (0, -1.75, 4.9), 0.16, WOOD)
    for i in range(5):
        b.place = Matrix.Translation((0, -1.6, 4.9)) @ Matrix.Rotation(math.tau * i / 5 + 0.2, 4, "Y")
        b.box((0.14, 0.1, 3.0), (0, 0, 1.5), WOOD, 0.02)
        b.box((0.75, 0.08, 2.1), (0.36, 0, 1.9), WHITE, 0.03)
    b.place = Matrix()


def lighthouse(b, s):
    b.rod((0, 0, -0.3), (0, 0, 0.5), 1.7, "#A79C94", 1.5, 24)
    for i in range(5):  # five stripes
        r0, r1 = 1.15 - i * 0.09, 1.15 - (i + 1) * 0.09
        b.rod((0, 0, 0.5 + i * 1.1), (0, 0, 1.6 + i * 1.1), r0, RED if i % 2 == 0 else WHITE, r1, 32)
    b.rod((0, 0, 6.0), (0, 0, 6.2), 1.05, KERB, sides=32)
    b.rod((0, 0, 6.2), (0, 0, 7.1), 0.55, LIGHT, sides=24)
    b.rod((0, 0, 7.1), (0, 0, 7.8), 0.8, RED, 0.1, 32)
    for i in range(10):
        a = math.tau * i / 10
        b.rod((0.95 * math.cos(a), 0.95 * math.sin(a), 6.2), (0.95 * math.cos(a), 0.95 * math.sin(a), 6.6), 0.04, METAL)
    door(b, 0, -1.12, METAL, 1.3)


def bus(b, s):
    """Drives towards -y. Five windows on each side."""
    b.box((1.9, 4.7, 0.95), (0, 0, 0.9), "#F5A623", 0.14)
    b.box((1.93, 4.72, 0.1), (0, 0, 1.15), RED, 0.02)
    b.box((1.82, 4.55, 0.85), (0, 0, 1.75), GLASS, 0.1)
    b.box((1.96, 4.75, 0.4), (0, 0, 2.3), KERB, 0.18)
    b.box((1.2, 1.9, 0.12), (0, 0.6, 2.53), darker(KERB, 0.12), 0.05)
    for side in (-1, 1):
        for i in range(6):
            b.box((0.08, 0.1, 0.8), (side * 0.93, -2.2 + i * 0.88, 1.75), KERB, 0.02)
        for y in (-1.45, 1.45):
            b.rod((side * 0.7, y, 0.45), (side * 1.02, y, 0.45), 0.45, INK, sides=28)
            b.rod((side * 1.0, y, 0.45), (side * 1.06, y, 0.45), 0.22, KERB)
        for i, colour in enumerate((RED, GOLD, "#6DAF48", "#45AF9C", "#FF8FA8")):  # the five squares of Pento Lab
            b.box((0.05, 0.17, 0.17), (side * 0.97, -0.35 + i * 0.24, 0.85), colour, 0.02)
        b.ball((0.3, 0.14, 0.3), (side * 0.62, -2.34, 0.85), "#FFF3C4")
    b.box((0.1, 0.95, 1.5), (-0.95, -0.85, 1.2), METAL, 0.03)  # the door
    for y in (-1.08, -0.62):
        b.box((0.05, 0.34, 1.1), (-1.0, y, 1.3), GLASS, 0.02)
    b.box((1.5, 0.08, 0.7), (0, -2.28, 1.75), GLASS, 0.04)


def bus_stop(b, s):
    b.rod((0, 0, 0), (0, 0, 0.14), 0.32, METAL)
    b.rod((0, 0, 0), (0, 0, 2.7), 0.06, METAL)
    b.box((0.95, 0.14, 0.8), (0, 0, 2.95), METAL, 0.06)
    b.box((0.62, 0.06, 0.4), (0, -0.08, 2.98), KERB, 0.05)
    b.box((0.5, 0.06, 0.16), (0, -0.11, 3.04), GLASS, 0.02)
    for x in (-0.17, 0.17):
        b.ball((0.12, 0.06, 0.12), (x, -0.11, 2.78), INK)
    b.box((0.55, 0.1, 0.75), (0, -0.04, 1.8), WHITE, 0.03)
    b.line((-0.18, 2.05), (0.18, 2.05), 0.07, -0.1, RED)
    for i in range(3):
        b.line((-0.18, 1.88 - i * 0.14), (0.18, 1.88 - i * 0.14), 0.03, -0.1, INK)


def balloon_tree(b, s):
    """The apple tree whose branch catches balloons."""
    b.rod((0, 0, 0), (0, 0, 3.6), 0.38, WOOD, 0.28)
    for x, y, z, k in ((0, 0, 4.5, 3.1), (0.95, 0.3, 4.1, 2.4), (-0.6, 0.35, 4.9, 2.2)):
        b.ball((k, k, k * 1.08), (x, y, z), LEAVES["GREEN"] if k > 3 or k < 2.3 else LEAVES["DEEP"])
    chance = random.Random(8)
    for _ in range(15):  # small apples on the front
        a, up = chance.uniform(-2.7, -0.4), chance.uniform(-0.7, 0.7)
        r = 1.5 * math.cos(up)
        b.ball((0.2,) * 3, (r * math.cos(a), r * math.sin(a), 4.5 + 1.6 * math.sin(up)), RED if chance.random() < 0.6 else GOLD)
    b.tube([(0, 0, 2.3), (-0.6, -0.1, 2.5), (-1.2, -0.15, 2.55), (-1.8, -0.1, 2.85), (-2.1, -0.1, 2.9)], 0.13, WOOD)
    for side in (-1, 1):
        b.place = Matrix.Translation((-1.25, -0.15, 2.75)) @ Matrix.Rotation(side * 0.6, 4, "Y")
        b.ball((0.22, 0.14, 0.6), (0, 0, 0.25), LEAVES["GREEN"])
    b.place = Matrix()


def balloon(b, s):
    """Its origin is the end of the string."""
    b.tube([(0.05 * math.sin(i * 0.9), 0, i * 0.16) for i in range(10)], 0.022, INK)
    b.ball((1.0, 1.0, 1.2), (0, 0, 2.05), "#5FAFC9")
    b.rod((0, 0, 1.38), (0, 0, 1.5), 0.1, "#5FAFC9", 0.02)
    b.ball((0.14, 0.05, 0.26), (-0.22, -0.43, 2.28), WHITE)


def daisies(b, s):
    """Flowers with five petals, like the ones in the park."""
    b.box((4.4, 1.0, 0.16), (0, 0, 0.08), "#E8A878", 0.05)
    chance = random.Random(6)
    for i in range(7):
        x, y = -1.8 + i * 0.6, chance.uniform(-0.12, 0.12)
        b.ball((0.78, 0.8, 0.55), (x, y, 0.25), LEAVES["DEEP" if i % 2 else "GREEN"])
        colour, z = (WHITE, GOLD, "#FF8F7A")[i % 3], 0.62 + chance.uniform(-0.05, 0.1)
        for k in range(5):
            a = math.tau * k / 5 + i
            b.ball((0.2, 0.1, 0.2), (x + 0.15 * math.cos(a), y - 0.2, z + 0.15 * math.sin(a)), colour)
        b.ball((0.15, 0.1, 0.15), (x, y - 0.26, z), "#E8902F")


def hedge(b, s):
    """One tile long, so hedges join up."""
    chance = random.Random(2)
    for i in range(7):
        x = -2.15 + i * 0.72
        b.ball((1.0, 0.9, 0.95 + 0.12 * (i % 2)), (x, 0, 0.38), LEAVES[s.leaf])
        for _ in range(3):
            a, up = chance.uniform(-2.5, -0.6), chance.uniform(0.2, 1.1)
            b.ball((0.13,) * 3, (x + 0.48 * math.cos(up) * math.cos(a), 0.45 * math.cos(up) * math.sin(a), 0.38 + 0.5 * math.sin(up)),
                   chance.choice((WHITE, KERB, GOLD)))


def tile_path(b, s):
    """Grass with a stone path from west to east."""
    ground(b, GRASS)
    for row in range(4):
        for i in range(-1, 7):
            x0, x1 = max(-2.5, -2.5 + i * 0.9 + (row % 2) * 0.45), min(2.5, -1.6 + i * 0.9 + (row % 2) * 0.45)
            if x1 - x0 > 0.15:
                b.box((x1 - x0 - 0.05, 0.42, 0.12), ((x0 + x1) / 2, -0.7 + row * 0.46, 0.04), PAVING if (i + row) % 3 else darker(PAVING, 0.07), 0.04)


def playground(b, s):
    """Giant pentominoes to climb on, and a slide."""
    for letter, x0, y, k in (("V", -1.9, 0.9, 0.72), ("U", 0.35, 1.2, 0.62), ("P", -1.9, -1.2, 0.55)):
        high = max(r for _, r in SHAPES[letter]) + 1
        for c, r in SHAPES[letter]:
            b.box((k * 0.97,) * 3, (x0 + c * k, y, (high - r - 0.5) * k), COLOURS[letter], 0.09)
    for x in (0.3, 1.0):
        b.rod((x, -0.35, 0), (x, -0.35, 1.7), 0.06, RED)
    b.box((0.9, 0.7, 0.1), (0.65, -0.65, 1.55), GOLD, 0.03)
    b.place = Matrix.Translation((0.65, -1.0, 1.55)) @ Matrix.Rotation(math.radians(48), 4, "X")
    b.box((0.75, 2.1, 0.1), (0, -1.0, 0), RED, 0.04)
    for side in (-1, 1):
        b.box((0.1, 2.1, 0.26), (side * 0.38, -1.0, 0.08), GOLD, 0.03)
    b.place = Matrix()


def parasol(b, s):
    b.place = Matrix.Rotation(0.18, 4, "Y")
    b.rod((0, 0, 0), (0, 0, 2.4), 0.05, WHITE)
    b.rod((0, 0, 1.95), (0, 0, 2.5), 1.25, ROOFS[s.roof], 0.04, 10)
    b.place = Matrix.Rotation(0.25, 4, "Z")
    b.box((0.85, 1.7, 0.06), (-1.0, -0.5, 0.04), WHITE, 0.02)
    for i in range(5):
        b.box((0.86, 0.17, 0.07), (-1.0, -1.18 + i * 0.34, 0.045), ROOFS[s.roof], 0.02)
    b.place = Matrix()


def sandcastle(b, s):
    sand = darker(SAND, 0.1)
    for x, z in ((-0.55, 0.28), (0, 0.28), (0.55, 0.28), (-0.27, 0.8), (0.27, 0.8)):  # five cubes
        b.box((0.54, 0.54, 0.54), (x, 0, z), sand, 0.07)
    b.rod((0, 0, 1), (0, 0, 1.6), 0.025, WOOD)
    b.plate([[(0.02, 1.35), (0.4, 1.47), (0.02, 1.6)]], 0.05, RED, 0.01)


def rocks(b, s):
    for x, y, z, k in ((0, 0, 0.25, 1.3), (0.8, -0.3, 0.12, 0.8), (-0.75, -0.25, 0.1, 0.7), (0.3, 0.6, 0.15, 0.9)):
        b.box((k, k * 0.85, k * 0.75), (x, y, z), "#A79C94", 0.22 * k)


def pier(b, s):
    """One tile of planks over the sea, from south to north."""
    for i in range(8):
        b.box((1.7, 0.56, 0.14), (0, -2.19 + i * 0.625, 0), WOOD, 0.03)
    for x in (-0.8, 0.8):
        for y in (-1.6, 1.6):
            b.rod((x, y, -1.3), (x, y, 0.55), 0.13, darker(WOOD, 0.2))


def cloud(b, s):
    """Five puffs."""
    for x, z, k in ((-2.2, 0, 2.2), (-0.8, 0.5, 3.0), (0.9, 0.6, 3.2), (2.4, 0, 2.3), (0.2, -0.2, 2.6)):
        b.ball((k, k * 0.8, k * 0.8), (x, 0, z), WHITE)


# ------------------------------------------------------------------ THE CATALOGUE
# To invent a piece: write a function like the ones above, then add a line here.
PIECES = {  # name: (label, group, function)
    "tile_grass": ("Grass tile", "Ground", tile_grass), "tile_plaza": ("Square tile", "Ground", tile_plaza),
    "tile_canal": ("Canal tile", "Ground", tile_canal), "road_straight": ("Road, straight", "Ground", road_straight),
    "road_corner": ("Road, corner", "Ground", road_corner), "road_junction": ("Road, T junction", "Ground", road_junction),
    "road_crossroads": ("Road, crossroads", "Ground", road_crossroads), "road_end": ("Road, end", "Ground", road_end),
    "road_crossing": ("Road, crossing", "Ground", road_crossing), "bridge": ("Bridge", "Ground", bridge),
    "house": ("House", "Buildings", house), "shop": ("Shop", "Buildings", shop),
    **{f"home_{k}": (f"Home of {k}", "Homes", (lambda b, s, k=k: home(b, k))) for k in SHAPES},
    "tree_round": ("Round tree", "Nature", tree_round), "tree_tall": ("Pudding tree", "Nature", tree_tall),
    "tree_pento": ("Pentomino tree", "Nature", tree_pento), "bush": ("Bush", "Nature", bush),
    "flowerbed": ("Flower bed", "Nature", flowerbed), "lamp": ("Street lamp", "Street", lamp),
    "bollard": ("Bollard", "Street", bollard), "bench": ("Bench", "Street", bench),
    "signpost": ("Sign", "Street", signpost), "fence": ("Fence", "Street", fence),
    "mailbox": ("Post box", "Street", mailbox), "fountain": ("Fountain", "Street", fountain),
    "car": ("Car", "Street", car), "duck": ("Duck", "Street", duck), "boat": ("Boat", "Street", boat),
    "tile_path": ("Park path", "Ground", tile_path), "townhouse": ("Town house", "Buildings", townhouse),
    "cafe": ("Cafe", "Buildings", cafe), "workshop": ("The workshop", "Buildings", workshop),
    "clocktower": ("Clock tower", "Buildings", clocktower), "windmill": ("The windmill", "Buildings", windmill),
    "lighthouse": ("The lighthouse", "Buildings", lighthouse), "hedge": ("Hedge", "Nature", hedge),
    "daisies": ("Daisy bed", "Nature", daisies), "balloon_tree": ("Balloon tree", "Nature", balloon_tree),
    "rocks": ("Rocks", "Nature", rocks), "cloud": ("Cloud", "Nature", cloud),
    "bus": ("Bus", "Street", bus), "bus_stop": ("Bus stop", "Street", bus_stop), "balloon": ("Balloon", "Street", balloon),
    "playground": ("Playground", "Street", playground), "parasol": ("Parasol and towel", "Street", parasol),
    "sandcastle": ("Sandcastle", "Street", sandcastle), "pier": ("Pier", "Street", pier),
}
PIECES = dict(sorted(PIECES.items(), key=lambda p: ("Ground", "Buildings", "Homes", "Nature", "Street").index(p[1][1])))
USES_ROOF = ("house", "shop", "townhouse", "cafe", "windmill", "car", "boat", "parasol")
USES_LEAF = ("tree_round", "tree_tall", "tree_pento", "bush", "hedge")


class Paint:
    """The two colour choices a piece can have."""

    def __init__(self, roof="TEAL", leaf="GREEN"):
        self.roof, self.leaf = roof, leaf


def mesh_of(kind, paint):
    """The mesh of a piece. Made once per colour, then shared by every copy."""
    name = f"Town {kind}"
    name += f" {paint.roof}" if kind in USES_ROOF else f" {paint.leaf}" if kind in USES_LEAF else ""
    mesh = bpy.data.meshes.get(name)
    if not mesh:
        builder = Builder()
        PIECES[kind][2](builder, paint)
        obj = builder.finish(name, on_floor=False)
        mesh = obj.data
        bpy.data.objects.remove(obj)
    return mesh


def put(target, kind, paint, place=(0, 0, 0), turn=0.0, parent=None):
    obj = bpy.data.objects.new(PIECES[kind][0], mesh_of(kind, paint))
    target.objects.link(obj)
    obj.location, obj.rotation_euler.z, obj.parent = place, math.radians(turn), parent
    return obj


# ------------------------------------------------------------------ CHARACTERS FROM YOUR MODELS FOLDER
def models_folder(s):
    start = bpy.path.abspath(s.repo) if s.repo else ""
    for folder in (start, os.path.join(start, "models"), os.path.join(start, "data", "models")):
        if folder and os.path.isfile(os.path.join(folder, "X.glb")):
            return folder
    return None


class Cast:
    """Brings characters in from the .glb files. Each file is read once, then copied."""

    def __init__(self, target, folder, size):
        self.target, self.folder, self.size, self.first = target, folder, size, {}

    def load(self, letter):
        window = bpy.context.window
        current = window.scene if window else None
        objects, scenes, groups = set(bpy.data.objects), set(bpy.data.scenes), set(bpy.data.collections)
        bpy.ops.import_scene.gltf(filepath=os.path.join(self.folder, f"{letter}.glb"))
        if window:
            window.scene = current
        new = [o for o in bpy.data.objects if o not in objects]
        for obj in new:
            for old in list(obj.users_collection):
                old.objects.unlink(obj)
            for slot in obj.material_slots:  # one shared material per colour, with the same clay as the town
                name = "Cast " + slot.material.name.split(".")[0]
                shared = bpy.data.materials.get(name)
                if not shared:
                    shared = slot.material
                    shared.name = name
                    clay(shared, False, 0.35)  # small characters need gentler dents
                slot.material = shared
        # a .glb can bring empty scenes and collections along: tidy them away
        for extra in [c for c in bpy.data.scenes if c not in scenes]:
            bpy.data.scenes.remove(extra)
        for extra in [c for c in bpy.data.collections if c not in groups and not c.all_objects]:
            bpy.data.collections.remove(extra)
        self.first[letter] = [o for o in new if not o.parent]

    def copy(self, obj, parent, fresh):
        new = obj if fresh else obj.copy()
        self.target.objects.link(new)
        children = list(obj.children) if fresh else [c for c in self.family.get(obj, [])]
        new.parent = parent
        for child in children:
            self.copy(child, new, fresh)

    def enter(self, letter, place, turn=0.0, prop=True, size=None):
        """Put a character on stage under one empty with its letter as the name."""
        if letter not in self.first:
            self.load(letter)
        handle = bpy.data.objects.new(letter, None)
        self.target.objects.link(handle)
        handle.location, handle.rotation_euler.z = place, math.radians(turn)
        handle.scale = (size or self.size,) * 3
        self.family = {}
        for obj in bpy.data.objects:
            if obj.parent:
                self.family.setdefault(obj.parent, []).append(obj)
        for part in self.first[letter]:
            if prop or not part.name.startswith("prop"):
                self.copy(part, handle, False)
        return handle

    def finish(self):
        """The originals were only for copying from."""
        for tops in self.first.values():
            for top in tops:
                for obj in [top, *top.children_recursive]:
                    bpy.data.objects.remove(obj)


# ------------------------------------------------------------------ TOWN PLANNING
ROADS = "#%=B"
TURNS = {"NS": ("road_straight", 0), "EW": ("road_straight", 90), "NE": ("road_corner", 0), "NW": ("road_corner", 90),
         "SW": ("road_corner", 180), "ES": ("road_corner", 270), "NES": ("road_junction", 0),
         "NEW": ("road_junction", 90), "NSW": ("road_junction", 180), "ESW": ("road_junction", 270),
         "NESW": ("road_crossroads", 0), "N": ("road_end", 0), "W": ("road_end", 90), "S": ("road_end", 180),
         "E": ("road_end", 270), "": ("road_end", 0)}
COAST = "filnptuvwxyz"


def new_scene(name):
    scene = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    for obj in list(scene.collection.all_objects):
        bpy.data.objects.remove(obj)
    for col in list(scene.collection.children):
        bpy.data.collections.remove(col)
    return scene


def group(scene, name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def scatter(col, x, y, kinds, count, chance, spread=1.7):
    """A few plants on a tile, not too close together."""
    spots = []
    for _ in range(60):
        spot = Vector((chance.uniform(-spread, spread), chance.uniform(-spread, spread)))
        if len(spots) < count and all((spot - o).length > 1.7 for o in spots):
            spots.append(spot)
    for spot in spots:
        put(col, chance.choice(kinds), Paint(leaf=chance.choice(list(LEAVES))), (x + spot.x, y + spot.y, 0),
            chance.uniform(0, 360))


def one_off(col, name, draw):
    """A piece that is made for one place on the map."""
    builder = Builder()
    draw(builder)
    obj = builder.finish(name, on_floor=False)
    col.objects.link(obj)
    return obj


def build_sea(col, rows, where):
    """Foam and shallow water around the land, and a big sea that reaches the horizon."""
    land = {(c, r) for r, row in enumerate(rows) for c, m in enumerate(row) if m not in " ~"}
    edge = [(c, r) for c, r in land if any((c + i, r + j) not in land for i in (-1, 0, 1) for j in (-1, 0, 1))]

    def draw(b):
        for c, r in edge:
            x, y, _ = where(c, r)
            for extra, z, colour in ((1.3, -1.035, FOAM), (5.5, -1.05, WATER)):
                b.box((TILE + extra, TILE + extra, 0.02), (x, y, z), colour, 0)

    one_off(col, "Shore", draw)
    mesh = bpy.data.meshes.new("Sea")
    mesh.from_pydata([(-2500, -2500, -1.09), (2500, -2500, -1.09), (2500, 2500, -1.09), (-2500, 2500, -1.09)], [], [(0, 1, 2, 3)])
    mesh.materials.append(material(SEA))
    col.objects.link(bpy.data.objects.new("Sea", mesh))


def build_cape(col, street, green, letter, cells, where, chance, shots):
    """A stretch of beach in the shape and colour of one character."""
    sand = blend(SAND, COLOURS[letter], 0.8)

    def draw(b):
        for i, (c, r) in enumerate(cells):
            x, y, _ = where(c, r)
            b.box((TILE * 0.985, TILE * 0.985, 1.5), (x, y, -0.87), sand, 0.34)
            b.place = Matrix.Translation((x + 1.75, y - 1.75, -0.1)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
            b.text(letter, 0, 0, 0.8, 0)  # stamped in the corner, as on their cubes
            b.place = Matrix()

    one_off(col, f"Cape {letter}", draw)
    out = max(cells, key=lambda q: Vector(where(*q)).length)  # the cube furthest out to sea
    special = {"L": "lighthouse", "W": "windmill"}.get(letter)
    for cell in cells:
        x, y, _ = where(*cell)
        if cell == out and special:
            put(street, special, Paint("CORAL"), (x, y, -0.12))
            shots.append((PIECES[special][0], (x, y, 3.2), 12, 24, 14))
            continue
        kind = chance.choice(["parasol", "rocks", "trees", "sandcastle", "parasol", ""])
        if kind == "trees":
            scatter(green, x, y, ["tree_round", "tree_tall", "bush"], 2, chance, 1.3)
        elif kind:
            put(street, kind, Paint(chance.choice(list(ROOFS))), (x + chance.uniform(-0.8, 0.8), y + chance.uniform(-0.6, 0.8), -0.12),
                chance.uniform(-25, 25))


def rest_on(handle, height):
    """Lower or lift a posed character until its lowest point is at this height."""
    bpy.context.view_layer.update()
    layer = next(c for c in bpy.data.scenes if handle.name in c.collection.all_objects).view_layers[0]
    layer.update()
    low = min((o.matrix_world @ Vector(c)).z for o in handle.children_recursive if o.type == "MESH" for c in o.bound_box)
    handle.location.z += height - low


def build_town(scene, s, plan):
    """Reads a map, sign by sign. Returns the camera shots worth having."""
    rows = [r.ljust(max(map(len, plan))) for r in plan]
    high, wide = len(rows), len(rows[0])
    ground_col, buildings, green, street, people = (group(scene, n) for n in ("Ground", "Buildings", "Nature", "Street", "Characters"))
    chance, folder = random.Random(s.seed), models_folder(s) if s.people else None
    cast = Cast(people, folder, s.people_size) if folder else None
    cars, boats, homes, shots, capes = 0, 0, 0, [], {}

    def sign(c, r):
        return rows[r][c] if 0 <= r < high and 0 <= c < wide else " "

    def where(c, r):
        return (c - (wide - 1) / 2) * TILE, ((high - 1) / 2 - r) * TILE, 0

    for r in range(high):
        for c in range(wide):
            mark, (x, y, _) = rows[r][c], where(c, r)
            if mark == " ":
                continue
            if mark in COAST:
                capes.setdefault(mark, []).append((c, r))
                continue
            around = {"N": sign(c, r - 1), "E": sign(c + 1, r), "S": sign(c, r + 1), "W": sign(c - 1, r)}
            arms = "".join(k for k in "NESW" if around[k] in ROADS)
            homes += mark in "hsHA"
            paint = Paint(list(ROOFS)[homes % 4])
            if mark == "~":
                put(ground_col, "tile_canal", paint, (x, y, 0))
                if "E" in arms and "W" in arms:  # a road on both sides, and no bridge
                    shots.append(("The missing bridge", (x, y, 0), 9, 24, 34))
                    if cast and s.stories:  # full size, or he would not reach
                        hero = cast.enter("I", (x - 2.5, y - 0.1, -0.42), prop=False, size=1.0)
                        hero.rotation_mode = "QUATERNION"
                        hero.rotation_quaternion = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0))).to_quaternion()
                        for k, letter in enumerate("PN"):
                            cast.enter(letter, (x - 3.6 - k * 1.3, y + 0.3 - k * 0.6, 0.02), 35, False)
                elif chance.random() < 0.3:
                    for i in range(3):  # a duck family
                        d = put(street, "duck", paint, (x + 0.9 * i - 0.8, y + 0.35 * (i % 2), -1), -70)
                        d.scale = (1 if i == 0 else 0.65,) * 3
                elif boats < 1 and r > 2:
                    boats += put(street, "boat", Paint("CORAL"), (x, y, -1.15), 80) is not None
            elif mark == "=":
                put(ground_col, "bridge", paint, (x, y, 0), 90 if "E" in arms or "W" in arms else 0)
            elif mark in ROADS:
                across = arms in ("EW", "E", "W")
                if mark == "%" and len(arms) == 2:
                    put(ground_col, "road_crossing", paint, (x, y, 0), 90 if across else 0)
                else:
                    kind, turn = TURNS[arms]
                    put(ground_col, kind, paint, (x, y, 0), turn)
                    if mark == "B":
                        put(street, "bus_stop", paint, (x + 2.2, y + 2.15, 0.16))
                        put(street, "bus", paint, (x - 5.3, y - 0.65, 0), 90)
                        shots.append(("The bus stop", (x + 0.1, y + 1.4, 1.1), 7.5, 10, 24))
                        if cast and s.stories:  # the perfect line
                            for k, letter in enumerate("XLFT"):
                                cast.enter(letter, (x - 1.9 + k * 1.15, y + 2.0, 0.16), chance.uniform(-12, 12), False)
                    elif len(arms) == 2 and (c + r) % 2 == 0:
                        put(street, "lamp", paint, (x + 2, y + 2, 0.16))
                    if mark == "#" and arms in ("NS", "EW") and cars < 6 and chance.random() < 0.3:
                        cars += 1
                        put(street, "car", Paint(chance.choice(["CORAL", "TEAL", "ORANGE"])),
                            (x, y - 0.75, 0) if across else (x - 0.75, y, 0), 90 if across else 0)
                for side, (dx, dy) in {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}.items():
                    if side == "W" and cast and s.stories and around[side] == "~" and sign(c - 2, r) in ROADS:
                        continue  # Uncle Straight needs the room
                    if around[side] == "~":  # the road stops at the water: bollards on both sides
                        for k in (-1.25, 1.25):
                            put(street, "bollard", paint, (x + dx * 2.2 + dy * k, y + dy * 2.2 + dx * k, 0))
            else:
                tile = "tile_plaza" if mark in "+oC" else "tile_path" if mark in "KQ" else "tile_grass"
                put(ground_col, tile, paint, (x, y, 0))
                if mark in SHAPES:
                    put(buildings, f"home_{mark}", paint, (x - 0.1, y + 0.9, 0))
                    shots.append((f"Home of {mark}", (x + 0.2, y, 2.6), 8.5, 20, 16))
                    if cast:  # in front of the house, beside the door
                        cast.enter(mark, (x + 1.4, y - 1.5, 0), -12)
                elif mark in "hsHA":
                    kind = {"h": "house", "s": "shop", "H": "townhouse", "A": "cafe"}[mark]
                    put(buildings, kind, paint, (x, y + 0.7, 0))
                    if mark == "A":
                        shots.append(("The cafe", (x, y - 0.6, 1.9), 8, -22, 18))
                    elif mark == "H":
                        put(green, "hedge", Paint(leaf="GREEN"), (x, y - 1.95, 0))
                    else:
                        put(green, "bush", Paint(leaf="GREEN"), (x - 1.7, y - 1.8, 0), chance.uniform(0, 360))
                elif mark == "D":
                    put(buildings, "workshop", paint, (x, y + 0.6, 0))
                    shots.append(("The workshop", (x, y - 0.6, 2), 7.5, 20, 16))
                elif mark == "M":
                    put(buildings, "windmill", paint, (x, y + 0.3, 0))
                elif mark == "C":
                    put(buildings, "clocktower", paint, (x, y, 0.09))
                    shots.append(("The town square", (x - 2, y - 4, 2.2), 17, 26, 24))
                elif mark == "J":
                    put(street, "playground", paint, (x, y, 0))
                    shots.append(("The playground", (x, y, 0.9), 6.5, 18, 26))
                elif mark == "Q":
                    put(green, "balloon_tree", paint, (x + 1.5, y + 0.6, 0))
                    put(green, "daisies", paint, (x + 0.2, y - 2.0, 0)).scale = (1, 0.8, 0.6)
                    caught = put(street, "balloon", paint, (x - 0.55, y + 0.45, 2.35))
                    caught.rotation_euler.y = -0.12
                    shots.append(("The balloon tree", (x + 0.1, y, 2.3), 6.4, 4, 13))
                    if cast and s.stories:  # L makes a step, so Y can reach
                        step = cast.enter("L", (x - 1.75, y - 0.35, 0), prop=False)
                        step.rotation_euler = (0, math.radians(90 + 14.5), 0)
                        rest_on(step, 0.08)
                        cast.enter("Y", (x - 0.95, y - 0.35, 0.72), 0, False)
                elif mark == "K":
                    if chance.random() < 0.5:
                        put(green, "daisies", paint, (x, y - 1.9, 0))
                    else:
                        put(street, "bench", paint, (x + chance.uniform(-0.8, 0.8), y + 1.35, 0.02))
                    put(green, chance.choice(["tree_round", "tree_tall"]), Paint(leaf=chance.choice(list(LEAVES))), (x - 1.6, y + 1.8, 0))
                elif mark == "o":
                    put(street, "fountain", paint, (x, y, 0.09))
                elif mark == "+":
                    if chance.random() < 0.6:
                        put(street, "bench", paint, (x, y + 1.6, 0.09))
                        put(street, chance.choice(["mailbox", "signpost"]), paint, (x + 1.9, y - 1.5, 0.09))
                    else:
                        put(green, "flowerbed", paint, (x, y, 0.09))
                elif mark == "*":
                    scatter(green, x, y, ["tree_round", "tree_tall", "tree_round", "tree_pento"], 3, chance)
                elif chance.random() < 0.6:
                    scatter(green, x, y, ["bush", "bush", "flowerbed"], 2, chance, 1.3)

    for letter, cells in capes.items():
        build_cape(ground_col, street, green, letter.upper(), cells, where, chance, shots)
    if any(" " in row for row in rows):
        build_sea(group(scene, "Sea"), rows, where)
        sky = group(scene, "Clouds")
        for i in range(9):  # around the island, never above it
            a = math.tau * i / 9 + 0.3
            far = max(wide, high) * TILE * 1.7
            puff = put(sky, "cloud", Paint(), (far * math.cos(a), far * math.sin(a), 24 + 9 * (i % 3)), math.degrees(a) + 90)
            puff.scale = (4 + (i % 2),) * 3
            puff.visible_shadow = False
    if cast:
        cast.finish()
    for obj in [*buildings.objects, *green.objects]:  # set down by hand, not by a machine
        k = s.wonky
        obj.rotation_euler.z += math.radians(chance.uniform(-3, 3)) * k
        obj.rotation_euler.x += math.radians(chance.uniform(-1.2, 1.2)) * k
        obj.scale = [v * (1 + chance.uniform(-0.045, 0.045) * k) for v in obj.scale]
    return shots


def build_puzzle_town(scene, s):
    """Twelve neighbourhoods that fill a 10 x 6 board, each in its owner's colour."""
    high, wide = len(PUZZLE), len(PUZZLE[0])
    ground_col, buildings, green, people = (group(scene, n) for n in ("Ground", "Buildings", "Nature", "Characters"))
    chance, folder, shots = random.Random(s.seed), models_folder(s) if s.people else None, []
    cast = Cast(people, folder, s.people_size) if folder else None
    for letter in SHAPES:
        cells = [(c, r) for r in range(high) for c in range(wide) if PUZZLE[r][c] == letter]
        middle = Vector((sum(c for c, _ in cells) / 5, sum(r for _, r in cells) / 5))
        centre = min(cells, key=lambda q: (Vector(q) - middle).length)

        def draw(b, s, letter=letter, cells=cells):
            """The whole neighbourhood as one piece, so it can be lifted out of the map."""
            for c, r in cells:
                x, y = (c - centre[0]) * TILE, (centre[1] - r) * TILE
                b.box((TILE, TILE, 1.4), (x, y, -0.7), BANK, 0)
                b.box((TILE, TILE, 0.12), (x, y, -0.05), COLOURS[letter], 0)
                for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    if (c + dx, r - dy) not in cells:  # a low wall around the edge
                        size = (TILE, 0.3, 0.4) if dy else (0.3, TILE, 0.4)
                        b.box(size, (x + dx * 2.33, y + dy * 2.33, 0.12), KERB, 0.06)

        builder = Builder()
        draw(builder, s)
        plot = builder.finish(f"Neighbourhood {letter}", on_floor=False)
        ground_col.objects.link(plot)
        plot.location = ((centre[0] - (wide - 1) / 2) * TILE, ((high - 1) / 2 - centre[1]) * TILE, 0)
        for c, r in cells:
            x, y = (c - centre[0]) * TILE, (centre[1] - r) * TILE
            if (c, r) == centre:
                put(buildings, f"home_{letter}", Paint(), (x, y + 0.6, 0), parent=plot)
                shots.append((f"Neighbourhood {letter}", plot.location + Vector((0, 0, 2)), 13, 24, 26))
                if cast:
                    cast.enter(letter, (x + 1.5, y - 1.5, 0), -12).parent = plot
            else:
                for i in range(2):
                    kind = chance.choice(["tree_round", "tree_tall", "tree_pento", "bush"])
                    put(green, kind, Paint(leaf=chance.choice(list(LEAVES))),
                        (x + (i - 0.5) * 2.2, y + chance.uniform(-1, 1), 0), parent=plot)
    if cast:
        cast.finish()
    return shots


def clear_view(scene, target, size, far, turn, tilt):
    """Walk around until no roof or tree stands in the way. Angles in degrees."""
    layer = scene.view_layers[0]
    graph, target = layer.depsgraph, Vector(target)
    best = None
    for up in (0, 8, 16, 26):
        for around in (0, -14, 14, -30, 30, -46, 46):
            look = Matrix.Rotation(math.radians(turn + around), 3, "Z") @ Matrix.Rotation(math.pi / 2 - math.radians(tilt + up), 3, "X")
            eye, blocked = target + look @ Vector((0, 0, far)), 0
            for i in (-0.38, -0.19, 0, 0.19, 0.38):
                for k in (-0.22, -0.08, 0.08, 0.22):
                    aim = target + look @ Vector((i * size, k * size, 0))
                    start = eye + (aim - eye).normalized() * 0.1
                    hit = scene.ray_cast(graph, start, (aim - eye).normalized(), distance=(aim - eye).length - size * 0.42)
                    blocked += hit[0]
            score = blocked + up * 0.08 + abs(around) * 0.03
            if best is None or score < best[0]:
                best = (score, turn + around, tilt + up)
    return best[1:]


def add_shot(scene, name, target, size, turn, tilt, blur):
    """A camera like a real one, close to the ground, with a little miniature blur."""
    cam = bpy.data.cameras.new(name)
    cam.lens, cam.clip_end, cam.clip_start = 70, 4000, 0.1
    w, h = scene.render.resolution_x, scene.render.resolution_y
    far = size * cam.lens / 36 * max(w, h) / min(w, h)
    turn, tilt = math.radians(turn), math.radians(tilt)
    look = Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(math.pi / 2 - tilt, 3, "X")
    camera = bpy.data.objects.new(f"Shot {name}", cam)
    scene.collection.objects.link(camera)
    camera.rotation_euler, camera.location = look.to_euler(), Vector(target) + look @ Vector((0, 0, far))
    cam.dof.use_dof, cam.dof.focus_distance = blur > 0, far
    cam.dof.aperture_fstop = cam.lens / 1000 / max(blur * far * 0.022, 1e-6)
    return camera


def light_and_camera(scene, wide, high, s):
    """Seen from above, like a map in a picture book."""
    tilt, turn = math.radians(s.tilt), math.radians(s.view)
    look = Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(math.pi / 2 - tilt, 3, "X")
    w, h = scene.render.resolution_x, scene.render.resolution_y
    across, along = abs(wide * math.cos(turn)) + abs(high * math.sin(turn)), abs(high * math.cos(turn)) + abs(wide * math.sin(turn))
    unit = max(across / w, (along * math.sin(tilt) + 7 * math.cos(tilt)) / h) * (0.91 if s.plan == "ISLAND" else 1.06)
    cam = bpy.data.cameras.new("Camera")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", unit * max(w, h), 1000
    camera = bpy.data.objects.new("Shot Everything", cam)
    scene.collection.objects.link(camera)
    camera.rotation_euler = look.to_euler()
    camera.location = Vector((0, 0, 1.5)) + look @ Vector((0, 0, 300))
    scene.camera = camera
    for name, energy, angle in (("Sun", 3.0, (48, 0, -50)), ("Fill", 0.7, (60, 0, 60))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(7), (1, 0.95, 0.85) if name == "Sun" else (0.85, 0.92, 1)
        light.use_shadow = name == "Sun"
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.rotation_euler, obj.location = [math.radians(a) for a in angle], (0, 0, 40)


# ------------------------------------------------------------------ TIME OF DAY
# sun: strength, colour, height and direction in degrees. The rest is colours and how bright things glow.
TIMES = {
    "DAY": dict(sun=(3.0, "#FFF6E2", 48, -50), fill=(0.7, "#ECF5FF"), air=("#FDF5E4", 0.5), sky=("#DDF1F5", "#7FC6EA"),
                windows=0, lamps=0, light=0.9, page="#FDF5E4"),
    "SUNSET": dict(sun=(3.2, "#FFB070", 70, -62), fill=(0.55, "#B7A3E0"), air=("#E9B9B4", 0.42), sky=("#FFC58F", "#8E86C9"),
                   windows=1.6, lamps=2.5, light=2.2, page="#FBD9BC"),
    "NIGHT": dict(sun=(0.55, "#A9C4FF", 42, 35), fill=(0.16, "#7F8FE0"), air=("#4A5FA8", 0.2), sky=("#2B3F78", "#0E1738"),
                  windows=2.4, lamps=5, light=2.8, page="#1B2650"),
}


def night_lights(scene, buildings, street, s):
    """Everything that only shows after dark, in a collection of its own."""
    col = group(scene, "After dark")

    def lamp_light(place, watts, colour="#FFC06A", size=0.3):
        data = bpy.data.lights.new("Glow", "POINT")
        data.energy, data.color, data.shadow_soft_size, data.use_shadow = watts, rgba(colour)[:3], size, False
        obj = bpy.data.objects.new("Glow", data)
        col.objects.link(obj)
        obj.location = place

    for obj in street.objects:
        kind, (x, y, z) = obj.name.split(".")[0], obj.location
        if kind == PIECES["lamp"][0]:
            lamp_light((x, y, z + 2.5), 90)
        elif kind == PIECES["bus_stop"][0]:
            lamp_light((x - 2, y - 1.6, z + 2.4), 75)
        elif kind == PIECES["bollard"][0]:
            lamp_light((x, y, z + 1.3), 22)
        elif kind == PIECES["lighthouse"][0]:
            for turn in (-62, 8):  # two beams over the sea
                glow = bpy.data.materials.get("Town beam") or bpy.data.materials.new("Town beam")
                if glow.node_tree is None:
                    glow.use_nodes = True
                nodes, links = glow.node_tree.nodes, glow.node_tree.links
                nodes.clear()
                end, mix = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeMixShader")
                clear, shine = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeEmission")
                shine.inputs["Color"].default_value, shine.inputs["Strength"].default_value = rgba(LIGHT), 1.2
                fade, split = nodes.new("ShaderNodeMapRange"), nodes.new("ShaderNodeSeparateXYZ")
                links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], split.inputs[0])
                links.new(split.outputs["Y"], fade.inputs["Value"])
                fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 0, -46
                fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = 0.12, 0
                links.new(fade.outputs[0], mix.inputs[0])
                links.new(clear.outputs[0], mix.inputs[1])
                links.new(shine.outputs[0], mix.inputs[2])
                links.new(mix.outputs[0], end.inputs[0])
                if hasattr(glow, "surface_render_method"):
                    glow.surface_render_method = "BLENDED"
                builder = Builder()
                builder.rod((0, -0.5, 0), (0, -46, 0.6), 0.4, LIGHT, 4.2, 32)
                beam = builder.finish("Beam", on_floor=False)
                beam.data.materials.clear()
                beam.data.materials.append(glow)
                col.objects.link(beam)
                beam.location, beam.rotation_euler.z, beam.visible_shadow = (x, y, z + 6.65), math.radians(turn), False
            lamp_light((x, y, z + 8.3), 260)
        elif kind == PIECES["balloon"][0]:
            chance = random.Random(3)
            builder = Builder()
            for _ in range(26):  # fireflies in the park
                builder.ball((0.09,) * 3, (chance.uniform(-7, 5), chance.uniform(-4, 5), chance.uniform(-1.8, 2.2)), LAMP)
            flies = builder.finish("Fireflies", on_floor=False)
            col.objects.link(flies)
            flies.location = obj.location
            lamp_light((x - 0.6, y - 2.2, z + 0.4), 85)
    for obj in buildings.objects:
        kind, (x, y, z) = obj.name.split(".")[0], obj.matrix_world.translation if obj.parent else obj.location
        if kind.startswith("Home of"):
            lamp_light((x + 0.4, y - 2.3, z + 1.7), 45)
        elif kind == PIECES["workshop"][0]:
            lamp_light((x + 0.6, y - 2.4, z + 1.8), 60)
        elif kind in (PIECES["cafe"][0], PIECES["shop"][0], PIECES["townhouse"][0]):
            lamp_light((x, y - 2.3, z + 1.5), 24)
    builder = Builder()  # a big clay moon
    builder.ball((105, 105, 105), (0, 0, 0), MOON)
    for x, z, k in ((-16, 14, 24), (18, -6, 17), (-6, -22, 14), (12, 26, 11)):  # craters
        builder.ball((k, 8, k), (x, -math.sqrt(52 ** 2 - x * x - z * z) + 2, z), "#E9D49A")
    moon = builder.finish("Moon", on_floor=False)
    col.objects.link(moon)
    moon.location, moon.visible_shadow = (270, 1500, 150), False
    if s.plan != "ISLAND":
        bpy.data.objects.remove(moon)


def set_time(scene, s):
    """Switches the light. Nothing is rebuilt, so everything you arranged stays."""
    now = TIMES[s.time]
    for obj in scene.collection.objects:
        if obj.type == "LIGHT" and obj.name.split(".")[0] in ("Sun", "Fill"):
            is_sun = obj.name.startswith("Sun")
            obj.data.energy, colour = now["sun" if is_sun else "fill"][:2]
            obj.data.color = rgba(colour)[:3]
            if is_sun:
                obj.rotation_euler = (math.radians(now["sun"][2]), 0, math.radians(now["sun"][3]))
    for col in scene.collection.children:
        if col.name.split(".")[0] == "After dark":
            col.hide_viewport = col.hide_render = s.time == "DAY"
            for obj in col.objects:
                if obj.name.split(".")[0] in ("Moon", "Beam", "Fireflies"):
                    obj.hide_viewport = obj.hide_render = s.time != "NIGHT"
    for hex_colour, strength in ((LIGHT, now["light"]), (LAMP, now["lamps"])):
        next(n for n in material(hex_colour).node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = strength
    material(GLASS).node_tree.nodes["Window light"].inputs[1].default_value = now["windows"]

    world = scene.world = scene.world or bpy.data.worlds.new("Town_World")
    if world.node_tree is None:
        world.use_nodes = True
    # a soft light for the town, and a bright page or sky behind it
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    glow, page, mix, end = (nodes.new(f"ShaderNode{k}") for k in ("Background", "Background", "MixShader", "OutputWorld"))
    glow.inputs["Color"].default_value, page.inputs["Color"].default_value = rgba(now["air"][0]), rgba(now["page"])
    glow.inputs["Strength"].default_value, page.inputs["Strength"].default_value = now["air"][1], 1
    if s.plan == "ISLAND":
        where = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
        split, fade = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
        links.new(where, split.inputs[0])
        fade.color_ramp.elements[0].color, fade.color_ramp.elements[1].color = (rgba(c) for c in now["sky"])
        fade.color_ramp.elements[1].position = 0.35
        links.new(split.outputs["Z"], fade.inputs[0])
        colour = fade.outputs[0]
        if s.time == "NIGHT":  # stars
            dots, small, sky = nodes.new("ShaderNodeTexVoronoi"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMixRGB")
            dots.inputs["Scale"].default_value = 70
            small.operation, small.inputs[1].default_value = "LESS_THAN", 0.07
            links.new(where, dots.inputs["Vector"])
            links.new(dots.outputs["Distance"], small.inputs[0])
            links.new(small.outputs[0], sky.inputs[0])
            links.new(colour, sky.inputs[1])
            sky.inputs[2].default_value = rgba("#FFF3D0")
            colour = sky.outputs[0]
        links.new(colour, page.inputs["Color"])
    links.new(nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
    links.new(glow.outputs[0], mix.inputs[1])
    links.new(page.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], end.inputs[0])
    set_glow(scene, s.time != "DAY")


def set_glow(scene, on):
    """In the Compositor: lights spill softly after dark. A setup of your own is left alone."""
    new = hasattr(scene, "compositing_node_group")  # Blender 5
    has_tree = scene.compositing_node_group if new else scene.use_nodes
    if has_tree and not scene.get("pento_glow"):
        return
    if not on:
        if new:
            scene.compositing_node_group = None
        else:
            scene.use_nodes = False
        scene["pento_glow"] = False
        return
    if has_tree:
        return
    tree, final = new_tree(scene)
    layers, glare = tree.nodes.new("CompositorNodeRLayers"), tree.nodes.new("CompositorNodeGlare")
    layers.scene = scene
    layers.location, glare.location, final.location = (0, 0), (300, 0), (600, 0)
    if hasattr(glare, "glare_type"):
        glare.glare_type = "BLOOM"
    tune(glare, Type="Bloom", Threshold=1.0, Strength=0.45, Size=0.5)
    tree.links.new(layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], final.inputs[0])
    scene["pento_glow"] = True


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


PICTURES = {"WIDE": ("Video, wide 1920 x 1080", 1920, 1080), "TALL": ("Video, tall 1080 x 1920", 1080, 1920),
            "SQUARE": ("Square 2048 x 2048", 2048, 2048), "UHD": ("4K still 3840 x 2160", 3840, 2160),
            "A4": ("Book page, A4 at 300 dpi", 3508, 2480), "A4_TALL": ("Book page, A4 upright", 2480, 3508),
            "A3": ("Poster, A3 at 300 dpi", 4961, 3508)}


def set_up(scene, s):
    r = scene.render
    _, r.resolution_x, r.resolution_y = PICTURES[s.shape]
    r.resolution_percentage, r.fps = 100, 30
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "CYCLES" if s.quality == "BEST" else "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 64
    scene.cycles.samples, scene.cycles.use_denoising = 128, True
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, 0.02
    scene.view_settings.view_transform = "Standard"
    r.film_transparent = s.cut_out
    for col in scene.collection.children:
        if col.name.split(".")[0] in ("Sea", "Clouds"):
            col.hide_render = s.cut_out
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if s.cut_out else "RGB"


def on_picture(s, context):
    """Picture settings work straight away, without building again."""
    if s.id_data.get("pento_map"):
        set_up(s.id_data, s)


def on_time(s, context):
    if s.id_data.get("pento_map"):
        set_time(s.id_data, s)


def on_clay(s, context):
    for mat in bpy.data.materials:
        set_clay_on(mat, s.clay)


# ------------------------------------------------------------------ PANEL
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


class PentoTownSettings(bpy.types.PropertyGroup):
    piece: bpy.props.EnumProperty(name="Piece", items=[(k, f"{v[1]}: {v[0]}", "") for k, v in PIECES.items()], default="home_I")
    roof: bpy.props.EnumProperty(name="Roof or paint", items=[(k, k.title(), "") for k in ROOFS])
    leaf: bpy.props.EnumProperty(name="Leaves", items=[(k, k.title(), "") for k in LEAVES])
    plan: bpy.props.EnumProperty(name="Map", items=[("ISLAND", "Pento Island", ""), ("TOWN", "Little town", ""), ("PUZZLE", "Puzzle neighbourhoods", "")])
    seed: bpy.props.IntProperty(name="Shuffle plants", default=3, min=0)
    people: bpy.props.BoolProperty(name="Characters at home", default=True)
    people_size: bpy.props.FloatProperty(name="Character size", default=0.45, min=0.1, max=1.5,
                                         description="1 is full size, big enough to be a bridge")
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    stories: bpy.props.BoolProperty(name="Show the stories", default=True,
                                    description="The missing bridge, the perfect line and the lost balloon")
    clay: bpy.props.FloatProperty(name="Handmade clay", default=1, min=0, max=2, update=on_clay)
    wonky: bpy.props.FloatProperty(name="Set down by hand", default=1, min=0, max=3, description="How crooked houses and trees stand")
    time: bpy.props.EnumProperty(name="Time of day", update=on_time, items=[
        ("DAY", "Day", ""), ("SUNSET", "Sunset", ""), ("NIGHT", "Night", "")])
    blur: bpy.props.FloatProperty(name="Miniature blur", default=0.5, min=0, max=2)
    quality: bpy.props.EnumProperty(name="Quality", update=on_picture, items=[
        ("BEST", "Best (Cycles, slow)", ""), ("FAST", "Fast (Eevee)", "")])
    stills: bpy.props.StringProperty(name="Stills folder", subtype="DIR_PATH", default="//stills/", **RELATIVE)
    shape: bpy.props.EnumProperty(name="Picture", update=on_picture, default="UHD", items=[(k, v[0], "") for k, v in PICTURES.items()])
    view: bpy.props.FloatProperty(name="View from", default=22, min=-80, max=80, description="Degrees around the town")
    tilt: bpy.props.FloatProperty(name="Look down", default=42, min=15, max=90, description="90 is straight down, like a real map")
    cut_out: bpy.props.BoolProperty(name="Transparent background", update=on_picture)
    folder: bpy.props.StringProperty(name="Export folder", subtype="DIR_PATH", default="//town/", **RELATIVE)


class PENTO_OT_town_add(bpy.types.Operator):
    bl_idname = "pento_town.add"
    bl_label = "Add this piece"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"ERROR"}, "Press Tab to leave Edit Mode first")
            return {"CANCELLED"}
        s = context.scene.pento_town
        for obj in context.selected_objects:
            obj.select_set(False)
        obj = put(context.scene.collection, s.piece, s, context.scene.cursor.location)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {"FINISHED"}


SCENES = {"ISLAND": "Pento Island", "TOWN": "Pento Town", "PUZZLE": "Pento Puzzle Town"}


class PENTO_OT_town_build(bpy.types.Operator):
    bl_idname = "pento_town.build"
    bl_label = "Build the map (replaces the last one of this map)"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if SCENES[context.scene.pento_town.plan] in bpy.data.scenes:
            return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def execute(self, context):
        source = context.scene.pento_town
        if source.people and not models_folder(source):
            self.report({"WARNING"}, "No characters: set Repo folder to your pento-lab folder")
        scene = new_scene(SCENES[source.plan])
        scene["pento_map"] = source.plan
        s = scene.pento_town
        if s != source:
            for item in source.bl_rna.properties.keys():
                if item not in ("rna_type", "name"):
                    setattr(s, item, getattr(source, item))
        plan = {"ISLAND": ISLAND, "TOWN": TOWN, "PUZZLE": PUZZLE}[s.plan]
        extra = [("Across the water", (0, 0, 9), 70, 0, 2)] if s.plan == "ISLAND" else []
        shots = extra + build_puzzle_town(scene, s) if s.plan == "PUZZLE" else extra + build_town(scene, s, plan)
        set_up(scene, s)
        light_and_camera(scene, max(map(len, plan)) * TILE, len(plan) * TILE, s)
        scene.view_layers[0].update()
        find = {c.name.split(".")[0]: c for c in scene.collection.children}
        night_lights(scene, find["Buildings"], find.get("Street", find["Nature"]), s)
        set_time(scene, s)
        for name, target, size, turn, tilt in shots:
            _, w, h = PICTURES[s.shape]
            if name != "Across the water":
                turn, tilt = clear_view(scene, target, size, size * 70 / 36 * max(w, h) / min(w, h), turn, tilt)
            add_shot(scene, name, target, size, turn, tilt, 0 if name == "Across the water" else s.blur)
        if context.window:
            context.window.scene = scene
            look_through(context)
        return {"FINISHED"}


def look_through(context):
    for area in context.window.screen.areas if context.window else ():
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.shading.type = "RENDERED" if context.scene.pento_town.time != "DAY" else "MATERIAL"
            area.spaces.active.shading.use_compositor = "CAMERA"


class PENTO_OT_town_shot(bpy.types.Operator):
    bl_idname = "pento_town.shot"
    bl_label = "Look through this camera"
    camera: bpy.props.StringProperty()

    def execute(self, context):
        context.scene.camera = context.scene.objects[self.camera]
        look_through(context)
        return {"FINISHED"}


class PENTO_OT_town_closer(bpy.types.Operator):
    bl_idname = "pento_town.closer"
    bl_label = "Look closer at what I selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        chosen = {o for top in context.selected_objects for o in [top, *top.children_recursive] if o.type in {"MESH", "CURVE", "FONT"}}
        if not chosen:
            self.report({"ERROR"}, "Click something first")
            return {"CANCELLED"}
        points = [o.matrix_world @ Vector(c) for o in chosen for c in o.bound_box]
        low, top = (Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max))
        name = sorted(context.selected_objects, key=lambda o: o.name)[0].name
        r, size = context.scene.render, max(top - low) * 1.35
        far = size * 70 / 36 * max(r.resolution_x, r.resolution_y) / min(r.resolution_x, r.resolution_y)
        turn, tilt = clear_view(context.scene, (low + top) / 2, size, far, 14, 12)
        camera = add_shot(context.scene, f"Close-up {name}", (low + top) / 2, size, turn, tilt, context.scene.pento_town.blur)
        context.scene.camera = camera
        look_through(context)
        return {"FINISHED"}


class PENTO_OT_town_still(bpy.types.Operator):
    bl_idname = "pento_town.still"
    bl_label = "Render this still"
    bl_description = "Saves what the camera sees now, without rebuilding"
    every: bpy.props.BoolProperty()

    def execute(self, context):
        scene, s = context.scene, context.scene.pento_town
        if not scene.get("pento_map") or not scene.camera:
            self.report({"ERROR"}, "Build a map first")
            return {"CANCELLED"}
        if s.stills.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a stills folder")
            return {"CANCELLED"}
        now = scene.camera
        cameras = [o for o in scene.objects if o.type == "CAMERA"] if self.every else [now]
        for camera in cameras:
            scene.camera = camera
            name = "".join(ch if ch.isalnum() else "_" for ch in camera.name.replace("Shot ", ""))
            scene.render.filepath = os.path.join(s.stills, f"{scene.name.replace(' ', '_')}_{name}{'' if s.time == 'DAY' else '_' + s.time.lower()}.png")
            if len(cameras) == 1 and not bpy.app.background:
                bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
            else:
                bpy.ops.render.render(write_still=True)
        scene.camera = now
        return {"FINISHED"}


class PENTO_OT_town_library(bpy.types.Operator):
    bl_idname = "pento_town.library"
    bl_label = "Make asset library"
    bl_description = "Puts every piece in a scene and marks it as an asset. Save this .blend in your asset library folder"

    def execute(self, context):
        scene = new_scene("Town Library")
        x = y = deepest = 0.0
        last = None
        for kind, (label, kind_group, _) in PIECES.items():
            if kind_group != last:  # one row per group
                y, x, last = y - 9, 0.0, kind_group
            paints = ([Paint(roof=c) for c in ROOFS] if kind in USES_ROOF
                      else [Paint(leaf=c) for c in LEAVES] if kind in USES_LEAF else [Paint()])
            for paint in paints:
                obj = put(scene.collection, kind, paint, (x, y, 0))
                colour = paint.roof if kind in USES_ROOF else paint.leaf if kind in USES_LEAF else ""
                obj.name = f"{label} {colour.lower()}".strip()
                obj.asset_mark()
                obj.asset_data.description = f"Pento Town, {kind_group.lower()}"
                for tag in ("pento town", kind_group.lower()):
                    obj.asset_data.tags.new(tag)
                if not bpy.app.background:
                    obj.asset_generate_preview()
                x += 6
        if context.window:
            context.window.scene = scene
        self.report({"INFO"}, f"{len(scene.objects)} assets. Now save this file in your asset library folder")
        return {"FINISHED"}


class PENTO_OT_town_export(bpy.types.Operator):
    bl_idname = "pento_town.export"
    bl_label = "Export for the web"
    bl_description = "One .glb per piece and town.json, with the sizes and the map"

    def execute(self, context):
        s, scene = context.scene.pento_town, context.scene
        if s.folder.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.folder)
        os.makedirs(folder, exist_ok=True)
        chosen, listing = list(context.selected_objects), []
        for kind in PIECES:  # make sure every colour exists before the clay is unplugged
            mesh_of(kind, Paint())
        for colour in [*ROOFS.values(), *LEAVES.values()]:
            material(colour)
        plain_colours(True)
        for obj in chosen:
            obj.select_set(False)
        for kind, (label, kind_group, _) in PIECES.items():
            choices = ([("roof", c) for c in ROOFS] if kind in USES_ROOF
                       else [("leaf", c) for c in LEAVES] if kind in USES_LEAF else [(None, None)])
            for key, colour in choices:
                paint = Paint(**({key: colour} if key else {}))
                name = kind + (f"_{colour.lower()}" if colour else "")
                obj = put(scene.collection, kind, paint)
                obj.name = name
                obj.select_set(True)
                bpy.ops.export_scene.gltf(filepath=os.path.join(folder, f"{name}.glb"), export_format="GLB",
                                          use_selection=True, use_active_scene=True, export_animations=False)
                context.view_layer.update()
                listing.append({"id": name, "label": label, "group": kind_group, "file": f"{name}.glb",
                                "size": [round(v, 2) for v in obj.dimensions]})
                bpy.data.objects.remove(obj)
        plain_colours(False)
        with open(os.path.join(folder, "town.json"), "w", encoding="utf-8") as fh:
            json.dump({"format": "pento-town", "version": 2, "tile": TILE, "island": ISLAND, "map": TOWN, "puzzle": PUZZLE,
                       "pieces": listing}, fh, indent=1, ensure_ascii=False)
        for obj in chosen:
            obj.select_set(True)
        self.report({"INFO"}, f"Saved {len(listing)} pieces and town.json to {folder}")
        return {"FINISHED"}


class PENTO_PT_town(bpy.types.Panel):
    bl_label = "Pento Town"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Town"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_town

        def props(*names):
            for name in names:
                layout.prop(s, name)

        props("piece")
        if s.piece in USES_ROOF:
            props("roof")
        if s.piece in USES_LEAF:
            props("leaf")
        layout.operator("pento_town.add")
        layout.separator()
        props("plan", "seed", "people")
        if s.people:
            props("stories", "people_size", "repo")
        props("clay", "wonky", "blur", "view", "tilt")
        layout.operator("pento_town.build", text="Build the map")
        if context.scene.get("pento_map"):
            layout.separator()
            layout.label(text="Shots")
            grid = layout.grid_flow(columns=2, align=True)
            for camera in sorted((o for o in context.scene.objects if o.type == "CAMERA"), key=lambda o: o.name):
                grid.operator("pento_town.shot", text=camera.name.replace("Shot ", ""),
                              depress=camera == context.scene.camera).camera = camera.name
            layout.operator("pento_town.closer")
            layout.prop(s, "time", expand=False)
            props("shape", "quality", "cut_out", "stills")
            layout.operator("pento_town.still", text="Render this still").every = False
            layout.operator("pento_town.still", text="Render every shot").every = True
        layout.separator()
        layout.operator("pento_town.library")
        props("folder")
        layout.operator("pento_town.export")


def guess_repo():
    """The pento-lab folder, if this script or the .blend file is inside it."""
    places = [bpy.data.filepath] + [bpy.path.abspath(t.filepath) for t in bpy.data.texts if t.filepath]
    for place in filter(None, places):
        folder = os.path.dirname(place)
        while folder != os.path.dirname(folder):
            if os.path.isfile(os.path.join(folder, "data", "models", "X.glb")):
                return folder
            folder = os.path.dirname(folder)
    return ""


CLASSES = (PentoTownSettings, PENTO_OT_town_add, PENTO_OT_town_build, PENTO_OT_town_library,
           PENTO_OT_town_export,
           PENTO_OT_town_shot, PENTO_OT_town_closer, PENTO_OT_town_still, PENTO_PT_town)


def register():
    if hasattr(bpy.types.Scene, "pento_town"):
        del bpy.types.Scene.pento_town
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_town = bpy.props.PointerProperty(type=PentoTownSettings)


if __name__ == "__main__":
    register()
    # start with fresh pieces, in case a drawing function was changed
    for old_mesh in [m for m in bpy.data.meshes if m.name.startswith("Town ")]:
        old_mesh.name = f"Old {old_mesh.name}"
    for old_mat in [m for m in bpy.data.materials if m.name.startswith(("Town_#", "Cast "))]:
        old_mat.name = f"Old {old_mat.name}"
    if not bpy.context.scene.pento_town.repo:
        bpy.context.scene.pento_town.repo = guess_repo()