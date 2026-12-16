"""BOB state hub pages: compute every page number from Airtable record dumps.
Usage: python3 compute_stats.py RAW_DIR OUT.json
RAW_DIR holds JSON dumps (Airtable list-records format) named breeders_*.json, insp_*.json,
cb_*.json (Case Builder: Online Marketplace Profiles), petstores.json, statereq.json."""
import sys, re, json, glob
from collections import defaultdict
from rapidfuzz import fuzz

RAW, OUT = sys.argv[1], sys.argv[2]
ABBR = {'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}

def load(pat):
    out = []
    for f in sorted(glob.glob(f'{RAW}/{pat}')):
        out += [r['cellValuesByFieldId'] for r in json.load(open(f))['records']]
    return out
sel = lambda v: (v or {}).get('name') if isinstance(v, dict) else v

# ---------- name matching (same rules as the original online license check) ----------
GEN = set('kennel kennels puppies puppy pups pup llc inc farm farms acres ranch family the and of dogs dog k9 k9s canine canines breeder breeders co company home'.split())
def norm(s): s=str(s or '').lower().replace('&',' and ').replace('’',"'"); s=re.sub(r"'s\b",'',s); s=re.sub(r'[^a-z0-9 ]',' ',s); return re.sub(r'\s+',' ',s).strip()
def toks(s): return ' '.join(t for t in norm(s).split() if t not in GEN and len(t)>1 and t!='nan')
def city(s): return norm(s).replace(' ','')
def phone(s): d=re.sub(r'\D','',str(s or '')); return d[-10:] if len(d)>=10 else ''

B = load('breeders_*.json')
LIC = {'USDA Breeder', 'State Licensed'}
UNL = {'Unlicensed- Active Seller', 'Unlicensed - No longer selling'}
CANC_LT, CANC_SL = 'Cancelled USDA between 2020-2029', 'Cancelled USDA between 2020 and 2029'
byst = defaultdict(list)
for r in B:
    st = sel(r.get('fldAQjmVwobN2LIKb'))
    if st: byst[st.strip()].append(r)

INSP = load('insp_*.json')
PS = load('petstores.json')
CB = load('cb_*.json')
cb_by = defaultdict(list)
for r in CB:
    cb_by[(sel(r.get('fldJTCp6N0uMLiFhZ')) or '').strip().upper()].append(r)

stats = {}
for S, AB in ABBR.items():
    b = byst.get(S, [])
    lt = [(sel(r.get('fldRnTOHb7MqdlR5P')) or '').strip() for r in b]
    sl = [(sel(r.get('fldEIRlcd3fVEhWek')) or '').strip() for r in b]
    usda = lt.count('USDA Breeder'); stateonly = lt.count('State Licensed')
    canc = sum(1 for a, c in zip(lt, sl) if a == CANC_LT or c == CANC_SL)
    still = sum(1 for a, c in zip(lt, sl) if a == 'State Licensed' and c == CANC_SL)
    sup = [r for r in b if (r.get('fldk60VmdLuyaVXjm') or 0) > 0]
    ps = [len(sup), sum(1 for r in sup if (r.get('fld0JzMKE97Zuow6V') or 0) > 0)]

    # license reference index for this state
    refs = []
    for r, a in zip(b, lt):
        names = [r.get('fldJRbozQjvubxZLb'), r.get('fldlRuXYDrluDQXuV')] + [x for x in str(r.get('fldEkXJlppomRnLjl') or '').split('\n') if x.strip()]
        sur = set()
        for n in names[:1] + names[2:]:
            for part in re.split(r'\band\b|&|,|/|\n', str(n or '')):
                t = norm(part).split()
                if len(t) >= 2: sur.add(t[-1])
        refs.append(dict(st='lic' if a in LIC else ('unl' if a in UNL else 'other'), tk=[toks(n) for n in names if toks(n)], sur=sur, city=city(r.get('fldYh6JKNpnaCjTay')), ph=phone(r.get('fld1IEKTDGp4hT5xZ'))))
    BYC, BYP, BYK = defaultdict(list), defaultdict(list), defaultdict(list)
    for R in refs:
        BYC[R['city']].append(R)
        if R['ph']: BYP[R['ph']].append(R)
        for k in R['tk']:
            if len(k) >= 8: BYK[' '.join(sorted(k.split()))].append(R)
    def match(names, c, ph=''):
        c = city(c); ctk = [toks(n) for n in names if toks(n)]; ct = set(t for k in ctk for t in k.split()); hits = []
        if ph: hits += BYP.get(ph, [])
        for k in ctk:
            if len(k) >= 8: hits += BYK.get(' '.join(sorted(k.split())), [])
        if c:
            for R in BYC.get(c, []):
                if max([fuzz.token_set_ratio(a, x) for a in ctk for x in R['tk']] or [0]) >= 85 or (ct & {s for s in R['sur'] if len(s) >= 4 and s not in GEN}): hits.append(R)
        sts = {R['st'] for R in hits}
        return 'lic' if 'lic' in sts else ('unl' if 'unl' in sts else ('other' if sts else 'none'))

    recs = cb_by.get(AB, [])
    g, cb = [], []
    seen_gd = set()
    for r in recs:
        if r.get('fld8Rnro1u9m9stGA'):
            u = r['fld8Rnro1u9m9stGA'].strip().lower().rstrip('/')
            if u not in seen_gd: seen_gd.add(u); g.append(r)
        elif 'not a breeder' not in str(r.get('fldiT2NWrNXepWyu4') or '').lower():
            cb.append(r)
    # dedupe non-Good Dog profiles by cross-platform group or name+city
    seen, cbd = set(), []
    for r in cb:
        x = r.get('fldPyMopVEWqIrlHs')
        key = x if isinstance(x, str) and x.startswith('XPM') else toks(r.get('fldiT2NWrNXepWyu4')) + '|' + city(r.get('fldApcuM2973zUdEg'))
        if key not in seen: seen.add(key); cbd.append(r)
    gres = [match([r.get('fldiT2NWrNXepWyu4'), r.get('fld6583MCZ3pWKkKw')], r.get('fldApcuM2973zUdEg')) for r in g]
    gdc = defaultdict(list)
    for r in g: gdc[city(r.get('fldApcuM2973zUdEg'))].append([toks(r.get('fldiT2NWrNXepWyu4')), toks(r.get('fld6583MCZ3pWKkKw'))])
    cres, ongd = [], []
    for r in cbd:
        n, c = r.get('fldiT2NWrNXepWyu4'), r.get('fldApcuM2973zUdEg')
        cres.append(match([n], c))
        ongd.append(bool(toks(n)) and any(max([fuzz.token_set_ratio(toks(n), x) for x in gg if x] or [0]) >= 88 for gg in gdc.get(city(c), [])))
    nol = lambda s: s in ('none', 'unl', 'other')
    gl = [r for r, s in zip(g, gres) if nol(s)]
    cl = [r for r, s, o in zip(cbd, cres, ongd) if nol(s) and not o]
    need_usda = sum(1 for r in gl if (r.get('fldVhhypkbPtRyhgg') or 0) >= 5 and str(sel(r.get('fld0Xvh3646A542FO')) or '').startswith('Confirmed'))
    need_state = sum(1 for r in gl if (r.get('fldws7rR3W5D4H6TB') or 0) >= 4)

    # USDA inspections since 2021
    yrs = ['2021', '2022', '2023', '2024', '2025', '2026']
    ins = [r for r in INSP if (r.get('fld37juyYzBLA10Cx') or '').strip() == S and str(r.get('fldVX7YyI3jBlcYd3') or '')[:4] in yrs]
    insptot = len(ins)
    chart = []
    for y in yrs:
        yy = [r for r in ins if str(r['fldVX7YyI3jBlcYd3'])[:4] == y and sel(r.get('fldD72Z4qre5M4Lv1')) == 'Dog/Cat Inspection']
        chart.append([len(yy), sum(1 for r in yy if (r.get('fldLJPuugbsmBxY2t') or 0) + (r.get('fldqoIruEd23P0B7a') or 0) + (r.get('fldqOpHBZDFnWET6O') or 0) > 0)])

    stp = [r for r in PS if (sel(r.get('fldheQR1HPUmAWUKH')) or '').strip() == S and (r.get('fldY4FXEWrR0j11wa') or sel(r.get('fldPuZEX5R419iw2Y'))) == 'Open']
    stores = [len(stp), sum(1 for r in stp if r.get('fldOj1rEzpMo1B4or') == 'High')]

    stats[S] = dict(usda=usda, stateonly=stateonly, lic=usda + stateonly, canc=canc, still=still, ps=ps, stores=stores,
                    online=len(g) + len(cbd) - sum(ongd), unlic=len(gl) + len(cl), need_usda=need_usda, need_state=need_state,
                    insptot=insptot, chart=chart, gd=len(g), cb=len(cbd))
    print(S, stats[S]['online'], stats[S]['unlic'], need_usda, need_state, usda, stateonly, insptot, ps, stores, flush=True)
json.dump(stats, open(OUT, 'w'), indent=1)
