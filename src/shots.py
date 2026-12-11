"""The 11 shots of the film. Each shot fn(ctx) builds its own set and returns update(t_local_seconds)."""
import math
import bpy
from mathutils import Vector, Euler
from lib import gfx, util, chars, props
from lib.util import K, S, wob, lerp, smooth, pulse, path, yaw_to, ease_out, back_out
from lib.gfx import mat

PI = math.pi
V = Vector
C = chars.Char
# extra arm presets
C.ARMS["back"] = lambda s: (V((s * 1.0, 0.95, 0.15)), V((s * 0.3, 0.0, -1.0)))
C.ARMS["sweep"] = lambda s: (V((s * 1.3, 0.4, 0.55)), V((s * 0.3, 0.0, -1.0)))
C.ARMS["flex"] = lambda s: (V((s * 0.85, -0.35, 0.85)), V((s * 0.6, 0.9, 0.2)))
C.ARMS["fist"] = lambda s: (V((s * 0.55, -0.6, 0.3)), V((s * 0.8, 0.5, -0.3)))
C.ARMS["down"] = lambda s: (V((s * 0.3, -0.2, -1.38)), V((s * 0.7, 0.3, 0.0)))


def A(a, b, f, side):
    """Blend two arm presets (by name or (target,pole)) -> pose spec."""
    s = 1 if side == "R" else -1
    oa, pa = C.ARMS[a](s) if isinstance(a, str) else a
    ob, pb = C.ARMS[b](s) if isinstance(b, str) else b
    return (oa.lerp(ob, f), pa.lerp(pb, f))


def shake(t, amp=0.03, f=1.3, seed=0.0):
    return V((wob(t, f, seed), wob(t, f * 1.13, seed + 3), wob(t, f * 0.87, seed + 7))) * amp


def set_cam(cam, t, keys, shake_amp=0.025, lens_extra=0.0, seed=0.0):
    p = path(t, keys)
    pos = V(p[0:3]) + shake(t, shake_amp, 1.1, seed)
    tgt = V(p[3:6]) + shake(t, shake_amp * 0.5, 0.9, seed + 11)
    gfx.aim(cam, pos, tgt, lens=p[6] + lens_extra, roll=(p[7] if len(p) > 7 else 0.0))


def key_lights(key, fill, rim=None, tgt=(0, 0, 2.5)):
    gfx.area("key", key[0], tgt, key[1], key[2], key[3])
    gfx.area("fill", fill[0], tgt, fill[1], fill[2], fill[3])
    if rim:
        gfx.area("rim", rim[0], tgt, rim[1], rim[2], rim[3])


# ------------------------------------------------------------------ sets ----
def build_harbor(nsubs=4, sea="#1a5d92"):
    gfx.world_gradient("#2a3f8c", "#ffb27a", "#ffb27a", strength=1.15, power=0.55)
    w = props.water(color=sea)
    wood = "#a8743f"
    pier = props.planks("pier", (0, 0, 0.5), (26, 12), color=wood, n=13)
    pier.location = (0, 0, 0.5)
    for sx in (-12.5, 12.5):
        for sy in (-5.5, 5.5):
            gfx.cyl("post", 0.35, 3.2, (sx, sy, -0.6), m=mat("post", "#6b4528", rough=0.9), seg=12)
    gfx.box("pierbase", (26, 12, 1.4), (0, 0, -0.45), m=mat("pierbase", "#59402b", rough=0.9))
    subs = []
    for i in range(nsubs):
        for sx in (-6.2, 6.2):
            y = 11 + i * 13.5 + (3 if sx > 0 else 0)
            s = props.submarine(f"sub{i}{int(sx > 0)}", (sx, y, -0.15), PI / 2, L=11.5)
            subs.append(s)
    # distant haze ships
    for sx in (-30, 34):
        props.warship("farship", "cruiser", (sx, 70, 0), PI / 2)
    return w, subs


def sunset_lights(back=True):
    if back:
        gfx.sun("sunset", (-14, 55, 10), (0, 0, 2), 4.5, "#ffb06a", 2.0)
    gfx.area("key", (-6, -9, 7), (0, 0, 3), 7, 1500, "#ffe0bd")
    gfx.area("fill", (8, -7, 3), (0, 0, 3), 7, 420, "#92b0ff")


# ---------------------------------------------------------------- shot 1 ----
def shot_intro(ctx):
    sc = ctx.sc
    w, subs = build_harbor(4)
    sunset_lights()
    ex = C("exec", "exec", (0, 0, 0.5), 0.0, torso_color="#1b3f94")
    # "1989" sign
    gfx.box("signpost", (0.25, 0.25, 4.2), (-2.5, 2.6, 2.6), m=mat("signpost", "#5b3d25", rough=0.9))
    board = gfx.box("board", (3.3, 0.28, 1.4), (-2.5, 2.4, 4.4), m=mat("board", "#e9d9a8", rough=0.8), bevel=0.05)
    gfx.outline(board, 0.05)
    txt = gfx.text3d("y1989", "1989", 0.95, 0.12, (-2.5, 2.2, 4.4), m=mat("signtext", "#c0272d", rough=0.5))
    cam = gfx.camera(36)
    tw = ctx.tw
    can = props.can("can", (0, 0, 0), 0.8)

    def update(t):
        pop = back_out((t - tw(1) + 0.15) / 0.35)
        txt.scale = (pop, pop, pop)
        props.water_time(w, t)
        pt = tw(5)
        g = smooth((t - (pt - 0.1)) / 0.35)
        ex.pose(face=S(t, [(0, "smug"), (pt, "grin"), (tw(8), "smirk")]),
                look=(0.5 * wob(t, 0.4), 0.2), armR="hold", armL=A("hip", "back", g, "L"),
                head=(10 * wob(t, 0.3) + (-14 * g), -4, 0), lean=(0, 0), t=t)
        # can in his right hand
        hp = ex.hand_world("R")
        can.location = hp + V((0.0, -0.02, -0.45))
        can.rotation_euler = (0, 0, 0)
        set_cam(cam, t, [(0, (1.6, -6.6, 2.4, 0, 0, 3.7, 38)),
                         (tw(5) - 0.3, (0.4, -9.2, 3.6, 0, 3.0, 3.4, 31)),
                         (ctx.dur, (-0.6, -11.8, 4.8, 0, 12, 2.6, 27))], 0.02)
    return update


# ---------------------------------------------------------------- shot 2 ----
def shot_paper(ctx):
    w, subs = build_harbor(3)
    sunset_lights()
    ex = C("exec", "exec", (0, 0, 0.5), 0.0, torso_color="#1b3f94")
    pap = props.paper("paper", (0, 0, 0), size=(1.6, 2.1), kind="subs")
    cam = gfx.camera(40)
    tw = ctx.tw
    fall_t = tw(11) - 0.05

    def update(t):
        props.water_time(w, t + 5)
        g = smooth((t - 0.0) / 0.4)
        flick = smooth((t - fall_t) / 0.18)
        face = S(t, [(0, "smug"), (tw(10), "smirk"), (tw(11), "grin")])
        raise_ = A("down", V((0.0, 0.0, 0.0)) and ("hold"), 1.0, "R") if False else None
        ex.pose(face=face, look=(0.4, 0.0), armR=A("rest", "hold", smooth(t / 0.3), "R"), armL="hip",
                head=(wob(t, 0.5) * 6, -3 + 6 * smooth((t - tw(11)) / 0.3), 0), t=t)
        hp = ex.hand_world("R")
        if flick < 0.001:
            pap.location = hp + V((0.0, -0.5, 0.45))
            pap.rotation_euler = (0, math.radians(8) * wob(t, 0.8), math.radians(-6))
        else:                                      # flicked away, tumbles down
            f = max(0.0, t - fall_t)
            pap.location = hp + V((0.5 * f * 2.2, -0.5 - 0.7 * f * 2, 0.45 - 4.2 * f * f + 0.9 * f))
            pap.rotation_euler = (f * 5.0, f * 3.0, math.radians(-6) + f * 4.0)
        set_cam(cam, t, [(0, (0.5, -6.2, 3.9, 0, 0, 4.0, 40)), (ctx.dur, (-0.1, -4.9, 4.0, 0, 0, 4.1, 38))], 0.025, seed=2)
    return update




def room(wall="#7a1f1f", floor="#6b4a30", star=True, dark=0.0):
    gfx.world_gradient("#2a1414", "#5a2a22", "#2a1414", strength=0.55)
    gfx.box("floor", (60, 40, 0.3), (0, 8, -0.15), m=mat("roomfloor" + floor, floor, rough=0.55, spec=0.4, bump=0.05, bump_scale=30))
    gfx.box("wall", (60, 0.4, 20), (0, 8, 10), m=mat("roomwall" + wall, wall, rough=0.85))
    if star:
        gfx.mesh_poly("bigstar", props.star_pts(3.0, 1.2), (0, 7.7, 8.0), m=mat("wallstar", "#f2c230", rough=0.4, emit=0.35))
    for sx in (-6.5, 6.5):
        gfx.box("pillar", (1.2, 1.2, 14), (sx, 7.3, 7), m=mat("pillar", "#5d1818", rough=0.8), bevel=0.05)
    gfx.box("skirt", (60, 0.5, 1.0), (0, 7.6, 0.5), m=mat("skirt", "#3b2a1c", rough=0.7))


# ---------------------------------------------------------------- shot 3 ----
def shot_money(ctx):
    room()
    gfx.area("key", (-5, -8, 8), (0, 0, 3), 8, 1900, "#ffd7a3")
    gfx.area("fill", (7, -6, 4), (0, 0, 3), 8, 600, "#ff9a7a")
    gfx.area("rim", (0, 12, 9), (0, 0, 3), 8, 900, "#ffcf8a")
    sp, ep = V((-2.4, 0, 0)), V((2.7, 0.6, 0))
    sov = C("sov", "soviet", sp, yaw_to(sp, (1.5, -6)), torso_color="#5a6a45")
    ex = C("exec", "exec", ep, yaw_to(ep, (-1.0, -6)), torso_color="#1b3f94")
    can = props.can("can", (0, 0, 0), 0.8)
    rub = props.stack("rubles", (0, 0, 0), 8, "#c4363f")
    X1 = gfx.box("x1", (1.6, 0.08, 0.28), m=mat("xred", "#ff2030", rough=0.4, emit=0.9))
    X2 = gfx.box("x2", (1.6, 0.08, 0.28), m=mat("xred", "#ff2030", rough=0.4, emit=0.9))
    X1.rotation_euler = (0, math.radians(35), 0); X2.rotation_euler = (0, math.radians(-35), 0)
    hearts = [props.heart(f"h{i}", (0, 0, 0), 0.8) for i in range(4)]
    flying = [props.bill(f"fb{i}", (0, 0, -50), (0, 0, 0), "#c4363f") for i in range(6)]
    cam = gfx.camera(32)
    tw = ctx.tw

    def update(t):
        love = pulse(t, 0, tw(17) - 0.05, 0.1)
        tb = tw(17)
        gb = smooth((t - tb) / 0.3)
        gw = smooth((t - tw(21)) / 0.2)
        face = S(t, [(0, "love"), (tb, "worry"), (tw(21), "sad")])
        sov.pose(face=face, armR=A("hold", "up", gb, "R"), armL=A("hold", "rest", gb, "L"),
                 head=(0, 4 * love, 4 * wob(t, 0.6)), lean=(-5 * (1 - gb), 0), t=t)
        ex.pose(face=S(t, [(0, "smirk"), (tw(21), "bored"), (tw(22), "smug")]),
                armR=A("hip", "stop", smooth((t - tw(20)) / 0.3), "R"), armL="hip",
                head=(math.sin(t * 6.0) * 10 * smooth((t - tw(21)) / 0.2) * (1 - smooth((t - tw(22)) / 0.5)), 0, 0), t=t)
        # can: hugged, then dropped aside
        hp = (sov.hand_world("R") + sov.hand_world("L")) / 2
        can.location = hp + V((0, -0.05, -0.55))
        can.hide_render = False
        can.scale = (1, 1, 1) if gb < 0.5 else (1, 1, 1)
        for o in can.children_recursive:
            o.hide_render = gb > 0.5
        # rubles in raised hand
        r_hand = sov.hand_world("R")
        rub.location = r_hand + V((0.0, -0.1, 0.12))
        rub.scale = (1.2, 1.2, 1.2)
        rub.rotation_euler = (0, 0, 0)
        for o in rub.children_recursive:
            o.hide_render = gb < 0.5
        xs = back_out((t - tw(21) + 0.05) / 0.25) if gw > 0 else 0.0
        for o in (X1, X2):
            o.location = rub.location + V((0, -0.55, 0.25))
            o.scale = (xs, xs, xs)
        for i, h in enumerate(hearts):
            lt = (t * 0.9 + i * 0.27) % 1.1
            h.location = sov.head_world() + V((math.sin(lt * 5 + i) * 0.5 - 0.1 + i * 0.25 - 0.4, -0.7, 1.0 + lt * 1.8))
            sc_ = love * smooth(lt / 0.2) * (1 - smooth((lt - 0.8) / 0.3))
            h.scale = (sc_, sc_, sc_)
        for i, b in enumerate(flying):
            tt = t - tw(21) - i * 0.07
            if tt < 0:
                b.location = (0, 0, -50)
                continue
            pos, tau, landed = props.ballistic(r_hand + V((0, -0.2, 0.2)), V((0.4 + i * 0.35, -0.5, 3.0 + (i % 3))), tt, g=6.0, floor=0.08, slide=0.0)
            b.location = pos
            b.rotation_euler = (tau * 3.0, tau * 2.0, tau * 4.0)
        set_cam(cam, t, [(0, (-1.8, -10.8, 3.5, -0.3, 0, 2.7, 33)), (ctx.dur, (1.6, -9.4, 3.3, 0.1, 0, 2.7, 31))], 0.02, seed=4)
    return update


# ---------------------------------------------------------------- shot 4 ----
def shot_vodka(ctx):
    w, _ = build_harbor(0)
    sunset_lights()
    gfx.area("kicker", (-9, -6, 6), (-6, 0, 3), 6, 900, "#ffb06a")
    sp, ep = V((-7.2, 0, 0.5)), V((7.4, 0, 0.5))
    sov = C("sov", "soviet", sp, yaw_to(sp, (-3, -6)), torso_color="#5a6a45")
    ex = C("exec", "exec", ep, yaw_to(ep, (3, -6)), torso_color="#1b3f94")
    props.flag("ussr", "ussr", (-11.5, 2.5, 0.5), 0.0, s=1.0)
    props.flag("usa", "usa", (11.5, 2.5, 0.5), PI, s=1.0)
    belt = gfx.box("belt", (12.5, 1.5, 0.32), (0, 0, 1.55), m=mat("belt", "#2f353d", rough=0.7), bevel=0.05)
    gfx.outline(belt, 0.04)
    for x in (-5.5, 0, 5.5):
        gfx.box("leg", (0.3, 1.2, 1.4), (x, 0, 0.85), m=mat("beltleg", "#59626d", rough=0.5, metal=0.5))
    bots = [props.bottle(f"bt{i}", (0, 0, 0), 1.0) for i in range(9)]
    cr = props.crate("crate", (-7.2, 1.4, 0.5), 0.0, bottles=6)
    bills = [props.bill(f"usd{i}", (0, 0, -50), color="#3f9a55") for i in range(10)]
    cam = gfx.camera(32)
    tw = ctx.tw
    dur = ctx.dur

    def update(t):
        props.water_time(w, t + 9)
        sov.pose(face="grin" if t > tw(26) else "smirk", armR=A("hold", "present", smooth((t - 0.2) / 0.4), "R"), armL="hip",
                 head=(0, 0, 5 * wob(t, 0.8)), t=t)
        sold = tw(29)
        ex.pose(face=S(t, [(0, "smug"), (sold, "love"), (tw(32) - 0.2, "grin")]),
                armR=A("hip", "cheer", smooth((t - tw(31)) / 0.3), "R"), armL=A("hold", "sweep", smooth((t - 0.3) / 0.5), "L"), t=t)
        for i, b in enumerate(bots):
            x = -5.6 + ((i * 1.3 + 2.4 * t) % 11.7)
            b.location = (x, 0, 1.71)
            e = smooth((x + 5.6) / 0.8) * (1 - smooth((x - 5.0) / 0.8))
            b.scale = (e, e, e)
        for i, b in enumerate(bills):
            tt = t - sold - i * 0.09
            if tt < 0 or tt > 1.8:
                b.location = (0, 0, -50)
                continue
            b.location = ex.head_world() + V((math.sin(i * 2.3) * 1.2 - 0.6 + tt * (-0.8 + 0.3 * (i % 4)), -0.4, -1.8 + tt * 3.8 - 0.9 * tt * tt))
            b.rotation_euler = (tt * 2.5 + i, tt * 1.7, i)
        set_cam(cam, t, [(0, (-6.8, -10.0, 3.0, -5.4, 0, 2.6, 32)), (dur * 0.5, (0, -9.5, 3.2, 0, 0, 2.6, 32)),
                         (dur, (6.0, -9.6, 3.4, 5.2, 0, 2.8, 31))], 0.025, seed=5)
    return update


# ---------------------------------------------------------------- shot 5 ----
def shot_enough(ctx):
    gfx.world_gradient("#17234f", "#b87a68", "#b87a68", strength=0.85, power=0.55)
    w = props.water(color="#173e63")
    pier = props.planks("pier", (0, 0, 0.5), (26, 12), color="#8a6338", n=13)
    gfx.box("pierbase", (26, 12, 1.4), (0, 0, -0.45), m=mat("pierbase", "#59402b", rough=0.9))
    for sx in (-7, 8):
        props.barrel("barrel", (sx, 3.5, 0.5))
    gfx.sun("dusk", (-12, 40, 7), (0, 0, 2), 2.2, "#ff9a70", 3)
    gfx.area("key", (-4, -8, 6), (0, 0, 3), 7, 1100, "#ffd2b0")
    gfx.area("fill", (7, -6, 3), (0, 0, 3), 7, 380, "#7f9cff")
    sp, ep = V((-2.0, 0, 0.5)), V((2.2, 0.5, 0.5))
    sov = C("sov", "soviet", sp, yaw_to(sp, (0, -6)), torso_color="#5a6a45")
    ex = C("exec", "exec", ep, yaw_to(ep, (-1, -6)), torso_color="#1b3f94")
    bt = props.bottle("emptybottle", (0, 0, 0), 1.0)
    crt = props.crate("crate", (-0.2, -2.6, 0.5), 0.2, bottles=1)
    drop = gfx.sphere("drop", 0.07, (1, 1, 1.4), m=mat("drop", "#dff3ff", rough=0.05, trans=1.0), seg=10)
    yr = gfx.text3d("y1989b", "1989", 1.6, 0.14, (0.0, 3.6, 7.2), m=mat("yr", "#f2c230", rough=0.4, emit=0.25))
    cam = gfx.camera(34)
    tw = ctx.tw

    def update(t):
        props.water_time(w, t + 20)
        pp = back_out((t - tw(34) + 0.2) / 0.35)
        yr.scale = (pp, pp, pp)
        shake_ = math.sin(t * 22) * 0.2 * pulse(t, tw(36), tw(38), 0.1)
        sov.pose(face=S(t, [(0, "neutral"), (tw(36), "worry"), (tw(38), "sad")]),
                 armR=A("hold", "up", smooth((t - 0.15) / 0.4), "R"), armL="hip", lean=(-4, 0), head=(0, 3, 0), t=t)
        ex.pose(face=S(t, [(0, "bored"), (tw(37), "angry")]), armR="cross", armL="cross",
                head=(0, 0, 0), step=(t * 6.0, 0.08, 0.12) if t > 0.3 else None, t=t)
        hp = sov.hand_world("R")
        bt.location = hp + V(shake_ * 0.5, 0.0, 0.5) if False else hp + V((shake_ * 0.5, 0, 0.55))
        bt.rotation_euler = (PI, 0, 0)
        lt = t - tw(36) - 0.2
        if lt > 0:
            pos, tau, _ = props.ballistic(hp + V((0, 0, 0.3)), V((0, 0, 0)), lt, g=14.0, floor=0.5, slide=0)
            drop.location = pos
        else:
            drop.location = (0, 0, -50)
        set_cam(cam, t, [(0, (0.3, -8.4, 2.1, 0, 0, 3.2, 34)), (ctx.dur, (0.7, -6.4, 2.8, 0.1, 0, 3.4, 32, math.radians(-3)))], 0.03, seed=6)
    return update


# ---------------------------------------------------------------- shot 6 ----
def shot_fleet(ctx):
    gfx.world_gradient("#27408f", "#ffb98a", "#ffb98a", strength=1.2, power=0.55)
    w = props.water(color="#1b6aa3")
    gfx.sun("sun", (-40, -45, 28), (0, 0, 0), 4.0, "#ffd9a8", 2.5)
    gfx.sun("back", (30, 60, 12), (0, 0, 0), 1.5, "#ff9a6a", 4)
    gfx.box("pier", (16, 9, 1.5), (-33, -6, -0.2), m=mat("pierbase", "#59402b", rough=0.9))
    gfx.box("pierdeck", (16, 9, 0.2), (-33, -6, 0.6), m=mat("pdeck", "#a8743f", rough=0.8, bump=0.2, bump_scale=40))
    sp = V((-31.0, -6, 0.7))
    sov = C("sov", "soviet", sp, yaw_to(sp, (-24, -16)), torso_color="#5a6a45")
    subs = []
    for i in range(17):
        x = -26 + i * 3.25
        subs.append(props.submarine(f"sub{i}", (x, 1.5 + (i % 2) * 1.0, -0.12), PI / 2 + math.radians(((i * 37) % 11) - 5), L=9.5))
    cru = props.warship("cruiser", "cruiser", (46, 3, 0.1), math.radians(-8))
    fri = props.warship("frigate", "frigate", (76, 3, 0.1), math.radians(5))
    des = props.warship("destroyer", "destroyer", (100, 3, 0.1), math.radians(-6))
    n17 = gfx.text3d("n17", "17", 3.6, 0.3, (-14, -2, 7.5), m=mat("n17", "#e5242c", rough=0.4, emit=0.3))
    cam = gfx.camera(30)
    tw = ctx.tw
    # camera path keyed to the spoken words
    keys = [
        (0.0, (-27.5, -13.0, 3.6, -31.0, -6, 3.7, 34)),
        (tw(44), (-27.0, -14.0, 3.3, -30.0, -6, 3.5, 32)),
        (tw(45) + 0.15, (-22.0, -17.0, 2.6, -14.0, 0, 2.2, 30)),
        (tw(47), (4.0, -17.0, 2.8, 14.0, 0, 2.0, 30)),
        (tw(49), (34.0, -30.0, 5.0, 46.0, 3, 3.0, 27)),
        (tw(51), (66.0, -30.0, 5.0, 76.0, 3, 3.0, 27)),
        (tw(54), (90.0, -29.0, 4.6, 100.0, 3, 2.8, 27)),
        (ctx.dur, (96.0, -28.0, 4.4, 102.0, 3, 2.8, 27)),
    ]

    def update(t):
        props.water_time(w, t + 30)
        g = pulse(t, 0.0, tw(45), 0.2)
        sov.pose(face=S(t, [(0, "smug"), (tw(43), "grin")]), armR=A("hip", "sweep", smooth((t - tw(41)) / 0.4), "R"),
                 armL="hip", head=(-10, 0, 0), t=t)
        pp = back_out((t - tw(45) + 0.1) / 0.3)
        n17.scale = (pp, pp, pp)
        n17.rotation_euler = (PI / 2, 0, math.radians(wob(t, 0.5) * 3))
        set_cam(cam, t, keys, 0.03, seed=8)
        # subs bob gently
        for i, s_ in enumerate(subs):
            s_.location.z = -0.12 + 0.04 * math.sin(t * 1.6 + i)
    return update


# ---------------------------------------------------------------- shot 7 ----
def shot_ranking(ctx):
    gfx.world_gradient("#0d1b3d", "#1f4d7a", "#0d1b3d", strength=0.9, power=0.7)
    gfx.box("stage", (80, 40, 0.3), (0, 6, -0.15), m=mat("stage", "#14284a", rough=0.18, spec=0.8))
    for i in range(-8, 9):
        gfx.box("gridl", (0.05, 40, 0.02), (i * 2.5, 6, 0.005), m=mat("grid", "#2e6aa8", rough=0.4, emit=0.5))
    vals = [71, 58, 48, 34, 30, 19, 17, 17]
    hts = [v * 0.085 for v in vals]
    xs = [i * 2.0 for i in range(8)]
    grey = mat("barg", "#8fa1b8", rough=0.45, spec=0.5)
    blue = mat("barblue", "#1d6bf0", rough=0.3, emit=0.25)
    bars = []
    for i in range(8):
        b = gfx.box(f"bar{i}", (1.45, 1.45, 1.0), (xs[i], 0, 0.5), m=(blue if i == 7 else grey), bevel=0.05)
        gfx.outline(b, 0.05)
        bars.append(b)
        if i < 7:
            lab = gfx.text3d(f"rank{i}", str(i + 1), 0.7, 0.05, (xs[i], -0.76, 0.5), m=mat("ranktxt", "#10213f", rough=0.5))
            bars[-1]["lab"] = lab.name
    lab_in = gfx.text3d("lin", "INDIA", 0.3, 0.04, (xs[6], -0.76, 0.45), m=mat("ltxt", "#10213f", rough=0.5))
    lab_pe = gfx.text3d("lpe", "PEPSI", 0.3, 0.04, (xs[7], -0.76, 0.45), m=mat("ltxt2", "#ffffff", rough=0.5))
    seventh = gfx.text3d("t7", "7TH", 1.5, 0.2, (xs[6] + 1.0, -0.4, 4.6), m=mat("t7", "#ffd23a", rough=0.35, emit=0.4))
    gfx.area("key", (xs[6] - 4, -8, 9), (xs[6], 0, 2), 8, 2200, "#fff0dc")
    gfx.area("fill", (xs[6] + 6, -7, 4), (xs[6], 0, 2), 8, 700, "#6f9bff")
    gfx.area("rim", (xs[6], 8, 8), (xs[6], 0, 2), 8, 800, "#4aa8ff")
    ep = V((xs[7], 0, 0))
    ex = C("exec", "exec", ep, yaw_to(ep, (xs[7] - 2, -8)), torso_color="#1b3f94")
    cam = gfx.camera(30)
    tw = ctx.tw

    def update(t):
        for i, b in enumerate(bars):
            if i < 7:
                h = hts[i]
            else:
                h = max(0.01, hts[i] * ease_out((t - tw(58) + 0.05) / 0.5))
            b.scale = (1, 1, h)
            b.location = (xs[i], 0, 0.5 * h)
        for i in range(7):
            ob = bpy.data.objects[f"rank{i}"]
            ob.location = (xs[i], -0.74, hts[i] * 0.55)
        lab_in.location = (xs[6], -0.74, hts[6] * 0.45)
        pe_h = max(0.01, hts[7] * ease_out((t - tw(58) + 0.05) / 0.5))
        lab_pe.location = (xs[7], -0.74, pe_h * 0.45)
        lab_pe.scale = (1, 1, 1) if pe_h > 0.8 else (0, 0, 0)
        lab_pe.scale = (min(1, pe_h / 1.2),) * 3
        s7 = back_out((t - tw(62) + 0.05) / 0.35)
        seventh.scale = (s7, s7, s7)
        seventh.rotation_euler = (PI / 2, 0, math.radians(-4 + wob(t, 0.6) * 2))
        jump = max(0.0, pe_h)
        ex.root.location = (xs[7], 0, pe_h)
        up = smooth((t - tw(58)) / 0.4)
        ex.pose(face=S(t, [(0, "neutral"), (tw(58), "smug"), (tw(62), "grin")]), armR=A("hip", "flex", smooth((t - tw(62)) / 0.3), "R"),
                armL=A("hip", "flex", smooth((t - tw(62)) / 0.3), "L"), head=(8, 0, 0), t=t)
        set_cam(cam, t, [(0, (xs[1] + 0.5, -10.5, 5.2, xs[1] + 1.0, 0, 3.4, 32)),
                         (tw(58), (xs[5] - 1.0, -10.8, 3.6, xs[5], 0, 2.3, 30)),
                         (tw(62), (xs[6] + 1.2, -9.4, 3.9, xs[6] + 0.6, 0, 2.7, 30)),
                         (ctx.dur, (xs[7] - 0.2, -8.3, 4.2, xs[7] - 0.4, 0, 3.2, 29))], 0.02, seed=9)
    return update


# ---------------------------------------------------------------- shot 8 ----
def shot_navy(ctx):
    gfx.world_gradient("#2a3f8c", "#ffb27a", "#ffb27a", strength=1.1, power=0.55)
    w = props.water(color="#1a5d92")
    deck = props.planks("deck", (0, 0, 0.5), (22, 12), color="#b07a45", n=13)
    gfx.box("bulwark", (22, 0.4, 1.4), (0, 6.0, 1.2), m=mat("bulwark", "#2d6f6a", rough=0.7), bevel=0.05)
    gfx.cyl("mast", 0.4, 14, (-3.5, 3.5, 7.5), m=mat("mast", "#b88b4a", rough=0.8), seg=16)
    props.ship_wheel("wheel", (3.3, 1.2, 3.0), (PI / 2, 0, 0), s=1.3)
    gfx.box("wheelpost", (0.3, 0.3, 2.4), (3.3, 1.35, 1.7), m=mat("wp", "#6b4528", rough=0.8))
    gfx.sun("sunset", (-14, 40, 9), (0, 0, 2), 4.5, "#ffb06a", 2.0)
    gfx.area("key", (-5, -8, 7), (0, 0, 3), 7, 1500, "#ffe0bd")
    gfx.area("fill", (8, -7, 3), (0, 0, 3), 7, 420, "#92b0ff")
    ex = C("exec", "exec", (0, 0, 0.5), 0.0, torso_color="#1b3f94")
    navy = gfx.mat("capnavy", "#17224f", rough=0.6)
    hat = gfx.empty("hat", (0, 0, 0))
    wh = mat("capwhite", "#f3f1ea", rough=0.7)
    top = gfx.cyl("captop", 0.62, 0.36, (0, 0, 0.3), m=wh, parent=hat, seg=36, r2=0.7)
    gfx.outline(top, 0.025)
    gfx.cyl("capb", 0.62, 0.12, (0, 0, 0.08), m=navy, parent=hat, seg=36)
    gfx.box("brim", (0.8, 0.5, 0.05), (0, -0.52, 0.05), (math.radians(-10), 0, 0), m=navy, parent=hat, bevel=0.02)
    gfx.sphere("badge", 0.09, loc=(0, -0.64, 0.25), m=mat("capgold", "#f2c230", rough=0.3, metal=0.8), parent=hat, seg=12)
    cam = gfx.camera(38)
    tw = ctx.tw
    tt = tw(67)

    def update(t):
        props.water_time(w, t + 40)
        thrown = t >= tt
        face = S(t, [(0, "worry"), (tw(66) + 0.1, "think"), (tt, "angry")])
        ex.pose(face=face, armR=A("face", "up", smooth((t - tt + 0.25) / 0.2), "R"), armL=A("hip", "stop", smooth((t - tw(69)) / 0.3), "L"),
                head=(0, -2 + 6 * smooth((t - tt) / 0.3), wob(t, 0.5) * 3), lean=(3 * smooth((t - tt) / 0.2), 0), t=t)
        hw = ex.head_world()
        if not thrown:
            hat.location = hw + V((0, 0, 0.55 * 1.0 - 0.05))
            hat.rotation_euler = (math.radians(-4), math.radians(8 * wob(t, 0.7)), math.radians(-12))
        else:
            f = t - tt
            pos, tau, landed = props.ballistic(hw + V((0, 0, 0.5)), V((3.6, -1.0, 6.5)), f, g=20.0, floor=-0.1, slide=0.0)
            hat.location = pos
            hat.rotation_euler = (tau * 4.0, 0.3, tau * 6.0)
        set_cam(cam, t, [(0, (0.4, -4.8, 4.5, 0, 0, 4.0, 40, math.radians(2.5))), (ctx.dur, (0.0, -4.3, 4.2, 0.2, 0, 4.0, 37, 0.0))], 0.02, seed=3)
    return update


# ---------------------------------------------------------------- shot 9 ----
def shot_scrap(ctx):
    gfx.world_gradient("#2c3f80", "#ff9d63", "#ff9d63", strength=1.0, power=0.55)
    gfx.box("yard", (160, 100, 0.3), (0, 20, -0.15), m=mat("yard", "#7a6a55", rough=0.95, bump=0.2, bump_scale=15))
    gfx.sun("sun", (-30, 40, 14), (0, 0, 0), 4.2, "#ffa75e", 2.5)
    gfx.area("key", (-6, -10, 8), (0, 0, 3), 9, 2000, "#ffe2c0")
    gfx.area("fill", (9, -8, 4), (0, 0, 3), 9, 600, "#8caaff")
    ship = props.warship("ship", "frigate", (0, 5.0, 1.6), 0.0)
    parts = [o for o in ship.children if o.type == "MESH"]
    base = [(o.location.copy(), o.rotation_euler.copy()) for o in parts]
    import random
    rnd = random.Random(11)
    vel = [V((rnd.uniform(-3, 3), rnd.uniform(-2.5, 1.5), rnd.uniform(3, 9))) for _ in parts]
    dly = [rnd.uniform(0.0, 0.35) for _ in parts]
    spin = [V((rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-5, 5))) for _ in parts]
    props.crane("crane", (-13, 6, 0), math.radians(10), h=12, reach=14)
    pile = props.scrap_pile("pile", (7.0, 2.0, 0), 34)
    sparks = [gfx.sphere(f"sp{i}", 0.09, m=mat("spark", "#ffb347", rough=0.3, emit=12.0), seg=8) for i in range(18)]
    ep = V((-3.4, -3.0, 0.0))
    ex = C("exec", "exec", ep, yaw_to(ep, (0, -9)), torso_color="#1b3f94")
    coins = [props.coin(f"coin{i}", (0, 0, -50)) for i in range(14)]
    cam = gfx.camera(30)
    tw = ctx.tw
    tb = tw(72) - 0.02

    def update(t):
        f = t - tb
        for o, (p0, r0), v, d, sp_ in zip(parts, base, vel, dly, spin):
            if f <= d:
                continue
            wp0 = ship.location + p0
            pos, tau, landed = props.ballistic(wp0, v, f - d, g=20.0, floor=0.3, slide=0.2)
            o.location = pos - ship.location
            o.rotation_euler = (r0.x + sp_.x * tau * 0.4, r0.y + sp_.y * tau * 0.4, r0.z + sp_.z * tau * 0.4)
        for i, s_ in enumerate(sparks):
            lf = f - 0.02 * i
            if lf < 0 or lf > 0.9:
                s_.location = (0, 0, -50)
                continue
            pos, tau, _ = props.ballistic(V((random.Random(i).uniform(-3, 3), 5, 3)), V((math.cos(i * 1.9) * 5, math.sin(i * 2.7) * 2, 3 + (i % 5))), lf, g=16.0, floor=0.2, slide=0)
            s_.location = pos
            s_.scale = (1, 1, 1)
        for i, c in enumerate(coins):
            lf = f - 0.5 - i * 0.07
            if lf < 0:
                c.location = (0, 0, -50)
                continue
            pos, tau, landed = props.ballistic(V((-3.4 + math.sin(i * 2.1) * 1.8, -3.4, 7.0)), V((0, 0, 0)), lf, g=14.0, floor=0.2, slide=0)
            c.location = pos
            c.rotation_euler = (PI / 2 + tau * 2.0, tau * 3.0, 0)
        ex.pose(face=S(t, [(0, "smug"), (tb + 0.5, "grin")]), armR=A("hip", "cheer", smooth((t - tb - 0.3) / 0.3), "R"),
                armL=A("hip", "cheer", smooth((t - tb - 0.3) / 0.3), "L"), t=t)
        set_cam(cam, t, [(0, (-5.5, -14.0, 4.5, 0.5, 5, 3.0, 30)), (ctx.dur, (4.0, -13.0, 5.4, 1.0, 5, 3.0, 29))], 0.03, seed=2)
    return update


# --------------------------------------------------------------- shot 10 ----
def shot_collapse(ctx):
    gfx.world_gradient("#241a46", "#e9744f", "#e9744f", strength=0.95, power=0.5)
    gfx.box("plaza", (160, 100, 0.3), (0, 30, -0.15), m=mat("plaza", "#9a8f86", rough=0.9, bump=0.1, bump_scale=20))
    gfx.sun("sun", (-30, 50, 8), (0, 0, 0), 3.8, "#ff8f5a", 2.5)
    gfx.area("key", (-5, -10, 7), (0, 6, 4), 9, 1800, "#ffd6b0")
    gfx.area("fill", (8, -8, 3), (0, 6, 3), 9, 500, "#7a96ff")
    blocks, spec = [], []
    import random
    rnd = random.Random(5)
    z = 0.0
    hs = [2.2, 2.0, 1.8, 1.6, 1.4, 1.2]
    ws = [4.6, 4.1, 3.6, 3.1, 2.6, 2.1]
    cols = ["#b23a3a", "#a63232", "#992b2b", "#8f2727", "#852424", "#7a2020"]
    for i, (h, wd, c) in enumerate(zip(hs, ws, cols)):
        b = gfx.box(f"blk{i}", (wd, wd * 0.9, h), (0, 7, z + h / 2), m=mat("blk" + c, c, rough=0.75, bump=0.1, bump_scale=25), bevel=0.06)
        gfx.outline(b, 0.05)
        blocks.append(b)
        spec.append((V((0, 7, z + h / 2)), h, V((rnd.uniform(-3.5, 3.5), rnd.uniform(-2, 4.5), rnd.uniform(0.5, 3))), V((rnd.uniform(-2.5, 2.5), rnd.uniform(-2.5, 2.5), rnd.uniform(-2.5, 2.5)))))
        z += h
    spire = gfx.cyl("spire", 0.12, 2.2, (0, 7, z + 1.1), m=mat("spire", "#c8a24a", rough=0.3, metal=0.9), seg=10)
    star = gfx.mesh_poly("tstar", props.star_pts(0.9, 0.38), (0, 6.5, z + 2.2), m=mat("tstar", "#ffd23a", rough=0.3, emit=0.8))
    topz = z
    dust_m = mat("dust", "#e8dccf", rough=1.0, alpha=0.5)
    dust = [gfx.sphere(f"dust{i}", 1.0, m=dust_m, seg=14) for i in range(14)]
    sp = V((-3.6, -0.5, 0))
    sov = C("sov", "soviet", sp, yaw_to(sp, (1, -8)), torso_color="#5a6a45")
    y91 = gfx.text3d("y91", "1991", 2.4, 0.3, (0, -1.8, 8.4), m=mat("y91", "#ffd23a", rough=0.35, emit=0.5))
    cam = gfx.camera(24)
    tw = ctx.tw
    tc = tw(81) - 0.1

    def update(t):
        f = t - tc
        for i, (b, (p0, h, v, sv)) in enumerate(zip(blocks, spec)):
            d = (len(blocks) - 1 - i) * 0.0 + i * 0.05
            if f <= d:
                continue
            tt = f - d
            wob_ = 0.15 * math.sin(tt * 40) * (1 - smooth(tt / 0.3))
            pos, tau, landed = props.ballistic(p0, v * smooth(tt / 0.4), tt, g=16.0, floor=h * 0.45, slide=0.3)
            b.location = pos + V((wob_, 0, 0))
            b.rotation_euler = (sv.x * 0.25 * tau, sv.y * 0.25 * tau, sv.z * 0.25 * tau)
        k = max(0.0, f)
        topfall = props.ballistic(V((0, 7, topz + 1.1)), V((1.5, 2, 2)), k, g=16.0, floor=0.1, slide=0.2)[0]
        spire.location = topfall if f > 0 else V((0, 7, topz + 1.1))
        spire.rotation_euler = (0, math.radians(90) * smooth(k / 0.8), 0)
        star.location = (spire.location.x + 0.0, 6.5, spire.location.z + 1.1) if f <= 0 else V((topfall.x - 1.0, 5.0, max(topfall.z, 0.2) + 0.3))
        for i, dm in enumerate(dust):
            lf = f - 0.15 - i * 0.03
            if lf < 0:
                dm.location = (0, 0, -50)
                continue
            r = 0.7 + lf * 2.4
            dm.location = V((math.sin(i * 2.4) * (2 + lf * 3.0), 5 + math.cos(i * 1.7) * 2.5 - lf * 0.5, 0.6 + lf * 1.2 + (i % 3) * 0.5))
            dm.scale = (r, r, r * 0.8)
        dust_m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.0 if f < 0.15 else max(0.0, 0.55 * (1 - (f - 0.15) / 1.7))
        pp = back_out((t - tw(83) + 0.1) / 0.35)
        y91.scale = (pp, pp, pp)
        y91.rotation_euler = (PI / 2, 0, math.radians(wob(t, 0.5) * 2))
        sov.pose(face=S(t, [(0, "neutral"), (tc - 0.1, "scared"), (tw(83), "shock")]), armR=A("rest", "up", smooth((t - tc) / 0.2), "R"),
                 armL=A("rest", "up", smooth((t - tc) / 0.2), "L"), lean=(0, 0), head=(0, -8 * smooth((t - tc) / 0.2), 0), t=t)
        sh = 0.5 * math.exp(-max(0.0, f) * 2.2) * (1 if f > 0 else 0)
        set_cam(cam, t, [(0, (0.3, -11.5, 1.6, 0, 7, 5.2, 24)), (ctx.dur, (0.8, -9.2, 2.0, 0, 7, 4.2, 22))], 0.02 + sh, seed=1)
    return update


# --------------------------------------------------------------- shot 11 ----
def shot_deal(ctx):
    gfx.world_gradient("#10142e", "#2a3066", "#10142e", strength=0.7, power=0.7)
    left = gfx.box("floorL", (7.0, 20, 0.3), (-3.5, 4, -0.15), m=mat("fl", "#3b4263", rough=0.4, spec=0.5))
    right = gfx.box("floorR", (7.0, 20, 0.3), (3.5, 4, -0.15), m=mat("fl", "#3b4263", rough=0.4, spec=0.5))
    gfx.box("far", (60, 20, 0.3), (0, 24, -0.15), m=mat("fl", "#3b4263", rough=0.4, spec=0.5))
    gfx.box("pit", (6, 6, 0.1), (0, 0, -6.0), m=mat("pit", "#000000", rough=1.0))
    gfx.box("wall", (60, 0.4, 20), (0, 22, 10), m=mat("w", "#171d44", rough=0.9))
    glow = gfx.area("pitglow", (0, 0, -3.0), (0, 0, 3), 5, 1400, "#ff3a4a")
    gfx.area("key", (-4, -9, 9), (0, 0, 3), 8, 2000, "#fff0dc")
    gfx.area("fill", (8, -6, 4), (0, 0, 3), 8, 600, "#7f9bff")
    ep = V((3.9, -1.2, 0))
    ex = C("exec", "exec", ep, yaw_to(ep, (-1.5, -8)), torso_color="#1b3f94")
    con = props.paper("contract", (0, 0, 0), size=(3.2, 4.2), kind="contract")
    amt = gfx.text3d("amt", "$3,000,000,000", 0.3, 0.02, (0, -0.03, 1.55), (PI / 2, 0, 0), m=mat("amt", "#1d7a3a", rough=0.5), parent=con)
    cam = gfx.camera(32)
    tw = ctx.tw
    tk = tw(85) - 0.05
    fall = tw(88)

    def update(t):
        slide = smooth((t - tk) / 0.7) * 3.2
        left.location.x = -3.5 - slide
        right.location.x = 3.5 + slide
        glow.data.energy = 1400 * smooth((t - tk) / 0.5)
        if t < fall:
            con.location = V((0, 0, 4.2 + 0.2 * math.sin(t * 2.0)))
            con.rotation_euler = (0, math.radians(4 * math.sin(t * 1.3)), math.radians(-5))
            con.scale = (1, 1, 1)
        else:
            f = t - fall
            con.location = V((0, 0, 4.2 + 0.2 * math.sin(fall * 2.0) - 9.0 * f * f - 1.0 * f))
            con.rotation_euler = (f * 3.0, math.radians(4), math.radians(-5) + f * 7.0)
            sc = max(0.0, 1.0 - smooth((f - 0.3) / 0.45))
            con.scale = (sc, sc, sc)
        sh = smooth((t - fall - 0.1) / 0.3)
        ex.pose(face=S(t, [(0, "smug"), (tk, "shock"), (fall, "scared"), (tw(91) + 0.2, "dead")]),
                armR=A("hip", "up", smooth((t - tk) / 0.3), "R"), armL=A("hip", "up", smooth((t - tk) / 0.3), "L"),
                head=(10 - 10 * smooth((t - fall) / 0.5), -6 * sh, 0), crouch=0.15 * sh, t=t)
        set_cam(cam, t, [(0, (-1.6, -11.0, 4.2, 0.4, 0, 3.4, 32)), (fall, (0.2, -9.0, 4.0, 1.2, 0, 3.2, 31)),
                         (ctx.dur, (2.6, -5.8, 4.1, 3.9, -1.2, 4.0, 36))], 0.02, seed=7)
    return update


# ==SHOTS==
SHOTS = [
    dict(name="intro", fn=shot_intro, w0=0),
    dict(name="paper", fn=shot_paper, w0=9),
    dict(name="money", fn=shot_money, w0=12),
    dict(name="vodka", fn=shot_vodka, w0=23),
    dict(name="enough", fn=shot_enough, w0=33),
    dict(name="fleet", fn=shot_fleet, w0=39),
    dict(name="ranking", fn=shot_ranking, w0=55),
    dict(name="navy", fn=shot_navy, w0=65),
    dict(name="scrap", fn=shot_scrap, w0=71),
    dict(name="collapse", fn=shot_collapse, w0=77),
    dict(name="deal", fn=shot_deal, w0=84),
]
