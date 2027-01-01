"""Trace the twelve faces from the 3D characters, as flat shapes for the paper box kit.

Only needed again if the characters change. Run it with Blender, without opening a window:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python scripts/trace-box-faces.py

Writes data/box-kit/faces.json (used by make-box-kit.py), scissors.png and glue.png.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "box-kit")
friends = json.load(open(os.path.join(ROOT, "data", "characters.json"), encoding="utf-8"))


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "data", path))
    bpy.context.view_layer.update()
    return list(bpy.data.objects)


def outline(obj, centre):
    """The edge of an object seen from the front, as closed loops around the middle of its square."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.transform(obj.matrix_world)
    bmesh.ops.remove_doubles(mesh, verts=mesh.verts, dist=1e-5)
    mesh.normal_update()
    front = {f: f.normal.y < 0 for f in mesh.faces}
    following = {}
    for edge in mesh.edges:
        sides = [front[f] for f in edge.link_faces]
        if sum(sides) == 1:  # one face looks at us and the other one does not
            a, b = edge.verts
            following.setdefault(a, []).append(b)
            following.setdefault(b, []).append(a)
    loops = []
    while following:
        start = here = next(iter(following))
        loop = []
        while following.get(here):
            loop.append([round(here.co.x - centre[0], 3), round(centre[1] - here.co.z, 3)])
            onward = following[here].pop()
            following[onward].remove(here)
            if not following[here]:
                del following[here]
            here = onward
        following.pop(here, None)
        if here is start and len(loop) > 2:
            loops.append(loop)
    mesh.free()
    return loops


faces = {}
for friend in friends:
    letter, design = friend["shape"], friend["design"]
    cells, (column, row) = design["cells"], design["face"]["cell"]
    rows, columns = max(r for _, r in cells) + 1, max(c for c, _ in cells) + 1
    centre = (column - (columns - 1) / 2, rows - row - 0.5)
    parts = []
    for obj in load(f"models/{letter}.glb"):
        if obj.type != "MESH" or not obj.parent or not obj.parent.name.startswith("body"):
            continue
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        size = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
        middle = [(max(p[i] for p in points) + min(p[i] for p in points)) / 2 for i in range(3)]
        if min(size) > 0.9 or min(size) < 0.006:  # the cubes, and the little letters
            continue
        if middle[1] > -0.4 or abs(middle[0] - centre[0]) > 0.46 or abs(middle[2] - centre[1]) > 0.46:
            continue
        colour = obj.data.materials[0].name.split("_")[1]
        # the front of the part decides what lies on top
        parts.append((min(p.y for p in points), colour, outline(obj, centre)))
    parts.sort(key=lambda part: -part[0])
    faces[letter] = [{"colour": c, "loops": loops} for _, c, loops in parts if loops]
    print(letter, len(faces[letter]), "parts")
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "faces.json"), "w") as file:
    json.dump(faces, file, separators=(",", ":"))

for name in ("scissors", "glue"):
    objects = [o for o in load(f"props-models/{name}.glb") if o.type == "MESH"]
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    low, high = [Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max)]
    scene, aim = bpy.context.scene, Vector((-0.5, -1, 0.45)).normalized()
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", (high - low).length * 1.02
    camera.location = (low + high) / 2 + aim * 30
    camera.rotation_euler = aim.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    for energy, turn in ((3, (45, 0, -35)), (1.2, (65, 0, 45))):
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy, sun.rotation_euler = energy, [math.radians(a) for a in turn]
        scene.collection.objects.link(sun)
    world = scene.world = bpy.data.worlds.new("World")
    if world.node_tree is None:
        world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 1.3
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 200
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
