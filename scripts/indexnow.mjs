// Tells IndexNow search engines (Bing, Yandex and others) which pages changed in a git range, so they
// recrawl them now instead of on their own schedule. Run after the deploy is live.
//
// Usage: node scripts/indexnow.mjs <baseSha> <headSha> [--dry-run]
//
// What gets submitted:
//   - each added, changed or deleted article (src/content/blog/*.md), by its frontmatter slug
//   - when an article is added or deleted: the home page, /blog/ and that article's series page
//   - top-level pages whose source changed (about, glossary, search, the home page)
// The unlisted /practice/ section is never submitted.
import { execFileSync } from 'node:child_process';

const SITE = 'https://vidyal.ai';
// IndexNow keys are public by design: the same value is served at /<key>.txt to prove ownership.
const KEY = '126ae385d8436ea87156b67ddfdaa690';
const ENDPOINT = 'https://api.indexnow.org/indexnow';

const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const [base, head] = args.filter((a) => !a.startsWith('--'));

const git = (...a) => execFileSync('git', a, { encoding: 'utf8' });

if (!base || !head || /^0+$/.test(base)) {
  console.log('IndexNow: no previous commit to compare against; nothing to submit.');
  process.exit(0);
}
try {
  git('cat-file', '-e', `${base}^{commit}`);
} catch {
  console.log(`IndexNow: base commit ${base} is not in this history (force push?); nothing to submit.`);
  process.exit(0);
}

const frontmatter = (rev, path) => {
  const text = git('show', `${rev}:${path}`);
  const get = (key) => text.match(new RegExp(`^${key}:\\s*"?([^"\\n]+?)"?\\s*$`, 'm'))?.[1];
  return { slug: get('slug'), series: get('series') ?? 'llm-system-design' };
};

const PAGES = {
  'src/pages/index.astro': '/',
  'src/pages/about.astro': '/about/',
  'src/pages/glossary.astro': '/glossary/',
  'src/pages/search.astro': '/search/',
};

const live = new Set(); // should return 200
const gone = new Set(); // deleted articles: submitted so engines drop them
let listingChanged = false;

for (const line of git('diff', '--name-status', '-M', base, head).trim().split('\n').filter(Boolean)) {
  const [status, ...paths] = line.split('\t');
  const path = paths.at(-1);
  if (PAGES[path] && status !== 'D') live.add(PAGES[path]);
  if (!/^src\/content\/blog\/[^/]+\.md$/.test(path) && !/^src\/content\/blog\/[^/]+\.md$/.test(paths[0])) continue;

  if (status === 'D') {
    const { slug, series } = frontmatter(base, path);
    if (slug) gone.add(`/blog/${slug}/`), live.add(`/series/${series}/`);
    listingChanged = true;
    continue;
  }
  if (!path.startsWith('src/content/blog/')) continue; // renamed out of the collection
  const now = frontmatter(head, path);
  if (!now.slug) continue;
  live.add(`/blog/${now.slug}/`);
  if (status === 'A') listingChanged = true, live.add(`/series/${now.series}/`);
  // A changed slug moves the page: the old URL is gone.
  if (status !== 'A') {
    const before = frontmatter(base, paths[0]);
    if (before.slug && before.slug !== now.slug) gone.add(`/blog/${before.slug}/`), listingChanged = true;
  }
}
if (listingChanged) live.add('/').add('/blog/');
for (const p of live) gone.delete(p);

// Only submit pages that are really live (or really gone), so a draft or a slow deploy is not reported.
const status = async (path) => {
  for (let attempt = 0; attempt < 5; attempt++) {
    const res = await fetch(SITE + path, { method: 'HEAD', redirect: 'manual' }).catch(() => null);
    if (res && (res.status === 200 || res.status === 404)) return res.status;
    await new Promise((r) => setTimeout(r, 3000));
  }
  return 0;
};

const urls = [];
for (const p of live) {
  const s = await status(p);
  if (s === 200) urls.push(SITE + p);
  else console.log(`IndexNow: skipping ${p} (HTTP ${s || 'error'})`);
}
for (const p of gone) {
  const s = await status(p);
  if (s === 404) urls.push(SITE + p);
  else console.log(`IndexNow: skipping removed ${p} (still HTTP ${s || 'error'})`);
}

if (!urls.length) {
  console.log('IndexNow: no site pages changed; nothing to submit.');
  process.exit(0);
}
console.log(`IndexNow: ${urls.length} URL(s)\n  ${urls.join('\n  ')}`);
if (dryRun) {
  console.log('IndexNow: dry run, not submitted.');
  process.exit(0);
}

const res = await fetch(ENDPOINT, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: new URL(SITE).host, key: KEY, keyLocation: `${SITE}/${KEY}.txt`, urlList: urls }),
});
console.log(`IndexNow: HTTP ${res.status} ${await res.text()}`.trim());
// 200 = accepted, 202 = accepted while the key is still being checked.
if (res.status !== 200 && res.status !== 202) process.exit(1);
