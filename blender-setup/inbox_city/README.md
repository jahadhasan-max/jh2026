# Inbox City

One continuous 15-second shot: a closed shop, a buzzing phone, a city built from unread messages, and the drafts a person approves in the morning.

1. `node cards.js` draws every texture into `tex/` from `messages.json`
2. `build.py OUT.blend` builds the scene (run it with the skill's `bpyrun`, or over MCP)
3. `render.py OUT.blend frames --samples 10` renders 288 frames at 1080p, about 30 s each on 4 CPU cores
4. `voice.py` speaks the script with Kokoro (Apache-2.0); the lines used are in `vo/`
5. `sound.py out.wav` mixes voice and synthesised sound effects, no music
6. `node finish.cjs frames out` adds captions and the closing card, 365 frames in all

The people and messages are made up.
