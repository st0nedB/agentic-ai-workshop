// Measure Marp-rendered slide content in Chromium at native slide size.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');

(async () => {
  const files = process.argv.slice(2);
  if (!files.length) throw new Error('No rendered slide HTML supplied');
  const browser = await chromium.launch({ headless: true });
  let failures = 0;
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    for (const file of files) {
      await page.goto(pathToFileURL(path.resolve(file)).href, { waitUntil: 'load' });
      await page.emulateMedia({ media: 'print' });
      await page.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); });
      const slides = await page.evaluate(() => [...document.querySelectorAll('section')].filter(s => s.closest('svg[data-marpit-svg]') || s.classList.contains('marpit-slide') || s.parentElement?.classList.contains('marpit')).map((s, i) => {
        const rect = s.getBoundingClientRect();
        const scale = rect.height / s.offsetHeight || 1;
        const style = getComputedStyle(s);
        const header = s.querySelector(':scope > header');
        const footer = s.querySelector(':scope > footer');
        const top = Math.max(rect.top + (parseFloat(style.borderTopWidth) + parseFloat(style.paddingTop)) * scale, header && header.getBoundingClientRect().height ? header.getBoundingClientRect().bottom + 4 * scale : -Infinity);
        const bottom = Math.min(rect.bottom - parseFloat(style.paddingBottom) * scale, footer && footer.getBoundingClientRect().height ? footer.getBoundingClientRect().top - 4 * scale : Infinity);
        let min = Infinity, max = -Infinity;
        for (const child of s.children) {
          if (child.matches('header,footer,style,script') || getComputedStyle(child).position === 'absolute') continue;
          const r = child.getBoundingClientRect();
          if (r.height > 0) { min = Math.min(min, r.top); max = Math.max(max, r.bottom); }
        }
        return { slide: i + 1, title: s.querySelector('h1')?.textContent || '', above: Math.max(0,(top-min)/scale), below: Math.max(0,(max-bottom)/scale) };
      }));
      if (!slides.length) throw new Error('No rendered Marp slides found in ' + file);
      for (const s of slides) {
        if (s.above > 3 || s.below > 3) {
          failures++;
          console.error(file + ': slide ' + s.slide + ' (' + s.title + ') — vertical overflow: ' + s.above.toFixed(1) + 'px above, ' + s.below.toFixed(1) + 'px below content area');
        }
      }
      console.log(file + ': checked ' + slides.length + ' slides');
    }
  } finally { await browser.close(); }
  if (failures) { console.error(failures + ' slides exceed the vertical content area'); process.exitCode = 1; }
})().catch(e => { console.error(e); process.exitCode = 1; });
