"""Format publications.json entries as IEEE-style references (HTML)."""
import html
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
_FULL_PATH = os.path.join(_HERE, 'authors_full.json')
# Full author lists from Crossref for entries Scholar cuts off (see crossref_authors.py).
FULL = json.load(open(_FULL_PATH, encoding='utf-8')) if os.path.exists(_FULL_PATH) else {}
_META_PATH = os.path.join(_HERE, 'papers_meta.json')
# Publisher records (Crossref/OpenAlex): authoritative author list and order, and the paper's link (see resolve_papers.py).
META = json.load(open(_META_PATH, encoding='utf-8')) if os.path.exists(_META_PATH) else {}
_VEN_PATH = os.path.join(_HERE, 'venues_full.json')
# Full venue names from Crossref for entries whose Scholar venue is cut off (see crossref_venues.py).
VENUES = json.load(open(_VEN_PATH, encoding='utf-8')) if os.path.exists(_VEN_PATH) else {}
# Springer book titles that are shorter on Crossref than the real proceedings title.
BOOK_FIX = {'Neural Information Processing': 'Neural Information Processing: 25th International Conference, ICONIP 2018'}


def full_venue(rec):
    """(proceedings name, series or None) from a venues_full.json record."""
    un = lambda x: html.unescape(html.unescape(x or '')).strip()
    cont = [un(c) for c in rec.get('container') or []]
    series = None
    if len(cont) >= 2:  # Springer: [series, book title]
        series, name = cont[0], cont[1]
    else:
        name = cont[0] if cont else un(rec.get('event'))
    if name.count('(') != name.count(')') and rec.get('event'):  # Crossref sometimes drops the closing ")"
        name = un(rec['event'])
    name = re.sub(r"\s+-\s+[A-Z]{3,6} '\d\d$", '', name)  # "... Science - IMMS '18"
    name = re.sub(r'^The ', '', name)
    return BOOK_FIX.get(name, name), series

esc = lambda x: html.escape(x, quote=False)

# Names Scholar mangles beyond what the rules below can fix.
NAME_FIX = {'P Giao N': 'G. N. Pham'}
# The profile owner appears under many spellings; IEEE form of Tung Son Ngo.
ME = 'T. S. Ngo'
ME_VARIANTS = {'NT Son', 'N Tung Son', 'Ngo Tung Son', 'Ngo TUng Son', 'ST Ngo', 'S Tung Ngo', 'TS Ngo',
               'Tung-Son Ngo', 'Son Ngo', 'Son NT'}
VENUE_FIX = {
    'JOURNAL OF THE INTERNATIONAL AIDS SOCIETY': 'Journal of the International AIDS Society',
    'CMC-COMPUTERS MATERIALS & CONTINUA': 'CMC-Computers, Materials & Continua',
    'IEEE access': 'IEEE Access',
    'Journal of advances in information technology': 'Journal of Advances in Information Technology',
    'Asian J Agric Biol': 'Asian J. Agric. Biol.',
}
INITIALS = re.compile(r'^[A-Z]{1,3}$')


def initials(token):
    token = token.strip('.')
    if '-' in token:  # "Anh-Nhat" -> "A. N." (same style as the Scholar-derived entries)
        return ' '.join(initials(t) for t in token.split('-') if t)
    if INITIALS.match(token):
        return ' '.join(c + '.' for c in token)
    return token[0].upper() + '.'


def name(raw):
    raw = re.sub(r'\s+', ' ', raw).strip()
    if raw.isupper() and len(raw) > 4:  # "NGO TUNG SON" from some publishers
        raw = raw.title()
    tok = [x.strip('.') for x in re.split(r'[\s-]+', raw.lower())]
    if raw in ME_VARIANTS or sorted(tok) == ['ngo', 'son', 'tung'] or (
            len(tok) >= 2 and tok[-1] == 'ngo' and all(x in ('s', 't', 'son', 'tung') for x in tok[:-1])):  # "Son T. Ngo"
        return ME
    if raw in NAME_FIX:
        return NAME_FIX[raw]
    t = raw.split(' ')
    if len(t) == 1:
        return t[0]
    if len(t) == 2 and INITIALS.match(t[1]) and not INITIALS.match(t[0]):  # "Aftab MU" (surname first)
        return '%s %s' % (initials(t[1]), t[0])
    surname = t[-1][0].upper() + t[-1][1:]
    return ' '.join(initials(x) for x in t[:-1]) + ' ' + surname


def authors(raw):
    parts = [p.strip() for p in raw.split(',') if p.strip()]
    etal = False
    if parts and parts[-1] in ('...', '…') or raw.rstrip().endswith('...'):
        etal = True
        parts = [p for p in parts if p not in ('...', '…') and not p.endswith('...')]  # drop cut-off names
    if parts:  # Scholar sometimes glues junk initials in front of the first full name: "TVD Bui Ngoc Anh"
        t = parts[0].split(' ')
        if len(t) >= 3 and re.match(r'^[A-Z]{2,3}$', t[0]) and not INITIALS.match(t[1]):
            parts[0] = ' '.join(t[1:])
    names = [name(p) for p in parts if p]
    if etal:
        return ', '.join(names) + ', et al.'
    if len(names) <= 2:
        return ' and '.join(names)
    return ', '.join(names[:-1]) + ', and ' + names[-1]


def pages(p):
    p = re.sub(r'\s*[-–]\s*', '–', p.strip())
    return ('pp. ' + p) if '–' in p else ('Art. no. ' + p)


def conf_pages(p):
    p = re.sub(r'\s*[-–]\s*', '–', p.strip())
    return ('pp. ' + p) if '–' in p else ('p. ' + p)


def journal(venue):
    venue = venue.rstrip(' (').strip()
    m = re.match(r'^(.*?)\s+(\d+)\s*\((\d+)\)\s*(?:,\s*(.+))?$', venue)
    if m:
        name_, vol, no, pg = m.groups()
    else:
        m = re.match(r'^(.*?)\s+(\d+)\s*,\s*(.+)$', venue)
        if m:
            name_, vol, pg = m.groups(); no = None
        else:
            m = re.match(r'^(.*?),\s*([\de][\d\s–-]*)$', venue)
            name_, vol, no, pg = (m.group(1), None, None, m.group(2)) if m else (venue, None, None, None)
            m2 = re.match(r'^(.*?)\s+(\d+)$', name_)
            if m2 and not pg:
                name_, vol = m2.groups()
    name_ = VENUE_FIX.get(name_.strip(), name_.strip())
    bits = ['<i>%s</i>' % esc(name_)]
    if vol: bits.append('vol. ' + vol)
    if no: bits.append('no. ' + no)
    if pg: bits.append(pages(pg))
    return bits


def conference(venue):
    pg = None
    m = re.match(r'^(.*?),\s*(\d+\s*[-–]\s*\d+|\d+)$', venue)
    if m:
        venue, pg = m.groups()
    venue = re.sub(r"^[A-Z]{3,6}\s*('\d\d|\d{4}):?\s+", '', venue)
    venue = re.sub(r'Proceedings of (the )?', 'Proc. ', venue)
    venue = re.sub(r'\bVolume (\d+)', r'vol. \1', venue)
    if 'Proc.' not in venue:
        venue = 'Proc. ' + venue
    return venue, pg


def reference(p):
    title = p['title'].replace('"', '').strip()
    title = re.sub(r'\s+', ' ', title)
    title = re.sub(r':\s*[A-Z]\.(-[A-Z]\.)? [A-Z][a-z]+ et al\.?$', '', title)  # Springer suffix
    title = re.sub(r'^PrEP4U:', '‘PrEP4U’:', title)
    full = FULL.get(p['title'])
    if full and p['title'].rstrip().endswith('…'):
        title = re.sub(r'\s+', ' ', re.sub(r'<.*?>', '', full['matched_title'])).strip()
        title = re.sub(r'\(\s+', '(', re.sub(r'\s+\)', ')', title))
    meta = META.get(p['title']) or {}
    src = meta.get('authors') or (full['authors'] if full else None)
    who = esc(authors(', '.join(src)) if src else authors(p['authors']))
    # Underlined when first author, or corresponding author per the publisher data (see resolve_papers.py).
    mark = '<strong><u>%s</u></strong>' if who.startswith(ME) or meta.get('corresponding') else '<strong>%s</strong>'
    who = who.replace(ME, mark % ME)
    t = esc(title)
    if meta.get('url'):
        t = '<a href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(meta['url']), t)
    head = '%s, “%s,” ' % (who, t)
    rec = VENUES.get(p['title'])
    if p['type'] == 'conference' and rec:
        name_, series = full_venue(rec)
        # Springer book titles stay as published (only "Proceedings of" shortened, as elsewhere)
        venue = re.sub(r'Proceedings of (the )?', 'Proc. ', name_) if series else conference(name_)[0]
        pg = (rec.get('page') or '').strip() or conference(p['venue'])[1]
        tail = 'in <i>%s</i>' % esc(venue)
        if series:  # IEEE: book series in parentheses, not italic
            tail += ' (%s)' % esc(series)
        tail += ', ' + p['year']
        if pg:
            tail += ', ' + conf_pages(pg)
        return head + tail + '.'
    if p['type'] == 'conference':
        venue, pg = conference(p['venue'])
        tail = 'in <i>%s</i>, %s' % (esc(venue), p['year'])
        if pg:
            tail += ', ' + conf_pages(pg)
    elif p['type'] == 'other':
        tail = '<i>%s</i>, %s' % (esc(p['venue']), p['year'])
    else:
        tail = ', '.join(journal(p['venue']) + [p['year']])
    return head + tail + '.'
