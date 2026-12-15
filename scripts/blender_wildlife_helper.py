"""Freestyle silhouette and crease pass shared with future wildlife turntables."""

import bpy


def ink_pass(scene, path, width=2.0):
    scene.render.use_freestyle = True
    layer = scene.view_layers[0]
    layer.use_freestyle = True
    sets = layer.freestyle_settings.linesets
    lines = sets[0] if len(sets) else sets.new("Contour")
    lines.select_silhouette = True
    lines.select_border = True
    lines.select_crease = True
    if lines.linestyle is None:
        lines.linestyle = bpy.data.linestyles.new("Dip pen")
    style = lines.linestyle
    style.color = (0.005, 0.003, 0.002)
    style.thickness = width
    variation = style.thickness_modifiers.new("Nib", "NOISE")
    variation.amplitude = width * 0.28
    variation.period = 13
    variation.seed = 231
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    scene.render.use_freestyle = False
