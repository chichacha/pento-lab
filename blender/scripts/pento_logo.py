"""
Pento Lab: the logo in 3D, still or animated (for Blender, written for 5.2 LTS)

1. Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Pento Logo" tab.
2. Choose the shape (one line, two lines or only the P) and the colours.
   Tick "Animated" and it builds itself: the cubes drop in, the smile lands last, the letters pop up.
3. Then any of:
     Add the logo      puts it in the scene you are in, at the 3D cursor
     Build a stage     makes a new scene just for it, with camera, light and backdrop
     Render            saves the stage as numbered PNGs. Tick "See-through background" to lay
                       the logo over a film in a video editor
     Export all        saves every shape and colour as .glb, still and animated

Move, turn or resize the empty called "Pento Logo" and everything comes along. It stands on
the floor and looks towards the front view (numpad 1). 1 Blender unit = 1 cube, like the props.

The outlines are the same as brand/logo-horizontal and brand/logo. If the flat logo is ever
redrawn, replace LETTERS with the new letters. Nothing else is needed: no fonts, no other files.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

# ------------------------------------------------------------------ EDIT ME
INK, WHITE, SMILE = "#22356F", "#FFFFFF", "#6BB091"
COLOURS = {  # name: (label, cubes and letters, backdrop of the stage)
    "navy": ("Navy, for light backgrounds", INK, "#FDE9D2"),
    "white-for-dark": ("White, for dark backgrounds", WHITE, INK),
}
DEPTH = 0.94   # cubes, front to back
LETTER_DEPTH = 0.5
BEVEL = 0.07   # how soft the edges are
ROUGHNESS = 0.55

# The animation, in seconds
CUBES_START, CUBES_APART = 0.1, 0.2   # one cube after another, the smile last
LETTERS_START, LETTERS_APART = 1.5, 0.08
HOP = 2.75     # the smile jumps for joy, then blinks
LENGTH = 4.5   # it stands still from about 3.7 seconds on
DROP = 4.5     # how high the cubes fall from

# The letters, as SVG paths in the units of brand/logo-horizontal
LETTERS = {
    "P": (
        "M992 874Q955 874 939.5 863Q924 852 920 834Q916 816 916 797V251Q916 232 920 214.5Q924 197 940 186Q956 175 "
        "993 175H1198Q1240 175 1282.5 190Q1325 205 1361.5 236.5Q1398 268 1420.5 314Q1443 360 1443 422Q1443 483 "
        "1420.5 529Q1398 575 1361.5 605.5Q1325 636 1282 651.5Q1239 667 1197 667H1069V798Q1069 817 1065 834.5Q1061 "
        "852 1045 863Q1029 874 992 874Z M1069 515H1198Q1220 515 1241.5 505.5Q1263 496 1277.5 475Q1292 454 1292 "
        "421Q1292 393 1280 372Q1268 351 1246.5 339Q1225 327 1197 327H1069Z"),
    "e": (
        "M1709.8 883Q1639.8 883 1589.3 860Q1538.8 837 1506.8 799.5Q1474.8 762 1459.3 716Q1443.8 670 1443.8 "
        "624Q1443.8 549 1477.8 491Q1511.8 433 1571.8 399.5Q1631.8 366 1709.8 366Q1767.8 366 1810.3 384.5Q1852.8 "
        "403 1880.3 432.5Q1907.8 462 1921.3 496Q1934.8 530 1934.8 561Q1934.8 616 1908.3 642.5Q1881.8 669 1840.8 "
        "669H1602.8Q1604.8 695 1621.3 713Q1637.8 731 1662.8 741Q1687.8 751 1715.8 751Q1739.8 751 1757.8 "
        "748.5Q1775.8 746 1788.8 741.5Q1801.8 737 1812.8 732.5Q1823.8 728 1832.3 725Q1840.8 722 1848.8 721Q1863.8 "
        "720 1876.3 729.5Q1888.8 739 1898.8 758Q1905.8 769 1908.3 779Q1910.8 789 1910.8 799Q1910.8 823 1886.3 "
        "842Q1861.8 861 1817.3 872Q1772.8 883 1709.8 883Z M1602.8 587H1760.8Q1776.8 587 1784.3 581.5Q1791.8 576 "
        "1791.8 560Q1791.8 542 1780.8 528.5Q1769.8 515 1751.3 507.5Q1732.8 500 1708.8 500Q1677.8 500 1653.8 "
        "512Q1629.8 524 1616.3 544Q1602.8 564 1602.8 587Z"),
    "n": (
        "M2059.6 873Q2022.6 873 2007.1 862.5Q1991.6 852 1988.1 834.5Q1984.6 817 1984.6 798V446Q1984.6 427 1988.6 "
        "410.5Q1992.6 394 2008.1 384Q2023.6 374 2060.6 374Q2092.6 374 2107.6 382.5Q2122.6 391 2127.1 403Q2131.6 "
        "415 2131.6 425.5Q2131.6 436 2133.6 440L2127.6 459Q2129.6 444 2143.1 428.5Q2156.6 413 2177.1 400.5Q2197.6 "
        "388 2221.1 381Q2244.6 374 2267.6 374Q2315.6 374 2353.1 391.5Q2390.6 409 2416.6 442Q2442.6 475 2456.1 "
        "519.5Q2469.6 564 2469.6 617V799Q2469.6 818 2466.1 835.5Q2462.6 853 2447.1 863Q2431.6 873 2394.6 "
        "873Q2356.6 873 2341.1 862.5Q2325.6 852 2321.6 834.5Q2317.6 817 2317.6 798V617Q2317.6 587 2307.6 "
        "566Q2297.6 545 2277.6 533.5Q2257.6 522 2228.6 522Q2199.6 522 2178.6 534Q2157.6 546 2146.1 567Q2134.6 588 "
        "2134.6 617V799Q2134.6 818 2131.1 835.5Q2127.6 853 2112.1 863Q2096.6 873 2059.6 873Z"),
    "t": (
        "M2773.5 874Q2722.5 874 2686 863Q2649.5 852 2625.5 829Q2601.5 806 2590 770.5Q2578.5 735 2578.5 "
        "686V280Q2578.5 260 2582 244Q2585.5 228 2601.5 217.5Q2617.5 207 2653.5 207Q2689.5 207 2705.5 218Q2721.5 "
        "229 2725 246Q2728.5 263 2728.5 283V680Q2728.5 696 2731 706.5Q2733.5 717 2738.5 722Q2743.5 727 2752.5 "
        "729Q2761.5 731 2774.5 731Q2796.5 731 2813.5 735Q2830.5 739 2840 753Q2849.5 767 2849.5 800Q2849.5 836 "
        "2838.5 852Q2827.5 868 2810 871Q2792.5 874 2773.5 874Z M2547.5 382H2657.5L2795.5 378Q2814.5 378 2831.5 "
        "381.5Q2848.5 385 2859.5 401Q2870.5 417 2870.5 454Q2870.5 488 2860 504Q2849.5 520 2832.5 524.5Q2815.5 529 "
        "2795.5 529L2664.5 526H2543.5Q2514.5 525 2503 508.5Q2491.5 492 2491.5 453Q2491.5 417 2505.5 399.5Q2519.5 "
        "382 2547.5 382Z"),
    "o": (
        "M3138 882Q3091 882 3044.5 863.5Q2998 845 2960 811Q2922 777 2900 729.5Q2878 682 2878 624Q2878 570 2898 "
        "523.5Q2918 477 2954 441Q2990 405 3036.5 384.5Q3083 364 3136 364Q3208 364 3266.5 398.5Q3325 433 3360 "
        "492Q3395 551 3395 623Q3395 684 3372.5 731.5Q3350 779 3312.5 813Q3275 847 3229.5 864.5Q3184 882 3138 882Z "
        "M3136 731Q3160 731 3185 719Q3210 707 3227 683Q3244 659 3244 622Q3244 590 3230 566Q3216 542 3191.5 "
        "528.5Q3167 515 3135 515Q3105 515 3081.5 529Q3058 543 3043.5 567.5Q3029 592 3029 623Q3029 659 3045.5 "
        "683.5Q3062 708 3087 719.5Q3112 731 3136 731Z"),
    "L": (
        "M3686 874Q3650 874 3634 863.5Q3618 853 3614 835Q3610 817 3610 798V251Q3610 231 3613.5 214Q3617 197 3633 "
        "186Q3649 175 3686 175Q3724 175 3739.5 186Q3755 197 3758.5 214Q3762 231 3762 251V742H4036Q4053 742 4068 "
        "745Q4083 748 4092.5 762Q4102 776 4102 808Q4102 839 4092 853.5Q4082 868 4067.5 871Q4053 874 4036 874Z"),
    "a": (
        "M4520.9 873Q4483.9 873 4466.4 860Q4448.9 847 4448.9 828L4458.9 811Q4452.9 821 4435.9 835.5Q4418.9 850 "
        "4391.9 861.5Q4364.9 873 4324.9 873Q4278.9 873 4237.4 853Q4195.9 833 4163.9 797.5Q4131.9 762 4113.4 "
        "717Q4094.9 672 4094.9 622Q4094.9 573 4113.4 528.5Q4131.9 484 4164.4 449.5Q4196.9 415 4237.9 395Q4278.9 "
        "375 4324.9 375Q4361.9 375 4387.9 385.5Q4413.9 396 4431.4 410Q4448.9 424 4457.9 437L4449.9 423Q4448.9 399 "
        "4466.4 386.5Q4483.9 374 4521.9 374Q4557.9 374 4573.4 385Q4588.9 396 4592.4 414Q4595.9 432 4595.9 "
        "452V797Q4595.9 816 4592.4 834Q4588.9 852 4573.4 862.5Q4557.9 873 4520.9 873Z M4346.9 724Q4372.9 724 "
        "4394.4 710.5Q4415.9 697 4428.4 674Q4440.9 651 4440.9 623Q4440.9 594 4427.9 571.5Q4414.9 549 4392.9 "
        "535.5Q4370.9 522 4344.9 522Q4315.9 522 4293.4 536Q4270.9 550 4257.4 573Q4243.9 596 4243.9 625Q4243.9 652 "
        "4257.4 674.5Q4270.9 697 4294.4 710.5Q4317.9 724 4346.9 724Z"),
    "b": (
        "M4925.9 873Q4876.9 873 4839.4 852.5Q4801.9 832 4777.4 797Q4752.9 762 4740.4 717Q4727.9 672 4728.9 "
        "621Q4728.9 572 4741.9 527Q4754.9 482 4779.4 448Q4803.9 414 4840.4 394.5Q4876.9 375 4925.9 375Q4969.9 375 "
        "5011.4 395Q5052.9 415 5084.9 449.5Q5116.9 484 5135.4 528.5Q5153.9 573 5153.9 622Q5153.9 673 5135.4 "
        "718.5Q5116.9 764 5084.9 799Q5052.9 834 5011.9 853.5Q4970.9 873 4925.9 873Z M4904.9 725Q4932.9 725 4954.9 "
        "711.5Q4976.9 698 4990.4 675Q5003.9 652 5003.9 624Q5003.9 595 4990.9 572.5Q4977.9 550 4955.9 537Q4933.9 "
        "524 4905.9 524Q4878.9 524 4856.4 537Q4833.9 550 4821.4 572.5Q4808.9 595 4808.9 624Q4808.9 652 4821.9 "
        "675Q4834.9 698 4856.9 711.5Q4878.9 725 4904.9 725Z M4730.9 874Q4694.9 874 4678.9 863Q4662.9 852 4659.4 "
        "834.5Q4655.9 817 4655.9 798V223Q4655.9 202 4659.9 185Q4663.9 168 4679.4 157.5Q4694.9 147 4731.9 "
        "147Q4767.9 147 4782.9 158Q4797.9 169 4800.9 186.5Q4803.9 204 4802.9 223V829Q4797.9 852 4781.9 863Q4765.9 "
        "874 4730.9 874Z"),
}
SHAPES = {  # name: (label, units per cube, how far each word moves from where it is above)
    "horizontal": ("One line", 64 * 5.5319, {"Pento": (0, 0), "Lab": (0, 0)}),
    "stacked": ("Two lines", 64 * 8.5638, {"Pento": (396, -175), "Lab": (-2298.1, 745)}),
    "mark": ("Only the P", 64, {}),
}
CUBES = [(0, 2), (0, 1), (1, 1), (0, 0)]  # (column, row) in falling order, row 0 is the top
FACE = (1, 0)
FLOOR = 188 / 64  # the bottom of the P, in cubes from the top


# ------------------------------------------------------------------ MATERIALS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def material(hex_colour, rough=ROUGHNESS):
    name = f"Logo_{hex_colour}"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color = rgba(hex_colour)
    bsdf.inputs["Roughness"].default_value = rough
    return mat


# ------------------------------------------------------------------ OUTLINES
def read_path(path, steps=6):
    """The closed outlines of an SVG path made of M, H, V, L, Q and Z, as lists of points."""
    for letter in "MHVLQZ":
        path = path.replace(letter, f" {letter} ")
    words, i, command, here, loops = path.split(), 0, "", (0, 0), []

    def number():
        nonlocal i
        i += 1
        return float(words[i - 1])

    while i < len(words):
        if words[i].isalpha():
            command = words[i]
            i += 1
            if command == "Z":
                continue
        if command == "M":
            here = (number(), number())
            loops.append([here])
            command = "L"
        elif command == "Q":
            a, b, c = here, (number(), number()), (number(), number())
            for k in range(1, steps + 1):
                t = k / steps
                loops[-1].append(tuple((1 - t) ** 2 * a[n] + 2 * t * (1 - t) * b[n] + t * t * c[n] for n in (0, 1)))
            here = c
        else:
            x = number() if command in "HL" else here[0]
            y = number() if command in "VL" else here[1]
            here = (x, y)
            loops[-1].append(here)
    tidy = []
    for loop in loops:
        points = [p for p, q in zip(loop, loop[-1:] + loop[:-1]) if math.dist(p, q) > 0.01]
        tidy.append(points)
    return tidy


def winding(point, loop):
    """How many times an outline goes round a point. 0 is outside."""
    x, y, turns = *point, 0
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
        if (y0 <= y) != (y1 <= y) and (x0 + (y - y0) / (y1 - y0) * (x1 - x0)) > x:
            turns += 1 if y1 > y0 else -1
    return turns


def blunt(loop, size=8):
    """Cut the tip off narrow notches, such as where the stem of the n meets its arch.
    Soft edges would turn into long spikes there."""
    done = False
    while not done:
        done = True
        for i, b in enumerate(loop):
            a, c = loop[i - 1], loop[(i + 1) % len(loop)]
            turn = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
            if (math.degrees(turn) + 180) % 360 - 180 < -100:
                ends = []
                for other in (a, c):
                    far = math.dist(other, b)
                    if far > size * 1.5:
                        ends.append(tuple(b[n] + (other[n] - b[n]) * size / far for n in (0, 1)))
                if len(ends) == 2 and math.dist(*ends) < size:  # still narrow: keep filling it up
                    ends = [tuple((ends[0][n] + ends[1][n]) / 2 for n in (0, 1))]
                loop = loop[:i] + ends + loop[i + 1:]
                done = False
                break
    return loop


def fill(loops):
    """Flat triangles inside some outlines, leaving their holes open: points and faces."""
    points, edges = [], []
    for loop in loops:
        first = len(points)
        points += [Vector(p) for p in loop]
        edges += [(first + k, first + (k + 1) % len(loop)) for k in range(len(loop))]
    spots, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-4)
    inside = [face for face in faces
              if sum(winding(sum((spots[v] for v in face), Vector((0, 0))) / len(face), loop) for loop in loops)]
    return [tuple(v) for v in spots], [list(face) for face in inside]


def merge(loops):
    """Some letters are drawn as overlapping strokes. Give back one clean outline, with its holes."""
    spots, faces = fill(loops)
    follow = {edge: True for face in faces for edge in zip(face, face[1:] + face[:1])}
    border = {a: b for a, b in follow if (b, a) not in follow}
    result = []
    while border:
        start, here = border.popitem()
        loop = [start]
        while here != start:
            loop.append(here)
            here = border.pop(here)
        loop, kept = blunt([spots[v] for v in loop]), []
        for point in loop:  # fewer points where they crowd together
            if not kept or math.dist(point, kept[-1]) > 5:
                kept.append(point)
        result.append(kept)
    return result


def rounded(size, r, steps=8):
    """A square with round corners, standing on 0 and centred left to right."""
    corners = [(size / 2 - r, size - r, 0), (r - size / 2, size - r, 90), (r - size / 2, r, 180), (size / 2 - r, r, 270)]
    return [(x + r * math.cos(math.radians(a + 90 * k / steps)), z + r * math.sin(math.radians(a + 90 * k / steps)))
            for x, z, a in corners for k in range(steps + 1)]


# ------------------------------------------------------------------ SOLIDS
def shrink(loop, amounts):
    """The outline moved inwards by each amount. Every ring has as many points as the first:
    where a tight corner runs out of room, its points gather in one spot instead of crossing."""
    points, home = [Vector(p) for p in loop], list(range(len(loop)))  # home: where each first point went
    rings, done = [list(loop)], 0.0
    for amount in amounts:
        steps = max(1, math.ceil((amount - done) / 0.002))
        for _ in range(steps):
            n, step = len(points), (amount - done) / steps
            ways = [(points[(k + 1) % n] - points[k]).normalized() for k in range(n)]
            moved = []
            for k in range(n):
                before, after = ways[k - 1].orthogonal(), ways[k].orthogonal()  # both point inwards
                middle = (before + after).normalized()
                moved.append(points[k] + middle * step / max(0.3, middle.dot(after)))
            group, groups = [0] * n, 0
            for k in range(1, n):
                groups += (moved[k] - moved[k - 1]).dot(ways[k - 1]) > 1e-5
                group[k] = groups
            if groups and (moved[0] - moved[-1]).dot(ways[-1]) <= 1e-5:
                group = [0 if g == groups else g for g in group]
                groups -= 1
            points = []
            for g in range(groups + 1):
                team = [moved[k] for k in range(n) if group[k] == g]
                points.append(sum(team, Vector((0, 0))) / len(team))
            home = [group[h] for h in home]
        done = amount
        rings.append([tuple(points[h]) for h in home])
    return rings


def solid(name, loops, depth, mat, bevel=BEVEL, steps=5):
    """Outlines pushed into 3D with soft edges. Left to right is x, up is z, the front is -y.
    Outlines go anticlockwise and holes clockwise, so the inside is always on the left."""
    turns = [math.pi / 2 * k / steps for k in range(1, steps + 1)]
    levels = [depth / 2 - bevel] + [depth / 2 - bevel * (1 - math.sin(a)) for a in turns]
    points, faces, last = [], [], []
    for loop in loops:
        rings, n = shrink(loop, [bevel * (1 - math.cos(a)) for a in turns]), len(loop)
        last.append([p for p, q in zip(rings[-1], rings[-1][-1:] + rings[-1][:-1]) if math.dist(p, q) > 1e-5])
        layers = [(ring, level) for ring, level in zip(rings[::-1], levels[::-1])]
        layers += [(ring, -level) for ring, level in zip(rings, levels)]
        for number, (ring, level) in enumerate(layers):
            start = len(points)
            points += [(x, -level, z) for x, z in ring]
            if number:
                faces += [(start - n + k, start + k, start + (k + 1) % n, start - n + (k + 1) % n) for k in range(n)]
    spots, flat = fill(last)
    for side in (1, -1):
        start = len(points)
        points += [(x, -side * depth / 2, z) for x, z in spots]
        faces += [[start + v for v in face[::side]] for face in flat]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    return finish(mesh, name, mat)


def finish(mesh, name, mat):
    """Join its seams and keep the flat faces looking flat."""
    mesh.name = name
    b = bmesh.new()
    b.from_mesh(mesh)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for face in b.faces:
        face.smooth = True
    b.to_mesh(mesh)
    b.free()
    mesh.materials.clear()
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.material_index = 0
    mesh.set_sharp_from_angle(angle=math.radians(50))
    normals = [n.vector.copy() for n in mesh.corner_normals]
    level = {}
    for face in mesh.polygons:
        if abs(face.normal.y) > 0.999:
            for v in face.vertices:
                level[v] = Vector((0, math.copysign(1, face.normal.y), 0))
    for loop in mesh.loops:
        normals[loop.index] = level.get(loop.vertex_index, normals[loop.index])
    mesh.normals_split_custom_set(normals)
    return mesh


def dot(name, radius, thick, mat):
    """An eye: a flat button, a little domed."""
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=12, radius=1)
    for v in b.verts:
        v.co = (v.co.x * radius, v.co.y * thick, v.co.z * radius)
    mesh = bpy.data.meshes.new(name)
    b.to_mesh(mesh)
    b.free()
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.materials.append(mat)
    return mesh


def smile(name, mat):
    """The mouth: the curve of the flat logo, as a soft tube."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 2.25 / 64, 3
    line = curve.splines.new("POLY")
    line.points.add(14)
    for k, point in enumerate(line.points):
        t = k / 14
        point.co = ((20 * t - 10) / 64, 0, -(20 * t * (1 - t)) / 64, 1)
    shape = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(shape)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(shape.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(shape)
    bpy.data.curves.remove(curve)
    b = bmesh.new()
    b.from_mesh(mesh)
    for side in (-1, 1):  # round ends
        made = bmesh.ops.create_uvsphere(b, u_segments=12, v_segments=8, radius=2.25 / 64)
        bmesh.ops.translate(b, verts=made["verts"], vec=(side * 10 / 64, 0, 0))
    for v in b.verts:
        v.co.y *= 0.8
    for face in b.faces:
        face.smooth = True
        face.material_index = 0
    b.to_mesh(mesh)
    b.free()
    mesh.name = name
    mesh.materials.clear()
    mesh.materials.append(mat)
    return mesh


# ------------------------------------------------------------------ THE LOGO
def build(scene, shape, colour):
    """Adds the logo to a scene. Gives back the empty that carries it, and its parts."""
    _, unit, words = SHAPES[shape]
    main, ink, green = material(COLOURS[colour][1]), material(INK), material(SMILE)
    top = bpy.data.objects.new("Pento Logo", None)
    top.empty_display_size = 0.5
    scene.collection.objects.link(top)
    parts = {"cubes": [], "letters": [], "eyes": []}

    def add(name, mesh, place, parent=top):
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.parent, obj.location = parent, place
        return obj

    # measure first, so the empty is under the middle of the whole logo
    letters = []
    for word, (dx, dy) in words.items():
        for letter in word:
            loops = [[((x + dx) / unit, FLOOR - (y + dy) / unit) for x, y in loop[::-1]] for loop in merge(read_path(LETTERS[letter]))]
            xs, zs = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
            letters.append((letter, loops, min(xs), max(xs), min(zs)))
    middle = max([124 / 64] + [item[3] for item in letters]) / 2

    cube = solid("Cube", [rounded(60 / 64, 14 / 64)], DEPTH, main)
    for column, row in CUBES + [FACE]:
        name = "Smile" if (column, row) == FACE else f"Cube {len(parts['cubes']) + 1}"
        parts["cubes"].append(add(name, cube, (column + 30 / 64 - middle, 0, FLOOR - row - 60 / 64)))
    face, front = parts["cubes"][-1], -DEPTH / 2
    add("Smile panel", solid("Smile panel", [rounded(47 / 64, 7.5 / 64)], 0.1, green, 0.025), (0, front + 0.02, 6.5 / 64), face)
    for side in (-1, 1):
        parts["eyes"].append(add("Eye", dot("Eye", 4.5 / 64, 0.03, ink), (side * 10 / 64, front - 0.03, 34 / 64), face))
    add("Mouth", smile("Mouth", ink), (0, front - 0.03, 23 / 64), face)

    for letter, loops, left, right, low in letters:
        x = (left + right) / 2
        mesh = solid(f"Letter {letter}", [[(px - x, pz - low) for px, pz in loop] for loop in loops], LETTER_DEPTH, main)
        parts["letters"].append(add(f"Letter {letter}", mesh, (x - middle, 0, low)))
    return top, parts


# ------------------------------------------------------------------ ANIMATION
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


def move(scene, obj, channel, *keys):
    """Keys are (seconds, value, way of getting to the next one). IN speeds up, OUT slows down."""
    for seconds, value, *_ in keys:
        setattr(obj, channel, value)
        obj.keyframe_insert(channel, frame=frame_at(scene, seconds))
    ways = {frame_at(scene, k[0]): k[2] if len(k) > 2 else "SMOOTH" for k in keys}
    for curve in curves_of(obj):
        if curve.data_path == channel:
            for point in curve.keyframe_points:
                way = ways.get(round(point.co.x), "SMOOTH")
                point.interpolation = "SINE" if way == "SMOOTH" else "QUAD"
                point.easing = {"SMOOTH": "EASE_IN_OUT", "IN": "EASE_IN", "OUT": "EASE_OUT"}[way]


def animate(scene, parts):
    """The logo builds itself and ends exactly as the still one."""
    full, gone = (1, 1, 1), (0.001, 0.001, 0.001)
    for i, cube in enumerate(parts["cubes"]):
        last = cube is parts["cubes"][-1]
        home, t = cube.location.copy(), CUBES_START + i * CUBES_APART + (0.15 if last else 0)
        up = lambda height: home + Vector((0, 0, height))
        land = t + 0.42
        keys = [(t, up(DROP), "IN"), (land, home, "OUT"), (land + 0.14, up(0.22), "IN"), (land + 0.28, home)]
        size = [(0, gone), (t, gone), (t + 0.1, full), (land, (0.94, 0.94, 1.1)), (land + 0.05, (1.1, 1.1, 0.84)),
                (land + 0.16, (0.98, 0.98, 1.04)), (land + 0.3, full)]
        if last:  # a jump for joy
            size += [(HOP - 0.2, full), (HOP, (1.1, 1.1, 0.82)), (HOP + 0.1, (0.94, 0.94, 1.1)), (HOP + 0.28, full),
                     (HOP + 0.5, (0.96, 0.96, 1.06)), (HOP + 0.56, (1.08, 1.08, 0.88)), (HOP + 0.72, full)]
            keys += [(HOP + 0.04, home, "OUT"), (HOP + 0.28, up(0.75), "IN"), (HOP + 0.52, home)]
            move(scene, cube, "rotation_euler", (HOP + 0.04, (0, 0, 0)), (HOP + 0.28, (0, 0.22, 0)), (HOP + 0.52, (0, 0, 0)))
        move(scene, cube, "location", *keys)
        move(scene, cube, "scale", *size)
    for i, letter in enumerate(parts["letters"]):
        t = LETTERS_START + i * LETTERS_APART
        move(scene, letter, "scale", (0, gone), (t, gone, "OUT"), (t + 0.2, (0.92, 1, 1.2)), (t + 0.34, (1.05, 1, 0.92)), (t + 0.48, full))
        lean = 0.2 * (-1) ** i
        move(scene, letter, "rotation_euler", (t, (0, lean, 0)), (t + 0.2, (0, -lean * 0.4, 0)), (t + 0.45, (0, 0, 0)))
    for eye in parts["eyes"]:
        shut, keys = (1.1, 1, 0.1), []
        for t in (1.75, HOP + 0.85, HOP + 1.03):
            keys += [(t, full), (t + 0.06, shut), (t + 0.13, full)]
        move(scene, eye, "scale", *keys)
    scene.frame_start, scene.frame_end = 1, frame_at(scene, LENGTH)
    for group in parts.values():  # everything visible and in place on the last frame
        for obj in group:
            for curve in curves_of(obj):
                curve.extrapolation = "CONSTANT"


def clear(objects):
    """Remove objects with their meshes, curves of motion and lights."""
    for obj in list(objects):
        data, action = obj.data, obj.animation_data and obj.animation_data.action
        bpy.data.objects.remove(obj)
        if action and not action.users:
            bpy.data.actions.remove(action)
        if data and not data.users:
            getattr(bpy.data, {"MESH": "meshes", "CAMERA": "cameras", "LIGHT": "lights"}[data.id_type]).remove(data)


# ------------------------------------------------------------------ STAGE
SIZES = {"WIDE": (1920, 1080), "UHD": (3840, 2160), "TALL": (1080, 1920), "SQUARE": (1080, 1080)}


def build_stage(source):
    """A scene of its own, with the whole logo in the picture."""
    wish = {k: getattr(source, k) for k in ("shape", "colour", "animated", "size", "clear", "frames")}
    scene = bpy.data.scenes.get("Logo") or bpy.data.scenes.new("Logo")
    clear(scene.collection.all_objects)
    s, r = scene.pento_logo, scene.render
    for key, value in wish.items():
        setattr(s, key, value)
    r.fps, r.fps_base, r.resolution_percentage = 30, 1, 100
    r.resolution_x, r.resolution_y = size = SIZES[s.size]
    top, parts = build(scene, s.shape, s.colour)
    layer = scene.view_layers[0]
    layer.update()
    points = [o.matrix_world @ Vector(c) for o in top.children for c in o.bound_box]
    if s.animated:
        animate(scene, parts)
    else:
        scene.frame_start = scene.frame_end = 1
    wide, high = (max(p[n] for p in points) - min(p[n] for p in points) for n in (0, 2))

    def add(label, data, place, turn=(0, 0, 0)):
        obj = bpy.data.objects.new(label, data)
        scene.collection.objects.link(obj)
        obj.location, obj.rotation_euler = place, turn
        return obj

    # a long lens, a little from above and from the left, so the sides of the cubes show
    cam = bpy.data.cameras.new("Camera")
    cam.lens, cam.clip_end = 85, 600
    look, aim = Vector((-0.16, -1, 0.15)).normalized(), Vector((0, 0, high / 2 + 0.1))
    view = 36 / 85 / max(size)  # how much one pixel sees, one unit away
    away = max(wide / (size[0] * 0.74 * view), high / (size[1] * 0.5 * view))
    scene.camera = add("Camera", cam, aim + look * away, (-look).to_track_quat("-Z", "Y").to_euler())
    for label, energy, turn in (("Sun", 2.1, (48, 0, -32)), ("Fill", 0.4, (70, 0, 45))):
        light = bpy.data.lights.new(label, "SUN")
        light.energy, light.angle, light.color = energy, math.radians(25), (1, 0.96, 0.92)
        add(label, light, (-6, -8, 12), [math.radians(a) for a in turn])
    if not s.clear:
        bend = [(8 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(25))]
        outline = [(-200, 0)] + bend + [(14, 200)]
        mesh = bpy.data.meshes.new("Backdrop")
        mesh.from_pydata([(x, y, z) for y, z in outline for x in (-200, 200)], [],
                         [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(outline) - 1)])
        for face in mesh.polygons:
            face.use_smooth = True
        mesh.materials.append(material(COLOURS[s.colour][2], 1))
        add("Backdrop", mesh, (0, 0, 0), (0, 0, math.atan2(look.x, -look.y)))

    world = scene.world = scene.world or bpy.data.worlds.new("Logo_World")
    if world.node_tree is None:
        world.use_nodes = True
    sky = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if sky:
        sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.8, 0.8, 0.82, 1), 0.5
    engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = "Standard"
    r.film_transparent = s.clear
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if s.clear else "RGB"
    r.filepath = os.path.join(s.frames, f"{s.shape}-{s.colour}", "logo_")
    scene.frame_set(scene.frame_end)
    return scene


# ------------------------------------------------------------------ PANEL
RELATIVE = {"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}


class PentoLogoSettings(bpy.types.PropertyGroup):
    shape: bpy.props.EnumProperty(name="Shape", items=[(k, v[0], "") for k, v in SHAPES.items()])
    colour: bpy.props.EnumProperty(name="Colours", items=[(k, v[0], "") for k, v in COLOURS.items()])
    animated: bpy.props.BoolProperty(name="Animated", default=True, description="The logo builds itself")
    size: bpy.props.EnumProperty(name="Picture", items=[("WIDE", "Wide 1920 x 1080", ""), ("UHD", "Wide 4K 3840 x 2160", ""),
                                                        ("TALL", "Tall 1080 x 1920", ""), ("SQUARE", "Square 1080 x 1080", "")])
    clear: bpy.props.BoolProperty(name="See-through background", description="To lay the logo over a film")
    frames: bpy.props.StringProperty(name="Frames folder", subtype="DIR_PATH", default="//logo_frames/", **RELATIVE)
    folder: bpy.props.StringProperty(name="Export folder", subtype="DIR_PATH", default="//logo/", **RELATIVE)


class PENTO_OT_logo_add(bpy.types.Operator):
    bl_idname = "pento_logo.add"
    bl_label = "Add the logo"
    bl_description = "Added at the 3D cursor (Shift + right click moves it)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            self.report({"ERROR"}, "Press Tab to leave Edit Mode first")
            return {"CANCELLED"}
        scene, s = context.scene, context.scene.pento_logo
        home = (scene.frame_start, scene.frame_end)
        top, parts = build(scene, s.shape, s.colour)
        if s.animated:
            animate(scene, parts)
            scene.frame_start, scene.frame_end = home[0], max(home[1], scene.frame_end)
        top.location = scene.cursor.location
        for obj in context.selected_objects:
            obj.select_set(False)
        top.select_set(True)
        context.view_layer.objects.active = top
        return {"FINISHED"}


class PENTO_OT_logo_stage(bpy.types.Operator):
    bl_idname = "pento_logo.stage"
    bl_label = "Build a stage for the logo"
    bl_description = "A new scene with camera, light and backdrop. Building again replaces it"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = build_stage(context.scene.pento_logo)
        if context.window:
            context.window.scene = scene
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.type = "RENDERED"
        self.report({"INFO"}, "Press Space to play" if scene.pento_logo.animated else "Ready to render")
        return {"FINISHED"}


class PENTO_OT_logo_render(bpy.types.Operator):
    bl_idname = "pento_logo.render"
    bl_label = "Render"
    bl_description = "Saves this stage as it is now, without rebuilding. Esc stops it"

    def execute(self, context):
        scene = context.scene
        if scene.name != "Logo" or not scene.camera:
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


class PENTO_OT_logo_export(bpy.types.Operator):
    bl_idname = "pento_logo.export"
    bl_label = "Export all as GLB"
    bl_description = "Every shape in both colours, still and animated"

    def execute(self, context):
        s = context.scene.pento_logo
        if s.folder.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.folder)
        os.makedirs(folder, exist_ok=True)
        scene, saved = context.scene, 0
        chosen, home = list(context.selected_objects), (scene.frame_start, scene.frame_end, scene.frame_current)
        for obj in chosen:
            obj.select_set(False)
        for shape in SHAPES:
            for colour in COLOURS:
                for animated in (False, True):
                    top, parts = build(scene, shape, colour)
                    extra = {}
                    if animated:
                        animate(scene, parts)
                        # one clip called "Scene" holds the whole animation
                        extra = {"export_animation_mode": "SCENE", "export_force_sampling": True,
                                 "export_anim_scene_split_object": False}
                        scene.frame_set(scene.frame_end)  # programs that ignore animation show the finished logo
                    family = [top] + top.children_recursive
                    for obj in family:
                        obj.select_set(True)
                    name = f"pento-lab-3d-{shape}-{colour}{'-animated' if animated else ''}.glb"
                    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, name), export_format="GLB",
                                              use_selection=True, export_animations=animated, **extra)
                    clear(family)
                    saved += 1
        scene.frame_start, scene.frame_end = home[:2]
        scene.frame_set(home[2])
        for obj in chosen:
            obj.select_set(True)
        self.report({"INFO"}, f"Saved {saved} logos to {folder}")
        return {"FINISHED"}


class PENTO_PT_logo(bpy.types.Panel):
    bl_label = "Pento Lab logo"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Logo"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_logo
        for name in ("shape", "colour", "animated"):
            layout.prop(s, name)
        layout.operator("pento_logo.add")
        layout.separator()
        for name in ("size", "clear", "frames"):
            layout.prop(s, name)
        layout.operator("pento_logo.stage")
        layout.operator("pento_logo.render")
        layout.separator()
        layout.prop(s, "folder")
        layout.operator("pento_logo.export")


CLASSES = (PentoLogoSettings, PENTO_OT_logo_add, PENTO_OT_logo_stage, PENTO_OT_logo_render,
           PENTO_OT_logo_export, PENTO_PT_logo)


def register():
    if hasattr(bpy.types.Scene, "pento_logo"):
        del bpy.types.Scene.pento_logo
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_logo = bpy.props.PointerProperty(type=PentoLogoSettings)


if __name__ == "__main__":
    register()
