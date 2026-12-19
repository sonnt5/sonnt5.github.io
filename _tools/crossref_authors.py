"""Look up full author lists on Crossref for entries whose Scholar author list is cut off ("...").

Writes authors_full.json: {title: {"doi": ..., "matched_title": ..., "score": ..., "authors": ["Given Family", ...]}}
Usage (from this folder): python -I crossref_authors.py
"""
import difflib, json, os, re, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
pubs = json.load(open(os.path.join(HERE, 'publications.json'), encoding='utf-8'))
out_path = os.path.join(HERE, 'authors_full.json')
out = json.load(open(out_path, encoding='utf-8')) if os.path.exists(out_path) else {}

norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()
for p in pubs:
    if not p['authors'].rstrip().endswith('...') or p['title'] in out:
        continue
    q = urllib.parse.urlencode({'query.bibliographic': p['title'], 'rows': 3,
                                'select': 'DOI,title,author,issued'})
    req = urllib.request.Request('https://api.crossref.org/works?' + q,
                                 headers={'User-Agent': 'profile-page-builder/1.0'})
    try:
        items = json.load(urllib.request.urlopen(req, timeout=30))['message']['items']
    except Exception as e:  # network hiccup: leave for a rerun
        print('ERR', p['title'][:60], e)
        continue
    best = None
    for it in items:
        t = (it.get('title') or [''])[0]
        score = difflib.SequenceMatcher(None, norm(t), norm(p['title'])).ratio()
        if not best or score > best[0]:
            best = (score, it, t)
    if best and best[0] >= 0.9 and best[1].get('author'):
        names = [(' '.join(x for x in (a.get('given', ''), a.get('family', '')) if x)).strip() or a.get('name', '')
                 for a in best[1]['author']]
        out[p['title']] = {'doi': best[1]['DOI'], 'matched_title': best[2], 'score': round(best[0], 3), 'authors': names}
        print('OK  %.2f' % best[0], p['title'][:60], '->', len(names), 'authors')
    else:
        print('NO  %.2f' % (best[0] if best else 0), p['title'][:60], '|', best[2][:60] if best else '')
    time.sleep(0.5)

json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'entries in authors_full.json')
