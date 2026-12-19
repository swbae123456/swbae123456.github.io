"""포켓몬 시세 index.html 검사: JSON-LD/인라인 JS 문법(esprima) + 카드 가독성·이미지 로딩 패치 가드.

실행: python3 projects/swbae123456-github-io/pokemon-cards/test_index.py
"""
import json
import pathlib
import re
import sys

import esprima

HTML_PATH = pathlib.Path(__file__).with_name('index.html')
html = HTML_PATH.read_text(encoding='utf-8')

fails = []


def check(name, cond, detail=''):
    print(('  OK   ' if cond else '  FAIL ') + name + (' — ' + detail if detail else ''))
    if not cond:
        fails.append(name)


print('== 1. JSON-LD block ==')
m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
check('json-ld found', bool(m))
if m:
    try:
        json.loads(m.group(1))
        check('json-ld parses', True)
    except Exception as e:  # noqa: BLE001
        check('json-ld parses', False, str(e))

print('== 2. inline JS (esprima) ==')
# 페이지에는 맨 위 언어 라우터 <script> 와 본체 <script> 가 둘 다 있다 — 가장 긴(=본체) 블록을 검사한다.
blocks = re.findall(r'<script>(.*?)</script>', html, re.S)
js = max(blocks, key=len) if blocks else ''
check('inline script found', bool(js))
try:
    tree = esprima.parseScript(js, {'tolerant': False})
    check('esprima parseScript', True, 'statements=%d chars=%d' % (len(tree.body), len(js)))
except Exception as e:  # noqa: BLE001
    check('esprima parseScript', False, str(e))

print('== 3. card emphasis guard (CSS/markup) ==')
checks = {
    'thumb 64x90': re.search(r'\.thumb\{\s*width:64px;height:90px', html) is not None,
    'nm 15.5px clamp2': '.row .nm,.psa-row .nm{\n    font-size:15.5px' in html
    and '-webkit-line-clamp:2' in html,
    'meta 12.5px': '.row .meta,.psa-row .meta{font-size:12.5px' in html,
    'price 17.5px': '.row .px{margin:4px 0 0;font-size:17.5px' in html,
    'gain tint': '.row.gain{' in html and '#ecfdf5' in html and 'inset 4px 0 0 #10b981' in html,
    'lose tint': '.row.lose{' in html and '#fef2f2' in html and 'inset 4px 0 0 #ef4444' in html,
    'rank tint': '.row.rk{' in html and '#f5f7ff' in html,
    'top1-3 medals': all(('.row.rk.t%d{' % i) in html for i in (1, 2, 3)),
    'psa tint': 'linear-gradient(174deg,#f7f6ff' in html,
    'psa grid 64px': 'grid-template-columns:auto 64px minmax(0,1fr) auto' in html,
    'cmp raw/psa boxes': '.cmp .cell.psa{' in html and 'cell raw' in html and 'cell psa' in html,
    'row tone classes wired': "opts.tone ? ' ' + opts.tone" in html,
    'mover tone wired': "state.moverDir === 'down' ? 'lose' : 'gain'" in html,
    'rank tone wired': "tone: 'rk', topRank: true" in html,
    'thumb img 64x90 (rows)': html.count(', 64, 90)') >= 2,
    'bag thumb 38x54': ', 38, 54)' in html,
}

print('== 4. no stray old sizes ==')
checks2 = {
    'no 44x62 img attrs': 'width="44" height="62"' not in html,
    'no 44px psa grid': 'auto 44px minmax' not in html,
}

print('== 5. image loading speed patch ==')
perf = {
    'preconnect assets.tcgdex': '<link rel="preconnect" href="https://assets.tcgdex.net" crossorigin>' in html,
    'dns-prefetch assets.tcgdex': '<link rel="dns-prefetch" href="https://assets.tcgdex.net">' in html,
    'thumbImg helper': 'function thumbImg(' in html,
    'markThumb helper': 'function markThumb(' in html,
    'shimmer keyframes': '@keyframes thumbShimmer' in html
    and 'linear-gradient(100deg,#eef1f8 0%,#f8faff 42%,#eef1f8 84%)' in html,
    'shimmer clears when loaded': '.thumb.is-loaded{animation:none;' in html,
    'reduced-motion safe': 'prefers-reduced-motion:reduce){.thumb{animation:none}' in html,
    'decoding async in thumbImg': 'decoding="async" width="' in js,
    'movers first 6 eager': 'tone: tone, priority: i < 6 }' in js,
    'ranking first 6 eager': "topRank: true, priority: i < 6 }" in js,
    'psa first 6 eager': 'thumbImg(i < 6, c.img || IMG_PH, 64, 90)' in js,
    'rest stays lazy': "priority ? 'loading=\"eager\" fetchpriority=\"high\"' : 'loading=\"lazy\"'" in js,
    'eager rows call markThumb': js.count('markThumb(') >= 4,  # definition uses it once inside + 3 call sites
}
for k, v in list(checks.items()) + list(checks2.items()) + list(perf.items()):
    check(k, v)

print('== 6. promo tab (fx removed) ==')
EN_PATH = HTML_PATH.with_name('en') / 'index.html'
en_html = EN_PATH.read_text(encoding='utf-8')
try:
    en_m = re.search(r'<script type="application/ld\+json">(.*?)</script>', en_html, re.S)
    json.loads(en_m.group(1))
    en_ld_ok = True
except Exception:  # noqa: BLE001
    en_ld_ok = False
en_js_blocks = re.findall(r'<script>(.*?)</script>', en_html, re.S)
en_js = max(en_js_blocks, key=len) if en_js_blocks else ''
try:
    esprima.parseScript(en_js, {'tolerant': False})
    en_js_ok = True
except Exception:  # noqa: BLE001
    en_js_ok = False
promo = {
    'mid tab promo (ko)': 'data-tab="promo"' in html and 'aria-controls="panel-promo"' in html,
    'bottom tab promo (ko)': 'id="tab-promo"' in html and 'data-t="tabPromo"' in html,
    'panel-promo exists': 'id="panel-promo"' in html,
    'fx tab removed (ko)': 'data-tab="fx"' not in html and 'id="panel-fx"' not in html,
    'series toggle 3 buttons': all(('data-pseries="%s"' % s) in html for s in ('all', 'pokemon', 'onepiece')),
    'category chips (all/museum/book/store/collab)': all(c in js for c in ('promoCatMuseum', 'promoCatBook', 'promoCatStore', 'promoCatCollab')),
    'series badges PKM/OP': '<span class="pb op">OP</span>' in js and '<span class="pb pk">PKM</span>' in js,
    'status badges wired': all(k in js for k in ("promoStActive", "promoStUpcoming", "promoStEnding")) and '.pst.ending_soon{' in html,
    'promos.json fetch': 'function loadPromos(' in js and 'promos.json' in js,
    'promo render wired to tab': "if (tab === 'promo') renderPromo();" in js and "'promo', 'bag', 'shops'" in js,
    'fx handlers removed': 'fxTitle' not in js and 'fxFromSeg' not in js and 'renderFx();' not in js,
    'en promo tab + panel': 'data-tab="promo"' in en_html and 'id="panel-promo"' in en_html,
    'en fx removed': 'data-tab="fx"' not in en_html and 'id="panel-fx"' not in en_html,
    'en JSON-LD parses': en_ld_ok,
    'en inline JS parses': en_js_ok,
}
for name, cond in promo.items():
    check(name, cond)

print('== 7. promos.json ==')
PROMOS_PATH = HTML_PATH.with_name('promos.json')
check('promos.json exists', PROMOS_PATH.exists())
if PROMOS_PATH.exists():
    try:
        pj = json.loads(PROMOS_PATH.read_text(encoding='utf-8'))
        check('promos.json parses', True)
    except Exception as e:  # noqa: BLE001
        pj = None
        check('promos.json parses', False, str(e))
    if pj:
        items = pj.get('items') or []
        req = ['id', 'series', 'title_ko', 'title_en', 'card_name_ko', 'card_name_en', 'card_no', 'category',
               'status', 'how_ko', 'how_en', 'period', 'region_ko', 'region_en',
               'price_note_ko', 'price_note_en', 'url', 'source']
        check('updatedAt present', bool(pj.get('updatedAt')), str(pj.get('updatedAt')))
        check('items non-empty', len(items) > 0, 'n=%d' % len(items))
        check('all items have required fields', all(all(k in it for k in req) for it in items))
        check('series values', all(it.get('series') in ('pokemon', 'onepiece') for it in items))
        check('both series present', any(it['series'] == 'pokemon' for it in items) and any(it['series'] == 'onepiece' for it in items))
        check('category values', all(it.get('category') in ('museum', 'book', 'store', 'collab') for it in items))
        check('status values', all(it.get('status') in ('active', 'upcoming', 'ending_soon') for it in items))
        check('urls https', all(str(it.get('url', '')).startswith('https://') for it in items))
        check('unique ids', len({it['id'] for it in items}) == len(items))
        import datetime as _dt
        today = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).date().isoformat()
        check('no ended items', all(not it.get('end') or it['end'] >= today for it in items))

        print('== 8. promo images (img/images) ==')
        IMG_DIR = HTML_PATH.with_name('img') / 'promo'
        img_re = re.compile(r'^\./img/promo/[a-z0-9-]+_\d+\.webp$')
        check('every item has img key', all('img' in it for it in items))
        with_img = [it for it in items if it.get('img')]
        check('some items carry a promo image', len(with_img) >= max(1, len(items) // 2),
              '%d/%d items' % (len(with_img), len(items)))
        check('img is local ./img/promo/*.webp or null',
              all(it.get('img') is None or img_re.match(str(it['img'])) for it in items))
        check('images is optional local list',
              all(isinstance(it.get('images'), list) and all(img_re.match(str(p)) for p in it['images'])
                  for it in items if 'images' in it))
        check('img == images[0] when images present',
              all(it['img'] == it['images'][0] for it in items if it.get('images')))
        check('no external image urls in items',
              all(not re.match(r'^(https?:)?//', str(p)) for it in items
                  for p in ([it['img']] if it.get('img') else []) + list(it.get('images') or [])))
        missing = []
        for it in items:
            for p in ([it['img']] if it.get('img') else []) + list(it.get('images') or []):
                f = HTML_PATH.parent / p[2:]
                hd = f.with_name(f.stem + '-hd.webp')
                if not f.exists() or f.stat().st_size < 200:
                    missing.append(p)
                if not hd.exists() or hd.stat().st_size < 200:
                    missing.append(hd.name)
        check('all referenced promo files exist', not missing, ', '.join(missing[:5]))
        check('promo img dir populated', IMG_DIR.is_dir() and len(list(IMG_DIR.glob('*.webp'))) > 0,
              'files=%d' % (len(list(IMG_DIR.glob('*.webp'))) if IMG_DIR.is_dir() else 0))
        # 2026-12-19 확인: 이 이벤트는 공식 페이지에 카드 일러스트가 아직 없어 img=null 허용
        zoro = [it for it in items if it['id'] == 'op-jump-wt100-zoro']
        if zoro:
            check('op-jump-wt100-zoro has no image yet', zoro[0].get('img') is None)

        print('== 9. promo image UI ==')
        ui = {
            'promoSrc helper (ko)': 'function promoSrc(' in js,
            'promoShots helper (ko)': 'function promoShots(' in js,
            'renderPromo renders shots': 'promoShots(it) +' in js,
            'promo shot opens zoom lightbox': 'data-zoom data-zoom-high="' in js and "tgt.closest('[data-zoom]')" in js,
            'promo images lazy-loaded': 'loading="lazy" decoding="async"></button>' in js,
            'promo media css (ko)': '.promo-media{' in html and '.promo-shot{' in html and '.promo-shot img{' in html,
            'promo img not distorted': 'object-fit:contain' in html and 'max-height:340px' in html,
            'promo media dark mode': '.promo-shot{background:#1b2434' in html,
            'promo shots mobile grid (n1..n4)': all(('.promo-media.n%d{' % i) in html for i in (1, 2, 3, 4)),
            'en promoSrc/promoShots helpers': 'function promoSrc(' in en_js and 'function promoShots(' in en_js,
            'en renderPromo renders shots': 'promoShots(it) +' in en_js,
            'en promo media css': '.promo-media{' in en_html and '.promo-shot{' in en_html and '.promo-shot{background:#1b2434' in en_html,
            'en img path prefix /pokemon-cards/': "'/pokemon-cards/' : ''" in en_js,
        }
        for name, cond in ui.items():
            check(name, cond)

print()
if fails:
    print('FAILED: %d' % len(fails))
    sys.exit(1)
print('ALL PASSED')
