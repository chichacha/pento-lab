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
     Export for the web    one .glb per piece, plus town.json describing them all (yours only)
     Export this map       the whole map you are looking at as one .glb, ready to show on a website
3. To mix in your sister's pieces, choose "Sister's folder" (the one with AudienceBench, Balloon, BigTree...),
   the map "Two sisters' island", and whose pieces to use. Her files are only read, never changed.
4. Her stories are here as maps too, drawn by this script, so they need none of her files:
     Ep 1 The Missing Bridge, Ep 2 The Perfect Line, Ep 3 The Lost Balloon, Ep 4 The Amazing Makeover, Ep 5 Free Hugs, Ep 6 Circle Coffee, Ep 7 One Step at a Time.
   Without a Repo folder, simple characters made of five cubes stand in for yours.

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
import re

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
#   a  apartments     b  bakery          G  greenhouse     g  vegetable field
#   E  an empty plot, waiting for your next idea           j  pier (put it in the sea)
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
# The big island you share. Numbers are lots, see LOTS below. To build something new, swap an E for another sign.
TOGETHER = [
    "            uu  w     j     ",
    "vvv     pp   u  ww    j     ",
    "  v    ppp  uu   ww   j     ",
    "  v*I.*#F*H~*U*#T.a*#*55*i  ",
    "   hb*h#111~s22#hG*h#G55bi  ",
    "t  HHAa#111~*22#HHaH#HaHsi  ",
    "ttt##%##%B#=#%##%#%###%##i  ",
    "t  L.*h#++C~KKK#hV*s#888+i  ",
    "   *P.s#+o+~3QK#sWhE#+o++   ",
    " y b*hH#+++~KKK#777*#hGsE   ",
    " y N.*E#99D~*4J#777h#HHAa   ",
    " yy#%#####%~%######%##%## x ",
    " y *hbX#*H*~*s*#Y*h*#KKKKxxx",
    "   G**h#66h~hG.#h.EM#*J** x ",
    "   sHZa#66b~HaH#sHHb#KKKK   ",
    "   ##%####%=%##%##%###%##   ",
    "   hggg#*h*~h*E#HsHa#Ebh*jj ",
    "   *ggM#E*h~*h*#*E*h#h*E*   ",
    "   *gg*#*.*~*.*#****#***.   ",
    "  ff    l    zz   nnn  j    ",
    " ff  llll    z      nn j    ",
    "  f         zz              ",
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

# ------------------------------------------------------------------ EDIT ME: YOUR SISTER'S PIECES
# Hers and yours are made at different sizes. "scale" makes hers fit your town.
# piece: (scale, how many of hers before it is your turn again, her models)
SWAPS = {
    "townhouse": (0.8, 1, ["TownHouse0", "TownHouse1", "TownHouse2", "TownHouse3", "TownHouse4",
                           "TownHouse5", "TownHouse6", "TownHouse7", "TownHouse8", "TownHouse9"]),
    "tree_round": (1.1, 1, ["StreetTree1", "StreetTree3", "StreetTree7"]),
    "tree_tall": (1.05, 1, ["StreetTree0", "StreetTree2", "StreetTree4", "StreetTree6"]),
    "bush": (1.3, 1, ["ParkShrub", "FlowerBush"]),
    "flowerbed": (0.86, 1, ["FlowerBed"]),
    "lamp": (0.95, 1, ["StreetLamp", "ParkLamp"]),
    "bollard": (1.2, 2, ["Bollard"]),
    "bench": (0.56, 1, ["ParkBench"]),
    "car": (1.8, 1, ["Car"]),
    "bus": (0.68, 1, ["Bus"]),
    "bus_stop": (0.62, 1, ["BusStopSign"]),
    "duck": (0.85, 3, ["Duck"]),
    "cloud": (2.6, 1, ["Cloud"]),
}
SHIFT = {"townhouse": (0, -0.3, 0), "duck": (0, 0, -0.13), "cloud": (0, 0, -2)}  # small moves, so they sit right
# Her bigger places. Put the number on a map: neighbouring tiles with the same number become one lot.
# number: (name, ground, [(model, scale, x, y, turn), ...]) with 0, 0 in the middle of the lot. Doors face -y.
LOTS = {
    "1": ("Circle Coffee", "tile_plaza", [  # 3 x 2 tiles
        ("CircleCoffeeExterior", 0.7, 0, 1.6, 0),
        *[("CafeTable", 0.45, x, -3.3, 0) for x in (-5, 5)],
        *[("CafeStool", 0.42, x + k, -3.3, 0) for x in (-5, 5) for k in (-1.15, 1.15)]]),
    "2": ("The Amazing Makeover", "tile_plaza", [  # 2 x 2 tiles
        ("Stage", 0.9, 0, 2.3, 0),
        *[("AudienceBench", 0.8, x, y, 180) for x in (-2.4, 0, 2.4) for y in (-1.9, -3.6)]]),
    "3": ("Free Hugs", "tile_grass", [
        ("FreeHugsSign", 0.5, 0, 0.6, 0), ("ParkFlower", 1.4, -1.7, -1.2, 0), ("ParkFlower", 1.4, 1.6, -1.4, 40)]),
    "4": ("The big tree", "tile_grass", [
        ("BigTree", 0.6, 0, 0.7, 0), ("ParkBench", 0.56, 0, -1.4, 0), ("Balloon", 0.5, 1.7, -1.4, 0)]),
    # new places, drawn by this script
    "5": ("The big wheel", "tile_plaza", [("big_wheel", 1, 0, 0, 0)]),  # 2 x 2 tiles
    "6": ("The cinema", "tile_plaza", [("cinema", 1, 0, 1.4, 0)]),  # 2 x 2 tiles
    "7": ("The school", "tile_grass", [("school", 1, 0, 1.6, 0)]),  # 3 x 2 tiles
    "8": ("The market", "tile_plaza", [("market", 1, 0, 0.4, 0)]),  # 3 x 1 tiles
    "9": ("The library", "tile_grass", [("library", 1, 0, 0.3, 0)]),  # 2 x 1 tiles
}
# Who is there: number: [(character, x, y, height, turn, size)]
LOT_PEOPLE = {
    "2": [("X", 0, 1.7, 1.15, 0, 0.8), ("Y", -2.4, -1.9, 0.65, 180, 0.6), ("F", 0, -1.9, 0.65, 180, 0.6), ("T", 2.4, -1.9, 0.65, 180, 0.6)],
    "3": [("U", 0, -0.6, 0.01, 0, 0.55)],
}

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

    def lathe(self, profile, colour, start=0.0, turn=math.tau, sides=64, closed=False):
        """Spin a list of (radius, height) around the middle, like clay on a wheel."""
        part, full = bmesh.new(), abs(turn - math.tau) < 1e-6
        steps = sides if full else sides + 1
        rings = []
        for i in range(steps):
            a = start + turn * i / sides
            rings.append([part.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in profile])
        rows = len(profile) if closed else len(profile) - 1
        for i in range(sides):
            one, two = rings[i], rings[(i + 1) % steps]
            for k in range(rows):
                j = (k + 1) % len(profile)
                part.faces.new((one[k], two[k], two[j], one[j]))
        if closed and not full:
            part.faces.new(rings[0])
            part.faces.new(rings[-1])
        bmesh.ops.remove_doubles(part, verts=part.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(part, faces=part.faces)
        self.merge(part, colour, True)

    def disc(self, radius, low, high, colour, soft=0.06, top=None):
        """A round slab with soft edges. top is the radius at the top, if it is different."""
        top = radius if top is None else top
        soft = min(soft, (high - low) / 2)
        bend = [math.radians(a) for a in (0, 22, 45, 67, 90)]
        self.lathe([(0, low), (radius - soft * 1.6, low)]
                   + [(radius - soft + soft * math.sin(a), low + soft - soft * math.cos(a)) for a in bend]
                   + [(top - soft + soft * math.cos(a), high - soft + soft * math.sin(a)) for a in bend]
                   + [(top - soft * 1.6, high), (0, high)], colour)

    def ring(self, radius, thick, z, colour):
        self.lathe([(radius + thick * math.cos(math.tau * i / 12), z + thick * math.sin(math.tau * i / 12)) for i in range(12)],
                   colour, closed=True)

    def text(self, body, x, z, size, y, colour=INK):
        curve = bpy.data.curves.new("text", "FONT")
        curve.body, curve.size, curve.align_x, curve.align_y = body, size, "CENTER", "CENTER"
        curve.extrude, curve.offset, curve.resolution_u = 0.01, size * 0.02, 4
        self.curve(curve, colour, y, move=(x, z))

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


# ------------------------------------------------------------------ PIECES: CIRCLE COFFEE
# After my sister's cafe in episode 6, at her sizes: 1 unit is 1 cube of a full-size character.
TEAL, CORAL, PEACH, AMBER, CREAM = "#3C8878", "#FB8268", "#FFB488", "#FFBE55", "#FFF0C0"
TIMBER, POT, PLUM, CAFE_WALL, COFFEE, SKY = "#C17350", "#D26745", "#8E3F37", "#F5C88F", "#74402F", "#9FD3D6"


def upright(b, x, y, z, scale=1.0):
    """Draw the next round parts standing up, facing -y. Returns the old place, to go back to."""
    old = b.place.copy()
    b.place = old @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(scale, 4)
    return old


def cafe_counter(b, s):
    b.disc(2.05, 0, 1.75, TEAL)
    b.disc(2.2, 1.68, 1.86, TIMBER)
    b.ring(2.2, 0.09, 1.88, AMBER)
    b.disc(2.18, 1.8, 2.0, TIMBER, 0.04)


def cafe_stool(b, s):
    b.disc(0.47, 0, 0.26, TIMBER)
    b.rod((0, 0, 0.2), (0, 0, 0.95), 0.34, TIMBER, 0.25, 40)
    b.ball((1.6, 1.6, 0.42), (0, 0, 1.05), AMBER)
    b.ring(0.79, 0.03, 1.04, CREAM)


def cafe_table(b, s):
    b.disc(0.8, 0, 0.3, TEAL, 0.1, 0.45)
    b.rod((0, 0, 0.2), (0, 0, 1.7), 0.18, TEAL, 0.22, 32)
    b.disc(1.53, 1.6, 1.82, TIMBER, 0.08)
    b.disc(1.5, 1.78, 1.92, CREAM, 0.05)


def cafe_sofa(b, s):
    """A shell of a sofa. Very soft, and very round."""
    place = b.place.copy()
    b.place = place @ Matrix.Diagonal((1, 0.62, 1, 1))
    b.disc(2.1, 0, 0.45, PLUM, 0.15)
    b.disc(2.35, 0.4, 0.95, PEACH, 0.25)
    b.place = place
    for i in range(11):
        a = math.radians(-100 + 20 * i)
        x, y, high = 1.95 * math.sin(a), 0.1 + 1.05 * math.cos(a), 2.35 + 0.65 * max(0, math.cos(a))
        b.ball((0.78, 0.7, high - 0.3), (x, y, 0.3 + (high - 0.3) / 2), CORAL)
        if 0 < i < 10:
            b.ball((0.1,) * 3, (x - 0.33 * math.sin(a), y - 0.34 * max(0.35, math.cos(a)), 1.7), CREAM)
    b.ball((0.95, 0.5, 0.95), (1.05, -0.05, 1.35), "#F8D25C")


def coffee_cup(b, s):
    b.disc(0.53, 0, 0.1, CREAM, 0.03)
    b.lathe([(0, 0.1), (0.25, 0.1), (0.27, 0.13), (0.36, 0.57), (0.34, 0.6), (0.3, 0.56), (0, 0.56)], KERB)
    b.disc(0.33, 0.54, 0.57, COFFEE, 0.01)
    b.ball((0.26, 0.14, 0.02), (0, 0, 0.572), CREAM)
    b.ring(0.355, 0.025, 0.59, AMBER)
    b.tube([(0.33 + 0.17 * math.cos(a), 0, 0.36 + 0.14 * math.sin(a)) for a in (math.radians(-100 + 20 * i) for i in range(11))], 0.045, KERB)


def pendant_light(b, s):
    """Its origin is under the lamp. Hang it from the sky."""
    b.rod((0, 0, 1.4), (0, 0, 11), 0.03, INK)
    b.disc(0.3, 1.25, 1.5, TEAL)
    b.ball((1.46, 1.46, 1.3), (0, 0, 0.65), LIGHT)
    b.ring(0.52, 0.06, 1.12, AMBER)


def round_window(b, s):
    old = upright(b, 0, 0, 2.33)
    b.disc(2.33, -0.27, 0.1, TIMBER, 0.1)
    b.disc(1.95, 0.0, 0.12, SKY, 0.02)
    b.ring(2.03, 0.13, 0.13, CREAM)
    b.ball((0.8, 0.8, 0.08), (0.75, 0.75, 0.13), "#FBD372")
    b.ball((1.15, 0.24, 0.08), (-0.6, 0.72, 0.13), CREAM)
    b.ball((0.5, 0.4, 0.08), (-0.6, 0.86, 0.14), CREAM)
    b.place = old
    edge = [(1.93 * math.cos(math.radians(a)), 2.33 + 1.93 * math.sin(math.radians(a))) for a in range(205, 336, 5)]
    b.place = old @ Matrix.Translation((0, -0.13, 0))
    b.plate([edge], 0.05, "#7FB685", 0.01)
    b.place = old
    for x, k in ((-1.3, 0.75), (-0.45, 0.95), (0.45, 0.85), (1.25, 0.8)):
        b.ball((k, 0.1, k * 1.25), (x, -0.16, 1.45), "#4F9A72")


def circle_sign(b, s):
    old = upright(b, 0, 0, 2.157)
    b.disc(2.1, -0.28, 0.2, TEAL, 0.08)
    b.ring(2.05, 0.11, 0.17, AMBER)
    for y in (-1.35, 1.3):
        b.ball((0.34, 0.34, 0.12), (0, y, 0.2), AMBER)
    b.place = old
    b.text("Circle", 0, 2.5, 1.0, -0.22, CREAM)
    b.text("Coffee", 0, 1.6, 0.85, -0.22, CREAM)


def square_planter(b, s):
    """The only thing in the cafe with corners. Its pot is 2 cubes wide, and 1 cube off the floor: just right for V."""
    b.rod((0, 0, 0), (0, 0, 1.05), 0.33, TIMBER, sides=32)
    b.box((2.0, 2.0, 2.0), (0, 0, 2.02), POT, 0.07)
    b.disc(0.72, 2.99, 3.05, COFFEE, 0.02)
    place = b.place.copy()
    for i, (turn, lean, long) in enumerate(((0, 8, 2.8), (50, 22, 2.4), (100, 58, 2.1), (150, 28, 2.3), (205, 14, 2.0),
                                            (185, 58, 1.9), (290, 9, 2.5), (15, 57, 2.0))):
        b.place = (place @ Matrix.Translation((0, 0.1, 2.95)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
                   @ Matrix.Rotation(math.radians(lean), 4, "Y"))
        b.ball((0.22, 0.6, long), (0, 0, long / 2), ("#6DAF48", "#3F9A63", "#2C7F68")[i % 3])
    b.place = place
    for x, y, z in ((-0.35, -0.2, 4.7), (0.4, -0.15, 4.85), (0.08, -0.3, 4.35)):
        b.ball((0.34,) * 3, (x, y, z), "#F5A030")


def cafe_doors(b, s):
    for side in (-1, 1):
        b.box((1.89, 0.24, 4.07), (side * 0.955, 0, 2.035), TEAL, 0.05)
        old = upright(b, side * 0.95, -0.1, 2.75)
        b.disc(0.66, 0, 0.05, GLASS, 0.02)
        b.ring(0.66, 0.08, 0.05, CREAM)
        b.place = old
        b.ball((0.2, 0.2, 0.72), (side * 0.25, -0.16, 1.75), AMBER)


def circle_cafe(b, s):
    """Seen from the street. The doors are for full-size characters."""
    b.box((16, 7, 4.6), (0, 0.4, 2.3), CAFE_WALL, 0.14)
    b.box((15.8, 6.8, 4.4), (0, 0.4, 6.7), CAFE_WALL, 0.14)
    b.box((16.6, 7.8, 1.0), (0, 0.4, 9.2), CORAL, 0.35)
    place = b.place.copy()
    b.place = place @ Matrix.Translation((0, -3.1, 0))
    b.box((4.2, 0.2, 4.3), (0, 0.02, 2.15), darker(TEAL, 0.25), 0.05)
    b.place = place @ Matrix.Translation((0, -3.22, 0))
    cafe_doors(b, s)
    for side in (-1, 1):
        b.place = place
        old = upright(b, side * 4.6, -3.1, 2.9)
        b.disc(1.4, 0, 0.1, GLASS, 0.02)
        b.ring(1.45, 0.16, 0.1, CREAM)
        b.box((2.8, 0.1, 0.08), (0, 0, 0.12), CREAM, 0.02)
        b.box((0.1, 2.8, 0.08), (0, 0, 0.12), CREAM, 0.02)
        b.place = old
        for i in range(8):
            b.ball((0.75, 0.9, 1.15), (side * 2.75 + side * i * 0.55, -3.55, 0.5), ("#5FA044", "#2F8A62")[i % 2])
            b.ball((0.15,) * 3, (side * 2.75 + side * i * 0.55, -3.98, 0.75), (CREAM, "#FF8F7A")[i % 2])
    b.place = place @ Matrix.Translation((0, -3.05, 5.3)) @ Matrix.Rotation(math.radians(28), 4, "X")
    for i in range(21):
        b.box((0.62, 1.4, 0.16), ((i - 10) * 0.62, -0.65, 0), CREAM if i % 2 else CORAL, 0.06)
    b.place = place @ Matrix.Translation((0, -3.35, 5.3)) @ Matrix.Scale(0.95, 4)
    circle_sign(b, s)
    b.place = place


# ------------------------------------------------------------------ PIECES: THE OTHER EPISODES
VELVET, NIGHTFALL = "#C8394A", "#1F3B42"


def sign_board(b, wide, high, z, top, title, size):
    """A show sign with little lights around it. z is its middle."""
    b.box((wide, 0.3, high), (0, 0, z), VELVET, 0.1)
    b.box((wide - 0.25, 0.3, high - 0.25), (0, -0.05, z), AMBER, 0.06)
    b.box((wide - 0.55, 0.3, high - 0.55), (0, -0.09, z), NIGHTFALL, 0.04)
    count = int(wide * 1.6)
    for i in range(count):
        for side in (-1, 1):
            b.ball((0.1,) * 3, ((i + 0.5) / count * (wide - 0.7) - (wide - 0.7) / 2, -0.21, z + side * (high / 2 - 0.2)), CREAM)
    b.text(top, 0, z + high * 0.25, size * 0.32, -0.25, AMBER)
    b.text(title, 0, z - high * 0.1, size, -0.25, CREAM)


def star(b, x, y, z, k, colour=AMBER):
    place = b.place.copy()
    b.place = place @ Matrix.Translation((x, y, z))
    b.plate([[((k if i % 2 == 0 else k * 0.48) * math.sin(math.pi * i / 5), (k if i % 2 == 0 else k * 0.48) * math.cos(math.pi * i / 5))
              for i in range(10)]], 0.12, colour, 0.03)
    b.place = place


def show_stage(b, s):
    """The stage of the Amazing Makeover, with its curtains open."""
    b.box((9.6, 4.7, 1.1), (0, 0, 0.55), "#8F4A2C", 0.08)
    b.box((9.65, 0.2, 0.75), (0, -2.33, 0.55), "#6E3522", 0.05)
    for i in range(9):
        b.box((9.4, 0.48, 0.08), (0, -2.05 + i * 0.51, 1.12), "#D98A4B" if i % 2 else "#E39A58", 0.02)
        star(b, (i - 4) * 1.05, -2.46, 0.55, 0.2)
    b.box((9.3, 0.25, 5.2), (0, 2.2, 3.7), NIGHTFALL, 0.05)
    for x, z in ((-2.4, 4.6), (2.4, 4.6), (-1.2, 5.2), (1.5, 5.4), (0, 4.9)):
        star(b, x, 2.02, z, 0.24)
    b.box((9.6, 4.5, 0.4), (0, 0.05, 6.4), VELVET, 0.12)
    for side in (-1, 1):
        b.box((0.45, 0.45, 5.3), (side * 4.55, -1.9, 3.75), VELVET, 0.08)
        b.box((0.3, 4.2, 5.2), (side * 4.6, 0.2, 3.7), darker(VELVET, 0.25), 0.05)
        for i in range(6):  # curtains, with soft folds
            b.rod((side * (4.2 - i * 0.3), -1.55, 1.15), (side * (4.2 - i * 0.3), -1.55, 6.3), 0.2, darker(VELVET, 0.12 * (i % 2)), sides=16)
    for i in range(13):
        b.ball((0.8, 0.3, 0.8), ((i - 6) * 0.72, -2.1, 6.15), VELVET)


def show_sign(b, s):
    sign_board(b, 8.6, 2.0, 1.0, "PENTO TOWN  04", "The Amazing Makeover", 0.78)
    for side in (-1, 1):
        star(b, side * 4.2, -0.3, 0.95, 0.62)


def free_hugs_sign(b, s):
    for x in (-3.1, 3.1):
        b.box((0.26, 0.26, 7.6), (x, 0.05, 3.8), "#96573A", 0.04)
        b.ball((0.4,) * 3, (x, 0, 8.3), AMBER)
    sign_board(b, 7.1, 2.0, 7.2, "PENTO TOWN  05", "FREE HUGS", 1.0)


def audience_bench(b, s):
    b.box((2.66, 1.1, 0.3), (0, -0.05, 0.6), "#F07F63", 0.1)
    b.box((2.66, 1.2, 0.2), (0, 0, 0.42), "#96573A", 0.05)
    b.box((2.66, 0.2, 0.95), (0, 0.55, 0.8), "#96573A", 0.06)
    for x in (-1.05, 1.05):
        b.box((0.2, 0.8, 0.35), (x, 0, 0.17), METAL, 0.03)


def park_lamp(b, s):
    b.box((0.5, 0.5, 0.6), (0, 0, 0.3), METAL, 0.08)
    b.rod((0, 0, 0.5), (0, 0, 2.45), 0.09, METAL)
    b.rod((0, 0, 2.3), (0, 0, 2.55), 0.2, METAL, 0.42, 32)
    b.ball((1.0,) * 3, (0, 0, 2.9), LAMP)


def park_flower(b, s):
    """Five petals on a small green cushion."""
    b.ball((0.54, 0.51, 0.26), (0, 0, 0.09), LEAVES["GREEN"])
    for i in range(5):
        a = math.tau * i / 5
        b.ball((0.17, 0.17, 0.1), (0.12 * math.cos(a), -0.03 + 0.12 * math.sin(a), 0.27), WHITE)
    b.ball((0.13, 0.13, 0.11), (0, -0.03, 0.31), "#E8902F")


def heart(b, s):
    """A clay heart, facing the front."""
    points = [(16 * math.sin(t) ** 3 / 32, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 32)
              for t in (math.tau * i / 40 for i in range(40))]
    b.plate([[(x * 1.18, z * 1.18 + 0.01) for x, z in points]], 0.14, WHITE, 0.01)
    b.place = b.place @ Matrix.Translation((0, -0.05, 0))
    b.plate([points], 0.16, "#FF4D78", 0.015)
    b.place = Matrix()


# ------------------------------------------------------------------ PIECES: THE NEW DISTRICT
def apartments(b, s):
    """Three floors that never quite agree."""
    floors = (("#F5CFA2", 0), ("#9FD0C4", 0.22), ("#F6B8A6", -0.18))
    for i, (colour, x) in enumerate(floors):
        z = 1.15 + i * 2.2
        b.box((3.7, 3.1, 2.2), (x, 0, z), colour, 0.12)
        for side in (-1, 1):
            if i or side > 0:
                window(b, x + side * 0.95, z + 0.1, -1.55, 0.85, 1.0)
            facing(b, side)
            window(b, 0, z + 0.1, -(1.85 + side * x), 0.9, 1.0)
            b.place = Matrix()
        if i:  # a balcony with flowers
            b.box((1.3, 0.6, 0.14), (x - 0.95, -1.8, z - 0.62), KERB, 0.04)
            b.box((1.3, 0.1, 0.4), (x - 0.95, -2.06, z - 0.4), METAL, 0.03)
            for k in range(4):
                b.ball((0.24,) * 3, (x - 1.4 + k * 0.3, -2.06, z - 0.14), (RED, GOLD, WHITE)[k % 3])
    door(b, -0.95, -1.55, METAL, 1.4)
    b.box((4.1, 3.5, 0.5), (-0.18, 0, 6.85), ROOFS["TEAL"], 0.2)
    b.box((1.2, 1.2, 0.8), (0.6, 0.5, 7.3), WALL, 0.08)


def bakery(b, s):
    """You can find it by the doughnut."""
    shop(b, Paint("CORAL"))
    old = upright(b, 0, -0.5, 4.75)
    b.ring(0.75, 0.42, 0, "#E0A25F")
    b.ring(0.75, 0.4, 0.08, "#FF9DB4")
    chance = random.Random(5)
    for _ in range(18):
        a, r = chance.uniform(0, math.tau), 0.75 + chance.uniform(-0.2, 0.2)
        b.ball((0.14, 0.14, 0.1), (r * math.cos(a), r * math.sin(a), 0.46), chance.choice((WHITE, GOLD, "#7CCBD0")))
    b.place = old


def greenhouse(b, s):
    glass = "#CDEBDD"
    b.box((4.0, 2.8, 0.5), (0, 0.6, 0.25), KERB, 0.06)
    b.box((3.8, 2.6, 1.9), (0, 0.6, 1.4), glass, 0.04)
    for side in (-1, 1):
        b.place = Matrix.Translation((0, 0.6 + side * 0.68, 2.72)) @ Matrix.Rotation(side * math.radians(-35), 4, "X")
        b.box((4.0, 1.75, 0.1), (0, 0, 0), glass, 0.03)
        for i in range(5):
            b.box((0.1, 1.8, 0.16), ((i - 2) * 0.96, 0, 0.02), WHITE, 0.02)
        b.place = Matrix()
    b.box((4.1, 0.16, 0.16), (0, 0.6, 3.22), WHITE, 0.03)
    for i in range(5):
        for y in (-0.72, 1.92):
            b.box((0.12, 0.12, 2.1), ((i - 2) * 0.95, y, 1.4), WHITE, 0.02)
    b.box((0.9, 0.14, 1.7), (0, -0.76, 1.1), WOOD, 0.04)
    for side in (-1, 1):
        b.box((1.5, 0.7, 0.3), (side * 1.35, -1.6, 0.15), WOOD, 0.05)
        for i in range(4):
            b.ball((0.4, 0.4, 0.5), (side * 1.35 - 0.5 + i * 0.33, -1.6, 0.45), LEAVES["GREEN" if i % 2 else "DEEP"])


def field(b, s):
    """Five rows of vegetables."""
    for i in range(5):
        x = (i - 2) * 0.95
        b.box((0.6, 4.5, 0.24), (x, 0, 0.1), "#A9714B", 0.09)
        for k in range(6):
            y = -1.95 + k * 0.78
            if i % 2:
                b.ball((0.42, 0.42, 0.34), (x, y, 0.32), "#F29B45")
                b.ball((0.1, 0.1, 0.16), (x, y, 0.5), LEAVES["DEEP"])
            else:
                b.ball((0.5, 0.5, 0.36), (x, y, 0.3), LEAVES["GREEN"])


def empty_plot(b, s):
    """Something will be built here. What would you like?"""
    b.box((4.3, 4.3, 0.08), (0, 0, 0.03), "#D9B27C", 0.03)
    for side in (-1, 1):
        for i in range(5):
            b.box((0.14, 0.14, 0.7), (side * 2.1, (i - 2) * 1.02, 0.35), WOOD, 0.03)
            b.box((0.14, 0.14, 0.7), ((i - 2) * 1.02, 2.1, 0.35), WOOD, 0.03)
        b.box((0.08, 4.2, 0.12), (side * 2.1, 0, 0.5), KERB, 0.02)
    b.box((4.2, 0.08, 0.12), (0, 2.1, 0.5), KERB, 0.02)
    for c, r in SHAPES["P"]:  # the first five blocks have arrived
        b.box((0.62,) * 3, (0.5 + c * 0.64, 0.9, 0.38 + (2 - r) * 0.64), "#E6A06A", 0.06)
    for i in range(4):
        b.box((1.1, 0.7, 0.12), (-1.0, 0.6, 0.13 + i * 0.13), PAVING if i % 2 else KERB, 0.03)
    for x in (-1.7, 1.7):  # cones
        b.rod((x, -1.8, 0.05), (x, -1.8, 0.65), 0.22, RED, 0.04)
        b.rod((x, -1.8, 0.28), (x, -1.8, 0.42), 0.165, WHITE, 0.12)
    for x in (-0.7, 0.7):
        b.rod((x, -1.5, 0), (x, -1.5, 1.2), 0.06, WOOD)
    b.box((2.0, 0.12, 0.7), (0, -1.55, 1.2), GOLD, 0.05)
    b.text("SOON!", 0, 1.2, 0.46, -1.62)


HUB, WHEEL = 6.1, 4.5


def wheel_stand(b, s):
    for y in (-1.1, 1.1):
        for x in (-2.6, 2.6):
            b.rod((x, y * 1.3, 0), (0, y, HUB), 0.17, METAL)
        b.ball((0.8, 0.3, 0.8), (0, y * 1.08, HUB), GOLD)
    b.rod((0, -1.2, HUB), (0, 1.2, HUB), 0.2, METAL)
    b.box((6.4, 3.6, 0.3), (0, 0, 0.1), KERB, 0.1)
    b.box((1.2, 0.9, 1.4), (3.4, -2.6, 0.7), RED, 0.08)  # tickets
    b.box((0.8, 0.1, 0.5), (3.4, -3.05, 0.95), GLASS, 0.02)
    b.rod((3.4, -2.6, 1.4), (3.4, -2.6, 2.0), 0.95, KERB, 0.05, 24)


def wheel_ring(b, s):
    """Its origin is the hub, so it can turn."""
    for y in (-0.75, 0.75):
        old = upright(b, 0, y, 0)
        b.ring(WHEEL, 0.11, 0, WHITE)
        b.ring(WHEEL * 0.55, 0.07, 0, RED)
        b.place = old
        for i in range(12):
            a = math.tau * i / 12
            b.rod((0, y, 0), (WHEEL * math.cos(a), y, WHEEL * math.sin(a)), 0.05, RED if i % 2 else WHITE, sides=10)
    for i in range(12):
        a = math.tau * i / 12
        b.rod((WHEEL * math.cos(a), -0.8, WHEEL * math.sin(a)), (WHEEL * math.cos(a), 0.8, WHEEL * math.sin(a)), 0.07, GOLD, sides=10)


def big_wheel(b, s):
    """The whole wheel as one piece that stands still. On a map it is made of parts, so it turns."""
    wheel_stand(b, s)
    b.place = Matrix.Translation((0, 0, HUB))
    wheel_ring(b, s)
    for i, letter in enumerate(SHAPES):
        a = math.tau * i / 12
        b.place = Matrix.Translation((WHEEL * math.cos(a), 0, HUB + WHEEL * math.sin(a)))
        cabin(b, letter)
    b.place = Matrix()


def cabin(b, letter):
    """One for each character. It hangs from its origin."""
    b.box((1.0, 1.1, 0.55), (0, 0, -0.95), COLOURS[letter], 0.12)
    b.box((1.1, 1.2, 0.16), (0, 0, -0.12), darker(COLOURS[letter], 0.25), 0.06)
    for x in (-0.42, 0.42):
        for y in (-0.46, 0.46):
            b.box((0.08, 0.08, 0.7), (x, y, -0.5), WHITE, 0)


def cinema(b, s):
    """Now showing: Pento Town, the feature film."""
    b.box((8.6, 5.2, 4.8), (0, 0, 2.4), "#D98A7C", 0.14)
    b.box((5.4, 5.4, 6.2), (0, 0, 3.1), "#C96F66", 0.14)
    b.box((5.9, 5.8, 0.5), (0, 0, 6.35), METAL, 0.18)
    for side in (-1, 1):
        b.box((1.9, 5.5, 0.4), (side * 3.5, 0, 4.95), METAL, 0.14)
        b.box((1.15, 0.14, 1.9), (side * 3.5, -2.62, 2.1), AMBER, 0.04)  # posters
        b.box((0.95, 0.14, 1.7), (side * 3.5, -2.67, 2.1), NIGHTFALL, 0.03)
        star(b, side * 3.5, -2.78, 2.2, 0.36)
        facing(b, side)
        for x in (-1.2, 1.2):
            window(b, x, 2.4, -4.3, 0.9, 1.3)
        b.place = Matrix()
    b.box((6.2, 1.5, 0.35), (0, -3.2, 2.75), VELVET, 0.1)
    for i in range(12):
        b.ball((0.18,) * 3, ((i - 5.5) * 0.52, -3.96, 2.75), LIGHT)
    for x in (-0.95, 0.95):
        b.box((1.6, 0.14, 2.1), (x, -2.72, 1.05), GLASS, 0.04)
        b.box((0.08, 0.1, 0.8), (x * 0.25, -2.85, 1.1), GOLD, 0.02)
    b.box((2.2, 3.2, 0.06), (0, -4.0, 0.04), VELVET, 0.02)  # a red carpet
    b.place = Matrix.Translation((0, -2.8, 0))
    sign_board(b, 5.2, 1.9, 4.55, "NOW SHOWING", "PENTO TOWN", 0.64)
    b.place = Matrix()


def school(b, s):
    roof = ROOFS["CORAL"]
    b.box((12, 4.2, 4.2), (0, 0, 2.1), "#F7DDAF", 0.14)
    b.box((12.1, 4.3, 0.35), (0, 0, 0.17), darker(WALL, 0.18), 0.06)
    b.box((12.6, 4.8, 0.7), (0, 0, 4.45), roof, 0.28)
    b.box((11, 3.2, 0.5), (0, 0, 4.95), roof, 0.2)
    b.box((3.2, 4.9, 5.6), (0, -0.1, 2.8), WALL, 0.14)
    b.box((3.7, 5.4, 0.6), (0, -0.1, 5.85), roof, 0.24)
    for x in (-0.6, 0.6):
        b.box((0.16, 0.16, 1.1), (x, -0.1, 6.6), WHITE, 0.03)
    b.rod((0, -0.1, 7.05), (0, -0.1, 7.9), 1.1, roof, 0.05, 4)
    b.rod((0, -0.1, 6.45), (0, -0.1, 6.95), 0.34, GOLD, 0.16)
    b.box((2.0, 0.16, 2.3), (0, -2.58, 1.1), KERB, 0.04)
    for x in (-0.45, 0.45):
        b.box((0.84, 0.12, 2.1), (x, -2.66, 1.05), ROOFS["TEAL"], 0.04)
    b.box((2.7, 0.14, 0.8), (0, -2.6, 3.1), METAL, 0.05)
    b.text("SCHOOL", 0, 3.1, 0.56, -2.69, CREAM)
    b.rod((0, -2.5, 4.4), (0, -2.66, 4.4), 0.55, WHITE, sides=32)
    b.line((0, 4.4), (0, 4.76), 0.07, -2.66)
    b.line((0, 4.4), (0.26, 4.4), 0.07, -2.66)
    for x in (-5, -3.7, -2.4, 2.4, 3.7, 5):
        for z in (1.35, 3.1):
            window(b, x, z, -2.1, 0.85, 0.95)
    b.rod((-6.3, -4.6, 0), (-6.3, -4.6, 5), 0.07, WHITE)
    b.box((1.3, 0.05, 0.8), (-5.6, -4.6, 4.5), ROOFS["TEAL"], 0.02)
    for c, r in SHAPES["X"]:  # hopscotch
        b.box((0.8, 0.8, 0.04), (3.2 + c * 0.86, -5.3 + (2 - r) * 0.86, 0.04), COLOURS["XFTWY"[(c + r) % 5]], 0.01)


def library(b, s):
    """A shelf of giant books with a door in it."""
    b.box((9.0, 3.2, 0.4), (0, 0.2, 0.2), KERB, 0.08)
    b.box((8.6, 2.8, 4.2), (0, 0.3, 2.3), "#E9C08C", 0.1)
    colours = [COLOURS[k] for k in "FTLWNXVPYI"]
    for i in range(10):
        x, high = (i - 4.5) * 0.84, 3.6 + 0.55 * ((i * 7) % 4) / 3
        if i in (4, 5):
            continue
        colour = darker(colours[i], 0.12)
        b.box((0.78, 0.5, high), (x, -1.2, 0.4 + high / 2), colour, 0.12)
        for z in (0.9, high - 0.2):
            b.box((0.8, 0.52, 0.12), (x, -1.2, z + 0.1), CREAM, 0.02)
        window(b, x, 2.3, -1.44, 0.3, 0.8)
    b.box((1.5, 0.3, 2.5), (0, -1.2, 1.6), KERB, 0.05)
    for x in (-0.35, 0.35):
        b.box((0.66, 0.14, 2.1), (x, -1.38, 1.45), WOOD, 0.04)
    b.box((2.6, 0.2, 0.7), (0, -1.5, 3.55), METAL, 0.05)
    b.text("LIBRARY", 0, 3.55, 0.48, -1.62, CREAM)
    for side in (-1, 1):  # an open book for a roof
        b.place = Matrix.Translation((side * 2.35, 0.2, 5.1)) @ Matrix.Rotation(side * math.radians(16), 4, "Y")
        b.box((5.0, 3.9, 0.3), (0, 0, 0.1), ROOFS["PURPLE"], 0.1)
        b.box((4.7, 3.6, 0.26), (0, 0, -0.14), CREAM, 0.06)
        b.place = Matrix()


def market(b, s):
    """Five stalls: apples, oranges, plums, lettuces and lemons."""
    for i, (paint, fruit) in enumerate((("CORAL", RED), ("ORANGE", "#F29B45"), ("PURPLE", "#8F73C4"), ("TEAL", "#6DAF48"), ("CORAL", "#F8D25C"))):
        x = (i - 2) * 2.8
        for side in (-1, 1):
            for y in (-0.8, 0.8):
                b.box((0.12, 0.12, 2.3), (x + side * 1.05, y, 1.2), WHITE, 0.03)
        b.box((2.2, 1.5, 0.8), (x, -0.1, 0.5), WOOD, 0.06)
        b.place = Matrix.Translation((x, -0.95, 0.98)) @ Matrix.Rotation(math.radians(20), 4, "X")
        b.box((2.2, 0.9, 0.14), (0, 0.3, 0), KERB, 0.04)
        for k in range(12):
            b.ball((0.32,) * 3, (-0.85 + (k % 6) * 0.34, 0.12 + (k // 6) * 0.36, 0.17), fruit)
        b.place = Matrix.Translation((x, 0, 2.45)) @ Matrix.Rotation(math.radians(12), 4, "X")
        for k in range(7):
            b.box((0.36, 2.5, 0.12), ((k - 3) * 0.36, -0.1, 0), ROOFS[paint] if k % 2 else WHITE, 0.04)
        b.place = Matrix()


DISTRICT_PIECES = {"apartments": ("Apartments", apartments), "bakery": ("Bakery", bakery), "greenhouse": ("Greenhouse", greenhouse),
                   "field": ("Vegetable field", field), "empty_plot": ("Empty plot", empty_plot), "big_wheel": ("Big wheel", big_wheel),
                   "wheel_stand": ("Wheel stand", wheel_stand), "wheel_ring": ("Wheel ring", wheel_ring),
                   "cinema": ("Cinema", cinema), "school": ("School", school), "library": ("Library", library), "market": ("Market", market)}

STORY_PIECES = {"show_stage": ("Makeover stage", show_stage), "show_sign": ("Makeover sign", show_sign),
                "free_hugs_sign": ("Free Hugs sign", free_hugs_sign), "audience_bench": ("Audience bench", audience_bench),
                "park_lamp": ("Park lamp", park_lamp), "park_flower": ("Park flower", park_flower), "heart": ("Heart", heart)}

CAFE_PIECES = {"circle_cafe": ("Circle Coffee", circle_cafe), "circle_sign": ("Circle Coffee sign", circle_sign),
               "cafe_doors": ("Cafe doors", cafe_doors), "cafe_counter": ("Round counter", cafe_counter),
               "cafe_table": ("Round table", cafe_table), "cafe_stool": ("Round stool", cafe_stool),
               "cafe_sofa": ("Shell sofa", cafe_sofa), "coffee_cup": ("Coffee cup", coffee_cup),
               "pendant_light": ("Pendant light", pendant_light), "round_window": ("Round window", round_window),
               "square_planter": ("The square planter", square_planter)}
# Her model: the piece above that stands in for it when her folder is not there.
TWINS = {"CircleCoffeeExterior": "circle_cafe", "CircleCoffeeSign": "circle_sign", "CafeDoor": "cafe_doors",
         "CafeCounter": "cafe_counter", "CafeTable": "cafe_table", "CafeStool": "cafe_stool", "CafeSofa": "cafe_sofa",
         "CoffeeCup": "coffee_cup", "PendantLight": "pendant_light", "RoundWindow": "round_window", "SquarePlanter": "square_planter",
         "Stage": "show_stage", "ShowSign": "show_sign", "FreeHugsSign": "free_hugs_sign", "AudienceBench": "audience_bench",
         "ParkFlower": "park_flower", "BigTree": "balloon_tree", "Balloon": "balloon", "ParkBench": "bench"}
TWIN_SIZE = {"BigTree": 1.6, "Balloon": 1.9, "ParkBench": 1.75}  # yours are smaller than hers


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
    **{k: (label, "Circle Coffee", draw) for k, (label, draw) in CAFE_PIECES.items()},
    **{k: (label, "Episodes", draw) for k, (label, draw) in STORY_PIECES.items()},
    **{k: (label, "New district", draw) for k, (label, draw) in DISTRICT_PIECES.items()},
}
PIECES = dict(sorted(PIECES.items(), key=lambda p: ("Ground", "Buildings", "Homes", "Nature", "Street", "Circle Coffee", "Episodes", "New district").index(p[1][1])))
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


# ------------------------------------------------------------------ YOUR SISTER'S MODELS
def sister_models(folder):
    """{name: its newest .glb}, for a folder with Name/v01/Name_v01.glb inside."""
    folder, found = bpy.path.abspath(folder) if folder else "", {}
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        if not os.path.isdir(os.path.join(folder, name)):
            continue
        for version in os.listdir(os.path.join(folder, name)):
            path = os.path.join(folder, name, version, f"{name}_{version}.glb")
            if re.fullmatch(r"v\d+", version) and os.path.isfile(path):
                if name not in found or int(version[1:]) > found[name][0]:
                    found[name] = (int(version[1:]), path)
    return {name: path for name, (_, path) in found.items()}


def front_of(path):
    """Which way a model faces, from its README. Returns the turn that makes it face -y, like your doors."""
    try:
        with open(os.path.join(os.path.dirname(path), "README.md"), encoding="utf-8") as fh:
            front = re.search(r"主面\s*([+-][XYZ])", fh.read())
    except OSError:
        front = None
    return {"+X": -90, "-X": 90, "-Z": 180}.get(front[1] if front else "+Z", 0)


class Sister:
    """Brings her models in. Each file is read once, joined into one mesh, then shared by every copy."""

    def __init__(self):
        self.models, self.whose, self.turns, self.missing = {}, "MINE", {}, set()

    def start(self, folder, whose):
        self.models = sister_models(folder)
        self.whose, self.turns, self.missing = whose if self.models else "MINE", {}, set()

    def stop(self):
        self.models, self.whose = {}, "MINE"

    def mesh(self, name, scale, shift=(0, 0, 0)):
        """One of her models: facing -y, standing on the ground in its middle, in your sizes. None if it is not there."""
        if name not in self.models:
            self.missing.add(name)
            return None
        label = f"Town sister {name} {scale:g} {shift[0]:g} {shift[1]:g} {shift[2]:g}"
        mesh = bpy.data.meshes.get(label)
        if mesh:
            return mesh
        kinds = ("objects", "meshes", "materials", "scenes", "collections")
        before = {k: set(getattr(bpy.data, k)) for k in kinds}
        window = bpy.context.window
        current = window.scene if window else None
        bpy.ops.import_scene.gltf(filepath=self.models[name])
        if window:
            window.scene = current
        bpy.context.view_layer.update()
        new = {k: [i for i in getattr(bpy.data, k) if i not in before[k]] for k in kinds}
        parts = [o for o in new["objects"] if o.type == "MESH" and o.users_scene]  # leaves out the importer's helpers
        for part in parts:
            place = part.matrix_world.copy()
            part.data = part.data.copy()
            part.parent = None
            part.matrix_world = place
        if len(parts) > 1:
            with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts,
                                           selected_editable_objects=parts):
                bpy.ops.object.join()
        if parts:
            mesh = parts[0].data
            mesh.transform(Matrix.Rotation(math.radians(front_of(self.models[name])), 4, "Z") @ parts[0].matrix_world)
            low, top = (Vector([pick(v.co[i] for v in mesh.vertices) for i in range(3)]) for pick in (min, max))
            middle = Vector(((low.x + top.x) / 2, (low.y + top.y) / 2, low.z))
            mesh.transform(Matrix.Translation(shift) @ Matrix.Scale(scale, 4) @ Matrix.Translation(-middle))
            mesh.name = label
        # the importer brings objects, scenes and spare meshes along: tidy them away
        for obj in [o for o in bpy.data.objects if o not in before["objects"]]:
            bpy.data.objects.remove(obj)
        for extra in [i for i in bpy.data.scenes if i not in before["scenes"]]:
            bpy.data.scenes.remove(extra)
        for extra in [i for i in bpy.data.collections if i not in before["collections"]]:
            bpy.data.collections.remove(extra)
        for extra in [i for i in bpy.data.meshes if i not in before["meshes"] and i != mesh]:
            bpy.data.meshes.remove(extra)
        for mat in new["materials"]:
            mat.name = f"Sister {name} {mat.name}"
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
            if bsdf and not bsdf.inputs["Base Color"].is_linked and not bsdf.inputs["Normal"].is_linked:
                clay(mat, False, 0.6)  # the same clay as your town, a little gentler
        return mesh

    def instead_of(self, kind):
        """Her version of one of your pieces when it is her turn, or None."""
        if self.whose == "MINE" or kind not in SWAPS:
            return None
        scale, run, names = SWAPS[kind]
        count = self.turns[kind] = self.turns.get(kind, -1) + 1
        if self.whose == "BOTH":
            if count // run % 2:
                return None
            count = count // (2 * run) * run + count % run
        return self.mesh(names[count % len(names)], scale, SHIFT.get(kind, (0, 0, 0)))


SISTER = Sister()


def put_hers(target, name, scale, place, turn=0.0):
    twin = TWINS.get(name) if name not in SISTER.models else None
    mesh = mesh_of(twin, Paint()) if twin else SISTER.mesh(name, scale)
    if mesh:
        obj = bpy.data.objects.new(f"Sister {name}", mesh)
        if twin:
            obj.scale = (scale * TWIN_SIZE.get(name, 1),) * 3
        target.objects.link(obj)
        obj.location, obj.rotation_euler.z = place, math.radians(turn)
        return obj


def put(target, kind, paint, place=(0, 0, 0), turn=0.0, parent=None):
    obj = bpy.data.objects.new(PIECES[kind][0], SISTER.instead_of(kind) or mesh_of(kind, paint))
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
ISLANDS = ("ISLAND", "TOGETHER")  # the maps with a sea around them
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
    land = {(c, r) for r, row in enumerate(rows) for c, m in enumerate(row) if m not in " ~j"}
    edge = [(c, r) for c, r in land if any((c + i, r + j) not in land for i in (-1, 0, 1) for j in (-1, 0, 1))]

    def draw(b):
        for extra, z, colour in ((1.3, -1.025, FOAM), (5.5, -1.04, WATER)):
            k = (TILE + extra) / 2  # one flat sheet: overlapping ones would show dark patches
            spots = [where(c, r) for c, r in edge]
            across, along = (sorted({round(q[i] + d, 3) for q in spots for d in (-k, k)}) for i in (0, 1))
            part, corners = bmesh.new(), {}

            def corner(x, y):
                if (x, y) not in corners:
                    corners[x, y] = part.verts.new((x, y, z))
                return corners[x, y]

            for x0, x1 in zip(across, across[1:]):
                for y0, y1 in zip(along, along[1:]):
                    x, y = (x0 + x1) / 2, (y0 + y1) / 2
                    if any(abs(q[0] - x) < k and abs(q[1] - y) < k for q in spots):
                        part.faces.new((corner(x0, y0), corner(x1, y0), corner(x1, y1), corner(x0, y1)))
            b.merge(part, colour, False)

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


def find_lot(rows, c, r, seen):
    """All the tiles with the same number that touch this one."""
    lot, todo = [], [(c, r)]
    while todo:
        q = todo.pop()
        if q not in seen and 0 <= q[1] < len(rows) and 0 <= q[0] < len(rows[0]) and rows[q[1]][q[0]] == rows[r][c]:
            seen.add(q)
            lot.append(q)
            todo += [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
    return lot


def steady(obj):
    """Everything this object does goes at an even speed, without slowing down between keyframes."""
    action = obj.animation_data.action
    if hasattr(action, "layers") and action.layers:  # Blender 4.4 and newer
        curves = [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    else:
        curves = action.fcurves
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def build_wheel(col, place):
    """The big wheel. It turns once in 24 seconds, and the cabins stay upright. Press Play."""
    x, y, z = place
    put(col, "wheel_stand", Paint(), place)
    ring = put(col, "wheel_ring", Paint(), (x, y, z + HUB))
    parts = [(ring, 1)]
    for i, letter in enumerate(SHAPES):
        a = math.tau * i / 12
        seat = one_off(col, f"Cabin {letter}", lambda b, letter=letter: cabin(b, letter))
        seat.parent, seat.location = ring, (WHEEL * math.cos(a), 0, WHEEL * math.sin(a))
        parts.append((seat, -1))
    for obj, way in parts:
        for frame, turns in ((1, 0), (7201, 10)):
            obj.rotation_euler.y = way * turns * math.tau
            obj.keyframe_insert("rotation_euler", index=1, frame=frame)
        steady(obj)
        obj.rotation_euler.y = 0


def build_lot(col, street, mark, cells, where, shots, crowd):
    """A bigger place, in the middle of its tiles."""
    name, tile, things = LOTS[mark]
    corners = [where(*q) for q in cells]
    x, y = ((min(p[i] for p in corners) + max(p[i] for p in corners)) / 2 for i in (0, 1))
    wide = max(p[0] for p in corners) - min(p[0] for p in corners) + TILE
    made, floor = [], 0.09 if tile == "tile_plaza" else 0.01
    for model, scale, dx, dy, turn in things:
        spot = (x + dx, y + dy, floor)
        if model == "big_wheel":
            build_wheel(street, spot)
            made.append(True)
        elif model in PIECES:
            made.append(put(col, model, Paint(), spot, turn))
            made[-1].scale = (scale,) * 3
        else:
            made.append(put_hers(col, model, scale, spot, turn))
    for letter, dx, dy, up, turn, size in LOT_PEOPLE.get(mark, []) if crowd and any(made) else []:
        crowd.enter(letter, (x + dx, y + dy, up), turn, size=size)
    if any(made):
        shots.append((name, (x, y, 5.6 if mark == "5" else 2.4), wide * (1.1 if mark == "5" else 0.75) + 3, 18, 18))


def rest_on(handle, height):
    """Lower or lift a posed character until its lowest point is at this height."""
    bpy.context.view_layer.update()
    layer = next(c for c in bpy.data.scenes if handle.name in c.collection.all_objects).view_layers[0]
    layer.update()
    low = min((o.matrix_world @ v.co).z for o in [handle, *handle.children_recursive] if o.type == "MESH" for v in o.data.vertices)
    handle.location.z += height - low


def build_town(scene, s, plan):
    """Reads a map, sign by sign. Returns the camera shots worth having."""
    rows = [r.ljust(max(map(len, plan))) for r in plan]
    high, wide = len(rows), len(rows[0])
    ground_col, buildings, green, street, people = (group(scene, n) for n in ("Ground", "Buildings", "Nature", "Street", "Characters"))
    chance, folder = random.Random(s.seed), models_folder(s) if s.people else None
    cast = Cast(people, folder, s.people_size) if folder else StandIns(people, s) if s.people else None
    cars, boats, homes, shots, capes, lots = 0, 0, 0, [], {}, set()

    crowd = Actors(people, s, cast) if s.people and s.stories else None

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
            if mark == "j":  # a pier, pointing out to sea
                along = any(sign(c + k, r) != " " for k in (-1, 1))
                put(street, "pier", Paint(), (x, y, 0), 90 if along else 0)
                if chance.random() < 0.6:
                    put(street, "boat", Paint(chance.choice(list(ROOFS))), (x, y - 2.3, -1.15) if along else (x + 2.3, y, -1.15), 0 if along else 85)
                continue
            if mark in LOTS:
                put(ground_col, LOTS[mark][1], Paint(), (x, y, 0))
                if (c, r) not in lots:  # the first tile of a lot builds all of it
                    build_lot(buildings, street, mark, find_lot(rows, c, r, lots), where, shots, crowd)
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
                    if mark == "#" and arms in ("NS", "EW") and cars < max(6, wide * high // 60) and chance.random() < 0.3:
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
                elif mark in "abGgE":
                    kind = {"a": "apartments", "b": "bakery", "G": "greenhouse", "g": "field", "E": "empty_plot"}[mark]
                    put(buildings, kind, paint, (x, y + (0.6 if mark in "ab" else 0), 0))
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


# Which square has the face, as in the episodes (column, row).
FACES = dict(F=(1, 0), I=(0, 0), L=(0, 0), N=(1, 0), P=(0, 0), T=(1, 0), U=(1, 1), V=(0, 2), W=(0, 0), X=(1, 1), Y=(1, 0), Z=(1, 1))


class Actors:
    """Your characters if the models folder is there, or simple ones made of five cubes."""

    def __init__(self, col, s, cast=None):
        folder = models_folder(s) if s.people and not cast else None
        self.col, self.on = col, s.people
        self.cast = cast or (Cast(col, folder, 1.0) if folder else None)

    def enter(self, letter, place, turn=0.0, prop=True, size=1.0):
        if not self.on:
            return None
        if self.cast:
            return self.cast.enter(letter, place, turn, prop, size)
        cells = SHAPES[letter]
        wide, high = max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1

        def draw(b):
            for c, r in cells:
                b.box((0.98,) * 3, (c - (wide - 1) / 2, 0, high - r - 0.5), COLOURS[letter], 0.12)
            c, r = FACES[letter]
            x, z = c - (wide - 1) / 2, high - r - 0.5
            for k in (-0.2, 0.2):
                b.ball((0.15, 0.08, 0.2), (x + k, -0.5, z + 0.06), INK)
                b.ball((0.18, 0.05, 0.11), (x + k * 1.7, -0.49, z - 0.15), "#FF8F9C")
            b.tube([(x + 0.11 * math.cos(q), -0.52, z - 0.08 + 0.09 * math.sin(q))
                    for q in (math.radians(200 + 14 * i) for i in range(11))], 0.02, INK)

        obj = one_off(self.col, letter, draw)
        obj.location, obj.rotation_euler.z, obj.scale = place, math.radians(turn), (size,) * 3
        return obj

    def finish(self):
        if self.cast:
            self.cast.finish()


class StandIns:
    """Simple characters for the maps, used the same way as Cast."""

    def __init__(self, col, s):
        self.actors, self.size = Actors(col, s), s.people_size

    def enter(self, letter, place, turn=0.0, prop=True, size=None):
        return self.actors.enter(letter, place, turn, prop, size or self.size)

    def finish(self):
        pass


def stage_set(scene):
    return [group(scene, n) for n in ("Ground", "Buildings", "Nature", "Street", "Characters")]


def sized(obj, scale):
    obj.scale = (scale,) * 3
    return obj


def question(col, place, mark="?", colour=INK):
    def draw(b):
        for x, z in ((-0.05, 0), (0.05, 0), (0, 0.05), (0, -0.05)):
            b.text(mark, x, z, 1.3, 0.03, CREAM)
        b.text(mark, 0, 0, 1.3, 0, colour)
    one_off(col, "Thinking", draw).location = place


def drive(obj, axis, start, end, first, last):
    """Move something from start to end, for when you press Play."""
    for frame, value in ((first, start), (last, end)):
        obj.location[axis] = value
        obj.keyframe_insert("location", index=axis, frame=frame)
    scene = next(c for c in bpy.data.scenes if obj.name in c.collection.all_objects)
    scene.frame_start, scene.frame_end = 1, last + 20


def build_bridge(scene, s):
    """Episode 1. The bridge is missing, so Uncle Straight lies down and is one. He is exactly as long as the canal is wide."""
    ground_col, buildings, green, street, people = stage_set(scene)
    for c in range(-3, 4):
        for r in range(-2, 3):
            x, y = c * TILE, r * TILE
            if c == 0:
                put(ground_col, "tile_canal", Paint(), (x, y, 0))
            elif r == 0:
                put(ground_col, "road_straight", Paint(), (x, y, 0), 90)
            else:
                put(ground_col, "tile_grass", Paint(), (x, y, 0))
                if abs(c) == 1:  # a paved edge along the water
                    side = 1 if c > 0 else -1
                    one_off(ground_col, "Canal edge", lambda b: [b.box((0.95, 0.94, 0.16), (0, k - 2, 0.06), PAVING if k % 2 else darker(PAVING, 0.05), 0.04)
                                                                for k in range(5)]).location = (x - side * 2.0, y, 0)
    for side in (-1, 1):
        for y in (-1.2, 1.2):
            for x in (2.85, 3.9):
                put(street, "bollard", Paint(), (side * x, y, 0))
        put(street, "lamp", Paint(), (side * 5.2, -3.1, 0))
        for x, y, roof in ((7.2, 7.6, "TEAL"), (12.6, 7.6, "ORANGE"), (9.8, -8.4, "CORAL")):
            sized(put(buildings, "townhouse", Paint(roof if side > 0 else {"TEAL": "PURPLE", "ORANGE": "CORAL", "CORAL": "TEAL"}[roof]), (side * x, y, 0)), 1.1)
        for x, y, kind, leaf in ((4.7, 4.4, "tree_tall", "DEEP"), (4.8, -5.8, "tree_round", "GREEN"), (4.6, 9.6, "tree_round", "YELLOW"), (4.9, -10, "tree_tall", "GREEN")):
            put(green, kind, Paint(leaf=leaf), (side * x, y, 0))
        put(green, "bush", Paint(), (side * 6.6, 3.4, 0))
    put(street, "signpost", Paint(), (-3.4, 3.4, 0))
    for i, (x, y) in enumerate(((0.7, -5.6), (0.1, -4.7), (1.3, -4.4))):
        sized(put(street, "duck", Paint(), (x, y, -1), 25), 1.1 if i == 0 else 0.7)
    actors = Actors(people, s)
    hero = actors.enter("I", (-2.5, 0, -0.42), prop=False)
    if hero:
        hero.rotation_mode = "QUATERNION"
        hero.rotation_quaternion = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0))).to_quaternion()
    actors.finish()
    car_ = sized(put(street, "car", Paint("CORAL"), (-0.6, 0, 0.09), 90), 0.6)
    drive(car_, 0, -11, 11, 20, 140)
    scene.frame_set(76)
    return [("The missing bridge", (0, 0.3, 0), 8.5, 0, 62), ("Over he goes", (0.4, 0, 0.3), 6.2, 28, 24)]


def build_line(scene, s):
    """Episode 2. The line is perfect: L and F fit together. And the bus has just left!"""
    ground_col, buildings, green, street, people = stage_set(scene)

    def floor(b):
        b.box((44, 36, 0.8), (0, 3, -0.45), GRASS, 0.2)
        b.box((43.6, 7.4, 0.1), (0, 4.4, 0.02), PAVING, 0.03)
        b.box((43.6, 7.6, 0.1), (0, -3.6, -0.02), ASPHALT, 0)
        b.box((43.6, 2.6, 0.1), (0, -9.1, 0.02), PAVING, 0.03)
        for y in (0.45, -7.65):
            for i in range(24):
                b.box((1.72, 0.26, 0.22), ((i - 11.5) * 1.8, y, 0.06), KERB, 0.05)
        for i in range(12):
            b.box((1.8, 0.14, 0.02), ((i - 5.5) * 3.6, -3.6, 0.04), KERB, 0)
        for i in range(6):  # the crossing
            b.box((3.2, 0.7, 0.02), (11.5, -6.7 + i * 1.22, 0.045), KERB, 0)

    one_off(ground_col, "Floor", floor)
    for i, roof in enumerate(("CORAL", "TEAL", "ORANGE", "PURPLE", "CORAL")):
        sized(put(buildings, "townhouse", Paint(roof), ((i - 2) * 8.1 - 0.4, 15.2, 0)), 1.6)
    for x, kind, leaf in ((-10, "tree_round", "DEEP"), (-4.4, "tree_round", "GREEN"), (4.2, "tree_tall", "DEEP"), (12.5, "tree_round", "YELLOW")):
        sized(put(green, kind, Paint(leaf=leaf), (x, 10.2, 0)), 1.7)
    for i in range(6):
        sized(put(green, "hedge", Paint(leaf="GREEN"), ((i - 2.5) * 6.4, 8.6, 0)), 1.3)
    sized(put(street, "bench", Paint(), (-3.4, 6.6, 0.07)), 2.2)
    sized(put(street, "bus_stop", Paint(), (9.2, 5.4, 0.07)), 1.9)
    actors = Actors(people, s)
    for letter, x in (("X", -5.8), ("L", -2.4), ("F", -0.9), ("T", 3.6)):  # F's arm rests on L's foot
        if actors.enter(letter, (x, 2.6, 0.07), prop=False):
            question(street, (x + (0.8 if letter == "F" else -0.5 if letter == "L" else 0), 2.6, 5 if letter == "L" else 4), "!", RED)
    actors.finish()
    bus_ = sized(put(street, "bus", Paint(), (11, -3.4, 0.03), 90), 1.75)
    drive(bus_, 0, 11, 34, 30, 120)
    scene.frame_set(1)
    return [("The bus just left", (1.2, 0.6, 2.4), 16, 0, 26), ("The perfect line", (-1.1, 2.6, 2.4), 11, 0, 9)]


def build_balloon(scene, s):
    """Episode 3. Y's balloon is caught in the tree. Kind L lies down to be a step."""
    ground_col, buildings, green, street, people = stage_set(scene)

    def floor(b):
        b.box((160, 90, 0.8), (0, 20, -0.42), GRASS, 0.2)
        for row in range(4):
            for i in range(24):
                b.box((1.72, 0.84, 0.12), ((i - 11.5) * 1.8 + (row % 2) * 0.9, -1.35 + row * 0.92, 0.02), (PAVING, KERB, darker(PAVING, 0.06))[(i + row * 2) % 3], 0.05)

    def hills(b):
        for x, y, wide, high, colour in ((-19, 32, 34, 13, "#9CCB9B"), (6, 38, 46, 15, "#AFD6AE"), (27, 30, 30, 11, "#8FC48A")):
            b.ball((wide, 12, high), (x, y, 0), colour)

    one_off(ground_col, "Floor", floor)
    one_off(ground_col, "Hills", hills)
    sized(put(green, "balloon_tree", Paint(), (4.7, 1.2, 0)), 1.9)
    for x, y in ((-5.4, -3.4), (5.2, -3.4), (-3.4, -6), (7.2, -6), (6.5, 4.6), (12, 3)):
        sized(put(green, "daisies", Paint(), (x, y, 0)), 1.35)
    for i in range(8):
        sized(put(street, "fence", Paint(), ((i - 3.5) * 5.9, 8.6, 0)), 1.2)
        sized(put(green, "hedge", Paint(leaf="GREEN"), ((i - 3.5) * 5.9, 7.4, 0)), 1.2)
    for x, y, kind, leaf, k in ((-8.4, 3.4, "tree_round", "GREEN", 2.1), (-7, 11, "tree_tall", "DEEP", 1.9), (15, 9, "tree_round", "DEEP", 2.2)):
        sized(put(green, kind, Paint(leaf=leaf), (x, y, 0)), k)
    sized(put(buildings, "house", Paint("PURPLE"), (-9.6, 17, 0)), 1.7)
    sized(put(buildings, "house", Paint("CORAL"), (6.5, 18, 0)), 1.7)
    sized(put(street, "bench", Paint(), (-4.8, 4.1, 0)), 2.1)
    for x, z, k in ((-9, 14.5, 1.3), (3, 17, 1.2), (17, 14.5, 1.4), (-20, 17, 1.5)):
        sized(put(green, "cloud", Paint(), (x, 34, z)), k).visible_shadow = False
    actors = Actors(people, s)
    step = actors.enter("L", (-2.6, -0.2, 0), prop=False)
    if step:
        step.rotation_euler = (0, math.radians(90 + 14.5), 0)
        rest_on(step, 0.08)
        actors.enter("Y", (-1.95, -0.2, 1.72), prop=False)
        sized(put(street, "balloon", Paint(), (-2.55, -0.85, 4.1)), 1.9).rotation_euler.y = -0.06
    actors.finish()
    return [("The lost balloon", (0.2, 0.4, 5.6), 12.5, 0, 3), ("Kind L", (-1.4, -0.2, 3), 7, -6, 8)]


def build_makeover(scene, s):
    """Episode 4. X turns all the way round and feels like someone new. Nobody can tell what changed."""
    ground_col, buildings, green, street, people = stage_set(scene)

    def floor(b):
        b.box((22, 23, 0.8), (0, 1.5, -0.45), GRASS, 0.2)
        for i in range(28):
            b.box((15, 0.56, 0.1), (0, -7.7 + i * 0.58, 0), "#F0CB97" if i % 2 else "#ECC48D", 0.02)

    one_off(ground_col, "Floor", floor)
    put(buildings, "show_stage", Paint(), (0, 3.2, 0.05))
    put(buildings, "show_sign", Paint(), (0, 0.75, 6.0))
    for x, roof in ((-6.6, "ORANGE"), (0, "PURPLE"), (6.6, "CORAL")):
        sized(put(buildings, "townhouse", Paint(roof), (x, 10.2, 0)), 1.35)
    for side in (-1, 1):
        for y, leaf in ((-1.5, "GREEN"), (3, "DEEP")):
            sized(put(green, "tree_tall", Paint(leaf=leaf), (side * 9, y, 0)), 1.6)
        sized(put(green, "hedge", Paint(leaf="GREEN"), (side * 7.4, -2.5, 0), 90), 1.25)
    actors = Actors(people, s)
    hero = actors.enter("X", (0, 0, -1.5))
    if hero:  # he turns around his own middle: press Play
        pivot = bpy.data.objects.new("X turns", None)
        people.objects.link(pivot)
        pivot.location, hero.parent = (0, 2.4, 2.7), pivot
        for frame, angle in ((20, 0), (70, 360)):
            pivot.rotation_euler.y = math.radians(angle)
            pivot.keyframe_insert("rotation_euler", index=1, frame=frame)
        scene.frame_start, scene.frame_end = 1, 100
        scene.frame_set(1)
    for x, letter in ((-3.3, "Y"), (0, "F"), (3.3, "T")):
        put(street, "audience_bench", Paint(), (x, -3.6, 0.05), 180)
        if actors.enter(letter, (x, -3.6, 0.8), 180):
            question(street, (x + 1.1, -3.6, 5.4))
    actors.finish()
    return [("The Amazing Makeover", (0, 0.3, 3.7), 13, 0, 27)]


HUG_LINE = "XTYWLNZIPFV"  # everyone but U, from the front of the line to the back


def build_free_hugs(scene, s):
    """Episode 5. U gives free hugs, and all eleven others are waiting for one."""
    ground_col, buildings, green, street, people = stage_set(scene)

    def floor(b):
        b.box((30, 44, 0.8), (0, 12, -0.45), GRASS, 0.2)
        b.box((5.6, 35.5, 0.1), (-3, 16.05, 0), "#F8CF93", 0.03)
        b.box((29, 5, 0.1), (0, -4.2, 0), "#F8CF93", 0.03)
        for i in range(19):
            b.box((1.45, 0.2, 0.16), ((i - 9) * 1.52, -6.75, 0.04), CREAM, 0.04)

    one_off(ground_col, "Floor", floor)
    for i in range(6):
        sized(put(buildings, "townhouse", Paint(list(ROOFS)[i % 4]), (-10.6, 2 + i * 6.5, 0), 90), 1.35)
    for i, roof in enumerate(("CORAL", "TEAL")):
        sized(put(buildings, "townhouse", Paint(roof), (5.5 + i * 6.8, 8.5, 0)), 1.35)
    leaves = list(LEAVES)
    for i in range(6):
        for x, k in ((-6.8, 0), (0.9, 1)):
            sized(put(green, ("tree_tall", "tree_round")[(i + k) % 2], Paint(leaf=leaves[(i * 2 + k) % 3]), (x, 4.5 + i * 5.6, 0)), 1.4)
    put(street, "free_hugs_sign", Paint(), (5.2, 0.6, 0))
    for x in (2.8, 7.6):
        put(green, "hedge", Paint(leaf="GREEN"), (x, -0.6, 0))
    chance = random.Random(s.seed)
    for _ in range(16):
        put(green, "park_flower", Paint(), (chance.uniform(-13, 13), chance.uniform(-9.4, -7.4), 0))
    actors = Actors(people, s)
    if actors.enter("U", (4.6, -4, 0.05), -12):
        for x, y, z in ((2.3, -3.4, 3.5), (6.9, -3.4, 4.3)):
            put(street, "heart", Paint(), (x, y, z))
    for i, letter in enumerate(HUG_LINE):
        actors.enter(letter, (-3 + 0.35 * (-1) ** i, -4 + i * 2.7, 0.05), 14)
    actors.finish()
    return [("The line for hugs", (1.2, 6, 2), 23, 18, 38), ("Free Hugs", (5, -2.2, 4.4), 10.5, 0, 6)]


def build_step(scene, s):
    """Episode 7. W lays eighty tiles, so that everyone can walk across. From above they make a giant W."""
    ground_col, buildings, green, street, people = stage_set(scene)
    chance = random.Random(s.seed)
    colours = ("#E0A36C", "#D8965F", "#EDBE86", "#E7AF78")

    def floor(b):
        b.box((30, 28, 0.8), (0, 0, -0.45), GRASS, 0.2)
        for side in (-1, 1):
            b.box((29.6, 5, 0.1), (0, side * 8.5, 0), "#B9B7AE", 0.03)
            for i in range(20):
                b.box((1.42, 0.2, 0.18), ((i - 9.5) * 1.48, side * 11.1, 0.04), CREAM, 0.04)
            for i in range(10):
                b.box((1.3, 0.1, 0.02), ((i - 4.5) * 2.9, side * 8.5, 0.06), CREAM, 0)

    def tiles(b):
        spots = [(c * 4 + i, r * 4 + j) for c, r in SHAPES["W"] for i in range(4) for j in range(4)]
        for i, j in spots:
            if (i, j) not in ((9, 11), (10, 11), (11, 11)):  # three to go!
                b.box((0.95, 0.95, 0.16), (i - 5.5, 5.5 - j, 0.02), chance.choice(colours), 0.04)

    one_off(ground_col, "Floor", floor)
    one_off(ground_col, "W's tiles", tiles)
    for i, (x, y) in enumerate(((4.6, 3.4), (9.6, 0.6), (-9.6, 3.6), (-5.4, -4.2), (-10.4, -3.2), (10.6, -4), (-7, 12.6), (3, 12.6), (-2.5, -12.6), (9, -12.6))):
        sized(put(green, ("tree_tall", "tree_round")[i % 2], Paint(leaf=("DEEP", "GREEN")[i % 2]), (x, y, 0)), 1.45)
        for k in range(6):
            a = math.tau * k / 6 + i
            put(green, "park_flower", Paint(), (x + 1.25 * math.cos(a), y + 1.25 * math.sin(a), 0), 60 * k)
    for x, y in ((7.4, 4.6), (-8, 0.4), (-3.4, -4.8), (8.2, -2.6)):
        put(street, "park_lamp", Paint(), (x, y, 0))
    actors = Actors(people, s)
    if actors.enter("W", (4.2, -7.3, 0.05)):
        def load(b):
            for i in range(2):
                b.box((0.98, 0.98, 0.18), (5.2, -7.3, 1.16 + i * 0.2), colours[i + 1], 0.04)
        one_off(street, "Tiles to lay", load)
    for letter, x, turn in (("Z", -4, 20), ("N", -7.4, 25)):  # waiting to walk across
        actors.enter(letter, (x, 7.6, 0.05), turn)
    actors.finish()
    return [("W at work", (3.6, -6.6, 1.5), 8, 8, 30), ("From above", (0, 0, 0), 26, 0, 88)]


# Where V sits: measured from the middle of the planter, on the floor. Her back is beside the pot and her legs are under it.
V_SEAT = (-0.53, -0.86, 0)


def build_cafe(scene, s):
    """Inside Circle Coffee. V looks for somewhere to sit, but everything is round. Almost everything!"""
    ground_col, buildings, green, street, people = (group(scene, n) for n in ("Ground", "Buildings", "Nature", "Street", "Characters"))
    far, tall = 13.0, 9.0

    def room(b):
        b.disc(15.5, -0.6, 0, "#F9CF98", 0.15)
        for low, top, inside, colour in ((0, tall, far, CAFE_WALL), (0, 1.7, far - 0.12, TEAL), (1.68, 1.9, far - 0.2, CREAM)):
            b.lathe([(inside, low), (inside, top), (far + 0.5, top), (far + 0.5, low)], colour,
                    math.radians(-5), math.radians(190), 96, True)

    walls = one_off(ground_col, "Cafe room", room)
    for face in walls.data.polygons:  # crisp edges on the wall tops
        face.use_smooth = abs(face.normal.z) < 0.5
    walls.data.set_sharp_from_angle(angle=math.radians(40))
    for angle in (-66, -36, 36, 66):
        a = math.radians(angle)
        put(buildings, "round_window", Paint(), ((far - 0.2) * math.sin(a), (far - 0.2) * math.cos(a), 2.7), -angle)
    put(buildings, "circle_sign", Paint(), (0, far - 0.35, 3.6))
    put(street, "cafe_counter", Paint(), (0, 8.6, 0))
    put(street, "coffee_cup", Paint(), (0.9, 7.6, 2.0), 20)
    put(street, "cafe_sofa", Paint(), (8.2, 6.2, 0), -42)
    put(street, "cafe_sofa", Paint(), (-8.2, 6.2, 0), 42)
    for x, y in ((-7.6, 0.9), (7.4, 0.4), (-4.6, -7.4)):
        put(street, "cafe_table", Paint(), (x, y, 0))
        put(street, "coffee_cup", Paint(), (x + 0.4, y - 0.5, 1.92), -25)
        for a in (0.5, 2.6, 4.7):
            put(street, "cafe_stool", Paint(), (x + 2.5 * math.cos(a), y + 2.5 * math.sin(a), 0))
        put(street, "pendant_light", Paint(), (x, y, 6.6))
    x, y = 1.6, -1.2
    put(green, "square_planter", Paint(), (x, y, 0))

    actors = Actors(people, s)
    if actors.enter("V", (x + V_SEAT[0], y + V_SEAT[1], V_SEAT[2]), prop=False):
        put(street, "heart", Paint(), (x - 1.35, y - 0.6, 3.9))
    if actors.enter("N", (x - 4.0, y - 0.5, 0), 4):  # N makes a good table, too
        put(street, "coffee_cup", Paint(), (x - 4.5, y - 0.55, 2.0), -15)
    actors.finish()
    return [("V finds a seat", (x - 1.4, y - 0.3, 2.6), 7.6, 4, 9), ("Inside Circle Coffee", (0, 1.5, 3.2), 21, 6, 17)]


def build_puzzle_town(scene, s):
    """Twelve neighbourhoods that fill a 10 x 6 board, each in its owner's colour."""
    high, wide = len(PUZZLE), len(PUZZLE[0])
    ground_col, buildings, green, people = (group(scene, n) for n in ("Ground", "Buildings", "Nature", "Characters"))
    chance, folder, shots = random.Random(s.seed), models_folder(s) if s.people else None, []
    cast = Cast(people, folder, s.people_size) if folder else StandIns(people, s) if s.people else None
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
    unit = max(across / w, (along * math.sin(tilt) + 7 * math.cos(tilt)) / h) * (0.91 if s.plan in ISLANDS else 1.06)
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
        if kind == PIECES["park_lamp"][0]:
            lamp_light((x, y, z + 2.9), 90)
        elif kind == PIECES["lamp"][0]:
            lamp_light((x, y, z + 2.5), 90)
        elif kind == PIECES["pendant_light"][0]:
            lamp_light((x, y, z - 0.5), 160)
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
        elif kind in ("Sister CircleCoffeeExterior", "Sister Stage"):
            lamp_light((x, y - 4, z + 2.4), 70)
        elif kind in ("Cinema", "School", "Library", "Market"):
            lamp_light((x, y - 4, z + 2.4), 60)
        elif kind in ("Cafe", "Shop", "Town house", "Apartments", "Bakery"):
            lamp_light((x, y - 2.3, z + 1.5), 24)
    builder = Builder()  # a big clay moon
    builder.ball((105, 105, 105), (0, 0, 0), MOON)
    for x, z, k in ((-16, 14, 24), (18, -6, 17), (-6, -22, 14), (12, 26, 11)):  # craters
        builder.ball((k, 8, k), (x, -math.sqrt(52 ** 2 - x * x - z * z) + 2, z), "#E9D49A")
    moon = builder.finish("Moon", on_floor=False)
    col.objects.link(moon)
    moon.location, moon.visible_shadow = (270, 1500, 150), False
    if s.plan not in ISLANDS:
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
    if s.plan in (*ISLANDS, "EP3"):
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
    plan: bpy.props.EnumProperty(name="Map", items=[("ISLAND", "Pento Island", ""), ("TOGETHER", "Two sisters' island", ""), ("TOWN", "Little town", ""), ("PUZZLE", "Puzzle neighbourhoods", ""),
                                                 ("EP1", "Ep 1: The Missing Bridge", ""), ("EP2", "Ep 2: The Perfect Line", ""),
                                                 ("EP3", "Ep 3: The Lost Balloon", ""), ("EP4", "Ep 4: The Amazing Makeover", ""), ("EP5", "Ep 5: Free Hugs", ""),
                                                 ("CAFE", "Ep 6: Circle Coffee", ""), ("EP7", "Ep 7: One Step at a Time", "")])
    seed: bpy.props.IntProperty(name="Shuffle plants", default=3, min=0)
    people: bpy.props.BoolProperty(name="Characters at home", default=True)
    people_size: bpy.props.FloatProperty(name="Character size", default=0.45, min=0.1, max=1.5,
                                         description="1 is full size, big enough to be a bridge")
    repo: bpy.props.StringProperty(name="Repo folder", subtype="DIR_PATH", **RELATIVE)
    sister: bpy.props.StringProperty(name="Sister's folder", subtype="DIR_PATH", **RELATIVE,
                                     description="The folder with AudienceBench, Balloon, BigTree and the others inside")
    whose: bpy.props.EnumProperty(name="Whose pieces", default="BOTH", items=[
        ("BOTH", "Both of ours", "Take turns"), ("MINE", "Mine", "Only my pieces, plus her places if the map has any"),
        ("HERS", "Hers where she has one", "")])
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


SCENES = {"ISLAND": "Pento Island", "TOGETHER": "Two Sisters Island", "CAFE": "Circle Coffee", "EP1": "The Missing Bridge",
          "EP2": "The Perfect Line", "EP3": "The Lost Balloon", "EP4": "The Amazing Makeover",
          "EP5": "Free Hugs", "EP7": "One Step at a Time", "TOWN": "Pento Town", "PUZZLE": "Pento Puzzle Town"}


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
            self.report({"WARNING"}, "Using simple stand-in characters. For your own, set Repo folder to your pento-lab folder")
        SISTER.start(source.sister, source.whose)
        if not SISTER.models and (source.sister or source.plan == "TOGETHER"):
            self.report({"WARNING"}, "None of her models found: set Sister's folder to the one with AudienceBench, Balloon... inside")
        try:
            return self.build(context, source)
        finally:
            if SISTER.models and SISTER.missing:
                self.report({"WARNING"}, "Not in Sister's folder: " + ", ".join(sorted(SISTER.missing)))
            SISTER.stop()

    def build(self, context, source):
        scene = new_scene(SCENES[source.plan])
        scene["pento_map"] = source.plan
        s = scene.pento_town
        if s != source:
            for item in source.bl_rna.properties.keys():
                if item not in ("rna_type", "name"):
                    setattr(s, item, getattr(source, item))
        plan = {"ISLAND": ISLAND, "TOGETHER": TOGETHER, "CAFE": ["       "] * 6, "EP1": ["       "] * 5, "EP2": ["        "] * 6, "EP3": ["      "] * 5,
                "EP4": ["     "] * 5, "EP5": ["      "] * 8, "EP7": ["      "] * 6, "TOWN": TOWN, "PUZZLE": PUZZLE}[s.plan]
        extra = [("Across the water", (0, 0, 9), 70, 0, 2)] if s.plan in ISLANDS else []
        story = {"CAFE": build_cafe, "EP1": build_bridge, "EP2": build_line, "EP3": build_balloon, "EP4": build_makeover, "EP5": build_free_hugs, "EP7": build_step}.get(s.plan)
        shots = story(scene, s) if story else extra + build_puzzle_town(scene, s) if s.plan == "PUZZLE" else extra + build_town(scene, s, plan)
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
        set_up(scene, s)  # in case the scene was making a movie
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
                wide = max(6, max(v.co.x for v in mesh_of(kind, paint).vertices) * 2 + 1)
                obj = put(scene.collection, kind, paint, (x + (wide - 6) / 2, y, 0))
                colour = paint.roof if kind in USES_ROOF else paint.leaf if kind in USES_LEAF else ""
                obj.name = f"{label} {colour.lower()}".strip()
                obj.asset_mark()
                obj.asset_data.description = f"Pento Town, {kind_group.lower()}"
                for tag in ("pento town", kind_group.lower()):
                    obj.asset_data.tags.new(tag)
                if not bpy.app.background:
                    obj.asset_generate_preview()
                x += wide
        if context.window:
            context.window.scene = scene
        self.report({"INFO"}, f"{len(scene.objects)} assets. Now save this file in your asset library folder")
        return {"FINISHED"}


def lots_for_web():
    """What stands on each numbered lot, using only pieces that are exported. 0, 0 is the middle of the lot."""
    lots = {}
    for number, (name, tile, things) in LOTS.items():
        pieces = []
        for model, scale, x, y, turn in things:
            piece = model if model in PIECES else TWINS.get(model)
            if piece:
                size = scale if model in PIECES else scale * TWIN_SIZE.get(model, 1)
                pieces.append({"id": piece, "x": x, "y": y, "turn": turn, "scale": round(size, 3)})
        lots[number] = {"label": name, "ground": tile, "pieces": pieces}
    return lots


class PENTO_OT_town_export_map(bpy.types.Operator):
    bl_idname = "pento_town.export_map"
    bl_label = "Export this map as one file"
    bl_description = "The whole map in one .glb, without the open sea, clouds, lights and cameras"

    def execute(self, context):
        scene, s = context.scene, context.scene.pento_town
        if not scene.get("pento_map"):
            self.report({"ERROR"}, "Build a map first")
            return {"CANCELLED"}
        if s.folder.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        if context.mode != "OBJECT":
            self.report({"ERROR"}, "Press Tab to leave Edit Mode first")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.folder)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, scene.name.lower().replace(" ", "_") + ".glb")
        chosen, active, now = list(context.selected_objects), context.view_layer.objects.active, scene.frame_current
        first, last = scene.frame_start, scene.frame_end
        leave = {o for c in scene.collection.children if c.name.split(".")[0] in ("Clouds", "After dark", "Intro") for o in c.all_objects}
        wanted = [o for o in scene.objects if o.type in {"MESH", "EMPTY", "ARMATURE", "CURVE", "FONT"}
                  and o not in leave and o.name.split(".")[0] != "Sea"]
        parked = []
        for obj in wanted:  # the drone movie has its own movements: leave them out
            if "intro_home" in obj and obj.animation_data and obj.animation_data.action:
                data = obj.animation_data
                parked.append((obj, data.action, getattr(data, "action_slot", None)))
                data.action = None
                home = list(obj["intro_home"])
                obj.location, obj.rotation_euler = home[:3], home[3:]
        moving = any(o.animation_data and o.animation_data.action for o in wanted)
        if s.plan in ISLANDS:  # one turn of the big wheel, so it loops
            scene.frame_start, scene.frame_end = 1, 721
        for obj in chosen:
            obj.select_set(False)
        for obj in wanted:
            obj.select_set(True)
        plain_colours(True)
        try:
            bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True,
                                      export_animations=moving, export_animation_mode="SCENE", export_anim_scene_split_object=False, export_frame_range=True,
                                      export_frame_step=24 if s.plan in ISLANDS else 2)
        finally:
            plain_colours(False)
            scene.frame_start, scene.frame_end = first, last
            for obj, action, slot in parked:
                obj.animation_data.action = action
                if slot:
                    obj.animation_data.action_slot = slot
            for obj in wanted:
                obj.select_set(False)
            for obj in chosen:
                obj.select_set(True)
            context.view_layer.objects.active = active
            scene.frame_set(now)
        self.report({"INFO"}, f"Saved {path} ({os.path.getsize(path) / 1e6:.0f} MB)")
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
                       "together": TOGETHER, "lots": lots_for_web(),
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
        props("sister")
        if s.sister:
            props("whose")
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
        layout.operator("pento_town.export", text="Export every piece")
        if context.scene.get("pento_map"):
            layout.operator("pento_town.export_map")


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
           PENTO_OT_town_export, PENTO_OT_town_export_map,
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
    for old_mat in [m for m in bpy.data.materials if m.name.startswith(("Town_#", "Cast ", "Sister "))]:
        old_mat.name = f"Old {old_mat.name}"
    if not bpy.context.scene.pento_town.repo:
        bpy.context.scene.pento_town.repo = guess_repo()