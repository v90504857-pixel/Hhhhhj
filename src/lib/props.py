"""Procedural props: ships, subs, cans, bottles, cash, flags, paper, podium bars ..."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
from . import gfx, util
from .gfx import mat, srgb

PI = math.pi


def _hull(name, L, W, H, loc, rot, m, parent=None, bow=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= L; v.co.y *= W; v.co.z *= H
        if v.co.z < 0:
            v.co.y *= 0.55                      # V-shaped bottom
        if v.co.x > 0:                          # pointed bow
            v.co.y *= 0.0 if bow == 0 else bow
            if v.co.z > 0:
                v.co.z += H * 0.12
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = Vector(loc), Euler(rot)
    me.materials.append(m)
    if parent: ob.parent = parent
    return ob


def submarine(name, loc=(0, 0, 0), yaw=0.0, L=11.0, color="#7388a0", stripe="#b32d2a", parent=None, sink=0.35, ink=True):
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    hull = mat("subhull" + color, color, rough=0.55, spec=0.35)
    red = mat("substripe", stripe, rough=0.5)
    body = gfx.sphere(name + "_h", 1.0, (L / 2, L * 0.085, L * 0.085), (0, 0, 0.45 * 0), m=hull, parent=root, seg=36)
    if ink: gfx.outline(body, 0.05)
    tw = gfx.box(name + "_tw", (L * 0.16, L * 0.07, L * 0.12), (L * 0.05, 0, L * 0.095), m=hull, parent=root, bevel=0.08)
    if ink: gfx.outline(tw, 0.04)
    gfx.cyl(name + "_pr", 0.05, L * 0.12, (L * 0.07, 0, L * 0.19), m=hull, parent=root, seg=8)
    gfx.cyl(name + "_pr2", 0.05, 0.4, (L * 0.07 - 0.15, 0, L * 0.245), (0, PI / 2, 0), m=hull, parent=root, seg=8)
    gfx.box(name + "_fin", (L * 0.1, 0.06, L * 0.1), (-L * 0.46, 0, 0.0), m=hull, parent=root, bevel=0.02)
    gfx.box(name + "_fin2", (L * 0.1, L * 0.2, 0.06), (-L * 0.46, 0, 0.0), m=hull, parent=root, bevel=0.02)
    gfx.torus(name + "_st", L * 0.075, 0.05, (L * 0.30, 0, 0), (0, PI / 2, 0), m=red, parent=root, seg=24, rseg=6)
    root.location.z = loc[2] - sink * L * 0.085 * 0 
    return root


def warship(name, kind="cruiser", loc=(0, 0, 0), yaw=0.0, parent=None, grey="#7e8b98", ink=True):
    P = dict(cruiser=(24, 3.6, 2.0, 2, 3), frigate=(17, 2.6, 1.5, 1, 2), destroyer=(14, 2.2, 1.3, 1, 2))[kind]
    L, W, H, nf, nt = P
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    g = mat("shipgrey" + grey, grey, rough=0.55, spec=0.35)
    dk = mat("shipdeck", "#5d6b78", rough=0.6)
    red = mat("shipred", "#a3302e", rough=0.5)
    hull = _hull(name + "_hull", L, W, H, (0, 0, H * 0.1), (0, 0, 0), g, root)
    if ink: gfx.outline(hull, 0.07)
    gfx.box(name + "_wl", (L * 0.97, W * 1.02, 0.18), (-0.1, 0, -H * 0.3), m=red, parent=root)
    gfx.box(name + "_deck", (L * 0.7, W * 0.8, 0.1), (-L * 0.08, 0, H * 0.58), m=dk, parent=root)
    bridge = gfx.box(name + "_br", (L * 0.16, W * 0.62, H * 0.9), (L * 0.1, 0, H * 1.05), m=g, parent=root, bevel=0.06)
    if ink: gfx.outline(bridge, 0.04)
    gfx.box(name + "_br2", (L * 0.09, W * 0.5, H * 0.5), (L * 0.1, 0, H * 1.7), m=g, parent=root, bevel=0.05)
    gfx.cyl(name + "_mast", 0.06, H * 2.0, (L * 0.1, 0, H * 2.6), m=dk, parent=root, seg=8)
    gfx.box(name + "_rad", (0.1, W * 0.7, 0.08), (L * 0.1, 0, H * 3.0), m=dk, parent=root)
    for i in range(nf):
        f = gfx.cyl(name + f"_f{i}", W * 0.2, H * 1.0, (-L * (0.06 + 0.12 * i) - 0.3, 0, H * 1.1), (0, 0, 0), m=dk, parent=root, seg=20, r2=W * 0.17)
        if ink: gfx.outline(f, 0.035)
        gfx.cyl(name + f"_fb{i}", W * 0.205, 0.12, (-L * (0.06 + 0.12 * i) - 0.3, 0, H * 1.5), m=red, parent=root, seg=20)
    xs = [L * 0.30, -L * 0.28, -L * 0.40][:nt]
    for i, x in enumerate(xs):
        gfx.cyl(name + f"_t{i}", W * 0.2, 0.32, (x, 0, H * 0.75), m=g, parent=root, seg=18)
        gfx.cyl(name + f"_g{i}", 0.055, W * 0.55, (x + W * 0.28, 0, H * 0.82), (0, PI / 2, 0), m=dk, parent=root, seg=8)
    flag = gfx.box(name + "_flag", (0.02, 0.9, 0.55), (-L * 0.45, 0, H * 1.3), m=mat("sovflag", "#cf2027", rough=0.7), parent=root)
    gfx.cyl(name + "_fp", 0.03, 1.4, (-L * 0.45, 0, H * 1.0), m=dk, parent=root, seg=6)
    return root


def can(name, loc=(0, 0, 0), s=1.0, parent=None, rot=(0, 0, 0)):
    root = gfx.empty(name, loc, rot, parent)
    blue = mat("canblue", "#0b4fc2", rough=0.28, metal=0.5, spec=0.6)
    red = mat("canred", "#e0222c", rough=0.3, metal=0.4)
    white = mat("canwhite", "#f4f6ff", rough=0.3, metal=0.3)
    alu = mat("canalu", "#c9ced6", rough=0.25, metal=0.9)
    b = gfx.cyl(name + "_b", 0.42 * s, 1.1 * s, (0, 0, 0.55 * s), m=blue, parent=root, seg=36)
    gfx.outline(b, 0.03 * s)
    gfx.cyl(name + "_top", 0.34 * s, 0.07 * s, (0, 0, 1.12 * s), m=alu, parent=root, seg=36)
    # generic round emblem: white disc, red top half (no wordmark)
    ring = gfx.mesh_poly(name + "_em", gfx.circle_pts(0.2 * s, 28), (0, -0.425 * s, 0.62 * s), m=white, parent=root)
    top = [(math.cos(math.radians(a_)) * 0.2 * s, math.sin(math.radians(a_)) * 0.2 * s) for a_ in range(0, 181, 10)]
    gfx.mesh_poly(name + "_emr", top, (0, -0.429 * s, 0.62 * s), m=red, parent=root)
    wave = gfx.ribbon_pts([(-0.2 * s + 0.4 * s * i / 12, 0.045 * s * math.sin(i / 12 * 2 * PI)) for i in range(13)], 0.035 * s)
    gfx.mesh_poly(name + "_emw", wave, (0, -0.433 * s, 0.62 * s), m=white, parent=root)
    ringb = gfx.mesh_poly(name + "_emb", gfx.circle_pts(0.215 * s, 28), (0, -0.421 * s, 0.62 * s), m=blue, parent=root)
    return root


def bottle(name, loc=(0, 0, 0), s=1.0, parent=None, rot=(0, 0, 0), liquid=True):
    root = gfx.empty(name, loc, rot, parent)
    glass = mat("glassbottle", "#e8f6ff", rough=0.05, trans=1.0, ior=1.45, spec=0.5)
    cap = mat("bottlecap", "#d8d8dc", rough=0.3, metal=0.9)
    lab = mat("bottlelabel", "#f2efe6", rough=0.7)
    red = mat("bottlered", "#c8262d", rough=0.6)
    gfx.cyl(name + "_b", 0.2 * s, 0.7 * s, (0, 0, 0.35 * s), m=glass, parent=root, seg=24)
    gfx.cyl(name + "_n", 0.07 * s, 0.38 * s, (0, 0, 0.88 * s), m=glass, parent=root, seg=18, r2=0.09 * s)
    gfx.cyl(name + "_c", 0.075 * s, 0.1 * s, (0, 0, 1.12 * s), m=cap, parent=root, seg=18)
    gfx.cyl(name + "_l", 0.205 * s, 0.3 * s, (0, 0, 0.3 * s), m=lab, parent=root, seg=24)
    gfx.cyl(name + "_lr", 0.207 * s, 0.07 * s, (0, 0, 0.3 * s), m=red, parent=root, seg=24)
    return root


def crate(name, loc=(0, 0, 0), yaw=0.0, parent=None, s=1.0, bottles=6, wood="#b07a45"):
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    w = mat("wood" + wood, wood, rough=0.8, bump=0.25, bump_scale=30)
    w2 = mat("wooddark", "#8a5a30", rough=0.85)
    gfx.box(name + "_base", (1.6 * s, 1.1 * s, 0.1 * s), (0, 0, 0.05 * s), m=w2, parent=root)
    for sx in (-1, 1):
        gfx.box(name + "_e", (0.1 * s, 1.1 * s, 0.55 * s), (sx * 0.75 * s, 0, 0.3 * s), m=w, parent=root, bevel=0.01)
    for sy in (-1, 1):
        gfx.box(name + "_s", (1.6 * s, 0.1 * s, 0.55 * s), (0, sy * 0.5 * s, 0.3 * s), m=w, parent=root, bevel=0.01)
    k = 0
    for i in range(3):
        for j in range(2):
            if k < bottles:
                bottle(name + f"_bt{k}", ((-0.45 + i * 0.45) * s, (-0.25 + j * 0.5) * s, 0.1 * s), 0.8 * s, root)
            k += 1
    return root


def bill(name, loc, rot=(0, 0, 0), color="#bf2f3b", parent=None, size=(0.9, 0.42, 0.012), mark=True):
    b = gfx.box(name, size, loc, rot, m=mat("bill" + color, color, rough=0.7), parent=parent)
    if mark:
        gfx.box(name + "_m", (size[0] * 0.55, size[1] * 0.55, 0.004), (0, 0, size[2] * 0.5 + 0.002), m=mat("billmark", "#f2e9d0", rough=0.8), parent=b)
    return b


def stack(name, loc, n=6, color="#bf2f3b", parent=None, yaw=0.0):
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    for i in range(n):
        bill(name + f"_{i}", (0.02 * ((i * 7) % 3 - 1), 0.015 * ((i * 5) % 3 - 1), 0.016 * i + 0.01), (0, 0, 0.05 * ((i * 3) % 5 - 2)), color, root)
    return root


def star_pts(R, r, n=5, rot=90):
    pts = []
    for i in range(n * 2):
        rr = R if i % 2 == 0 else r
        a = math.radians(rot + i * 180 / n)
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return pts


def flag(name, kind, loc=(0, 0, 0), yaw=0.0, parent=None, s=1.0):
    """Flag on a pole. Cloth faces -Y (local). kind: 'ussr' | 'usa'."""
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    pole = mat("pole", "#cfd3d8", rough=0.3, metal=0.9)
    gfx.cyl(name + "_p", 0.05 * s, 5.0 * s, (0, 0, 2.5 * s), m=pole, parent=root, seg=10)
    cl = gfx.empty(name + "_cloth", (0, 0, 4.1 * s), parent=root)
    W, H = 2.2 * s, 1.4 * s
    if kind == "ussr":
        gfx.box(name + "_f", (W, 0.04 * s, H), (W / 2, 0, 0), m=mat("redflag", "#d3202a", rough=0.7), parent=cl)
        gfx.mesh_poly(name + "_s", star_pts(0.32 * s, 0.13 * s), (0.5 * s, -0.03 * s, 0.22 * s),
                      m=mat("flagstar", "#f5c518", rough=0.4, emit=0.2), parent=cl)
    else:
        for i in range(7):
            c = "#c8202c" if i % 2 == 0 else "#f6f6f6"
            gfx.box(name + f"_st{i}", (W, 0.04 * s, H / 7), (W / 2, 0, H / 2 - (i + 0.5) * H / 7), m=mat("usstripe" + c, c, rough=0.7), parent=cl)
        gfx.box(name + "_cn", (W * 0.42, 0.05 * s, H * 4 / 7), (W * 0.21, -0.005 * s, H / 2 - H * 2 / 7), m=mat("uscanton", "#1f3c88", rough=0.7), parent=cl)
        for i in range(3):
            for j in range(4):
                gfx.sphere(name + "_d", 0.045 * s, (1, 0.3, 1), (W * (0.08 + 0.12 * i), -0.04 * s, H * (0.38 - 0.11 * j)), m=mat("usdot", "#ffffff", rough=0.6), parent=cl, seg=8)
    return root


def paper(name, loc=(0, 0, 0), rot=(0, 0, 0), size=(1.5, 1.95), parent=None, kind="subs", color="#fbf8ee"):
    """Sheet of paper (faces -Y). kind: subs | contract | blank | list"""
    root = gfx.empty(name, loc, rot, parent)
    w, h = size
    sheet = gfx.box(name + "_sh", (w, 0.025, h), m=mat("paper" + color, color, rough=0.9, spec=0.1), parent=root)
    gfx.outline(sheet, 0.012)
    ink = gfx.ink_mat()
    grey = mat("paperline", "#9aa0aa", rough=0.9)
    if kind == "subs":
        for r in range(3):
            for c in range(3):
                x, z = (c - 1) * w * 0.28, (1 - r) * h * 0.27 + h * 0.05
                gfx.sphere(name + "_sb", 0.12, (1.8, 0.2, 0.55), (x, -0.02, z), m=ink, parent=root, seg=12)
                gfx.box(name + "_tw", (0.07, 0.02, 0.07), (x + 0.03, -0.022, z + 0.06), m=ink, parent=root)
        for r in range(2):
            gfx.box(name + "_ln", (w * 0.7, 0.01, 0.03), (0, -0.015, -h * 0.38 + r * 0.09), m=grey, parent=root)
    elif kind == "list":
        for r in range(7):
            gfx.box(name + "_ln", (w * 0.65, 0.01, 0.035), (0.05, -0.015, h * 0.36 - r * 0.2), m=grey, parent=root)
            gfx.sphere(name + "_bl", 0.035, (1, 0.3, 1), (-w * 0.38, -0.016, h * 0.36 - r * 0.2), m=ink, parent=root, seg=8)
    elif kind == "contract":
        gfx.box(name + "_hd", (w * 0.7, 0.01, 0.08), (0, -0.015, h * 0.42), m=ink, parent=root)
        for r in range(8):
            gfx.box(name + "_ln", (w * 0.8 * (1 - 0.15 * (r % 3 == 2)), 0.01, 0.035), (0, -0.015, h * 0.24 - r * 0.15), m=grey, parent=root)
        gfx.box(name + "_sg", (w * 0.3, 0.01, 0.025), (-w * 0.2, -0.015, -h * 0.4), m=ink, parent=root)
        gfx.sphere(name + "_stamp", 0.2, (1, 0.12, 1), (w * 0.25, -0.02, -h * 0.35), m=mat("stampred", "#d62732", rough=0.6, emit=0.1), parent=root, seg=24)
    return root


def bars_podium(name, loc, values, hl_index, labels=None, parent=None, base=0.95, spacing=1.15, unit=0.28):
    """Row of bars; bar hl_index is highlighted blue. Returns (root, bars)."""
    root = gfx.empty(name, loc, parent=parent)
    bars = []
    n = len(values)
    grey = mat("barg", "#8c9bb0", rough=0.5)
    blue = mat("barblue", "#1161e0", rough=0.35, emit=0.15)
    for i, v in enumerate(values):
        h = max(v * unit, 0.2)
        x = (i - (n - 1) / 2) * spacing
        b = gfx.box(name + f"_b{i}", (base, base, h), (x, 0, h / 2), m=(blue if i == hl_index else grey), parent=root, bevel=0.04)
        gfx.outline(b, 0.035)
        bars.append(b)
    return root, bars


def crane(name, loc, yaw=0.0, parent=None, h=11.0, reach=9.0):
    root = gfx.empty(name, loc, (0, 0, yaw), parent)
    y = mat("craney", "#f0b323", rough=0.5)
    dk = mat("cranedk", "#3a3f48", rough=0.6)
    gfx.box(name + "_base", (2.2, 2.2, 0.8), (0, 0, 0.4), m=dk, parent=root, bevel=0.05)
    mast = gfx.box(name + "_mast", (0.9, 0.9, h), (0, 0, h / 2), m=y, parent=root, bevel=0.05)
    gfx.outline(mast, 0.04)
    jib = gfx.box(name + "_jib", (reach, 0.7, 0.7), (reach / 2 - 1.2, 0, h), m=y, parent=root, bevel=0.05)
    gfx.outline(jib, 0.04)
    gfx.box(name + "_cw", (2.0, 1.0, 1.0), (-2.4, 0, h - 0.2), m=dk, parent=root, bevel=0.05)
    return root


def scrap_pile(name, loc, n=30, parent=None, seed=3):
    import random
    rnd = random.Random(seed)
    root = gfx.empty(name, loc, parent=parent)
    cols = ["#6e7681", "#8a5b3a", "#59626d", "#a36a42", "#7c8793"]
    for i in range(n):
        r = rnd.random()
        sz = (0.5 + rnd.random() * 1.6, 0.4 + rnd.random() * 0.9, 0.12 + rnd.random() * 0.4)
        x, y = rnd.gauss(0, 1.5), rnd.gauss(0, 1.1)
        z = 0.15 + max(0, 1.4 - (x * x + y * y) * 0.28) * rnd.random()
        gfx.box(name + f"_s{i}", sz, (x, y, z), (rnd.random() * 0.6, rnd.random() * 0.6, rnd.random() * 6.28),
                m=mat("scrap" + str(i % 5), cols[i % 5], rough=0.7, metal=0.4), parent=root, bevel=0.02)
    return root


def coin(name, loc, r=0.28, parent=None, rot=(PI / 2, 0, 0)):
    return gfx.cyl(name, r, 0.07, loc, rot, m=mat("coin", "#f5c518", rough=0.25, metal=1.0), parent=parent, seg=24)


def barrel(name, loc, parent=None, s=1.0, color="#9a6a3c"):
    b = gfx.cyl(name, 0.55 * s, 1.1 * s, (loc[0], loc[1], loc[2] + 0.55 * s), m=mat("barrel" + color, color, rough=0.7, bump=0.2, bump_scale=30), parent=parent, seg=20)
    gfx.outline(b, 0.03)
    return b


def planks(name, loc, size, parent=None, color="#a8743f", n=None, gap=0.04, plank_w=0.9):
    """Wooden deck / pier built from individual planks (long axis = x)."""
    root = gfx.empty(name, loc, parent=parent)
    L, W = size
    n = n or int(W / plank_w)
    for i in range(n):
        c = color if i % 2 == 0 else "#97663a"
        gfx.box(name + f"_p{i}", (L, plank_w - gap, 0.18), (0, -W / 2 + (i + 0.5) * W / n, -0.09), m=mat("plank" + c, c, rough=0.8, bump=0.2, bump_scale=40), parent=root)
    return root


def water(size=400, z=0.0, color="#1d6fa5", rough=0.12):
    m = mat("water" + color, color, rough=rough, spec=0.8, bump=0.0, trans=0.0)
    ob = gfx.box("water", (size, size, 0.3), (0, 0, z - 0.15), m=m)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.noise_dimensions = "4D"
    tex.inputs["Scale"].default_value = 0.9
    tex.inputs["Detail"].default_value = 3
    tex.inputs["Roughness"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 3.0)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    ob["_wtex"] = tex.name
    ob.data.materials[0].node_tree.nodes[tex.name].inputs["W"].default_value = 0.0
    return ob


def water_time(ob, t):
    ob.data.materials[0].node_tree.nodes[ob["_wtex"]].inputs["W"].default_value = t * 0.35


def heart(name, loc, size=1.0, color="#ff2a4d", parent=None, rot=(0, 0, 0)):
    pts = []
    for i in range(40):
        a = 2 * PI * i / 40
        x = 16 * math.sin(a) ** 3
        z = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((x * size / 34, z * size / 34))
    return gfx.mesh_poly(name, pts, loc, rot, m=mat("heartm" + color, color, rough=0.4, emit=0.8), parent=parent, thick=0.05 * size)


def ship_wheel(name, loc, rot=(PI / 2, 0, 0), parent=None, s=1.0):
    root = gfx.empty(name, loc, rot, parent)
    w = mat("wheelwood", "#8a5a2b", rough=0.6, spec=0.4)
    gfx.torus(name + "_r", 1.0 * s, 0.09 * s, (0, 0, 0), m=w, parent=root, seg=40, rseg=8)
    for i in range(8):
        a = i * PI / 4
        gfx.cyl(name + f"_s{i}", 0.05 * s, 2.5 * s, (0, 0, 0), (PI / 2, 0, a), m=w, parent=root, seg=8)
    gfx.sphere(name + "_hub", 0.22 * s, m=mat("wheelhub", "#c8a24a", rough=0.3, metal=0.9), parent=root, seg=16)
    return root


def ballistic(p0, v, t, g=22.0, floor=0.0, slide=0.25):
    """Pure function of time: position of a thrown/falling object that lands on z=floor. -> (pos, tau, landed)"""
    t = max(0.0, t)
    vz = v[2]
    disc = vz * vz + 2 * g * (p0[2] - floor)
    tl = (vz + math.sqrt(max(disc, 0.0))) / g
    tt = min(t, tl)
    pos = Vector((p0[0] + v[0] * tt, p0[1] + v[1] * tt, p0[2] + vz * tt - 0.5 * g * tt * tt))
    if t > tl:
        k = 1 - math.exp(-(t - tl) * 5.0)
        pos.x += v[0] * slide * k * 0.4
        pos.y += v[1] * slide * k * 0.4
        pos.z = floor
    return pos, tt, t > tl
