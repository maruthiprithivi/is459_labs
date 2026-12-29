// Draws the Mermaid diagrams of the weekly labs and the learning path as SVG files for the website:
// site/diagrams/<name>.svg. The website then needs no Mermaid at all.
//
// The diagrams themselves live in tools/lab_docs.py. After you change one there, run
//   python3 tools/lab_docs.py
//   npm install --no-save mermaid@11.17.2 playwright && npx playwright install chromium
//   node tools/site_diagrams.mjs
// tools/build_site.py stops with this instruction when an SVG is older than its diagram.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..'), out = path.join(root, 'site/diagrams');
const require = createRequire(path.join(process.cwd(), 'x.js'));
const { chromium } = require('playwright');
const mermaid = path.join(path.dirname(require.resolve('mermaid/package.json')), 'dist/mermaid.min.js');

// Stand-in colours: Mermaid needs real ones to calculate with. Each becomes a design token afterwards.
const TOKENS = { '#010101': 'var(--ink)', '#020202': 'var(--pale)', '#030303': 'var(--blue)', '#040404': 'var(--tint)',
  '#050505': 'var(--rule)', '#060606': 'var(--edge)', '#070707': 'var(--paper)', '#080808': 'var(--soft)' };
const theme = { fontFamily: '"DM Sans",Arial,sans-serif', fontSize: '16px', primaryColor: '#020202', primaryTextColor: '#010101',
  primaryBorderColor: '#030303', lineColor: '#060606', textColor: '#010101', mainBkg: '#020202', nodeBorder: '#030303',
  clusterBkg: '#040404', clusterBorder: '#050505', titleColor: '#080808', edgeLabelBackground: '#070707', nodeTextColor: '#010101' };

const jobs = [];
for (const d of readdirSync(path.join(root, 'labs')).filter(d => /^lesson\d+$/.test(d)).sort())
  jobs.push([`week${+d.slice(6)}`, path.join(root, 'labs', d, 'README.md')]);
jobs.push(['learning-path', path.join(root, 'docs/LEARNING-PATH.md')]);

const withhold = JSON.parse(readFileSync(path.join(root, 'site/withhold.json'), 'utf8'));
mkdirSync(out, { recursive: true });
const font = readFileSync(path.join(root, 'site/design/fonts/dm-sans-latin-wght-normal.woff2')).toString('base64');
const browser = await chromium.launch(), page = await browser.newPage();
await page.setContent(`<style>@font-face{font-family:"DM Sans";font-weight:100 1000;src:url(data:font/woff2;base64,${font})}</style><p style="font-family:'DM Sans'">x</p><p style="font:700 16px 'DM Sans'">x</p>`);
await page.evaluate(() => document.fonts.ready);
await page.addScriptTag({ path: mermaid });
for (const [name, file] of jobs) {
  let src = readFileSync(file, 'utf8').match(/```mermaid\n([\s\S]*?)\n```/)?.[1];
  if (!src) throw new Error(`No Mermaid diagram in ${file}`);
  const hash = createHash('sha256').update(src).digest('hex').slice(0, 12);
  for (const [pattern, text] of withhold[name.replace('week', '')] ?? []) src = src.replace(new RegExp(pattern, 'g'), text);
  let svg = await page.evaluate(async ([id, code, themeVariables]) => {
    mermaid.initialize({ startOnLoad: false, theme: 'base', themeVariables, htmlLabels: false,
      flowchart: { htmlLabels: false, useMaxWidth: false, nodeSpacing: 30, rankSpacing: 40, padding: 12, curve: 'basis' } });
    return (await mermaid.render(id, code)).svg;
  }, [`d-${name}`, src, theme]);
  for (const [hex, token] of Object.entries(TOKENS)) svg = svg.replaceAll(hex, token);
  writeFileSync(path.join(out, `${name}.svg`), svg.replace('<svg ', `<svg data-source="${hash}" `) + '\n');
  console.log('drew', name);
}
await browser.close();
