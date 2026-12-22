// Captions and the closing card, drawn over the 3D frames. node finish.cjs FRAMES_DIR OUT_DIR [only,these,frames]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const dir = path.resolve(process.argv[2]), out = path.resolve(process.argv[3]), only = process.argv[4]?.split(',').map(Number), LAST = 288, END = 365;
const n4 = (i) => String(i).padStart(4, '0') + '.png', c01 = (x) => Math.min(1, Math.max(0, x)), eo = (x) => 1 - (1 - c01(x)) ** 4;
// [first, last, words, where]  each caption arrives like a message
const CAP = [[8, 34, '11:47 PM.', 'l'], [35, 60, 'You’re closed.', 'l'], [70, 118, 'Your inbox isn’t.', 'c'], [138, 193, 'We find the busywork AI can handle', 'c'], [198, 229, 'and set it up with you.', 'b'], [234, 272, 'You get the final say.', 'r']];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } }), page = path.join(out, 'p.html');
  fs.writeFileSync(page, `<!doctype html><meta charset=utf8><style>*{margin:0;box-sizing:border-box}body{width:1920px;height:1080px;overflow:hidden;background:#f7f5ed;font-family:Inter;position:relative}
  img,#cap,#end{position:absolute}img{left:0;top:0;width:1920px;height:1080px}
  #cap{padding:22px 38px 25px;border-radius:26px;background:#0b1512f2;color:#fffef8;font-weight:700;font-size:64px;letter-spacing:-2.6px;line-height:1.08;white-space:nowrap;box-shadow:0 18px 60px #0007}
  #end{inset:0;color:#12352a}#badge{position:absolute;left:192px;top:250px;width:168px;height:168px;border-radius:50%;background:#12352a;color:#fffef8;display:grid;place-items:center;font-weight:800;font-size:92px;letter-spacing:-5px}
  .w{position:absolute;left:192px;overflow:hidden}.w div{white-space:nowrap}#n{top:462px;height:236px;left:180px}#n div{font-weight:800;font-size:196px;letter-spacing:-11px;line-height:224px}#l{top:724px;height:92px}#l div{font-weight:560;font-size:66px;letter-spacing:-2.3px;line-height:86px;color:#3f5a4e}</style>
  <img id=f><div id=cap></div><div id=end><div id=badge>ai</div><div class=w id=n><div>AI Is The Business</div></div><div class=w id=l><div>AI consulting for small business and real life.</div></div></div>`);
  await p.goto('file://' + page); await p.evaluate(() => document.fonts.ready);
  for (let i = 1; i <= END; i++) {
    if (only && !only.includes(i)) continue;
    const cap = CAP.find(([a, z]) => i >= a && i <= z), j = i - LAST;
    const o = { src: i <= LAST ? 'file://' + path.join(dir, n4(i)) : null, cap: cap && { text: cap[2], at: cap[3], k: eo((i - cap[0] + 1) / 7), q: c01((cap[1] + 1 - i) / 4) }, bg: c01((i - 280) / 9), badge: eo((j + 2) / 9), name: eo((j - 2) / 12), line: eo((j - 34) / 12) };
    await p.evaluate(async (o) => {
      const $ = (x) => document.getElementById(x), s = (x, v) => Object.assign(x.style, v);
      if (o.src) { $('f').src = o.src; await $('f').decode(); } s($('f'), { opacity: o.src ? 1 - o.bg : 0 });
      s($('cap'), { display: o.cap ? 'block' : 'none' });
      if (o.cap) { $('cap').textContent = o.cap.text; $('cap').style.fontSize = o.cap.at === 'r' ? '54px' : '64px'; const w = $('cap').offsetWidth, x = { l: 1040, c: 960 - w / 2, b: 960 - w / 2, r: 1300 }[o.cap.at], y = { l: 610, c: 884, b: 942, r: 640 }[o.cap.at]; s($('cap'), { left: x + 'px', top: y + 'px', opacity: Math.min(o.cap.k * 1.6, 1) * o.cap.q, transform: `translateY(${(1 - o.cap.k) * 70}px) scale(${.92 + .08 * o.cap.k})` }); }
      s($('badge'), { transform: `scale(${o.badge})` }); s($('n').firstElementChild, { transform: `translateY(${(1 - o.name) * 236}px)` }); s($('l').firstElementChild, { transform: `translateY(${(1 - o.line) * 92}px)` });
    }, o);
    await p.screenshot({ path: path.join(out, n4(i)) });
  }
  await b.close(); fs.unlinkSync(page);
})();
