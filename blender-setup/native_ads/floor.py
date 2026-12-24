"""Concept: The Floor. Factories swapped the steam engine for a motor and nothing changed, until they rebuilt the floor.
bpyrun floor.py OUT_DIR [still names] [--small]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ROWS, PITCH, SHAFT = 6, 4.1, 5.3


def machine(p, iron, steel, brass):
    """An old belt-driven lathe, simplified."""
    p.box((1.9, .62, .16), (0, 0, .86), iron, bevel=.04); p.box((.34, .56, .82), (-.72, 0, .40), iron, bevel=.05); p.box((.30, .56, .82), (.72, 0, .40), iron, bevel=.05)
    p.box((.52, .46, .46), (-.62, 0, 1.16), iron, bevel=.06); p.cyl(.30, .13, (-.62, 0, 1.36), iron, "y", 36); p.cyl(.24, .16, (-.98, 0, 1.22), iron, "x", 36); p.cyl(.17, .10, (-.28, 0, 1.22), steel, "x"); p.cyl(.055, .80, (.1, 0, 1.22), steel, "x", 18)
    p.box((.24, .34, .32), (.66, 0, 1.08), iron, bevel=.04); p.cyl(.13, .05, (.82, 0, 1.12), brass, "x"); p.box((.34, .44, .10), (.12, 0, .98), steel, bevel=.02); p.rod((.12, -.3, 1.02), (.12, -.42, 1.02), .02, steel); p.cyl(.09, .03, (.12, -.42, 1.02), brass, "y")


def belt(a, b, w, m, sag=.0, n=10):
    """Flat leather strip between two points, width along x."""
    a, b = Vector(a), Vector(b); v = []
    for i in range(n + 1):
        t = i / n; c = a.lerp(b, t) + Vector((0, sag * math.sin(PI * t), 0)); v += [tuple(c - Vector((w / 2, 0, 0))), tuple(c + Vector((w / 2, 0, 0)))]
    me = bpy.data.meshes.new("belt"); me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
    o = put("belt", me, Matrix(), m, smooth=True); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .014


def path(points, w, z, m, n=16):
    """Smooth glowing inlay in the floor through the given points."""
    cu = bpy.data.curves.new("path", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for q, (x, y) in zip(sp.bezier_points, points): q.co = (x, y, z); q.handle_left_type = q.handle_right_type = "AUTO"
    sp.resolution_u = n; prof = bpy.data.curves.new("prof", "CURVE"); ps = prof.splines.new("POLY"); ps.points.add(1); ps.points[0].co, ps.points[1].co = (-w / 2, 0, 0, 1), (w / 2, 0, 0, 1)
    po = bpy.data.objects.new("prof", prof); cu.bevel_mode, cu.bevel_object = "OBJECT", po; cu.materials.append(m)
    o = bpy.data.objects.new("path", cu); bpy.context.scene.collection.objects.link(o); return o


def hall(iron, brick, plank, glass, length=30, width=15, roof=True, low=False):
    q = Place(); h = 8.2 if not low else .55
    n = int(width / .42)
    q.box((width, length, .06), (0, length / 2 - 3, -.14), mat("under", "17120d", .9), bevel=0)
    for i in range(n): q.box((.405, length, .10), (-width / 2 + (i + .5) * width / n, length / 2 - 3, -.05), plank, bevel=.012)
    for sx in (-1, 1):
        q.box((.5, length, 1.5 if not low else .55), (sx * (width / 2 + .25), length / 2 - 3, .75 if not low else .27), brick)
        if low: continue
        q.box((.5, length, 1.3), (sx * (width / 2 + .25), length / 2 - 3, 7.6), brick)
        for k in range(7):
            y = -2.2 + k * 4.3; q.box((.62, 1.15, 8.2), (sx * (width / 2 + .22), y - .55, 4.1), brick)
            q.box((.04, 3.2, 5.5), (sx * (width / 2 + .32), y + 1.62, 4.2), glass, bevel=0)
            for m_ in range(5): q.box((.09, .06, 5.5), (sx * (width / 2 + .2), y + .1 + m_ * .76, 4.2), iron, bevel=0)
            for m_ in range(6): q.box((.09, 3.2, .06), (sx * (width / 2 + .2), y + 1.62, 1.5 + m_ * 1.08), iron, bevel=0)
    if low: return
    q.box((width + 1, .5, 9), (0, length - 2.9, 4.5), brick)
    if roof:
        for k in range(8):
            y = -2.5 + k * 3.9; q.box((width, .16, .30), (0, y, 7.0), iron); q.rod((-width / 2, y, 7.1), (0, y, 9.6), .07, iron); q.rod((width / 2, y, 7.1), (0, y, 9.6), .07, iron)
            for sx in (-1, 1): q.rod((sx * width / 4, y, 7.1), (sx * width / 4, y, 8.3), .045, iron)
        for sx in (-1, 1): q.box((width / 2 + .9, length, .12), (sx * width / 4, length / 2 - 3, 8.5), mat("roof", "16130f", .9), (0, sx * math.atan2(2.6, width / 2), 0), 0)


def scene(res, samples, engine="steam", belts=1.0, new=0, today=False):
    """engine steam|motor. belts 1 on, 0 gone. new 1: every machine has its own power and the floor is relaid."""
    s = start(res, samples, .35 if not new else .1); rnd = random.Random(7)
    iron, steel, brass = mat("iron", "1d2022", .42, .75, bump=.10, scale=26, vary=.2), mat("steel", "9aa0a3", .24, 1.0, bump=.03, scale=60), mat("brass", "b08a4a", .3, 1.0)
    brick, plank = mat("brick", "4a3a31", .9, bump=.7, scale=5, vary=.35), mat("plank", "4b3a2a", .52, bump=.25, scale=7, vary=.4)
    leather, dawn = mat("leather", "4d2f1c", .55, bump=.1, scale=30), mat("dawn", "ffe2bd" if not new else "fff1dc", 1, 0, 5.5 if not new else 3, light=True)
    ak.world((.020, .019, .020) if not new else (.36, .42, .50), 1.0)
    glow = mat("current", "ffd48a" if new else "bfe6ff", .4, 0, 11, light=True)
    if not new:
        hall(iron, brick, plank, dawn)
        q = Place(); q.cyl(.075, 25, (0, 9.6, SHAFT), steel, "y", 24)
        for k in range(7):
            y = -1.6 + k * 3.9; q.box((.18, .22, 1.7), (0, y, SHAFT + .85), iron); q.cyl(.17, .26, (0, y, SHAFT), iron, "y")
        for sx in (-1, 1):
            q.cyl(.05, 25, (sx * 3.4, 9.6, SHAFT), steel, "y", 18)
        for k in range(ROWS):
            y = .6 + k * PITCH * .82
            for sx in (-1, 1):
                p = Place(sx * 3.5, y, 0, PI / 2 if sx > 0 else -PI / 2); machine(p, iron, steel, brass)
                yy = y + (-.98 if sx > 0 else .98) * 1.0; q.cyl(.42, .17, (sx * 3.4, yy, SHAFT), iron, "y", 40)
                if belts:
                    for d in (-1, 1): 
                        a, b = (sx * 3.4 + d * .42, yy, SHAFT), (sx * 3.5 + d * .24, yy, 1.22); sb = belt((0, 0, 0), (0, 1, 0), .01, leather) if False else None
                        me = bpy.data.meshes.new("b"); w_ = .065; me.from_pydata([(a[0], yy - w_, a[2]), (a[0], yy + w_, a[2]), (b[0], yy + w_, b[2]), (b[0], yy - w_, b[2])], [], [(0, 1, 2, 3)]); o = put("b", me, Matrix(), leather); sm = o.modifiers.new("s", "SOLIDIFY"); sm.thickness = .012
                elif True:
                    pts = [(sx * 3.5 + rnd.uniform(-.6, .6), yy + rnd.uniform(-.9, .9)) for _ in range(5)]; path(pts, .13, .02 + rnd.uniform(0, .02), leather)
        # the one engine, far end
        ey = 20.6
        if engine == "steam":
            w = Place(0, ey, 2.55); prof = [(2.18, -.17), (2.42, -.17), (2.46, -.10), (2.46, .10), (2.42, .17), (2.18, .17)]
            w.lathe(prof + prof[:1], (0, 0, 0), iron, (PI / 2, 0, 0), 96); w.cyl(.34, .5, (0, 0, 0), iron, "y")
            for i in range(8): a = i * PI / 4 + .2; w.rod((.25 * math.cos(a), 0, .25 * math.sin(a)), (2.25 * math.cos(a), 0, 2.25 * math.sin(a)), .075, iron)
            q.box((4.4, 1.3, .7), (0, ey + .1, .35), brick); q.cyl(.62, 2.2, (-3.6, ey - .1, 1.6), iron, "x"); q.cyl(.68, .12, (-2.5, ey - .1, 1.6), brass, "x"); q.rod((-2.5, ey - .3, 1.6), (.9, ey - .3, 2.9), .06, steel); q.cyl(.55, 7, (4.7, ey + .6, 3.5), iron)
            q.box((1.2, .06, .8), (4.7, ey + .02, 1.0), mat("fire", "ff8a2e", 1, 0, 16, light=True)); ak.area_light("fire", (4.4, ey - 1.6, 1.1), (1, .45, .14), 1.4, 260, (0, 12, 1.5))
            top, bot = (0, ey - .35, SHAFT), 2.4
        else:
            q.box((3.6, 1.9, .55), (0, ey, .28), brick); q.cyl(1.25, 2.2, (0, ey, 1.95), iron, "y", 64)
            for i in range(28): a = 2 * PI * i / 28; q.box((.05, 1.7, .16), (1.31 * math.cos(a), ey, 1.95 + 1.31 * math.sin(a)), iron, (0, -a + PI / 2, 0), .01)
            Place().lathe([(.98, 0), (1.10, 0), (1.10, .05), (.98, .05), (.98, 0)], (0, ey - 1.13, 1.95), glow, (PI / 2, 0, 0), 72); q.cyl(.30, .7, (0, ey - 1.3, 1.95), steel, "y")
            ak.area_light("spark", (0, ey - 2.2, 2.2), (.62, .84, 1.0), 1.4, 420, (0, 10, 1.5))
        for d in (-1, 1):
            me = bpy.data.meshes.new("mb"); r0 = .5 if engine == "steam" else .30; z0 = 2.55 if engine == "steam" else 1.95; r0 = 2.44 if engine == "steam" else .30; yb = ey - (.0 if engine == "steam" else 1.45)
            me.from_pydata([(d * .55, yb - .15, SHAFT), (d * .55, yb + .15, SHAFT), (d * r0, yb + .15, z0), (d * r0, yb - .15, z0)], [], [(0, 1, 2, 3)]); o = put("mb", me, Matrix(), leather); sm = o.modifiers.new("s", "SOLIDIFY"); sm.thickness = .02
        q.cyl(.55, .4, (0, ey - (.0 if engine == "steam" else 1.45), SHAFT), iron, "y", 48)
        ak.area_light("face", (0, ey - 4.2, 2.2), (1.0, .82, .62), 2.0, 170, (0, ey, 2.6))
        for sx in (-1, 1): ak.area_light("win", (sx * 7.0, 9, 4.6), (1.0, .80, .56), 9, 520, (0, 9, .5))
        men = [mat("coat", "23262a", .9), mat("coat2", "3a322a", .9)]
        for x, y in ((2.35, 1.2), (-2.35, 5.0), (2.3, 11.0), (-2.3, 14.2)): person(q, x, y, men[int(y) % 2])
    else:
        hall(iron, mat("brick2", "7a6353", .9, bump=.7, scale=5, vary=.3), mat("plank2", "8a7054", .5, bump=.22, scale=7, vary=.28), dawn, roof=False)
        CY, RX, RY = 9.4, 4.7, 8.6; at = lambda a, k=1.0: (RX * k * math.cos(a), CY + RY * k * math.sin(a))
        path([at(2 * PI * i / 20) for i in range(21)], .12, .012, glow); path([at(2 * PI * i / 20, .42) for i in range(21)], .05, .012, glow)
        ip = {"main": mat("white", "f1ede3", .6, bump=.05, scale=20), "wood": mat("oak", "8f785b", .5, bump=.12, scale=14, vary=.18), "metal": mat("ironm", "2b2c2d", .4, .6), "cloth": [mat(f"c{i}", h, .8) for i, h in enumerate(("2f3b45", "9c6a52", "4a4f4c", "6b7560", "7d4a40", "394b63"))]}
        warm = mat("warm", "ffd9a0", .5, 0, 6, light=True)
        k_ = 5 if today else 8
        for i in range(k_):
            a = 2 * PI * i / k_ + (-PI / 2 if today else PI / 8); x, y = at(a); path([at(a, .42), at(a, .97)], .06, .013, glow)
            if today: PLACES[i](Place(x, y, 0, a + PI / 2 if i else 0, 1.0), ip, warm)
            else:
                p = Place(x, y, 0, a + PI / 2); machine(p, iron, steel, brass); p.cyl(.20, .42, (-.62, .42, .55), mat("motor", "d9d4c8", .4), "y"); p.lathe([(.13, 0), (.17, 0), (.17, .02), (.13, .02), (.13, 0)], (-.62, .21, .55), glow, (PI / 2, 0, 0), 40); person(p, .1, -.95, ip)
        l = bpy.data.lights.new("sun", "SUN"); l.energy, l.angle, l.color = 4.4, math.radians(2), (1.0, .84, .66); o = bpy.data.objects.new("sun", l); s.collection.objects.link(o); o.rotation_euler = (math.radians(40), 0, math.radians(-62))
    ak.bloom(1.5, .30, .75, 0)
    return s


STILLS = {
    "1_steam": (dict(), ((-.9, -4.6, 2.2), (.35, 16, 3.1), 27, 4)),
    "2_swap": (dict(engine="motor"), ((1.4, 13.2, 1.7), (-.1, 20.6, 2.7), 27, 2.8)),
    "3_let_go": (dict(engine="motor", belts=0), ((-1.6, -3.4, 1.15), (.8, 9, 1.9), 26, 3.2)),
    "4_relaid": (dict(new=1), ((-2.5, -9.5, 13.5), (.2, 8.2, 0), 27, 5.6)),
    "5_today": (dict(new=1, today=True), ((2.2, -8.6, 9.6), (-.1, 7.6, .2), 27, 5.6)),
}
if __name__ == "__main__":
    args = ak.argv(); small = "--small" in args; args = [a for a in args if not a.startswith("--")]
    for name in args[1:] or STILLS:
        kw, cam = STILLS[name]
        scene((960, 540) if small else (1920, 1080), 16 if small else 20, **kw); camera(cam[0], cam[1], cam[2], cam[3]); shoot(f"{args[0]}/{name}.png"); print("SHOT", name, flush=True)
