"""Scene / material / primitive / light / camera helpers for bpy."""
import math, os
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INK = (0.035, 0.02, 0.025)


def srgb(h):
    if isinstance(h, (tuple, list)):
        return tuple(h[:3])
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


# ----------------------------------------------------------------- scene ----
_mats = {}


def new_scene(cfg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = cfg["width"], cfg["height"]
    r.resolution_percentage = 100
    r.fps = cfg["fps"]
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 12
    r.dither_intensity = 1.0
    c = sc.cycles
    c.device = "CPU"
    c.samples = cfg["samples"]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.015
    c.adaptive_min_samples = 16
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 5
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.transmission_bounces = 6
    c.transparent_max_bounces = 10
    c.sample_clamp_indirect = 8.0
    c.film_exposure = 1.0
    c.use_light_tree = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.use_persistent_data = False
    return sc


def mat(key, color, rough=0.7, metal=0.0, emit=0.0, emit_color=None, alpha=1.0,
        bump=0.0, bump_scale=10.0, spec=0.35, trans=0.0, ior=1.45, coat=0.0):
    k = (key, str(color), rough, metal, emit, alpha, bump, trans)
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    inp = bsdf.inputs

    def put(names, v):
        for n in (names if isinstance(names, (list, tuple)) else [names]):
            if n in inp:
                inp[n].default_value = v
                return

    c = srgb(color)
    put("Base Color", (*c, 1))
    put("Roughness", rough)
    put("Metallic", metal)
    put(["Specular IOR Level", "Specular"], spec)
    put("IOR", ior)
    put("Alpha", alpha)
    put(["Transmission Weight", "Transmission"], trans)
    put(["Coat Weight", "Clearcoat"], coat)
    if emit > 0:
        put(["Emission Color", "Emission"], (*srgb(emit_color or color), 1))
        put("Emission Strength", emit)
    if alpha < 1:
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    if bump > 0:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = bump_scale
        tex.inputs["Detail"].default_value = 4
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _mats[k] = m
    return m


def ink_mat():
    return mat("ink", INK, rough=0.9, spec=0.05)


def _outline_mat(color=INK):
    k = ("outline", str(color))
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new("outline")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mix = nt.nodes.new("ShaderNodeMixShader")
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em.inputs["Color"].default_value = (*srgb(color), 1)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])    # shell face seen from its front (= far side of the hull) -> ink
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])        # shell face seen from behind (= near side) -> invisible
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    _mats[k] = m
    return m


def outline(obj, t=0.03, color=INK):
    """Ink outline via an explicit inverted hull: a copy of the mesh pushed out along its
    normals with flipped faces, shown only where it is seen from behind (the silhouette rim)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    for v in bm.verts:
        v.co = v.co + v.normal * t
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(obj.name + "_ink")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(_outline_mat(color))
    sh = bpy.data.objects.new(obj.name + "_ink", me)
    bpy.context.scene.collection.objects.link(sh)
    sh.parent = obj
    sh.visible_shadow = False
    sh.visible_diffuse = False
    sh.visible_glossy = False
    sh.visible_transmission = False
    sh.visible_volume_scatter = False
    return sh


# ------------------------------------------------------------ primitives ----
def _finish(name, bm, loc, rot, m, parent, smooth_faces=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth_faces is None:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    else:
        me.polygons.foreach_set("use_smooth", smooth_faces(me))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot)
    if m is not None:
        me.materials.append(m)
    if parent is not None:
        ob.parent = parent
    return ob


def _scale_bm(bm, sc):
    if tuple(sc) != (1, 1, 1):
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*sc, 1)), verts=bm.verts)


def sphere(name, r=1.0, sc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, seg=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(seg // 2, 6), radius=r)
    _scale_bm(bm, sc)
    return _finish(name, bm, loc, rot, m, parent)


def box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, bevel=0.0, flat=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    _scale_bm(bm, size)
    ob = _finish(name, bm, loc, rot, m, parent, smooth_faces=(lambda me: [False] * len(me.polygons)))
    if bevel > 0:
        b = ob.modifiers.new("bev", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
    return ob


def cyl(name, r=0.5, h=1.0, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, seg=24, r2=None, sc=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=(r if r2 is None else r2), depth=h)
    _scale_bm(bm, sc)
    return _finish(name, bm, loc, rot, m, parent,
                   smooth_faces=(lambda me: [abs(p.normal.z) < 0.9 for p in me.polygons]))


def torus(name, R=1.0, r=0.1, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, seg=40, rseg=12, sc=(1, 1, 1)):
    bm = bmesh.new()
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        verts.append(ring)
    for i in range(seg):
        for j in range(rseg):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rseg], verts[i][(j + 1) % rseg]))
    _scale_bm(bm, sc)
    return _finish(name, bm, loc, rot, m, parent)


def mesh_poly(name, pts, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, thick=0.0):
    """Flat polygon in the XZ plane (normal -Y). pts are (x,z) CCW as seen from the front (-Y)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    if thick:
        res = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        vs2 = [v for v in res["geom"] if isinstance(v, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=vs2, vec=(0, thick, 0))
    return _finish(name, bm, loc, rot, m, parent, smooth_faces=(lambda me: [False] * len(me.polygons)))


def circle_pts(r, seg=32, cx=0, cz=0, sx=1, sz=1):
    return [(cx + math.cos(2 * math.pi * i / seg) * r * sx, cz + math.sin(2 * math.pi * i / seg) * r * sz) for i in range(seg)]


def ribbon_pts(path, w):
    """Thick polyline (list of (x,z)) -> polygon outline points (CCW)."""
    left, right = [], []
    n = len(path)
    for i, (x, z) in enumerate(path):
        if i == 0:
            dx, dz = path[1][0] - x, path[1][1] - z
        elif i == n - 1:
            dx, dz = x - path[i - 1][0], z - path[i - 1][1]
        else:
            dx, dz = path[i + 1][0] - path[i - 1][0], path[i + 1][1] - path[i - 1][1]
        L = math.hypot(dx, dz) or 1
        nx, nz = -dz / L, dx / L
        left.append((x + nx * w / 2, z + nz * w / 2))
        right.append((x - nx * w / 2, z - nz * w / 2))
    return right + left[::-1]


def arc_path(r, a0, a1, n=14, sx=1.0, sz=1.0):
    return [(math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * sx, math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r * sz) for i in range(n + 1)]


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot)
    if parent is not None:
        ob.parent = parent
    return ob


def text3d(name, body, size=1.0, extrude=0.08, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), m=None,
           align="CENTER", parent=None, bevel=0.015):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.align_x = align
    cu.align_y = "CENTER"
    fp = os.path.join(ROOT, "fonts", "ArchivoBlack-Regular.ttf")
    if os.path.exists(fp):
        cu.font = bpy.data.fonts.load(fp)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot)
    if m is not None:
        cu.materials.append(m)
    if parent is not None:
        ob.parent = parent
    return ob


def shade_smooth_obj(ob):
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))


# ---------------------------------------------------------------- placing ----
def stick(ob, a, b, r):
    """Place a unit cylinder (radius 1, depth 1, along Z) between local points a and b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = max(d.length, 1e-4)
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    up = "Y" if abs(d.normalized().y) < 0.95 else "X"
    ob.rotation_quaternion = d.to_track_quat("Z", up)
    ob.scale = (r, r, L)


def look_quat(pos, target, roll=0.0):
    q = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    return q


# ---------------------------------------------------------------- camera ----
def camera(lens=32, name="cam"):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.05, 2000
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    ob.rotation_mode = "QUATERNION"
    return ob


def aim(cam, pos, target, lens=None, roll=0.0, fstop=None, focus=None):
    cam.location = Vector(pos)
    cam.rotation_quaternion = look_quat(pos, target, roll)
    if lens:
        cam.data.lens = lens
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = focus or (Vector(target) - Vector(pos)).length


# ---------------------------------------------------------------- lights ----
def _lt(name, kind, energy, color, loc, target, **kw):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = srgb(color)[:3] if not isinstance(color, str) else srgb(color)
    ld.use_shadow = True
    for k, v in kw.items():
        setattr(ld, k, v)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_mode = "QUATERNION"
    if target is not None:
        ob.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    return ob


def area(name, loc, target, size, energy, color="#ffffff", shape="RECTANGLE", spread=None):
    kw = dict(shape=shape, size=size)
    if shape == "RECTANGLE":
        kw["size_y"] = size
    if spread is not None:
        kw["spread"] = math.radians(spread)
    return _lt(name, "AREA", energy, color, loc, target, **kw)


def sun(name, direction_from, target, strength, color="#ffffff", angle=3.0):
    ld = _lt(name, "SUN", strength, color, direction_from, target, angle=math.radians(angle))
    return ld


def point(name, loc, energy, color="#ffffff", radius=0.2):
    return _lt(name, "POINT", energy, color, loc, None, shadow_soft_size=radius)


def spot(name, loc, target, energy, color="#ffffff", angle=45, blend=0.4, radius=0.1):
    return _lt(name, "SPOT", energy, color, loc, target, spot_size=math.radians(angle), spot_blend=blend, shadow_soft_size=radius)


# ----------------------------------------------------------------- world ----
def world_gradient(top, horizon, bottom=None, strength=1.0, power=0.6):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nrm = nt.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.15
    mr.inputs["From Max"].default_value = 0.95
    mr.clamp = True
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"
    pw.inputs[1].default_value = power
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*srgb(bottom or horizon), 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*srgb(top), 1)
    e = cr.elements.new(0.22)
    e.color = (*srgb(horizon), 1)
    nt.links.new(tc.outputs["Object"], nrm.inputs[0])
    nt.links.new(nrm.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def ground(name="ground", size=400, z=0.0, m=None):
    return box(name, (size, size, 0.2), loc=(0, 0, z - 0.1), m=m)


def beam(name, loc, target, length, r_top, r_bot, color="#ffffff", strength=0.6, alpha=0.12):
    """Fake volumetric light shaft: translucent emissive cone."""
    d = Vector(target) - Vector(loc)
    ob = cyl(name, r=r_bot, h=length, r2=r_top, seg=40)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em.inputs["Color"].default_value = (*srgb(color), 1)
    em.inputs["Strength"].default_value = strength
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    ob.data.materials.append(m)
    ob.location = Vector(loc) + d.normalized() * length / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    ob.visible_shadow = False
    return ob
