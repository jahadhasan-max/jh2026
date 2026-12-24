"""The three worlds. Each builder returns nothing; the course runs along Y, finish line at y=0."""
import math
import random

import bpy
import agentkit as ak
from mathutils import Vector
from racers import PI, ball, lathe, mat, mesh_obj, rbox, sphere_mesh, tube, word


DIM = []        # materials whose glow follows the shot's "fairy" level


def sky(stops, strength=1.0):
    """Vertical gradient world. stops: [(position 0..1 from straight down to straight up, hex)]."""
    w = ak.world((0, 0, 0), strength)
    nt = w.node_tree
    tc, sep, ramp = (nt.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1, 1
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    el = ramp.color_ramp.elements
    while len(el) < len(stops):
        el.new(.5)
    for e, (p, c) in zip(el, stops):
        e.position, e.color = p, (*ak.hex_color(c), 1)


def sun(rot, color, energy, angle=.05):
    s = ak.link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))
    s.data.energy, s.data.angle, s.data.color = energy, angle, ak.hex_color(color)
    s.rotation_euler = [math.radians(a) for a in rot]
    return s


def cloud(loc, k, rnd, m):
    for i in range(7):
        ball("cloud", m, k * rnd.uniform(.5, 1), (loc[0] + k * (i - 3) * .62, loc[1] + rnd.uniform(-.4, .4) * k, loc[2] + k * (rnd.uniform(0, .5) + .35 * (1 - abs(i - 3) / 3))))


def pennants(y, x0, x1, z, cols, sag=.9, n=16, emit=0):
    pts = lambda u: (x0 + (x1 - x0) * u, y, z - sag * 4 * u * (1 - u))
    tube("string", [pts(i / 12) for i in range(13)], .018, mat("f7f5ed", .7, 0))
    for i in range(n):
        x, _, zz = pts((i + .5) / n)
        w = abs(x1 - x0) / n * .42
        mesh_obj("pennant", [(x - w, y, zz), (x + w, y, zz), (x, y + .03, zz - w * 2.3)], [(0, 1, 2)], mat(cols[i % len(cols)], .7, 0), smooth=False)


def arch(w, h, label, color, text_color, y=0.0, size=.8, bulbs=False, post_m=None, both=True):
    pm = post_m or mat(color, .35, .5)
    for s in (-1, 1):
        rbox("post", (.5, .5, h), .1, pm, None, (s * w / 2, y, h / 2))
        ball("knob", mat("f0a860", .3, .6), .34, (s * w / 2, y, h + .3))
    rbox("beam", (w + .9, .44, 1.25), .14, mat(color, .35, .5), None, (0, y, h - .35))
    word(label, size, mat(text_color, .4, .2), None, .04, .015, (0, y - .27, h - .35 - size * .36), bold=False)
    if both:
        b = word(label, size, mat(text_color, .4, .2), None, .04, .015, (0, y + .27, h - .35 - size * .36)); b.rotation_euler = (PI / 2, 0, PI)
    if bulbs:
        for i in range(int(w * 2.4)):
            for z in (h + .16, h - .86):
                ball("bulb", mat("ffd890", .3, 0, 9), .055, (-w / 2 - .2 + (w + .4) * i / (int(w * 2.4) - 1), y - .24, z))


def checkers(w, y, d=1.0):
    n = int(w / .5)
    for i in range(n):
        for j in range(2):
            rbox("chk", (.5, d / 2, .02), .004, mat("f7f5ed" if (i + j) % 2 else "16251f", .6, .1), None, (-w / 2 + .25 + i * .5, y + (j - .5) * d / 2, .012), 1)


def blob_mesh():
    """Crowd member: pill body with two eyes, coloured per object."""
    v, f, idx, seg, rings = [], [], [], 20, 14
    for j in range(rings + 1):
        t = PI * j / rings
        for i in range(seg):
            a = 2 * PI * i / seg
            z = math.cos(t)
            v.append((.36 * math.sin(t) * math.cos(a), .32 * math.sin(t) * math.sin(a), .55 + (.55 if z > 0 else .5) * z))
    for j in range(rings):
        for i in range(seg):
            k = (i + 1) % seg
            f.append((j * seg + i, (j + 1) * seg + i, (j + 1) * seg + k, j * seg + k)); idx.append(0)
    for s in (-1, 1):
        for r, y, mi in ((.10, -.27, 1), (.055, -.345, 2)):
            b = len(v)
            for j in range(7):
                t = PI * j / 6
                for i in range(12):
                    a = 2 * PI * i / 12
                    v.append((s * .12 + r * math.sin(t) * math.cos(a), y + r * .8 * math.sin(t) * math.sin(a), .78 + r * math.cos(t)))
            for j in range(6):
                for i in range(12):
                    k = (i + 1) % 12
                    f.append((b + j * 12 + i, b + (j + 1) * 12 + i, b + (j + 1) * 12 + k, b + j * 12 + k)); idx.append(mi)
    me = bpy.data.meshes.new("blob")
    me.from_pydata(v, [], f)
    for m in (ak.object_color_material("crowd", 0, .6), mat("fbfaf4", .3, .3), mat("0b0d0c", .2, .5)):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.update()
    return me


def stadium(frames):
    sky([(0, "dfe9d8"), (.5, "fbe3c4"), (.58, "a9dbe6"), (1, "2f86c4")], .85)
    sun((48, 0, -38), "ffe2b8", 4.6)
    grass, trk, cream = mat("6fae5b", .95, 0), mat("d9683f", .85, 0), mat("fbf3e2", .7, 0)
    rbox("grass", (90, 130, .4), .01, grass, None, (0, 20, -.24), 1)
    rbox("track", (11, 74, .06), .01, trk, None, (0, 18, -.03), 1)
    for x in (-5.4, -3.2, -1.1, 1.0, 5.4):
        rbox("lane", (.11, 74, .01), .002, cream, None, (x, 18, .005), 1)
    rbox("startline", (11, .22, .012), .002, cream, None, (0, 23.2, .008), 1)
    rnd = random.Random(7)
    cols = [ak.hex_color(c) for c in ("e9b591", "f7f5ed", "2f8f6b", "f4c84a", "5aa7c9", "e2675f", "8fc7a3", "c4532c", "b9a0d8")]
    me = blob_mesh()
    for s in (-1, 1):
        rbox("wall", (.4, 60, 1.1), .08, mat("1f5a45", .5, .3), None, (s * 7.4, 14, .55), 3)
        for y, t in ((2, "LESS BUSYWORK"), (13, "GO GO GO"), (24, "MORE HUMAN"), (35, "LESS BUSYWORK")):
            w = word(t, .85, mat("f7f5ed", .6, 0), None, .015, .004, (s * 7.18, y, .27)); w.rotation_euler = (PI / 2, 0, -s * PI / 2)
        for r in range(6):
            rbox("tier", (1.25, 60, .8), .05, mat("e4e8da" if r % 2 else "cfd8c4", .8, 0), None, (s * (8.6 + r * 1.2), 14, .8 + r * .72), 2)
            for i in range(44):
                if rnd.random() < .06:
                    continue
                y = -14 + i * 1.3 + rnd.uniform(-.2, .2)
                o = ak.link(bpy.data.objects.new("fan", me))
                o.color = (*rnd.choice(cols), 0)
                z, k = 1.2 + r * .72, rnd.uniform(.85, 1.15)
                o.rotation_euler, o.scale = (0, 0, -s * PI / 2 + rnd.uniform(-.3, .3)), (k, k, k)
                o.location = (s * (8.55 + r * 1.2), y, z)
                n, ph = rnd.choice((7, 8, 9)), rnd.randrange(8)
                for q, f in enumerate(range(1 - ph, frames + n, n)):
                    ak.key(o, "location", f, (o.location.x, y, z + (.30 * rnd.uniform(.4, 1) if q % 2 else 0)), "BEZIER")
    for i in range(5):
        pennants(4 + i * 7.5, -8.6, 8.6, 6.6, ["e9b591", "1f5a45", "f7f5ed", "c4532c"], 1.0, 20)
    # far stand closes the view behind the start line
    for r in range(6):
        rbox("tier", (20, 1.25, .8), .05, mat("e4e8da" if r % 2 else "cfd8c4", .8, 0), None, (0, 46 + r * 1.2, .8 + r * .72), 2)
        for i in range(15):
            o = ak.link(bpy.data.objects.new("fan", me)); o.color = (*rnd.choice(cols), 0); o.location = (-9 + i * 1.3, 46 + r * 1.2, 1.2 + r * .72)
    m = mat("ffffff", .95, 0)
    for x, y, z, k in ((-26, 70, 18, 4), (20, 80, 24, 5), (0, 95, 30, 5), (38, 60, 16, 3.6), (-45, 80, 28, 5)):
        cloud((x, y, z), k, rnd, m)
    arch(12.2, 5.4, "FINISH", "1f5a45", "f7f5ed", 0, .95)
    checkers(11, 0)


def shop(x, y, w, h, body, awn, sign, side, rnd):
    """Storefront; the facade faces the road."""
    d, f = 3.0, x - side * 1.5
    rbox("shop", (d, w, h), .06, mat(body, .8, 0), None, (x, y, h / 2), 2)
    rbox("cornice", (d + .35, w + .2, .28), .08, mat("fbf3e2", .7, 0), None, (x, y, h), 2)
    fr, gl = mat("fbf3e2", .6, .1), mat("ffbf6b", .15, 1, .75)
    rbox("win", (.10, w * .52, 1.5), .04, fr, None, (f, y - w * .16, 1.35), 2); rbox("glass", (.12, w * .46, 1.3), .02, gl, None, (f, y - w * .16, 1.35), 2)
    rbox("door", (.12, w * .22, 2.1), .04, mat(awn, .5, .3), None, (f, y + w * .3, 1.05), 2); rbox("dglass", (.14, w * .14, 1.0), .02, gl, None, (f, y + w * .3, 1.4), 2)
    for i in range(3):
        yy = y - w * .3 + i * w * .3
        rbox("upwin", (.1, .72, 1.0), .04, fr, None, (f, yy, h - 1.15), 2); rbox("upglass", (.12, .56, .84), .02, gl if rnd.random() < .7 else mat("48606b", .2, .5), None, (f, yy, h - 1.15), 2)
    n = 9
    for i in range(n):
        o = rbox("awn", (1.25, w * .94 / n, .07), .02, mat(awn if i % 2 else "fbf3e2", .75, 0), None, (f - side * .5, y - w * .47 + (i + .5) * w * .94 / n, 2.55), 2)
        o.rotation_euler = (0, -side * .5, 0)
    rbox("board", (.12, w * .8, .56), .05, mat("1f3d32", .5, .2), None, (f - side * .02, y, 3.12), 3)
    t = word(sign, .42, mat("ffe7bd", .5, 0, .6), None, .02, .006, (f - side * .10, y, 2.98)); t.rotation_euler = (PI / 2, 0, -side * PI / 2)


def mainstreet(frames):
    sky([(0, "5a3a44"), (.5, "ffb066"), (.56, "f58f6c"), (.68, "a56b93"), (1, "2f3f78")], .9)
    sun((66, 0, -152), "ffae62", 5.5, .03)
    sun((52, 0, -28), "fff0dc", 3.2, .12)
    rbox("road", (9.4, 90, .06), .01, mat("6b5f63", .8, 0), None, (0, 26, -.03), 1)
    for i in range(22):
        rbox("dash", (.16, 1.5, .012), .003, mat("fbe9c6", .7, 0), None, (0, -14 + i * 3.4, .006), 1)
    rnd = random.Random(11)
    names = ["COFFEE", "BAKERY", "FLOWERS", "BOOKS", "REPAIRS", "TAILOR", "TOYS", "SALON", "PIZZA", "BIKES"]
    bodies = ["e7a583", "8fb59a", "f0d3a0", "c97f6a", "9cb4c4", "e8c4b8", "b7a3c4"]
    awns = ["c4532c", "1f5a45", "3d6f94", "b0455a", "d99a34"]
    k = 0
    for s in (-1, 1):
        rbox("walk", (6, 90, .16), .03, mat("d8c3ac", .85, 0), None, (s * 7.6, 26, .03), 2)
        y = -8
        while y < 58:
            w = rnd.uniform(4.6, 5.8)
            shop(s * 8.5, y + w / 2, w, rnd.uniform(4.6, 6.6), bodies[k % 7], awns[(k * 2 + (s > 0)) % 5], names[k % 10], s, rnd)
            y += w + .12; k += 1
        for i in range(9):
            y = -6 + i * 7.2
            pole = mat("23322c", .4, .5)
            tube("lamp", [(s * 5.2, y, 0), (s * 5.2, y, 3.6), (s * 5.2, y, 3.9)], .055, pole)
            ball("globe", mat("ffd58a", .3, 0, 7), .22, (s * 5.2, y, 4.05))
            for q in range(12):
                a, e, rr = rnd.uniform(0, 6.28), rnd.uniform(-.6, 1.2), rnd.uniform(.3, .5)
                ball("tree", mat(rnd.choice(["4d8a4f", "6b9a48", "3f7a55", "5a9350"]), .9, 0), rr, (s * 5.5 + .45 * math.cos(a) * math.cos(e), y + 3.6 + .45 * math.sin(a) * math.cos(e), 2.15 + .6 * math.sin(e)))
            tube("trunk", [(s * 5.5, y + 3.6, .1), (s * 5.5, y + 3.6, .8), (s * 5.5, y + 3.6, 1.7)], .09, mat("6b4630", .9, 0))
    for i in range(9):
        y = -3 + i * 6
        p = lambda u: (-5.2 + 10.4 * u, y, 4.9 - 3.6 * u * (1 - u))
        tube("wire", [p(q / 10) for q in range(11)], .012, mat("23322c", .6, 0))
        for q in range(15):
            x, yy, z = p((q + .5) / 15); ball("bulb", mat("ffcf7a", .3, 0, 12), .06, (x, yy, z - .07))
    ball("sundisc", mat("ffd9a0", 1, 0, 5), 7, (-9, 150, 9))
    arch(10.8, 5.2, "FINISH", "1f5a45", "f7f5ed", 0, .9, bulbs=True)
    checkers(9.4, 0)


def wood(name, c1, c2, scale=1.0):
    m = ak.material(name, ak.hex_color(c1), .42)
    nt = m.node_tree
    tc, mp, no, rp = (nt.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    mp.inputs["Scale"].default_value = (2.2 * scale, .12 * scale, 2.2 * scale)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Distortion"].default_value = 2.0, 6, 1.6
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .32, .7
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (*ak.hex_color(c1), 1), (*ak.hex_color(c2), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], no.inputs["Vector"])
    nt.links.new(no.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def book(x, y, z, size, color, rot, title):
    w, d, h = size
    e = ak.empty("book", (x, y, z)); e.rotation_euler = (0, 0, rot)
    rbox("pages", (w * .95, d * .95, h * .8), .02, mat("f4ead2", .9, 0), e, (0, 0, h / 2), 2)
    for zz in (h * .05, h * .95):
        rbox("cover", (w, d, h * .1), .02, mat(color, .5, .3), e, (0, 0, zz), 2)
    rbox("spine", (w, .10, h), .04, mat(color, .5, .3), e, (0, -d / 2, h / 2), 3)
    word(title, h * .62, mat("f7e2b8", .5, .2), e, .01, .003, (0, -d / 2 - .06, h * .28))
    return h


def tabletop(frames):
    DIM.clear()
    sky([(0, "10131f"), (.5, "1b2440"), (1, "0f1630")], .55)
    wd = wood("wood", "6b3b20", "a8683a")
    for i in range(7):
        rbox("plank", (2.96, 80, .4), .035, wd, None, (-9 + i * 3, 20, -.2), 2)
    rnd = random.Random(5)
    # tape-measure race course
    rbox("tape", (6.2, 62, .03), .01, mat("f3bd3a", .45, .4), None, (0, 24, .016), 2)
    for i in range(60):
        L = 1.2 if i % 5 == 0 else .55
        for s in (-1, 1):
            rbox("tick", (L, .07, .008), .002, mat("2b2320", .6, 0), None, (s * (3.0 - L / 2), i, .034), 1)
        if i % 5 == 0 and i:
            for s in (-1, 1):
                w = word(str(i), .62, mat("2b2320", .6, 0), None, .003, 0, (s * 2.15, i + .16, .036)); w.rotation_euler = (0, 0, 0)
    # wall and window with the moon
    rbox("wall", (70, .4, 40), .01, mat("263a52", .9, 0, .16), None, (0, 58, 8), 1)
    rbox("night", (17, .1, 15), .01, mat("16244e", 1, 0, .9), None, (0, 57.6, 13), 1)
    fr = mat("e9e2d0", .6, .1)
    for x in (-8.7, 0, 8.7):
        rbox("fr", (.55 if x else .3, .5, 15.6), .06, fr, None, (x, 57.3, 13), 2)
    for z in (5.3, 13.6, 20.7):
        rbox("fr", (18, .5, .55 if z != 13.6 else .3), .06, fr, None, (0, 57.3, z), 2)
    for _ in range(70):
        ball("star", mat("fff3d0", 1, 0, 8), rnd.uniform(.03, .08), (rnd.uniform(-8, 8), 57.45, rnd.uniform(6, 20)))
    # giant still life lining the course
    h = 0
    for c, r, t in (("8c3b2e", .1, "RECIPES"), ("2c5a6b", -.08, "BUDGET"), ("c98a3a", .14, "HOMEWORK")):
        h += book(-5.8, 21, h, (3.9, 3.0, .75), c, r, t)
    h = 0
    for c, r, t in (("3f6b4f", -.12, "BILLS"), ("9b4a63", .06, "TO DO")):
        h += book(5.9, 9.5, h, (3.6, 3.0, .7), c, r, t)
    lathe("mug", [(1.35, 0), (1.45, .1), (1.45, 3.0), (1.40, 3.06), (1.32, 3.0), (1.32, 2.5), (.01, 2.5)], mat("3d8f86", .2, .8)).location = (-5.6, 10, 0)
    lathe("cocoa", [(1.31, 2.62), (.01, 2.62)], mat("4a2616", .2, .5)).location = (-5.6, 10, 0)
    tube("mughandle", [(-6.9, 10, 2.5), (-8.3, 10, 2.6), (-8.3, 10, .6), (-6.9, 10, .7)], .2, mat("3d8f86", .2, .8))
    for i, c in enumerate(("e2675f", "f4c84a", "5aa7c9")):
        a = .5 + i * .35
        tube("crayon", [(5 + i * .5, 17 + i * .9, .25), (6.6 + i * .5, 17 + i * .9 + a, .25), (8.4 + i * .3, 17 + i * .9 + a * 2, .25)], .24, mat(c, .6, .1))
    lathe("lampbase", [(1.5, 0), (1.5, .2), (.4, .4), (.22, .8), (.22, 5.2)], mat("c98a3a", .25, .6, metallic=.6)).location = (7.5, 26, 0)
    sh = lathe("shade", [(3.1, 4.6), (1.7, 7.6)], mat("ffcb84", .8, 0, 1.9)); sh.location = (7.5, 26, 0)
    sh.data.polygons[-1].select = True
    # fairy lights: soft bokeh above, a runner of light beside the course
    for s in (-1, 1):
        for j in range(3):
            P = lambda u: (s * (4.4 + j * 1.9 + .5 * math.sin(u * 21 + j)), -4 + 60 * u, 4.4 + j * 1.6 + .7 * math.sin(u * 34 + j * 2))
            tube("fw", [P(q / 60) for q in range(61)], .012, mat("20302a", .7, 0))
            for q in range(64):
                ball("fairy", mat(rnd.choice(["ffc874", "ffc874", "ffb35c", "ffe2ae"]), 1, 0, 16), .075, P(q / 63))
        for q in range(46):
            ball("runner", mat("ffc874", 1, 0, 10), .06, (s * (3.45 + .1 * math.sin(q * 1.7)), q * 1.2, .07))
    for s in (-1, 1):
        tube("pencil", [(s * 3.7, 0, 0), (s * 3.7, 0, 2), (s * 3.7, 0, 4.3)], .17, mat("e8a83a" if s < 0 else "3d8f86", .4, .4))
        o = lathe("tip", [(.17, 0), (.05, .36), (.01, .46)], mat("e8c79a", .7, 0)); o.location = (s * 3.7, 0, 4.3)
    pennants(0, -3.7, 3.7, 4.15, ["e2675f", "f4c84a", "3d8f86", "f7f5ed"], .55, 13)
    DIM.extend({id(m): m for m in [mat("ffcb84", .8, 0, 1.9), mat("ffc874", 1, 0, 10)] + [mat(c, 1, 0, 16) for c in ("ffc874", "ffb35c", "ffe2ae")]}.values())
    a = ak.area_light("warm", (6.5, 24, 9), ak.hex_color("ffb765"), 3, 2600, (0, 12, 0)); a["fx"] = "lamp"
    b = ak.area_light("front", (-7, -9, 8), ak.hex_color("ffd2a0"), 5, 3000, (0, 6, 1)); b["fx"] = "lamp"
    c = ak.area_light("moonlight", (-10, 40, 16), ak.hex_color("7fa6ff"), 6, 5200, (0, 8, 0))
    d = ak.area_light("fill", (8, -10, 6), ak.hex_color("8fa6ea"), 6, 700, (0, 6, 1))


SETS = {"stadium": stadium, "mainstreet": mainstreet, "tabletop": tabletop}
