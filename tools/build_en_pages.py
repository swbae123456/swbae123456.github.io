#!/usr/bin/env python3
"""Build the English SEO pages (/en/) from the Korean source pages.

For every configured page this script:
  1. takes the Korean page (the single source of truth for markup + app logic),
  2. swaps the <head> metadata for an English block (title, description, canonical,
     hreflang, OG/Twitter, JSON-LD) and marks <html lang="en" data-page-lang="en">,
  3. rewrites relative asset paths to root-absolute ones so nothing 404s from /en/,
  4. pre-renders the page in headless Chromium at 390 px with the app in English, and
     saves the rendered DOM as the static English page — so crawlers get real English
     text and visitors see English on the first paint (no Korean flash).

Re-run after changing the Korean page:  python3 tools/build_en_pages.py
Requires: python3 with playwright (chromium installed).

This copy lives in swbae123456.github.io (4 pages). The same script ships in the
Japan-mounjaro-helper repo for that page.
"""
from __future__ import annotations

import functools
import html as html_lib
import http.server
import json
import posixpath
import re
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
ORIGIN = 'https://jpsave.com'
FAQ_EN_PATH = Path(__file__).resolve().parent / 'faq_en.json'


def load_en_faq(cfg):
    """English FAQ for the /en/ copy, kept in tools/faq_en.json so the Korean
    source pages stay Korean-only. Returns [{q, a(html)}] or None."""
    if cfg.get('faq') != 'qa':
        return None
    key = Path(cfg['ko']).parent.name
    data = json.loads(FAQ_EN_PATH.read_text(encoding='utf-8'))
    return data.get(key)


def plain_text(s: str) -> str:
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html_lib.unescape(s)).strip()


def en_faq_items_html(items) -> str:
    out = []
    for it in items:
        q = html_lib.escape(it['q'], quote=False)
        out.append('        <details class="qa-item">\n'
                   f'          <summary><span class="qa-qk">{q}</span></summary>\n'
                   f'          <div class="qa-a"><div class="qa-bk">{it["a"]}</div></div>\n'
                   '        </details>')
    return '\n'.join(out)


def replace_qa_body(html: str, items) -> str:
    """Swap the Korean FAQ body for the English-only items in the /en/ stage."""
    marker = '<div class="qa-body">'
    i = html.find(marker)
    if i < 0:
        return html
    start = i + len(marker)
    depth, j = 1, start
    while depth > 0:
        nxt_open = html.find('<div', j)
        nxt_close = html.find('</div>', j)
        if nxt_close < 0:
            break
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            j = nxt_open + 4
        else:
            depth -= 1
            j = nxt_close + 6
    body_end = j - 6
    return html[:start] + '\n' + en_faq_items_html(items) + '\n      ' + html[body_end:]

PAGES = [
    {
        'ko': 'index.html',
        'base': '',
        'slug': 'en',
        'title': 'Japan Travel Tools: Shopping, Mounjaro, Whisky, Cards, Luxury',
        'desc': ('Free Japan travel tools: shopping prices and tax-free math, mounjaro clinic '
                 'prices, whisky shops, Pokémon card shop prices, and luxury &amp; watch prices with a '
                 'customs calculator. No install.'),
        'og_title': 'jpsave.com — Japan shopping, mounjaro, whisky, Pokémon card &amp; luxury helpers',
        'og_desc': ('Five free Japan trip tools: shopping prices and tax-free math, mounjaro clinics, '
                    'whisky shops, Pokémon card shops, and luxury &amp; watch prices with a customs '
                    'calculator. No install.'),
        'tw_title': 'jpsave.com — five Japan travel helpers',
        'tw_desc': 'Japan shopping, mounjaro, whisky, Pokémon card shop and luxury &amp; watch helpers. Free information site.',
        'site_name': 'jpsave.com',
        'app_type': 'WebSite',
        'app_name': 'jpsave.com — Japan travel & shopping helpers',
        'app_alt': '일본 여행·쇼핑 절약 도우미',
        'app_desc': ('A free information site that collects the prices, shop locations, tax-free rules and '
                     'import notes needed for shopping, mounjaro, whisky, Pokémon cards and luxury & watches in Japan.'),
        'og_image': '/img/og/home-en.png',
        'og_image_alt': 'jpsave.com — Japan travel tools: shopping, mounjaro, whisky, Pokémon cards, luxury &amp; watches',
        'itemlist': {
            'name': 'Japan travel helpers on jpsave.com',
            'items': [
                ('Japan shopping visit helper', '/shopping/en/'),
                ('Japan mounjaro visit helper', '/Japan-mounjaro-helper/en/'),
                ('Japan whisky shop visit helper', '/whisky/en/'),
                ('Japan Pokémon card shop visit helper', '/pokemon-cards/en/'),
                ('Japan Luxury & Watch Saver', '/luxury/en/'),
            ],
        },
        'alt_fixes': {
            '일본 쇼핑 절약 도우미 아이콘 — 할인 태그와 엔화 동전이 달린 장바구니': 'Japan shopping visit helper icon — basket with discount tag and yen coin',
            '일본 마운자로 절약 도우미 아이콘 — 마운자로 펜과 초록 플러스': 'Japan mounjaro visit helper icon — mounjaro pen and green plus',
            '일본 위스키 절약 도우미 아이콘 — 얼음 든 위스키 잔과 오크통': 'Japan whisky shop visit helper icon — whisky glass with ice and oak barrel',
            '포켓몬 카드샵 절약 도우미 아이콘 — 몬스터볼': 'Pokémon card shop visit helper icon — Poké Ball',
            '일본 명품·패션·시계 절약 도우미 아이콘 — 손목시계': 'Japan Luxury &amp; Watch Saver icon — wristwatch',
        },
        'faq': None,
        'ready': "document.documentElement.lang === 'en'",
    },
    {
        'ko': 'shopping/index.html',
        'base': 'shopping',
        'slug': 'en',
        'title': 'Japan Shopping Helper — Prices, Shops, Airport Duty-Free',
        'desc': ('20 drugstore and Don Quijote items with Japan vs Korean prices, the cheapest shop for '
                 'each, 18 shops with hours, 29 Narita and Haneda airport duty-free items, and the ¥5,500 tax-free calculator.'),
        'og_title': 'Japan Shopping Visit Helper — 20 items, airport duty-free, tax-free calculator',
        'og_desc': ('Japan prices vs Korean prices for 20 drugstore and Don Quijote items, the cheapest '
                    'shop for each, 18 shops with hours, 29 Narita/Haneda airport duty-free items, and the ¥5,500 tax-free calculator.'),
        'tw_title': 'Japan Shopping Visit Helper — 20 items, airport duty-free, tax-free math',
        'tw_desc': '20 items with Japan and Korean prices · 29 Narita and Haneda airport duty-free items · 18 shops · ¥5,500 tax-free calculator.',
        'site_name': 'Japan Shopping Visit Helper',
        'app_type': 'WebApplication',
        'app_name': 'Japan Shopping Visit Helper',
        'app_alt': '일본 쇼핑 절약 도우미',
        'app_desc': ('Opening hours and tax-free status for 18 drugstores and Don Quijote shops in Tokyo, '
                     'Osaka and Fukuoka, Japan and Korean prices for 20 popular shopping items, the cheapest '
                     'shop for each item, 29 Narita and Haneda airport duty-free products across snacks, '
                     'liquor, beauty and tech, and the ¥5,500 tax-free / coupon calculation on one screen.'),
        'og_image': '/img/og/shopping-en.png',
        'og_image_alt': 'Japan Shopping Visit Helper — where to buy in Japan',
        'breadcrumb': [
            ('jpsave.com', 'https://jpsave.com/'),
            ('Japan shopping visit helper', 'https://jpsave.com/shopping/en/'),
        ],
        'itemlist': {
            'name': 'Japan shopping helper — comparison topics',
            'items': [
                ('20 popular items, Japan vs Korean prices', '?tab=items'),
                ('Narita and Haneda airport duty-free — 29 items', '?tab=duty-free'),
                ('¥5,500 tax-free line and coupon calculator', '?tab=calc'),
                ('18 drugstore and Don Quijote shops with hours', '?tab=shops'),
                ('Where to stay on a shopping trip', '?tab=hotels'),
            ],
        },
        'faq': 'qa',
        'ready': "document.querySelectorAll('#itemRows > *').length > 5",
    },
    {
        'ko': 'whisky/index.html',
        'base': 'whisky',
        'slug': 'en',
        'title': 'Japan Whisky Helper — 23 Shops, 24 Bottles, Duty-Free Math',
        'desc': ('23 whisky shops in Tokyo, Osaka and Fukuoka with hours and walk time, 24 bottles '
                 '(18 Japanese whiskies + 6 imported) priced against Korea, and the 2 L / US$400 duty-free calculator.'),
        'og_title': 'Japan Whisky Shop Visit Helper — 23 shops, 24 bottles, duty-free calculator',
        'og_desc': ('23 whisky shops with hours and walk time, 24 bottles (18 Japanese, 6 imported) with Japan '
                    'and Korean prices, and the 2 L / US$400 duty-free calculator.'),
        'tw_title': 'Japan Whisky Shop Visit Helper — 23 shops, 24 bottles',
        'tw_desc': '23 liquor shops in Tokyo, Osaka and Fukuoka · 24 bottles: 18 Japanese + 6 imported · 2 L / US$400 duty-free calculator.',
        'site_name': 'Japan Whisky Shop Visit Helper',
        'app_type': 'WebApplication',
        'app_name': 'Japan Whisky Shop Visit Helper',
        'app_alt': '일본 위스키 절약 도우미',
        'app_desc': ('Opening hours and walk time from the station for 23 whisky and liquor shops in Tokyo, '
                     'Osaka and Fukuoka, Japan and Korean prices for 24 bottles (18 Japanese whiskies and 6 imported), and the 2 L / '
                     'US$400 duty-free allowance with an excess-tax calculator.'),
        'og_image': '/img/og/whisky-en.png',
        'og_image_alt': 'Japan Whisky Shop Visit Helper — Japanese whisky, priced shop by shop',
        'breadcrumb': [
            ('jpsave.com', 'https://jpsave.com/'),
            ('Japan whisky shop visit helper', 'https://jpsave.com/whisky/en/'),
        ],
        'itemlist': {
            'name': 'Japan whisky helper — comparison topics',
            'items': [
                ('24 bottles (18 Japanese + 6 imported), Japan vs Korean prices', '?tab=prices'),
                ('23 liquor shops with hours and walk time', '?tab=shops'),
                ('2 L / US$400 duty-free and excess-tax calculator', '?tab=tax'),
                ('Trip prep and carry-on rules', '?tab=prep'),
            ],
        },
        'faq': 'qa',
        'ready': "document.querySelectorAll('#priceRows > *').length > 5",
    },
    {
        'ko': 'pokemon-cards/index.html',
        'base': 'pokemon-cards',
        'slug': 'en',
        'title': 'Japan Pokémon Card Shop Helper — Prices, PSA 10',
        'desc': ('23 Pokémon card shops with hours and original-pack stock, prices for 3,793 cards by '
                 'set, PSA 10 vs raw, and a JPY/KRW/USD converter.'),
        'og_title': 'Japan Pokémon Card Shop Helper — 23 shops, set prices, PSA 10',
        'og_desc': ('23 card shops with location and hours, 3,793 card prices by set, PSA 10 vs raw, '
                    'recent movers and a currency converter.'),
        'tw_title': 'Pokémon Card Shop Helper — 23 shops in Japan, set prices',
        'tw_desc': '23 Pokémon card shops in Japan · prices for 28 sets and 3,793 cards · PSA 10 vs raw · JPY/KRW/USD.',
        'site_name': 'Japan Pokémon Card Shop Visit Helper',
        'app_type': 'WebApplication',
        'app_name': 'Japan Pokémon Card Shop Visit Helper',
        'app_alt': '포켓몬 카드샵 절약 도우미',
        'app_desc': ('Locations, hours and original-pack stock for 23 Pokémon card shops in Tokyo, Osaka, '
                     'Fukuoka and Nagoya, set-by-set prices for 3,793 cards, PSA 10 against raw prices and '
                     'a JPY/KRW/USD converter.'),
        'og_image': '/img/og/pokemon-en.png',
        'og_image_alt': 'Japan Pokémon Card Shop Helper — check the price before you buy',
        'breadcrumb': [
            ('jpsave.com', 'https://jpsave.com/'),
            ('Japan Pokémon card shop visit helper', 'https://jpsave.com/pokemon-cards/en/'),
        ],
        'itemlist': {
            'name': 'Japan Pokémon card shop helper — comparison topics',
            'items': [
                ('3,793 card prices by set, with a ranking', '?tab=rank'),
                ('23 card shops with locations and hours', '?tab=shops'),
                ('PSA 10 against raw prices', '?tab=psa'),
                ('JPY / KRW / USD converter', '?tab=fx'),
            ],
        },
        'faq': 'qa',
        # 지연 렌더(2026-12-07) 이후: 탭을 차례로 열어 각 패널을 채운 뒤 카드숍 탭으로 돌아와 야 사진을 뜼는다.
        # 그래야 EN 정적 HTML 에도 급등락·랭킹·PSA·환율·보관함 마크업이 그대로 남는다(기존과 동일한 SSR 양).
        'ready': "document.querySelectorAll('#rankRows > *').length > 3",
        'build_query': '?tab=rank',
        'pre': ['.tab[data-tab="rank"]', '.tab[data-tab="movers"]', '.tab[data-tab="psa"]',
                '.tab[data-tab="promo"]', '.tab[data-tab="bag"]', '.tab[data-tab="shops"]'],
    },
]


# ---------------------------------------------------------------- helpers
def absolutize(value: str, base: str) -> str:
    """Turn a relative URL on a page at /<base>/ into a root-absolute path."""
    v = value.strip()
    if not v or v.startswith(('#', '/', 'http:', 'https:', '//', 'data:', 'mailto:', 'tel:', 'javascript:')):
        return value
    if any(t in v for t in ("' +", "+ '", "${", "<", ">", " ")):
        return value  # template / JS expression, handled separately
    root = '/' + (base + '/' if base else '')
    return posixpath.normpath(posixpath.join(root, v))


ATTR_RE = re.compile(r'(?P<pre>\b(?:href|src|data-zoom)=")(?P<val>[^"]*)(?P<post>")')
CSS_URL_RE = re.compile(r'url\((?P<q>["\']?)(?P<val>[^)"\']+)(?P=q)\)')


def rewrite_urls(html: str, base: str) -> str:
    def attr(m):
        return m.group('pre') + absolutize(m.group('val'), base) + m.group('post')

    def css(m):
        return 'url(' + m.group('q') + absolutize(m.group('val'), base) + m.group('q') + ')'

    html = ATTR_RE.sub(attr, html)
    html = CSS_URL_RE.sub(css, html)
    # relative paths built inside JS strings
    if base:
        html = html.replace('"img/', '"' + '/' + base + '/img/')
        html = html.replace("'img/", "'" + '/' + base + '/img/')
    html = html.replace("fetch('cards.json'", "fetch('/pokemon-cards/cards.json'")
    html = html.replace("fetch('./clinics.json'", "fetch('/Japan-mounjaro-helper/clinics.json'")
    html = html.replace("register('./sw.js')", "register('/Japan-mounjaro-helper/sw.js')")
    return html


def split_doc(html: str):
    m = re.search(r'<head>(.*?)</head>', html, re.S)
    if not m:
        raise SystemExit('no <head> found')
    head = m.group(1)
    rest = html[m.end():]
    bm = re.search(r'<body([^>]*)>(.*)</body>', rest, re.S)
    if not bm:
        raise SystemExit('no <body> found')
    return head, bm.group(1), bm.group(2)


def keep_head_lines(head: str):
    """Head lines worth keeping: charset, viewport, verification, theme, icons, preloads."""
    out, skip_ld, skip_router = [], False, False
    for line in head.split('\n'):
        s = line.strip()
        if skip_router:
            if '<!-- /lang-router -->' in s:
                skip_router = False
            continue
        if '<!-- lang-router' in s:
            skip_router = True
            continue
        if skip_ld:
            if '</script>' in s:
                skip_ld = False
            continue
        if s.startswith('<script type="application/ld+json">'):
            if '</script>' not in s:
                skip_ld = True
            continue
        if re.match(r'<title>', s):
            continue
        if re.match(r'<meta name="description"', s):
            continue
        if re.match(r'<link rel="canonical"', s):
            continue
        if re.match(r'<link rel="alternate" hreflang=', s):
            continue
        if re.match(r'<meta (property|name)="(og|twitter):', s):
            continue
        out.append(line)
    return out


def en_head(cfg) -> str:
    ko_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '')
    en_url = ko_url + cfg['slug'] + '/'
    img_url = ORIGIN + cfg['og_image'] if cfg['og_image'].startswith('/') else cfg['og_image']
    ko_lines = keep_head_lines(cfg['_head'])
    # drop the router script block that sits in the Korean head
    ko_lines = [ln for ln in ko_lines if 'lang-router' not in ln]
    block = f"""<title>{cfg['title']}</title>
<meta name="description" content="{cfg['desc']}">
<link rel="canonical" href="{en_url}">
<link rel="alternate" hreflang="ko" href="{ko_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{ko_url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{cfg['site_name']}">
<meta property="og:title" content="{cfg['og_title']}">
<meta property="og:description" content="{cfg['og_desc']}">
<meta property="og:url" content="{en_url}">
<meta property="og:locale" content="en_US">
<meta property="og:locale:alternate" content="ko_KR">
<meta property="og:image" content="{img_url}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{cfg['og_image_alt']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{cfg['tw_title']}">
<meta name="twitter:description" content="{cfg['tw_desc']}">
<meta name="twitter:image" content="{img_url}">
<meta name="twitter:image:alt" content="{cfg['og_image_alt']}">
<script type="application/ld+json">__LDJSON__</script>"""
    # insert the English block right after the viewport line, then the rest
    lines, inserted = [], False
    for ln in ko_lines:
        lines.append(ln)
        if not inserted and 'name="viewport"' in ln:
            lines.append(block)
            inserted = True
    if not inserted:
        lines.insert(0, block)
    return '\n'.join(lines)


def build_ldjson(cfg, en_url: str, faq) -> str:
    ko_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '')
    graph = [{
        '@type': cfg['app_type'],
        '@id': en_url + ('#website' if cfg['app_type'] == 'WebSite' else '#webapp'),
        'url': en_url,
        'name': cfg['app_name'],
        'alternateName': cfg['app_alt'],
        'description': cfg['app_desc'],
        'inLanguage': ['en', 'ko'],
        'isAccessibleForFree': True,
    }]
    if cfg['app_type'] == 'WebSite':
        graph[0]['publisher'] = {
            '@type': 'Organization', '@id': ORIGIN + '/#org', 'name': 'jpsave.com',
            'url': ORIGIN + '/', 'logo': ORIGIN + '/jpsave-logo.png',
            'sameAs': 'https://github.com/swbae123456/swbae123456.github.io',
        }
    else:
        graph[0].update({
            'applicationCategory': cfg.get('app_category', 'UtilitiesApplication'),
            'operatingSystem': 'Any (web browser)',
            'browserRequirements': 'Requires JavaScript',
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'KRW'},
        })
    if faq:
        graph.append({
            '@type': 'FAQPage',
            '@id': en_url + '#faq',
            'inLanguage': 'en',
            'mainEntity': [{
                '@type': 'Question',
                'name': q['q'],
                'acceptedAnswer': {'@type': 'Answer', 'text': q['a']},
            } for q in faq],
        })
    crumb = cfg.get('breadcrumb')
    if crumb:
        graph.append({
            '@type': 'BreadcrumbList',
            '@id': en_url + '#breadcrumb',
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': _ld_url(u, en_url)}
                for i, (n, u) in enumerate(crumb)
            ],
        })
    ilist = cfg.get('itemlist')
    if ilist:
        graph.append({
            '@type': 'ItemList',
            '@id': en_url + '#compare',
            'name': ilist['name'],
            'numberOfItems': len(ilist['items']),
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'name': n, 'url': _ld_url(u, en_url)}
                for i, (n, u) in enumerate(ilist['items'])
            ],
        })
    data = {'@context': 'https://schema.org', '@graph': graph}
    return json.dumps(data, ensure_ascii=False, indent=2)


def _ld_url(u: str, en_url: str) -> str:
    """Fully-qualified URL for a structured-data entry: '?tab=x' follows the page itself."""
    if u.startswith('?'):
        return en_url + u
    if u.startswith('http'):
        return u
    return ORIGIN + u


FAQ_JS = r"""
(kind) => {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const out = [];
  if (kind === 'qa') {
    document.querySelectorAll('details.qa-item').forEach((d) => {
      const q = d.querySelector('.qa-qe'), a = d.querySelector('.qa-be');
      if (q && a) out.push({ q: clean(q.textContent), a: clean(a.textContent) });
    });
  } else if (kind === 'jmh') {
    document.querySelectorAll('#faqList details').forEach((d) => {
      const s = d.querySelector('summary'), b = d.querySelector('.faq-body');
      if (!s || !b) return;
      const c = s.cloneNode(true);
      c.querySelectorAll('.idx,.chev').forEach((x) => x.remove());
      out.push({ q: clean(c.textContent), a: clean(b.textContent) });
    });
  }
  return out;
}
"""


def serve(root: Path):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    httpd, port = serve(REPO)
    print('serving', REPO, 'on', port)
    problems = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for cfg in PAGES:
                if only and only not in cfg['ko']:
                    continue
                ko_path = REPO / cfg['ko']
                ko_html = ko_path.read_text(encoding='utf-8')
                head, body_attrs, _ = split_doc(ko_html)
                cfg['_head'] = head
                en_path = ko_path.parent / cfg['slug'] / 'index.html'
                en_path.parent.mkdir(parents=True, exist_ok=True)

                # stage: Korean body + English head, so the app runs in English at the real URL.
                # The English FAQ comes from tools/faq_en.json; the Korean FAQ body is swapped out.
                en_faq = load_en_faq(cfg)
                stage_body = KO_BODY(ko_html)
                if en_faq is not None:
                    stage_body = replace_qa_body(stage_body, en_faq)
                stage = ('<!DOCTYPE html>\n<html lang="en" data-page-lang="en">\n<head>\n'
                         + en_head(cfg) + '\n</head>\n<body' + body_attrs + '>'
                         + stage_body + '</body>\n</html>\n')
                en_path.write_text(rewrite_urls(stage, cfg['base']), encoding='utf-8')

                ctx = browser.new_context(viewport={'width': 390, 'height': 844},
                                          device_scale_factor=2, is_mobile=True, has_touch=True,
                                          locale='en-US', timezone_id='Asia/Seoul')
                # 도중에 광고 스크립트가 숨김 <ins>·iframe을 DOM에 주입해 정적 HTML에 남지 않도록 차단
                ctx.route(re.compile(r'googlesyndication\.com|doubleclick\.net|googletagservices\.com|googleadservices\.com'),
                          lambda route: route.abort())
                page = ctx.new_page()
                errs = []
                page.on('console', lambda m, e=errs: e.append(m.text) if m.type == 'error' else None)
                page.on('pageerror', lambda ex, e=errs: e.append('pageerror: ' + str(ex)))
                url = f'http://127.0.0.1:{port}/{cfg["base"] + "/" if cfg["base"] else ""}{cfg["slug"]}/' + cfg.get('build_query', '')
                page.goto(url, wait_until='load', timeout=45000)
                page.wait_for_function(cfg['ready'], timeout=20000)
                for sel in cfg.get('pre', []):
                    page.click(sel)
                    page.wait_for_timeout(500)
                page.wait_for_timeout(600)
                if en_faq is not None:
                    faq = [{'q': it['q'], 'a': plain_text(it['a'])} for it in en_faq]
                else:
                    faq = page.evaluate(FAQ_JS, cfg['faq']) if cfg['faq'] else []
                en_url = ORIGIN + '/' + (cfg['base'] + '/' if cfg['base'] else '') + cfg['slug'] + '/'
                body_html = page.evaluate('document.body.innerHTML')
                attrs = page.evaluate(
                    "Array.from(document.body.attributes).map(a => a.name + '=\"' + a.value + '\"').join(' ')")
                ctx.close()

                page_html = ('<!DOCTYPE html>\n<html lang="en" data-page-lang="en">\n<head>\n'
                             + en_head(cfg).replace('__LDJSON__', build_ldjson(cfg, en_url, faq))
                             + '\n</head>\n<body ' + attrs + '>' + body_html + '</body>\n</html>\n')
                page_html = rewrite_urls(page_html, cfg['base'])
                for ko_alt, en_alt in cfg.get('alt_fixes', {}).items():
                    page_html = page_html.replace(f'alt="{ko_alt}"', f'alt="{en_alt}"')
                en_path.write_text(page_html, encoding='utf-8')
                size = en_path.stat().st_size
                print(f'built {en_path.relative_to(REPO)}  {size/1024:.0f} KB  faq={len(faq)}  '
                      f'console_errors={len(errs)}')
                if errs:
                    problems.append((cfg['ko'], errs[:5]))
            browser.close()
    finally:
        httpd.shutdown()

    if problems:
        print('\n!! console errors during pre-render:')
        for ko, errs in problems:
            print(' ', ko, errs)
        return 1
    print('\nOK')
    return 0


def KO_BODY(html: str) -> str:
    return re.search(r'<body([^>]*)>(.*)</body>', html, re.S).group(2)


if __name__ == '__main__':
    sys.exit(main())
