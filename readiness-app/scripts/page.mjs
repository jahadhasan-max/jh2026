// dist-page/index.html (from `vite build --mode page`) -> dist-page/page.html, content only, for a private hosted copy.
import { readFileSync, writeFileSync } from 'node:fs';
const html = readFileSync('dist-page/index.html', 'utf8');
const css = [...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]).join('\n');
const at = html.indexOf('<script type="module"'), open = html.indexOf('>', at) + 1, js = html.slice(open, html.indexOf('</script>', open));
if (at < 0 || !css || js.length < 1e5) throw new Error('Unexpected build output.');
writeFileSync('dist-page/page.html', `<title>AI readiness desk</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="A readiness quiz, a booking page and an owner dashboard in one app. Visitors answer eight questions to see whether AI suits one job in their day, then book a call. The owner sees leads, upcoming bookings and opening hours. Deep green with mint cards; similar to a scheduling tool with a lead form.">
<style>${css}</style>
<div id="root"></div>
<script type="module">${js}</script>
`);
