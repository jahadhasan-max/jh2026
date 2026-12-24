"""Shared pieces for the AI-native concepts: an architect's plaster model, a line-shaft factory, and one kind of light."""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".claude", "skills", "blender", "lib"))
import bpy
from mathutils import Euler, Matrix, Vector
import agentkit as ak

PI = math.pi
MINT = "4df2a4"
_m = {}


def start(res=(1920, 1080), samples=48, exposure=0.0, view="AgX", look="AgX - Medium High Contrast"):
    _m.clear()
    ak.reset((1, 2))
    s = ak.render_settings(res=res, samples=samples, look="None", bounces=6)
    s.view_settings.view_transform, s.view_settings.exposure = view, exposure
    s.view_settings.look = look
    s.render.use_motion_blur = False
    c = s.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 3, 3, 4
    c.use_adaptive_sampling, c.adaptive_threshold = True, .08
    c.denoising_prefilter, c.denoising_quality = "ACCURATE", "HIGH"
    c.sample_clamp_indirect = 6
    return s


def mat(name, hexc="cccccc", rough=.6, metal=0.0, emit=0.0, bump=0.0, scale=6.0, vary=0.0, coat=0.0, light=False):
    if name in _m:
        return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = tuple(ak.hex_color(hexc))[:3] + (1,)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value, b.inputs["Coat Weight"].default_value = rough, metal, coat
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, emit
    if not light:
        m.cycles.emission_sampling = "NONE"
    if bump or vary:
        tc, n = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, 9, .62
        geo = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .02
            nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        if vary:
            r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
            e[0].position, e[1].position = .32, .70
            e[0].color, e[1].color = tuple(x * (1 - vary) for x in c[:3]) + (1,), tuple(min(1, x * (1 + vary * .6)) for x in c[:3]) + (1,)
            nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    _m[name] = m
    return m


def choose(m, kind, thin=False):
    """m may be one material or a palette {main, wood, metal, cloth}."""
    if not isinstance(m, dict): return m
    return m["metal"] if kind == "rod" else m["wood"] if kind == "box" and thin else m["main"]


def put(name, me, at, m, bevel=0.0, seg=2, smooth=False):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.matrix_world = at
    if m and not me.materials:
        me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.harden_normals = bevel, seg, "ANGLE", False
    return o


class Place:
    """A little coordinate system: everything built inside it moves together."""
    def __init__(self, x=0, y=0, z=0, yaw=0, s=1.0):
        self.m = Matrix.Translation((x, y, z)) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)

    def at(self, loc, rot=(0, 0, 0)):
        return self.m @ Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4()

    def box(self, size, loc, m, rot=(0, 0, 0), bevel=.015):
        x, y, z = (v / 2 for v in size)
        me = bpy.data.meshes.new("box")
        me.from_pydata([(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        return put("box", me, self.at(loc, rot), choose(m, "box", min(size) < .125), min(bevel, min(size) * .3))

    def lathe(self, prof, loc, m, rot=(0, 0, 0), n=40, caps=True):
        v, f = [], []
        for r, z in prof:
            v += [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)]
        for q in range(len(prof) - 1):
            f += [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for i in range(n)]
        ring = not caps or tuple(prof[0]) == tuple(prof[-1])                    # closed section: a tyre, not a drum
        if not ring and prof[0][0] > 1e-4: f.append(tuple(range(n - 1, -1, -1)))
        if not ring and prof[-1][0] > 1e-4: f.append(tuple((len(prof) - 1) * n + i for i in range(n)))
        me = bpy.data.meshes.new("lathe"); me.from_pydata(v, [], f)
        o = put("lathe", me, self.at(loc, rot), choose(m, "lathe"), .008, 2, True)
        try:
            me.set_sharp_from_angle(angle=math.radians(38))
        except Exception:
            pass
        return o

    def cyl(self, r, h, loc, m, axis="z", n=40):
        rot = {"z": (0, 0, 0), "x": (0, PI / 2, 0), "y": (PI / 2, 0, 0)}[axis]
        return self.lathe([(r, -h / 2), (r, h / 2)], loc, m, rot, n)

    def rod(self, a, b, r, m):
        a, b = Vector(a), Vector(b); d = b - a
        q = d.to_track_quat("Z", "Y").to_euler()
        return self.lathe([(r, 0), (r, d.length)], a, choose(m, "rod"), tuple(q), 14)

    def ball(self, r, loc, m, squash=1.0):
        k = 14
        return self.lathe([(max(1e-5, r * math.sin(PI * i / k)), -r * squash * math.cos(PI * i / k)) for i in range(k + 1)], loc, m, n=28)


# ---- five places people work, in plaster --------------------------------------
def person(p, x, y, m, yaw=0, h=1.7):
    if isinstance(m, dict): m["n"] = m.get("n", 0) + 1; m = m["cloth"][m["n"] % len(m["cloth"])]
    q = [(.12, 0), (.15, .06), (.13, .45), (.17, .85), (.15, 1.02), (.215, 1.30), (.19, 1.42), (.07, 1.47), (.06, 1.52)]
    k = h / 1.75
    p.lathe([(r * k, z * k) for r, z in q], (x, y, 0), m, n=28)
    p.ball(.112 * k, (x, y, 1.63 * k), m, 1.15)


def bakery(p, m, glow=None, people=True):
    p.box((1.5, 1.1, 2.0), (-1.0, .75, 1.0), m); p.box((1.7, 1.25, .14), (-1.0, .75, 2.06), m); p.cyl(.16, .9, (-1.0, .9, 2.5), m)
    p.box((1.0, .10, .52), (-1.0, .175, 1.12), glow or mat("dark", "191a1a", .8), bevel=.05); p.box((1.12, .10, .08), (-1.0, .15, .80), m)
    p.box((2.4, .75, .92), (.55, -.55, .46), m); p.box((2.55, .88, .06), (.55, -.55, .95), m)
    for i in range(5):
        p.ball(.15, (-.35 + i * .43, -.55 + .06 * (-1) ** i, 1.06), m, .62)
    for k in range(4):
        p.box((.9, .5, .03), (1.15, .85, .45 + k * .42), m)
        for j in range(3): p.ball(.09, (.85 + j * .3, .85, .52 + k * .42), m, .7)
    for sx in (.7, 1.6):
        for sy in (.61, 1.09): p.box((.04, .04, 1.95), (sx, sy, .975), m)
    if people: person(p, .1, .35, m)


def workshop(p, m, glow=None, people=True):
    p.box((2.5, .85, .10), (0, .1, .92), m)
    for sx in (-1.12, 1.12):
        for sy in (-.22, .42): p.box((.10, .10, .88), (sx, sy, .44), m)
    p.box((2.3, .6, .05), (0, .1, .25), m); p.box((2.6, .07, 1.35), (0, .72, 1.75), m)
    for i, (w, h) in enumerate(((.07, .55), (.05, .62), (.12, .40), (.05, .5), (.22, .22), (.06, .58), (.09, .36))):
        p.box((w, .05, h), (-1.0 + i * .33, .66, 1.95 - h / 2 + .12), m)
    p.box((.24, .34, .22), (.85, -.2, 1.07), m); p.rod((.85, -.45, 1.07), (.85, -.15, 1.07), .025, m)
    p.box((1.5, .22, .06), (-.35, .05, 1.0), m, (0, 0, .12)); p.box((.9, .16, .06), (-.2, .3, 1.0), m, (0, 0, -.2))
    p.lathe([(.17, .62), (.17, .67)], (-.3, -.95, 0), m); [p.rod((-.3 + .16 * math.cos(a), -.95 + .16 * math.sin(a), 0), (-.3 + .1 * math.cos(a), -.95 + .1 * math.sin(a), .63), .017, m) for a in (0, 2.1, 4.2)]
    if glow: p.box((1.8, .10, .04), (0, .55, 2.5), glow)
    if people: person(p, .45, -.72, m)


def clinic(p, m, glow=None, people=True):
    p.box((.72, 1.9, .16), (0, 0, .82), m, bevel=.06); p.box((.72, .55, .14), (0, 1.02, .98), m, (.42, 0, 0), .06); p.box((.4, .8, .62), (0, .05, .42), m); p.box((.85, 1.3, .08), (0, .05, .05), m)
    p.box((1.0, .5, 1.0), (1.55, .75, .5), m); p.box((1.1, .56, .05), (1.55, .75, 1.03), m)
    for i in range(3): p.cyl(.07, .22, (1.25 + i * .25, .75, 1.16), m)
    p.rod((-1.0, .9, 0), (-1.0, .9, 2.1), .03, m); p.rod((-1.0, .9, 2.1), (-.1, .55, 2.35), .025, m); p.lathe([(.05, .16), (.26, 0), (.24, -.02)], (-.1, .55, 2.2), m)
    if glow: p.cyl(.21, .02, (-.1, .55, 2.17), glow)
    p.lathe([(.2, .5), (.2, .58)], (-.95, -.35, 0), m); p.cyl(.03, .5, (-.95, -.35, .25), m); p.cyl(.22, .04, (-.95, -.35, .02), m)
    if people: person(p, .85, -.35, m)


def kitchen(p, m, glow=None, people=True):
    p.cyl(.85, .06, (0, 0, .76), m, n=64); p.lathe([(.36, 0), (.34, .04), (.07, .10), (.07, .74)], (0, 0, 0), m)
    for i in range(4):
        a = PI / 4 + i * PI / 2; c = Place(); c.m = p.at((1.12 * math.cos(a), 1.12 * math.sin(a), 0), (0, 0, a - PI / 2))
        c.box((.44, .42, .05), (0, 0, .46), m); c.box((.44, .05, .5), (0, .2, .74), m)
        for sx in (-.19, .19):
            for sy in (-.18, .18): c.box((.04, .04, .45), (sx, sy, .225), m)
    for x, y in ((.3, .25), (-.35, .1), (.05, -.4)): p.lathe([(.05, 0), (.055, .1), (.045, .1), (.04, .02)], (x, y, .79), m)
    p.lathe([(.22, 0), (.27, .05), (.24, .05), (.2, .02)], (-.02, .02, .79), m)
    p.rod((0, 0, 2.15), (0, 0, 3.4), .012, m); p.lathe([(.04, .28), (.34, 0), (.32, -.01), (.03, .25)], (0, 0, 1.9), m)
    if glow: p.ball(.09, (0, 0, 1.96), glow)
    if people: person(p, 1.35, -1.1, m); person(p, -1.5, -.4, m, h=1.15)


def study(p, m, glow=None, people=True):
    p.box((1.9, .8, .06), (0, 0, .74), m)
    for sx in (-.85, .85): p.box((.06, .7, .71), (sx, 0, .355), m)
    p.box((.62, .42, .02), (0, -.05, .785), m); p.box((.62, .02, .40), (0, .18, .97), m, (-.22, 0, 0)); p.box((.56, .012, .34), (0, .165, .97), glow or m, (-.22, 0, 0), .004)
    p.box((1.5, .32, 2.1), (-.1, 1.05, 1.05), mat("shelf", "8d8c86", .8)); r = random.Random(3)
    for k in range(4):
        p.box((1.52, .36, .05), (-.1, 1.0, .12 + k * .5), m); x = -.78
        while x < .5:
            w, h = r.uniform(.04, .09), r.uniform(.24, .38); p.box((w, .24, h), (x + w / 2, .92, .15 + k * .5 + h / 2), m, bevel=.004); x += w + .008
    p.box((.5, .5, .08), (0, -.75, .47), m, bevel=.03); p.box((.5, .07, .55), (0, -1.0, .82), m, (.12, 0, 0), .03); p.cyl(.035, .4, (0, -.75, .23), m); p.cyl(.28, .04, (0, -.75, .02), m)
    p.lathe([(.05, 0), (.055, .1), (.045, .1), (.04, .02)], (.6, -.1, .77), m); p.box((.24, .3, .05), (-.6, .05, .80), m, (0, 0, .2))
    if people: person(p, 1.35, -.5, m)


PLACES = [bakery, workshop, kitchen, clinic, study]


def tree(x, y, z, h=2.6, seed=1, leaf=None, bark=None, grow=1.0):
    r = random.Random(seed); p = Place(x, y, z, r.uniform(0, 6)); tips = []
    def limb(a, d, ln, rad, k):
        b = a + d * ln; p.rod(a, b, rad, bark)
        if k == 0: tips.append(b); return
        for _ in range(3 if k > 1 else 2):
            nd = (d + Vector((r.uniform(-.75, .75), r.uniform(-.75, .75), r.uniform(-.05, .45)))).normalized(); limb(b, nd, ln * r.uniform(.58, .78), rad * .62, k - 1)
    limb(Vector((0, 0, 0)), Vector((r.uniform(-.12, .12), r.uniform(-.12, .12), 1)).normalized(), h * .36, h * .026, 3)
    v, f = [], []
    for t in tips:
        for _ in range(int(46 * grow)):
            c = t + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))) * h * .072
            u = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); w = u.orthogonal().normalized(); a, b = h * .021, h * .0085
            n = len(v); v += [tuple(c - u * a), tuple(c + w * b), tuple(c + u * a), tuple(c - w * b)]; f.append((n, n + 1, n + 2, n + 3))
    if f:
        me = bpy.data.meshes.new("leaves"); me.from_pydata(v, [], f); put("leaves", me, p.m, leaf)


def grass(points, m, h=.22, seed=1, blades=16):
    r = random.Random(seed); v, f = [], []
    for c in points:
        for _ in range(blades):
            a = r.uniform(0, 6.28); b = Vector(c) + Vector((r.gauss(0, .06), r.gauss(0, .06), 0)); lean = Vector((math.cos(a), math.sin(a), 0)); hh = h * r.uniform(.5, 1.2); s = Vector((-lean.y, lean.x, 0)) * .008
            n = len(v); v += [tuple(b - s), tuple(b + s), tuple(b + lean * hh * .35 + Vector((0, 0, hh)))]; f.append((n, n + 1, n + 2))
    me = bpy.data.meshes.new("grass"); me.from_pydata(v, [], f); put("grass", me, Matrix(), m)


def camera(loc, aim, lens=35, fstop=4.0, focus=None, roll=0):
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); s = bpy.context.scene
    s.collection.objects.link(cam); s.camera = cam
    d = Vector(aim) - Vector(loc); cam.location = loc; cam.rotation_euler = (d.to_track_quat("-Z", "Y").to_matrix() @ Euler((0, 0, roll)).to_matrix()).to_euler()
    cd.lens, cd.clip_end = lens, 400; cd.dof.use_dof, cd.dof.aperture_fstop = True, fstop
    cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length if focus else d.length
    return cam


def fly(keys, end, soft=9.0, fstop=5.6):
    """One smooth camera through (frame, position, aim, lens, focus) keys: joined, then smoothed, so speed never jumps."""
    import numpy as np
    s = bpy.context.scene; F_ = np.arange(-60, end + 64); fr = [k[0] for k in keys]; g = np.exp(-.5 * (np.arange(-50, 51) / soft) ** 2); g /= g.sum(); cols = []
    ang = [(math.degrees(math.atan2(a[2] - l[2], math.hypot(a[0] - l[0], a[1] - l[1]))), math.degrees(math.atan2(a[1] - l[1], a[0] - l[0]))) for _, l, a, _, _ in keys]
    for v in [[k[1][i] for k in keys] for i in range(3)] + [[q[0] for q in ang], [q[1] for q in ang], [k[3] for k in keys], [k[4] for k in keys]]: cols.append(np.convolve(np.pad(np.interp(F_, fr, v), 50, mode="edge"), g, "valid")[61:61 + end + 2])
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); s.collection.objects.link(cam); s.camera = cam; cd.clip_start, cd.clip_end, cd.dof.use_dof = .02, 400, True; prev = None; path_ = np.array(cols).T
    for f in range(1, end + 3):
        x, y, z, p, yw, lens, fd = path_[f - 1]; p, yw = math.radians(p), math.radians(yw); d = Vector((math.cos(p) * math.cos(yw), math.cos(p) * math.sin(yw), math.sin(p))); q = d.to_track_quat("-Z", "Y"); e_ = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ"); prev = e_
        ak.key(cam, "location", f, (x, y, z), "LINEAR"); ak.key(cam, "rotation_euler", f, e_, "LINEAR"); ak.key(cd, "lens", f, lens, "LINEAR"); cd.dof.focus_distance, cd.dof.aperture_fstop = fd, fstop; cd.dof.keyframe_insert("focus_distance", frame=f)
    return path_


def shoot(path):
    s = bpy.context.scene; s.render.filepath = os.path.abspath(path); s.frame_set(1)
    bpy.ops.render.render(write_still=True)
