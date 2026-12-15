"""Render registered glass layers through one elevated perspective camera."""

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PITCH = math.radians(17)
LENS = 62
SIZE = (552, 1054)
SAMPLES = 112


def lathe(name, profile, material, marks=(), pinch=None):
    """Spin an ordered section. Mark selected circumference edges for pen strokes."""
    vertices, faces = [], []
    for radius, z in profile:
        for i in range(SAMPLES):
            angle = math.tau * i / SAMPLES
            r = radius
            if pinch is not None:
                for theta in (-1.27, -3.01, 1.9):
                    lateral = 2 * 40 * math.sin(0.5 * (angle - theta))
                    r -= 12 * math.exp(
                        -0.5 * ((lateral / 10) ** 2 + ((z - pinch) / 13) ** 2)
                    )
            vertices.append((r * math.cos(angle), r * math.sin(angle), z))
    for j in range(len(profile) - 1):
        for i in range(SAMPLES):
            first = j * SAMPLES + i
            second = j * SAMPLES + (i + 1) % SAMPLES
            faces.append((first, second, second + SAMPLES, first + SAMPLES))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    marked = mesh.attributes.new("freestyle_edge", "BOOLEAN", "EDGE")
    for edge in mesh.edges:
        i, j = edge.vertices
        if i // SAMPLES == j // SAMPLES and i // SAMPLES in marks:
            marked.data[edge.index].value = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def camera(scene, anchor):
    # The sensor gate is a tight crop of the tabletop view. Using the whole
    # 36 mm sensor for this single prop would sight almost level with its lip.
    x0, y0, du, dv = anchor["bbox_uvwh"]
    width, height = 3840 * du, 2160 * dv
    cx = (anchor["base_center_uv"][0] - x0) * 3840
    cy = height / 2
    distance = 3600.0
    c, s = math.cos(PITCH), math.sin(PITCH)
    bpy.ops.object.camera_add(
        location=(0, -distance * c, distance * s), rotation=(math.pi / 2 - PITCH, 0, 0)
    )
    cam = bpy.context.object
    cam.data.type = "PERSP"
    cam.data.lens = LENS
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = LENS * height / distance
    cam.data.shift_x = (width / 2 - cx) / height
    cam.data.clip_end = 10000
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = width * SIZE[1] / (height * SIZE[0])
    scene.render.pixel_aspect_y = 1

    def unproject(u, v, y=0):
        # Invert perspective at the chosen world-space depth. The same
        # function places both the centreline and the angled bowl.
        dx, dy = (u - x0) * 3840 - cx, cy - (v - y0) * 2160
        z = (dy * (distance + y * c) - distance * y * s) / (distance * c + dy * s)
        return Vector((dx * (distance + y * c - z * s) / distance, y, z))

    return unproject


def model(anchor, point, material):
    u, v = anchor["base_center_uv"]
    floor = point(u, v).z
    level = point(u, anchor["waterline_v"]).z
    rim = point(*anchor["mouthpiece_uv"]).z
    pinch = rim - 285
    # Bottom to lip, then back down the inner wall. Additional rings support
    # three scooped ice pinches without distorting the cylindrical highlights.
    foot = [
        (0.01, floor),
        (98, floor),
        (104, floor + 2),
        (109, floor + 7),
        (110, floor + 12),
        (109, floor + 18),
        (106, floor + 23),
    ]
    shoulder = [(72, level), (49, pinch - 34), (43, pinch - 24), (41, pinch - 19)]
    neck = [(41, pinch + j) for j in range(-16, 47, 2)] + [(41, rim - 20)]
    lip = [
        (42, rim - 14),
        (46, rim - 12),
        (49, rim - 8),
        (49, rim - 4),
        (47, rim - 1),
        (43, rim),
        (33, rim),
        (29, rim - 2),
        (28, rim - 6),
        (30, rim - 14),
    ]
    well = [
        (0.01, floor + 17),
        (88, floor + 17),
        (94, floor + 20),
        (96, floor + 25),
        (94, floor + 29),
        (61, level),
    ]
    inner = (
        well
        + [(38, pinch - 34), (33, pinch - 22)]
        + [(31, z) for _, z in neck]
        + [(30, rim - 14)]
    )
    profile = foot + shoulder + neck + lip
    glass = lathe(
        "Double wall",
        profile + inner[-2::-1] + [foot[0]],
        material,
        marks=(len(profile) - 4,),
        pinch=pinch,
    )
    cavity = lathe("Chamber", inner + [(0.01, rim - 14)], material, pinch=pinch)
    water = lathe(
        "Water volume", well + [(57, level - 1.6), (0.01, level - 1.6)], material
    )
    surface = lathe(
        "Meniscus", [(0.01, level - 1.6), (57, level - 1.6), (61, level)], material
    )
    shadow = lathe("Contact", [(0.01, floor - 1), (115, floor - 1)], material)
    footring = lathe("Foot ring", [(0.01, floor + 20), (84, floor + 20)], material)
    mouth = lathe("Throat", [(0.01, rim - 4), (28, rim - 4)], material)
    lipring = lathe("Lower lip", [(0.01, rim - 10), (46, rim - 10)], material)
    # Tangent ellipse inside the sculpted thumbprint, seen through the neck.
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48, ring_count=24, location=(10, -31, pinch), scale=(10.5, 5, 14.5)
    )
    dimple = bpy.context.object
    dimple.data.materials.append(material)
    # Local +Z points out of the open bowl. The tube continues behind the
    # ground joint and into the water, with an open end below the surface.
    bowl = point(*anchor["ember_point_uv"], y=-66)
    axis = Vector((-0.53, -0.34, 0.79)).normalized()
    stem = lathe(
        "Hollow downstem",
        [
            (10, -215),
            (10, -90),
            (13, -88),
            (16, -85),
            (16, -59),
            (24, -56),
            (26, -52),
            (24, -48),
            (12, -46),
            (10, -38),
            (13, -29),
            (24, -7),
            (26, -4),
            (25, -1),
            (22, 0),
            (17, 0),
            (15, -5),
            (7, -27),
            (6, -212),
            (6, -215),
            (10, -215),
        ],
        material,
        marks=(2, 6, 8, 15, 19),
    )
    ember = lathe("Bowl opening", [(0.01, -1), (16.5, -1)], material)
    collar = lathe("Collar", [(0.01, -47), (24, -47)], material)
    for obj in (stem, ember, collar):
        obj.location = bowl
        obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return {
        "body": glass,
        "stem": stem,
        "inner": cavity,
        "water": water,
        "level": surface,
        "ember": ember,
        "collar": collar,
        "shadow": shadow,
        "pinch": dimple,
        "foot": footring,
        "lip": lipring,
        "mouth": mouth,
    }


def pen(scene, anchor):
    layer = scene.view_layers[0]
    layer.use_freestyle = True
    sets = layer.freestyle_settings.linesets
    while len(sets):
        sets.remove(sets[0])
    pens = []
    for name, detail in (("Contour", False), ("Detail", True)):
        lines = sets.new(name)
        lines.select_silhouette = False
        lines.select_crease = False
        lines.select_external_contour = not detail
        lines.select_border = not detail
        lines.select_edge_mark = detail
        style = bpy.data.linestyles.new(name)
        lines.linestyle = style
        style.color = (0, 0, 0)
        brush = style.thickness_modifiers.new("Broad nib", "CALLIGRAPHY")
        brush.orientation = math.radians(52)
        noise = style.geometry_modifiers.new("Paper drag", "PERLIN_NOISE_1D")
        noise.seed = 231
        noise.frequency = 0.055
        noise.octaves = 3
        noise.amplitude = 2.35 if not detail else 1.5
        pens.append((style, brush))

    def width(px, part):
        sets[1].show_render = part in ("body", "stem")
        for (style, brush), weight in zip(pens, (px, 5)):
            scale = SIZE[1] / (2160 * anchor["bbox_uvwh"][3])
            style.thickness = weight * scale
            brush.thickness_min = (weight - 1) * scale
            brush.thickness_max = (weight + 1) * scale

    return width


def render(anchor, tmp):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.dither_intensity = 0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Raw"
    point = camera(scene, anchor)
    mat = bpy.data.materials.new("Glass data")
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    emit = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(emit.outputs[0], tree.nodes.get("Material Output").inputs[0])
    emit.inputs[0].default_value = (1, 1, 1, 1)
    objects = model(anchor, point, mat)
    width = pen(scene, anchor)

    def draw(name, visible, ink=0):
        for key, obj in objects.items():
            obj.hide_render = key not in visible
        scene.render.use_freestyle = bool(ink)
        if ink:
            width(ink, visible[0])
        scene.render.filepath = str(tmp / (name + ".png"))
        bpy.ops.render.render(write_still=True)

    # Separate line passes make the recesses and submerged tube visible even
    # though the data shader is opaque. No screen-space ellipse approximations.
    for part in objects:
        draw(part, [part])
    for part, weight in (
        ("body", 10),
        ("stem", 10),
        ("inner", 4.5),
        ("level", 4),
        ("pinch", 5),
        ("foot", 4),
        ("lip", 5),
    ):
        draw(part + "_ink", [part], weight)
    draw("tube_ink", ["stem"], 5)
    geom = tree.nodes.new("ShaderNodeNewGeometry")
    view = tree.nodes.new("ShaderNodeVectorTransform")
    view.vector_type = "NORMAL"
    view.convert_from = "WORLD"
    view.convert_to = "CAMERA"
    tree.links.new(geom.outputs["Normal"], view.inputs[0])
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY_ADD"
    scale.inputs[1].default_value = (0.5, 0.5, 0.5)
    scale.inputs[2].default_value = (0.5, 0.5, 0.5)
    tree.links.new(view.outputs[0], scale.inputs[0])
    tree.links.new(scale.outputs[0], emit.inputs[0])
    draw("normals", ["body", "stem"])
    (tmp / "camera.json").write_text(
        json.dumps(
            {
                "pitch_deg": round(math.degrees(PITCH), 3),
                "lens_mm": LENS,
                "sensor_height_mm": scene.camera.data.sensor_height,
                "projection": "perspective",
                "contour_px_4k": [9, 11],
                "detail_px_4k": [4, 6],
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    root = args.contract.resolve().parent
    py = os.environ.get("JH_PYTHON", str(root / ".venv/bin/python"))
    tmp = Path(os.environ.get("JH_BLENDER_DIR", str(root / "build/blender")))
    tmp.mkdir(parents=True, exist_ok=True)
    anchor = json.loads(
        subprocess.check_output(
            [py, str(HERE / "pack_glass.py"), "--anchors", str(args.contract)]
        )
    )
    render(anchor, tmp)
    subprocess.run([py, str(HERE / "pack_glass.py"), str(tmp)], check=True)
