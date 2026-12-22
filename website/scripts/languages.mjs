// The site in three languages. English is at the root, the others in a folder with their code.
import { readFileSync } from 'node:fs';
import GithubSlugger from 'github-slugger';

export const locales = {
  root: { label: 'English', lang: 'en' },
  ar: { label: 'العربية', lang: 'ar', dir: 'rtl' },
  fr: { label: 'Français', lang: 'fr' },
};
const translated = /^(.*\/content\/docs\/)(ar|fr)\/(.+)$/;

function place(file) {
  const found = String(file.path ?? '').replaceAll('\\', '/').match(translated);
  return found && { language: found[2], original: found[1] + found[3] };
}

function visit(node, change) {
  change(node);
  node.children?.forEach((child) => visit(child, change));
}

// Every page links to /guides/save-fixes/. This adds the site's base path and the language of the page that is being read.
export function links({ base }) {
  return (tree, file) => {
    const start = base + (place(file) ? `/${place(file).language}` : '');
    visit(tree, ({ properties }) => {
      const href = properties?.href;
      if (typeof href === 'string' && href.startsWith('/') && !href.startsWith('//') && !href.startsWith(base + '/')) properties.href = start + href;
    });
  };
}

// The address of a heading is the same in every language, so a link to one works in all of them.
export function headings() {
  return (tree, file) => {
    const page = place(file);
    if (!page) return;
    const slugger = new GithubSlugger();
    const text = readFileSync(page.original, 'utf8').replace(/^(`{3,}).*?^\s*\1/gms, '');
    const ids = [...text.matchAll(/^#{1,6} (.+?)\s*$/gm)].map(([, title]) => slugger.slug(title.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[`*]/g, '')));
    let index = 0;
    visit(tree, (node) => {
      if (/^h[1-6]$/.test(node.tagName)) node.properties.id = ids[index++];
    });
    if (index !== ids.length) throw new Error(`${file.path} has ${index} headings, and the English page has ${ids.length}.`);
  };
}
