"""Pull the Airtable tables the state pages need into RAW_DIR, in the same JSON shape job.py reads.
Usage: AIRTABLE_TOKEN=... python3 fetch_airtable.py RAW_DIR"""
import os, sys, json, time, urllib.request, urllib.parse

RAW = sys.argv[1]; os.makedirs(RAW, exist_ok=True)
TOKEN = os.environ['AIRTABLE_TOKEN']
CORE, CASES = 'appQXaAEVkvVDOFCZ', 'appRqYOIqxJ2lc46O'
PULLS = {
    'breeders': (CORE, 'tblEUKeoTEVMc1OMq', ['fldJRbozQjvubxZLb', 'fldlRuXYDrluDQXuV', 'fldYh6JKNpnaCjTay', 'fldAQjmVwobN2LIKb', 'fldEkXJlppomRnLjl',
                 'fldRnTOHb7MqdlR5P', 'fldEIRlcd3fVEhWek', 'fld1IEKTDGp4hT5xZ', 'fldk60VmdLuyaVXjm', 'fld0JzMKE97Zuow6V']),
    'insp': (CORE, 'tblx3M0FXNWBIaJjW', ['fldVX7YyI3jBlcYd3', 'fld37juyYzBLA10Cx', 'fldD72Z4qre5M4Lv1', 'fldLJPuugbsmBxY2t', 'fldqoIruEd23P0B7a', 'fldqOpHBZDFnWET6O']),
    'cb': (CASES, 'tbldYw9iI27OhnN0q', ['fldiT2NWrNXepWyu4', 'fldApcuM2973zUdEg', 'fldJTCp6N0uMLiFhZ', 'fldjUWGT28x1k4u2N', 'fld8Rnro1u9m9stGA', 'fld6583MCZ3pWKkKw',
            'fldPyMopVEWqIrlHs', 'fldVhhypkbPtRyhgg', 'fld0Xvh3646A542FO', 'fldws7rR3W5D4H6TB']),
    'petstores': (CORE, 'tblaLPUmriGe8uB0e', ['fldC4Xi4eSmaJYQCM', 'fldheQR1HPUmAWUKH', 'fldPuZEX5R419iw2Y', 'fldY4FXEWrR0j11wa', 'fldOj1rEzpMo1B4or']),
    'statereq': (CORE, 'tblCjnyX5aJclwK9r', None),  # all fields
}

def get(url):
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={'Authorization': f'Bearer {TOKEN}'})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 5: time.sleep(2 ** attempt); continue
            raise

for name, (base, table, fields) in PULLS.items():
    recs, offset = [], None
    while True:
        q = [('pageSize', '100'), ('returnFieldsByFieldId', 'true')] + [('fields[]', f) for f in (fields or [])]
        if offset: q.append(('offset', offset))
        d = get(f'https://api.airtable.com/v0/{base}/{table}?' + urllib.parse.urlencode(q))
        recs += [{'id': r['id'], 'cellValuesByFieldId': r.get('fields', {})} for r in d['records']]
        offset = d.get('offset')
        if not offset: break
        time.sleep(0.21)  # stay under 5 requests a second
    fn = f'{RAW}/{name}.json' if name in ('petstores', 'statereq') else f'{RAW}/{name}_1.json'
    json.dump({'records': recs}, open(fn, 'w'))
    print(name, len(recs), flush=True)
