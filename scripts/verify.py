#!/usr/bin/env python3
"""Independent site correctness verifier for the CMS Open Data Guide migrations.

Compares generated Nift output with the pinned MkDocs production baseline and
checks routes, text/code/math/table content, links, anchors, search, sitemap,
metadata and media. Exhaustive content checks are performed on all pages.
"""
from __future__ import annotations
import argparse, html, json, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cernlib import read_json

try:
    from bs4 import BeautifulSoup
except Exception as exc:
    raise SystemExit('beautifulsoup4 required') from exc


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def route_from_file(root: Path, p: Path):
    rel = p.relative_to(root).as_posix()
    if rel == 'index.html':
        return '/'
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    return '/' + rel


def extract_page(path: Path, baseline=False):
    soup = BeautifulSoup(path.read_text(encoding='utf-8', errors='replace'), 'html.parser')
    if baseline:
        art = soup.select_one('.md-content__inner') or soup.select_one('article') or soup.body
    else:
        art = soup.select_one('article.prose') or soup.select_one('article') or soup.select_one('main') or soup.body
    if art is None:
        return None
    # Remove chrome/permalink markers only
    for el in art.select('a.headerlink'):
        el.decompose()
    heads = [norm(h.get_text(' ')) for h in art.select('h1,h2,h3,h4')]
    codes = [c.get_text() for c in art.select('pre code')]
    tables = []
    for t in art.select('table'):
        rows = []
        for tr in t.select('tr'):
            rows.append([norm(c.get_text(' ')) for c in tr.select('th,td')])
        tables.append(rows)
    text = norm(art.get_text(' '))
    # math signatures: text of arithmatex/math spans or raw delimiters in text/code
    maths = []
    for el in art.select('.arithmatex, .MathJax, span.math'):
        maths.append(norm(el.get_text(' ')))
    if not maths:
        maths = re.findall(r'\\\[.*?\\\]|\\\(.*?\\\)', art.get_text(' '), flags=re.S)
        maths = [norm(x) for x in maths]
    links = []
    for a in art.select('a[href]'):
        links.append((a.get('href'), norm(a.get_text(' '))))
    imgs = [img.get('src') for img in art.select('img[src]')]
    admonitions = [norm(el.get_text(' ')) for el in art.select('.admonition')]
    return {'heads': heads, 'codes': codes, 'tables': tables, 'text': text,
            'maths': maths, 'links': links, 'imgs': imgs, 'admonitions': admonitions,
            'title': norm(soup.title.get_text(' ')) if soup.title else '',
            'canonical': (soup.select_one('link[rel=canonical]') or {}).get('href', '') if soup.select_one('link[rel=canonical]') else '',
            'soup': soup}


def resolve_href(base_url, href):
    if not href or href.startswith(('http://', 'https://', 'mailto:', 'tel:', 'javascript:', 'data:', '#')):
        return None
    return urlparse(urljoin('http://local' + base_url, href)).path


def verify(site: Path, baseline: Path, search_path: Path, sitemap: Path):
    issues = []
    site = Path(site); baseline = Path(baseline)
    base_pages = {route_from_file(baseline, p): p for p in baseline.rglob('index.html')}
    out_pages = {route_from_file(site, p): p for p in site.rglob('index.html')}
    # exclude 404 from parity pages
    b_routes = set(base_pages) - {'/404/'}
    o_routes = set(out_pages)
    missing = sorted(b_routes - o_routes)
    extra = sorted(o_routes - b_routes)
    if missing: issues.append({'type': 'missing_routes', 'routes': missing})
    if extra: issues.append({'type': 'extra_routes', 'routes': extra})
    checked = 0
    route_content = {}
    for route in sorted(b_routes & o_routes):
        b = extract_page(base_pages[route], baseline=True)
        o = extract_page(out_pages[route], baseline=False)
        checked += 1
        if b is None or o is None:
            issues.append({'type': 'unparseable', 'route': route}); continue
        route_content[route] = o
        # exact heading sequence and text
        if b['heads'] != o['heads']:
            issues.append({'type': 'heading_mismatch', 'route': route, 'baseline': b['heads'][:12], 'output': o['heads'][:12]})
        # code block text: compare normalized inner code strings
        b_codes = [c.strip() for c in b['codes']]
        o_codes = [c.strip() for c in o['codes']]
        if b_codes != o_codes:
            issues.append({'type': 'code_mismatch', 'route': route, 'count': [len(b_codes), len(o_codes)]})
        if b['tables'] != o['tables']:
            issues.append({'type': 'table_mismatch', 'route': route})
        if b['maths'] != o['maths']:
            issues.append({'type': 'math_mismatch', 'route': route, 'count': [len(b['maths']), len(o['maths'])]})
        # Body text equivalence after removing permalink glyph and whitespace
        bt = b['text'].replace('¶', '').strip()
        ot = o['text'].replace('¶', '').strip()
        if bt != ot:
            # report first difference for diagnosis
            i = 0
            while i < min(len(bt), len(ot)) and bt[i] == ot[i]: i += 1
            issues.append({'type': 'text_mismatch', 'route': route,
                           'baseline': bt[max(0, i-40):i+120], 'output': ot[max(0, i-40):i+120]})
        # internal link/anchor resolution within site
        for href, _label in o['links']:
            path = resolve_href(route, href)
            if path is None:
                continue
            anchor = href.split('#', 1)[1] if '#' in href else ''
            if path.endswith('/'):
                target = site / path.lstrip('/') / 'index.html'
            elif path.endswith('.html'):
                target = site / path.lstrip('/')
            else:
                target = site / path.lstrip('/')
            if not target.exists():
                issues.append({'type': 'broken_internal_link', 'route': route, 'href': href})
            elif anchor and target.suffix == '.html':
                htmltext = target.read_text(encoding='utf-8', errors='replace')
                if f'id="{anchor}"' not in htmltext and f"id='{anchor}'" not in htmltext and f'name="{anchor}"' not in htmltext:
                    issues.append({'type': 'broken_anchor', 'route': route, 'href': href})
        # images exist
        for src in o['imgs']:
            if src and not src.startswith(('http://', 'https://', 'data:')):
                target = site / urlparse(src).path.lstrip('/')
                if not target.exists():
                    issues.append({'type': 'missing_image', 'route': route, 'src': src})
        # canonical metadata and title sanity
        if not o['title'].strip():
            issues.append({'type': 'missing_title', 'route': route})
        if o['canonical'] and 'cms-opendata-guide.web.cern.ch' not in o['canonical']:
            issues.append({'type': 'canonical_mismatch', 'route': route, 'canonical': o['canonical']})
    # duplicate output identifiers/titles? check duplicate route contexts names
    # search membership and schema
    if search_path.exists():
        sd = read_json(search_path, {})
        docs = sd.get('docs', []) if isinstance(sd, dict) else []
        su = {d.get('u') for d in docs}
        expected_urls = set(o_routes)
        if su != expected_urls:
            issues.append({'type': 'search_membership', 'missing': sorted(expected_urls - su)[:20], 'extra': sorted(su - expected_urls)[:20]})
        for d in docs:
            if not d.get('t') or not d.get('u') or not isinstance(d.get('h'), list) or not isinstance(d.get('x'), str) or not d.get('x'):
                issues.append({'type': 'invalid_search_record', 'record': d.get('u')}); break
    else:
        issues.append({'type': 'missing_search_index'})
    # sitemap coverage
    if sitemap.exists():
        txt = sitemap.read_text(encoding='utf-8')
        locs = set(re.findall(r'<loc>([^<]+)</loc>', txt))
        expect = {'https://cms-opendata-guide.web.cern.ch' + r for r in o_routes}
        if locs != expect:
            issues.append({'type': 'sitemap_coverage', 'missing': len(expect - locs), 'extra': len(locs - expect)})
    else:
        issues.append({'type': 'missing_sitemap'})
    # empty files
    for p in site.rglob('*.html'):
        if p.stat().st_size < 100:
            issues.append({'type': 'tiny_html', 'path': str(p.relative_to(site))})
    return {'checked_routes': checked, 'baseline_routes': len(b_routes), 'output_routes': len(o_routes),
            'issues': issues, 'issue_count': len(issues), 'passed': len(issues) == 0}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--baseline', required=True)
    ap.add_argument('--out', default='verification/verify-site.json')
    a = ap.parse_args()
    site = Path(a.site)
    res = verify(site, Path(a.baseline), site / 'search-index.json', site / 'sitemap.xml')
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('checked_routes', 'baseline_routes', 'output_routes', 'issue_count', 'passed')}))
    if not res['passed']:
        print(json.dumps(res['issues'][:8], indent=1))
        sys.exit(1)
