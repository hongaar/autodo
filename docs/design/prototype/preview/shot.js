const { chromium } = require('playwright');
(async () => {
  const [file, out, w, h, steps] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: +w, height: +h } });
  p.on('console', m => console.log('console:', m.text().slice(0,300))); p.on('pageerror', e => console.log('pageerror:', String(e).slice(0,400)));
  await p.goto('http://localhost:8765/' + file); await p.waitForTimeout(2500);
  if (steps) { await eval('(async(p)=>{' + steps + '})')(p); await p.waitForTimeout(900); }
  await p.screenshot({ path: out }); await b.close();
})();
