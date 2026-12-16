"""Turn job.py output into a Markdown change report (for a GitHub issue) and a CSV.
Usage: python3 make_report.py OUT_DIR [LAST_PUBLISHED_STATS.json]"""
import sys, os, re, json, csv, datetime
OUT = sys.argv[1]; LAST = sys.argv[2] if len(sys.argv) > 2 else None
R = json.load(open(f'{OUT}/report.json')); ST = json.load(open(f'{OUT}/stats.json'))
OLD = json.load(open(LAST)) if LAST and os.path.exists(LAST) else None
TRIVIAL = re.compile(r'Data updated|bailingoutbenji\.com, (updated )?[A-Z][a-z]+ \d')
month = datetime.date.today().strftime('%B %Y')

def real(r):
    return [x for x in r['removed'] if not TRIVIAL.search(x)], [x for x in r['added'] if not TRIVIAL.search(x)]

KEYS = [('lic', 'licensed breeders'), ('stateonly', 'state-only licensed'), ('unlic', 'unlicensed online sellers'),
        ('need_usda', 'appear to need a USDA license'), ('need_state', 'appear to need a state license')]
swings = []
if OLD:
    for S, s in ST.items():
        o = OLD.get(S)
        if not o: continue
        for k, label in KEYS:
            a, b = o.get(k, 0), s.get(k, 0)
            if abs(b - a) >= 50 or (a and abs(b - a) / a > 0.10 and abs(b - a) >= 5):
                swings.append(f'| {S} | {label} | {a:,} | {b:,} |')
        a, b = o['stores'][0], s['stores'][0]
        if abs(b - a) >= 5: swings.append(f'| {S} | open pet stores | {a:,} | {b:,} |')

changed = [r for r in R if any(real(r))]
warn = [(r['state'], w) for r in R for w in r.get('warnings', [])]
md = [f'## State pages change report, {month}', '',
      f'**{len(changed)} of {len(R)} pages have real changes** (the rest only get the new month in the date stamp). Nothing has been published.', '']
if warn:
    md += ['### Intro wording to fix', 'Edit **Page: Intro Override** in Airtable State Requirements, then re-run this report.', ''] + [f'- **{s}:** {w}' for s, w in warn] + ['']
if swings:
    md += ['### Big changes since the last publish', 'Worth a quick check in Airtable before publishing.', '', '| State | Number | Last published | Now |', '|---|---|---|---|'] + swings + ['']
elif OLD is None:
    md += ['_No earlier publish on record yet, so there is nothing to compare swings against. This starts after the first publish._', '']
md += ['### To publish', 'Actions tab, **State pages: publish**, Run workflow, type `publish`. It rebuilds from Airtable at that moment, so fixes you make after this report are included. When it finishes, wait about 10 minutes for GitHub Pages, then clear the WP Rocket cache.', '',
       '### Changes by state', '']
for r in changed:
    rem, add = real(r)
    md += [f'<details><summary><b>{r["state"]}</b> ({len(add)} sentences change)</summary>', '', '**Now on the page**', ''] + [f'- {x}' for x in rem[:25]] + \
          ['', '**After publishing**', ''] + [f'- {x}' for x in add[:25]] + ['', '</details>', '']
body = '\n'.join(md)
if len(body) > 60000: body = body[:60000] + '\n\n_Report cut short to fit GitHub. The full version is in the CSV attached to the workflow run._'
open(f'{OUT}/report.md', 'w').write(body)

with open(f'{OUT}/State_Pages_Change_Report.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['State', 'Warnings', 'Intro', 'Search title', 'Search description', 'Now on the page', 'After publishing'])
    for r in R:
        rem, add = real(r)
        w.writerow([r['state'], ' | '.join(r.get('warnings', [])), r['lede'], r['seo_title'], r['seo_desc'], ' | '.join(rem), ' | '.join(add)])
print(f'{len(changed)} changed, {len(warn)} warnings, {len(swings)} swings')
