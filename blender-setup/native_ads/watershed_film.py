"""Watershed, the film: one take. Starts inside the fountain, breaks the surface, pulls back, and the ground reshapes.
bpyrun watershed_film.py OUT.blend"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from floor_film import PEOPLE, folk, worker
from watershed import sector, fall, water, N, R0, R1, GAP, ANG, STEP

END, TOP = 288, STEP * 2 + 1.35
SURF, SHIFT, LOCK, RUN = 39, 164, 200, 194          # break the surface, stones move, stones lock, water runs
rnd = random.Random(2)
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, x)))


def made(fn):
    """Objects created while fn runs."""
    before = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in before]


def adopt(objs, parent):
    for o in objs:
        if o.parent is None and o is not parent: o.parent = parent


def show(o, f, base=(1, 1, 1)):
    ak.key(o, "scale", 1, (0, 0, 0), "CONSTANT"); ak.key(o, "scale", f, base, "CONSTANT")


def flowing(m, speed, axis):
    """Slide the noise through the water so it moves."""
    mp = next(n for n in m.node_tree.nodes if n.type == "MAPPING"); loc = mp.inputs["Location"]
    for f, v in ((1, 0), (END, speed * END / 24)):
        x = [0, 0, 0]; x[axis] = v; loc.default_value = x; loc.keyframe_insert("default_value", frame=f)
    ak.set_interp(m.node_tree, f'nodes["{mp.name}"].inputs[{list(mp.inputs).index(loc)}].default_value', 1, "LINEAR")


def flight():
    """Camera for every frame: position, look direction, lens. Keys are joined and then smoothed, so speed never jumps."""
    import numpy as np
    T_ = TOP; far = lambda loc, aim: (math.degrees(math.atan2(aim[2] - loc[2], math.hypot(aim[0] - loc[0], aim[1] - loc[1]))), math.degrees(math.atan2(aim[1] - loc[1], aim[0] - loc[0])))
    keys = [(1, (.86, -1.02, T_ - 1.30), 31, None, 17), (18, (.78, -1.10, T_ - .72), 25, None, 17.5), (31, (.72, -1.17, T_ - .17), 14, None, 18), (45, (.72, -1.26, T_ + .13), 3, None, 19), (60, (.92, -2.2, T_ + .72), -8, None, 21), (78, (1.55, -5.4, T_ + 1.9), -16, None, 24), (102, (2.6, -10.8, T_ + 3.8), -21.5, None, 28.5)]
    for f, loc, aim, lens in ((SHIFT, (3.6, -18.0, 8.6), (.1, .2, -.1), 34), (190, (-3.5, -20.5, 8.0), (0, 0, -.1), 36), (222, (-11.4, -10.6, 3.7), (-1.6, -1.2, .75), 32), (249, (-7.6, -14.8, 4.9), (-.6, -.5, .7), 33), (END, (6.2, -25.2, 11.2), (.1, .3, .55), 42)):
        p, y = far(loc, aim); keys.append((f, loc, p, y, lens))
    F_ = np.arange(-60, END + 61); fr = [k[0] for k in keys]; g = lambda sg: (lambda k: k / k.sum())(np.exp(-.5 * (np.arange(-40, 41) / sg) ** 2))
    yaw = [k[3] if k[3] is not None else far(k[1], (-.03, .0, 0))[1] for k in keys]; cols = []
    for v in [[k[1][i] for k in keys] for i in range(3)] + [[k[2] for k in keys], yaw, [k[4] for k in keys]]:
        x = np.interp(F_, fr, v); lo, hi = np.convolve(np.pad(x, 40, mode="edge"), g(6.5), "valid"), np.convolve(np.pad(x, 40, mode="edge"), g(12), "valid"); w_ = np.clip((F_ - 60) / 50, 0, 1); cols.append((lo * (1 - w_) + hi * w_)[61:61 + END + 3])
    return np.array(cols).T


CAM = None


def ceiling_mat():
    """The surface seen from below: daylight broken up by ripples."""
    m = mat("ceiling", "000000", 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    geo, n, mp, v, r = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "TexNoise", "Mapping", "TexVoronoi", "ValToRGB")); add = nt.nodes.new("ShaderNodeVectorMath")
    nt.links.new(geo.outputs["Position"], mp.inputs[0]); n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 2.6, 4; nt.links.new(mp.outputs[0], n.inputs["Vector"]); nt.links.new(mp.outputs[0], add.inputs[0]); nt.links.new(n.outputs["Color"], add.inputs[1]); nt.links.new(add.outputs[0], v.inputs["Vector"])
    v.feature, v.inputs["Scale"].default_value = "SMOOTH_F1", 3.4; e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .12, (.86, 1.0, .97, 1), .60, (.02, .22, .27, 1); k = e.new(.34); k.color = (.12, .56, .60, 1)
    nt.links.new(v.outputs["Distance"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.2; m.cycles.emission_sampling = "AUTO"
    return m


def basin_mat():
    """Wet stone with light dancing on it."""
    m = mat("basin", "2b7f83", .5); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    geo, n, mp, v, r = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "TexNoise", "Mapping", "TexVoronoi", "ValToRGB")); add = nt.nodes.new("ShaderNodeVectorMath")
    nt.links.new(geo.outputs["Position"], mp.inputs[0]); n.inputs["Scale"].default_value = 1.6; nt.links.new(mp.outputs[0], n.inputs["Vector"]); nt.links.new(mp.outputs[0], add.inputs[0]); nt.links.new(n.outputs["Color"], add.inputs[1]); nt.links.new(add.outputs[0], v.inputs["Vector"])
    v.feature, v.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 4.2; e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .0, (.16, .50, .50, 1), .16, (.004, .060, .078, 1)
    nt.links.new(v.outputs["Distance"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .42
    return m


def bird_mesh(body, wing):
    """Swallow-like: slim body, long wings, one shape key for the beat."""
    v = [(0, .30, 0), (.045, .08, .02), (-.045, .08, .02), (0, .05, -.045), (0, -.22, 0), (.05, -.42, 0), (-.05, -.42, 0),
         (.03, .13, .02), (.03, -.05, .02), (.30, .10, .05), (.28, -.06, .05), (.66, -.12, .03), (-.03, .13, .02), (-.03, -.05, .02), (-.30, .10, .05), (-.28, -.06, .05), (-.66, -.12, .03)]
    f = [(0, 1, 3), (0, 3, 2), (0, 2, 1), (1, 4, 3), (2, 3, 4), (1, 2, 4), (4, 5, 6), (7, 9, 10, 8), (9, 11, 10), (12, 13, 15, 14), (14, 15, 16)]
    me = bpy.data.meshes.new("bird"); me.from_pydata(v, [], f); me.materials.append(body); me.materials.append(wing)
    for p in me.polygons: p.material_index = 1 if p.index > 6 else 0
    return me


def birds(n, body, wing):
    """They lift from behind the rim once the camera is clear, circle the fountain and climb away. None may fly into the lens."""
    for i in range(n):
        o = put("bird", bird_mesh(body, wing), Matrix(), None); s = rnd.uniform(.62, .95); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="up")
        for q, d in zip(range(7, 17), (.0, .0, .26, .26, .46, .0, .0, .26, .26, .46)): k.data[q].co.z += d; k.data[q].co.x *= .86 if d > .3 else 1
        k.slider_min = -1
        for _ in range(400):
            t0 = SURF + 5 + rnd.uniform(0, 26) if i < n * .6 else 206 + rnd.uniform(0, 24); a0, w = rnd.uniform(0, 2 * PI), rnd.uniform(.024, .036) * (1 if i % 5 else -1); r0, r1, h1 = rnd.uniform(2.5, 3.4), rnd.uniform(6, 12), rnd.uniform(3.8, 9.5); ph = rnd.uniform(0, 6)
            def pos(f):
                t = max(0, f - t0); u = smooth(t / 90); r = r0 + (r1 - r0) * u + .4 * math.sin(t * .06 + ph); a = a0 + w * t
                return Vector((r * math.cos(a), r * math.sin(a), TOP - 1.5 + 2.3 * smooth(t / 26) + h1 * smooth(t / 130) + .3 * math.sin(t * .09 + ph)))
            if all((pos(f) - Vector(CAM[f - 1][:3])).length > (2.0 if f < 80 else 3.2) for f in range(int(t0), END + 1, 2)): break
        show(o, max(2, int(t0)), (s,) * 3); prev = None
        for f in range(max(2, int(t0)), END + 1, 3):
            p, d = pos(f), pos(f + 2) - pos(f - 1 if f > t0 + 1 else f); q = d.to_track_quat("Y", "Z").to_euler("XYZ"); bank = -.55 * (1 if w > 0 else -1); e = (q.to_matrix() @ Euler((0, bank, 0)).to_matrix()).to_euler("XYZ", prev) if prev else (q.to_matrix() @ Euler((0, bank, 0)).to_matrix()).to_euler("XYZ")
            prev = e; ak.key(o, "location", f, p, "LINEAR"); ak.key(o, "rotation_euler", f, e, "LINEAR")
        beat = rnd.uniform(6.5, 8.5)
        for j in range(int((END - t0) / beat * 2) + 2):
            glide = (j // 9) % 3 == 2; k.value = (.35 if glide else (1 if j % 2 else -.75)); k.keyframe_insert("value", frame=t0 + j * beat / 2)


def build(out, res=(1920, 1080), samples=10):
    global CAM
    CAM = flight(); cross = next(f for f in range(1, 80) if CAM[f - 1][2] > TOP); print('SURFACE at frame', cross)
    s = start(res, samples, .15); s.frame_end = END; rnd.seed(2)
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5
    c = s.cycles; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 2, 2, 1, 6; c.adaptive_threshold = .08; c.denoising_prefilter = "FAST"
    stone = mat("stone", "d3cbbd", .82, 0, 0, .5, 3.0, .10); white, oak, iron = mat("white", "f1ede3", .6, bump=.05, scale=20), mat("oak", "8f785b", .5, bump=.12, scale=14, vary=.18), mat("iron", "2b2c2d", .4, .6)
    model = {"main": white, "wood": oak, "metal": iron, "cloth": [mat(f"c{i}", h, .8) for i, h in enumerate(("2f3b45", "9c6a52", "4a4f4c", "6b7560", "7d4a40", "394b63"))]}
    wear = folk(); leaf, bark = mat("leaf", "6f8250", .5, vary=.25, scale=3), mat("bark", "6b5a48", .8, bump=.3, scale=18)
    # sky: flat and dull while it is dry, a real morning once it works
    wd = bpy.data.worlds.new("sky"); s.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground"); ow = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], ow.inputs[0])
    tc, sep, ra = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB"); e = ra.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (.80, .70, .60, 1), .55, (.30, .43, .58, 1); m_ = e.new(.10); m_.color = (.84, .74, .64, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0])
    for f, v in ((1, .62), (SHIFT, .50), (LOCK + 24, .66)): bg.inputs[1].default_value = v; bg.inputs[1].keyframe_insert("default_value", frame=f)
    l = bpy.data.lights.new("sun", "SUN"); l.angle, l.color = math.radians(1.4), (1.0, .82, .62); sun = bpy.data.objects.new("sun", l); s.collection.objects.link(sun)
    for f, en in ((1, 4.2), (SHIFT - 30, 1.7), (SHIFT + 14, 1.7), (LOCK + 20, 5.2)): ak.key(l, "energy", f, en)
    for f, x, z in ((1, 70, 40), (END, 61, 58)): ak.key(sun, "rotation_euler", f, (math.radians(x), 0, math.radians(z)))
    Place().box((900, 900, .2), (0, 0, -6.6), mat("floor", "cfc2b1", .9, 0, 0, .15, .8, .06), bevel=0)

    # the fountain: a deep basin, so the camera can start inside it
    w, wf = water(), water(True); flowing(w, .5, 0); flowing(wf, 2.0, 2); surf, wet = ceiling_mat(), basin_mat(); flowing(surf, .55, 1); flowing(wet, .35, 0)
    Place().lathe([(1.95, -6.5), (1.95, TOP - .05), (1.90, TOP), (1.66, TOP), (1.62, TOP - .05)], (0, 0, 0), stone, n=96, caps=False)
    Place().lathe([(1.62, TOP - .04), (1.60, TOP - 1.9), (.0001, TOP - 1.95)], (0, 0, 0), wet, n=96, caps=False)
    for z, m_ in ((TOP - .012, w), (TOP - .020, surf)): Place().lathe([(1.64, z), (.0001, z)], (0, 0, 0), m_, n=96, caps=False).modifiers.clear()
    col = Place().lathe([(.36, TOP - .02), (.23, TOP + .5), (.20, TOP + 4), (.18, TOP + 16)], (0, 0, 0), wf, n=40, caps=False)
    plunge = Place().lathe([(.05, TOP - 1.35), (.30, TOP - .8), (.38, TOP - .02)], (0, 0, 0), wf, n=40, caps=False)
    spill = made(lambda: [fall((1.93 * math.cos(a), 1.93 * math.sin(a), TOP + .005), (2.22 * math.cos(a), 2.22 * math.sin(a), -6.45), rnd.uniform(.10, .44), wf) for k in range(28) for a in (2 * PI * k / 28 + rnd.uniform(-.08, .08),)])
    for o in spill: ak.key(o, "scale", 1, (1, 1, 1), "CONSTANT"); ak.key(o, "scale", SHIFT + 24 + rnd.randrange(22), (0, 0, 0), "CONSTANT")
    # bubbles below, spray at the surface
    bub = mat("bub", "e9ffff", .05, 0, .9, coat=1); drop = mat("drop", "dff2f2", .04, coat=1); drop.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .62
    base = Place().ball(.03, (0, 0, -40), bub).data; dbase = Place().ball(.0062, (0, 0, -40), drop).data
    for i in range(150):
        o = put("bub", base, Matrix(), None); a, r = rnd.uniform(0, 6.28), abs(rnd.gauss(0, .5)); t0, sp = rnd.uniform(-34, 40), rnd.uniform(16, 34); k = rnd.uniform(.25, 1.5); z0 = TOP - rnd.uniform(.8, 1.6); o.scale = (k,) * 3
        for j in range(5): u = j / 4; ak.key(o, "location", t0 + sp * u, (r * math.cos(a) + .06 * math.sin(j * 2 + i), r * math.sin(a) + .06 * math.cos(j * 2.3 + i), z0 + (TOP - .05 - z0) * u), "LINEAR")
        ak.key(o, "scale", int(t0 + sp) + 1, (0, 0, 0), "CONSTANT")
    for i in range(320):
        o = put("drop", dbase, Matrix(), None); burst = i < 260; t0 = SURF - 2 + rnd.uniform(0, 5) if burst else rnd.uniform(SURF, 150); a = rnd.uniform(0, 6.28); v0 = rnd.uniform(.9, 2.7) if burst else rnd.uniform(.8, 1.8); vr = rnd.uniform(.3, 2.4) if burst else rnd.uniform(.3, 1.0); r = rnd.uniform(.2, 1.3) if burst else .35; k = rnd.uniform(.4, 1.7)
        show(o, max(2, int(t0)), (k,) * 3); T_ = 2 * v0 / 9.8 + .10
        for j in range(8): t = T_ * j / 7; ak.key(o, "location", t0 + t * 24 * 1.6, ((r + vr * t) * math.cos(a), (r + vr * t) * math.sin(a), TOP + v0 * t - 4.9 * t * t), "LINEAR")
        ak.key(o, "scale", int(t0 + T_ * 24 * 1.6) + 1, (0, 0, 0), "CONSTANT")

    # five stones, each carrying its place; they turn, drop and lock
    for i, deg in enumerate(ANG):
        a = math.radians(deg); half = PI / N - math.radians(.22); z = STEP * ((N - 1) / 2 - i); e_ = bpy.data.objects.new(f"stone{i}", None); s.collection.objects.link(e_)
        out_, dz, tilt = 1.9 + rnd.uniform(-.3, .9), rnd.uniform(-1.3, 1.5), rnd.uniform(-.16, .16)
        t1, t2 = SHIFT + i * 3.5, LOCK - 12 + i * 3
        ak.key(e_, "location", t1, (math.cos(a) * out_, math.sin(a) * out_, dz)); ak.key(e_, "location", t2, (0, 0, z)); ak.key(e_, "rotation_euler", t1, (0, 0, tilt)); ak.key(e_, "rotation_euler", t2, (0, 0, 0))
        warm = mat(f"warm{i}", "ffd9a0", .5, 0, 0.0001); em = warm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for f, v in ((RUN + 6 + i * 7, 0), (RUN + 15 + i * 7, 5)): em.default_value = v; em.keyframe_insert("default_value", frame=f)
        def body():
            sector("s", R0, R1, a - half, a + half, -9.0, 0, stone)
            p = Place(5.55 * math.cos(a), 5.55 * math.sin(a), 0, a + PI / 2 if i in (1, 2) else a + PI / 2 + (.5 if i == 0 else -.5 if i == 3 else PI), .92); PLACES[i](p, model, warm, people=False)
            for (px, py), yw, wi, k_ in PEOPLE[i]:
                h_ = Place(); h_.m = p.at((px, py, 0), (0, 0, yw)) @ Matrix.Scale(k_, 4); worker(h_, wear, wi, reach=i in (0, 1, 3), cap=False)
        adopt(made(body), e_)
        kerbs = made(lambda: [sector("k", R0 + q, R0 + q + .12, a - half, a + half, -.1, .13, stone, bevel=.02) for q in (.02, 1.02)])
        for o in kerbs: ak.key(o, "location", LOCK - 22 + i * 3, (0, 0, -.30)); ak.key(o, "location", LOCK + i * 3, (0, 0, 0))
        adopt(kerbs, e_)
        # the water front moves chunk by chunk, downhill
        r0, nchunk = RUN + 4 + i * 7, 9
        for q in range(nchunk):
            b0, b1 = a - half - .012 + (2 * half + .024) * q / nchunk, a - half - .012 + (2 * half + .024) * (q + 1) / nchunk
            o = sector("w", R0 + .14, R0 + 1.02, b0, b1 + .002, -.1, .055, w, bevel=0, n=4); show(o, int(r0 + q)); o.parent = e_
        edge = math.radians(deg + 36); mid = R0 + .58
        if i < N - 1:
            for o in made(lambda: fall((mid * math.cos(edge - .03), mid * math.sin(edge - .03), .055), (mid * math.cos(edge + .07), mid * math.sin(edge + .07), -STEP + .05), .84, wf)): show(o, int(r0 + nchunk - 1)); o.parent = e_
        for q in (-.36, .36):
            aa = a + q * 1.25; r_ = Vector((math.cos(aa), math.sin(aa), 0)); L = R1 - R0 - 1.15; tq = r0 + (2 if q < 0 else 8)
            for j in range(12):
                mm = R0 + 1.15 + L * (j + .5) / 12; o = Place(r_.x * mm, r_.y * mm, .008, aa).box((L / 12 + .004, .15, .014), (0, 0, 0), w, bevel=0); show(o, int(tq + 2 + j * 1.3)); o.parent = e_
            for o in made(lambda: fall(r_ * (R1 - .02) + Vector((0, 0, .01)), r_ * (R1 + .28) + Vector((0, 0, -6.4 - z)), .10, wf)): show(o, int(tq + 19)); o.parent = e_
            pts = [(rad * math.cos(ab), rad * math.sin(ab), 0) for j in range(26) for rad in (3.6 + j * .152,) for ab in (aa + rnd.choice((-1, 1)) * .13 / rad,)]
            for o in made(lambda: grass(pts, leaf, .22, i * 3 + (q > 0))): ak.key(o, "scale", 1, (0, 0, 0), "CONSTANT"); ak.key(o, "scale", tq + 10, (1, 1, .02)); ak.key(o, "scale", tq + 44, (1, 1, 1)); o.parent = e_
        for k, (q, rr, h) in enumerate(((-.50, 6.75, 2.5), (.50, 6.5, 3.1), (.47, 4.1, 1.7))):
            aa = a + q; t_ = bpy.data.objects.new("tree", None); s.collection.objects.link(t_); t_.parent = e_; t_.location = (rr * math.cos(aa), rr * math.sin(aa), 0)
            parts = made(lambda: tree(0, 0, 0, h, 200 + i * 7 + k, leaf, bark)); adopt([o for o in parts if o is not t_], t_)
            g0 = r0 + 4 + k * 3
            for f, v in ((g0, .001), (g0 + 27, 1.05), (g0 + 38, 1.0)): ak.key(t_, "scale", f, (v,) * 3)
            ph = rnd.uniform(0, 6)
            for f in range(g0, END + 8, 8): ak.key(t_, "rotation_euler", f, (.030 * math.sin(f * .085 + ph), .024 * math.sin(f * .071 + ph * 1.7), 0))
            for o in parts:
                if o.name.startswith("leaves"):
                    tx = bpy.data.textures.get("gust") or bpy.data.textures.new("gust", "CLOUDS"); tx.noise_scale = .55; g = bpy.data.objects.get("gustdrv")
                    if not g:
                        g = bpy.data.objects.new("gustdrv", None); s.collection.objects.link(g); ak.key(g, "location", 1, (0, 0, 0), "LINEAR"); ak.key(g, "location", END, (15, 6, 2), "LINEAR")
                    d = o.modifiers.new("gust", "DISPLACE"); d.texture, d.texture_coords, d.texture_coords_object, d.strength, d.mid_level, d.direction = tx, "OBJECT", g, .26, .5, "RGB_TO_XYZ"
    birds(34, mat("birdb", "f2efe8", .7), mat("birdw", "3b4650", .7))

    # one camera, one take
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); s.collection.objects.link(cam); s.camera = cam; cd.clip_start, cd.clip_end, cd.dof.use_dof = .012, 400, True; prev = None
    for f in range(1, END + 3):
        x, y, z, p, yw, lens = CAM[f - 1]; p, yw = math.radians(p), math.radians(yw); d = Vector((math.cos(p) * math.cos(yw), math.cos(p) * math.sin(yw), math.sin(p))); e_ = d.to_track_quat("-Z", "Y").to_euler("XYZ", prev) if prev else d.to_track_quat("-Z", "Y").to_euler("XYZ"); prev = e_
        ak.key(cam, "location", f, (x, y, z), "LINEAR"); ak.key(cam, "rotation_euler", f, e_, "LINEAR"); ak.key(cd, "lens", f, lens, "LINEAR"); near = math.hypot(x, y) if f < 150 else math.hypot(x, y) * .86; cd.dof.focus_distance, cd.dof.aperture_fstop = max(1.1, near), 9 if f < 70 else 5.6; cd.dof.keyframe_insert("focus_distance", frame=f); cd.dof.keyframe_insert("aperture_fstop", frame=f)
    ak.bloom(1.3, .16, .6, 0); s.frame_set(1); ak.save(out); print("OBJECTS", len(bpy.data.objects))


if __name__ == "__main__":
    build(ak.argv()[0])
