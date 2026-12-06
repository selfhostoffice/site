#!/usr/bin/env python3
"""Build src/data/lastmod.json: real last-modified date (YYYY-MM-DD) for every URL in the sitemap.
Run from the repo root AFTER `npx astro build` (reads dist/sitemap-0.xml) and BEFORE committing,
then build again. Uncommitted changes count as today. Cloudflare Pages build does not need git.
Rules (no invented dates):
  static pages (compare, pricing, claim ...): last commit that touched the page file
  /alternatives/<p>/, /category/<c>/, /tool/<slug>/: newest of
      - git blame date of the matching rows in scripts/repos.tsv (when a listing was added or recategorised)
      - newest commit whose subject names that URL path (the nightly upgrade commits do)
  scripts/lastmod-bumps.tsv: path-prefix <TAB> YYYY-MM-DD <TAB> reason, for sitewide template changes
    that really changed the page (e.g. a new Related-guides block). Do not use for cosmetic edits.
"""
import json, re, subprocess, sys, csv, datetime, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sh = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout
today = datetime.date.today().isoformat()
dirty = set(l[3:].split(' -> ')[-1] for l in sh('git', 'status', '--porcelain').splitlines())
def file_date(path):
    if path in dirty: return today
    d = sh('git', 'log', '-1', '--format=%cs', '--', path).strip()
    return d or today
# repos.tsv per-line blame dates
blame = []
cur = None
for l in sh('git', 'blame', '--line-porcelain', 'scripts/repos.tsv').splitlines():
    if l.startswith('committer-time '):
        blame.append(datetime.datetime.fromtimestamp(int(l.split()[1])).date().isoformat())
rows = [r for r in csv.reader(open('scripts/repos.tsv'), delimiter='\t')]
assert len(rows) == len(blame), (len(rows), len(blame))
dirty_tsv = 'scripts/repos.tsv' in dirty
rowdate = lambda i: today if dirty_tsv and blame[i] == today else blame[i]
_ls = json.load(open('src/data/listings.json'))
listings = {x['slug']: x for x in _ls}
slug_row = {r[0].lower().replace('/', '--'): i for i, r in enumerate(rows)}
# renamed upstream repos: seed writes listings in repos.tsv order, so fall back to position
assert len(_ls) == len(rows), 'listings.json and repos.tsv differ in length'
for i, x in enumerate(_ls): slug_row.setdefault(x['slug'], i)
slugify = lambda s: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', s.lower()))
# commit subjects naming a path
mention = {}
for l in sh('git', 'log', '--format=%cs\t%s').splitlines():
    d, _, s = l.partition('\t')
    for p in set(re.findall(r'/(?:alternatives|category|compare|pricing|tool)/[a-z0-9-]+(?:--[a-z0-9._-]+)?/', s)):
        mention.setdefault(p, d)  # log is newest first
bumps = []
if os.path.exists('scripts/lastmod-bumps.tsv'):
    for r in csv.reader(open('scripts/lastmod-bumps.tsv'), delimiter='\t'):
        if r and not r[0].startswith('#'): bumps.append((r[0], r[1]))
urls = re.findall(r'<loc>https://selfhostoffice.com(/[^<]*)</loc>', open('dist/sitemap-0.xml').read())
out = {}
for u in urls:
    cands = []
    parts = [p for p in u.split('/') if p]
    if not parts:
        cands.append(file_date('src/pages/index.astro')); cands += [rowdate(i) for i in range(len(rows))]  # homepage lists every tool
    elif parts[0] in ('compare', 'pricing') and len(parts) == 2:
        cands.append(file_date(f'src/pages/{parts[0]}/{parts[1]}.astro'))
    elif len(parts) == 1:
        cands.append(file_date(f'src/pages/{parts[0]}.astro'))
    elif parts[0] == 'tool':
        i = slug_row.get(parts[1])
        if i is not None: cands.append(rowdate(i))
    elif parts[0] in ('alternatives', 'category'):
        key = 'replaces' if parts[0] == 'alternatives' else 'category'
        for s, l in listings.items():
            v = l[key]
            if (slugify(v) if key == 'replaces' else v) == parts[1] and s in slug_row:
                cands.append(rowdate(slug_row[s]))
    if u in mention: cands.append(mention[u])
    for pre, d in bumps:
        if (u == pre) if pre == '/' else u.startswith(pre): cands.append(d)
    if cands: out[u] = max(cands)
    else: print('NO DATE', u, file=sys.stderr)
json.dump(dict(sorted(out.items())), open('src/data/lastmod.json', 'w'), indent=1)
from collections import Counter
print(len(out), 'of', len(urls), 'urls dated'); print(sorted(Counter(out.values()).items()))
