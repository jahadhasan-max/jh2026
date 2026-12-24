// dist-page/index.html (from `vite build --mode page`) -> dist-page/page.html, content only, for a private hosted copy.
import { readFileSync, writeFileSync } from 'node:fs';
const html = readFileSync('dist-page/index.html', 'utf8');
const css = [...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]).join('\n');
const at = html.indexOf('<script type="module"'), open = html.indexOf('>', at) + 1, js = html.slice(open, html.indexOf('</script>', open));
if (at < 0 || !css || js.length < 1e5) throw new Error('Unexpected build output.');
writeFileSync('dist-page/page.html', `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>AI native desk</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="A check, a booking page and an owner dashboard in one app. Visitors pick one part of their work or life and see it three ways: today, with AI bolted on, and rebuilt around AI, with steps and instructions to copy. The owner sees leads, upcoming bookings and opening hours. Deep green with mint cards.">
<style>${css}</style></head><body>
<div id="root"></div>
<script type="module">${js}</script>
</body></html>
`);
