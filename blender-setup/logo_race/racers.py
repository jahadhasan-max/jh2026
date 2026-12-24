"""Cartoon racers: any prop or word with rubber-hose limbs, big eyes and a face.

A Racer is body meshes under a `body` empty, inside a `root` empty that moves along the
course. Limbs are 3-point NURBS tubes hooked to empties, so one pose() call per frame
animates everything. Racers face -Y. All poses are pure functions of time.
"""
import math
import os
import random

import bpy
import agentkit as ak
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PI = math.pi
_fonts, _mats, _meshes = {}, {}, {}


def clear_caches():
    _fonts.clear(); _mats.clear(); _meshes.clear()


def font(bold=False):
    p = os.path.join(HERE, "fonts", "Fredoka_700Bold.ttf") if not bold else "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
    if p not in _fonts:
        _fonts[p] = bpy.data.fonts.load(p)
    return _fonts[p]


def mat(hexc, rough=0.35, coat=0.35, emit=0.0, sss=0.0, metallic=0.0):
    k = (hexc, rough, coat, emit, sss, metallic)
    if k not in _mats:
        m = ak.material(f"m{hexc}_{len(_mats)}", ak.hex_color(hexc), rough, metallic, emit)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.12
        if sss:
            b.inputs["Subsurface Weight"].default_value = sss
            b.inputs["Subsurface Radius"].default_value = (0.12, 0.06, 0.03)
        if rough >= .55 and not emit:      # fine surface grain: reads as real material, not plastic
            nt = m.node_tree
            tc, no, bu = (nt.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
            no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 28, 5
            bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = min(.5, (rough - .4) * .9), .02
            nt.links.new(tc.outputs["Object"], no.inputs["Vector"]); nt.links.new(no.outputs[0], bu.inputs["Height"])
            nt.links.new(bu.outputs[0], b.inputs["Normal"])
        _mats[k] = m
    return _mats[k]


def mesh_obj(name, verts, faces, m, parent=None, smooth=True, mats=None, idx=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for x in (mats or [m]):
        me.materials.append(x)
    if idx:
        me.polygons.foreach_set("material_index", idx)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = ak.link(bpy.data.objects.new(name, me))
    o.parent = parent
    return o


def lathe(name, prof, m, parent=None, seg=64, ridge=0.0, ridges=0, mats=None, matf=None):
    """Revolve [(r, z), ...] about Z. ridge adds pleats."""
    v, f, idx = [], [], []
    for r, z in prof:
        for i in range(seg):
            a = 2 * PI * i / seg
            rr = r * (1 + ridge * math.cos(a * ridges)) if ridges else r
            v.append((rr * math.cos(a), rr * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(seg):
            k = (i + 1) % seg
            f.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
            idx.append(matf(j) if matf else 0)
    n = len(v)
    f.append(tuple(range(seg - 1, -1, -1))); idx.append(matf(0) if matf else 0)
    f.append(tuple(range(n - seg, n))); idx.append(matf(len(prof) - 2) if matf else 0)
    return mesh_obj(name, v, f, m, parent, mats=mats, idx=idx)


def sphere_mesh(seg=48, rings=32, key="s"):
    if key in _meshes:
        return _meshes[key]
    v, f = [], []
    for j in range(rings + 1):
        t = PI * j / rings
        for i in range(seg):
            a = 2 * PI * i / seg
            v.append((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    for j in range(rings):
        for i in range(seg):
            k = (i + 1) % seg
            f.append((j * seg + i, (j + 1) * seg + i, (j + 1) * seg + k, j * seg + k))
    me = bpy.data.meshes.new(key)
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.validate(); me.update()
    _meshes[key] = me
    return me


def ball(name, m, scale, loc=(0, 0, 0), parent=None):
    me = sphere_mesh()
    if not me.materials:
        me.materials.append(m)
    o = ak.link(bpy.data.objects.new(name, me))
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = m
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    o.location, o.parent = loc, parent
    return o


def rbox(name, size, r, m, parent=None, loc=(0, 0, 0), seg=6):
    """Rounded box via bevel modifier."""
    x, y, z = (s / 2 for s in size)
    v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, m, parent)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = min(r, x * .98, y * .98, z * .98), seg, "NONE"
    o.location = loc
    return o


def word(txt, size, m, parent=None, depth=0.16, bevel=0.05, loc=(0, 0, 0), bold=False, align="CENTER", name=None):
    """Extruded text standing up, facing -Y, baseline at loc.z."""
    o = ak.text(txt, name or f"word_{txt}", size, depth, (align, "TOP_BASELINE"), m)
    o.data.align_y = "TOP_BASELINE"
    o.data.font = font(bold)
    o.data.bevel_depth, o.data.bevel_resolution = bevel, 5
    o.rotation_euler = (PI / 2, 0, 0)
    o.location, o.parent = loc, parent
    return o


def tube(name, pts, r, m, parent=None, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 6, True
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.order_u, s.use_endpoint_u, s.resolution_u, s.use_cyclic_u = 3, not cyclic, 14, cyclic
    o = ak.link(bpy.data.objects.new(name, cu))
    o.data.materials.append(m)
    o.parent = parent
    return o


# ------------------------------------------------------------------ face

def eye_mesh(iris):
    k = "eye" + iris
    if k in _meshes:
        return _meshes[k]
    seg, v, f, idx = 48, [], [], []
    angs = [0, 6, 12, 17, 17.01, 24, 31, 34, 34.01] + [34 + (180 - 34) * i / 20 for i in range(1, 21)]
    for t in angs:
        t = math.radians(t)
        for i in range(seg):
            a = 2 * PI * i / seg
            v.append((math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a)))
    for j in range(len(angs) - 1):
        for i in range(seg):
            n = (i + 1) % seg
            f.append((j * seg + i, j * seg + n, (j + 1) * seg + n, (j + 1) * seg + i))
            idx.append(0 if j < 4 else 1 if j < 6 else 2 if j < 8 else 3)
    me = bpy.data.meshes.new(k)
    me.from_pydata(v, [], f)
    for m in (mat("0b0d0c", .08, 1), mat(iris, .2, 1), mat("16251f", .2, 1), mat("fbfaf4", .12, 1, sss=.05)):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.update()
    _meshes[k] = me
    return me


def lid_mesh():
    if "lid" in _meshes:
        return _meshes["lid"]
    seg, rings, v, f = 40, 12, [], []
    for r in (1.0, 1.05):
        for j in range(rings + 1):
            t = PI / 2 * j / rings
            for i in range(seg):
                a = 2 * PI * i / seg
                v.append((r * math.sin(t) * math.cos(a), r * math.sin(t) * math.sin(a), r * math.cos(t)))
    n = (rings + 1) * seg
    for s in (0, n):
        for j in range(rings):
            for i in range(seg):
                k = (i + 1) % seg
                f.append((s + j * seg + i, s + (j + 1) * seg + i, s + (j + 1) * seg + k, s + j * seg + k))
    for i in range(seg):
        k = (i + 1) % seg
        f.append((rings * seg + i, n + rings * seg + i, n + rings * seg + k, rings * seg + k))
    me = bpy.data.meshes.new("lid")
    me.from_pydata(v, [], f)
    me.materials.append(mat("ffffff"))
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.validate(); me.update()
    _meshes["lid"] = me
    return me


def patch(name, fn, nu, nv, front, off, m, parent):
    """Surface patch hugging the body: fn(u,v)->(x,z), y from front(x,z)-off. Slight dome."""
    v, f = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            x, z = fn(-1 + 2 * i / nu, j / nv)
            v.append((x, front(x, z) - off, z))
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            f.append((j * w + i, (j + 1) * w + i, (j + 1) * w + i + 1, j * w + i + 1))
    return mesh_obj(name, v, f, m, parent)


def make_mouths(front, cx, cz, w, parent):
    """grin / smile / o / grit. Returned as {name: [objects]}, switched by hide_render."""
    dark, teeth, tongue = mat("3a0f12", .5, .2), mat("fffdf5", .25, .6), mat("e2675f", .35, .5)
    h = w * .95
    top = lambda u: .22 * h * u * u
    bot = lambda u: -h * (1 - abs(u) ** 2.4) + .22 * h * u * u
    L = lambda u, v: (cx + w * u, cz + top(u) + v * (bot(u) - top(u)))
    grin = [patch("grin", L, 40, 14, front, .022, dark, parent),
            patch("teeth", lambda u, v: (cx + w * .9 * u, cz + top(u) * .9 - .01 * w + v * max(-.26 * h, .92 * (bot(u * .92) - top(u)))), 36, 5, front, .034, teeth, parent),
            patch("tongue", lambda u, v: (cx + w * .52 * u, cz - .97 * h + .02 * w + (1 - v) * .42 * h * math.sqrt(max(0, 1 - u * u)) + .16 * h * u * u), 24, 6, front, .03, tongue, parent)]
    pts = []
    for i in range(9):
        u = -1 + i / 4
        x, z = cx + w * .8 * u, cz - .3 * h + .38 * h * u * u
        pts.append((x, front(x, z) - .012, z))
    smile = [tube("smile", pts, w * .085, dark, parent)]
    O = lambda k: (lambda u, v: (cx + k * w * .46 * math.cos(PI * (u + 1)) * v, cz - .32 * h + k * h * .52 * math.sin(PI * (u + 1)) * v))
    o = [patch("o", O(1), 40, 8, front, .022, dark, parent),
         patch("otongue", lambda u, v: (cx + w * .3 * u, cz - .8 * h + (1 - v) * .28 * h * math.sqrt(max(0, 1 - u * u))), 20, 5, front, .03, tongue, parent)]
    sq = lambda k, u, v: (cx + k * w * u, cz - .3 * h + (.5 - v) * k * .62 * h * (1 - abs(u) ** 5 * .55) + .1 * h * u * u)
    grit = [patch("grit", lambda u, v: sq(.86, u, v), 40, 8, front, .02, dark, parent),
            patch("gteeth", lambda u, v: sq(.75, u, v), 40, 8, front, .03, teeth, parent)]
    for u in (-.66, -.33, 0, .33, .66):
        a, b = sq(.75, u, .02), sq(.75, u, .98)
        grit.append(tube("gl", [(a[0], front(*a) - .034, a[1]), (b[0], front(*b) - .034, b[1])], w * .014, dark, parent))
    a, b = sq(.75, -1, .5), sq(.75, 1, .5)
    grit.append(tube("gl", [(cx + w * .75 * u, front(cx + w * .75 * u, cz - .3 * h) - .034, cz - .3 * h + .1 * h * u * u) for u in (-1, -.5, 0, .5, 1)], w * .014, dark, parent))
    return {"grin": grin, "smile": smile, "o": o, "grit": grit}


EXPR = {  # lid opening (deg), brow lift, brow tilt (+ = angry), mouth, lower lid
    "happy": (46, .10, -8, "smile", -62), "joy": (30, .22, -14, "grin", -34),
    "grin": (52, .16, -8, "grin", -58), "focus": (18, -.10, 24, "grit", -52),
    "smirk": (16, -.04, 16, "smile", -50), "scared": (80, .34, -26, "o", -80),
    "tired": (2, .02, -24, "o", -62), "wow": (74, .36, -10, "o", -80), "calm": (40, .06, -4, "smile", -60),
}

# ------------------------------------------------------------------ racer


class Racer:
    def __init__(self, name, spec, colors, front, shoulders, hips, hip_h, eyes, mouth, limb=.07, reach=.62, iris="3f8f6b",
                 lid=None, shoe="fffdf5", skin=None, shoe2=None, stride=.5, brows=True):
        self.name, self.front = name, front
        self.hips, self.shoulders, self.hip_h, self.reach, self.stride = hips, shoulders, hip_h, reach, stride
        self.root, self.body = self.spec_root
        lm = mat(skin or colors, .45, .2)
        self.limbs, self.mouth_now, self.hidden = [], None, None
        self.arms, self.legs = [], []
        for i, (sx, sz) in enumerate(shoulders):
            self.arms.append(self._limb(f"{name}_arm{i}", (sx, front(sx * .9, sz) * .15, sz), limb * .82, lm, self._hand(limb, lm, sx)))
        for i, hx in enumerate(hips):
            self.legs.append(self._limb(f"{name}_leg{i}", (hx, 0, .06), limb, lm, self._shoe(limb, shoe, shoe2 or colors)))
        self.eyes = []
        for i, (ex, ez, er) in enumerate(eyes):
            c = ak.empty(f"{name}_eye{i}", (ex, front(ex, min(ez, spec["top"])) + er * spec.get("sink", .25), ez)); c.parent = self.body
            c.scale = (er, er, er)
            e = ak.link(bpy.data.objects.new("eyeball", eye_mesh(iris))); e.parent = c
            up, lo = (ak.link(bpy.data.objects.new("lid", lid_mesh())) for _ in range(2))
            for q in (up, lo):
                q.parent = c
                q.scale = (1.04, 1.04, 1.04)
                q.material_slots[0].link = "OBJECT"; q.material_slots[0].material = mat(lid or colors, .4, .3)
            hl = ball("glint", mat("ffffff", .3, 0, 6.0), .15, (-.34, -.9, .42), c)
            hl2 = ball("glint2", mat("ffffff", .3, 0, 3.0), .07, (.32, -.95, -.22), c)
            br = None
            if brows:
                br = tube("brow", [(-.62, -.55, 0), (0, -.86, .16), (.62, -.55, 0)], .15, mat(spec.get("brow", "13261f"), .6, 0), c)
            self.eyes.append((c, e, up, lo, br, 1 if ex >= 0 else -1))
        self.mouths = make_mouths(front, *mouth, self.body)

    def _hand(self, limb, m, sx):
        e = ak.empty(self.name + "_hand"); e.parent = self.root
        g = mat("fffdf5", .45, .3, sss=.05)
        ball("palm", g, (limb * 1.55, limb * 1.35, limb * 1.7), (0, 0, -.02), e)
        ball("thumb", g, (limb * .62, limb * .62, limb * 1.05), (-math.copysign(limb * 1.2, sx), -limb * .5, limb * .7), e)
        ball("cuff", g, (limb * 1.25, limb * 1.25, limb * .55), (0, .0, limb * 1.45), e)
        return e

    def _shoe(self, limb, c1, c2):
        e = ak.empty(self.name + "_foot"); e.parent = self.root
        k = limb / .07
        ball("toe", mat(c2, .3, .6), (.125 * k, .17 * k, .10 * k), (0, -.11 * k, .02 * k), e)
        ball("heel", mat(c2, .3, .6), (.105 * k, .13 * k, .125 * k), (0, .04 * k, .045 * k), e)
        rbox("sole", (.25 * k, .43 * k, .075 * k), .037 * k, mat(c1, .5, .2), e, (0, -.06 * k, -.055 * k), 4)
        ball("cap", mat(c1, .4, .3), (.10 * k, .075 * k, .062 * k), (0, -.215 * k, .02 * k), e)
        return e

    def _limb(self, name, start, r, m, end):
        a = ak.empty(name + "_a", start); a.parent = self.body
        b = ak.empty(name + "_b"); b.parent = self.root
        b.location, end.location = (start[0], 0, .5), (start[0], 0, .1)
        t = tube(name, [(0, 0, 1), (0, 0, .5), (0, 0, 0)], r, m)
        for i, e in enumerate((a, b, end)):
            h = t.modifiers.new(f"h{i}", "HOOK")
            h.object = e
            h.vertex_indices_set([i])
            # rest point i maps exactly onto the empty's origin; scale on parents is fine
            h.matrix_inverse = Matrix.Translation(-Vector((0, 0, 1 - i / 2)))
            h.strength = 1
        self.limbs.append(t)
        return (Vector(start), a, b, end)

    # -------------------------------------------------------------- pose
    def show(self, f, on):
        if self.hidden == (not on):
            return
        self.hidden = not on
        for o in self.all():
            if o.type != "EMPTY":
                ak.key(o, "hide_render", f, not on, "CONSTANT")
        self.mouth_now = None

    def all(self):
        return list(self.root.children_recursive) + self.limbs

    def pose(self, f, t, pos, yaw=0.0, action="run", expr="happy", look=(0, 0), amp=1.0, cad=2.3, phase=0.0, size=1.0,
             blink=0.0, lean=None, tilt=0.0, hold=False):
        # the last frame of a shot holds, so motion blur never smears into the next shot
        K = lambda o, p, v: ak.key(o, p, f, v, "CONSTANT" if hold else "LINEAR")
        ph = 2 * PI * (cad * t + phase)
        H, R, S = self.hip_h, self.reach, self.stride * amp
        n = len(self.legs)
        bz, bx, rx, ry, rz, sq, by = H, 0, 0, tilt, 0, 1.0, 0
        feet, hands = [], []
        side = [1 if x > 0 else -1 for x in self.hips]
        aside = [1 if s[0] > 0 else -1 for s in self.shoulders]
        off = [0 if (i % 2 == 0) else PI for i in range(n)]
        if action == "run":
            bz = H + .16 * abs(math.sin(ph)) * amp; sq = 1 + .07 * math.cos(2 * ph + PI) * amp
            rx, ry, rz = .24 * amp, tilt + .07 * math.sin(ph), .12 * math.cos(ph)
            for i, x in enumerate(self.hips):
                a = ph + off[i]
                feet.append(((x * .85, S * math.cos(a), .10 + .42 * amp * max(0, math.sin(a))), .9 * math.cos(a) * (1 if math.sin(a) > 0 else .25)))
            for i, (x, z) in enumerate(self.shoulders):
                a = ph + (0 if i % 2 else PI)
                c = math.cos(a)
                hands.append((x + aside[i] * (.24 - .06 * c), -.16 + .42 * R / .62 * c, H + z - .18 + .24 * abs(c)))
        elif action == "crouch":
            j = .012 * math.sin(ph * 2)
            bz, rx, by = H * .62 + j, .42, .06
            for i, x in enumerate(self.hips):
                feet.append(((x * 1.05, (-.26 if i % 2 else .42), .10 + (0 if i % 2 else .05)), 0 if i % 2 else .7))
            for i, (x, z) in enumerate(self.shoulders):
                hands.append((x + aside[i] * .16, -.62, .16))
        elif action in ("stand", "cheer", "tired", "wave"):
            b = math.sin(ph * (.5 if action != "cheer" else 1))
            bz, sq = H + .02 * b, 1 + .02 * b
            hop = 0
            if action == "cheer":
                hop = .34 * amp * abs(math.sin(ph)); bz = H + hop; sq = 1 + .08 * math.cos(2 * ph + PI); ry = tilt + .1 * math.sin(ph)
            if action == "tired":
                rx, bz = .34, H * .86 + .03 * b
            for i, x in enumerate(self.hips):
                feet.append(((x * 1.05, -.02, .10 + hop * .9), .35 if hop > .05 else 0))
            for i, (x, z) in enumerate(self.shoulders):
                s = aside[i]
                if action == "cheer" or (action == "wave" and s > 0):
                    w = .1 * math.sin(ph * 2 + i)
                    hands.append((x + s * (.34 + w), -.14, bz + z + R * .92))
                elif action == "tired":
                    hands.append((x + s * .12, -.42, H * .62))
                else:
                    hands.append((x + s * .26, -.1, bz + z - R * .62))
        elif action == "jump":
            bz, rx, sq = H + .1, -.08, 1.07
            for i, x in enumerate(self.hips):
                a = .5 * math.sin(ph + off[i])
                feet.append(((x * 1.2, .24 + .2 * a, .32 + .1 * a), .9))
            for i, (x, z) in enumerate(self.shoulders):
                hands.append((x + aside[i] * (.40 + .06 * math.sin(ph * 2)), -.16, bz + z + R * .9))
        elif action == "sit":
            b = math.sin(ph * .4)
            bz, rx, sq = .02, -.05, 1 + .012 * b
            for i, x in enumerate(self.hips):
                feet.append(((x * 1.1, -.62, .13 + .02 * b), -.6))
            for i, (x, z) in enumerate(self.shoulders):
                hands.append((x + aside[i] * .26, .12, .12))
        if lean is not None:
            rx = lean
        K(self.root, "location", pos)
        K(self.root, "rotation_euler", (0, 0, math.radians(yaw)))
        K(self.root, "scale", (size,) * 3)
        K(self.body, "location", (bx, by, bz))
        K(self.body, "rotation_euler", (rx, ry, rz))
        K(self.body, "scale", (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq))
        M = Matrix.LocRotScale(Vector((bx, by, bz)), Euler((rx, ry, rz)), None)
        for (st, a, b, e), (p, pitch), s in zip(self.legs, feet, side):
            h = M @ st
            p = Vector(p)
            slack = max(0, .95 * (H + .15) - (h - p).length)
            K(b, "location", (h + p) / 2 + Vector((s * .05, -(.10 + 1.1 * slack), .02)))
            K(e, "location", p)
            K(e, "rotation_euler", (pitch, 0, s * .12))
        for (st, a, b, e), p, s in zip(self.arms, hands, aside):
            h = M @ st
            p = Vector(p)
            slack = max(.05, R - (h - p).length)
            up = p.z > h.z + .1
            K(b, "location", (h + p) / 2 + Vector((s * (.10 + .8 * slack), .10 if not up else 0, -.05 - .4 * slack)))
            K(e, "location", p)
            d = p - (h + p) / 2 - Vector((s * .1, 0, 0))
            K(e, "rotation_euler", Vector((0, 0, -1)).rotation_difference(d.normalized()).to_euler())
        op, bl, bt, mo, low = EXPR[expr]
        for c, e, up, lo, br, s in self.eyes:
            K(e, "rotation_euler", (math.radians(-look[1]), 0, math.radians(look[0] - s * 2)))
            o = op * (1 - blink) - 62 * blink
            K(up, "rotation_euler", (math.radians(-o), math.radians(s * bt * -.35), 0))
            K(lo, "rotation_euler", (math.radians(180 + low * -1 - 0), 0, 0))
            if br:
                K(br, "location", (0, -.12, 1.12 + bl))
                K(br, "rotation_euler", (0, math.radians(s * bt * -1), 0))
        if mo != self.mouth_now:
            self.mouth_now = mo
            for k, obs in self.mouths.items():
                for o in obs:
                    ak.key(o, "hide_render", f, k != mo, "CONSTANT")


# ------------------------------------------------------------------ cast

def _base(name):
    root, body = ak.empty(name), ak.empty(name + "_body")
    body.parent = root
    Racer.spec_root = (root, body)
    return root, body


def word_racer(name, txt, color, size, legs=2, eye=.2, iris="3f8f6b", depth=.17, mouth_x=0, skin=None, lid=None, **kw):
    root, body = _base(name)
    o = word(txt, size, mat(color, .3, .6), body, depth, .055)
    bpy.context.view_layer.update()
    w, h = o.dimensions.x, o.dimensions.y
    F = depth + .055
    hx = w / 2 * (.5 if legs == 2 else .8)
    hips = [-hx, hx] if legs == 2 else [-hx + 2 * hx * i / (legs - 1) for i in range(legs)]
    ez = h + eye * .28
    return Racer(name, {"top": h, "sink": .55}, color, lambda x, z: -F, [(-w / 2 + .06, h * .5), (w / 2 - .06, h * .5)], hips, .5,
                 [(mouth_x - eye * .98, ez, eye), (mouth_x + eye * .98, ez, eye)], (mouth_x, h * .52, eye * .95), iris=iris, skin=skin, lid=lid, **kw)


def ai_ball(name="Ai", color="1f5a45", r=.62, **kw):
    """The brand mark come to life: green disc, cream lowercase 'ai'."""
    root, body = _base(name)
    c = r * .98
    ball(name + "_b", mat(color, .28, .8), (r, r * .86, r), (0, 0, c), body)
    front = lambda x, z: -r * .86 * math.sqrt(max(.02, 1 - (x / r) ** 2 - ((z - c) / r) ** 2))
    t = word("ai", r * .86, mat("f7f5ed", .4, .3), body, .05, .012, (0, 0, 0), bold=True)
    bpy.context.view_layer.update()
    t.location = (0, -r * .83, c - r * .10)
    rc = Racer(name, {"top": c + r * .72, "sink": .75}, color, front, [(-r * .93, c * .95), (r * .93, c * .95)], [-r * .38, r * .38], .42,
               [(-r * .36, c + r * .88, r * .34), (r * .36, c + r * .88, r * .34)], (0, c - r * .32, r * .30), iris="d98a4e", **kw)
    return rc


def cup(name="Cup", **kw):
    root, body = _base(name)
    H = 1.15
    R = lambda z: .34 + .16 * z / H
    prof = [(R(0) - .02, 0), (R(0), .03)] + [(R(H * i / 12), H * i / 12) for i in range(1, 13)]
    lathe("cup", prof, mat("fbf6ea", .5, .1), body)
    lathe("sleeve", [(R(z) + .025, z) for z in (.22, .3, .4, .5, .6, .70)], mat("b9743f", .7, 0), body)
    lathe("lid", [(R(H) + .05, H - .02), (R(H) + .065, H + .02), (R(H) + .05, H + .07), (R(H) - .02, H + .085), (R(H) - .05, H + .19), (R(H) - .09, H + .215)], mat("2b2320", .35, .5), body)
    fr = lambda x, z: -math.sqrt(max(.01, (R(z) + (.025 if .2 < z < .72 else 0)) ** 2 - x * x))
    return Racer(name, {"top": H, "sink": .5}, "fbf6ea", fr, [(-.44, .52), (.44, .52)], [-.18, .18], .44,
                 [(-.185, .93, .19), (.185, .93, .19)], (0, .56, .17), skin="b9743f", iris="8a5a33", shoe2="2f7d5f", lid="e9d9bd", **kw)


def cupcake(name="Cupcake", **kw):
    root, body = _base(name)
    R = lambda z: .36 + .17 * z / .62
    lathe("wrap", [(R(z) , z) for z in (0, .02, .2, .4, .6, .62)], mat("f3a7b0", .55, .1), body, 144, .035, 24)
    ic = mat("fff3e6", .4, .4, sss=.15)
    prof = []
    for i in range(60):
        u = i / 59
        r = .62 * (1 - u) ** .75 * (1 + .10 * math.sin(u * 5 * 2 * PI - 1))
        prof.append((max(.01, r), .58 + .82 * u))
    lathe("icing", prof, ic, body)
    ball("cherry", mat("c4242b", .12, 1), .15, (0, -.02, 1.44), body)
    tube("stem", [(0, -.02, 1.56), (.02, 0, 1.68), (.1, .02, 1.76)], .014, mat("4c6b35"), body)
    rnd = random.Random(4)
    for _ in range(46):
        u, a = rnd.uniform(.05, .85), rnd.uniform(0, 2 * PI)
        r = .62 * (1 - u) ** .75 * (1 + .10 * math.sin(u * 5 * 2 * PI - 1))
        s = ball("spr", mat(rnd.choice(["2f7d5f", "e58a4e", "e2675f", "f4c84a", "5aa7c9"]), .3, .5), (.016, .016, .05), (r * math.cos(a), r * math.sin(a), .58 + .82 * u), body)
        s.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), a)
    fr = lambda x, z: -math.sqrt(max(.01, (R(z) + .02 if z < .6 else .60 * (1 - (z - .58) / .82) ** .75) ** 2 - x * x))
    return Racer(name, {"top": 1.0, "sink": .3}, "f3a7b0", fr, [(-.48, .42), (.48, .42)], [-.18, .18], .44,
                 [(-.2, .86, .2), (.2, .86, .2)], (0, .44, .17), iris="7a4fa0", lid="f7d9c8", skin="ee8f9b", shoe2="c4242b", **kw)


def pot(name="Pot", **kw):
    root, body = _base(name)
    R = lambda z: .33 + .17 * z / .8
    tc = mat("cf6a3c", .75, .05)
    lathe("pot", [(R(0) - .02, 0), (R(0), .02)] + [(R(z), z) for z in (.2, .4, .6, .74)] + [(R(.74) + .07, .75), (R(.74) + .08, .78), (R(.74) + .085, .96), (R(.74) + .06, .99), (R(.74) - .02, .99), (R(.74) - .04, .92)], tc, body)
    ball("soil", mat("3b2417", .95, 0), (.44, .44, .08), (0, 0, .93), body)
    gr = mat("4f9a55", .45, .3, sss=.1)
    rnd = random.Random(2)
    for i in range(11):
        a = 2 * PI * i / 11 + rnd.uniform(-.2, .2)
        L = rnd.uniform(.35, .6)
        lf = ball("leaf", gr, (.10, .035, L / 2), (.2 * math.cos(a), .2 * math.sin(a) + .08, 1.02 + L * .35), body)
        lf.rotation_euler = (0, .75, a) if math.sin(a) > -.5 else (0, 1.0, a)
    tube("stalk", [(0, .1, .95), (.05, .1, 1.3), (0, .06, 1.62)], .032, mat("3f7d45"), body)
    fl = ak.empty("flower", (0, .02, 1.66)); fl.parent = body; fl.rotation_euler = (PI / 2 - .25, 0, 0)
    for i in range(10):
        a = 2 * PI * i / 10
        p = ball("petal", mat("ffd257", .45, .2, sss=.15), (.15, .075, .03), (.2 * math.cos(a), .2 * math.sin(a), 0), fl); p.rotation_euler = (0, 0, a)
    ball("disc", mat("7a4522", .8, 0), (.12, .12, .06), (0, 0, .02), fl)
    fr = lambda x, z: -math.sqrt(max(.01, (R(min(z, .74)) + (.085 if z > .75 else 0)) ** 2 - x * x))
    return Racer(name, {"top": .9, "sink": .35}, "cf6a3c", fr, [(-.46, .5), (.46, .5)], [-.17, .17], .44,
                 [(-.19, .78, .19), (.19, .78, .19)], (0, .42, .17), iris="4f9a55", skin="b9562c", shoe2="4f9a55", **kw)


def clock(name="Clock", **kw):
    root, body = _base(name)
    r, c = .58, .60
    red = mat("d8503c", .22, .9)
    def disc(nm, prof, m, y=0):
        o = lathe(nm, prof, m, body, 96); o.rotation_euler = (PI / 2, 0, 0); o.location = (0, y, c); return o
    disc("case", [(r * .9, -.24), (r, -.18), (r * 1.03, 0), (r, .17), (r * .95, .225), (r * .87, .225), (r * .86, .19)], red)
    disc("dial", [(r * .88, .1), (r * .88, .195), (.001, .20)], mat("fff8e8", .5, .3))
    dk = mat("2b2320", .4, .3)
    for i in range(12):
        a = 2 * PI * i / 12
        t = rbox("tick", (.022 if i % 3 else .036, .012, .06 if i % 3 else .09), .005, dk, body, (r * .76 * math.sin(a), -.205, c + r * .76 * math.cos(a)), 2)
        t.rotation_euler = (0, a, 0)
    mt = mat("e8b04a", .2, .6, metallic=.8)
    for s in (-1, 1):
        b = lathe("bell", [(.21, 0), (.205, .05), (.17, .12), (.09, .175), (.01, .19)], mt, body)
        b.location = (s * .33, 0, c + r * .86); b.rotation_euler = (0, s * .55, 0)
    tube("handle", [(-.26, 0, c + r + .1), (-.2, 0, c + r + .36), (.2, 0, c + r + .36), (.26, 0, c + r + .1)], .028, mt, body)
    fr = lambda x, z: -.205
    rc = Racer(name, {"top": 9, "sink": .45}, "d8503c", fr, [(-r * .98, c), (r * .98, c)], [-.24, .24], .42,
               [(-.2, c + .14, .185), (.2, c + .14, .185)], (0, c - .11, .17), iris="3d7fa8", lid="f1d9b8", shoe2="d8503c", **kw)
    return rc


def toast(name="Toast", **kw):
    root, body = _base(name)
    # crust and crumb: extruded bread outline
    def bread(nm, k, d, m, y, bev):
        cu = bpy.data.curves.new(nm, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = d; cu.bevel_depth = bev; cu.bevel_resolution = 6
        P = [(-.44, 0), (-.46, .1), (-.45, .52), (-.56, .66), (-.55, .92), (-.36, 1.04), (0, 1.03), (.36, 1.04), (.55, .92), (.56, .66), (.45, .52), (.46, .1), (.44, 0), (0, -.02)]
        s = cu.splines.new("NURBS"); s.points.add(len(P) - 1)
        for p, (x, z) in zip(s.points, P):
            p.co = (x * k, (z - .5) * k, 0, 1)
        s.use_cyclic_u, s.order_u, s.resolution_u = True, 3, 10
        o = ak.link(bpy.data.objects.new(nm, cu)); cu.materials.append(m); o.parent = body
        o.rotation_euler = (PI / 2, 0, 0); o.location = (0, y, .53); return o
    bread("crust", 1.0, .10, mat("b06a2c", .7, .05), 0, .05)
    bread("crumb", .86, .02, mat("f2cf8d", .85, 0), -.145, .02)
    rbox("butter", (.30, .07, .26), .03, mat("ffe07a", .25, .7, sss=.2), body, (.0, -.17, 1.06), 4).rotation_euler = (0, .2, 0)
    fr = lambda x, z: -.185
    return Racer(name, {"top": 9, "sink": .45}, "b06a2c", fr, [(-.5, .42), (.5, .42)], [-.22, .22], .42,
                 [(-.19, .72, .185), (.19, .72, .185)], (0, .46, .17), iris="6b4a2a", lid="e2b46c", shoe2="3d7fa8", **kw)


def envelope(name="Bill", **kw):
    root, body = _base(name)
    rbox("env", (1.24, .16, .84), .06, mat("fdfaf0", .6, .1), body, (0, 0, .46), 5)
    ln = mat("c9bfa6", .7, 0)
    tube("flap", [(-.57, -.088, .82), (-.02, -.10, .47), (0, -.10, .455), (.02, -.10, .47), (.57, -.088, .82)], .012, ln, body)
    rbox("stamp", (.2, .02, .24), .008, mat("d8503c", .6, .1), body, (.46, -.088, .7), 2)
    fr = lambda x, z: -.085
    return Racer(name, {"top": 9, "sink": .45}, "fdfaf0", fr, [(-.6, .4), (.6, .4)], [-.27, .27], .42,
                 [(-.19, .66, .185), (.19, .66, .185)], (0, .37, .16), iris="3d7fa8", lid="d9cfb4", skin="8a93a8", shoe2="e8b04a", **kw)


MAKERS = {"word": word_racer, "ai": ai_ball, "cup": cup, "cupcake": cupcake, "pot": pot, "clock": clock, "toast": toast, "envelope": envelope}
