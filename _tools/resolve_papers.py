"""Find each paper's publisher record (Crossref, then OpenAlex) to get the authoritative
author list, author order and a link to the paper.

Writes papers_meta.json: {scholar title: {"doi", "url", "authors": [...], "source", "score", "matched_title", "year"}}
A record is accepted only when the title matches closely, the year is within one year,
and the profile owner is among the authors. Unmatched papers are left out (page keeps Scholar data).
Usage (from this folder): python -I resolve_papers.py
"""
import difflib, json, os, re, time, unicodedata, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
pubs = json.load(open(os.path.join(HERE, 'publications.json'), encoding='utf-8'))
out_path = os.path.join(HERE, 'papers_meta.json')
UA = {'User-Agent': 'profile-page-builder/1.0'}


def fold(s):
    s = unicodedata.normalize('NFKD', s.replace('đ', 'd').replace('Đ', 'D'))
    return ''.join(c for c in s if not unicodedata.combining(c))


def norm(t):
    t = re.sub(r'<.*?>', '', t or '')
    t = re.sub(r':\s*[A-Z]\.(-[A-Z]\.)? [A-Z][a-z]+ et al\.?$', '', t)  # Scholar's Springer suffix
    return re.sub(r'[^a-z0-9]+', ' ', fold(t).lower()).strip()


def is_me(n):
    t = set(re.split(r'[\s.\-]+', fold(n).lower()))
    return 'son' in t and ('ngo' in t or 'tung' in t)


def get(url):
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
        except Exception as e:
            err = e
            time.sleep(2 + 3 * attempt)
    raise err


def crossref(title):
    q = urllib.parse.urlencode({'query.bibliographic': title, 'rows': 5,
                                'select': 'DOI,title,author,issued,URL'})
    res = []
    for it in get('https://api.crossref.org/works?' + q)['message']['items']:
        names = [(' '.join(x for x in (a.get('given', ''), a.get('family', '')) if x)).strip() or a.get('name', '')
                 for a in it.get('author') or []]
        year = ((it.get('issued') or {}).get('date-parts') or [[None]])[0][0]
        res.append(((it.get('title') or [''])[0], year, names, it['DOI'], 'https://doi.org/' + it['DOI'], 'Crossref'))
    return res


def openalex(title):
    q = urllib.parse.urlencode({'search': re.sub(r'[,:;?]', ' ', title), 'per-page': 5})
    res = []
    for it in get('https://api.openalex.org/works?' + q)['results']:
        names = [a['author']['display_name'] for a in it.get('authorships') or []]
        doi = (it.get('doi') or '').replace('https://doi.org/', '') or None
        loc = (it.get('primary_location') or {}).get('landing_page_url')
        url = ('https://doi.org/' + doi) if doi else loc
        res.append((it.get('title') or '', it.get('publication_year'), names, doi, url, 'OpenAlex'))
    return res


def clean(names):
    # Some publisher records put an affiliation in the author list ("Dept. of ..., FPT University, Hanoi, Vietnam").
    return [n for n in names if n and ',' not in n and not re.search(r'\b(Dept|Department|University|Faculty|Institute)\b', n)]


def best(cands, p):
    want, y = norm(p['title']), int(p['year'])
    good = []
    for t, year, names, doi, url, src in cands:
        score = difflib.SequenceMatcher(None, norm(t), want).ratio()
        if score >= 0.9 and year and abs(int(year) - y) <= 1 and names and any(is_me(n) for n in names) and url:
            good.append((score, t, year, names, doi, url, src))
    return max(good, key=lambda g: g[0]) if good else None


# Checked by hand: the search misses these, or the record has no authors (link only, Scholar authors kept).
MANUAL = {
    'Experimental and Computational Approaches for the Classification': '10.1155/2022/5718501',
    'A method to construct automatic object bounding-box estimation': '10.21275/art20175316',
}

# Records whose author list did not hold up on review: keep the link, keep Scholar's authors.
LINK_ONLY = {'Deep learning in semantic segmentation of rust in images'}

out = json.load(open(out_path, encoding='utf-8')) if os.path.exists(out_path) else {}
for i, p in enumerate(pubs):
    if p['title'] in out:
        continue
    doi = next((d for k, d in MANUAL.items() if p['title'].startswith(k)), None)
    if doi:
        it = get('https://api.crossref.org/works/' + doi)['message']
        names = [(' '.join(x for x in (a.get('given', ''), a.get('family', '')) if x)).strip() or a.get('name', '')
                 for a in it.get('author') or []]
        out[p['title']] = {'doi': doi, 'url': 'https://doi.org/' + doi, 'authors': names or None,
                           'source': 'Crossref (DOI checked by hand)', 'score': None,
                           'matched_title': (it.get('title') or [''])[0], 'year': it['issued']['date-parts'][0][0]}
        print('%2d OK  manual   %s' % (i, p['title'][:60]))
        continue
    hit = None
    for fn in (crossref, openalex):
        try:
            hit = best(fn(p['title']), p)
        except Exception as e:
            print('ERR', fn.__name__, p['title'][:50], e)
        time.sleep(0.4)
        if hit:
            break
    if hit:
        score, t, year, names, doi, url, src = hit
        out[p['title']] = {'doi': doi, 'url': url, 'authors': clean(names), 'source': src,
                           'score': round(score, 3), 'matched_title': re.sub(r'<.*?>', '', t), 'year': year}
        if p['title'] in LINK_ONLY:
            out[p['title']]['authors'] = None
        print('%2d OK  %-8s %.2f %s' % (i, src, score, p['title'][:60]))
    else:
        print('%2d --  no confident match: %s' % (i, p['title'][:60]))

# Papers where Ngo Tung Son confirmed he is the corresponding author (the data sources do not say).
CORRESPONDING_CONFIRMED = ('A process-centric review of large language models', 'A Business Process-Centric Approach',
                           'An university student dropout detector', 'Educational data mining: A systematic review',
                           'DC programming and DCA for Secure Guarantee', 'Deep learning in semantic segmentation of rust',
                           'An empirical research on the effectiveness of different LSTM',
                           'A deep learning based implementation for self-driving car',
                           'Solving the examination timetabling problem: a fairness-aware')
for k, v in out.items():
    if k.lower().startswith(tuple(c.lower() for c in CORRESPONDING_CONFIRMED)):
        v['corresponding'], v['corresponding_source'] = True, 'Confirmed by Ngo Tung Son'

# Corresponding author, from OpenAlex's is_corresponding flags (None when OpenAlex has no flag for the paper).
for k, v in out.items():
    if 'corresponding' in v or not v.get('doi'):
        continue
    try:
        it = get('https://api.openalex.org/works/doi:' + v['doi'])
    except Exception as e:
        print('ERR corresponding', k[:50], e)
        continue
    corr = [a['author']['display_name'] for a in it.get('authorships') or [] if a.get('is_corresponding')]
    v['corresponding'] = any(is_me(n) for n in corr) if corr else None
    v['corresponding_source'] = 'OpenAlex (is_corresponding)' if corr else None
    time.sleep(0.2)

json.dump(out, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'of', len(pubs), 'matched')
