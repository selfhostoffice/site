import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { readFileSync } from 'node:fs';
// Per-page <lastmod> comes from src/data/lastmod.json, written by scripts/lastmod.py from git history
// (Cloudflare Pages build clones shallow, so dates are computed before commit, not at build time).
const noindexTools = new Set(JSON.parse(readFileSync(new URL('./src/data/noindex-tools.json', import.meta.url), 'utf8')).map((s) => '/tool/' + s + '/'));
const noindexPages = new Set(JSON.parse(readFileSync(new URL('./src/data/noindex-pages.json', import.meta.url), 'utf8')));
const lastmod = JSON.parse(readFileSync(new URL('./src/data/lastmod.json', import.meta.url), 'utf8'));
export default defineConfig({
  site: 'https://selfhostoffice.com',
  integrations: [sitemap({
    // thin /tool/, /alternatives/ and /category/ pages carry noindex, follow, so keep them out of the sitemap
    filter: (page) => { const p = new URL(page).pathname; return p !== '/featured/' && !noindexTools.has(p) && !noindexPages.has(p); },
    serialize(item) {
      const d = lastmod[new URL(item.url).pathname];
      if (d) item.lastmod = d;
      return item;
    },
  })],
});
