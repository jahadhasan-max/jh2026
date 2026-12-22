// Renders every texture: message cards (front, back), phone lock screen, approval card, closed sign.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const M = JSON.parse(fs.readFileSync(path.join(__dirname, 'messages.json'))), T = path.join(__dirname, 'tex');
const HUE = { Text: '#35d07f', Mail: '#4aa3ff', Calendar: '#ff5a3c', Review: '#ffb52e', Voicemail: '#b58cff', Task: '#ff7ab2' };
const css = `*{margin:0;box-sizing:border-box}body{font-family:Inter;overflow:hidden}
.c{width:1040px;height:352px;padding:44px 52px;display:flex;flex-direction:column;justify-content:space-between}
.r{display:flex;align-items:center;gap:20px;font-size:38px;font-weight:600}.dot{width:44px;height:44px;border-radius:13px}
.t{margin-left:auto;font-weight:500;opacity:.55}.m{font-size:72px;font-weight:700;letter-spacing:-2.6px;line-height:1.05;white-space:nowrap}`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1040, height: 352 } });
  const shot = async (n, w, h, html, x = '') => { await p.setViewportSize({ width: w, height: h }); await p.setContent(`<style>${css}${x}</style>${html}`); await p.evaluate(() => document.fonts.ready);
    const over = await p.evaluate(() => [...document.querySelectorAll('.m')].some(e => e.scrollWidth > e.parentElement.clientWidth - 100)); if (over) console.log('TOO WIDE', n); await p.screenshot({ path: `${T}/${n}.png` }); };
  const ago = ['now', '1m', '2m', '4m', '6m', '9m', '12m', '18m'];
  for (const [i, [app, who, msg, done]] of M.entries()) {
    const light = i % 3 === 0;
    await shot(`f${i}`, 1040, 352, `<div class="c" style="background:${light ? '#f1f0ec' : '#14171c'};color:${light ? '#111317' : '#f4f4f2'}"><div class="r"><div class="dot" style="background:${HUE[app]}"></div>${who}<span class="t">${ago[i % 8]}</span></div><div class="m">${msg}</div></div>`);
    await shot(`b${i}`, 1040, 352, `<div class="c" style="background:#0f3a2c;color:#dffbea"><div class="r" style="color:#7df0b2"><svg width="46" height="46" viewBox="0 0 46 46"><circle cx="23" cy="23" r="23" fill="#7df0b2"/><path d="M13 24l7 7 13-15" fill="none" stroke="#0f3a2c" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>${who}</div><div class="m">${done}</div></div>`);
  }
  const n = (i) => `<div style="background:#ffffff26;border-radius:44px;padding:30px 36px;margin-top:22px;color:#fff"><div style="font-size:30px;font-weight:600;opacity:.75">${M[i][1]}</div><div style="font-size:40px;font-weight:600;margin-top:6px;letter-spacing:-.8px">${M[i][2]}</div></div>`;
  await shot('phone', 900, 1900, `<div style="width:900px;height:1900px;padding:170px 50px;background:linear-gradient(170deg,#0c1220,#1d2c48 55%,#0b1019);color:#fff;text-align:center"><div style="font-size:46px;font-weight:600;opacity:.85">Tuesday</div><div style="font-size:290px;font-weight:700;letter-spacing:-14px;line-height:1.05">11:47</div><div style="text-align:left;margin-top:150px">${[0, 1, 2, 3].map(n).join('')}</div><div style="margin-top:44px;font-size:42px;font-weight:600">+ 212 more</div></div>`);
  const ap = (on) => `<div style="width:1560px;height:900px;padding:88px 96px;background:#f7f5ed;color:#12352a;display:flex;flex-direction:column;justify-content:space-between"><div><div style="font-size:42px;font-weight:600;color:#4d6056">Good morning</div><div style="font-size:112px;font-weight:700;letter-spacing:-4.6px;line-height:1.04;margin-top:18px">16 drafts ready.<br>You decide what sends.</div></div><div style="display:flex;gap:28px;font-size:52px;font-weight:700"><div style="background:${on ? '#2ccf80' : '#12352a'};color:${on ? '#06281b' : '#fffef8'};padding:38px 76px;border-radius:28px">${on ? 'Approved' : 'Approve'}</div><div style="border:4px solid #12352a33;padding:34px 72px;border-radius:28px">Edit</div></div></div>`;
  await shot('ask', 1560, 900, ap(0)); await shot('yes', 1560, 900, ap(1));
  await shot('closed', 900, 480, `<div style="width:900px;height:480px;background:#efe9da;color:#8d2a17;display:flex;align-items:center;justify-content:center;font-size:190px;font-weight:800;letter-spacing:-6px">CLOSED</div>`);
  await shot("open", 900, 480, `<div style="width:900px;height:480px;background:#efe9da;color:#12603f;display:flex;align-items:center;justify-content:center;font-size:230px;font-weight:800;letter-spacing:-8px">OPEN</div>`);
  await b.close();
})();
