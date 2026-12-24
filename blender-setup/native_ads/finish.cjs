// Captions and closing card for both films. node finish.cjs watershed|floor FRAMES_DIR OUT_DIR [first last]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [film, dir, out] = [process.argv[2], path.resolve(process.argv[3]), path.resolve(process.argv[4])], A = +process.argv[5] || 1, Z = +process.argv[6] || 380, LAST = 288;
const n4 = (i) => String(i).padStart(4, '0') + '.png', c01 = (x) => Math.min(1, Math.max(0, x)), eo = (x) => 1 - (1 - c01(x)) ** 4;
// each caption: [first, last, words, shade behind it 0-1, pixels lower]
const F = { watershed: { bg: '#ece6da', ink: '#1e2a2c', soft: '#3f5254', cap: [[50, 93, 'Most of us pour AI on top'], [94, 123, 'of the way we already work,'], [124, 160, 'and it just runs off.'], [167, 219, 'But reshape the ground it lands on,'], [220, 265, 'and it reaches everything you do.']] },
  floor: { bg: '#17120e', ink: '#f6ead9', soft: '#d9b98a', cap: [[8, 73, 'For years, one engine ran the whole floor.'], [76, 110, 'When electricity came,', 0, 46], [112, 154, 'they only swapped the engine.'], [156, 188, 'The real change came'], [189, 238, 'when they rebuilt the floor around it.'], [244, 285, 'AI is that same moment.', 1]] } }[film];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } }), page = path.join(out, `p${A}.html`);
  fs.writeFileSync(page, `<!doctype html><meta charset=utf8><style>*{margin:0;box-sizing:border-box}body{width:1920px;height:1080px;overflow:hidden;background:${F.bg};font-family:Inter;position:relative}img,#sh,#cap,#end{position:absolute}#sh{left:0;right:0;bottom:0;height:430px;opacity:0;background:linear-gradient(#17120e00,#17120e8c 45%,#17120ec4)}img{left:0;top:0;width:1920px;height:1080px}
  #cap{left:0;right:0;bottom:84px;text-align:center;color:#fffdf6;font-weight:640;font-size:58px;letter-spacing:-1.9px;line-height:1.1;text-shadow:0 2px 6px #000a,0 0 34px #0009}
  #end{inset:0;color:${F.ink}}.w{position:absolute;left:180px;overflow:hidden}.w div{white-space:nowrap}#n{top:372px;height:236px}#n div{font-weight:760;font-size:196px;letter-spacing:-11px;line-height:224px}#l{top:640px;height:100px;left:190px}#l div{font-weight:540;font-size:72px;letter-spacing:-2.6px;line-height:94px;color:${F.soft}}</style>
  <img id=f><div id=sh></div><div id=cap></div><div id=end><div class=w id=n><div>AI Is The Business</div></div><div class=w id=l><div>Learn to work AI native.</div></div></div>`);
  await p.goto('file://' + page); await p.evaluate(() => document.fonts.ready);
  for (let i = A; i <= Z; i++) {
    const c = F.cap.find(([a, z]) => i >= a && i <= z), j = i - LAST;
    const o = { src: i <= LAST ? 'file://' + path.join(dir, n4(i)) : null, cap: c && c[2], shade: c ? c[3] || 0 : 0, low: c ? c[4] || 0 : 0, q: c ? c01((i - c[0] + 1) / 5) * c01((c[1] + 1 - i) / 5) : 0, bg: c01((i - 278) / 11), name: eo((j + 2) / 13), line: eo((j - 42) / 14) };
    await p.evaluate(async (o) => { const $ = (x) => document.getElementById(x); if (o.src) { $('f').src = o.src; await $('f').decode(); } $('f').style.opacity = o.src ? 1 - o.bg : 0; $('cap').textContent = o.cap || ''; $('cap').style.opacity = o.q; $('cap').style.bottom = 84 - o.low + 'px'; $('sh').style.opacity = o.q * o.shade; $('n').firstElementChild.style.transform = `translateY(${(1 - o.name) * 236}px)`; $('l').firstElementChild.style.transform = `translateY(${(1 - o.line) * 100}px)`; }, o);
    await p.screenshot({ path: path.join(out, n4(i)) });
  }
  await b.close(); fs.unlinkSync(page);
})();
