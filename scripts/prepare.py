#!/usr/bin/env python3
"""Dependency-aware CMS Open Data Guide preparation for Nift.

Converts pinned MkDocs Markdown sources directly to structured route contexts,
incrementally updates the search index and tracked registry, and preserves
admonitions, tabs, tables, code blocks, images, math and navigation.
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cernlib import (read_json, write_json_if_changed, write_text_if_changed,
                     write_bytes_if_changed, sha256_file, sha256_bytes,
                     load_manifest, save_manifest, esc, attr, strip_tags)

ROOT = Path(__file__).resolve().parents[1]
MODE = (read_json(ROOT / 'mode.json', {}) or {}).get('mode', 'faithful')
SOURCE_NAV = read_json(ROOT / 'source' / 'nav.json', {}) or {}
GEN = ROOT / 'generated'
PUBLIC = ROOT / 'public'

try:
    import markdown
except Exception as exc:  # pragma: no cover
    raise SystemExit('Python-Markdown is required: pip install -r requirements.txt') from exc

MD_EXTENSIONS = [
    'extra', 'toc', 'sane_lists', 'admonition', 'pymdownx.details',
    'pymdownx.superfences', 'pymdownx.tabbed', 'pymdownx.arithmatex',
    'pymdownx.highlight', 'attr_list', 'md_in_html',
]
MD_CONFIG = {
    'pymdownx.arithmatex': {'generic': True},
    'pymdownx.tabbed': {'alternate_style': True},
    'pymdownx.highlight': {'use_pygments': True, 'guess_lang': False},
    'toc': {'permalink': False, 'toc_depth': '1-6'},
}


def route_for_src(src: str) -> str:
    src = src.strip('/')
    if src == 'index.md':
        return 'index'
    if src.endswith('.md'):
        return src[:-3] + '/index'
    return src + '/index'


def url_for_src(src: str) -> str:
    r = route_for_src(src)
    return '/' if r == 'index' else '/' + r[:-len('/index')] + '/'


def walk_nav(items, path=(), order=None, flat=None):
    order = [] if order is None else order
    flat = [] if flat is None else flat
    for it in items:
        if isinstance(it, dict):
            for title, value in it.items():
                if isinstance(value, list):
                    section = {'title': title, 'path': list(path), 'children': []}
                    order.append(section)
                    walk_nav(value, path + (title,), section['children'], flat)
                else:
                    rec = {'title': title, 'src': value, 'path': list(path)}
                    order.append(rec); flat.append(rec)
        elif isinstance(it, str):
            rec = {'title': it, 'src': it, 'path': list(path)}
            order.append(rec); flat.append(rec)
    return order, flat


def nav_for_template(nav_order):
    """Convert mixed nav tree into Nift-friendly repeated records."""
    out = []
    for node in nav_order:
        if 'children' in node:
            out.append({'type': 'section', 'title': node['title'],
                        'items': nav_for_template(node['children'])})
        else:
            src = node['src']
            out.append({'type': 'page', 'title': node['title'],
                        'href': url_for_src(src), 'src': src,
                        'route': route_for_src(src)})
    return out


def render_sidebar(nav_order, current_route):
    def rec(nodes):
        parts = ['<ul class="nav-list">']
        for n in nodes:
            if n['type'] == 'section':
                parts.append(f'<li class="nav-section"><span class="nav-section-title">{esc(n["title"])}</span>{rec(n["items"])}</li>')
            else:
                cur = ' aria-current="page"' if n['route'] == current_route else ''
                parts.append(f'<li><a href="{attr(n["href"])}"{cur}>{esc(n["title"])}</a></li>')
        parts.append('</ul>')
        return ''.join(parts)
    return '<nav class="site-nav" aria-label="Guide navigation">' + rec(nav_order) + '</nav>'


def rewrite_links(html: str, src_rel: str, docs_root: Path):
    """Resolve local Markdown links and assets to stable publication routes."""
    base = Path(src_rel).parent

    def repl_attr(m):
        attr_name, val = m.group(1), m.group(2)
        if val.startswith(('http://', 'https://', 'mailto:', 'data:', '#', '//')):
            return m.group(0)
        path_part, sep, frag = val.partition('#')
        if not path_part:
            return m.group(0)
        normalized = os.path.normpath(str(base / path_part)).replace('\\', '/')
        target_md = None
        if normalized.endswith('.md'):
            target_md = normalized
        else:
            cand = (docs_root / (normalized + '.md'))
            if cand.exists():
                target_md = normalized + '.md'
            elif (docs_root / normalized / 'index.md').exists():
                target_md = normalized + '/index.md'
        if target_md:
            target = target_md
            while target.startswith('../'):
                target = target[3:]
            route = route_for_src(target)
            url = '/' if route == 'index' else '/' + route[:-len('/index')] + '/'
            rest = ('#' + frag) if sep else ''
            return f'{attr_name}="{url}{rest}"'
        if normalized.startswith(('images/', 'javascripts/', 'stylesheets/')):
            rest = ('#' + frag) if sep else ''
            return f'{attr_name}="/{normalized}{rest}"'
        return m.group(0)

    return re.sub(r'\b(href|src)="([^"]*)"', repl_attr, html)


_MD_INSTANCE = None


def convert_markdown(text: str):
    global _MD_INSTANCE
    if _MD_INSTANCE is None:
        _MD_INSTANCE = markdown.Markdown(extensions=MD_EXTENSIONS, extension_configs=MD_CONFIG)
    else:
        _MD_INSTANCE.reset()
    out = _MD_INSTANCE.convert(text)
    import re as _re
    def add_alias(m):
        tag, attrs, inner = m.group(1), m.group(2), m.group(3)
        if '::' in inner:
            tail = _re.sub(r'<[^>]+>', '', inner).split('::')[-1]
            slug = _re.sub(r'[^a-z0-9]+', '-', tail.lower()).strip('-')
            if slug and f'id="{slug}"' not in out:
                return f'<{tag}{attrs}><span id="{slug}"></span>{inner}</{tag}>'
        return m.group(0)
    out = _re.sub(r'<(h[1-6])([^>]*)>(.*?)</\1>', add_alias, out, flags=_re.S)
    return out


def make_entry(route, title, body, src):
    headings = []
    for m in re.finditer(r'<h([1-3])[^>]*>(.*?)</h\1>', body, flags=re.S):
        txt = strip_tags(m.group(2))
        if txt:
            headings.append(txt)
    plain = strip_tags(body)
    return {'u': url_for_src(src), 'r': route, 't': title,
            'h': headings[:60], 'x': plain[:12000]}


_CMS_WORK = {}


def _render_cms_page(item):
    p_str, rel, route, title, pn, nav_tree = item
    docs_root = Path(_CMS_WORK['docs_root'])
    p = Path(p_str)
    text = p.read_text(encoding='utf-8', errors='replace')
    body = convert_markdown(text)
    body = rewrite_links(body, rel, docs_root)
    desc = ''
    pm = re.search(r'<p>(.*?)</p>', body, flags=re.S)
    if pm:
        desc = strip_tags(pm.group(1))[:220]
    pager = ''
    if pn.get('prev'):
        pager += f'<a class="pager prev" rel="prev" href="{attr(pn["prev"]["href"])}">&larr; {esc(pn["prev"]["title"])}</a>'
    if pn.get('next'):
        pager += f'<a class="pager next" rel="next" href="{attr(pn["next"]["href"])}">{esc(pn["next"]["title"])} &rarr;</a>'
    crumbs = _CMS_WORK['all_routes_meta'][route].get('crumbs', [])
    rec = {
        'name': route, 'url': url_for_src(rel), 'title': title,
        'document_title': title + ' — CMS Open Data Guide',
        'description': desc,
        'canonical': 'https://cms-opendata-guide.web.cern.ch' + url_for_src(rel),
        'src_path': rel, 'body': body,
        'has_math': ('class="arithmatex"' in body or '\\(' in body or '\\[' in body),
        'site_name': 'CMS Open Data Guide',
        'breadcrumbs': esc(' / '.join(crumbs)),
        'pager_html': pager,
    }
    if MODE == 'faithful':
        rec.update({'sidebar': render_sidebar(nav_tree, route), 'fallback_nav': False})
    else:
        rec.update({'sidebar': '', 'fallback_nav': False})
    rpath = GEN / 'routes' / (route + '.json')
    changed = write_json_if_changed(rpath, rec, compact=True)
    return route, changed


def prepare(source_dir: Path, stage='all', force=False):
    manifest = load_manifest(ROOT)
    old_cfg = manifest.get('source_dir')
    if old_cfg != str(source_dir.resolve()):
        manifest = {'source_dir': str(source_dir.resolve())}
    steps = ['pages', 'assets', 'search', 'track', 'extras'] if stage == 'all' else stage.split(',')
    result = {}
    docs_root = source_dir.resolve()
    md_files = sorted(p for p in docs_root.rglob('*.md'))
    prev = manifest.setdefault('pages', {})
    old_sig = prev.get('sig', {})
    changed = []
    signatures = {}
    for p in md_files:
        rel = p.relative_to(docs_root).as_posix()
        st = p.stat()
        sig = [st.st_size, st.st_mtime_ns]
        signatures[rel] = sig
        if force or rel not in old_sig or old_sig.get(rel) != sig:
            h = sha256_file(p)
            if force or prev.get('hash', {}).get(rel) != h:
                changed.append(p)
    hashes = dict(prev.get('hash', {}))
    for p in changed:
        hashes[p.relative_to(docs_root).as_posix()] = sha256_file(p)
    current_srcs = {p.relative_to(docs_root).as_posix() for p in md_files}
    hashes = {k: v for k, v in hashes.items() if k in current_srcs}
    deleted = sorted(set(prev.get('files', [])) - current_srcs)

    nav_order, flat_nav = walk_nav(SOURCE_NAV.get('nav', []))
    nav_titles = {n['src']: n['title'] for n in flat_nav}
    flat_pages = [n for n in flat_nav]
    prev_next = {}
    for i, n in enumerate(flat_pages):
        prev_next[route_for_src(n['src'])] = {
            'prev': ({'title': flat_pages[i-1]['title'], 'href': url_for_src(flat_pages[i-1]['src'])} if i > 0 else None),
            'next': ({'title': flat_pages[i+1]['title'], 'href': url_for_src(flat_pages[i+1]['src'])} if i + 1 < len(flat_pages) else None),
        }
    all_routes_meta = {}
    changed_routes = []
    deleted_routes = []

    # Build route metadata for all files (title from nav or cached or source H1).
    # Read only headers for unchanged pages by reusing cached route summaries.
    route_cache = prev.get('routes', {})
    new_route_cache = {}
    for p in md_files:
        rel = p.relative_to(docs_root).as_posix()
        route = route_for_src(rel)
        if p not in changed and route in route_cache:
            meta = route_cache[route]
        else:
            text = p.read_text(encoding='utf-8', errors='replace')
            h1 = re.search(r'(?m)^#\s+(.+?)\s*$', text)
            title = nav_titles.get(rel) or (h1.group(1).strip() if h1 else route)
            # remove inline markdown from title
            title = re.sub(r'[`*_\[\]()]', '', title).strip()
            meta = {'title': title, 'src': rel}
        new_route_cache[route] = meta
        all_routes_meta[route] = meta

    if 'pages' in steps:
        t0 = time.perf_counter()
        nav_tree = nav_for_template(nav_order)
        tracked = []
        # Convert changed or missing route contexts
        to_render = set(changed)
        if force:
            to_render = set(md_files)
        for rel in deleted:
            route = route_for_src(rel)
            rf = GEN / 'routes' / (route + '.json')
            if rf.exists():
                rf.unlink(); deleted_routes.append(route)
            out = PUBLIC / (route + '.html')
            if out.exists():
                out.unlink()
        # Remove stale generated route contexts
        for rf in (GEN / 'routes').rglob('*.json'):
            r = rf.relative_to(GEN / 'routes').with_suffix('').as_posix()
            if r not in all_routes_meta:
                rf.unlink(); removed = PUBLIC / (r + '.html')
                if removed.exists(): removed.unlink()
        jobs = []
        for p in md_files:
            rel = p.relative_to(docs_root).as_posix()
            route = route_for_src(rel)
            title = all_routes_meta[route]['title']
            rpath = GEN / 'routes' / (route + '.json')
            if p not in to_render and rpath.exists():
                continue
            jobs.append((str(p), rel, route, title, prev_next.get(route, {}), nav_tree))
        _CMS_WORK.clear(); _CMS_WORK.update({'docs_root': str(docs_root), 'all_routes_meta': all_routes_meta})
        workers = int(os.environ.get('NIFT_CERN_WORKERS', str(min(4, os.cpu_count() or 1))))
        if len(jobs) > 4 and workers > 1:
            ctxmp = multiprocessing.get_context('fork')
            with ProcessPoolExecutor(max_workers=workers, mp_context=ctxmp) as ex:
                for route, changed in ex.map(_render_cms_page, jobs, chunksize=4):
                    if changed: changed_routes.append(route)
        else:
            for job in jobs:
                route, changed = _render_cms_page(job)
                if changed: changed_routes.append(route)
        # navigation JSON for both, used by agent and by faithful mobile/site
        write_json_if_changed(PUBLIC / 'data' / 'nav.json', nav_tree, compact=True)
        # Homepage data for agent cards/local search
        docs_meta = [{'title': all_routes_meta[route]['title'], 'url': '/index.html',
                      'src': all_routes_meta[route]['src']}
                     for route in sorted(all_routes_meta)]
        write_json_if_changed(PUBLIC / 'data' / 'docs.json', docs_meta, compact=True)
        result['pages'] = {
            'authored_markdown': len(md_files), 'converted': len(to_render),
            'changed_routes': changed_routes, 'deleted_routes': deleted_routes,
            'seconds': round(time.perf_counter() - t0, 3),
        }

    if 'assets' in steps:
        t0 = time.perf_counter()
        copied = 0
        asset_sig = manifest.setdefault('assets', {})
        # copy upstream images, javascripts, stylesheets (binary reused by stat/hash)
        for folder in ('images', 'javascripts', 'stylesheets'):
            base = docs_root / folder
            if not base.exists():
                continue
            for p in sorted(base.rglob('*')):
                if not p.is_file():
                    continue
                rel = p.relative_to(docs_root).as_posix()
                st = p.stat()
                key = [st.st_size, st.st_mtime_ns]
                dst = PUBLIC / rel
                if asset_sig.get(rel) == key and dst.exists():
                    continue
                if write_bytes_if_changed(dst, p.read_bytes()):
                    copied += 1
                asset_sig[rel] = key
        # repo-owned assets
        for p in sorted((ROOT / 'assets').rglob('*')):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT / 'assets').as_posix()
            dst = PUBLIC / 'assets' / rel
            if write_bytes_if_changed(dst, p.read_bytes()):
                copied += 1
        result['assets'] = {'copied': copied, 'seconds': round(time.perf_counter() - t0, 3)}

    if 'search' in steps:
        t0 = time.perf_counter()
        cache_path = GEN / 'search-cache.json'
        cache = read_json(cache_path, {}) or {'entries': {}}
        entries = dict(cache.get('entries', {}))
        if (not force) and (PUBLIC / 'search-index.json').exists() and cache_path.exists() and not changed_routes:
            result['search'] = {'docs': len(entries), 'parsed': 0, 'skipped': True, 'seconds': round(time.perf_counter() - t0, 4)}
        else:
            if (not force) and changed_routes and (PUBLIC / 'search-index.json').exists():
                for route in deleted_routes:
                    entries.pop(route, None)
                for route in changed_routes:
                    rf = GEN / 'routes' / (route + '.json')
                    if not rf.exists():
                        entries.pop(route, None); continue
                    rec = read_json(rf)
                    entries[route] = make_entry(route, rec.get('title', route), rec.get('body', ''), rec.get('src_path', route + '.md'))
                parsed = len(changed_routes)
            else:
                entries = {}; parsed = 0
                for rf in sorted((GEN / 'routes').rglob('*.json')):
                    route = rf.relative_to(GEN / 'routes').with_suffix('').as_posix()
                    rec = read_json(rf)
                    entries[route] = make_entry(route, rec.get('title', route), rec.get('body', ''), rec.get('src_path', route + '.md'))
                    parsed += 1
            docs = sorted(entries.values(), key=lambda e: e['u'])
            write_json_if_changed(cache_path, {'entries': entries}, compact=True)
            write_text_if_changed(PUBLIC / 'search-index.json', json.dumps({'version': 1, 'docs': docs}, ensure_ascii=False, separators=(',', ':')))
            result['search'] = {'docs': len(docs), 'parsed': parsed, 'seconds': round(time.perf_counter() - t0, 3)}
    if 'track' in steps:
        t0 = time.perf_counter()
        tracked = [{'name': route, 'title': all_routes_meta[route]['title'],
                    'template': 'templates/guide.html'} for route in sorted(all_routes_meta)]
        # only rewrite when changed; Nift uses tracked registry
        write_json_if_changed(ROOT / '.nift' / 'tracked.json', {'tracked': tracked})
        result['track'] = {'tracked': len(tracked), 'seconds': round(time.perf_counter() - t0, 3)}

    if 'extras' in steps:
        t0 = time.perf_counter()
        # sitemap from canonical route set
        urls = []
        for route in sorted(all_routes_meta):
            src = all_routes_meta[route]['src']
            loc = 'https://cms-opendata-guide.web.cern.ch' + url_for_src(src)
            urls.append(f'<url><loc>{loc}</loc></url>')
        write_text_if_changed(PUBLIC / 'sitemap.xml',
                              '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(urls) + '</urlset>\n')
        # agent-friendly exports
        if MODE == 'agent':
            lines = ['# CMS Open Data Guide', '',
                     'Unofficial Nift migration of https://cms-opendata-guide.web.cern.ch/',
                     f'Upstream: https://github.com/cernopendata/cms-opendata-guide @ {SOURCE_NAV.get("commit", "")}', '',
                     '## Pages']
            for route in sorted(all_routes_meta):
                m = all_routes_meta[route]
                lines.append(f'- [{m["title"]}](https://cms-opendata-guide.web.cern.ch{url_for_src(m["src"])})')
            write_text_if_changed(PUBLIC / 'llms.txt', '\n'.join(lines) + '\n')
        result['extras'] = {'sitemap_urls': len(urls), 'seconds': round(time.perf_counter() - t0, 3)}

    prev['sig'] = signatures
    prev['hash'] = hashes
    prev['files'] = sorted(current_srcs)
    prev['routes'] = new_route_cache
    manifest['pages'] = prev
    save_manifest(ROOT, manifest)
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-dir', default=str(ROOT / 'source' / 'docs'))
    ap.add_argument('--stage', default='all')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    print(json.dumps(prepare(Path(args.source_dir), args.stage, args.force), indent=1))
