"""The Floor, the film: one unbroken camera move through four states of the same room. bpyrun floor_film.py OUT_DIR [state names]
Each state is a .blend on the same 288-frame clock and the same camera; they overlap, and join.py melts one into the next."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from floor import path

# who works where: (x, y), which way they face, whose clothes, size
PEOPLE = [[((.1, .28), PI, 0, 1)], [((.45, -.78), 0, 1, 1)], [((1.35, -1.0), .9, 2, 1), ((-1.45, -.35), -1.3, 3, .68)], [((.82, .0), PI / 2, 4, 1)], [((1.30, -.45), 1.2, 5, 1)]]
RANGES = {"1_steam": (1, 92), "2_motor": (78, 186), "3_relaid": (166, 252), "4_today": (236, 288)}
ALL, DROP, STOP, MOVE = 288, 146, (144, 168), 176
W2, LEN, SHAFT, SX, NM, STEPY = 7.5, 28.0, 5.3, 3.5, 6, 3.4
rnd = random.Random(11)


# ---- old materials ---------------------------------------------------------
def aged(name, base, rust, metal=.8, rough=.45, amount=.5, scale=3.0, bump=.25):
    """Metal with rust and grime gathered in patches and edges."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    geo, n1, n2, ra, mix, bp, rr, inv = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "TexNoise", "TexNoise", "ValToRGB", "Mix", "Bump", "MapRange", "MapRange"))
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = scale, 10, .68
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = scale * 14, 5
    for n in (n1, n2): nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
    e = ra.color_ramp.elements; e[0].position, e[1].position = .62 - amount * .30, .72 - amount * .22; e[0].color, e[1].color = (0, 0, 0, 1), (1, 1, 1, 1); nt.links.new(n1.outputs[0], ra.inputs[0])
    mix.data_type = "RGBA"; ca, cb = [i for i in mix.inputs if i.type == "RGBA"][:2]; ca.default_value, cb.default_value = tuple(ak.hex_color(base))[:3] + (1,), tuple(ak.hex_color(rust))[:3] + (1,)
    nt.links.new(ra.outputs[0], mix.inputs[0]); nt.links.new([o for o in mix.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough, .92; nt.links.new(ra.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    inv.inputs["To Min"].default_value, inv.inputs["To Max"].default_value = metal, .05; nt.links.new(ra.outputs[0], inv.inputs[0]); nt.links.new(inv.outputs[0], b.inputs["Metallic"])
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .012; nt.links.new(n2.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    m.cycles.emission_sampling = "NONE"; return m


def brickwork(name, tone=1.0):
    """Real courses of brick, mapped to whichever way the wall faces, with soot rising."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    geo, sp, sn, ab, sw, cb, br, n, mx, bp, hue = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "SeparateXYZ", "Math", "Mix", "CombineXYZ", "TexBrick", "TexNoise", "Mix", "Bump", "MapRange"))
    L(geo.outputs["Position"], sp.inputs[0]); L(geo.outputs["Normal"], sn.inputs[0]); ab.operation = "ABSOLUTE"; L(sn.outputs["X"], ab.inputs[0])
    fa, fb = [i for i in sw.inputs if i.type == "VALUE"][1:3]; L(ab.outputs[0], sw.inputs[0]); L(sp.outputs["X"], fa); L(sp.outputs["Y"], fb); L(sw.outputs[0], cb.inputs[0]); L(sp.outputs["Z"], cb.inputs[1]); L(cb.outputs[0], br.inputs["Vector"])
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = [tuple(c * tone for c in tuple(ak.hex_color(h))[:3]) + (1,) for h in ("7a4634", "57301f", "8a7a68")]
    br.inputs["Scale"].default_value, br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value, br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Bias"].default_value = 1.0, .011, .35, .27, .092, -.1
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .55, 9; L(geo.outputs["Position"], n.inputs["Vector"]); hue.inputs["From Min"].default_value, hue.inputs["From Max"].default_value, hue.inputs["To Min"].default_value, hue.inputs["To Max"].default_value = .35, .68, .0, .62; L(n.outputs[0], hue.inputs[0])
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"; A, B = [i for i in mx.inputs if i.type == "RGBA"][:2]; L(br.outputs["Color"], A); B.default_value = (.30, .25, .21, 1); L(hue.outputs[0], mx.inputs[0]); L([o for o in mx.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value, bp.invert = .75, .014, True; L(br.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"]); b.inputs["Roughness"].default_value = .9
    m.cycles.emission_sampling = "NONE"; return m


def boards(name, dark, light):
    """Worn planks: grain along the length, scuffs, oil."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    geo, mp, n, oi, mix, ra, bp, sc, rr = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "Mapping", "TexNoise", "ObjectInfo", "Mix", "ValToRGB", "Bump", "TexNoise", "MapRange"))
    L(geo.outputs["Position"], mp.inputs[0]); mp.inputs["Scale"].default_value = (9, .55, 9); L(mp.outputs[0], n.inputs["Vector"]); n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = 2.2, 9, .7
    e = ra.color_ramp.elements; e[0].position, e[1].position = .28, .72; e[0].color, e[1].color = [tuple(ak.hex_color(h))[:3] + (1,) for h in (dark, light)]; L(n.outputs[0], ra.inputs[0])
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"; A, B = [i for i in mix.inputs if i.type == "RGBA"][:2]; L(ra.outputs[0], A); B.default_value = (.50, .45, .40, 1); L(oi.outputs["Random"], mix.inputs[0]); L([o for o in mix.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    sc.inputs["Scale"].default_value, sc.inputs["Detail"].default_value = 1.3, 7; L(geo.outputs["Position"], sc.inputs["Vector"]); rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value, rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = .35, .65, .30, .72; L(sc.outputs[0], rr.inputs[0]); L(rr.outputs[0], b.inputs["Roughness"])
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .35, .008; L(n.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"]); m.cycles.emission_sampling = "NONE"; return m


# ---- things in the hall -----------------------------------------------------
def cached(key, build):
    """Build once, then reuse the meshes: returns [(mesh, matrix, modifiers)] ready to stamp anywhere."""
    if key not in _lib:
        before = set(bpy.data.objects); build(); objs = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bm_parts = []
        for o in objs:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm_parts.append(me); bpy.data.objects.remove(o)
        import bmesh
        bm = bmesh.new(); mats = []
        for me in bm_parts:
            base = []
            for mt in me.materials:
                if mt not in mats: mats.append(mt)
                base.append(mats.index(mt))
            n0 = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            for f in bm.faces[n0:]: f.material_index = base[f.material_index] if base else 0
        out = bpy.data.meshes.new(key); bm.to_mesh(out); bm.free()
        for mt in mats: out.materials.append(mt)
        _lib[key] = out
    return _lib[key]


_lib = {}


def stamp(key, build, at, parent=None):
    o = put(key, cached(key, build), at, None); o.parent = parent; return o


def spin(o, axis, rate, frames, start=0.0, ramp=None):
    """rate in turns per second; ramp=(f0,f1) slows it to a stop or, reversed, starts it."""
    e = list(o.rotation_euler)
    ang = start
    for f in range(1, frames + 5, 4):
        k = 1.0 if not ramp else 1 - min(1, max(0, (f - ramp[0]) / (ramp[1] - ramp[0])))
        e[axis] = ang; ak.key(o, "rotation_euler", f, tuple(e), "LINEAR"); ang += 2 * PI * rate * 4 / 24 * k


def rivets(p, ring_r, n, z, m, axis="z", r=.016):
    for i in range(n):
        a = 2 * PI * i / n; c = (ring_r * math.cos(a), ring_r * math.sin(a), z); c = c if axis == "z" else (c[0], z, c[1]) if axis == "y" else (z, c[0], c[1]); p.lathe([(r, -r * .7), (r * .9, r * .3), (.0001, r)], c, m, (0, 0, 0) if axis == "z" else (-PI / 2, 0, 0) if axis == "y" else (0, PI / 2, 0), 8)


def pipe(p, pts, r, m, brass, flange=1.7):
    """A run of pipe with proper elbows, bolted flanges and brackets."""
    pts = [Vector(q) for q in pts]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = (b - a).normalized(); L_ = (b - a).length; p.rod(a + d * (r * 1.5 if i else 0), b - d * (r * 1.5 if i < len(pts) - 2 else 0), r, m)
        k = max(1, int(L_ / flange))
        for j in range(1, k):
            c = a + d * (L_ * j / k)
            for s_ in (-1, 1): p.rod(c + d * (.022 * s_ - .018), c + d * (.022 * s_ + .018), r * 1.55, m)
            u = d.orthogonal().normalized(); v = d.cross(u)
            for q in range(6): t = 2 * PI * q / 6; o_ = (u * math.cos(t) + v * math.sin(t)) * r * 1.32; p.rod(c + o_ - d * .062, c + o_ + d * .062, r * .13 + .004, brass)
        if i < len(pts) - 2:
            nd = (pts[i + 2] - b).normalized(); prev = None
            for j in range(9): t = j / 8; q = b - d * r * 1.5 * (1 - t) ** 2 + nd * r * 1.5 * t ** 2; (p.rod(prev, q, r * 1.06, m) if prev is not None else None); prev = q
            for e_, dd in ((b - d * r * 1.5, d), (b + nd * r * 1.5, nd)): p.rod(e_ - dd * .025, e_ + dd * .025, r * 1.5, m)


def valve(p, at, m, red, axis="y"):
    x, y, z = at; q = Place(); q.m = p.at(at, (0, 0, 0) if axis == "y" else (0, 0, PI / 2)); q.rod((0, 0, 0), (0, -.26, 0), .022, m); q.lathe([(.125, -.013), (.150, -.013), (.150, .013), (.125, .013), (.125, -.013)], (0, -.26, 0), red, (PI / 2, 0, 0), 30)
    for i in range(5): a = 2 * PI * i / 5; q.rod((0, -.26, 0), (.13 * math.cos(a), -.26, .13 * math.sin(a)), .011, red)


def gauge(p, at, m, face, dark, yaw=0, r=.12):
    q = Place(); q.m = p.at(at, (0, 0, yaw)); q.cyl(r, .06, (0, 0, 0), m, "y", 32); q.cyl(r * .86, .008, (0, -.032, 0), face, "y", 32); a = rnd.uniform(-1.8, 1.2)
    q.rod((0, -.038, 0), (r * .66 * math.sin(a), -.038, r * .66 * math.cos(a)), r * .035, dark); q.cyl(r * .10, .012, (0, -.040, 0), dark, "y", 12)
    for i in range(9): t = -2.2 + i * .55; q.rod((r * .70 * math.sin(t), -.037, r * .70 * math.cos(t)), (r * .80 * math.sin(t), -.037, r * .80 * math.cos(t)), r * .018, dark)


def lathe_tool(p, M):
    """A belt-driven bench lathe with legs, bed, gearbox, chuck, tailstock and handwheels."""
    iron, steel, brass, red = M["iron"], M["steel"], M["brass"], M["red"]
    for x in (-.72, .74):
        p.box((.10, .62, .78), (x, 0, .39), iron); p.box((.30, .74, .07), (x, 0, .035), iron); p.box((.22, .66, .06), (x, 0, .77), iron)
        for sy in (-.28, .28): rivets(Place(0, 0, 0) if False else _at(p, (x, sy, .072)), .0, 1, 0, brass, r=.024)
    for y in (-.14, .14): p.box((1.86, .09, .13), (0, y, .86), iron); p.box((1.86, .035, .03), (0, y, .935), steel, bevel=.006)
    for i in range(5): p.box((.05, .22, .09), (-.6 + i * .33, 0, .85), iron)
    p.box((.46, .44, .20), (-.66, 0, 1.02), iron, bevel=.03); p.box((.10, .40, .34), (-.86, 0, 1.18), iron, bevel=.03); p.box((.10, .40, .34), (-.47, 0, 1.18), iron, bevel=.03)
    p.box((.09, .30, .26), (.70, 0, 1.08), iron, bevel=.02); p.cyl(.065, .30, (.66, 0, 1.22), iron, "x"); p.cyl(.026, .16, (.47, 0, 1.22), steel, "x"); p.lathe([(.075, 0), (.092, 0), (.092, .018), (.075, .018), (.075, 0)], (.83, 0, 1.22), brass, (0, PI / 2, 0), 24)
    for i in range(4): a = i * PI / 2; p.rod((.84, 0, 1.22), (.84, .085 * math.cos(a), 1.22 + .085 * math.sin(a)), .008, brass)
    p.box((.30, .42, .06), (.10, 0, .975), steel, bevel=.01); p.box((.16, .20, .07), (.10, -.06, 1.04), iron, bevel=.01); p.box((.05, .20, .05), (.10, .02, 1.11), steel, bevel=.006)
    p.rod((.10, -.2, .97), (.10, -.32, .97), .016, steel); p.lathe([(.062, 0), (.080, 0), (.080, .016), (.062, .016), (.062, 0)], (.10, -.32, .97), brass, (PI / 2, 0, 0), 24)
    p.rod((-.42, -.20, .82), (.70, -.20, .82), .014, steel); gauge(p, (-.66, -.235, 1.02), brass, M["face"], M["dark"], 0, .055)
    p.box((1.5, .66, .035), (0, 0, .20), M["wood"]); [p.box((rnd.uniform(.1, .26), rnd.uniform(.1, .2), rnd.uniform(.07, .16)), (-.45 + i * .3, rnd.uniform(-.1, .1), .28), M["wood"] if i % 2 else iron) for i in range(4)]


def _at(p, loc):
    q = Place(); q.m = p.at(loc); return q


def spindle(p, M):
    """The moving part of the lathe: cone pulley, chuck and workpiece, around local X."""
    p.lathe([(.05, -.17), (.24, -.17), (.24, -.075), (.18, -.075), (.18, .025), (.13, .025), (.13, .12), (.05, .12)], (-.67, 0, 0), M["iron2"], (0, PI / 2, 0), 40)
    p.cyl(.125, .10, (-.36, 0, 0), M["steel"], "x", 32); p.cyl(.042, .74, (.04, 0, 0), M["steel"], "x", 20); p.cyl(.058, .16, (.02, 0, 0), M["brass"], "x", 20)
    for i in range(3): a = 2 * PI * i / 3; p.box((.07, .05, .06), (-.29, .075 * math.cos(a), .075 * math.sin(a)), M["steel"], (a, 0, 0), .006)


def pulley(p, r, w, m, spokes=5):
    p.lathe([(r * .88, -w / 2), (r, -w / 2), (r * 1.012, 0), (r, w / 2), (r * .88, w / 2), (r * .88, -w / 2)], (0, 0, 0), m, (PI / 2, 0, 0), 48); p.cyl(r * .19, w * 1.25, (0, 0, 0), m, "y", 20)
    for i in range(spokes):
        a = 2 * PI * i / spokes; p.rod((r * .14 * math.cos(a), 0, r * .14 * math.sin(a)), (r * .92 * math.cos(a), 0, r * .92 * math.sin(a)), r * .062, m)


def worker(p, M, i, at=(0, 0), yaw=0, reach=True, cap=True):
    """A plain figure in work clothes, leaning in: cap, apron, arms, boots."""
    q = Place(); q.m = p.at((at[0], at[1], 0), (0, 0, yaw)); coat, trous, skin, apron = M["coat"][i % 4] if cap else M["cloth"][i % 6], M["trous"][i % 2], M["skin"], M["apron"]
    for s_ in (-1, 1):
        q.lathe([(.055, 0), (.075, .06), (.062, .40), (.085, .80), (.09, .92)], (s_ * .10, .02 * s_, .04), trous, n=20); q.box((.105, .27, .09), (s_ * .10, .05, .045), M["dark"], bevel=.035)
    lean = -.20 if reach else -.05
    t = Place(); t.m = q.at((0, 0, .90), (lean, 0, 0)); t.lathe([(.15, 0), (.165, .10), (.155, .22), (.185, .42), (.19, .50), (.12, .575), (.06, .60)], (0, 0, 0), coat, n=28); cap and t.box((.25, .03, .52), (0, .155, .08), apron, bevel=.012); t.cyl(.052, .12, (0, .01, .62), skin, n=16)
    t.ball(.098, (0, .025, .75), skin, 1.18); (t.lathe([(.085, 0), (.122, .02), (.118, .055), (.06, .085), (.0001, .09)], (0, .0, .795), M["cap"], n=26), t.box((.15, .10, .016), (0, .125, .805), M["cap"], bevel=.007)) if cap else t.ball(.107, (0, -.012, .768), M["hair"][i % 3], 1.12)
    for s_ in (-1, 1):
        sh = Vector((s_ * .195, .01, .49)); el = Vector((s_ * .25, .13, .24)) if reach else Vector((s_ * .235, .02, .22)); ha = Vector((s_ * .11, .40, .27)) if reach else Vector((s_ * .22, .08, -.02))
        t.ball(.066, sh, coat); t.rod(sh, el, .052, coat); t.ball(.052, el, coat); t.rod(el, ha, .044, coat); t.ball(.050, ha, skin)


def lamp(p, M, z=3.4, on=True):
    p.rod((0, 0, z), (0, 0, 7.0), .010, M["dark"]); p.lathe([(.05, .20), (.07, .15), (.27, .02), (.285, 0), (.265, 0), (.05, .13)], (0, 0, z), M["enamel"], n=36, caps=False); p.ball(.05, (0, 0, z + .03), M["bulb"] if on else M["face"])


def beltmesh(name, x0, z0, r0, x1, z1, r1, m, w=.085):
    """A closed flat belt around two pulleys in the XZ plane, about local Y; returns points for the lacing marks."""
    a0, a1 = Vector((x0, z0)), Vector((x1, z1)); d = a1 - a0; L_ = d.length; th = math.atan2(d.y, d.x); be = math.acos(max(-1, min(1, (r0 - r1) / L_))); pts = []
    for i in range(17): t = th + be + (2 * PI - 2 * be) * i / 16; pts.append((x0 + r0 * math.cos(t), z0 + r0 * math.sin(t)))
    for i in range(17): t = th - be + 2 * be * i / 16; pts.append((x1 + r1 * math.cos(t), z1 + r1 * math.sin(t)))
    dense = []
    for i in range(len(pts)):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)]); k = max(1, int((b - a).length / .16)); dense += [a.lerp(b, j / k) for j in range(k)]
    v = [(q.x, s_ * w, q.y) for q in dense for s_ in (-1, 1)]; n = len(dense); me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)]); me.update(); me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = True
    return me, dense


def on_loop(dense, s):
    n = len(dense); s = (s % 1) * n; i = int(s); return dense[i % n].lerp(dense[(i + 1) % n], s - i)


# ---- the room ---------------------------------------------------------------
def folk():
    """Everyday clothes, skin and hair for the present-day scenes."""
    return dict(skin=mat("skin", "a87b5c", .6), dark=mat("dark", "14110f", .7), cap=mat("cap", "2b2723", .95), apron=mat("apron", "5b4630", .85), coat=[], trous=[mat("jean", "27323d", .95), mat("chino", "6a5c49", .95)], hair=[mat(f"hair{i}", h, .8) for i, h in enumerate(("1d1512", "4a2f1d", "7d7a76"))],
                cloth=[mat(f"wear{i}", h, .9, bump=.2, scale=60) for i, h in enumerate(("b5533c", "36506b", "4f6b57", "c49a3f", "e2dccf", "6e4a5e"))])


def palette(new):
    M = dict(iron=aged("iron", "24282b", "4c2a18", .85, .40, .42), iron2=aged("iron2", "2e3336", "5a3018", .85, .36, .30), pipe=aged("pipe", "3a3d3c", "6b3519", .75, .45, .62, 2.2, .4), steel=aged("steel", "a3a8aa", "6d5a45", 1.0, .20, .12, 6, .1), brass=aged("brass", "b98d45", "5a4526", 1.0, .26, .28, 6, .1), red=aged("redp", "7e1f16", "3a2016", .1, .45, .40, 7), enamel=aged("enamel", "2c4a3c", "59331d", .1, .30, .22, 8, .1),
             wood=mat("wood", "6a4c30", .7, bump=.3, scale=18, vary=.35), face=mat("face", "e8dfc8", .5), dark=mat("dark", "14110f", .7), leather=aged("leather", "5a351d", "2c1a10", 0, .50, .45, 5, .3), lace=mat("lace", "c9a878", .6), bulb=mat("bulb", "ffcf8a", .5, 0, 26, light=True), skin=mat("skin", "a87b5c", .6), cap=mat("cap", "2b2723", .95, bump=.4, scale=60), apron=mat("apron", "5b4630", .85, bump=.3, scale=30, vary=.2),
             coat=[mat(f"coat{i}", h, .92, bump=.3, scale=50) for i, h in enumerate(("3d4650", "5a4a3a", "6d6558", "433c36"))], trous=[mat("tr0", "2a2826", .95), mat("tr1", "3a332b", .95)])
    f_ = folk(); M["cloth"], M["hair"] = f_["cloth"], f_["hair"]
    M["brick"], M["plank"] = brickwork("brick", 1.0 if not new else 1.35), boards("boards", "2a1b10", "7a5736") if not new else boards("boards", "6b4d31", "b98f62")
    return M


def room(M, new=False, roof=True):
    q = Place(); n = 34; w = 2 * W2 / n
    for i in range(n):
        y = -3.0 - rnd.uniform(0, 3)
        while y < LEN - 3:
            L_ = rnd.uniform(3.6, 5.6); o = q.box((w * .972, L_ - .012, .06), (-W2 + (i + .5) * w, y + L_ / 2, -.03 + rnd.uniform(-.003, .003)), M["plank"], bevel=.007); y += L_
    q.box((2 * W2, LEN + 6, .05), (0, LEN / 2 - 3, -.10), M["dark"], bevel=0)
    glass = mat("glass", "ffe0b8" if not new else "fff0da", 1, 0, 5.2 if not new else 4.2, light=True)
    for sx in (-1, 1):
        q.box((.5, LEN, 1.45), (sx * (W2 + .25), LEN / 2 - 3, .72), M["brick"], bevel=0); q.box((.5, LEN, 1.4), (sx * (W2 + .25), LEN / 2 - 3, 7.5), M["brick"], bevel=0); q.box((.34, LEN, .10), (sx * (W2 + .02), LEN / 2 - 3, 1.48), M["wood"])
        for k in range(8):
            y = -2.6 + k * 4.0; q.box((.74, .92, 8.2), (sx * (W2 + .16), y - .46, 4.1), M["brick"], bevel=0); q.box((.86, 1.0, .16), (sx * (W2 + .10), y - .46, 6.75), M["brick"], bevel=.02)
            q.box((.03, 3.1, 5.3), (sx * (W2 + .36), y + 1.55, 4.15), glass, bevel=0)
            for j in range(6): q.box((.07, .045, 5.3), (sx * (W2 + .22), y + .02 + j * .612, 4.15), M["iron"], bevel=0)
            for j in range(8): q.box((.07, 3.1, .045 if j % 3 else .09), (sx * (W2 + .22), y + 1.55, 1.55 + j * .745), M["iron"], bevel=0)
    q.box((2 * W2 + 1, .5, 9.4), (0, LEN - 2.9, 4.7), M["brick"], bevel=0)
    for sx in (-1, 1):                                       # pipes along both walls, two heights, with drops, valves and gauges
        for r, x, z in ((.13, W2 - .22, 6.35), (.075, W2 - .20, 5.98), (.10, W2 - .20, 1.12)): pipe(q, [(sx * x, -3, z), (sx * x, LEN - 3.4, z)], r, M["pipe"], M["brass"], 2.0)
        for k in range(7):
            y = -3.08 + k * 4.0
            for z in (6.17, 5.86, .98): q.box((.26, .05, .03), (sx * (W2 - .12), y, z), M["iron"])
            if k in (1, 2, 4, 5):
                pipe(q, [(sx * (W2 - .22), y + .28, 6.35), (sx * (W2 - .36), y + .28, 6.35), (sx * (W2 - .36), y + .28, 2.2), (sx * (W2 - .20), y + .28, 2.2), (sx * (W2 - .20), y + .28, 1.12)], .062, M["pipe"], M["brass"], 1.2)
                valve(q, (sx * (W2 - .36), y + .28, 2.75), M["steel"], M["red"], "y"); gauge(q, (sx * (W2 - .36), y + .16, 3.35), M["brass"], M["face"], M["dark"], 0, .13)
    if roof:
        for k in range(8):
            y = -2.9 + k * 3.9; q.box((2 * W2, .15, .06), (0, y, 7.14), M["iron"]); q.box((2 * W2, .15, .06), (0, y, 6.86), M["iron"]); q.box((2 * W2, .035, .24), (0, y, 7.0), M["iron"], bevel=0)
            for sx in (-1, 1):
                q.rod((sx * W2, y, 7.15), (0, y, 9.7), .07, M["iron"]); q.rod((sx * W2 * .5, y, 7.1), (sx * W2 * .5, y, 8.45), .035, M["iron"]); q.rod((sx * W2 * .5, y, 7.15), (0, y, 9.5), .03, M["iron"]); q.rod((sx * W2 * .5, y, 7.15), (sx * W2 * .98, y, 7.2), .03, M["iron"])
                for j in range(9): q.lathe([(.022, 0), (.018, .012), (.0001, .02)], (sx * (.4 + j * .8), y - .08, 7.0), M["iron"], (PI / 2, 0, 0), 8)
        for sx in (-1, 1):
            q.box((W2 + .9, LEN, .08), (sx * W2 / 2, LEN / 2 - 3, 8.66), M["wood"], (0, sx * math.atan2(2.55, W2), 0), 0)
            for k in range(6): u = (k + .5) / 6; q.box((.10, LEN, .16), (sx * W2 * u, LEN / 2 - 3, 9.62 - 2.55 * u), M["wood"], (0, sx * .32, 0), 0)
        pipe(q, [(1.6, -3, 6.5), (1.6, LEN - 6.2, 6.5), (1.6, LEN - 6.2, 4.2)], .17, M["pipe"], M["brass"], 2.4); pipe(q, [(-1.5, -3, 6.55), (-1.5, LEN - 5.6, 6.55), (-3.2, LEN - 5.6, 6.55), (-3.2, LEN - 5.6, 2.2)], .10, M["pipe"], M["brass"], 2.0)
    for (x, y, k) in ((-6.7, 4.4, 3), (6.7, 9.8, 2), (6.6, 1.4, 2), (-6.6, 14.6, 3)):     # crates, barrels, buckets
        for j in range(k):
            zz = .27 + .52 * (j // 2); c = _at(q, (x + rnd.uniform(-.1, .1) + (j % 2) * .1, y + (j % 2) * .72, zz)); c.box((.62, .60, .50), (0, 0, 0), M["wood"], (0, 0, rnd.uniform(-.2, .2)))
        b_ = _at(q, (x * .97, y - .85, 0)); b_.lathe([(.22, 0), (.27, .20), (.285, .38), (.27, .56), (.22, .76)], (0, 0, 0), M["wood"], n=28); [b_.lathe([(r_, z_), (r_ + .008, z_), (r_ + .008, z_ + .035), (r_, z_ + .035), (r_, z_)], (0, 0, 0), M["iron"], n=28) for r_, z_ in ((.262, .12), (.262, .60))]
    return q


def old_floor(M, frames, turning=True, belts=True, drop=None, stop=None, motor=False, people=True):
    q = Place(); ey = 20.4; big = 2.0; rate = 1.1
    for x in (0, -SX, SX):                                    # shafts, hangers, couplings
        L_ = 23.4 if x == 0 else 21.5; o = stamp(f"shaft{abs(x) > 0}", lambda: Place().cyl(.062, L_, (0, 0, 0), M["steel"], "y", 24), Matrix.Translation((x, L_ / 2 - 3, SHAFT)))
        key = stamp(f"collar{abs(x) > 0}", lambda: [Place().cyl(.125, .14, (0, -L_ / 2 + 2.0 + j * 3.9, 0), M["iron2"], "y", 20) for j in range(5)] + [Place().box((.05, .05, .05), (.13, -L_ / 2 + 2.0 + j * 3.9, 0), M["brass"]) for j in range(5)], Matrix.Translation((x, L_ / 2 - 3, SHAFT)))
        if turning: spin(key, 1, rate, frames, 0, stop)
        for k in range(6):
            y = -2.9 + k * 3.9; q.box((.34, .16, .05), (x, y, 6.80), M["iron"]); [q.rod((x + s_ * .13, y, 6.80), (x + s_ * .09, y, SHAFT + .05), .028, M["iron"]) for s_ in (-1, 1)]; q.box((.26, .15, .20), (x, y, SHAFT), M["iron"], bevel=.03); q.ball(.035, (x, y - .0, SHAFT + .14), M["brass"])
    mach = lambda: lathe_tool(Place(), M); spn = lambda: spindle(Place(), M); w = 0
    for k in range(NM):
        y = .4 + k * STEPY
        for sx in (-1, 1):
            yaw = PI / 2 if sx > 0 else -PI / 2; at = Place(sx * SX, y, 0, yaw).m; stamp("lathe", mach, at)
            e_ = bpy.data.objects.new("sp", None); bpy.context.scene.collection.objects.link(e_); e_.location = (sx * SX, y, 1.22); e_.rotation_euler = (0, 0, yaw); s_ = stamp("spindle", spn, Matrix(), e_)
            if turning: spin(s_, 0, rate * 2.2 * (1 if sx > 0 else -1), frames, k * .7, stop)
            py = y + (-.79 if sx > 0 else .79); pu = stamp("pulley", lambda: pulley(Place(), .42, .20, M["iron2"]), Matrix.Translation((sx * SX, py, SHAFT)))
            if turning: spin(pu, 1, rate, frames, k * .4, stop)
            if belts:
                me, dense = beltmesh("belt", 0, 0, .425, 0, 1.22 - SHAFT, .245, M["leather"]); b_ = put("belt", me, Matrix.Translation((sx * SX, py, SHAFT)), None); sm = b_.modifiers.new("s", "SOLIDIFY"); sm.thickness = .010
                if drop:                                    # it slackens, slips off and falls in a heap
                    t0 = drop + rnd.uniform(0, 12) + k * 1.2; b_.shape_key_add(name="Basis"); sk = b_.shape_key_add(name="heap"); ph = rnd.uniform(0, 6)
                    for i, v in enumerate(sk.data): c = dense[i // 2]; u = (i // 2) / len(dense) * 2 * PI; rr = .34 + .10 * math.sin(3 * u + ph); v.co = (rr * math.cos(u * 2 + ph) * 1.35, (.18 if i % 2 else .02) * .5 + rr * math.sin(u * 2 + ph) + .1 * math.sin(5 * u), .035 + .055 * (1 + math.sin(4 * u + ph)) + (.06 if i % 2 else 0) - SHAFT + .0)
                    for f, v_ in ((t0, 0), (t0 + 13, 1.0)): sk.value = v_; sk.keyframe_insert("value", frame=f)
                    side = -sx * rnd.uniform(.55, .95); ak.key(b_, "location", t0, (sx * SX, py, SHAFT)); ak.key(b_, "location", t0 + 5, (sx * SX + side * .6, py + .2, SHAFT + .04)); ak.key(b_, "location", t0 + 13, (sx * SX + side, py + rnd.uniform(-.2, .3), SHAFT))
                else:
                    per = 2 * PI * .425 * rate
                    for j in range(3):                       # lacing marks run round, so the belt reads as moving
                        o = put("lace", cached("lace", lambda: Place().box((.012, .16, .05), (0, 0, 0), M["lace"], bevel=.003)), Matrix(), None); n_ = sum((dense[(i + 1) % len(dense)] - dense[i]).length for i in range(len(dense)))
                        for f in range(1, frames + 3, 2):
                            s0 = j / 3 + (f / 24 * per / n_ if turning else 0); a_, c_ = on_loop(dense, s0), on_loop(dense, s0 + .01); th = math.atan2(c_.y - a_.y, c_.x - a_.x); wrap = ("CONSTANT" if False else "LINEAR")
                            ak.key(o, "location", f, (sx * SX + a_.x + .008 * math.cos(th + PI / 2), py, SHAFT + a_.y), wrap)
                            prev = o.get("th", th); th2 = PI / 2 - th
                            while th2 - prev > PI: th2 -= 2 * PI
                            while th2 - prev < -PI: th2 += 2 * PI
                            o["th"] = th2; ak.key(o, "rotation_euler", f, (0, th2, 0), wrap)
            if people and (k + (sx > 0)) % 2 == 0:
                key = f"worker{w % 4}"; ww = w; o = stamp(key, lambda: worker(Place(), M, ww), Place(sx * (SX - .72), y - .05, 0, -PI / 2 if sx > 0 else PI / 2).m)
                b0 = o.rotation_euler.copy(); w += 1
                for f in range(1, frames + 8, 8): ak.key(o, "rotation_euler", f, (b0.x, b0.y + .012 * math.sin(f * .16 + w), b0.z + .035 * math.sin(f * .13 + w * 2)))
    for k in range(4):
        for sx in (-1, 1): stamp("lamp", lambda: lamp(Place(), M), Matrix.Translation((sx * 2.0, 1.6 + k * 4.6, 0)))
    # cross drive: centre shaft to each side shaft
    for sx in (-1, 1):
        for x, r_ in ((0, .52), (sx * SX, .52)): pu = stamp("pulleyX", lambda: pulley(Place(), .52, .2, M["iron2"]), Matrix.Translation((x, 17.6 + sx * .16, SHAFT))); turning and spin(pu, 1, rate, frames, 0, stop)
        if belts: me, _ = beltmesh("cross", 0, 0, .525, sx * SX, 0, .525, M["leather"]); o = put("cross", me, Matrix.Translation((0, 17.6 + sx * .16, SHAFT)), None); o.modifiers.new("s", "SOLIDIFY").thickness = .012
    top = stamp("pulleyT", lambda: pulley(Place(), .62, .36, M["iron2"], 6), Matrix.Translation((0, ey - .3, SHAFT))); turning and spin(top, 1, rate, frames, 0, stop)
    q.box((5.0, 2.0, .55), (0, ey + .3, .27), M["brick"], bevel=.03)
    if not motor:
        def wheel():
            p = Place(); p.lathe([(1.76, -.16), (2.0, -.16), (2.03, -.10), (2.03, .10), (2.0, .16), (1.76, .16), (1.76, -.16)], (0, 0, 0), M["iron2"], (PI / 2, 0, 0), 96); p.cyl(.30, .46, (0, 0, 0), M["iron2"], "y", 32); p.cyl(.12, .62, (0, 0, 0), M["steel"], "y", 24); rivets(p, 1.88, 24, -.165, M["brass"], "y", .03); rivets(p, .23, 8, -.235, M["brass"], "y", .026)
            for i in range(8): a = i * PI / 4; p.rod((.22 * math.cos(a), 0, .22 * math.sin(a)), (1.80 * math.cos(a), 0, 1.80 * math.sin(a)), .070, M["iron2"])
            p.ball(.085, (.95, -.24, 0), M["steel"])
        fly = stamp("flywheel", wheel, Matrix.Translation((0, ey, 2.45))); turning and spin(fly, 1, rate * .55, frames)
        for sx in (-1, 1): q.box((.24, .6, 1.9), (sx * .0 + sx * .42, ey + .42, 1.5), M["iron"]) if sx > 0 else None
        q.cyl(.56, 1.9, (-3.7, ey - .3, 2.45), M["iron2"], "x", 48); q.cyl(.62, .10, (-2.75, ey - .3, 2.45), M["brass"], "x", 48); q.cyl(.62, .10, (-4.62, ey - .3, 2.45), M["brass"], "x", 48); rivets(_at(q, (-2.69, ey - .3, 2.45)), .54, 12, 0, M["iron"], "x", .035); q.box((1.4, .8, 1.5), (-3.7, ey - .3, 1.15), M["brick"]); gauge(q, (-3.7, ey - .92, 3.2), M["brass"], M["face"], M["dark"], 0, .22); q.rod((-3.7, ey - .85, 3.0), (-3.7, ey - .6, 2.9), .03, M["brass"])
        rod_ = stamp("conrod", lambda: Place().rod((-2.35, 0, 0), (0, 0, 0), .055, M["steel"]), Matrix.Translation((0, ey - .3, 2.45))); ro2 = stamp("piston", lambda: Place().rod((-1.0, 0, 0), (0, 0, 0), .075, M["steel"]), Matrix.Translation((0, ey - .3, 2.45)))
        for f in range(1, frames + 3, 2):
            a = 2 * PI * rate * .55 * f / 24; cx, cz = .95 * math.cos(a), -.95 * math.sin(a); xh = cx - math.sqrt(2.35 ** 2 - cz ** 2); ak.key(rod_, "location", f, (cx, ey - .3, 2.45 + cz), "LINEAR"); ak.key(rod_, "rotation_euler", f, (0, -math.atan2(cz, cx - xh), 0), "LINEAR"); ak.key(ro2, "location", f, (xh, ey - .3, 2.45), "LINEAR")
        q.cyl(.95, 4.4, (4.9, ey + .5, 2.2), M["iron2"], "z", 56); [rivets(_at(q, (4.9, ey + .5, z)), .955, 36, 0, M["iron"], r=.026) for z in (1.6, 2.9, 4.2)]; q.cyl(.36, 4, (4.9, ey + .5, 6.2), M["pipe"], "z", 32); q.box((.80, .10, .62), (4.9, ey - .46, .95), M["iron"], bevel=.03); q.box((.52, .05, .34), (4.9, ey - .52, .93), mat("fire", "ff8128", 1, 0, 15, light=True)); gauge(q, (4.9, ey - .50, 2.35), M["brass"], M["face"], M["dark"], 0, .20)
        pipe(q, [(4.9, ey - .1, 4.9), (4.9, ey - .1, 5.9), (-3.7, ey - .1, 5.9), (-3.7, ey - .1, 3.0)], .13, M["pipe"], M["brass"], 1.7); fl = ak.area_light("firelight", (4.7, ey - 1.7, 1.2), (1, .45, .15), 1.0, 240, (0, 11, 1.2))
        for f in range(1, frames + 3, 3): ak.key(fl.data, "energy", f, 240 * rnd.uniform(.7, 1.2), "LINEAR")
        me, _ = beltmesh("main", 0, 0, .625, 0, 2.45 - SHAFT, 2.035, M["leather"], .14)
    else:
        blue = mat("arc", "bfe4ff", .4, 0, 11, light=True); CZ, G = 2.45, 1.70
        q.cyl(1.12 * G, 1.6, (0, ey + .15, CZ), M["iron2"], "y", 80); [q.box((.055 * G, 1.4, .15 * G), (1.17 * G * math.cos(a), ey + .15, CZ + 1.17 * G * math.sin(a)), M["iron2"], (0, -a + PI / 2, 0), .012) for a in [2 * PI * i / 40 for i in range(40)]]; rivets(_at(q, (0, ey - .66, CZ)), 1.045 * G, 24, 0, M["brass"], "y", .045); q.box((3.0, 1.5, .5), (0, ey + .15, .72), M["iron2"], bevel=.05)
        _at(q, (0, ey - .67, CZ)).lathe([(1.50, 0), (1.64, 0), (1.64, .06), (1.50, .06), (1.50, 0)], (0, 0, 0), blue, (PI / 2, 0, 0), 96)
        def rotor():
            p = Place(); p.lathe([(1.12, -.05), (1.36, -.05), (1.36, .05), (1.12, .05), (1.12, -.05)], (0, 0, 0), M["steel"], (PI / 2, 0, 0), 72); p.cyl(.60, .10, (0, 0, 0), M["steel"], "y", 48); p.cyl(.44, .70, (0, -.40, 0), M["iron2"], "y", 48); p.cyl(.12, 1.0, (0, -.45, 0), M["steel"], "y", 24); rivets(p, .52, 8, -.06, M["brass"], "y", .035)
            for i in range(8): a = i * PI / 4; p.rod((.55 * math.cos(a), 0, .55 * math.sin(a)), (1.18 * math.cos(a), 0, 1.18 * math.sin(a)), .07, M["iron2"])
            for i in range(24): a = i * PI / 12; p.box((.13, .11, .05), (1.24 * math.cos(a), -.03, 1.24 * math.sin(a)), M["brass"], (0, -a, 0), .006)
        ro = stamp("rotor", rotor, Matrix.Translation((0, ey - .70, CZ))); spin(ro, 1, rate * .55, frames, 0, stop)
        for i, x in enumerate((-2.3, 2.3)): pipe(q, [(x * .72, ey - .2, 1.0), (x, ey - .2, 1.0), (x, ey - .2, .55), (x * 1.9, ey - .2, .55), (x * 1.9, ey + 1.6, .55)], .05, M["brass"], M["brass"], 1.2)
        pn = _at(q, (3.75, ey + .7, 0)); pn.box((1.7, .16, 2.1), (0, 0, 1.55), mat("slate", "33383b", .4)); [gauge(pn, (-.5 + .5 * j, -.13, 2.2), M["brass"], M["face"], M["dark"], 0, .17) for j in range(3)]
        for j in range(3): pn.rod((-.5 + j * .5, -.1, 1.25), (-.5 + j * .5, -.42, 1.55), .022, M["brass"]); pn.ball(.05, (-.5 + j * .5, -.42, 1.57), M["dark"])
        al = ak.area_light("arcl", (0, ey - 2.0, 2.4), (.62, .84, 1.0), 1.8, 360, (0, 8, 1.2))
        for f in range(1, frames + 3, 3): ak.key(al.data, "energy", f, 360 * (rnd.uniform(.3, 1.3) if 84 < f < 96 else rnd.uniform(.95, 1.04)), "LINEAR")
        me, _ = beltmesh("main", 0, 0, .625, 0, 2.45 - SHAFT, .455, M["leather"], .14)
    o = put("main", me, Matrix.Translation((0, ey - (.3 if not motor else 1.1) + (.3 if not motor else 0), SHAFT)), None); o.modifiers.new("s", "SOLIDIFY").thickness = .014
    if motor: top.location.y = ey - 1.1
    return q


def steam(M, frames, spots):
    """Soft puffs that rise and thin out."""
    m = bpy.data.materials.new("steam"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (1, .96, .9, 1); b.inputs["Roughness"].default_value = 1
    lw, ma, oi, mu = (nt.nodes.new("ShaderNode" + k) for k in ("LayerWeight", "Math", "ObjectInfo", "Math")); ma.operation, ma.inputs[0].default_value = "SUBTRACT", 1.0; lw.inputs[0].default_value = .5; nt.links.new(lw.outputs["Facing"], ma.inputs[1]); mu.operation = "MULTIPLY"; pw = nt.nodes.new("ShaderNodeMath"); pw.operation, pw.inputs[1].default_value = "POWER", 2.4; nt.links.new(ma.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(oi.outputs["Alpha"], mu.inputs[1]); nt.links.new(mu.outputs[0], b.inputs["Alpha"]); m.cycles.emission_sampling = "NONE"
    for (x, y, z, dx) in spots:
        for i in range(12):
            o = put("puff", cached("puff", lambda: Place().ball(.3, (0, 0, 0), m)), Matrix(), None); o.visible_shadow = False; t0 = -26 + i * 11 + rnd.uniform(-3, 3); a = rnd.uniform(-.2, .2)
            for j in range(5): u = j / 4; ak.key(o, "location", t0 + 40 * u, (x + (dx * u ** .6) + a * u, y + a * u, z + 1.7 * u ** 1.2), "LINEAR"); k = .18 + 1.9 * u ** .7; ak.key(o, "scale", t0 + 40 * u, (k, k, k * .8), "LINEAR"); ak.key(o, "color", t0 + 40 * u, (1, 1, 1, .30 * (1 - u) * min(1, u * 6 + .2)), "LINEAR")


def dust(M, n, frames):
    m = mat("mote", "ffe9c4", 1, 0, 1.6)
    for i in range(n):
        o = put("mote", cached("mote", lambda: Place().ball(.0055, (0, 0, 0), m)), Matrix(), None); p0 = Vector((rnd.uniform(-5.5, 5.5), rnd.uniform(-2.5, 12), rnd.uniform(.6, 5))); d = Vector((rnd.uniform(-.5, .5), rnd.uniform(-.4, .4), rnd.uniform(-.2, .35))); ak.key(o, "location", 1, p0, "LINEAR"); ak.key(o, "location", frames, p0 + d, "LINEAR")


def lights(new):
    if not new:
        ak.world((.026, .023, .022), 1.0)
        for sx in (-1, 1): ak.area_light("win", (sx * 7.0, 8, 4.4), (1.0, .79, .55), 9, 560, (0, 8, .6))
        ak.area_light("back", (0, 13.8, 5.9), (1.0, .82, .60), 3, 240, (0, 20.4, 2.4)); ak.area_light("near", (0, -3.5, 6.0), (1.0, .85, .66), 4, 170, (0, 5, 1))
    else:
        ak.world((.40, .47, .56), 1.0); l = bpy.data.lights.new("sun", "SUN"); l.energy, l.angle, l.color = 5.0, math.radians(1.2), (1.0, .83, .63); o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o); return o


def camera_move():
    """Down the aisle to the wheel, a breath, then back out, up and over."""
    return fly([(1, (-.55, -1.6, 1.55), (.25, 20, 2.9), 25, 9), (26, (-.45, 2.4, 1.75), (.10, 20.4, 2.7), 25.5, 9), (56, (-.15, 10.6, 2.10), (0, 20.4, 2.5), 26.5, 8), (80, (0, 14.4, 2.35), (0, 20.4, 2.45), 27, 6), (106, (.05, 14.8, 2.40), (0, 20.4, 2.45), 27, 5.6), (134, (.25, 8.4, 2.45), (-.05, 20.4, 2.3), 25.5, 9), (160, (.35, 1.0, 2.9), (-.05, 13.0, 1.6), 24, 9), (178, (.20, -2.6, 4.6), (0, 10.0, .8), 23.5, 12),
                (200, (-.30, -4.9, 8.4), (0, 8.4, .1), 24, 15), (226, (-1.2, -6.3, 11.2), (.05, 7.8, 0), 25, 17), (252, (-.9, -6.5, 10.2), (.05, 7.5, .1), 25.5, 16), (288, (1.3, -6.0, 6.0), (0, 7.2, .5), 26, 13)], ALL, 9.5)


def relaid(M, frames, today, move):
    """The floor opened up: a loop of light, and every station with its own power."""
    room(M, True, False); glow = mat("current", "ffcf80", .4, 0, 12, light=True); CY, RX, RY = 9.0, 4.6, 8.0; at = lambda a, k=1.0: (RX * k * math.cos(a), CY + RY * k * math.sin(a)); q = Place()
    ip = {"main": mat("white", "f1ede3", .6, bump=.05, scale=20), "wood": mat("oak", "8f785b", .5, bump=.12, scale=14, vary=.18), "metal": M["iron"], "cloth": [mat(f"c{i}", h, .8) for i, h in enumerate(("2f3b45", "9c6a52", "4a4f4c", "6b7560", "7d4a40", "394b63"))]}
    n = 72
    for i in range(n):                                       # the loop lights up as it is drawn
        a0, a1 = 2 * PI * i / n - PI / 2, 2 * PI * (i + 1) / n - PI / 2
        for k_, w_ in ((1, .13), (.40, .06)):
            (x0, y0), (x1, y1) = at(a0, k_), at(a1, k_); L_ = math.dist((x0, y0), (x1, y1)); o = q.box((L_ + .02, w_, .014), ((x0 + x1) / 2, (y0 + y1) / 2, .007), glow, (0, 0, math.atan2(y1 - y0, x1 - x0)), 0); 
            if move: f = MOVE + 20 + i * .34; ak.key(o, "scale", 1, (0, 0, 0), "CONSTANT"); ak.key(o, "scale", f, (1, 1, 1), "CONSTANT")
    k = 5 if today else 8
    for i in range(k):
        a = 2 * PI * i / k + (-PI / 2 if today else PI / 8); x, y = at(a); (x0, y0), (x1, y1) = at(a, .40), at(a, .97); sp = q.box((math.dist((x0, y0), (x1, y1)), .06, .014), ((x0 + x1) / 2, (y0 + y1) / 2, .007), glow, (0, 0, math.atan2(y1 - y0, x1 - x0)), 0)
        if move: ak.key(sp, "scale", 1, (0, 0, 0), "CONSTANT"); ak.key(sp, "scale", MOVE + 34 + i, (.02, 1, 1)); ak.key(sp, "scale", MOVE + 48 + i, (1, 1, 1))
        if today:
            before = set(bpy.data.objects); warm = mat(f"warm{i}", "ffd9a0", .5, 0, 6, light=True); PLACES[i](Place(0, 0, 0, 0, 1.0), ip, warm, people=False); objs = [o for o in bpy.data.objects if o not in before]
            for spots, yw, wi, k_ in PEOPLE[i]: worker(Place(*spots, 0, yw, k_), M, wi, reach=i in (0, 1, 3), cap=False)
            objs = [o for o in bpy.data.objects if o not in before]; e_ = bpy.data.objects.new("place", None); bpy.context.scene.collection.objects.link(e_)
            for o in objs: o.parent = e_
            e_.location, e_.rotation_euler = (x, y, 0), (0, 0, a + PI / 2 if i else 0)
        else:
            e_ = bpy.data.objects.new("station", None); bpy.context.scene.collection.objects.link(e_); stamp("lathe", lambda: lathe_tool(Place(), M), Matrix(), e_); s_ = stamp("spindle", lambda: spindle(Place(), M), Matrix.Translation((0, 0, 1.22)), e_); spin(s_, 0, 2.4, frames, i)
            stamp("own", lambda: (Place().cyl(.17, .40, (-.67, .42, .52), M["enamel"], "y", 32), Place().lathe([(.10, 0), (.14, 0), (.14, .02), (.10, .02), (.10, 0)], (-.67, .215, .52), glow, (PI / 2, 0, 0), 36)), Matrix(), e_); wi = i; stamp(f"worker{i % 4}", lambda: worker(Place(), M, wi), Place(.05, -.75, 0, 0).m, e_)
            sx = 1 if math.cos(a) > 0 else -1; row = sorted([j for j in range(k) if (math.cos(2 * PI * j / k + PI / 8) > 0) == (sx > 0)], key=lambda j: math.sin(2 * PI * j / k + PI / 8)).index(i)
            p0, y0r = (sx * SX, .4 + ((1, 2, 3, 5) if sx > 0 else (0, 2, 3, 4))[row] * STEPY, 0), PI / 2 if sx > 0 else -PI / 2; y1r = a + PI / 2
            while y1r - y0r > PI: y1r -= 2 * PI
            while y1r - y0r < -PI: y1r += 2 * PI
            for f, p_, r_ in ((MOVE + 2 + row * 3, p0, y0r), (MOVE + 36 + row * 3, (x, y, 0), y1r)): ak.key(e_, "location", f, p_); ak.key(e_, "rotation_euler", f, (0, 0, r_))


def build(name, out):
    _lib.clear(); rnd.seed(11); new = name in ("3_relaid", "4_today"); s = start((1920, 1080), 8, .22 if new else .55); s.frame_start, s.frame_end = RANGES[name]; M = palette(new)
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5; c = s.cycles; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 3, 2, 0, 12; c.adaptive_threshold = .06; c.denoising_prefilter = "FAST"
    sun = lights(new)
    if not new:
        room(M); old_floor(M, ALL, motor=name == "2_motor", drop=DROP if name == "2_motor" else None, stop=STOP); dust(M, 170, ALL)
        if name == "1_steam": steam(M, ALL, [(-3.0, 19.0, 3.0, .5), (1.75, 13.6, 4.4, .4), (-7.0, 5.2, 2.9, .9), (7.0, 9.2, 2.9, -.9)])
    else:
        relaid(M, ALL, name == "4_today", name == "3_relaid"); ak.key(sun, "rotation_euler", 160, (math.radians(47), 0, math.radians(-66))); ak.key(sun, "rotation_euler", ALL, (math.radians(42), 0, math.radians(-58)))
    camera_move(); ak.bloom(1.5, .20, .6, 0); s.frame_set(s.frame_start); ak.save(out); print("STATE", name, len(bpy.data.objects), flush=True)


if __name__ == "__main__":
    a = ak.argv()
    for nm in a[1:] or RANGES: build(nm, f"{a[0]}/{nm}.blend")
