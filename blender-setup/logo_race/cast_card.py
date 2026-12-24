"""Transparent line-up of a concept's cast. bpyrun cast_card.py concept.json out.png"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import agentkit as ak
import racers as R
import sets as S

C = json.load(open(ak.argv()[0]))
ak.reset((1, 2))
s = ak.render_settings(res=(1664, 620), samples=40, look="None")
s.view_settings.view_transform, s.view_settings.exposure, s.render.film_transparent = "Khronos PBR Neutral", 0.0, True
ak.world((.9, .93, 1.0), .75)
S.sun((50, 0, -35), "fff0dc", 3.4, .25)
fl = R.rbox("floor", (60, 40, .2), .01, R.mat("f7f5ed", .7, 0), None, (0, 0, -.1)); fl.is_shadow_catcher = True
cast = [R.MAKERS[c["kind"]](n, **{k: v for k, v in c.items() if k not in ("kind", "role")}) for n, c in C["cast"].items()]
xs, half = {4: [-4.35, -1.45, 1.45, 4.35]}[len(cast)], 5.8
if C["set"] == "stadium":
    xs = [-4.6, -2.45, 0.05, 3.55]
for r, x, a, e in zip(cast, xs, ("wave", "stand", "stand", "stand") if C["set"] == "stadium" else ("stand", "stand", "stand", "wave"), ("grin", "scared", "calm", "focus") if C["set"] == "stadium" else (("wow", "scared", "tired", "grin") if C["set"] == "mainstreet" else ("scared", "focus", "happy", "grin"))):
    r.pose(1, .2, (x, 0, 0), 0, a, e)
c = ak.camera("c", 60, [(1, (0, -19.4, 1.5), (0, 0, 1.12))], 16)
ak.cut(1, c)
s.render.filepath = os.path.abspath(ak.argv()[1])
bpy.ops.render.render(write_still=True)
