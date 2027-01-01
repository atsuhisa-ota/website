#!/usr/bin/env python3
"""Build the English, Japanese and Chinese pages of the website.

Usage:
    python3 scripts/build_site.py path/to/data

Outputs: index.html (English), ja/index.html, zh/index.html
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MYCV = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / 'mycv'
SRC = ROOT / '_src'

LANGS = {
    # code: (html lang, output path, path back to the site root, menu label, short label)
    'en': ('en', 'index.html', '', 'English', 'EN'),
    'ja': ('ja', 'ja/index.html', '../', '日本語', '日本語'),
    'zh': ('zh-Hans', 'zh/index.html', '../', '简体中文', '中文'),
}
# DotGothic16 (pixel font) lacks many simplified Chinese characters, so the Chinese page
# loads it only for ASCII and the name; Chinese text then stays in one (normal) font.
PIXEL_ZH_TEXT = ''.join(chr(c) for c in range(0x20, 0x7f)) + '太田敦久・'
FONTS = {
    'en': ['family=DotGothic16&family=Nunito:wght@400;600;700'],
    'ja': ['family=DotGothic16&family=Nunito:wght@400;600;700&family=M+PLUS+Rounded+1c:wght@400;500;700'],
    'zh': ['family=Nunito:wght@400;600;700&family=Noto+Sans+SC:wght@400;500;700',
           'family=DotGothic16&text=' + urllib.parse.quote(PIXEL_ZH_TEXT, safe='')],
}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
SITE_URL = 'https://atsuhisa-ota.github.io/website/'
BUILD_DATE = dt.date.today()   # shown as the last-updated date

# Entries that are not listed on the website.
HIDDEN_FUNDING = {'7c8351dc9414bc5b'}

warnings = []


def esc(text):
    return html.escape(str(text), quote=True)


def pick(value, lang):
    """Text of an {en, ja} pair, falling back to English."""
    if isinstance(value, dict):
        return value.get(lang) or value.get('en') or value.get('ja') or ''
    return value or ''


def hidden(entry):
    return hashlib.sha256((entry.get('ja') or '').encode()).hexdigest()[:16] in HIDDEN_FUNDING


# Dates -----------------------------------------------------------------------

def fmt_month(d, lang):
    return f'{MONTHS[d.month - 1]} {d.year}' if lang == 'en' else f'{d.year}年{d.month}月'


def fmt_day(d, lang):
    return f'{d.day} {MONTHS[d.month - 1]} {d.year}' if lang == 'en' else f'{d.year}年{d.month}月{d.day}日'


def fmt_period(a, b, lang):
    if a == b:
        return fmt_day(a, lang)
    if lang == 'en':
        if (a.year, a.month) == (b.year, b.month):
            return f'{a.day}–{b.day} {MONTHS[b.month - 1]} {b.year}'
        if a.year == b.year:
            return f'{a.day} {MONTHS[a.month - 1]} – {fmt_day(b, lang)}'
        return f'{fmt_day(a, lang)} – {fmt_day(b, lang)}'
    sep = '〜' if lang == 'ja' else '—'
    if (a.year, a.month) == (b.year, b.month):
        return f'{a.year}年{a.month}月{a.day}日{sep}{b.day}日'
    if a.year == b.year:
        return f'{a.year}年{a.month}月{a.day}日{sep}{b.month}月{b.day}日'
    return f'{fmt_day(a, lang)}{sep}{fmt_day(b, lang)}'


def fmt_span(start, end, lang, present):
    """A span of months, such as a position."""
    last = fmt_month(end, lang) if end else present
    return f'{fmt_month(start, lang)} – {last}' if lang == 'en' else \
        f'{fmt_month(start, lang)}{"〜" if lang == "ja" else ("—" if end else "")}{last}'


def zh_period(ja_text):
    """Chinese version of a period written in Japanese."""
    text = ja_text
    for a, b in [('〜現在', '至今'), ('（再入会）', '（重新入会）'), ('博士課程在学中', '博士在读期间'),
                 ('年度', '学年'), ('〜', '—')]:
        text = text.replace(a, b)
    if re.search(r'[぀-ヿ]', text):
        warnings.append(f'zh period may need a translation: {ja_text}')
    return text


def period(value, lang):
    if lang == 'zh':
        return zh_period(value.get('ja') or value.get('en'))
    return pick(value, lang)


def talk_date(t, lang):
    """(sort key, label) using the most precise date available."""
    if t.get('date'):
        return t['date'], fmt_day(t['date'], lang)
    if t.get('period'):
        p = t['period']
        return p['start'], fmt_period(p['start'], p['end'], lang)
    year, month = map(int, str(t['month']).split('-'))
    return dt.date(year, month, 1), fmt_month(dt.date(year, month, 1), lang)


# Blocks ----------------------------------------------------------------------

PLAY = '<svg viewBox="0 0 12 12" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true"><rect x="2" y="1" width="1" height="1"/><rect x="2" y="2" width="1" height="1"/><rect x="3" y="2" width="1" height="1"/><rect x="4" y="2" width="1" height="1"/><rect x="2" y="3" width="1" height="1"/><rect x="3" y="3" width="1" height="1"/><rect x="4" y="3" width="1" height="1"/><rect x="5" y="3" width="1" height="1"/><rect x="6" y="3" width="1" height="1"/><rect x="2" y="4" width="1" height="1"/><rect x="3" y="4" width="1" height="1"/><rect x="4" y="4" width="1" height="1"/><rect x="5" y="4" width="1" height="1"/><rect x="6" y="4" width="1" height="1"/><rect x="7" y="4" width="1" height="1"/><rect x="8" y="4" width="1" height="1"/><rect x="2" y="5" width="1" height="1"/><rect x="3" y="5" width="1" height="1"/><rect x="4" y="5" width="1" height="1"/><rect x="5" y="5" width="1" height="1"/><rect x="6" y="5" width="1" height="1"/><rect x="7" y="5" width="1" height="1"/><rect x="8" y="5" width="1" height="1"/><rect x="9" y="5" width="1" height="1"/><rect x="10" y="5" width="1" height="1"/><rect x="2" y="6" width="1" height="1"/><rect x="3" y="6" width="1" height="1"/><rect x="4" y="6" width="1" height="1"/><rect x="5" y="6" width="1" height="1"/><rect x="6" y="6" width="1" height="1"/><rect x="7" y="6" width="1" height="1"/><rect x="8" y="6" width="1" height="1"/><rect x="2" y="7" width="1" height="1"/><rect x="3" y="7" width="1" height="1"/><rect x="4" y="7" width="1" height="1"/><rect x="5" y="7" width="1" height="1"/><rect x="6" y="7" width="1" height="1"/><rect x="2" y="8" width="1" height="1"/><rect x="3" y="8" width="1" height="1"/><rect x="4" y="8" width="1" height="1"/><rect x="2" y="9" width="1" height="1"/></svg>'
FULLWIDTH_NUMBER = re.compile(r'（(?=[^）]*\d)[A-Z0-9-]+）')
GRANT_NUMBER = re.compile(r'\s*\((?=[^)]*\d)[A-Z0-9-]+\)')


class Builder:
    def __init__(self, lang, strings, cv, profile, talks, highlights, students):
        self.students_data = students
        self.lang, self.strings, self.cv, self.profile, self.talks = lang, strings, cv, profile, talks
        self.highlights_data = highlights

    def t(self, key):
        return self.strings[key][self.lang]

    def tr(self, section, en_text, field=None, ja_fallback=None):
        """Translation of a CV item from _src/cv.yaml."""
        if self.lang == 'en':
            return en_text
        entry = (self.cv.get(section) or {}).get(en_text, {}).get(self.lang)
        if entry is None:
            if self.lang == 'ja' and ja_fallback:
                return ja_fallback
            warnings.append(f'no {self.lang} translation in _src/cv.yaml [{section}]: {en_text}')
            return en_text if field is None else None
        return entry if field is None else entry[field]

    def tag(self, en_label, soft=False):
        text = self.tr('tags', en_label) if en_label in (self.cv.get('tags') or {}) else en_label
        return f' <span class="tag{" is-soft" if soft else ""}">{esc(text)}</span>'

    def positions(self):
        rows = []
        for pos in self.profile['positions']:
            en_text = pos['en']
            title, _, where = en_text.replace('College of Physics', 'School of Physics').partition(', ')
            if self.lang != 'en':
                entry = self.tr('positions', en_text)
                if isinstance(entry, dict):
                    title, where = entry['title'], entry['where']
            when = fmt_span(pos['start'], pos.get('end'), self.lang, self.t('cv.present'))
            rows.append(f'<li><span class="when">{esc(when)}</span>'
                        f'<span class="what">{esc(title)}<span class="where">{esc(where)}</span></span></li>')
        return '<ol class="timeline">' + ''.join(rows) + '</ol>'

    def memberships(self):
        rows = []
        for m in self.profile['memberships']:
            name = self.tr('memberships', m['en'], ja_fallback=m.get('ja'))
            rows.append(f'<li><span class="when">{esc(period(m["period"], self.lang))}</span>{esc(name)}</li>')
        return '<ul class="plain-list">' + ''.join(rows) + '</ul>'

    def grants(self):
        rows = []
        for g in self.profile['funding']:
            if hidden(g):
                continue
            en_name = GRANT_NUMBER.sub('', g['en'])
            ja_name = FULLWIDTH_NUMBER.sub('', g.get('ja', '')).strip()
            name = self.tr('grants', en_name, ja_fallback=ja_name)
            role = pick(g.get('role'), 'en')
            rows.append(f'<li><span class="when">{esc(period(g["period"], self.lang))}</span>{esc(name)}'
                        + (self.tag(role) if role else '') + '</li>')
        return '<ul class="plain-list">' + ''.join(rows) + '</ul>'

    def teaching(self):
        rows = []
        for c in self.profile['teaching']:
            if c.get('optional'):
                continue
            course, _, detail = c['en'].partition(' — ')
            course = re.sub(r'\s*\([^)]*;[^)]*\)', '', course)
            role, *extras = [s.strip() for s in re.sub(r'\s*\(.*?\)', '', detail).split(',')]
            role = {'TA': 'Teaching assistant'}.get(role, role[:1].upper() + role[1:])
            ja_course = re.sub(r'（[^）]*、[^）]*）', '', c.get('ja', '').partition(' — ')[0])
            name = self.tr('teaching', course, ja_fallback=ja_course)
            rows.append(f'<li><span class="when">{esc(period(c["period"], self.lang))}</span>{esc(name)}'
                        + self.tag(role) + ''.join(self.tag(e, soft=True) for e in extras if e) + '</li>')
        return '<ul class="plain-list">' + ''.join(rows) + '</ul>'

    def organizing(self):
        """Workshops organized. Names stay in English; co-organizers are not listed."""
        rows = []
        items = sorted(self.profile['activities']['organizing'], key=lambda o: o['date']['start'], reverse=True)
        for o in items:
            name, _, detail = o['en'].partition(' (')
            place = detail.rstrip(')').split(';')[0].strip()
            where = f'<span class="where">{esc(self.tr("organizing_places", place))}</span>' if place else ''
            when = fmt_period(o['date']['start'], o['date']['end'], self.lang)
            rows.append(f'<li><span class="when">{esc(when)}</span>{esc(name)}{where}</li>')
        return '<ul class="plain-list">' + ''.join(rows) + '</ul>'

    def talks_block(self):
        out = ['<div class="talk-groups">']
        for key in ('invited', 'contributed', 'domestic', 'seminar'):
            items = sorted((t for t in self.talks if t['category'] == key),
                           key=lambda t: talk_date(t, 'en')[0], reverse=True)
            if not items:
                continue
            out.append(f'<details class="card talk-group"{" open" if key == "invited" else ""}>'
                       f'<summary><span>{esc(self.t("talks." + key))}</span><span class="count">{len(items)}</span></summary>'
                       '<ol class="timeline talk-list">')
            out.extend(self.talk(t) for t in items)
            out.append('</ol></details>')
        out.append('</div>')
        return '\n'.join(out)

    def talk(self, t):
        # Talks at the Physical Society of Japan are listed in Japanese on the Japanese page
        src = 'ja' if self.lang == 'ja' and t['category'] == 'domestic' else 'en'
        meta = [pick(t['event'], src)] if t.get('event') else []
        keys = ('venue',) if src == 'ja' else ('venue', 'city', 'country')   # domestic: the venue is enough
        place = ', '.join(p for p in (pick(t.get(k), src) for k in keys) if p)
        if place:
            meta.append(place)
        if t.get('online'):
            meta.append(self.t('talks.online'))
        tags = []
        if t.get('recording'):
            tags.append(f'<a class="tag is-link" href="{esc(t["recording"])}" target="_blank" rel="noopener">'
                        f'{PLAY}{esc(self.t("talks.recording"))}</a>')
        title = t['title']
        if t.get('language') == 'ja' and title.get('ja'):
            # Talks given in Japanese keep their Japanese title, with the English one beside it
            title_html = f'<span class="talk-title" lang="ja">{esc(title["ja"])}</span>'
            if self.lang != 'ja':
                title_html += f'<span class="talk-subtitle" lang="en">{esc(title["en"])}</span>'
        else:
            title_html = f'<span class="talk-title" lang="en">{esc(pick(title, "en"))}</span>'
        meta_lang = 'ja' if src == 'ja' else 'en'
        return ('<li>'
                f'<span class="when">{esc(talk_date(t, self.lang)[1])}</span>'
                '<span class="what">'
                + title_html +
                f'<span class="where" lang="{meta_lang}">{esc(" · ".join(meta))}</span>'
                + (f'<span class="tags">{"".join(tags)}</span>' if tags else '') +
                '</span></li>')

    def highlights(self):
        cards = []
        for i, h in enumerate(self.highlights_data, 1):
            lines = ''.join(f'<li>{esc(line)}</li>' for line in h['lines'][self.lang])
            links = ''.join(f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])}</a>'
                            for l in h['links'])
            cards.append('<article class="card highlight">'
                         f'<h3><span class="num">{i:02d}</span>{esc(h["title"][self.lang])}</h3>'
                         f'<ul>{lines}</ul><p class="pub-links">{links}</p></article>')
        return '<div class="highlights">' + ''.join(cards) + '</div>'

    def students(self):
        cards = []
        for st in self.students_data:
            start, end = (dt.date(*map(int, str(st[k]).split('-')), 1) for k in ('start', 'end'))
            papers = ''.join(
                f'<li><span class="paper-title" lang="en">{esc(p["title"])}</span><span class="pub-links">'
                f'<a href="https://arxiv.org/abs/{esc(p["arxiv"])}" target="_blank" rel="noopener">arXiv:{esc(p["arxiv"])}</a>'
                f'<a href="https://inspirehep.net/literature/{esc(p["inspire"])}" target="_blank" rel="noopener">INSPIRE</a>'
                '</span></li>' for p in st.get('papers', []))
            cards.append('<article class="card student">'
                         f'<h3 lang="en">{esc(st["name"])}</h3>'
                         f'<p class="student-meta">{esc(self.t("students." + st["degree"]))}'
                         f'<span>{esc(fmt_span(start, end, self.lang, ""))}</span></p>'
                         + (f'<h4>{esc(self.t("students.papers"))}</h4><ul class="student-papers">{papers}</ul>' if papers else '')
                         + '</article>')
        return '<div class="students">' + ''.join(cards) + '</div>'

    def langmenu(self):
        root = LANGS[self.lang][2]
        items = []
        for code, (hl, path, _, label, _) in LANGS.items():
            href = (root or './') if code == 'en' else f'{root}{code}/'
            current = ' aria-current="true"' if code == self.lang else ''
            items.append(f'<li><a href="{href}" hreflang="{hl}" lang="{hl}" data-lang-link{current}>{label}</a></li>')
        return ('<details class="lang-menu">'
                f'<summary aria-label="{esc(self.t("ui.language"))}">'
                '<svg viewBox="0 0 12 12" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true"><rect x="4" y="0" width="1" height="1"/><rect x="5" y="0" width="1" height="1"/><rect x="6" y="0" width="1" height="1"/><rect x="7" y="0" width="1" height="1"/><rect x="2" y="1" width="1" height="1"/><rect x="3" y="1" width="1" height="1"/><rect x="5" y="1" width="1" height="1"/><rect x="6" y="1" width="1" height="1"/><rect x="8" y="1" width="1" height="1"/><rect x="9" y="1" width="1" height="1"/><rect x="1" y="2" width="1" height="1"/><rect x="4" y="2" width="1" height="1"/><rect x="7" y="2" width="1" height="1"/><rect x="10" y="2" width="1" height="1"/><rect x="1" y="3" width="1" height="1"/><rect x="4" y="3" width="1" height="1"/><rect x="7" y="3" width="1" height="1"/><rect x="10" y="3" width="1" height="1"/><rect x="0" y="4" width="1" height="1"/><rect x="1" y="4" width="1" height="1"/><rect x="2" y="4" width="1" height="1"/><rect x="3" y="4" width="1" height="1"/><rect x="4" y="4" width="1" height="1"/><rect x="5" y="4" width="1" height="1"/><rect x="6" y="4" width="1" height="1"/><rect x="7" y="4" width="1" height="1"/><rect x="8" y="4" width="1" height="1"/><rect x="9" y="4" width="1" height="1"/><rect x="10" y="4" width="1" height="1"/><rect x="11" y="4" width="1" height="1"/><rect x="0" y="5" width="1" height="1"/><rect x="4" y="5" width="1" height="1"/><rect x="7" y="5" width="1" height="1"/><rect x="11" y="5" width="1" height="1"/><rect x="0" y="6" width="1" height="1"/><rect x="4" y="6" width="1" height="1"/><rect x="7" y="6" width="1" height="1"/><rect x="11" y="6" width="1" height="1"/><rect x="0" y="7" width="1" height="1"/><rect x="1" y="7" width="1" height="1"/><rect x="2" y="7" width="1" height="1"/><rect x="3" y="7" width="1" height="1"/><rect x="4" y="7" width="1" height="1"/><rect x="5" y="7" width="1" height="1"/><rect x="6" y="7" width="1" height="1"/><rect x="7" y="7" width="1" height="1"/><rect x="8" y="7" width="1" height="1"/><rect x="9" y="7" width="1" height="1"/><rect x="10" y="7" width="1" height="1"/><rect x="11" y="7" width="1" height="1"/><rect x="1" y="8" width="1" height="1"/><rect x="4" y="8" width="1" height="1"/><rect x="7" y="8" width="1" height="1"/><rect x="10" y="8" width="1" height="1"/><rect x="1" y="9" width="1" height="1"/><rect x="4" y="9" width="1" height="1"/><rect x="7" y="9" width="1" height="1"/><rect x="10" y="9" width="1" height="1"/><rect x="2" y="10" width="1" height="1"/><rect x="3" y="10" width="1" height="1"/><rect x="5" y="10" width="1" height="1"/><rect x="6" y="10" width="1" height="1"/><rect x="8" y="10" width="1" height="1"/><rect x="9" y="10" width="1" height="1"/><rect x="4" y="11" width="1" height="1"/><rect x="5" y="11" width="1" height="1"/><rect x="6" y="11" width="1" height="1"/><rect x="7" y="11" width="1" height="1"/></svg>'
                f'<span>{LANGS[self.lang][4]}</span></summary>'
                f'<ul>{"".join(items)}</ul></details>')

    def alternates(self):
        # Absolute URLs: search engines ignore relative hreflang links
        def url(code):
            return SITE_URL + ('' if code == 'en' else code + '/')
        links = [f'    <link rel="canonical" href="{url(self.lang)}">']
        links += [f'    <link rel="alternate" hreflang="{hl}" href="{url(code)}">'
                  for code, (hl, *_rest) in LANGS.items()]
        links.append(f'    <link rel="alternate" hreflang="x-default" href="{url("en")}">')
        return '\n'.join(links)

    def jsonld(self):
        """Structured data for search engines: names in all scripts, affiliation and profiles."""
        names = {'en': 'Atsuhisa Ota', 'ja': '太田 敦久', 'zh': '太田敦久'}
        data = {
            '@context': 'https://schema.org',
            '@type': 'Person',
            'name': names[self.lang],
            'alternateName': [n for n in ('Atsuhisa Ota', '太田敦久', '太田 敦久') if n != names[self.lang]],
            'jobTitle': self.t('hero.role'),
            'affiliation': {'@type': 'CollegeOrUniversity', 'name': 'Chongqing University',
                            'department': {'@type': 'Organization', 'name': 'School of Physics'}},
            'url': SITE_URL + ('' if self.lang == 'en' else self.lang + '/'),
            'knowsAbout': ['Theoretical physics', 'Cosmology', 'Gravitational waves', 'Effective field theory'],
            'sameAs': [
                'https://orcid.org/0000-0002-4509-3293',
                'https://scholar.google.com/citations?user=MXz_RUYAAAAJ',
                'https://inspirehep.net/authors/1337743',
                'https://researchmap.jp/atsuhisa_ota',
                'https://github.com/atsuhisa-ota',
            ],
        }
        return ('    <script type="application/ld+json">'
                + json.dumps(data, ensure_ascii=False) + '</script>')

    def fonts(self):
        return '\n'.join(f'    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&display=swap">'
                         for q in FONTS[self.lang])

    def js_strings(self):
        keys = {k[3:]: v[self.lang] for k, v in self.strings.items() if k.startswith('js.')}
        return json.dumps(keys, ensure_ascii=False)

    def render(self, template):
        blocks = {
            'positions': self.positions, 'memberships': self.memberships, 'grants': self.grants,
            'teaching': self.teaching, 'organizing': self.organizing, 'talks': self.talks_block, 'highlights': self.highlights, 'students': self.students, 'langmenu': self.langmenu,
            'alternates': self.alternates, 'jsonld': self.jsonld, 'fonts': self.fonts, 'js_strings': self.js_strings,
            'updated': lambda: fmt_day(BUILD_DATE, self.lang), 'updated_iso': BUILD_DATE.isoformat,
        }
        page = re.sub(r'\{\{b:(\w+)\}\}', lambda m: blocks[m.group(1)](), template)
        page = re.sub(r'\{\{t:([\w.]+)\}\}', lambda m: self.t(m.group(1)), page)
        page = page.replace('{{lang}}', LANGS[self.lang][0]).replace('{{root}}', LANGS[self.lang][2])
        left = re.findall(r'\{\{.*?\}\}', page)
        if left:
            sys.exit(f'unfilled placeholders in {self.lang}: {left}')
        return page


def main():
    template = (SRC / 'page.html').read_text(encoding='utf-8')
    strings = yaml.safe_load((SRC / 'strings.yaml').read_text(encoding='utf-8'))
    cv = yaml.safe_load((SRC / 'cv.yaml').read_text(encoding='utf-8'))
    profile = yaml.safe_load((MYCV / 'data/profile.yaml').read_text(encoding='utf-8'))
    talks = yaml.safe_load((MYCV / 'data/presentations.yaml').read_text(encoding='utf-8'))
    highlights = yaml.safe_load((SRC / 'highlights.yaml').read_text(encoding='utf-8'))
    students = yaml.safe_load((SRC / 'students.yaml').read_text(encoding='utf-8'))

    missing = [f'{k} ({lang})' for k, v in strings.items() for lang in LANGS if lang not in v]
    if missing:
        sys.exit('missing strings: ' + ', '.join(missing))

    for lang, (_, path, *_rest) in LANGS.items():
        out = ROOT / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(Builder(lang, strings, cv, profile, talks, highlights, students).render(template), encoding='utf-8')
        print(f'wrote {path}')
    for w in dict.fromkeys(warnings):
        print('warning:', w)


if __name__ == '__main__':
    main()
