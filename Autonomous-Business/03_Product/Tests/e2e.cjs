// Browser journey test: node e2e.cjs <site dir> [axe.min.js] [screenshot dir]
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const [dir, axe, shots] = process.argv.slice(2), T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css' };
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(dir, path.normalize(q.url.split('?')[0] === '/' ? '/index.html' : q.url)); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] ?? 'application/octet-stream' }); r.end(b); }); }).listen(0);
  const base = `http://localhost:${srv.address().port}/`, b = await chromium.launch(), errs = [];
  const open = async (o) => { const p = await (await b.newContext(o)).newPage(); p.on('pageerror', (e) => errs.push(String(e))); return p; };
  try {
    const p = await open({ viewport: { width: 1280, height: 860 } }), t0 = Date.now(); await p.goto(base); const load = Date.now() - t0;
    assert.equal(await p.textContent('#vt'), 'It pencils only as marketed'); assert.match(await p.textContent('#ch'), /1\.48x.*1\.1\dx|1\.48x.*1\.2\dx/);
    if (shots) await p.screenshot({ path: `${shots}/desk.png`, fullPage: true });
    const mp = (await p.textContent('#mp')).trim(); await p.fill('#price', '1,400,000'); assert.equal(await p.textContent('#vt'), 'This deal pencils');
    await p.reload(); assert.equal(await p.inputValue('#price'), '1,400,000', 'inputs remembered'); await p.click('#reset'); assert.equal((await p.textContent('#mp')).trim(), mp);
    await p.check('#earn'); assert.equal(await p.textContent('#vt'), 'The terms need to change first'); await p.uncheck('#earn');
    await p.fill('#price', 'abc'); assert.ok((await p.textContent('#msg')).length > 5); assert.ok(await p.isHidden('#res h2')); await p.click('#reset');
    const pages = fs.readdirSync(dir).filter((f) => f.endsWith('.html'));
    for (const theme of ['light', 'dark']) { const m = await open({ viewport: { width: 375, height: 800 }, colorScheme: theme });
      for (const f of pages) { await m.goto(base + f); const w = await m.evaluate(() => document.documentElement.scrollWidth); assert.ok(w <= 375, `${f} is ${w}px wide on a phone`);
        if (axe) { await m.addScriptTag({ path: axe }); const v = await m.evaluate(async () => (await axe.run({ runOnly: ['wcag2a', 'wcag2aa'] })).violations.map((x) => `${x.id}: ${x.nodes[0].html.slice(0, 110)}`)); if (v.length) errs.push(`${theme} ${f}: ${v.join(' | ')}`); }
        if (theme === 'light') for (const h of await m.$$eval('a[href]', (a) => a.map((x) => x.getAttribute('href')))) if (!/^(http|mailto|#)/.test(h)) assert.ok(fs.existsSync(path.join(dir, h.split('#')[0])), `${f}: broken link ${h}`);
        if (shots && f === 'index.html') await m.screenshot({ path: `${shots}/${theme}.png`, clip: { x: 0, y: 0, width: 375, height: 1700 }, fullPage: true }); } }
    console.log(errs.length ? 'FAIL\n' + errs.join('\n') : `PASS ${pages.length} pages, first load ${load} ms`); process.exitCode = errs.length ? 1 : 0;
  } finally { await b.close(); srv.close(); }
})().catch((e) => { console.error('FAIL', e.message); process.exit(1); });
