"""BOB state hub pages: monthly rebuild.
  python3 job.py RAW_DIR OUT_DIR                  build pages + change report, publish nothing
  python3 job.py RAW_DIR OUT_DIR --site SITE_DIR  also write the finished pages to SITE_DIR (GitHub Pages),
                                                  where the WordPress [bob_state_page] shortcode reads them"""
import sys, os, re, json, subprocess, html, urllib.request, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
RAW, OUT = sys.argv[1], sys.argv[2]
SITE_DIR = sys.argv[sys.argv.index('--site') + 1] if '--site' in sys.argv else None
os.makedirs(OUT, exist_ok=True)
SITE = 'https://bailingoutbenji.com'
CHART_MIN_INSPECTIONS = 200

stats_path = f'{OUT}/stats.json'
subprocess.run(['python3', f'{HERE}/compute_stats.py', RAW, stats_path], check=True, stdout=subprocess.DEVNULL)
ST = json.load(open(stats_path))

sel = lambda v: (v or {}).get('name') if isinstance(v, dict) else v
REQ = {}
for r in json.load(open(f'{RAW}/statereq.json'))['records']:
    v = r['cellValuesByFieldId']; s = (v.get('fldZM1iqEsJQ6vOs5') or '').strip()
    if s in ST: REQ[s] = v

FREQ = {'Annual': 'once a year', '2 years': 'every two years', '18 Months': 'every 18 months', 'Twice Annually': 'twice a year',
        'Complaint Based': 'only when someone files a complaint', 'May Be Subject To Inspection': 'only as needed',
        'Risk Based- every 1 to 3 years': 'every one to three years'}

def rounded(n):
    if n < 500: return f'{n:,}'
    up = -(-n // 100) * 100
    if up - n <= 20 and up != n: return f'nearly {up:,}'
    return f'more than {n // 100 * 100:,}' if n % 100 else f'{n:,}'

def clauses(parts):
    parts = [p for p in parts if p]
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + (',' if len(parts) > 2 else '') + ' and ' + parts[-1]

def lede(d):
    S = d['name']
    if d['licensing']:
        p = [f"licenses commercial dog breeders through the {d['reg']}"]
        p.append(f"inspects them {d['freq']}" if not d['freq'].startswith('only') else f"inspects them {d['freq']}")
    else:
        p = ["doesn't license dog breeders statewide" + (" but leaves licensing to local governments" if d['local'] else '')]
    if d['retailban']: p.append('bans pet stores from selling puppies from breeders or brokers')
    if d['brokerban']: p.append('bans brokers from selling puppies into the state')
    p.append('has a puppy lemon law' if d['lemon'] else 'has no puppy lemon law')
    s1 = f"{S} {clauses(p)}."
    s2 = (f"BOB found {rounded(d['online'])} {S} breeders advertising puppies online, none with a license on record."
          if d['unlic'] == d['online'] else
          f"BOB found {rounded(d['unlic'])} {S} breeders advertising puppies online with no license on record.")
    return s1 + ' ' + s2

def faqs(txt):
    out, q = [], None
    for line in (txt or '').splitlines():
        line = line.strip()
        if line.startswith('Q:'): q = line[2:].strip()
        elif line.startswith('A:') and q: out.append([q, line[2:].strip()]); q = None
    return out

def seo(d):
    S = d['name']; an = 'an' if S[0] in 'AEIOU' else 'a'
    t = f"Dog Breeders in {S}: Check a Breeder Before You Buy"
    desc = (f"Is {an} {S} dog breeder licensed? See the state's rules, inspection records and how many "
            f"sell online unlicensed, plus how to check a breeder before you buy.")
    return t, desc

PAGES = {p['slug']: p for p in json.load(urllib.request.urlopen(f'{SITE}/wp-json/wp/v2/pages?parent=76310&per_page=100&_fields=id,slug,content'))}
data = []
for S, s in ST.items():
    v = REQ[S]; g = {sel(x) for x in v.get('fldwilpqhUG2hg0jW', [])}
    slug = S.lower().replace(' ', '-')
    licensing = 'State Breeder Licensing' in g
    basis = 'state' if sel(v.get('fldzeSHkMKPwZ51y6')) == 'State threshold' else 'federal'
    retail = 'Retail Puppy Store Ban Statewide' in g and not v.get('fldbrQSYKFPJY7UCs')
    hide = bool(v.get('fld54WanxfpMzeDng')); note = (v.get('fldTm6uW2K1hfyr6x') or '').strip()
    d = dict(name=S, slug=slug, licensing=licensing, reg=(v.get('fldqZHGlA7G0D4EeJ') or '').strip(), defn=(v.get('fld7EKJTBUDcED96m') or '').strip(),
             freq=FREQ.get(sel(v.get('fldcOcBG8Yo2P6NLB')) or '', ''), lookup=(v.get('fld5fdAgiGDHVYII1') or '').strip() if licensing else '',
             lemon='Puppy Lemon Law' in g, retailban=retail, brokerban='Broker Ban Selling Into State' in g,
             local=bool((v.get('fldOkqH7Pg3JNpMQE') or '').strip()), localText=(v.get('fldOkqH7Pg3JNpMQE') or '').strip() or None,
             usda=s['usda'], stateonly=s['stateonly'], lic=s['lic'], online=s['online'], unlic=s['unlic'],
             need=s['need_state'] if basis == 'state' else s['need_usda'], basis=basis, canc=s['canc'], still=s['still'],
             insp=s['chart'] if s['insptot'] >= CHART_MIN_INSPECTIONS else None, insptot=s['insptot'], ps=s['ps'], stores=s['stores'],
             storeNote=None if hide else (note or None),
             storeOverride=(f"{S} bans pet stores from selling puppies that come from breeders or brokers. {note}".strip() if hide else None),
             extraQA=faqs(v.get('fldLUSkf596vhvbOx')) or None)
    ov = (v.get('fldZnVJq9UVA6wRXC') or '').strip()
    warn = []
    if ov:
        try: d['lede'] = ov.format(online=rounded(d['online']), unlicensed=rounded(d['unlic']), usda=f"{d['usda']:,}", stores=f"{d['stores'][0]:,}")
        except (KeyError, IndexError, ValueError) as e: d['lede'] = lede(d); warn.append(f'Intro Override has an unknown placeholder ({e}); used the automatic intro instead')
        low = ov.lower()
        if re.search(r'\bonly one\b', low) and d['usda'] != 1: warn.append(f"Intro says only one USDA-licensed breeder, data now shows {d['usda']}")
        if re.search(r'(?<!almost )\bno ' + S.lower() + r' breeders hold|show no ' + S.lower(), low) and d['usda'] != 0: warn.append(f"Intro says no USDA-licensed breeders, data now shows {d['usda']}")
    else: d['lede'] = lede(d)
    d['warnings'] = warn
    d['seo_title'], d['seo_desc'] = seo(d)
    d['page_id'] = PAGES[slug]['id']
    data.append(d)
json.dump(data, open(f'{OUT}/page_data.json', 'w'), indent=1)

subprocess.run(['node', '-e', f"""const {{render}}=require('{HERE}/gen.js');const fs=require('fs');
const D=JSON.parse(fs.readFileSync('{OUT}/page_data.json'));fs.mkdirSync('{OUT}/html',{{recursive:true}});
for(const d of D) fs.writeFileSync('{OUT}/html/'+d.slug+'.html',render(d));"""], check=True)

def text(h):
    h = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).replace('’', "'").replace('“', '"').replace('”', '"').strip()
def sentences(t): return [x.strip() for x in re.split(r'(?<=[.?!])\s+', t) if x.strip()]

report, changed = [], []
for d in data:
    new = open(f"{OUT}/html/{d['slug']}.html").read()
    old_s, new_s = sentences(text(PAGES[d['slug']]['content']['rendered'])), sentences(text(new))
    os_, ns_ = set(old_s), set(new_s)
    removed = [x for x in old_s if x not in ns_]; added = [x for x in new_s if x not in os_]
    if removed or added: changed.append(d)
    report.append(dict(state=d['name'], warnings=d['warnings'], removed=removed, added=added, seo_title=d['seo_title'], seo_desc=d['seo_desc'], lede=d['lede']))
json.dump(report, open(f'{OUT}/report.json', 'w'), indent=1)
print(f"{len(changed)} of {len(data)} pages would change")

if SITE_DIR:
    import shutil
    os.makedirs(SITE_DIR, exist_ok=True)
    for d in data:
        shutil.copy(f"{OUT}/html/{d['slug']}.html", f"{SITE_DIR}/{d['slug']}.html")
    json.dump({d['slug']: {'title': d['seo_title'], 'description': d['seo_desc'], 'page_id': d['page_id']} for d in data},
              open(f'{SITE_DIR}/seo.json', 'w'), indent=1)
    shutil.copy(stats_path, f'{OUT}/published_stats.json')
    print('wrote', len(data), 'pages to', SITE_DIR, datetime.date.today())
