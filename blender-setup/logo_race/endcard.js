// Cartoon iris-out from the film into the brand badge, then the wordmark.
// node endcard.js FRAMES_DIR LAST_FRAME OUT_DIR   -> OUT_DIR/NNNN.png at 1920x1080
// Replaces the last OVERLAP film frames and adds TAIL more.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [dir, lastArg, outArg] = process.argv.slice(2), out = path.resolve(outArg), last = +lastArg, OVERLAP = 10, TAIL = 36;
const name = i => String(i).padStart(4, '0') + '.png';
const ease = x => (x = Math.min(1, Math.max(0, x)), x * x * (3 - 2 * x)), out3 = x => 1 - (1 - Math.min(1, Math.max(0, x))) ** 3;
const back = x => (x = Math.min(1, Math.max(0, x)), 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2);
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const html = path.join(out, 'card.html');
  fs.writeFileSync(html, `<!doctype html><meta charset="utf8"><style>
  @font-face{font-family:Gelasio;src:url(${'file://' + path.join(__dirname, 'fonts/gelasio-latin-400-normal.woff2')})}
  *{margin:0}body{width:1920px;height:1080px;background:#f7f5ed;overflow:hidden;position:relative;font-family:Inter,Arial,sans-serif;color:#193d32}
  div,img,p{position:absolute}#iris{border-radius:50%;overflow:hidden;background:#193d32}#film{width:1920px;height:1080px}
  #ai{color:#fffef8;font-weight:800;font-size:118px;letter-spacing:-5px;width:100%;text-align:center;line-height:1}
  #clip{overflow:hidden;height:200px;top:400px}#name{font-weight:800;font-size:126px;letter-spacing:-4.5px;white-space:nowrap;line-height:200px;left:0}
  #tag{font-family:Gelasio,Georgia,serif;font-size:50px;width:1920px;text-align:center;top:690px;color:#4d6056}</style>
  <div id="clip"><p id="name">AI Is The Business</p></div><div id="iris"><img id="film"><p id="ai">ai</p></div><p id="tag">Thoughtful technology. Human accountability.</p>`);
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + html);
  const w = await p.evaluate(() => document.fonts.ready.then(() => document.getElementById('name').offsetWidth));
  const R = 100, gap = 46, x0 = (1920 - (2 * R + gap + w)) / 2;          // final badge + wordmark, centred
  for (let j = 1; j <= OVERLAP + TAIL; j++) {
    const r = j <= 13 ? 1120 + (R * 1.12 - 1120) * ease(j / 13) : R * (1.12 - .12 * back((j - 13) / 5));
    const slide = ease((j - 16) / 9), cx = 960 + (x0 + R - 960) * slide, cy = 540 - 40 * slide;
    const src = 'file://' + path.resolve(dir, name(Math.min(last, last - OVERLAP + j)));
    await p.evaluate(async o => {
      const $ = i => document.getElementById(i), s = (e, k) => Object.assign($(e).style, k);
      if ($('film').src !== o.src) { $('film').src = o.src; await $('film').decode(); }
      s('iris', { left: o.cx - o.r + 'px', top: o.cy - o.r + 'px', width: 2 * o.r + 'px', height: 2 * o.r + 'px' });
      s('film', { left: o.r - 960 + 'px', top: o.r - 540 + 'px', opacity: o.film });
      s('ai', { top: o.r - 66 + 'px', opacity: o.ai, transform: `scale(${.6 + .4 * o.ai})` });
      const left = Math.max(o.tx, o.cx);                              // the name comes out from behind the badge
      s('clip', { left: left + 'px', width: Math.max(0, o.tx + o.tw - left) + 'px' });
      s('name', { left: o.tx - left + 'px' });
      s('tag', { opacity: o.tag, transform: `translateY(${18 * (1 - o.tag)}px)` });
    }, { src, cx, cy, r, film: 1 - ease((j - 8) / 5), ai: ease((j - 11) / 4), tx: x0 + 2 * R + gap, tw: (w + 20) * out3((j - 18) / 9), tag: ease((j - 25) / 8) });
    await p.screenshot({ path: path.join(out, name(last - OVERLAP + j)) });
  }
  await b.close(); fs.unlinkSync(html);
})();
