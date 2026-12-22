// Every internal link, heading anchor and picture in the built site must exist.
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

const root = 'dist';
const base = '/islam-space-orchestrator';
const pages = readdirSync(root, { recursive: true }).map((f) => String(f).replaceAll('\\', '/')).filter((f) => f.endsWith('.html'));
const html = new Map(pages.map((page) => [page, readFileSync(join(root, page), 'utf8')]));
const ids = new Map([...html].map(([page, text]) => [page, new Set([...text.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]))]));
const problems = new Set();

for (const [page, text] of html) {
  for (const [, , raw] of text.matchAll(/\s(href|src)="([^"]*)"/g)) {
    const link = raw.replaceAll('&amp;', '&');
    if (/^(https?:|mailto:|data:|\/\/)/.test(link) || link === '') continue;
    const [path, anchor] = link.split('#');
    let target = page;
    if (path) {
      if (!path.startsWith(base + '/')) { problems.add(`${page}: ${link} does not start with ${base}/`); continue; }
      target = decodeURI(path.slice(base.length + 1).split('?')[0]);
      if (target === '' || target.endsWith('/')) target += 'index.html';
      if (!existsSync(join(root, target))) { problems.add(`${page}: ${link} does not exist`); continue; }
    }
    if (anchor && target.endsWith('.html') && !ids.get(target)?.has(decodeURIComponent(anchor))) problems.add(`${page}: no heading for ${link}`);
  }
}
if (problems.size) {
  console.error([...problems].join('\n'));
  process.exit(1);
}
console.log(`${pages.length} pages: every internal link, heading and picture exists.`);
