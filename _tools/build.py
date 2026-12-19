"""Render ../index.html from template.html and publications.json.

Usage (from this folder): python -I build.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ieee  # noqa: E402

pubs = json.load(open(os.path.join(HERE, 'publications.json'), encoding='utf-8'))
pubs.sort(key=lambda p: p['year'], reverse=True)  # stable: keeps Scholar order inside a year

years = []
for p in pubs:
    if p['year'] not in years:
        years.append(p['year'])
refs = '\n'.join(
    '        <h3>%s</h3>\n        <ul class="refs">\n%s\n        </ul>' % (
        y, '\n'.join('          <li>%s</li>' % ieee.reference(p) for p in pubs if p['year'] == y))
    for y in years)

import html  # noqa: E402
photos = json.load(open(os.path.join(HERE, 'photos.json'), encoding='utf-8'))
gallery = '\n'.join(
    '          <figure><a href="photos/%s.webp" data-i="%d"><img src="photos/%s-thumb.webp" alt="%s" '
    'width="720" height="480" loading="lazy"></a><figcaption>%s</figcaption></figure>'
    % (ph['file'], i, ph['file'], html.escape(ph['caption']), html.escape(ph['caption']))
    for i, ph in enumerate(photos))

page = (open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
        .replace('{{REFERENCES}}', refs.lstrip()).replace('{{PHOTOS}}', gallery.lstrip()))
assert '{{' not in page
open(os.path.join(HERE, '..', 'index.html'), 'w', encoding='utf-8', newline='\n').write(page)
print('index.html:', len(pubs), 'references')
