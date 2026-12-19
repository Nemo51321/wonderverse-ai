"""Headless Blender renderer for WONDERVERSE cinematic 3D scenes.

Run with:
  blender -b --python scripts/blender_scene.py -- --output output/preview.mp4
The script deliberately uses only Blender's bundled Python/API and procedural assets.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--visual-id", default="tiny-ocean")
    parser.add_argument("--seconds", type=float, default=4.0)
    parser.add_argument("--width", type=int, default=540)
    parser.add_argument("--height", type=int, default=960)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=16)
    return parser.parse_args(argv)


def material(name, color, metallic=0.0, roughness=0.35, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        socket = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if socket:
            socket.default_value = (*color, 1.0)
            strength = bsdf.inputs.get("Emission Strength")
            if strength:
                strength.default_value = emission
    return mat


def assign(obj, mat):
    obj.data.materials.append(mat)
    return obj


def smooth(obj):
    if obj.type == "MESH":
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj


def bevel(obj, amount=0.12, segments=3):
    mod = obj.modifiers.new("Soft cinematic edges", "BEVEL")
    mod.width = amount
    mod.segments = segments
    obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def animate(obj, frames, rotations=None, locations=None):
    if rotations:
        for frame, value in zip(frames, rotations):
            obj.rotation_euler = value
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if locations:
        for frame, value in zip(frames, locations):
            obj.location = value
            obj.keyframe_insert(data_path="location", frame=frame)


def sphere(name, location, scale, mat, segments=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=24, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    assign(obj, mat)
    return smooth(obj)


def cube(name, location, scale, mat, edge=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    if edge:
        bevel(obj, edge)
    return obj


def cylinder(name, location, radius, depth, mat, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    bevel(obj, 0.05, 2)
    return obj


def torus(name, location, major, minor, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=96,
                                     minor_segments=16, location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    return smooth(obj)


def area_light(name, location, energy, color, size, target=(0, 0, 0)):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector(target) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light


def setup_world():
    world = bpy.data.worlds.new("WONDERVERSE deep twilight")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.008, 0.018, 0.055, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28
    bpy.context.scene.world = world


def create_ocean(mats, end_frame):
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -1.6))
    water = bpy.context.object
    water.name = "Living sapphire ocean"
    assign(water, mats["water"])
    ocean = water.modifiers.new("Rolling ocean waves", "OCEAN")
    ocean.geometry_mode = "GENERATE"
    ocean.resolution = 10
    ocean.viewport_resolution = 8
    ocean.wave_scale = 0.55
    ocean.choppiness = 0.8
    ocean.wind_velocity = 18
    ocean.time = 1.0
    ocean.keyframe_insert(data_path="time", frame=1)
    ocean.time = 5.0
    ocean.keyframe_insert(data_path="time", frame=end_frame)
    return water


def create_stars(mat, count=100):
    rng = random.Random(37)
    for index in range(count):
        x, y = rng.uniform(-18, 18), rng.uniform(-12, 12)
        z = rng.uniform(-1, 10)
        radius = rng.uniform(0.018, 0.055)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius, location=(x, y, z))
        obj = bpy.context.object
        obj.name = f"Star sparkle {index:03d}"
        assign(obj, mat)
        obj.keyframe_insert(data_path="location", frame=1)
        obj.location.z += rng.uniform(-0.2, 0.2)
        obj.keyframe_insert(data_path="location", frame=72)


def build_scene(visual_id, end_frame):
    mats = {
        "water": material("Deep translucent sapphire", (0.012, 0.12, 0.25), 0.58, 0.18),
        "foam": material("Sea foam", (0.42, 0.78, 0.82), 0.12, 0.28, 0.12),
        "land": material("Moonlit island stone", (0.18, 0.27, 0.31), 0.12, 0.82),
        "gold": material("Champagne gold", (0.95, 0.58, 0.2), 0.72, 0.2, 0.18),
        "white": material("Warm porcelain", (0.82, 0.86, 0.88), 0.18, 0.3),
        "coral": material("Coral accent", (0.9, 0.19, 0.14), 0.25, 0.3),
        "planet": material("Iridescent planet", (0.12, 0.28, 0.62), 0.35, 0.28),
        "glow": material("Aurora cyan", (0.12, 0.78, 0.95), 0.18, 0.2, 2.5),
        "dark": material("Obsidian architecture", (0.018, 0.035, 0.075), 0.65, 0.22),
    }
    create_stars(mats["glow"], 115)

    if visual_id in {"tiny-ocean", "mirror-moon", "last-message"}:
        create_ocean(mats, end_frame)
        sphere("Floating miniature island", (0, 0, -0.15), (3.4, 2.7, 0.72), mats["land"])
        sphere("Green island crown", (0, 0, 0.35), (2.65, 2.1, 0.28),
               material("Emerald moss", (0.08, 0.29, 0.16), 0.0, 0.9))
        # Lighthouse: tapered tower, glowing lantern and animated beacon.
        cylinder("Lighthouse tower", (0.15, 0.2, 1.5), 0.34, 2.1, mats["white"])
        cylinder("Lantern room", (0.15, 0.2, 2.66), 0.48, 0.48, mats["gold"])
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.58, radius2=0.04, depth=0.65,
                                        location=(0.15, 0.2, 3.2))
        assign(bpy.context.object, mats["coral"])
        beam = torus("Rotating lighthouse halo", (0.15, 0.2, 2.7), 0.75, 0.035,
                     mats["glow"], (math.radians(90), 0, 0))
        animate(beam, [1, end_frame], rotations=[(0, 0, 0), (0, 0, math.tau)])
        # A tiny sailing vessel glides around the island.
        boat = cube("Tiny ivory sailing boat", (-4.2, -1.5, -0.85), (0.85, 0.34, 0.2), mats["white"])
        animate(boat, [1, end_frame],
                locations=[(-4.2, -1.5, -0.85), (4.2, -0.6, -0.85)],
                rotations=[(0, 0, -0.08), (0, 0, 0.14)])
        mast = cylinder("Boat mast", (-4.2, -1.5, -0.15), 0.035, 1.15, mats["gold"], 12)
        animate(mast, [1, end_frame], locations=[(-4.2, -1.5, -0.15), (4.2, -0.6, -0.15)])
        if visual_id == "mirror-moon":
            moon = sphere("Reflective pearl moon", (2.7, 1.0, 5.8), (1.55, 1.55, 1.55), mats["white"])
            ring = torus("Moon's orbital ring", (2.7, 1.0, 5.8), 2.1, 0.045, mats["gold"],
                         (math.radians(65), 0, math.radians(18)))
            animate(moon, [1, end_frame], rotations=[(0, 0, 0), (0, 0, math.radians(35))])
            animate(ring, [1, end_frame], rotations=[(1.13, 0, 0.31), (1.13, 0, 1.1)])
        if visual_id == "last-message":
            planet = sphere("Distant blue homeworld", (0, 5.5, 5.0), (2.0, 2.0, 2.0), mats["planet"])
            torus("Atmospheric halo", (0, 5.5, 5.0), 2.3, 0.035, mats["glow"], (1.1, 0.1, 0))
            animate(planet, [1, end_frame], rotations=[(0, 0, 0), (0, 0, math.radians(45))])
    elif visual_id == "three-doors":
        for idx, x in enumerate((-3.2, 0, 3.2)):
            door = cube(f"Ancient portal {idx + 1}", (x, 0, 1.0), (2.1, 0.35, 4.7), mats["dark"], 0.16)
            inset = cube(f"Portal luminous inset {idx + 1}", (x, -0.2, 1.0), (1.62, 0.08, 4.1),
                         mats["glow"] if idx == 1 else mats["gold"], 0.08)
            animate(inset, [1, end_frame],
                    rotations=[(0, 0, 0), (0, 0, math.radians(3 if idx == 1 else -2))])
            sphere(f"Portal handle {idx + 1}", (x + 0.62, -0.32, 0.7), (0.12, 0.12, 0.12), mats["gold"], 24)
            # Floating motes around each portal.
            for j in range(8):
                sphere(f"Portal particle {idx}-{j}", (x + (j - 4) * 0.18, -0.5, 2.8 + (j % 3) * 0.24),
                       (0.035, 0.035, 0.035), mats["glow"], 12)
    elif visual_id == "perfect-loop":
        for idx in range(4):
            ring = torus(f"Impossible kinetic ring {idx}", (0, 0, 1.2 + idx * 0.55),
                         1.45 + idx * 0.48, 0.075, mats["gold"] if idx % 2 == 0 else mats["glow"],
                         (math.radians(55 + idx * 18), math.radians(idx * 17), 0))
            animate(ring, [1, end_frame],
                    rotations=[ring.rotation_euler.copy(),
                               (ring.rotation_euler.x + math.radians(70),
                                ring.rotation_euler.y + math.radians(90),
                                ring.rotation_euler.z + math.radians(160))])
        orb = sphere("Looping luminous core", (0, -3, 1.2), (0.42, 0.42, 0.42), mats["glow"])
        animate(orb, [1, end_frame], locations=[(0, -3, 1.2), (0, 3, 1.2)])
    else:
        # A floating impossible city with stacked cantilevered structures.
        for idx in range(9):
            x = (idx % 3 - 1) * 2.15
            z = (idx // 3) * 1.25
            block = cube(f"Floating impossible tower {idx}", (x, 0, z), (1.55, 1.35, 1.05),
                         mats["dark"], 0.1)
            animate(block, [1, end_frame],
                    locations=[(x, 0, z), (x, 0, z + 0.28 * ((idx % 2) * 2 - 1))])
            for win in range(3):
                cube(f"Golden window {idx}-{win}", (x - 0.42 + win * 0.42, -0.69, z),
                     (0.12, 0.035, 0.32), mats["gold"], 0.02)

    # Cinematic foreground framing and volumetric-style light layers.
    area_light("Warm key light", (4, -7, 11), 1450, (1.0, 0.72, 0.48), 8)
    area_light("Cool rim light", (-7, 2, 7), 1850, (0.18, 0.55, 1.0), 7)
    area_light("Soft overhead fill", (0, 5, 10), 950, (0.45, 0.68, 1.0), 9)

    bpy.ops.object.camera_add(location=(10.5, -17.5, 9.0))
    camera = bpy.context.object
    camera.name = "WONDERVERSE cinematic camera"
    target = Vector((0, 0, 1.2))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 48
    camera.data.dof.use_dof = True
    camera.data.dof.focus_object = None
    camera.data.dof.focus_distance = (camera.location - target).length
    camera.data.dof.aperture_fstop = 5.6
    bpy.context.scene.camera = camera
    camera.keyframe_insert(data_path="location", frame=1)
    camera.keyframe_insert(data_path="rotation_euler", frame=1)
    camera.location.x = 8.8
    camera.location.z = 8.0
    camera.keyframe_insert(data_path="location", frame=end_frame)
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.keyframe_insert(data_path="rotation_euler", frame=end_frame)

    scene = bpy.context.scene
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = end_frame
    scene.render.filepath = str(Path(args.output).resolve())
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.film_transparent = False
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_percentage = 100
    # Select an engine actually exposed by this Blender build. Ubuntu's Blender
    # package may expose legacy EEVEE even when its version number is 5.x.
    available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = next(
        (name for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES")
         if name in available_engines),
        "BLENDER_WORKBENCH",
    )
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = args.samples
    scene.view_settings.view_transform = "AgX"
    scene.render.use_file_extension = True
    scene.render.ffmpeg.audio_codec = "NONE"
    scene.render.ffmpeg.video_bitrate = 6000
    scene.render.ffmpeg.maxrate = 8000
    scene.render.ffmpeg.gopsize = args.fps * 2
    scene.render.ffmpeg.use_max_b_frames = True
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.codec = "H264"
    scene.render.fps_base = 1.0
    scene.render.filepath = str(Path(args.output).resolve())
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = end_frame
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.use_file_extension = True
    scene.render.filepath = str(Path(args.output).resolve().parent / "frame_")
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    return scene


args = arguments()
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
setup_world()
scene = build_scene(args.visual_id, max(2, round(args.seconds * args.fps)))
scene.frame_set(1)
Path(args.output).resolve().parent.mkdir(parents=True, exist_ok=True)
# Render portable PNG frames; Blender 5.x no longer exposes the legacy
# FFMPEG image-file enum on some distro builds. Encode the sequence with FFmpeg.
bpy.ops.render.render(animation=True)
output = Path(args.output).resolve()
ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("FFmpeg is required to encode the Blender frame sequence.")
pattern = str(output.parent / "frame_%04d.png")
subprocess.run([
    ffmpeg, "-y", "-framerate", str(args.fps), "-i", pattern,
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
], check=True)
for frame in output.parent.glob("frame_*.png"):
    frame.unlink()
if not output.is_file() or output.stat().st_size < 20_000:
    raise RuntimeError(f"Blender render did not produce a valid video: {output}")
print(f"WONDERVERSE_BLENDER_OUTPUT={output}")
