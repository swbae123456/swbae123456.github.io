#!/usr/bin/env python3
"""Generate 1200x630 social preview cards (og:image / twitter:image).

One card per page per language, drawn from real HTML in headless Chromium so the
type is crisp and matches the site (PretendardQS), with the tool's own 3-D icon.

    python3 tools/make_og.py            # writes img/og/*.png
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'img' / 'og'
FONT = REPO / 'fonts' / 'pretendard-qs.woff2'


def b64(path: Path) -> str:
    mime = {'.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
            '.woff2': 'font/woff2', '.jpg': 'image/jpeg'}[path.suffix]
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


CARDS = [
    # slug, lang, accent, icon, kicker, title, sub, chips
    dict(slug='home', lang='ko', accent='#ec2e16', icon='/jpsave-logo.png',
         kicker='JPSAVE.COM', title='일본 여행·쇼핑,<br>아는 만큼 아끼세요', sub=None,
         chips=['쇼핑 20종', '마운자로 11곳', '위스키 23곳', '포켓몬 23곳']),
    dict(slug='home', lang='en', accent='#ec2e16', icon='/jpsave-logo.png',
         kicker='JPSAVE.COM', title='Japan travel tools,<br>all in one place', sub=None,
         chips=['20 shopping picks', '11 clinics', '23 whisky', '23 cards'], chip_small=True),
    dict(slug='shopping', lang='ko', accent='#4338ca', icon='/img/icon-shopping-3d.webp',
         kicker='JPSAVE.COM · 쇼핑', title='일본 쇼핑,<br>어디서 사면 쌀까', sub='돈키호테·드럭스토어·다이소 인기 20종',
         chips=['20종 시세', '매장 18곳', '¥5,500 면세 계산']),
    dict(slug='shopping', lang='en', accent='#4338ca', icon='/img/icon-shopping-3d.webp',
         kicker='JPSAVE.COM · SHOPPING', title='Where to buy<br>in Japan', sub='20 drugstore & Don Quijote picks, priced',
         chips=['20 items', '18 shops', '¥5,500 tax-free']),
    dict(slug='whisky', lang='ko', accent='#b45309', icon='/img/icon-whisky-3d.webp',
         kicker='JPSAVE.COM · 위스키', title='일본 위스키,<br>얼마에 살 수 있나', sub='리쿼샵 23곳 · 야마자키·하쿠슈·히비키 시세',
         chips=['리쿼샵 23곳', '위스키 18종', '2L·$400 면세']),
    dict(slug='whisky', lang='en', accent='#b45309', icon='/img/icon-whisky-3d.webp',
         kicker='JPSAVE.COM · WHISKY', title='Japanese whisky,<br>priced shop by shop', sub='23 liquor shops · Yamazaki, Hakushu, Hibiki',
         chips=['23 shops', '18 whiskies', '2L / $400 limit']),
    dict(slug='pokemon', lang='ko', accent='#4338ca', icon='/pokemon-cards/icon-512.png',
         kicker='JPSAVE.COM · 포켓몬', title='포켓몬 카드,<br>사기 전에 시세부터', sub='일본 카드숍 23곳 · 팩별 시세 · PSA 10',
         chips=['카드숍 23곳', '3,750장 시세', 'PSA 10 비교']),
    dict(slug='pokemon', lang='en', accent='#4338ca', icon='/pokemon-cards/icon-512.png',
         kicker='JPSAVE.COM · POKÉMON', title='Check the price<br>before you buy', sub='23 card shops · set-by-set prices · PSA 10',
         chips=['23 shops', '3,750+ cards', 'PSA 10 vs raw']),
    dict(slug='guides', lang='ko', accent='#4338ca', icon='/jpsave-logo.png',
         kicker='JPSAVE.COM · 전체 가이드', title='도쿄·오사카·후쿠오카,<br>가이드 24페이지', sub='쇼핑·마운자로·위스키·포켓몬을 도시별로',
         chips=['도구 4', '도시 3', '매장·클리닉 70곳']),
    dict(slug='guides', lang='en', accent='#4338ca', icon='/jpsave-logo.png',
         kicker='JPSAVE.COM · ALL GUIDES', title='Tokyo · Osaka · Fukuoka,<br>24 guides in one place', sub='Shopping, mounjaro, whisky and Pokémon cards by city',
         chips=['4 tools', '3 cities', '70 places']),
    dict(slug='mounjaro', lang='ko', accent='#0f766e', icon='/icon-512.png',
         icon_path='img/icon-mounjaro-3d.webp', out='../japan-mounjaro-helper/img/og',
         kicker='JPSAVE.COM · 마운자로', title='일본 마운자로,<br>클리닉 11곳 가격 비교', sub='공개가 비교 · 예약 문구 · 기내 반입 체크',
         chips=['클리닉 11곳', '공개가 비교', '반입 체크리스트']),
    dict(slug='mounjaro', lang='en', accent='#0f766e', icon='/icon-512.png',
         icon_path='img/icon-mounjaro-3d.webp', out='../japan-mounjaro-helper/img/og',
         kicker='JPSAVE.COM · MOUNJARO', title='Mounjaro in Japan,<br>11 clinics compared', sub='Published prices · booking phrases · import checklist',
         chips=['11 clinics', 'real prices', 'import checklist']),
]

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:'PQ';src:url(__FONT__) format('woff2');font-weight:45 920;font-display:block}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1200px;height:630px;overflow:hidden;font-family:'PQ','Noto Sans CJK KR',sans-serif}
.card{position:relative;width:1200px;height:630px;display:flex;align-items:center;
  background:radial-gradient(120% 130% at 88% 8%, __ACCENT__22 0%, #101028 46%, #0b0b1c 100%)}
.card::before{content:'';position:absolute;inset:0;
  background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);
  background-size:60px 60px;mask-image:radial-gradient(80% 80% at 20% 50%,#000,transparent 78%)}
.bar{position:absolute;left:0;top:0;width:14px;height:100%;background:__ACCENT__}
.left{position:relative;z-index:2;width:790px;padding:0 0 0 76px}
.brand{display:flex;align-items:center;gap:13px;margin-bottom:34px}
.seal{width:52px;height:52px;border-radius:999px;overflow:hidden;background:#fff;flex:0 0 auto}
.seal img{width:100%;height:100%;object-fit:cover;display:block}
.kicker{font-size:21px;font-weight:800;letter-spacing:.16em;color:rgba(255,255,255,.62)}
h1{font-size:70px;line-height:1.15;font-weight:900;letter-spacing:-.035em;color:#fff}
.sub{margin-top:20px;font-size:29px;line-height:1.4;font-weight:700;color:rgba(255,255,255,.74);letter-spacing:-.02em}
.chips{display:flex;gap:12px;margin-top:34px;flex-wrap:wrap}
.chips.sm .chip{font-size:20px;padding:9px 17px}
.chip{font-size:23px;font-weight:800;letter-spacing:-.01em;color:#fff;padding:11px 22px;border-radius:999px;
  background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.20)}
.chip:first-child{background:__ACCENT__;border-color:__ACCENT__}
.right{position:relative;z-index:2;width:410px;display:flex;align-items:center;justify-content:center}
.tile{width:300px;height:300px;border-radius:64px;background:#fff;display:flex;align-items:center;justify-content:center;
  box-shadow:0 30px 80px rgba(0,0,0,.45),0 0 0 12px rgba(255,255,255,.06)}
.tile img{width:222px;height:222px;object-fit:contain}
.foot{position:absolute;left:76px;bottom:44px;z-index:2;font-size:21px;font-weight:700;color:rgba(255,255,255,.44);letter-spacing:-.01em}
</style></head><body>
<div class="card"><div class="bar"></div>
  <div class="left">
    <div class="brand"><span class="seal"><img src="__SEAL__"></span><span class="kicker">__KICKER__</span></div>
    <h1>__TITLE__</h1>
    __SUB__
    <div class="__CHIPCLS__">__CHIPS__</div>
  </div>
  <div class="right"><div class="tile"><img src="__ICON__"></div></div>
  <div class="foot">jpsave.com · __FOOT__</div>
</div></body></html>"""


def build(card: dict) -> str:
    icon = card['icon']
    icon_path = REPO / (card.get('icon_path') or icon.lstrip('/'))
    seal_path = REPO / 'jpsave-logo.png'
    if not seal_path.exists():
        seal_path = Path(card.get('seal_path') or seal_path)
    chips = ''.join(f'<span class="chip">{c}</span>' for c in card['chips'])
    chip_cls = 'chips sm' if card.get('chip_small') else 'chips'
    foot = '설치 없이 브라우저에서' if card['lang'] == 'ko' else 'free, no install'
    return (HTML.replace('__FONT__', b64(FONT))
                .replace('__ACCENT__', card['accent'])
                .replace('__KICKER__', card['kicker'])
                .replace('__TITLE__', card['title'])
                .replace('__SUB__', f'<p class="sub">{card["sub"]}</p>' if card['sub'] else '')
                .replace('__CHIPS__', chips)
                .replace('__CHIPCLS__', chip_cls)
                .replace('__SEAL__', b64(seal_path))
                .replace('__ICON__', b64(icon_path))
                .replace('__FOOT__', foot))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=1)
        for card in CARDS:
            page.set_content(build(card), wait_until='load')
            page.wait_for_timeout(220)
            out_dir = (REPO / card['out']).resolve() if card.get('out') else OUT
            out_dir.mkdir(parents=True, exist_ok=True)
            target = out_dir / f'{card["slug"]}-{card["lang"]}.png'
            page.screenshot(path=str(target), clip={'x': 0, 'y': 0, 'width': 1200, 'height': 630})
            made.append((str(target), target.stat().st_size))
        browser.close()
    print(json.dumps([{'file': f, 'kb': round(s / 1024, 1)} for f, s in made], ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
