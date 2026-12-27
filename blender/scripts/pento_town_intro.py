"""
Pento Town: the drone opening for a movie (written for Blender 5.2 LTS)

First build a map with the Pento Town script. "Two sisters' island" is the one this flight was made for.
1. Scripting tab > Open this file > Run Script, then press N in the 3D Viewport > "Pento Intro" tab.
2. Make the opening    adds a flying camera, a moving town and the title. Press the space bar to watch.
3. Quick look          a small, fast movie, to check it
4. Render the movie    the real one. Size and time of day come from the "Pento Town" tab.

If you build the map again, press "Make the opening" again too.
"Put everything back" takes the flight away and parks the cars where they were.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ EDIT ME: THE FLIGHT
# Each line is one moment: (second, near what, camera from there, looking at what, from there)
# "near what" is a place in the town. The numbers are steps east, north and up.
# If a place is not on your map, that moment is skipped. The whole flight stretches to the length you choose.
FLIGHT = [
    (0.0, "canal mouth", (-26, -108, 9), "canal mouth", (0, 30, 8)),      # low over the sea
    (5.5, "canal mouth", (-7, -52, 5), "canal mouth", (0, 30, 6)),
    (9.0, "canal mouth", (0, -14, 5.5), "canal mouth", (0, 34, 3)),       # into the canal
    (12.5, "canal mouth", (0, 13, 7), "missing bridge", (0, 0, 0)),
    (16.0, "missing bridge", (1, -8, 7.5), "clock tower", (4, -4, 2)),     # over the one who is a bridge
    (19.5, "clock tower", (9, -10, 9.5), "clock tower", (0, 2, 5)),       # five o'clock
    (23.0, "clock tower", (11, 0, 10.5), "Circle Coffee", (1, 0, 3.5)),
    (27.0, "stage", (5, -17, 9), "stage", (0, 0, 3.5)),                   # the show
    (31.5, "big wheel", (-22, -15, 14), "big wheel", (-2, 0, 6)),
    (36.0, "big wheel", (16, -24, 19), "big wheel", (-6, -4, 5)),         # around the big wheel
    (41.0, "middle", (74, -62, 62), "middle", (10, 4, 0)),
    (46.0, "middle", (54, -132, 124), "middle", (0, 11, 0)),              # the whole island
    (52.0, "middle", (51, -137, 129), "middle", (0, 12, 0)),
]
TITLE_AT = 45.0  # the second when the title starts to pop up
ROOM = 2.2  # how far the drone stays above roofs and trees

COLOURS = dict(F="#FFADA6", I="#FDCFAB", L="#FEE1A7", N="#D2E3AD", P="#6BB091", T="#76E1D7",
               U="#85D7EF", V="#A9C7E9", W="#CBBBE8", X="#F0B6DF", Y="#FFAFD0", Z="#ECD2C1", E="#FFBE55", O="#FB8268")


# ------------------------------------------------------------------ SMALL HELPERS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def paint(name, hex_colour, glow=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = bsdf.inputs["Emission Color"].default_value = rgba(hex_colour)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Emission Strength"].default_value = 0.7, glow
    return mat


def called(scene, *names):
    """Everything with one of these names, whatever number Blender put behind it."""
    return [o for o in scene.objects if o.name.split(".")[0] in names]


def key(obj, path, frame, value, index=-1):
    if index < 0:
        setattr(obj, path, value)
    else:
        getattr(obj, path)[index] = value
    obj.keyframe_insert(path, index=index, frame=frame)


class straight_keys:
    """Keyframes made inside this change at an even speed ("LINEAR") or softly ("BEZIER")."""

    def __init__(self, kind="LINEAR"):
        self.kind, self.keys = kind, bpy.context.preferences.edit

    def __enter__(self):
        self.old, self.keys.keyframe_new_interpolation_type = self.keys.keyframe_new_interpolation_type, self.kind

    def __exit__(self, *_):
        self.keys.keyframe_new_interpolation_type = self.old


# ------------------------------------------------------------------ FINDING THE PLACES
def places(scene):
    """Where the famous places are on this map. Works for changed maps too."""
    found = {"middle": Vector((0, 0, 0))}
    for name, labels in {"clock tower": ("Clock tower",), "Circle Coffee": ("Sister CircleCoffeeExterior",), "stage": ("Sister Stage",),
                         "big wheel": ("Wheel stand",), "windmill": ("The windmill",), "lighthouse": ("The lighthouse",),
                         "cinema": ("Cinema",), "school": ("School",), "market": ("Market",), "library": ("Library",)}.items():
        things = called(scene, *labels)
        if things:
            found[name] = things[0].location.copy()
    water = [o.location for o in called(scene, "Canal tile", "Bridge")]
    if water:
        found["canal mouth"] = min(water, key=lambda p: p.y).copy()
        roads = {(round(o.location.x), round(o.location.y)) for o in scene.objects if o.name.startswith("Road")}
        for p in water:
            if all((round(p.x + k), round(p.y)) in roads for k in (-5, 5)) and not any(
                    (o.location - p).length < 1 for o in called(scene, "Bridge")):
                found["missing bridge"] = p.copy()
    for name in found:
        found[name].z = 0
    return found


# ------------------------------------------------------------------ THE DRONE
def smooth_path(times, points, t):
    """A soft curve through all the points."""
    i = max(0, min(len(times) - 2, next((k for k in range(len(times) - 1) if t <= times[k + 1]), len(times) - 2)))

    def speed(k):
        if k == len(times) - 1:
            return Vector((0, 0, 0))  # come to rest at the end
        if k == 0:
            return (points[1] - points[0]) / (times[1] - times[0])
        a, b = times[k] - times[k - 1], times[k + 1] - times[k]
        return ((points[k] - points[k - 1]) / a * b + (points[k + 1] - points[k]) / b * a) / (a + b)

    h = times[i + 1] - times[i]
    u = max(0, min(1, (t - times[i]) / h))
    return (points[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + speed(i) * h * (u ** 3 - 2 * u ** 2 + u)
            + points[i + 1] * (3 * u ** 2 - 2 * u ** 3) + speed(i + 1) * h * (u ** 3 - u ** 2))


def fly(scene, col, s, spots, frames, stretch):
    moments = [m for m in FLIGHT if m[1] in spots and m[3] in spots]
    times = [m[0] for m in moments]
    w, h = scene.render.resolution_x, scene.render.resolution_y
    back = 1 if w >= h else 1.2  # a tall picture needs more distance to show the whole island
    eyes = [spots[m[1]] + Vector(m[2]) * (back if m[0] >= 41 else 1) for m in moments]
    aims = [spots[m[3]] + Vector(m[4]) for m in moments]
    path = [smooth_path(times, eyes, f / stretch) for f in range(frames)]
    looks = [smooth_path(times, aims, f / stretch) for f in range(frames)]

    # stay above the roofs: feel for them from above, then rise and sink softly
    graph = scene.view_layers[0].depsgraph
    scene.view_layers[0].update()
    lift = []
    for p in path:
        roof = -5
        for dx, dy in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6)):
            hit, place, *_ = scene.ray_cast(graph, Vector((p.x + dx, p.y + dy, p.z + 60)), Vector((0, 0, -1)), distance=200)
            if hit:
                roof = max(roof, place.z)
        lift.append(max(0, roof + ROOM - p.z))
    span = scene.render.fps
    high = [max(lift[max(0, i - span):i + span + 1]) for i in range(frames)]
    soft = [sum(high[max(0, i - span):i + span + 1]) / len(high[max(0, i - span):i + span + 1]) for i in range(frames)]
    for p, up in zip(path, soft):
        p.z += up

    data = bpy.data.cameras.new("Drone")
    data.lens, data.clip_start, data.clip_end = 32, 0.1, 4000
    drone = bpy.data.objects.new("Drone", data)
    col.objects.link(drone)
    old, leans = None, []
    for i in range(frames):  # lean into the turns, like a real one
        a, b, c = path[max(0, i - 6)], path[i], path[min(frames - 1, i + 6)]
        one, two = (b - a), (c - b)
        bend = (one.x * two.y - one.y * two.x) / max(one.length * two.length, 1e-6)
        leans.append(max(-0.09, min(0.09, bend * 0.55)))
    with straight_keys():
        for i in range(frames):
            near = leans[max(0, i - span // 2):i + span // 2 + 1]
            turn = (looks[i] - path[i]).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(sum(near) / len(near), 3, "Z")
            old = turn.to_euler("XYZ", old) if old else turn.to_euler("XYZ")
            drone.location, drone.rotation_euler = path[i], old
            drone.keyframe_insert("location", frame=i + 1)
            drone.keyframe_insert("rotation_euler", frame=i + 1)
    return drone


# ------------------------------------------------------------------ THE TITLE
def title(scene, col, drone, s, start):
    """Clay letters that pop up one by one, in front of the camera."""
    w, h = scene.render.resolution_x, scene.render.resolution_y
    far = 30.0
    half_w = far * 18 / drone.data.lens * min(1, w / h)
    half_h = far * 18 / drone.data.lens * min(1, h / w)

    def letter(text, size, colour, depth):
        curve = bpy.data.curves.new(f"Title {text}", "FONT")
        curve.body, curve.size, curve.align_x = text, size, "LEFT"
        big = size > 3
        curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.offset = depth, size * (0.035 if big else 0.012), 3, size * 0.012 if big else 0
        curve.materials.append(paint(f"Intro {colour}", colour, 0.25))
        obj = bpy.data.objects.new(f"Title {text}", curve)
        col.objects.link(obj)
        obj.parent, obj.visible_shadow = drone, False
        return obj

    made, frame = [], start
    for words, size, y, one_colour in ((s.title.upper(), 5.2, half_h * 0.60, None), (s.subtitle, 1.5, half_h * 0.45, "#FFF6E0")):
        row, x, unit = [], 0.0, 0.0
        for ch in (words if not one_colour else [words]):
            if ch == " " or not ch:
                x += size * 0.38
                continue
            obj = letter(ch, size, one_colour or COLOURS.get(ch, "#FFBE55"), size * 0.07)
            bpy.context.view_layer.update()
            scene.view_layers[0].update()
            wide = obj.dimensions.x
            row.append((obj, x + wide / 2, wide))
            x += wide + size * 0.10
        if not row:
            continue
        total = x - size * 0.10
        unit = min(1, half_w * 1.75 / total)
        for obj, middle, wide in row:
            obj.data.align_x = "CENTER"
            obj.location = ((middle - total / 2) * unit, y, -far)
            for step, k in ((-1, 0.001), (0, 0.001), (7, 1.18), (11, 0.95), (14, 1.0)):
                key(obj, "scale", frame + step, (unit * k,) * 3)
            made.append(obj)
            frame += 4
        frame += 8
    return made


# ------------------------------------------------------------------ THE TOWN WAKES UP
def remember(obj):
    if "intro_home" not in obj:
        obj["intro_home"] = [*obj.location, *obj.rotation_euler]


def move_cars(scene, frames):
    """Every car drives along its own stretch of road, so nobody bumps into anybody."""
    roads = {(round(o.location.x * 2), round(o.location.y * 2)) for o in scene.objects if o.name.split(",")[0] == "Road" or o.name.split(".")[0] == "Bridge"}
    if not roads:
        return
    taken, cars = set(), called(scene, "Car")

    def tile(p):
        return min(roads, key=lambda r: (r[0] / 2 - p.x) ** 2 + (r[1] / 2 - p.y) ** 2)

    for car in cars + called(scene, "Bus"):
        taken.add(tile(car.location))
    with straight_keys():
        for car in cars:
            angle = car.rotation_euler.z
            way = Vector((math.sin(angle), -math.cos(angle)))
            step, here, reach = (round(way.x) * 10, round(way.y) * 10), tile(car.location), [0, 0]
            for side, sign in enumerate((1, -1)):
                now = here
                for _ in range(4):
                    now = (now[0] + step[0] * sign, now[1] + step[1] * sign)
                    if now not in roads or now in taken:
                        break
                    taken.add(now)
                    reach[side] += 5
            if sum(reach):
                remember(car)
                home = car.location.copy()
                for frame, far in ((1, -reach[1]), (frames, reach[0])):
                    key(car, "location", frame, home + Vector((way.x * far, way.y * far, 0)))


def move_little_things(scene, frames, fps):
    chance = random.Random(12)
    with straight_keys("BEZIER"):
        for obj in called(scene, "Boat", "Duck"):  # bob on the water
            remember(obj)
            z, x, wait = obj.location.z, obj.rotation_euler.x, chance.randrange(fps)
            for i, frame in enumerate(range(1 - wait, frames + fps, int(fps * 1.2))):
                up = 1 if i % 2 else -1
                key(obj, "location", frame, z + 0.05 * up, 2)
                key(obj, "rotation_euler", frame, x + 0.04 * up, 0)
        people = next((c for c in scene.collection.children if c.name.split(".")[0] == "Characters"), None)
        for obj in people.objects if people else ():  # small hops of joy
            standing = obj.rotation_mode == "XYZ" and abs(obj.rotation_euler.x) + abs(obj.rotation_euler.y) < 0.01
            if obj.parent or not standing or obj.name.split(".")[0] not in COLOURS or 0.5 < obj.location.z < 1:
                continue
            remember(obj)
            z, frame = obj.location.z, chance.randrange(5, fps * 3)
            while frame < frames:
                for step, up in ((0, 0), (5, 0.42), (10, 0), (14, 0.25), (18, 0)):
                    key(obj, "location", frame + step, z + up, 2)
                frame += chance.randrange(fps * 2, fps * 5)
    with straight_keys():
        for obj in called(scene, "Cloud"):
            remember(obj)
            key(obj, "location", 1, obj.location.x, 0)
            key(obj, "location", frames, obj.location.x + 14, 0)


def balloons(scene, col, spots, start, fps):
    """Twelve balloons rise from the square, one for each character."""
    if "clock tower" not in spots:
        return
    import bmesh
    chance = random.Random(5)
    for i, letter in enumerate("FILNPTUVWXYZ"):
        part = bmesh.new()
        bmesh.ops.create_uvsphere(part, u_segments=24, v_segments=16, radius=0.62)
        for v in part.verts:
            v.co.z *= 1.2
        knot = bmesh.ops.create_cone(part, cap_ends=True, segments=12, radius1=0.12, radius2=0.02, depth=0.16)["verts"]
        bmesh.ops.translate(part, vec=(0, 0, -0.8), verts=knot)
        string = bmesh.ops.create_cone(part, cap_ends=True, segments=6, radius1=0.018, radius2=0.018, depth=1.6)["verts"]
        bmesh.ops.translate(part, vec=(0, 0, -1.6), verts=string)
        for face in part.faces:
            face.smooth = True
        mesh = bpy.data.meshes.new(f"Balloon {letter}")
        part.to_mesh(mesh)
        part.free()
        mesh.materials.append(paint(f"Intro {COLOURS[letter]}", COLOURS[letter], 0.25))
        obj = bpy.data.objects.new(f"Balloon {letter}", mesh)
        col.objects.link(obj)
        home = spots["clock tower"] + Vector((-5 + chance.uniform(-3.5, 3.5), -3 + chance.uniform(-3.5, 3.5), -4))
        first = start + i * 7
        with straight_keys():
            key(obj, "scale", first - 1, (0.001,) * 3)
            key(obj, "scale", first + 6, (1,) * 3)
            for k in range(9):
                drift = Vector((0.5 * math.sin(k * 1.3 + i), 0.5 * math.cos(k * 1.1 + i), 0))
                if k == 8:
                    key(obj, "scale", first + k * fps * 2 - 40, (1,) * 3)
                    key(obj, "scale", first + k * fps * 2, (0.001,) * 3)
                key(obj, "location", first + k * fps * 2, home + drift + Vector((k * 0.9, k * 0.4, 5.5 + k * 4.2)))


# ------------------------------------------------------------------ PANEL
def clear(scene):
    for col in [c for c in scene.collection.children if c.name.split(".")[0] == "Intro"]:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj)
        bpy.data.collections.remove(col)
    for obj in scene.objects:
        if "intro_home" in obj:
            home = list(obj["intro_home"])
            obj.animation_data_clear()
            obj.location, obj.rotation_euler = home[:3], home[3:]
            del obj["intro_home"]


class PentoIntroSettings(bpy.types.PropertyGroup):
    seconds: bpy.props.IntProperty(name="Seconds", default=52, min=20, max=180, description="The whole flight stretches to fit")
    title: bpy.props.StringProperty(name="Title", default="Pento Town")
    subtitle: bpy.props.StringProperty(name="Small line", default="a town of twelve shapes")
    alive: bpy.props.BoolProperty(name="The town moves", default=True, description="Cars, boats, ducks, clouds and little hops")
    balloons: bpy.props.BoolProperty(name="Twelve balloons", default=True)
    folder: bpy.props.StringProperty(name="Movie folder", subtype="DIR_PATH", default="//movie/",
                                     **({"options": {"PATH_SUPPORTS_BLEND_RELATIVE"}} if bpy.app.version >= (4, 5, 0) else {}))


class PENTO_OT_intro_make(bpy.types.Operator):
    bl_idname = "pento_intro.make"
    bl_label = "Make the opening"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene, s = context.scene, context.scene.pento_intro
        if not scene.get("pento_map"):
            self.report({"ERROR"}, "Build a map first, in the Pento Town tab")
            return {"CANCELLED"}
        clear(scene)
        scene.frame_set(1)
        spots, fps = places(scene), scene.render.fps
        if sum(m[1] in spots and m[3] in spots for m in FLIGHT) < 5:
            self.report({"WARNING"}, "This map has few of the places in FLIGHT, so the flight will be simple. Two sisters' island is best")
        frames = s.seconds * fps
        stretch = frames / FLIGHT[-1][0]  # frames for each second written in FLIGHT
        col = bpy.data.collections.new("Intro")
        scene.collection.children.link(col)
        drone = fly(scene, col, s, spots, frames, stretch)
        title(scene, col, drone, s, round(TITLE_AT * stretch))
        if s.balloons:
            balloons(scene, col, spots, round(12 * stretch), fps)
        if s.alive:
            move_cars(scene, frames)
            move_little_things(scene, frames, fps)
        scene.frame_start, scene.frame_end, scene.camera = 1, frames, drone
        scene.frame_set(1)
        for area in context.window.screen.areas if context.window else ():
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
        self.report({"INFO"}, f"{s.seconds} seconds, {frames} pictures. Press the space bar to watch")
        return {"FINISHED"}


class PENTO_OT_intro_clear(bpy.types.Operator):
    bl_idname = "pento_intro.clear"
    bl_label = "Put everything back"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        clear(context.scene)
        context.scene.camera = next((o for o in context.scene.objects if o.type == "CAMERA"), None)
        return {"FINISHED"}


class PENTO_OT_intro_render(bpy.types.Operator):
    bl_idname = "pento_intro.render"
    bl_label = "Render the movie"
    quick: bpy.props.BoolProperty()

    def execute(self, context):
        scene, s, r = context.scene, context.scene.pento_intro, context.scene.render
        drone = next((o for o in scene.objects if o.name.split(".")[0] == "Drone"), None)
        if not drone:
            self.report({"ERROR"}, "Make the opening first")
            return {"CANCELLED"}
        if s.folder.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose a movie folder")
            return {"CANCELLED"}
        scene.camera = drone
        engines = {e.identifier for e in r.bl_rna.properties["engine"].enum_items}
        r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 8 if self.quick else 64
        sizes = [k for k in range(5, 101) if r.resolution_x * k // 100 % 2 == 0 and r.resolution_y * k // 100 % 2 == 0]  # movies need even sizes
        wanted = 80000 / max(r.resolution_x, r.resolution_y)
        r.resolution_percentage = min(sizes, key=lambda k: abs(k - wanted)) if self.quick and sizes else 100
        r.film_transparent = False
        if hasattr(r.image_settings, "media_type"):
            r.image_settings.media_type = "VIDEO"
        r.image_settings.file_format = "FFMPEG"
        r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "MEDIUM" if self.quick else "PERC_LOSSLESS"
        time = scene.pento_town.time.lower() if hasattr(scene, "pento_town") else "day"
        r.filepath = os.path.join(s.folder, f"Pento_Town_opening_{time}{'_quick' if self.quick else ''}.mp4")
        if bpy.app.background:
            bpy.ops.render.render(animation=True)
        else:
            bpy.ops.render.render("INVOKE_DEFAULT", animation=True)
        return {"FINISHED"}


class PENTO_PT_intro(bpy.types.Panel):
    bl_label = "Pento Intro"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pento Intro"

    def draw(self, context):
        layout, s = self.layout, context.scene.pento_intro
        if not context.scene.get("pento_map"):
            layout.label(text="Build a map first")
        for name in ("title", "subtitle", "seconds", "alive", "balloons"):
            layout.prop(s, name)
        layout.operator("pento_intro.make")
        layout.separator()
        layout.prop(s, "folder")
        layout.operator("pento_intro.render", text="Quick look").quick = True
        layout.operator("pento_intro.render", text="Render the movie").quick = False
        layout.separator()
        layout.operator("pento_intro.clear")


CLASSES = (PentoIntroSettings, PENTO_OT_intro_make, PENTO_OT_intro_clear, PENTO_OT_intro_render, PENTO_PT_intro)


def register():
    if hasattr(bpy.types.Scene, "pento_intro"):
        del bpy.types.Scene.pento_intro
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_intro = bpy.props.PointerProperty(type=PentoIntroSettings)


if __name__ == "__main__":
    register()