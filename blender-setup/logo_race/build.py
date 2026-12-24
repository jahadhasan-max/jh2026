"""concept JSON -> animated Blender scene. Used through the Blender MCP (build(...)) or bpyrun build.py."""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import agentkit as ak
import racers as R
import sets as S
from mathutils import Vector
from racers import PI, ball, mat, mesh_obj, rbox, tube, word

FPS = 24


def wipe():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
              bpy.data.node_groups, bpy.data.worlds, bpy.data.actions, bpy.data.fonts):
        for x in list(c):
            c.remove(x)
    bpy.context.scene.timeline_markers.clear()
    R.clear_caches()


def steps(a, b, n):
    """Frames a..b every n, always ending on b with a held key (keeps motion blur inside the shot)."""
    fs = list(range(a, b, n)) + [b]
    return [(f, "CONSTANT" if f == b else "LINEAR") for f in fs]


def lerp(a, b, u):
    return [p + (q - p) * u for p, q in zip(a, b)]


def at(p, u):
    """Position along a cast entry at shot fraction u. path = [[u, x, y, z], ...], eased between points."""
    q = p.get("path")
    if not q:
        return lerp(p["from"], p.get("to", p["from"]), u)
    for a, b in zip(q, q[1:]):
        if a[0] <= u <= b[0]:
            v = (u - a[0]) / max(1e-6, b[0] - a[0])
            return lerp(a[1:], b[1:], v * v * (3 - 2 * v))
    return list(q[-1][1:])


# ------------------------------------------------------------------ effects

def fx_confetti(f0, f1, o, rnd):
    cx, cy, cz = o.get("at", (0, -2, 6)); w, d = o.get("spread", (7, 5))
    cols = [mat(c, .5, .3) for c in ("e9b591", "1f8f6b", "f7f5ed", "f4c84a", "c4532c", "5aa7c9")]
    st = f0 + o.get("start", 0)
    burst = o.get("burst", False)
    for i in range(o.get("n", 260)):
        p = mesh_obj("confetti", [(-.07, -.045, 0), (.07, -.045, 0), (.07, .045, .015), (-.07, .045, .015)], [(0, 1, 2, 3)], cols[i % 6], smooth=False)
        x, y, z = cx + rnd.uniform(-w, w), cy + rnd.uniform(-d, d), cz + rnd.uniform(-1, 5)
        r, sp, vf, sw = [rnd.uniform(0, 6) for _ in range(3)], [rnd.uniform(-9, 9) for _ in range(3)], rnd.uniform(1.1, 2.0), rnd.uniform(.2, .7)
        side, vx, vz = rnd.choice((-1, 1)), rnd.uniform(2, 7), rnd.uniform(6, 11)
        ak.key(p, "location", f0 - 1, (0, 0, -60), "CONSTANT")
        ak.key(p, "location", f1 + 1, (0, 0, -60), "CONSTANT")
        for f, ip in steps(st, f1, 2):
            t = (f - st) / FPS
            if burst:
                e = 1 - math.exp(-1.6 * t)
                q = (cx + side * w - side * vx * e, cy + (y - cy) * e, max(.03, cz + vz * e * .75 - vf * t))
            else:
                q = (x + sw * math.sin(t * 3 + i), y, max(.03, z - vf * t))
            ak.key(p, "location", f, q, ip)
            if q[2] > .03:
                ak.key(p, "rotation_euler", f, [a + b * t for a, b in zip(r, sp)], ip)


def fx_dust(f0, f1, racers, shot, rnd):
    m = mat("fbeedb", .54, 0)
    nt = m.node_tree                    # densest facing the camera, fading to nothing at the rim
    lw, pw, mu = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    lw.inputs["Blend"].default_value = .5
    pw.operation, pw.inputs[0].default_value = "SUBTRACT", 1.0
    mu.operation, mu.inputs[1].default_value = "MULTIPLY", .30
    nt.links.new(lw.outputs["Facing"], pw.inputs[1]); nt.links.new(pw.outputs[0], mu.inputs[0])
    nt.links.new(mu.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])
    for name, c in shot["cast"].items():
        if c.get("action", "run") != "run":
            continue
        for f in range(f0 - 10, f1, 5):
            p = at(c, max(0, (f - f0) / (f1 - f0)))
            for k in range(4):
                b = ball("puff", m, .001, (p[0] + rnd.uniform(-.35, .35), p[1] + .35 + rnd.uniform(0, .3), p[2] + .12))
                s = rnd.uniform(.08, .26) * shot.get("dust", 1)
                g0 = max(f, f0)
                ak.key(b, "scale", f0 - 1, (0, 0, 0), "CONSTANT")
                ak.key(b, "scale", g0, (s * .4,) * 3 if g0 == f else (s,) * 3, "LINEAR")
                ak.key(b, "scale", g0 + 5, (s,) * 3, "LINEAR")
                ak.key(b, "scale", g0 + 13, (0, 0, 0), "CONSTANT")
                ak.key(b, "location", g0, b.location[:], "LINEAR")
                ak.key(b, "location", g0 + 13, (b.location.x, b.location.y + .5, b.location.z + .3), "LINEAR")
                if g0 + 13 > f1:
                    ak.key(b, "scale", f1 + 1, (0, 0, 0), "CONSTANT")


class Paper:
    """The paperwork avalanche: a rolling breaker of sheets that can turn into paper planes."""

    def __init__(self, n=420):
        self.rnd = random.Random(21)
        ms = [mat("fffdf6", .8, 0), mat("fff3d6", .8, 0), mat("e8f0ff", .8, 0), mat("ffe0d6", .8, 0)]
        ln = mat("8b93a8", .8, 0)
        meshes = []
        for m in ms:
            ys = [0]                       # rows alternate wide paper / thin ruled line
            for q in range(9):
                ys += [q * .1 + .085, q * .1 + .1]
            ys += [1]
            v = [(-.36 + .72 * i / 6, -.48 + .96 * yy, .10 * math.sin(i * .8) * math.cos(yy * 4.2)) for yy in ys for i in range(7)]
            f = [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(len(ys) - 1) for i in range(6)]
            o = mesh_obj("sheet", v, f, m, mats=[m, ln], idx=[1 if (n // 6) % 2 == 1 and 0 < n % 6 < 5 else 0 for n in range(len(f))])
            meshes.append(o.data); bpy.data.objects.remove(o)
        pv = [(0, -.6, 0), (-.34, .42, .06), (0, .42, 0), (.34, .42, .06), (0, .42, -.18)]
        po = mesh_obj("plane", pv, [(0, 2, 1), (0, 3, 2), (0, 4, 2)], mat("fffaf0", .8, 0, .42), smooth=False)
        self.plane = po.data; bpy.data.objects.remove(po)
        r = self.rnd
        self.s = [dict(o=ak.link(bpy.data.objects.new("paper", meshes[i % 4])), x=r.uniform(-4.6, 4.6), r=r.uniform(.5, 2.3) ** .9, a=r.uniform(0, 6.28),
                       w=r.uniform(2.2, 3.6), d=r.uniform(0, 7), rot=[r.uniform(0, 6) for _ in range(3)], sp=[r.uniform(-4, 4) for _ in range(3)],
                       k=r.uniform(.8, 1.35)) for i in range(n)]
        self.p = [dict(o=ak.link(bpy.data.objects.new("pplane", self.plane)), x=r.uniform(-5.5, 5.5), y=r.uniform(-2, 16), z=r.uniform(2.0, 6.8), ph=r.uniform(0, 6), k=r.uniform(.9, 1.5)) for i in range(60)]
        self.away(-5, 100000)

    def away(self, a, b):
        for s in self.s + self.p:
            for f in (a, b):
                ak.key(s["o"], "location", f, (0, 0, -80), "CONSTANT")

    def wave(self, f0, f1, y0, y1, h=1.0):
        for s in self.s:
            for f, ip in steps(f0, f1, 2):
                t = (f - f0) / FPS
                y = y0 + (y1 - y0) * min(1.05, (f - f0) / (f1 - f0))
                a = s["a"] - s["w"] * t
                k = max(.25, 1 - s["d"] / 11)
                py = y + s["d"] * 1.25 + s["r"] * math.cos(a) * k
                pz = max(.12, h * (1.9 * k + s["r"] * math.sin(a) * k - (.9 if s["d"] > 4 else 0)))
                ak.key(s["o"], "location", f, (s["x"] * 1.02, py, pz), ip)
                ak.key(s["o"], "rotation_euler", f, [p + q * t for p, q in zip(s["rot"], s["sp"])], ip)
                if f == f0:
                    ak.key(s["o"], "scale", f, (s["k"],) * 3, "CONSTANT")

    def planes(self, f0, f1, vy, z=0.0):
        for s in self.p:
            for f, ip in steps(f0, f1, 2):
                t = (f - f0) / FPS
                ak.key(s["o"], "location", f, (s["x"] + .5 * math.sin(t * 1.6 + s["ph"]), s["y"] + vy * t, s["z"] + z + .35 * math.sin(t * 2.2 + s["ph"])), ip)
                ak.key(s["o"], "rotation_euler", f, (.12 * math.cos(t * 2.2 + s["ph"]) - .1, .45 * math.cos(t * 1.6 + s["ph"]), .2 * math.cos(t * 1.6 + s["ph"])), ip)
                if f == f0:
                    ak.key(s["o"], "scale", f, (s["k"],) * 3, "CONSTANT")


class Prop:
    """Object group that exists only in the shots that ask for it."""

    def __init__(self, name):
        self.e = ak.empty(name)
        ak.key(self.e, "location", -5, (0, 0, -90), "CONSTANT")

    def on(self, f0, f1, loc, frm=None, over=14):
        if frm:
            ak.key(self.e, "location", f0, frm, "BEZIER"); ak.key(self.e, "location", f0 + over, loc, "CONSTANT")
        else:
            ak.key(self.e, "location", f0, loc, "CONSTANT")
        ak.key(self.e, "location", f1 + 1, (0, 0, -90), "CONSTANT")


def wordmark(parent, size, m, disc, mark, y=0, z=0, depth=.10, bevel=.02, ring=None):
    """Brand lockup: round 'ai' badge beside the bold sans wordmark."""
    t = word("AI Is The Business", size, m, parent, depth, bevel, (0, y, z), bold=True, align="LEFT")
    bpy.context.view_layer.update()
    w, r = t.dimensions.x, size * .62
    x0 = -(w + r * 2.5) / 2
    t.location.x = x0 + r * 2.5
    b = R.lathe("badge", [(r * .98, -.10), (r, -.06), (r, .06), (r * .97, .10)], disc, parent, 96)
    b.rotation_euler, b.location = (PI / 2, 0, 0), (x0 + r, y, z + size * .36)
    a = word("ai", r * 1.12, mark, parent, .03, .006, (x0 + r, y - .11, z + size * .36 - r * .40), bold=True)
    return w + r * 2.5


# ------------------------------------------------------------------ build

def build(path, out=None, res=(1280, 720), samples=12):
    C = json.load(open(path))
    wipe()
    total = sum(s["frames"] for s in C["shots"])
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, total, FPS
    ak.render_settings(res=res, samples=samples, look=C.get("look", "AgX - Medium High Contrast"))
    cy = sc.cycles                      # tuned for a 4-core CPU: about half the time of the defaults, same look
    cy.use_fast_gi, cy.fast_gi_method, cy.ao_bounces_render = True, "REPLACE", 1
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 3, 1, 2
    cy.adaptive_threshold, cy.denoising_quality = .1, "FAST"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter, sc.render.motion_blur_position = .28, "START"
    if C.get("view"):
        sc.view_settings.look = "None"
    sc.view_settings.view_transform = C.get("view", "AgX")
    sc.view_settings.exposure = C.get("exposure", .35)
    ak.bloom(threshold=C.get("bloom", [1.4, .25])[0], strength=C.get("bloom", [1.4, .25])[1], size=.55, dispersion=.004)
    S.SETS[C["set"]](total)
    cast = {n: R.MAKERS[c["kind"]](n, **{k: v for k, v in c.items() if k not in ("kind", "role")}) for n, c in C["cast"].items()}
    rnd = random.Random(3)
    uses = lambda k: any(k in s.get("fx", {}) for s in C["shots"])
    paper = Paper() if uses("wave") or uses("planes") else None
    # finish ribbon, two halves hinged on the posts
    hw = {"stadium": 6.1, "mainstreet": 5.4, "tabletop": 3.7}[C["set"]]
    rib = []
    for s in (-1, 1):
        e = ak.empty("ribbon", (s * hw, 0, 1.15))
        rbox("rib", (hw, .02, .2), .005, mat("f4c84a" if C["set"] != "tabletop" else "e2675f", .5, .2), e, (-s * hw / 2, 0, 0), 1)
        rib.append((s, e))
    podium = signp = moon = None
    if uses("podium"):
        podium = Prop("podium")
        rbox("pod", (6.6, 1.5, 1.95), .12, mat("1f5a45", .4, .4), podium.e, (0, 0, .975), 5)
        rbox("podt", (6.7, 1.6, .12), .05, mat("e9b591", .5, .2), podium.e, (0, 0, 1.95), 3)
    if uses("sign"):
        signp = Prop("sign")
        w = wordmark(signp.e, .98, mat("fff1cf", .4, .2, .55), mat("f7f5ed", .5, .1, .5), mat("193d32", .5, 0), z=.0, y=-.28)
        rbox("panel", (w + 1.1, .36, 1.75), .18, mat("193d32", .35, .5), signp.e, (0, 0, .36), 6)
        n = 44
        for i in range(n):
            for z in (-.38, 1.10):
                ball("mb", mat("ffcf7a", .3, 0, 14), .06, (-(w + .8) / 2 + (w + .8) * i / (n - 1), -.2, z), signp.e)
        for z in (-.02, .36, .74):
            for s in (-1, 1):
                ball("mb", mat("ffcf7a", .3, 0, 14), .06, (s * (w + .8) / 2, -.2, z), signp.e)
        for s in (-1, 1):
            tube("chain", [(s * 3.6, 0, 1.1), (s * 3.6, 0, 4), (s * 3.6, 0, 12)], .04, mat("23322c", .4, .5), signp.e)
    if uses("moon"):
        moon = Prop("moon")
        R.lathe("moondisc", [(3.7, -.1), (3.75, 0), (3.7, .1)], mat("ffeec2", 1, 0, 2.6), moon.e, 128).rotation_euler = (PI / 2, 0, 0)
        word("ai", 4.3, mat("193d32", .6, 0), moon.e, .05, .02, (0, -.2, -1.5), bold=True)
        moon.e.scale = (1.4,) * 3
        nsign = Prop("nightsign")
        word("AI Is The Business", .98, mat("ffe2ae", .5, 0, 1.5), nsign.e, .05, .012, (0, 0, 0), bold=True)
        rbox("npanel", (9.7, .16, 1.35), .3, mat("0d1a30", .35, .6), nsign.e, (0, .34, .34), 8)
        rbox("nrim", (9.9, .10, 1.55), .36, mat("ffc874", .4, .2, 1.4), nsign.e, (0, .42, .34), 8)
    aig = None
    if uses("aiglow"):
        aig = ak.link(bpy.data.objects.new("aiglow", bpy.data.lights.new("aiglow", "POINT")))
        aig.data.color, aig.data.shadow_soft_size = ak.hex_color("ffdf9e"), .5
        halo = ball("halo", mat("ffe3a0", 1, 0, 9), .001)
    lamps = [(o, o.data.energy) for o in bpy.data.objects if o.get("fx") == "lamp"]

    f0, info = 1, []
    for si, sh in enumerate(C["shots"]):
        n = sh["frames"]; f1 = f0 + n - 1
        fx = sh.get("fx", {})
        cam = sh["camera"]
        k = cam["keys"]
        fr = [f0 + round((n - 1) * i / max(1, len(k) - 1)) for i in range(len(k))]
        c = ak.camera(f"{si + 1}_{sh['id']}", cam["lens"], [(f, a, b) for f, (a, b) in zip(fr, k)], cam.get("fstop", 4), interp=cam.get("interp", "LINEAR"))
        if "focus" in cam:
            c.data.dof.focus_object = cast[cam["focus"]].body
        ak.cut(f0, c)
        for name, rc in cast.items():
            p = sh["cast"].get(name)
            if p is None:
                for f in (f0, f1):
                    ak.key(rc.root, "location", f, (0, 0, -100), "CONSTANT")
                continue
            for f in range(f0, f1 + 1):
                u, t = (f - f0) / max(1, n - 1), (f - f0) / FPS
                pos = at(p, u)
                act = p.get("action", "run"); ex = p.get("expr", "happy"); look = p.get("look", (0, 0))
                for w in p.get("then", []):          # [u, {"action":..., "expr":..., "look":...}]
                    if u >= w[0]:
                        act, ex, look = w[1].get("action", act), w[1].get("expr", ex), w[1].get("look", look)
                pos = list(pos)
                arc = p.get("arc")
                if arc:
                    a0, a1, h = arc
                    if a0 <= u <= a1:
                        v = (u - a0) / (a1 - a0); pos[2] += 4 * h * v * (1 - v)
                bf = (f * 1 + p.get("phase", 0) * 40) % 58
                rc.pose(f, t, pos, p.get("yaw", 0), act, ex, look, p.get("amp", 1), p.get("cad", 2.4), p.get("phase", 0), p.get("size", 1),
                        1 if bf < 3 and act != "crouch" else 0, p.get("lean"), p.get("tilt", 0), hold=f == f1)
        if any(p.get("action", "run") == "run" for p in sh["cast"].values()):
            fx_dust(f0, f1, cast, sh, rnd)
        if "confetti" in fx:
            fx_confetti(f0, f1, fx["confetti"], rnd)
        if paper:
            paper.away(f0 - 1, f0 - 1)
            if "wave" in fx:
                paper.wave(f0, f1, *fx["wave"])
            if "planes" in fx:
                paper.planes(f0, f1, *fx["planes"])
            for grp, kk in ((paper.s, "wave"), (paper.p, "planes")):
                if kk not in fx:
                    for s in grp:
                        ak.key(s["o"], "location", f0, (0, 0, -80), "CONSTANT")
        br = fx.get("ribbon")        # fraction of the shot at which it breaks; absent = already open
        for s, e in rib:
            if br is None:
                ak.key(e, "location", f0, (s * hw, 0, 1.15 if fx.get("ribbon_up") else -70), "CONSTANT"); ak.key(e, "rotation_euler", f0, (0, 0, 0), "CONSTANT")
            else:
                fb = f0 + round(br * n)
                ak.key(e, "location", f0, (s * hw, 0, 1.15), "CONSTANT")
                ak.key(e, "rotation_euler", f0, (0, 0, 0), "CONSTANT"); ak.key(e, "rotation_euler", fb, (0, 0, 0), "BEZIER")
                ak.key(e, "rotation_euler", fb + 5, (0, -s * .35, -s * 1.35), "BEZIER"); ak.key(e, "rotation_euler", fb + 20, (0, s * 1.3, -s * 1.5), "CONSTANT")
        if podium and "podium" in fx:
            podium.on(f0, f1, fx["podium"])
        if signp and "sign" in fx:
            signp.on(f0, f1, fx["sign"]["to"], fx["sign"].get("from"), fx["sign"].get("over", 14))
        if moon and "moon" in fx:
            moon.on(f0, f1, fx["moon"]["at"], fx["moon"].get("from"), fx["moon"].get("over", 40))
            nsign.on(f0, f1, fx["moon"]["sign"])
        for o, e in lamps:
            L = fx.get("lamp", 1)
            L = L if isinstance(L, list) else [[0, L]]
            for u, v in L:
                ak.key(o.data, "energy", f0 + round(u * n), e * v, "CONSTANT")
        for m in S.DIM:
            sk = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            if "base" not in m:
                m["base"] = sk.default_value
            for u, v in fx.get("fairy", [[0, 1]]):
                f = f0 + round(u * n)
                sk.default_value = m["base"] * v
                sk.keyframe_insert("default_value", frame=f)
                ak.set_interp(m.node_tree, sk.path_from_id("default_value"), f, "CONSTANT")
        if aig:
            g = fx.get("aiglow", [[0, 0]])
            for u, v in g:
                ak.key(aig.data, "energy", f0 + round(u * n), v, "LINEAR")
            ak.key(aig.data, "energy", f1, g[-1][1], "CONSTANT")
            p = sh["cast"].get("Ai")
            if p:
                for f in range(f0, f1 + 1):
                    sc.frame_set(f)
                    ak.key(aig, "location", f, cast["Ai"].root.matrix_world @ Vector((0, -1.0, 1.9)), "LINEAR")
            else:
                ak.key(aig, "location", f0, (0, 0, -100), "CONSTANT")
        info.append({"id": sh["id"], "from": f0, "to": f1, "still": f0 + round(sh.get("still", .5) * (n - 1))})
        f0 = f1 + 1
    sc.world.light_settings.distance = 6
    for m in bpy.data.materials:        # glowing props are looks, not light sources: far less noise
        if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
            m.cycles.emission_sampling = "NONE"
    sc.frame_set(1)
    if out:
        ak.save(out)
    print(json.dumps({"concept": C["id"], "frames": total, "seconds": round(total / FPS, 1), "objects": len(bpy.data.objects), "shots": info}))
    return info


if __name__ == "__main__":
    a = ak.argv()
    build(a[0], a[1])
