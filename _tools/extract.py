"""Turn a saved Google Scholar profile page (sorted by year, pagesize=100) into publications.json.

Usage: python -I extract.py scholar.html publications.json
"""
import html, json, re, sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
strip = lambda x: html.unescape(re.sub(r'<.*?>', '', x)).strip()

# Entries Scholar lists twice, junk, or withdrawn, matched by the start of the title (lowercase).
SKIP = [
    ('2027', 'offloading performance for uav-assisted mec with rsma'),   # dup of the 2025 entry
    ('2026', 'framework in uav-relayed networks'),                      # dup, truncated title
    ('2025', 'backscatter communication and noma in uav-assisted'),     # dup of the 2026 entry
    ('2024', 'secrecy offloading analysis'),                            # truncated dup (exact title)
    ('2024', 'performance analysis of an uav-assisted'),                # truncated dup (exact title)
    ('2024', 'uav-aided uplink noma based on mec in iot networks'),     # dup of the 2023 entry
    ('2020', 'withdrawn:'),                                             # withdrawn preprints
    ('2020', 'a decision support tool for teacher assignment'),         # dup without venue
    ('2020', 'edges of interpolating tetrahedron'),                     # handled below: keep the JAIT one
    ('2023', '" prep4u"'),                                           # not the owner's paper
    ('2023', 'prep4u'),
]
EXACT_TRUNCATED = {'secrecy offloading analysis', 'performance analysis of an uav-assisted'}

CONF = re.compile(r'conference|proceedings|symposium|icsca|imms|csai|ictis|intelligence of things', re.I)

rows = re.findall(r'<tr class="gsc_a_tr">(.*?)</tr>', s, re.S)
pubs, seen = [], set()
for r in rows:
    t = re.search(r'<a href="([^"]*)" class="gsc_a_at"[^>]*>(.*?)</a>', r, re.S)
    grays = re.findall(r'<div class="gs_gray">(.*?)</div>', r, re.S)
    y = re.search(r'class="gsc_a_h gsc_a_hc gs_ibl">(\d*)<', r)
    title, year = strip(t.group(2)), (y.group(1) if y else '')
    authors = strip(grays[0]) if grays else ''
    venue = strip(grays[1]) if len(grays) > 1 else ''
    low = title.lower().strip()
    if not year or not venue or venue.startswith('s Note: MDPI') or title.startswith('Arshiya Sultana'):
        continue  # no year / no venue / junk rows
    skip = False
    for sy, prefix in SKIP:
        if year == sy and low.startswith(prefix):
            if prefix in EXACT_TRUNCATED and low != prefix:
                continue
            if prefix == 'edges of interpolating tetrahedron' and 'journal' in venue.lower():
                continue
            skip = True
    if skip:
        continue
    key = re.sub(r'[^a-z0-9]', '', low)
    if key in seen:
        continue
    seen.add(key)
    venue = re.sub(r',\s*%s$' % year, '', venue)
    kind = 'other' if venue.lower().startswith('preprints') else ('conference' if CONF.search(venue) else 'journal')
    href = re.sub(r'&(pagesize|sortby)=[^&]*', '', 'https://scholar.google.com' + html.unescape(t.group(1)))
    pubs.append(dict(year=year, title=title, authors=authors, venue=venue, type=kind, url=href))

json.dump(pubs, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(pubs), 'publications')
