// Makes the PDF copy of the summary report with the pre-installed Chromium (Playwright).
// Usage: node docgen/render_report_pdf.js [html_path] [pdf_path] [--shots <dir>]
// --shots also writes page screenshots (desktop and phone width) for a visual check.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const args = process.argv.slice(2);
  const si = args.indexOf('--shots');
  const shots = si >= 0 ? args[si + 1] : null;
  const pos = args.filter((a, i) => si < 0 || (i !== si && i !== si + 1));
  const root = path.resolve(__dirname, '..');
  const htmlPath = path.resolve(pos[0] || path.join(root, 'report', 'ai_power_vs_chips_summary.html'));
  const pdfPath = path.resolve(pos[1] || htmlPath.replace(/\.html$/, '.pdf'));
  const browser = await chromium.launch();
  const errors = [];
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto('file://' + htmlPath);
  await page.pdf({ path: pdfPath, format: 'A4', printBackground: true, preferCSSPageSize: true });
  console.log('wrote ' + pdfPath);
  if (shots) {
    fs.mkdirSync(shots, { recursive: true });
    await page.screenshot({ path: path.join(shots, 'desktop_full.png'), fullPage: true });
    const h = await page.evaluate(() => document.documentElement.scrollHeight);
    console.log('desktop height ' + h);
    const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
    await phone.goto('file://' + htmlPath);
    await phone.screenshot({ path: path.join(shots, 'phone_top.png') });
    const ov = await phone.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    console.log('phone horizontal overflow px ' + ov);
  }
  console.log('console errors: ' + errors.length + (errors.length ? ' ' + JSON.stringify(errors) : ''));
  await browser.close();
})();
