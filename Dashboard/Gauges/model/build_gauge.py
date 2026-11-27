"""A gauge, modelled in Blender and rendered straight on.

Run with Blender 5.2:
    E:/Graphics/Blender/blender.exe --background --factory-startup --python build_gauge.py -- \
        --gauge wind --style navy --size large --render ../renders/wind_navy.png

Needs tex/<gauge>_<size>_print.png from make_faces.py; what each gauge shows
comes from gauges_spec.py. Units are millimetres; the
dial is 33.2 mm across, the size of a wristwatch's, so bevels and grain read true.
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
STUDIO_ENV = os.path.normpath(os.path.join(HERE, "..", "..", "Barograph", "model", "tex", "studio_env.hdr"))
S = 0.001                              # millimetres to Blender metres

sys.path.insert(0, HERE)
from gauges_spec import DIAL_R, FRAME_R, GAUGES, SUB_C, SUB_R, main_deg, main_values, sub_deg  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--gauge", default="barometer", choices=sorted(GAUGES))
    p.add_argument("--size", default="large", choices=("large", "small"))
    p.add_argument("--style", default="navy", choices=sorted(STYLES))
    p.add_argument("--render")
    p.add_argument("--save")
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--res", type=int, default=1400)
    p.add_argument("--main", type=float, help="main hand's value (default: the spec's study value)")
    p.add_argument("--tell", type=float, help="tell-tale hand's value")
    p.add_argument("--sub", type=float, help="subdial hand's value")
    p.add_argument("--tell2", type=float, help="second tell-tale's value (the thermometer's low)")
    p.add_argument("--no-glass", action="store_true")
    p.add_argument("--exposure", type=float, help="default: the style's own")
    p.add_argument("--layers", help="render the page's layers into this folder: base.png (no hands), main/tell/sub.png")
    return p.parse_args(argv)


# Colours are linear. metal: applied markers, hands and bezel. accent: the set hand.
STYLES = {
    "opaline": dict(dial=(0.30, 0.275, 0.235), dial_kind="opaline", ink=(0.008, 0.007, 0.007),
                    sub=(0.26, 0.235, 0.20), sub_ink=(0.008, 0.007, 0.007),
                    metal=(0.86, 0.52, 0.40), accent=(0.03, 0.05, 0.16), exposure=-2.0),
    "navy": dict(dial=(0.010, 0.032, 0.115), dial_kind="sunburst", ink=(0.80, 0.80, 0.78),
                 sub=(0.30, 0.31, 0.32), sub_ink=(0.006, 0.008, 0.02),
                 metal=(0.66, 0.67, 0.69), accent=(0.55, 0.03, 0.02), exposure=-1.0),
    "anthracite": dict(dial=(0.055, 0.055, 0.060), dial_kind="brushed", ink=(0.82, 0.81, 0.78),
                       sub=(0.012, 0.012, 0.013), sub_ink=(0.80, 0.79, 0.76),
                       metal=(0.86, 0.52, 0.40), accent=(0.55, 0.03, 0.02), exposure=-1.0),
}
ARGS = parse_args()
STYLE = STYLES[ARGS.style]
SPEC = GAUGES[ARGS.gauge]
VALUES = {k: (getattr(ARGS, k) if getattr(ARGS, k) is not None else SPEC["study"].get(k))
          for k in ("main", "tell", "tell2", "sub")}
HAS_SUB = bool(SPEC.get("sub"))
HAS_TELL2 = "tell2" in SPEC["hands"]


# ---- Materials -------------------------------------------------------------
def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_inputs(bsdf, **vals):
    for key, val in vals.items():
        bsdf.inputs[key.replace("_", " ")].default_value = val


def rgba(c):
    return (c[0], c[1], c[2], 1.0)


def make_metal(name, color, rough, aniso=0.0, tangent_axis=None):
    mat, nt, bsdf, _ = new_material(name)
    set_inputs(bsdf, Base_Color=rgba(color), Metallic=1.0, Roughness=rough)
    if aniso > 0.0:
        set_inputs(bsdf, Anisotropic=aniso)
        tan = nt.nodes.new("ShaderNodeTangent")
        tan.direction_type = "RADIAL"
        tan.axis = tangent_axis or "Z"
        nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
    return mat


def make_lacquer(name, color, rough=0.32):
    """Coloured lacquer on a hand tip: glossy, not metal."""
    mat, nt, bsdf, _ = new_material(name)
    set_inputs(bsdf, Base_Color=rgba(color), Roughness=rough, Coat_Weight=1.0, Coat_Roughness=0.05)
    return mat


def make_dial(name, base, ink, kind, centre=(0.0, 0.0)):
    """The dial: its finish, with the print mask laid over it as ink.

    kind: 'opaline' (silvered, fine grain), 'sunburst' (lacquer over metal
    brushed out from the centre), 'brushed' (straight brushing), 'azurage'
    (fine concentric grooves, for the subdial).
    """
    mat, nt, base_bsdf, out = new_material(name)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "opaline":
        set_inputs(base_bsdf, Base_Color=rgba(base), Roughness=0.55, Specular_IOR_Level=0.25)
        grain = nt.nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 9000.0
        grain.inputs["Detail"].default_value = 2.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        nt.links.new(coord.outputs["Object"], grain.inputs["Vector"])
        nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], base_bsdf.inputs["Normal"])
    else:
        # Lacquered metal: a metallic base under a clear coat.
        set_inputs(base_bsdf, Base_Color=rgba(base), Metallic=0.85, Roughness=0.30,
                   Coat_Weight=0.3, Coat_Roughness=0.06)
        if kind in ("sunburst", "brushed"):
            set_inputs(base_bsdf, Anisotropic=0.92)
            tan = nt.nodes.new("ShaderNodeTangent")
            tan.direction_type = "RADIAL"
            tan.axis = "Z" if kind == "sunburst" else "X"
            nt.links.new(tan.outputs["Tangent"], base_bsdf.inputs["Tangent"])
        if kind == "azurage":
            set_inputs(base_bsdf, Roughness=0.26)
            rings = nt.nodes.new("ShaderNodeTexWave")
            rings.wave_type = "RINGS"
            rings.rings_direction = "Z"          # concentric about the subdial centre
            rings.inputs["Scale"].default_value = 2600.0       # about 0.12 mm from groove to groove
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            nt.links.new(coord.outputs["Object"], rings.inputs["Vector"])
            nt.links.new(rings.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], base_bsdf.inputs["Normal"])
    ink_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_inputs(ink_bsdf, Base_Color=rgba(ink), Roughness=0.75, Specular_IOR_Level=0.05)
    mask = nt.nodes.new("ShaderNodeTexImage")
    mask.image = bpy.data.images.load(os.path.join(TEX, f"{ARGS.gauge}_{ARGS.size}_print.png"), check_existing=True)
    mask.image.colorspace_settings.name = "Non-Color"
    mask.interpolation = "Cubic"
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask.outputs["Color"], mix.inputs[0])
    nt.links.new(base_bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(ink_bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_glass(name):
    """The crystal: clear, with a faint bloom of reflection. Shadows pass through."""
    mat, nt, bsdf, out = new_material(name)
    set_inputs(bsdf, Base_Color=rgba((1.0, 1.0, 1.0)), Roughness=0.0, IOR=1.52, Transmission_Weight=1.0)
    path = nt.nodes.new("ShaderNodeLightPath")
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(clear.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---- Meshes ----------------------------------------------------------------
def new_object(name, verts, faces, mat=None, loc=(0, 0, 0), rot_z=0.0, smooth=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x * S, y * S, z * S) for x, y, z in verts], [], faces)
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for face in uvs for uv in face for c in uv])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth is not None
    if smooth is not None:
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= math.radians(smooth)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc) * S
    ob.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z)))
    if mat is not None:
        me.materials.append(mat)
    return ob


def lathe(name, prof, mat, segs=256, smooth=50.0, loc=(0, 0, 0)):
    """Turn a profile of (radius, z) points about the Z axis."""
    verts, rings = [], []
    for r, z in prof:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
            continue
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(len(verts))
            verts.append((r * math.cos(a), r * math.sin(a), z))
        rings.append(ring)
    faces = []
    for lower, upper in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(lower) == 1:
                faces.append((lower[0], upper[j], upper[i]))
            elif len(upper) == 1:
                faces.append((lower[i], lower[j], upper[0]))
            else:
                faces.append((lower[i], lower[j], upper[j], upper[i]))
    return new_object(name, verts, faces, mat, loc=loc, smooth=smooth)


def disc(name, r, z, mat, centre=(0.0, 0.0), segs=256):
    """A flat disc, with UVs mapping the whole dial (radius DIAL_R) to the print texture."""
    cx, cy = centre
    verts = [(0.0, 0.0, z)] + [(r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)
                               for i in range(segs)]
    faces, uvs = [], []

    def uv(v):
        return (0.5 + (v[0] + cx) / (2 * DIAL_R), 0.5 + (v[1] + cy) / (2 * DIAL_R))
    for i in range(segs):
        f = (0, 1 + i, 1 + (i + 1) % segs)
        faces.append(f)
        uvs.append([uv(verts[k]) for k in f])
    return new_object(name, verts, faces, mat, loc=(cx, cy, 0.0), uvs=uvs)


def ridged(name, stations, z0, ridge, mat, loc=(0, 0, 0), rot_z=0.0, wall=0.0):
    """A long piece with a central ridge, like a polished hand or applied marker.

    stations: (y, half-width) along the piece's length, base to tip; a
    half-width of 0 is a point. The two long facets meet at the ridge, which
    stands `ridge` above the edges at height z0. `wall` drops the edges to the
    dial so the piece casts a proper shadow.
    """
    verts, faces = [], []
    rows = []
    for y, w in stations:
        if w <= 1e-6:
            rows.append([len(verts)])
            verts.append((0.0, y, z0 + ridge * 0.6))
        else:
            rows.append([len(verts), len(verts) + 1, len(verts) + 2])
            verts += [(-w, y, z0), (0.0, y, z0 + ridge), (w, y, z0)]
    for a, b in zip(rows, rows[1:]):
        if len(a) == 1:
            faces += [(a[0], b[1], b[0]), (a[0], b[2], b[1])]
        elif len(b) == 1:
            faces += [(a[0], a[1], b[0]), (a[1], a[2], b[0])]
        else:
            faces += [(a[0], a[1], b[1], b[0]), (a[1], a[2], b[2], b[1])]
    if len(rows[0]) == 3:                     # cap the base end
        faces.append((rows[0][0], rows[0][2], rows[0][1]))
    if wall > 0.0:
        edge = [r[0] for r in rows] + [r[-1] for r in reversed(rows)]
        base = []
        for vi in edge:
            x, y, _ = verts[vi]
            base.append(len(verts))
            verts.append((x, y, z0 - wall))
        n = len(edge)
        for i in range(n):
            j = (i + 1) % n
            if edge[i] != edge[j]:
                faces.append((edge[i], edge[j], base[j], base[i]))
    return new_object(name, verts, faces, mat, loc=loc, rot_z=rot_z, smooth=20.0)


# ---- Scene -------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

METAL = make_metal("Metal", STYLE["metal"], 0.06)
METAL_BRUSHED = make_metal("MetalBrushed", STYLE["metal"], 0.22, aniso=0.8)
# Satin, for the bezel and the applied markers: an even sheen, so every marker
# is the same colour whichever light it faces (Michael, 2026-11-26). Hands stay polished.
SATIN = make_metal("Satin", tuple(0.78 * c for c in STYLE["metal"]), 0.30)
ACCENT = (make_metal("Accent", STYLE["accent"], 0.12) if ARGS.style == "opaline"
          else make_lacquer("Accent", STYLE["accent"]))
# Where a tell-tale's colour means something (the thermometer: red high, blue low),
# it is the same in every style.
LACQUER = {"red": (0.55, 0.03, 0.02), "blue": (0.02, 0.07, 0.42)}
TELL_MAT = {k: make_lacquer(f"Tell_{k}", LACQUER[c]) for k, c in SPEC.get("tell_colours", {}).items()}
DIAL = make_dial("Dial", STYLE["dial"], STYLE["ink"], STYLE["dial_kind"])
SUB = make_dial("Subdial", STYLE["sub"], STYLE["sub_ink"], "azurage")
GLASS = make_glass("Crystal")

# Dial, flange and bezel.
disc("Dial", DIAL_R, 0.0, DIAL)
lathe("Flange", [(DIAL_R - 0.05, 0.0), (DIAL_R + 0.25, 0.0), (DIAL_R + 0.25, 1.05)], DIAL, smooth=None)
lathe("Bezel", [(DIAL_R + 0.25, 0.9), (DIAL_R + 0.25, 1.15),          # inner wall
                (DIAL_R + 0.60, 1.55), (DIAL_R + 1.10, 1.95),            # polished inner slope
                (DIAL_R + 1.25, 2.05), (DIAL_R + 3.10, 2.10),            # brushed flat top
                (DIAL_R + 3.45, 1.95), (DIAL_R + 3.75, 1.40),            # rounded outer edge
                (DIAL_R + 3.90, 0.40), (DIAL_R + 3.90, -1.0)], SATIN)
top = lathe("BezelTop", [(DIAL_R + 1.25, 2.051), (DIAL_R + 3.10, 2.101)], SATIN, smooth=None)

# Subdial, with a satin ring around it (not on the compass).
if HAS_SUB:
    disc("Subdial", SUB_R, 0.012, SUB, centre=SUB_C)
    lathe("SubRing", [(SUB_R - 0.02, 0.012), (SUB_R + 0.12, 0.03), (SUB_R + 0.12, 0.05)], SATIN,
          loc=(SUB_C[0], SUB_C[1], 0.0), segs=128)

# Applied markers along the main scale: short at every step, long at the majors,
# doubled where the spec says (the barometer's 30).
mk_spec = SPEC["markers"]
lo, hi = SPEC["range"]
for i, v in enumerate(main_values(SPEC, mk_spec["minor"])):
    deg = main_deg(SPEC, v)
    major = abs(v / mk_spec["major"] - round(v / mk_spec["major"])) < 1e-6
    offsets = [-0.42, 0.42] if v in mk_spec["double"] else [0.0]
    r0 = 11.9 if major else 12.9
    w = 0.32 if major else 0.22
    if ARGS.size == "small":
        w *= 1.35
    for k, off in enumerate(offsets):
        st = [(r0, w), (r0 + w, w), (14.7 - w, w), (14.7, w)]
        mk = ridged(f"Marker_{i}_{k}", st, 0.22, 0.12, SATIN, rot_z=-deg, wall=0.22)
        if off:
            # Shift sideways, across the marker's own direction.
            a = math.radians(deg)
            mk.location = Vector((off * math.cos(a), -off * math.sin(a), 0.0)) * S

# Hands. Lowest the tell-tale (accent tip), then the main hand, then the cap.
bold = 1.4 if ARGS.size == "small" else 1.0
TELL_SHAPE = [(-2.4, 0.16 * bold), (0.0, 0.26 * bold), (11.0, 0.13 * bold), (11.0, 0.42 * bold), (12.9, 0.0)]
if HAS_TELL2:
    ridged("TellTale2", TELL_SHAPE, 0.60, 0.06, TELL_MAT.get("tell2", ACCENT),
           rot_z=-main_deg(SPEC, VALUES["tell2"]), wall=0.05)
ridged("TellTale", TELL_SHAPE, 0.70, 0.06, TELL_MAT.get("tell", ACCENT),
       rot_z=-main_deg(SPEC, VALUES["tell"]), wall=0.05)
lathe("TellHub", [(0.0, 0.56), (0.62, 0.56), (0.62, 0.76), (0.0, 0.78)], SATIN if TELL_MAT else ACCENT, segs=64)
ridged("MainHand", [(-2.7, 0.0), (-2.4, 0.34 * bold), (-1.0, 0.42 * bold), (0.0, 0.62 * bold), (1.6, 0.68 * bold),
                    (11.4, 0.34 * bold), (14.3, 0.0)], 0.95, 0.16, METAL, rot_z=-main_deg(SPEC, VALUES["main"]), wall=0.06)
lathe("Cap", [(0.0, 0.92), (0.82, 0.92), (0.82, 1.04), (0.55, 1.18), (0.0, 1.22)], METAL, segs=64)
if HAS_SUB:
    ridged("SubHand", [(-0.9, 0.14 * bold), (0.0, 0.2 * bold), (3.0, 0.1 * bold), (3.6, 0.0)], 0.22, 0.06, METAL,
           loc=(SUB_C[0], SUB_C[1], 0.0), rot_z=-sub_deg(SPEC, VALUES["sub"]), wall=0.05)
    lathe("SubHub", [(0.0, 0.18), (0.38, 0.18), (0.38, 0.30), (0.0, 0.34)], METAL,
          loc=(SUB_C[0], SUB_C[1], 0.0), segs=48)

if not ARGS.no_glass:
    lathe("Crystal", [(0.0, 1.30), (DIAL_R + 0.3, 1.30), (DIAL_R + 0.3, 1.80), (DIAL_R - 0.2, 1.88),
                      (0.0, 1.92)], GLASS, smooth=30.0)

# ---- Lights: a product-photography studio --------------------------------------
world = bpy.data.worlds.new("Studio")
world.use_nodes = True
scene.world = world
wn = world.node_tree
wn.nodes.clear()
w_out = wn.nodes.new("ShaderNodeOutputWorld")
env = wn.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(STUDIO_ENV)
bg = wn.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.35
wn.links.new(env.outputs["Color"], bg.inputs["Color"])
wn.links.new(bg.outputs[0], w_out.inputs["Surface"])


def area(name, size, loc, target, energy, color=(1.0, 0.98, 0.95), shape="RECTANGLE"):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = shape
    data.size, data.size_y = size[0] * S, size[1] * S
    data.energy = energy
    data.color = color
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.location = Vector(loc) * S
    direction = Vector(target) * S - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    return ob


# A broad soft box high to the upper left: the main light, and the sheen on the dial.
area("SoftBox", (120.0, 160.0), (-70.0, 90.0, 160.0), (0.0, 0.0, 0.0), 3.5)
# Two strips low at the sides: they draw the bright edges along facets and the bezel.
area("StripL", (14.0, 140.0), (-95.0, -10.0, 45.0), (0.0, 0.0, 0.0), 0.8)
area("StripR", (14.0, 140.0), (95.0, 20.0, 45.0), (0.0, 0.0, 0.0), 0.6, color=(0.95, 0.97, 1.0))
# A white card overhead, out of the camera's sight: flat polished metal shows it.
# (No overhead card: the flat dial mirrored it as a white wash.)

# ---- Camera: straight on, orthographic, so the layers line up on the page ------
cam_data = bpy.data.cameras.new("Camera")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2 * FRAME_R * S
cam_data.clip_start = 0.001
cam_data.clip_end = 1.0
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
cam.location = Vector((0.0, 0.0, 300.0)) * S
scene.camera = cam

scene.render.engine = "CYCLES"
scene.render.resolution_x = scene.render.resolution_y = ARGS.res
scene.render.film_transparent = True
scene.cycles.samples = ARGS.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 12
scene.cycles.glossy_bounces = 8
scene.cycles.transmission_bounces = 8
scene.view_settings.exposure = ARGS.exposure if ARGS.exposure is not None else STYLE["exposure"]
for attr, value in (("view_transform", "AgX"), ("look", "AgX - Medium High Contrast")):
    try:
        setattr(scene.view_settings, attr, value)
    except TypeError as err:
        print("colour management:", err)
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX"
except (TypeError, AttributeError) as err:
    print("GPU setup failed, rendering on CPU:", err)

if ARGS.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(ARGS.save))
if ARGS.layers:
    # The page's layers. The dial without hands; then each hand alone, pointing
    # to twelve, everything else held out (still lit and reflected, not seen).
    out = os.path.abspath(ARGS.layers)
    os.makedirs(out, exist_ok=True)
    groups = {"main": ("MainHand", "Cap"), "tell": ("TellTale", "TellHub")}
    if HAS_TELL2:
        groups["tell2"] = ("TellTale2",)
    if HAS_SUB:
        groups["sub"] = ("SubHand", "SubHub")
    hands = {n for names in groups.values() for n in names}
    # The crystal stays in the dial layer: its faint veil is what lifts a dark
    # dial from flat black to charcoal and shows the brushing (Michael,
    # 2026-11-26). Strictly it lies above the hands; the difference is unseen.
    crystal = scene.objects.get("Crystal")

    def render_to(name):
        scene.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)

    for ob in scene.objects:
        if ob.name in hands:
            ob.hide_render = True
    render_to("base")
    if crystal is not None:
        crystal.hide_render = True          # a held-out crystal would cut the hands away
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name not in hands:
            ob.is_holdout = True
    for layer, names in groups.items():
        for ob in scene.objects:
            if ob.name in hands:
                ob.hide_render = ob.name not in names
                ob.rotation_euler.z = 0.0
        render_to(layer)
    print("layers in", out)
if ARGS.render:
    scene.render.filepath = os.path.abspath(ARGS.render)
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)
