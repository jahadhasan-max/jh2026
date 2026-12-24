"""Concept: Watershed. Pour AI over the old shape and it runs off. Reshape the ground and it reaches everything.
bpyrun watershed.py OUT_DIR [still names] [--small]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

N, R0, R1, GAP = 5, 2.35, 7.6, math.radians(1.1)
ANG = [162, 234, 306, 18, 90]                       # the order the water takes, walking down the spiral
STEP = .62
E = Vector


def sector(name, r0, r1, a0, a1, z0, z1, m, at=(0, 0, 0), bevel=.05, n=26):
    v = []
    for z in (z0, z1):
        for r in (r0, r1):
            v += [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n), z) for i in range(n + 1)]
    k = n + 1; A, B, C, D = 0, k, 2 * k, 3 * k; f = []
    for i in range(n):
        f += [(A + i, A + i + 1, B + i + 1, B + i), (C + i, D + i, D + i + 1, C + i + 1), (A + i, C + i, C + i + 1, A + i + 1), (B + i, B + i + 1, D + i + 1, D + i)]
    f += [(A, B, D, C), (A + n, C + n, D + n, B + n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    return put(name, me, Matrix.Translation(at), m, bevel, 3)


def water(falling=False):
    """Real water: dark and clear where it lies still, white and streaked where it falls."""
    key = "falls" if falling else "water"
    fresh = key not in __import__("kit")._m
    m = mat(key, "eaf4f3" if falling else "1d5a5c", .16 if falling else .035, coat=1.0)
    if fresh:
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        n, geo, mp, bp = (nt.nodes.new("ShaderNode" + k) for k in ("TexNoise", "NewGeometry", "Mapping", "Bump"))
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = (9, 7, .6) if falling else (2.6, 5, .9)
        mp.inputs["Scale"].default_value = (1, 1, .07) if falling else (1, 1, 1)
        nt.links.new(geo.outputs["Position"], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs["Vector"])
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = (.6, .03) if falling else (.35, .05)
        nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        if falling:
            r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[1].position = .34, .62; e[0].color, e[1].color = (.12,) * 3 + (1,), (1, 1, 1, 1)
            nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Alpha"])
    return m


def fall(p0, p1, width, m, throw=.35, seg=14):
    """A sheet of water leaving p0 and landing at p1."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; flat = Vector((d.x, d.y, 0))
    side = Vector((-flat.y, flat.x, 0)).normalized() * width / 2 if flat.length > 1e-4 else Vector((width / 2, 0, 0))
    v, f = [], []
    for i in range(seg + 1):
        t = i / seg; c = p0 + flat * (1 - (1 - t) ** 1.0) ** throw if flat.length > 1e-4 else p0.copy(); c.z = p0.z + d.z * t ** 1.9
        w = 1 - .12 * t; v += [tuple(c - side * w), tuple(c + side * w)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(seg)]
    me = bpy.data.meshes.new("fall"); me.from_pydata(v, [], f); put("fall", me, Matrix(), m, smooth=True)


def scene(res, samples, open_=0.0, pour=0.0, flow=0.0, lit=0.0, grow=0.0, seed=2):
    """open_: 0 scattered and closed, 1 joined into one descending spiral. flow: how many places the water has reached."""
    s = start(res, samples, .15, look="AgX - Medium High Contrast")
    rnd = random.Random(seed)
    stone = mat("stone", "d3cbbd", .82, 0, 0, .5, 3.0, .10)
    white, oak, iron = mat("white", "f1ede3", .6, bump=.05, scale=20), mat("oak", "8f785b", .5, bump=.12, scale=14, vary=.18), mat("iron", "2b2c2d", .4, .6)
    model = {"main": white, "wood": oak, "metal": iron, "cloth": [mat(f"c{i}", h, .8) for i, h in enumerate(("2f3b45", "9c6a52", "4a4f4c", "6b7560", "7d4a40", "394b63"))]}
    leaf, bark = mat("leaf", "6f8250", .5, vary=.25, scale=3), mat("bark", "6b5a48", .8, bump=.3, scale=18); leaf.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .0
    # sky: a clear, low morning
    wd = bpy.data.worlds.new("sky"); s.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    out_ = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], out_.inputs[0])
    tc, sep, ra = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    e = ra.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .0, (.80, .70, .60, 1), .55, (.30, .43, .58, 1); m_ = e.new(.10); m_.color = (.84, .74, .64, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .62
    floor = mat("floor", "cfc2b1", .9, 0, 0, .15, .8, .06); Place().box((900, 900, .2), (0, 0, -6.6), floor, bevel=0)
    w, wf = water(), water(True); warm = lambda on: mat("glow_on", "ffd9a0", .5, 0, 5, light=True) if on else mat("glow_off", "3a3a38", .7)
    # centre tower
    top = STEP * (N - 1) / 2 + 1.35
    Place().lathe([(1.95, -6.5), (1.95, top - .05), (1.90, top)], (0, 0, 0), stone, n=72)
    if open_ > .5: Place().lathe([(1.62, top - .10), (1.62, top + .012)], (0, 0, 0), w, n=64)
    for i, deg in enumerate(ANG):
        a = math.radians(deg); half = PI / N - GAP
        out = (1 - open_) * (1.9 + rnd.uniform(-.4, .9)); native_z = STEP * ((N - 1) / 2 - i) ; dry_z = rnd.uniform(-1.3, 1.6)
        z = native_z * open_ + dry_z * (1 - open_); off = Vector((math.cos(a) * out, math.sin(a) * out, 0)); tilt = (1 - open_) * rnd.uniform(-.10, .10)
        sector("s", R0, R1, a - half + tilt, a + half + tilt, -6.5, z, stone, off)
        lit_here = lit > i
        p = Place(off.x + 5.55 * math.cos(a), off.y + 5.55 * math.sin(a), z, a + PI / 2 if i in (1, 2) else a + PI / 2 + (.5 if i == 0 else -.5 if i == 3 else PI), .92)
        PLACES[i](p, model, warm(lit_here))
        if open_ > .9:                                                 # a channel cut along the inner edge, kerbed
            sector("k1", R0 + .02, R0 + .14, a - half, a + half, z - .1, z + .13, stone, bevel=.02); sector("k2", R0 + 1.02, R0 + 1.14, a - half, a + half, z - .1, z + .13, stone, bevel=.02)
            if flow > i:
                sector("w", R0 + .14, R0 + 1.02, a - half - .012, a + half + .012, z - .1, z + .055, w, bevel=0)

                edge = math.radians(deg + 36); mid = R0 + .58
                if i < N - 1 and flow > i + .5:
                    fall((mid * math.cos(edge - .03), mid * math.sin(edge - .03), z + .055), (mid * math.cos(edge + .07), mid * math.sin(edge + .07), z - STEP + .05), .84, wf)
                for q in (-.36, .36) if flow > i + .5 else ():            # and out to the people
                    aa = a + q * 1.25; r_ = Vector((math.cos(aa), math.sin(aa), 0)); mm = (R0 + 1.1 + R1) / 2
                    o = Place(r_.x * mm, r_.y * mm, z + .008, aa); o.box((R1 - R0 - 1.15, .15, .014), (0, 0, 0), w, bevel=0)
                    fall(r_ * (R1 - .02) + E((0, 0, z + .01)), r_ * (R1 + .28) + E((0, 0, -6.4)), .10, wf)
    if open_ > .9 and flow > 0:
        a = math.radians(ANG[0] - 10); r_ = Vector((math.cos(a), math.sin(a), 0))
        fall(r_ * 1.85 + E((0, 0, top)), r_ * (R0 + .5) + E((0, 0, STEP * 2 + .05)), .9, wf)
    if pour:
        prof = [(.30, top + .0), (.21, top + .5), (.19, top + 4), (.17, top + 14)]
        Place().lathe(prof, (0, 0, 0), wf, n=40)
        if open_ < .5:
            Place().lathe([(1.92, top + .004), (1.6, top + .03), (.5, top + .06), (.28, top + .18)], (0, 0, 0), w, n=64)
            for k in range(26):
                a = 2 * PI * k / 26 + rnd.uniform(-.09, .09); r_ = Vector((math.cos(a), math.sin(a), 0)); wd = rnd.uniform(.05, .42)
                fall(r_ * 1.88 + E((0, 0, top + .01)), r_ * rnd.uniform(2.05, 2.35) + E((0, 0, -6.45)), wd, wf)
    if grow:
        for i, deg in enumerate(ANG):
            z = STEP * ((N - 1) / 2 - i)
            if flow <= i + .5: continue
            for k, (q, rr, h) in enumerate(((-.50, 6.75, 2.5), (.50, 6.5, 3.1), (.47, 4.1, 1.7))):
                aa = math.radians(deg) + q; tree(rr * math.cos(aa), rr * math.sin(aa), z, h * grow, seed * 100 + i * 7 + k, leaf, bark, grow)
            pts = [(rad * math.cos(aa), rad * math.sin(aa), z) for q in (-.36, .36) for j in range(26) for rad in (3.6 + j * .152,) for aa in (math.radians(deg) + q * 1.25 + rnd.choice((-1, 1)) * .13 / rad,)]
            pts += [((R0 + 1.2) * math.cos(aa), (R0 + 1.2) * math.sin(aa), z) for aa in [math.radians(deg) + rnd.uniform(-.55, .55) for _ in range(34)]]
            grass(pts, leaf, .20 * grow, i)
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.angle, l.color = 5.4, math.radians(1.6), (1.0, .83, .64); o = bpy.data.objects.new("sun", l); s.collection.objects.link(o); o.rotation_euler = (math.radians(63), 0, math.radians(52))
    return s


STILLS = {
    "1_apart": (dict(open_=0), ((1.5, -27, 14), (0, .2, -.6), 46, 5.6)),
    "2_pour": (dict(open_=0, pour=1), ((-4.2, -17, 6.4), (.1, 0, 1.0), 38, 4)),
    "3_shift": (dict(open_=1, pour=1, flow=2.2, lit=2, grow=.55), ((-15, -15, 11), (-.8, -.4, .5), 42, 5.6)),
    "4_reach": (dict(open_=1, pour=1, flow=5, lit=5, grow=1), ((-3.0, -13.6, 3.6), (-1.6, -2.6, .75), 35, 2.8)),
    "5_whole": (dict(open_=1, pour=1, flow=5, lit=5, grow=1), ((8, -24, 11.5), (.1, .1, -.2), 46, 5.6)),
}
if __name__ == "__main__":
    args = ak.argv(); small = "--small" in args; args = [a for a in args if not a.startswith("--")]
    for name in args[1:] or STILLS:
        kw, cam = STILLS[name]
        scene((960, 540) if small else (1920, 1080), 16 if small else 20, **kw); camera(cam[0], cam[1], cam[2], cam[3]); shoot(f"{args[0]}/{name}.png"); print("SHOT", name, flush=True)
