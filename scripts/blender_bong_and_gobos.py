"""Headless Blender build. Use the project interpreter for image packing."""

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from blender_wildlife_helper import ink_pass


def lathe(name, profile, mat, sides=96):
    verts = []
    faces = []
    for r, z in profile:
        for i in range(sides):
            a = math.tau * i / sides
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(sides):
            k = j * sides + i
            n = j * sides + (i + 1) % sides
            faces.append((k, n, n + sides, k + sides))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def render(anchor, tmp):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 6
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Raw"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 552
    scene.render.resolution_y = 1054
    x0, y0, w, h = anchor["bbox_uvwh"]

    def position(uv):
        return ((uv[0] - x0) * 3840, (y0 + h - uv[1]) * 2160)

    x, z = position(anchor["base_center_uv"])
    mx, mz = position(anchor["mouthpiece_uv"])
    ex, ez = position(anchor["ember_point_uv"])
    bpy.ops.object.camera_add(
        location=(w * 1920, -1200, h * 1080), rotation=(math.pi / 2, 0, 0)
    )
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = h * 2160
    cam.data.clip_end = 3000
    scene.camera = cam
    mat = bpy.data.materials.new("Glass data passes")
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(emission.outputs[0], tree.nodes.get("Material Output").inputs[0])
    emission.inputs[0].default_value = (1, 1, 1, 1)
    profile = [
        (0.1, z - 16),
        (106, z - 16),
        (113, z - 14),
        (117, z - 9),
        (117, z - 3),
        (113, z + 1),
        (110, z + 4),
        (109, z + 13),
        (52, z + 162),
        (43, z + 176),
        (37, z + 184),
        (35, z + 196),
        (35, mz - 14),
        (40, mz - 11),
        (41, mz - 4),
        (39, mz + 1),
        (34, mz + 3),
        (30, mz),
        (29, mz - 8),
        (29, z + 195),
    ]
    lathe("Beaker", profile, mat).location.x = mx
    for zz, rr, thick in ((z + 3, 111, 2.8), (z + 199, 35, 2.4), (mz - 35, 35, 1.5)):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=rr, minor_radius=thick, location=(x, 0, zz)
        )
        bpy.context.object.data.materials.append(mat)
    stem = lathe(
        "Downstem",
        [
            (10, -129),
            (10, -44),
            (15, -42),
            (15, -36),
            (10, -35),
            (11, -30),
            (21, -5),
            (22, -2),
            (20, 0),
            (16, 0),
            (10, -22),
        ],
        mat,
    )
    stem.location = (ex, -52, ez)
    stem.rotation_euler[1] = -0.49
    ink_pass(scene, tmp / "outline.png", 4.5)
    # World XYZ -> camera right, up, viewer = X, Z, -Y.
    geom = tree.nodes.new("ShaderNodeNewGeometry")
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY_ADD"
    scale.inputs[1].default_value = (0.5, 0.5, 0.5)
    scale.inputs[2].default_value = (0.5, 0.5, 0.5)
    tree.links.new(geom.outputs["Normal"], scale.inputs[0])
    tree.links.new(scale.outputs[0], emission.inputs[0])
    scene.render.filepath = str(tmp / "normals.png")
    bpy.ops.render.render(write_still=True)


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
