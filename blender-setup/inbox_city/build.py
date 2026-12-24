"""Inbox City: one continuous shot, 12 s of 3D at 24 fps. build(out_blend, res, samples)"""
import json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".claude", "skills", "blender", "lib"))
import bpy
import agentkit as ak

PI, END = math.pi, 288
FLIP0, RIPPLE, FOLD, HERO, DAWN, SIGN, PRESS, PUSH = 150, 158, 194, 214, 220, 253, 249, 274
M = json.load(open(os.path.join(HERE, "messages.json")))
CW, CH, CT = 1.04, .352, .03


def img(name):
    return bpy.data.images.load(os.path.join(HERE, "tex", name + ".png"), check_existing=True)


def screen(name, tex, k=1.0, rough=.22, coat=.6):
    """A lit display: the picture is both the paint and the light."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    t = n.new("ShaderNodeTexImage"); t.image = img(tex); t.extension = "EXTEND"
    l.new(t.outputs[0], b.inputs["Base Color"]); l.new(t.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = k, rough, coat
    b.inputs["Coat Roughness"].default_value = .06
    m.cycles.emission_sampling = "NONE"
    return m


def plain(name, hexc, rough=.4, metal=0.0, emit=0.0, sample=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = ak.hex_color(hexc)
    c = tuple(c)[:3] + (1,)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, emit
    m.cycles.emission_sampling = "AUTO" if sample else "NONE"
    return m


def slab(name, w, h, t, r, front, back, side, seg=6):
    """Upright rounded card facing -Y, picture on both faces, back reading correctly from behind."""
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    k = len(pts)
    v = [(x, -t / 2, z) for x, z in pts] + [(x, t / 2, z) for x, z in pts]
    f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in (front, back, side):
        me.materials.append(m)
    uv = me.uv_layers.new().data
    for p in me.polygons:
        p.material_index = min(p.index, 2)
        for li in p.loop_indices:
            x, _, z = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = ((x if p.index != 1 else -x) / w + .5, z / h + .5)
    me.update()
    return me


def obj(name, me, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, rot, (sc,) * 3
    return o


def box(name, size, loc, mat):
    x, y, z = (s / 2 for s in size)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    return obj(name, me, loc)


def build(out, res=(1920, 1080), samples=20):
    rnd = random.Random(4)
    ak.reset((1, END))
    s = ak.render_settings(res=res, samples=samples, look="None", bounces=4)
    s.view_settings.view_transform, s.view_settings.exposure = "Khronos PBR Neutral", 0.0
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .22
    c = s.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 4, 1, 3, 2
    c.use_adaptive_sampling, c.adaptive_threshold = True, .05
    c.denoising_prefilter, c.denoising_quality = 'ACCURATE', 'HIGH'
    ak.world((.010, .014, .024), 1.0)

    # --- counter, window, street beyond
    stone = plain("stone", "0a0b0d", .16)
    nt = stone.node_tree
    no, ra = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 1.7, 8
    ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = .10, .30
    nt.links.new(no.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], nt.nodes["Principled BSDF"].inputs["Roughness"])
    box("counter", (70, 44, .4), (0, 8, -.2), stone)
    frame = plain("frame", "15110e", .5)
    for x in (-15, -7.4, .2, 7.8, 15.4):
        box("mull", (.34, .3, 16), (x, 24, 6), frame)
    box("sill", (44, .5, .5), (0, 24, .7), frame)
    sky = plain("sky", "000000", 1, 0, 1.0)
    box("sky", (160, .1, 60), (0, 70, 20), sky)
    nt = sky.node_tree
    geo, sep, mr, mix = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "MapRange", "Mix"))
    mix.data_type = "RGBA"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0, 26
    nt.links.new(geo.outputs["Position"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs[0])
    ramps = []
    for stops in (((0, (.030, .022, .040)), (.4, (.008, .013, .030)), (1, (.002, .004, .012))), ((0, (1.0, .50, .24)), (.35, (1.0, .70, .50)), (1, (.36, .56, .86)))):
        rp = nt.nodes.new("ShaderNodeValToRGB"); el = rp.color_ramp.elements
        el[0].position, el[0].color, el[1].position, el[1].color = 0, stops[0][1] + (1,), 1, stops[2][1] + (1,)
        e = el.new(stops[1][0]); e.color = stops[1][1] + (1,)
        nt.links.new(mr.outputs[0], rp.inputs[0]); ramps.append(rp)
    fac = mix.inputs[0]
    ca, cb = [i for i in mix.inputs if i.type == "RGBA"][:2]
    nt.links.new(ramps[0].outputs[0], ca); nt.links.new(ramps[1].outputs[0], cb)
    nt.links.new([o for o in mix.outputs if o.type == "RGBA"][0], nt.nodes["Principled BSDF"].inputs["Emission Color"])
    for f, v in ((1, 0), (DAWN, 0), (DAWN + 34, 1)):
        fac.default_value = v; fac.keyframe_insert("default_value", frame=f)
    bld = [plain(f"b{i}", h, .8) for i, h in enumerate(("1c2230", "2a2530", "20303a"))]
    win = plain("win", "ffca82", 1, 0, 2.2)
    x = -46
    while x < 46:
        w, h = rnd.uniform(4, 8), rnd.uniform(5, 12)
        box("bldg", (w, 4, h), (x + w / 2, 58, h / 2), rnd.choice(bld))
        for _ in range(int(w * 1.6)):
            box("win", (.55, .1, .8), (x + rnd.uniform(.6, w - .6), 55.9, rnd.uniform(1.5, h - .8)), win)
        x += w + rnd.uniform(0, .6)
    lamps = [plain(f"bk{i}", h, 1, 0, e) for i, (h, e) in enumerate((("ffb469", 16), ("ffdca8", 12), ("ff5a3c", 9), ("7fd0ff", 8), ("fff1d6", 14)))]
    ball = {}
    for i, m in enumerate(lamps):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.16)
        o = bpy.context.object
        o.data.materials.append(m); ball[i] = o.data; bpy.data.objects.remove(o)
    for i in range(80):
        o = obj("bokeh", ball[rnd.randrange(5)], (rnd.uniform(-22, 22), rnd.uniform(30, 53), rnd.choice((rnd.uniform(1.0, 3.5), rnd.uniform(3, 11)))), sc=rnd.uniform(.8, 1.9))
    sign = obj("sign", slab("sign", 3.9, 2.08, .08, .16, screen("sc", "closed", .30), screen("so", "open", .95), frame), (4.95, 21, 4.0))
    for f, r in ((SIGN, 0), (SIGN + 16, PI)):
        ak.key(sign, "rotation_euler", f, (0, 0, r))
    for sx in (-1.5, 1.5):
        box("wire", (.02, .02, 9), (4.95 + sx, 21, 9.5), frame)

    # --- phone
    ph = obj("phone", slab("phone", .90, 1.90, .10, .13, screen("ph", "phone", 1.0, .08, 1), plain("phb", "101114", .3, .8), plain("phs", "3a3d42", .25, 1)), (0, 0, .945), (-.30, 0, -.16))
    cer = plain("ceramic", "e8e2d4", .22)
    for nm, prof in (("mug", [(.0, .02), (.36, .02), (.42, .08), (.45, .5), (.46, 1.02), (.43, 1.03), (.41, .98), (.40, .5), (.36, .12), (0, .10)]), ("saucer", [(0, .0), (.5, .0), (.78, .07), (.76, .09), (.5, .03), (0, .03)])):
        N, vv, ff = 48, [], []
        for px, pz in prof:
            vv += [(px * math.cos(2 * PI * i / N), px * math.sin(2 * PI * i / N), pz) for i in range(N)]
        for q in range(len(prof) - 1):
            ff += [(q * N + i, q * N + (i + 1) % N, (q + 1) * N + (i + 1) % N, (q + 1) * N + i) for i in range(N)]
        me = bpy.data.meshes.new(nm); me.from_pydata(vv, [], ff); me.materials.append(cer)
        for p in me.polygons:
            p.use_smooth = True
        for hf in (1,):
            o = obj(nm, me, (.08, .86, 0)); ak.key(o, "scale", 1, (1,) * 3, "CONSTANT"); ak.key(o, "scale", 72, (0,) * 3, "CONSTANT")
    # buzz: two bursts
    for b0 in (8, 30):
        for i in range(10):
            ak.key(ph, "location", b0 + i, (rnd.uniform(-.012, .012), rnd.uniform(-.008, .008), .945), "LINEAR")
        ak.key(ph, "location", b0 + 10, (0, 0, .945), "LINEAR")

    # --- message cards
    side = plain("edge", "c9ccd2", .3, .2)
    cards = [slab(f"card{i}", CW, CH, CT, .055, screen(f"f{i}", f"f{i}", .95), screen(f"b{i}", f"b{i}", 1.5), side) for i in range(len(M))]
    WY, CZ = 13.0, 1.90                                     # wall depth, centre height
    target = (-.36, 11.3, 1.76)
    last = [None]

    def pick():
        while True:
            i = rnd.randrange(len(M))
            if i != last[0]:
                last[0] = i
                return i

    def card(x, y, z, yaw, t0, wall=False, idx=None):
        o = obj("msg", cards[pick() if idx is None else idx], (x, y, z), (0, 0, yaw))
        for f, k in ((1, 0), (int(t0), 1)):
            ak.key(o, "scale", f, (k,) * 3, "CONSTANT")
        ak.key(o, "location", t0, (x, y, z + 2.6), "LINEAR"); ak.key(o, "location", t0 + 5, (x, y, z), "LINEAR")
        d = math.dist((x, y, z), (0, WY, CZ))
        tf = RIPPLE + 3.9 * d + rnd.uniform(-1, 1) if d > .05 else FLIP0
        if tf < FOLD + 4:
            ak.key(o, "rotation_euler", tf, (0, 0, yaw)); ak.key(o, "rotation_euler", tf + (9 if d > .05 else 12), (0, 0, yaw + PI))
        if wall and abs(x) < 6 and z < 5.4:                  # fold into one card
            ta = FOLD + rnd.uniform(0, 8) + max(0, 5 - d) * .8
            ak.key(o, "location", ta, (x, y, z)); ak.key(o, "location", ta + 13, (target[0], target[1] + .1, target[2]))
            ak.key(o, "scale", ta, (1,) * 3); ak.key(o, "scale", ta + 13, (.55,) * 3, "CONSTANT"); ak.key(o, "scale", ta + 14, (0,) * 3, "CONSTANT")
        else:
            ta = FOLD + rnd.uniform(0, 10)
            ak.key(o, "scale", ta, (1,) * 3); ak.key(o, "scale", ta + 9, (0,) * 3, "CONSTANT")
        return o

    n = 0
    for cx in (1.62, 3.10, 4.58, 6.06):
        for sgn in (-1, 1):
            for j in range(8):
                cy = 1.7 + j * 1.38
                floors = rnd.randint(7, 13) + (3 if cx > 3 else 0)
                for k in range(floors):
                    z = .20 + k * .385
                    t0 = 40 + cy * 3.6 + k * 1.05 + (cx - 1.6) * 2 + rnd.uniform(0, 2)
                    if cx < 2:
                        card(sgn * (cx - .56), cy, z, -sgn * PI / 2, t0); n += 1
                    card(sgn * cx, cy - .56, z, 0, t0 + 1); n += 1
    for i in range(-8, 9):
        for k in range(17):
            z = CZ + (k - 4) * .392
            card(i * 1.085, WY, z, 0, 84 + k * 1.3 + abs(i) * .9 + rnd.uniform(0, 3), True, (i * 5 + k * 7 + 4) % 16); n += 1

    # --- the one card that is left
    hero_side = plain("hs", "e9e5d8", .3)
    H = 1.42
    pop = [(1, 0), (HERO, .25), (HERO + 9, 1.05), (HERO + 14, 1.0), (PRESS, 1.0), (PRESS + 3, .965), (PRESS + 9, 1.0)]
    for tex, on, off in (("ask", HERO, PRESS + 2), ("yes", PRESS + 2, END + 9)):
        o = obj(tex, slab(tex, 1.56 * H, .9 * H, .05, .09, screen(tex, tex, .92, .3, .2), hero_side, hero_side), target)
        for f, k in pop:
            if on <= f < off or f == 1:
                ak.key(o, "scale", f, (k,) * 3, "CONSTANT" if f == 1 else "BEZIER")
        if tex == "yes":
            ak.key(o, "scale", 1, (0,) * 3, "CONSTANT"); ak.key(o, "scale", PRESS + 2, (.966,) * 3)
        else:
            ak.key(o, "scale", PRESS + 1, (.975,) * 3, "CONSTANT"); ak.key(o, "scale", PRESS + 2, (0,) * 3, "CONSTANT")
        for f, r in ((HERO, (.10, 0, -.42)), (HERO + 22, (.015, 0, -.09)), (PUSH, (0, 0, .0))):
            ak.key(o, "rotation_euler", f, r)

    # --- light
    rim = ak.area_light("rim", (-5, 5, 9), (.55, .7, 1.0), 7, 260, (0, 3, 0))
    top = ak.area_light("top", (2.5, -5, 5.5), (1.0, .82, .62), 2.5, 120, (0, 0, 0))
    sun = ak.area_light("dawn", (9, 20, 7), (1.0, .60, .34), 6, 0, (0, 10, .5))
    for f, e in ((DAWN, 0), (DAWN + 34, 3200)):
        ak.key(sun.data, "energy", f, e)
    pulse = ak.area_light("pulse", (0, 10.6, 2.0), (.35, 1.0, .62), 1.2, 0, (0, WY, CZ))
    pulse.visible_glossy = False
    for f, e in ((FLIP0 + 3, 0), (FLIP0 + 11, 70), (RIPPLE + 26, 160), (FOLD + 10, 40), (HERO + 10, 0)):
        ak.key(pulse.data, "energy", f, e)

    # --- one camera, one take
    cd = bpy.data.cameras.new("cam"); cam = obj("cam", cd); tgt = bpy.data.objects.new("aim", None); s.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO"); con.target, con.track_axis, con.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    s.camera, cd.clip_end = cam, 300
    cd.dof.use_dof = True
    path = [  # frame, camera, aim, lens, focus distance, f-stop
        (1, (1.05, -3.75, 1.30), (.62, .30, 1.22), 37, 3.9, 2.0),
        (40, (.86, -3.25, 1.36), (.52, .40, 1.24), 38, 3.4, 2.0),
        (56, (.34, -.70, 2.75), (.10, 3.2, 1.6), 29, 3.5, 3.2),
        (70, (.04, 1.55, 1.55), (0, 6.6, 1.25), 23, 4.0, 4),
        (94, (.06, 5.0, .82), (0, 10.8, 1.9), 22, 4.4, 4),
        (121, (0, 8.55, 1.55), (0, WY, 1.98), 25, 4.45, 4),
        (150, (0, 8.75, 1.74), (0, WY, CZ), 27, 4.25, 4),
        (194, (0, 8.55, 1.80), (0, WY, CZ), 27, 4.45, 4),
        (228, (-.20, 7.85, 1.92), (.18, 11.3, 1.92), 33, 3.46, 3.0),
        (PUSH, (.0, 8.05, 1.86), (.16, 11.3, 1.86), 33, 3.25, 3.0),
        (END, (.21, 10.90, 1.60), (.21, 11.3, 1.60), 33, .40, 8)]
    for f, loc, aim, lens, fd, fs in path:
        ak.key(cam, "location", f, loc); ak.key(tgt, "location", f, aim)
        ak.key(cd, "lens", f, lens); ak.key(cd.dof, "focus_distance", f, fd); ak.key(cd.dof, "aperture_fstop", f, fs)
    ak.bloom(1.1, .22, .7, 0)
    ak.save(out)
    print(json.dumps({"cards": n, "frames": END, "objects": len(bpy.data.objects)}))


if __name__ == "__main__":
    build(ak.argv()[0])
