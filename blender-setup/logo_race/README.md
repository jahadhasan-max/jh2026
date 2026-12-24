# Logo race: three short 3D ads

One JSON file per ad in `concepts/`: cast, shots, cameras, expressions, effects.
Everything else is shared.

| Ad | Set | Length |
|---|---|---|
| `1_word_race` The Big Race | stadium | 14.5 s |
| `2_main_street` Main Street Dash | shop street at dusk | 15.0 s |
| `3_beat_bedtime` Beat Bedtime | kitchen table at night | 14.8 s |

Lengths include the 1.5 s brand card.

## Make one

```bash
S=.claude/skills/blender/scripts; L=blender-setup/logo_race; C=1_word_race
$S/mcp_up.sh
cat > /tmp/b.py <<PY
import sys; sys.path.insert(0, "$PWD/$L")
import build; build.build("$PWD/$L/concepts/$C.json", "/tmp/$C.blend")
PY
~/.cache/blender-agent/mcp-2.7.0/bin/python $S/mcp_call.py --code /tmp/b.py   # build over MCP
$S/bpyrun $S/render.py /tmp/$C.blend /tmp/$C --samples 8                      # about 6 s a frame, resumable
$L/assemble.sh $C /tmp/$C $C.mp4                                              # card, score, 1080p MP4
```

- `racers.py` characters, poses, expressions
- `sets.py` stadium, main street, tabletop
- `build.py` JSON to scene
- `score.py` music and sound effects, synthesised with numpy
- `endcard.js` iris-out to the brand badge and name (Playwright)
- `cast_card.py` cast line-up still

Before a full render, preview the first and last frame of every shot at
`--percent 34 --samples 6`: that is where a moving camera crops a character.

Fonts: Fredoka and Gelasio, both SIL Open Font License (see `fonts/`).
