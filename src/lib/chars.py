"""One bean-body / stick-limb character rig, re-skinned per role (exec, soviet, sailor, ...)."""
import math
import bpy
from mathutils import Vector, Matrix, Euler
from . import gfx, util
from .gfx import srgb

LEG, THIGH = 1.55, 0.775
ARM1 = ARM2 = 0.72
BODY_H, HEAD_R = 1.30, 0.58
SKIN = "#f7efe6"

EYE_X, EYE_Z, EYE_Y = 0.255, 0.10, 0.93
# face part is placed on the head sphere surface: direction d, oriented so local -Y = outward


def _on_head(d, extra=0.012):
    d = Vector(d).normalized()
    return d * (HEAD_R + extra), d.to_track_quat("-Y", "Z")


class Char:
    def __init__(self, name, costume, loc=(0, 0, 0), yaw=0.0, scale=1.0, torso_color="#3b6fd8",
                 ink_t=0.032, **opts):
        self.name = name
        self.opts = opts
        self.root = gfx.empty(name, loc, (0, 0, yaw))
        self.root.scale = (scale, scale, scale)
        self.ink = gfx.ink_mat()
        self.skin = gfx.mat("skin", SKIN, rough=0.85, spec=0.15)
        self.torso_color = torso_color
        # torso pivot at the hips
        self.torso = gfx.empty(name + "_torso", (0, 0, LEG), parent=self.root)
        bm = gfx.sphere(name + "_body", 1.0, (0.43, 0.34, BODY_H / 2 * 1.03), (0, 0, BODY_H / 2),
                        m=gfx.mat("torso_" + name, torso_color, rough=0.75, spec=0.2), parent=self.torso, seg=40)
        gfx.outline(bm, ink_t)
        self.body = bm
        self.neck = gfx.empty(name + "_neck", (0, 0, BODY_H * 0.97), parent=self.torso)
        self.head = gfx.sphere(name + "_head", HEAD_R, (1, 1, 1), (0, 0, HEAD_R * 0.78), m=self.skin,
                               parent=self.neck, seg=48)
        gfx.outline(self.head, ink_t)
        self.headc = gfx.empty(name + "_headc", (0, 0, HEAD_R * 0.78), parent=self.neck)   # face parts' parent
        # limbs
        self.stk = {}
        for k in ("uaR", "faR", "uaL", "faL", "thR", "shR", "thL", "shL"):
            s = gfx.cyl(name + "_" + k, 1.0, 1.0, m=self.ink, parent=self.root, seg=10)
            self.stk[k] = s
        self.shoeR = gfx.sphere(name + "_shoeR", 0.15, (1, 1.7, 0.6), m=self.ink, parent=self.root, seg=14)
        self.shoeL = gfx.sphere(name + "_shoeL", 0.15, (1, 1.7, 0.6), m=self.ink, parent=self.root, seg=14)
        self.handR = gfx.sphere(name + "_handR", 0.075, m=self.ink, parent=self.root, seg=10)
        self.handL = gfx.sphere(name + "_handL", 0.075, m=self.ink, parent=self.root, seg=10)
        self._build_face()
        getattr(self, "_costume_" + costume)()
        self._state = {}

    # ------------------------------------------------------------- face ----
    def _build_face(self):
        H = self.headc
        ink, skin = self.ink, self.skin
        white = gfx.mat("eyewhite", "#ffffff", rough=0.4, spec=0.3)
        red = gfx.mat("heart", "#ff2a4d", rough=0.5, emit=0.6)
        self.eye = {}
        for side, sx in (("R", 1), ("L", -1)):
            e = {}
            p, q = _on_head((sx * EYE_X, -EYE_Y, EYE_Z), 0.0)
            root = gfx.empty(f"eye{side}", p - Vector((0, 0, 0)), parent=H)
            root.rotation_mode = "QUATERNION"
            root.rotation_quaternion = q
            e["root"] = root
            # layers are along the local -Y axis (outwards)
            def L(depth):  # local offset outward
                return (0, -depth, 0)
            e["ring"] = gfx.mesh_poly("ring", gfx.circle_pts(0.135, 28), L(0.004), m=ink, parent=root)
            e["sclera"] = gfx.mesh_poly("sclera", gfx.circle_pts(0.118, 28), L(0.008), m=white, parent=root)
            e["pupil"] = gfx.mesh_poly("pupil", gfx.circle_pts(0.052, 20), L(0.012), m=ink, parent=root)
            e["dot"] = gfx.mesh_poly("dot", gfx.circle_pts(0.05, 20), L(0.006), m=ink, parent=root)
            e["lid"] = gfx.mesh_poly("lid", gfx.circle_pts(0.17, 28), L(0.016), m=skin, parent=root)
            e["lidline"] = gfx.mesh_poly("lidline", [(-0.14, -0.012), (0.14, -0.012), (0.14, 0.012), (-0.14, 0.012)], L(0.02), m=ink, parent=root)
            e["happy"] = gfx.mesh_poly("happy", gfx.ribbon_pts(gfx.arc_path(0.1, 25, 155, 10), 0.04), L(0.008), m=ink, parent=root)
            e["closed"] = gfx.mesh_poly("closed", gfx.ribbon_pts(gfx.arc_path(0.1, 215, 325, 10), 0.04), L(0.008), m=ink, parent=root)
            hp = [(0, -0.1), (0.11, 0.02), (0.1, 0.09), (0.05, 0.13), (0, 0.08), (-0.05, 0.13), (-0.1, 0.09), (-0.11, 0.02)]
            e["heart"] = gfx.mesh_poly("hearteye", hp, L(0.01), m=red, parent=root)
            e["x"] = gfx.mesh_poly("xeye", gfx.ribbon_pts([(-0.09, -0.09), (0.09, 0.09)], 0.04) + gfx.ribbon_pts([(-0.09, 0.09), (0.09, -0.09)], 0.04)[:0], L(0.008), m=ink, parent=root)
            self.eye[side] = e
        # brows
        self.brow = {}
        for side, sx in (("R", 1), ("L", -1)):
            p, q = _on_head((sx * EYE_X, -EYE_Y, EYE_Z + 0.2), 0.0)
            r = gfx.empty(f"brow{side}", p, parent=H)
            r.rotation_mode = "QUATERNION"
            r.rotation_quaternion = q
            b = gfx.mesh_poly("brow", gfx.ribbon_pts(gfx.arc_path(0.3, 70, 110, 6, 1.0, 0.35), 0.045), (0, -0.012, 0), m=ink, parent=r)
            self.brow[side] = (r, b, p.copy(), q.copy())
        # mouth variants
        p, q = _on_head((0, -EYE_Y, -0.30), 0.0)
        mr = gfx.empty("mouth", p, parent=H)
        mr.rotation_mode = "QUATERNION"
        mr.rotation_quaternion = q
        self.mouth_root = mr
        mt = {}
        mt["flat"] = gfx.mesh_poly("m_flat", gfx.ribbon_pts([(-0.08, 0), (0.08, 0)], 0.04), (0, -0.01, 0), m=ink, parent=mr)
        mt["smile"] = gfx.mesh_poly("m_smile", gfx.ribbon_pts(gfx.arc_path(0.13, 215, 325, 12, 1.0, 0.8), 0.04), (0, -0.01, 0.1), m=ink, parent=mr)
        mt["frown"] = gfx.mesh_poly("m_frown", gfx.ribbon_pts(gfx.arc_path(0.12, 35, 145, 12, 1.0, 0.8), 0.04), (0, -0.01, -0.07), m=ink, parent=mr)
        mt["smirk"] = gfx.mesh_poly("m_smirk", gfx.ribbon_pts([(-0.09, -0.01), (0.0, -0.02), (0.07, 0.0), (0.12, 0.05)], 0.04), (0, -0.01, 0), m=ink, parent=mr)
        mt["open"] = gfx.mesh_poly("m_open", gfx.circle_pts(0.085, 24, 0, 0, 1.1, 1.0), (0, -0.01, -0.03), m=ink, parent=mr)
        mt["o"] = gfx.mesh_poly("m_o", gfx.circle_pts(0.05, 20, 0, 0, 0.9, 1.2), (0, -0.01, -0.03), m=ink, parent=mr)
        mt["grin"] = gfx.mesh_poly("m_grin", [(-0.15, 0.04), (0.15, 0.04), (0.12, -0.08), (0.06, -0.12), (-0.06, -0.12), (-0.12, -0.08)], (0, -0.01, 0.0), m=ink, parent=mr)
        mt["teeth"] = gfx.mesh_poly("m_teeth", [(-0.13, 0.035), (0.13, 0.035), (0.125, -0.01), (-0.125, -0.01)], (0, -0.016, 0.0), m=white, parent=mr)
        mt["gritted"] = gfx.mesh_poly("m_grit", [(-0.13, 0.05), (0.13, 0.05), (0.13, -0.06), (-0.13, -0.06)], (0, -0.01, 0.0), m=white, parent=mr)
        mt["gritline"] = gfx.mesh_poly("m_gritl", gfx.ribbon_pts([(-0.13, -0.005), (0.13, -0.005)], 0.025), (0, -0.016, 0.0), m=ink, parent=mr)
        self.mouth = mt
        self._look = (0.0, 0.0)
        self.set_face("neutral")

    EXPR = {  # eye, lid(0 open..1 closed), mouth(s), brow height, brow angle(deg, + = angry)
        "neutral": ("open", 0.0, ("flat",), 0.0, 0.0),
        "smirk": ("open", 0.45, ("smirk",), 0.0, 6.0),
        "smug": ("open", 0.55, ("smirk",), 0.03, 10.0),
        "happy": ("happy", 0.0, ("smile",), 0.03, -6.0),
        "grin": ("happy", 0.0, ("grin", "teeth"), 0.05, -8.0),
        "shock": ("open", 0.0, ("open",), 0.10, -8.0),
        "scared": ("open", 0.0, ("o",), 0.10, -14.0),
        "worry": ("open", 0.1, ("frown",), 0.06, -16.0),
        "angry": ("open", 0.35, ("gritted", "gritline"), -0.02, 24.0),
        "sad": ("open", 0.3, ("frown",), 0.04, -18.0),
        "love": ("heart", 0.0, ("smile",), 0.05, -6.0),
        "dead": ("x", 0.0, ("frown",), 0.0, 0.0),
        "bored": ("open", 0.6, ("flat",), 0.0, 0.0),
        "think": ("open", 0.2, ("flat",), 0.05, 12.0),
        "dot": ("dot", 0.0, ("flat",), 0.0, 0.0),
        "dotsmirk": ("dot", 0.0, ("smirk",), 0.0, 8.0),
    }

    def set_face(self, name, look=(0, 0), lid=None, brow_h=None, brow_a=None, brow_asym=0.0):
        eye, lid0, mouths, bh, ba = self.EXPR[name]
        lid = lid0 if lid is None else lid
        bh = bh if brow_h is None else brow_h
        ba = ba if brow_a is None else brow_a
        for side, sx in (("R", 1), ("L", -1)):
            e = self.eye[side]
            for k in ("ring", "sclera", "pupil", "dot", "lid", "lidline", "happy", "closed", "heart", "x"):
                e[k].hide_render = True
                e[k].hide_viewport = True
            show = []
            if eye == "open":
                show = ["ring", "sclera", "pupil"]
                e["pupil"].location = (look[0] * 0.05, -0.012, look[1] * 0.05)
                if lid > 0.02:
                    show += ["lid", "lidline"]
                    ez = 0.135 + 0.17 - lid * (2 * 0.135 + 0.02)
                    e["lid"].location = (0, -0.016, ez)
                    e["lidline"].location = (0, -0.02, ez - 0.17 + 0.0)
                    # tilt the lid for attitude: outer side lower for angry/smug
            elif eye == "dot":
                show = ["dot"]
                e["dot"].location = (look[0] * 0.04, -0.006, look[1] * 0.04)
            elif eye == "happy":
                show = ["happy"]
            elif eye == "closed":
                show = ["closed"]
            elif eye in ("heart", "x"):
                show = [eye]
            for k in show:
                e[k].hide_render = False
                e[k].hide_viewport = False
            e["lid"].rotation_euler = (0, math.radians(sx * -ba * 0.5), 0) if eye == "open" else (0, 0, 0)
            e["lidline"].rotation_euler = e["lid"].rotation_euler
            r, b, p, q = self.brow[side]
            r.location = p + (q @ Vector((0, 0, bh + (brow_asym if side == "L" else 0))))
            r.rotation_quaternion = q @ Euler((0, math.radians(sx * -ba), 0)).to_quaternion()
        for k, ob in self.mouth.items():
            vis = k in mouths
            ob.hide_render = not vis
            ob.hide_viewport = not vis

    # --------------------------------------------------------- costumes ----
    def _costume_exec(self):
        hair = gfx.mat("hair_exec", "#2a1b14", rough=0.5, spec=0.4)
        self.hair = gfx.sphere("hair", HEAD_R * 1.04, (1.0, 1.0, 0.62), (0, 0.04, HEAD_R * 0.62), (math.radians(-8), 0, 0), m=hair, parent=self.headc, seg=40)
        gfx.outline(self.hair, 0.02)
        gfx.sphere("part", 0.22, (1.6, 0.8, 0.5), (0.18, -0.4, HEAD_R * 0.78), m=hair, parent=self.headc, seg=16)
        # glasses
        gl = gfx.mat("glasses", "#1b1b22", rough=0.3, metal=0.5)
        for sx in (1, -1):
            p, q = _on_head((sx * EYE_X, -EYE_Y, EYE_Z), 0.03)
            t = gfx.torus("glass", 0.155, 0.014, p, (0, 0, 0), m=gl, parent=self.headc, seg=28, rseg=8)
            t.rotation_mode = "QUATERNION"
            t.rotation_quaternion = q @ Euler((math.radians(90), 0, 0)).to_quaternion()
        gfx.box("bridge", (0.12, 0.02, 0.02), (0, -HEAD_R - 0.02, EYE_Z + 0.02), m=gl, parent=self.headc)
        # shirt + tie
        wh = gfx.mat("shirt", "#ffffff", rough=0.6)
        self.collar = gfx.mesh_poly("collar", [(-0.22, 0.0), (0.22, 0.0), (0.0, -0.62)], (0, -0.335, BODY_H * 0.86), (0, 0, 0), m=wh, parent=self.torso)
        self.collar.rotation_euler = (0, 0, 0)
        self.collar.location = (0, -0.318, BODY_H * 0.96)
        tie = gfx.mat("tie", "#e4262b", rough=0.55)
        self.tie = gfx.mesh_poly("tie", [(-0.05, 0.0), (0.05, 0.0), (0.08, -0.42), (0.0, -0.52), (-0.08, -0.42)], (0, -0.328, BODY_H * 0.94), m=tie, parent=self.torso)

    def _costume_soviet(self):
        fur = gfx.mat("fur", "#6b5a4b", rough=1.0, bump=0.4, bump_scale=60)
        self.hat = gfx.sphere("ushanka", HEAD_R * 1.1, (1.04, 1.04, 0.62), (0, 0.0, HEAD_R * 0.62), m=fur, parent=self.headc, seg=40)
        gfx.outline(self.hat, 0.022)
        for sx in (1, -1):
            f = gfx.box("flap", (0.16, 0.36, 0.5), (sx * (HEAD_R * 1.0), 0.02, HEAD_R * 0.05), (0, 0, 0), m=fur, parent=self.headc, bevel=0.06)
            gfx.outline(f, 0.02)
        star = gfx.mat("star", "#f2c230", rough=0.35, metal=0.6)
        red = gfx.mat("red", "#d6232a", rough=0.5)
        pts = []
        for i in range(10):
            r = 0.16 if i % 2 == 0 else 0.07
            a = math.radians(90 + i * 36)
            pts.append((math.cos(a) * r, math.sin(a) * r))
        self.badge = gfx.mesh_poly("badge", pts, (0, -HEAD_R * 1.1 * 0.92, HEAD_R * 0.62 + 0.18), m=star, parent=self.headc)
        self.badge.rotation_euler = (math.radians(-12), 0, 0)
        mus = gfx.mat("mus", "#2a1d17", rough=0.8)
        for sx in (1, -1):
            gfx.sphere("must", 0.1, (1.5, 0.6, 0.8), (sx * 0.12, -HEAD_R + 0.03, -0.11), (0, 0, math.radians(-sx * 12)), m=mus, parent=self.headc, seg=16)
        # belt, armband, shoulder boards, buttons
        belt = gfx.mat("belt", "#2b2118", rough=0.6)
        gfx.torus("belt", 0.4, 0.045, (0, 0, 0.32), m=belt, parent=self.torso, seg=36, rseg=8, sc=(1, 0.8, 1))
        gold = gfx.mat("gold", "#f2c230", rough=0.3, metal=0.8)
        for i in range(3):
            gfx.sphere("btn", 0.035, loc=(0, -0.335, 0.5 + i * 0.22), m=gold, parent=self.torso, seg=10)
        for sx in (1, -1):
            gfx.box("board", (0.22, 0.12, 0.04), (sx * 0.34, 0, BODY_H * 0.87), (0, math.radians(sx * 20), 0), m=gold, parent=self.torso, bevel=0.01)
        gfx.torus("armband", 0.07, 0.035, (0, 0, 0), m=red, parent=self.torso, seg=16, rseg=8).hide_render = True

    def _costume_sailor(self):
        wh = gfx.mat("sailwhite", "#f3f1ea", rough=0.8)
        navy = gfx.mat("sailnavy", "#1c2a5a", rough=0.7)
        cap = gfx.cyl("cap", HEAD_R * 0.98, 0.26, (0, 0, HEAD_R * 0.95), m=wh, parent=self.headc, seg=36, r2=HEAD_R * 1.03)
        gfx.outline(cap, 0.02)
        gfx.cyl("capband", HEAD_R * 1.0, 0.07, (0, 0, HEAD_R * 0.88), m=navy, parent=self.headc, seg=36, r2=HEAD_R * 1.0)
        gfx.cyl("captop", HEAD_R * 1.04, 0.05, (0, 0, HEAD_R * 1.08), m=wh, parent=self.headc, seg=36)
        self.collar = gfx.mesh_poly("sailcol", [(-0.3, 0.0), (0.3, 0.0), (0.0, -0.5)], (0, -0.32, BODY_H * 0.97), m=navy, parent=self.torso)
        for i in range(3):
            gfx.torus("stripe", 0.405 - i * 0.0, 0.022, (0, 0, 0.3 + i * 0.28), m=wh, parent=self.torso, seg=36, rseg=6, sc=(1, 0.8, 1))

    def _costume_captain(self):
        self._costume_exec_free = True
        navy = gfx.mat("capnavy", "#17224f", rough=0.6)
        wh = gfx.mat("capwhite", "#f3f1ea", rough=0.7)
        gold = gfx.mat("capgold", "#f2c230", rough=0.3, metal=0.8)
        top = gfx.cyl("captop", HEAD_R * 1.0, 0.34, (0, 0, HEAD_R * 1.0), m=wh, parent=self.headc, seg=36, r2=HEAD_R * 1.12)
        gfx.outline(top, 0.02)
        gfx.cyl("capb", HEAD_R * 1.02, 0.1, (0, 0, HEAD_R * 0.8), m=navy, parent=self.headc, seg=36)
        gfx.box("brim", (0.7, 0.4, 0.04), (0, -HEAD_R * 0.95, HEAD_R * 0.74), (math.radians(-12), 0, 0), m=navy, parent=self.headc, bevel=0.02)
        gfx.sphere("badge", 0.08, loc=(0, -HEAD_R * 1.04, HEAD_R * 0.98), m=gold, parent=self.headc, seg=12)
        gfx.mesh_poly("lapel", [(-0.25, 0.0), (0.25, 0.0), (0.0, -0.6)], (0, -0.33, BODY_H * 0.95), m=wh, parent=self.torso)

    # -------------------------------------------------------------- pose ----
    SH = (0.40, 0.0, BODY_H * 0.84)

    def hand_local(self, side):
        return self._state.get("hand_" + side, Vector((0, 0, 0)))

    def hand_world(self, side):
        return self.root.matrix_world @ self.hand_local(side)

    def head_world(self):
        return self.root.matrix_world @ (self.torso.location + Vector((0, 0, BODY_H + HEAD_R)))

    ARMS = {
        "rest": lambda s: (Vector((s * 0.52, -0.08, -1.18)), Vector((s * 0.7, 0.2, -0.3))),
        "hip": lambda s: (Vector((s * 0.62, -0.10, -0.62)), Vector((s * 1.0, 0.2, 0.0))),
        "up": lambda s: (Vector((s * 0.35, -0.25, 1.0)), Vector((s * 1.0, 0.4, 0.0))),
        "high": lambda s: (Vector((s * 0.15, -0.1, 1.38)), Vector((s * 1.0, 0.3, 0.0))),
        "point": lambda s: (Vector((s * 0.25, -1.35, 0.05)), Vector((s * 0.2, 0.0, -1.0))),
        "shrug": lambda s: (Vector((s * 1.15, -0.55, -0.25)), Vector((s * 0.4, 0.5, -1.0))),
        "hold": lambda s: (Vector((s * 0.22, -0.72, -0.28)), Vector((s * 0.8, 0.2, -0.6))),
        "present": lambda s: (Vector((s * 1.05, -0.95, 0.12)), Vector((s * 0.3, 0.0, -1.0))),
        "cross": lambda s: (Vector((-s * 0.30, -0.45, -0.22)), Vector((s * 0.5, -0.4, -1.0))),
        "cheer": lambda s: (Vector((s * 0.85, -0.3, 1.25)), Vector((s * 1.0, 0.3, 0.2))),
        "face": lambda s: (Vector((s * 0.22, -0.40, 0.55)), Vector((s * 1.0, 0.2, 0.0))),
        "stop": lambda s: (Vector((s * 0.25, -1.0, 0.45)), Vector((s * 0.6, 0.2, -1.0))),
        "tap": lambda s: (Vector((s * 0.1, -0.35, -0.05)), Vector((s * 1.0, 0.5, 0.0))),
    }

    def pose(self, face="neutral", look=(0, 0), lid=None, brow_h=None, brow_a=None, brow_asym=0.0,
             armR="rest", armL="rest", crouch=0.0, lean=(0.0, 0.0), head=(0.0, 0.0, 0.0),
             step=None, t=0.0, sway=1.0, arm_amt=(1.0, 1.0), feet=(0.0, 0.0), hand_override=None):
        """lean=(pitch,roll) of torso; head=(yaw,pitch,roll) deg; armR/armL = preset name or (target,pole)."""
        self.set_face(face, look, lid, brow_h, brow_a, brow_asym)
        idle = util.wob(t, 0.45, hash(self.name) % 7)
        idle2 = util.wob(t, 0.8, 2 + hash(self.name) % 5)
        hipz = LEG - crouch
        self.torso.location = (idle * 0.01 * sway, 0, hipz + idle2 * 0.012 * sway)
        self.torso.rotation_euler = (math.radians(lean[0] + idle2 * 1.2 * sway), math.radians(lean[1] + idle * 1.5 * sway), 0)
        self.neck.rotation_euler = (math.radians(head[1] + idle * 1.5 * sway), math.radians(head[2]), math.radians(head[0] + idle2 * 2.0 * sway))
        M = Matrix.Translation(self.torso.location) @ self.torso.rotation_euler.to_matrix().to_4x4()
        hips = {}
        for side, s in (("R", 1), ("L", -1)):
            Sh = M @ Vector((s * self.SH[0], 0, self.SH[2]))
            spec = armR if side == "R" else armL
            if isinstance(spec, str):
                off, pole = self.ARMS[spec](s)
            else:
                off, pole = spec
            amt = arm_amt[0 if side == "R" else 1]
            if isinstance(spec, str) and spec == "rest":
                off = off + Vector((idle2 * 0.03 * s, idle * 0.02, 0)) * sway
            T = Sh + off * 1.0
            if hand_override and side in hand_override:
                T = hand_override[side]
            E, Tt = util.ik2(Sh, T, ARM1, ARM2, pole)
            gfx.stick(self.stk["ua" + side], Sh, E, 0.034)
            gfx.stick(self.stk["fa" + side], E, Tt, 0.034)
            (self.handR if side == "R" else self.handL).location = Tt
            self._state["hand_" + side] = Tt.copy()
            hips[side] = M @ Vector((s * 0.17, 0, 0.0))
        # legs
        for side, s in (("R", 1), ("L", -1)):
            hp = hips[side]
            fx = s * 0.27 + feet[0 if side == "R" else 1] * 0
            fy = 0.0
            fz = 0.0
            if step is not None:     # (phase, stride, lift)
                ph, stride, lift = step
                p = ph + (0 if side == "R" else math.pi)
                fy = -math.sin(p) * stride
                fz = max(0.0, math.cos(p)) * lift
            F = Vector((fx, fy, fz))
            K_, Ft = util.ik2(hp, F + Vector((0, 0, 0.05)), THIGH, THIGH, Vector((0, -1.0, 0.1)))
            gfx.stick(self.stk["th" + side], hp, K_, 0.036)
            gfx.stick(self.stk["sh" + side], K_, Ft, 0.036)
            sh = self.shoeR if side == "R" else self.shoeL
            sh.location = Ft + Vector((0, -0.08, -0.03))
        return self

    def place(self, loc=None, yaw=None, scale=None):
        if loc is not None:
            self.root.location = Vector(loc)
        if yaw is not None:
            self.root.rotation_euler = (0, 0, yaw)
        if scale is not None:
            self.root.scale = (scale, scale, scale)
