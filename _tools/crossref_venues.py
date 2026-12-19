"""Look up full venue names on Crossref for entries whose Scholar venue is cut off ("…").

Writes venues_full.json: {title: {"doi", "type", "container", "event", "volume", "issue", "page"}}
Usage (from this folder): python -I crossref_venues.py
"""
import difflib, json, os, re, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
pubs = json.load(open(os.path.join(HERE, 'publications.json'), encoding='utf-8'))
authors_full = json.load(open(os.path.join(HERE, 'authors_full.json'), encoding='utf-8'))
out_path = os.path.join(HERE, 'venues_full.json')
out = json.load(open(out_path, encoding='utf-8')) if os.path.exists(out_path) else {}
UA = {'User-Agent': 'profile-page-builder/1.0'}
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', re.sub(r'<.*?>', '', t).lower()).strip()


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))['message']


for p in pubs:
    if '…' not in p['venue'] or p['title'] in out:
        continue
    try:
        if p['title'] in authors_full:
            it = get('https://api.crossref.org/works/' + urllib.parse.quote(authors_full[p['title']]['doi']))
        else:
            q = urllib.parse.urlencode({'query.bibliographic': p['title'], 'rows': 3})
            it, best = None, 0
            for cand in get('https://api.crossref.org/works?' + q)['items']:
                s = difflib.SequenceMatcher(None, norm((cand.get('title') or [''])[0]), norm(p['title'])).ratio()
                if s > best:
                    it, best = cand, s
            if best < 0.9:
                print('NO  %.2f %s' % (best, p['title'][:70]))
                continue
    except Exception as e:
        print('ERR', p['title'][:60], e)
        continue
    rec = {'doi': it['DOI'], 'type': it.get('type'), 'container': it.get('container-title') or [],
           'event': (it.get('event') or {}).get('name'), 'volume': it.get('volume'), 'issue': it.get('issue'),
           'page': it.get('page')}
    out[p['title']] = rec
    print('OK ', p['title'][:50], '|', rec['container'], '| event:', rec['event'], '| p.', rec['page'])
    time.sleep(0.4)

json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'entries in venues_full.json')
