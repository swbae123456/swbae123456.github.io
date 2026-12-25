#!/usr/bin/env python3
"""Build /guides/ and /guides/en/ — one index page for every city guide.

The four tools (shopping, mounjaro, whisky, Pokémon cards) each ship a guide for
Tokyo, Osaka and Fukuoka in Korean and English: 24 pages. This script reads the
same app data that tools/make_city_pages.py reads (nothing new is invented) and
writes two static pages that list all 24 guides by tool and by city, with the
numbers each guide actually contains.

    python3 tools/make_guides_index.py

Needs the clinics.json of the Japan-mounjaro-helper repo, normally checked out
next to this one. Override the location with JMH_DIR.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'tools'))

import make_city_pages as mcp  # noqa: E402  (the app data loaders live here)

ORIGIN = 'https://jpsave.com'
TODAY = '2026-12-26'

CITIES = [
    ('tokyo', '도쿄', 'Tokyo'),
    ('osaka', '오사카', 'Osaka'),
    ('fukuoka', '후쿠오카', 'Fukuoka'),
]

TOOLS = [
    dict(key='shopping', ico='🛒', ko='일본 쇼핑 절약 도우미', en='Japan shopping visit helper',
         app='/shopping/', icon='/img/icon-shopping-3d.webp', short_ko='쇼핑', short_en='Shopping',
         sub_ko='인기템 20종 가격 · 매장별 최저가 · ¥5,500 면세 계산',
         sub_en='20 items priced · cheapest shop for each · ¥5,500 tax-free maths'),
    dict(key='jmh', ico='💉', ko='일본 마운자로 절약 도우미', en='Japan mounjaro visit helper',
         app='/Japan-mounjaro-helper/', icon='/img/icon-mounjaro-3d.webp',
         short_ko='마운자로', short_en='Mounjaro',
         sub_ko='클리닉 공개가 비교 · 진찰료 · 기내 반입 체크',
         sub_en='published clinic prices · consultation fees · carry-on check'),
    dict(key='whisky', ico='🥃', ko='일본 위스키 절약 도우미', en='Japan whisky shop visit helper',
         app='/whisky/', icon='/img/icon-whisky-3d.webp', short_ko='위스키', short_en='Whisky',
         sub_ko='리쿼샵 23곳 · 일본 위스키 18종·수입 6종 총 24종 시세 · 2L·US$400 면세',
         sub_en='23 liquor shops · 24 bottles (18 Japanese + 6 imported) · 2 L / US$400'),
    dict(key='pokemon-cards', ico='🃏', ko='포켓몬 카드샵 절약 도우미', en='Pokémon card shop visit helper',
         app='/pokemon-cards/', icon='/pokemon-cards/icon.svg', short_ko='포켓몬', short_en='Cards',
         sub_ko='카드숍 위치·영업시간 · PSA 10 시세 · 오리파',
         sub_en='card shop locations and hours · PSA 10 prices · sealed packs'),
]


ARTICLES = [
    dict(cat_ko='면세·통관', cat_en='Tax-free & customs', items=[
        ('tax-free', '일본 쇼핑 면세 완벽 가이드', '2026-11-01 리펀드 조건·계산·출국 절차'),
        ('airport-duty-free', '나리타·하네다 공항 면세점 활용법', '사전예약 5곳·시내 매장과 가격 비교'),
        ('korea-customs-guide', '한국 귀국 세관 통관 가이드', '800달러·술·담배·향수·신고·가산세'),
        ('mounjaro-customs', '일본 의약품·마운자로 한국 반입 체크리스트', '6병·3개월분·영문 처방전·기내 반입'),
    ]),
    dict(cat_ko='쇼핑', cat_en='Shopping', items=[
        ('drugstore-coupons', '일본 드럭스토어 할인·쿠폰 실전 전략', '6개 체인 공식 쿠폰 비교·계산 예시'),
    ]),
    dict(cat_ko='위스키', cat_en='Whisky', items=[
        ('whisky-import-tax', '일본 위스키 구매 & 한국 반입 세금 계산', '2L·US$400 면세 한도와 초과 세액 예시'),
        ('whisky-city-guide', '도쿄·오사카·후쿠오카 위스키 성지 비교', '23곳을 도시별·용도별로'),
    ]),
    dict(cat_ko='포켓몬 카드', cat_en='Pokémon cards', items=[
        ('pokemon-cards-guide', '포켓몬·원피스 카드 일본 구매 & 한국 시세 비교', '공인 매장·PSA 등급·면세'),
    ]),
    dict(cat_ko='교통·숙소·환율', cat_en='Transport, stays & FX', items=[
        ('transport-esim', '일본 여행 교통·통신 절약 체크리스트', 'eSIM vs 로밍, 스카이라이너·모노레일 요금'),
        ('hotel-hidden-costs', '일본 숙소 숨은 비용 줄이기', '숙박세·입욕세·체크인·수하물 보관'),
        ('yen-exchange', '엔화 환율 변동 시 실구매가 계산법', '트래블카드·환전 우대·해외결제 수수료'),
    ]),
    dict(cat_ko='도시 동선', cat_en='City routes', items=[
        ('tokyo-shopping-route', '도쿄 쇼핑·위스키·카드 실전 동선', '우에노·아키하바라·긴자·신주쿠'),
        ('osaka-fukuoka-route', '오사카·후쿠오카 쇼핑·위스키·카드 동선', '난바·심사이바시·텐진·하카타'),
    ]),
]

ARTICLE_CSS = (
    ".arts{margin-top:24px}"
    ".arts h3.sec{display:flex;align-items:baseline;gap:7px;margin:0 2px 9px;font-size:16px;letter-spacing:-.035em;font-weight:800}"
    ".arts h3.sec small{font-size:11px;font-weight:700;color:var(--muted);letter-spacing:-.01em}"
    ".art-cat{margin-top:11px}"
    ".art-cat b{display:block;margin:0 2px 6px;font-size:12px;font-weight:800;color:var(--muted);letter-spacing:.02em}"
    ".art-list{display:grid;grid-template-columns:minmax(0,1fr);gap:7px}"
    ".art{display:block;background:#fff;border:2px solid #c9a24d;border-radius:14px;padding:11px 13px;box-shadow:0 2px 12px rgba(201,162,77,.16);text-decoration:none;min-width:0}"
    ".art b{display:block;font-size:13.5px;font-weight:800;letter-spacing:-.03em;line-height:1.35;color:var(--ink)}"
    ".art span{display:block;margin-top:3px;font-size:11.5px;font-weight:600;color:var(--muted);line-height:1.45}"
)


def articles_section(lang: str) -> str:
    if lang != 'ko':
        rows = ''.join(
            f'<a class="art" href="/guides/{slug}/"><b>{esc(t)}</b></a>'
            for cat in ARTICLES for slug, t, _ in cat['items'])
        return ('<section class="arts" id="articles">\n'
                '<style>' + ARTICLE_CSS + '</style>\n'
                '  <h3 class="sec">In-depth guides <small>· 13 Korean articles on tax-free, coupons, customs, whisky, cards, transport, stays and FX</small></h3>\n'
                '  <div class="art-list">' + rows + '</div>\n'
                '  <p class="points">These in-depth guides are written in Korean.</p>\n'
                '</section>\n')
    blocks = []
    for cat in ARTICLES:
        rows = ''.join(
            f'<a class="art" href="/guides/{slug}/"><b>{esc(t)}</b><span>{esc(d)}</span></a>'
            for slug, t, d in cat['items'])
        blocks.append(f'<div class="art-cat"><b>{esc(cat["cat_ko"])}</b><div class="art-list">{rows}</div></div>')
    return ('<section class="arts" id="articles">\n'
            '<style>' + ARTICLE_CSS + '</style>\n'
            '  <h3 class="sec">심화 가이드 13편 <small>· 면세·통관·쇼핑·위스키·카드·교통·숙소·환율</small></h3>\n'
            + '\n'.join(blocks) + '\n'
            '  <p class="points">2026-12-22 기준 확인 · 각 가이드 하단에 공식 출처와 확인 날짜를 적었습니다.</p>\n'
            '</section>\n')


def esc(v) -> str:
    return html.escape(str(v), quote=True)


# ---------------------------------------------------------------- data in ---
def load_jmh():
    cands = []
    env = os.environ.get('JMH_DIR')
    if env:
        cands.append(Path(env))
    cands += [REPO.parent / 'japan-mounjaro-helper', REPO.parent.parent / 'japan-mounjaro-helper']
    for c in cands:
        p = c / 'clinics.json'
        if p.exists():
            return json.loads(p.read_text('utf-8'))
    raise SystemExit('clinics.json not found — check out Japan-mounjaro-helper next to this repo '
                     'or set JMH_DIR')


def station_ko(st: str) -> str:
    name = mcp.STATION_KO.get(st, st)
    return name[:-1] if name.endswith('역') and len(name) > 1 else name


def uniq(items):
    out, seen = [], set()
    for i in items:
        k = i.strip()
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return out


def area_line(items, limit=4, more='외 {}') -> str:
    items = uniq(items)
    if not items:
        return ''
    head = ' · '.join(items[:limit])
    return head + (' ' + more.format(len(items) - limit) if len(items) > limit else '')


def yen(n) -> str:
    return '¥' + format(int(n), ',')


def stations_of(rows, key='st'):
    out, seen = [], set()
    for s in rows:
        k = station_ko(s[key])
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def stations_en(rows):
    out = []
    for s in rows:
        k = s.get('stEn', '').replace(' St.', '').strip()
        if k:
            out.append(k)
    return uniq(out)


def build_data():
    w_shops, _w_prices, _w_rate, _w_date = mcp.load_whisky()
    p_shops, _p_cards = mcp.load_pokemon()
    s_shops, _s_items, _s_hotels, _s_rules, _s_preps, _s_rate, _s_date = mcp.load_shopping()
    clinics = load_jmh()['clinics']

    data = {'_snap': _p_cards.get('meta', {}).get('snapshot', TODAY),
            '_jmh_total': len(clinics), '_pk_total': len(p_shops)}
    for slug, ko, en in CITIES:
        rows = [s for s in s_shops if s['city'] == ko]
        sts = stations_of(rows)
        data[('shopping', slug)] = dict(
            n=len(rows),
            figs=[('면세', 'Tax-free', f'{sum(1 for s in rows if s["tf"])}곳', str(sum(1 for s in rows if s["tf"]))),
                  ('최단 도보', 'Walk', f'{min(s["w"] for s in rows)}분', f'{min(s["w"] for s in rows)} min'),
                  ('역', 'Stations', f'{len(sts)}곳', str(len(sts)))],
            area_ko=area_line(sts), area_en=area_line(stations_en(rows), more='+{}'),
        )

        rows = [s for s in w_shops if s['city'] == ko]
        sts = stations_of(rows)
        data[('whisky', slug)] = dict(
            n=len(rows),
            figs=[('면세', 'Tax-free', f'{sum(1 for s in rows if s["tf"])}곳', str(sum(1 for s in rows if s["tf"]))),
                  ('최단 도보', 'Walk', f'{min(s["w"] for s in rows)}분', f'{min(s["w"] for s in rows)} min'),
                  ('역', 'Stations', f'{len(sts)}곳', str(len(sts)))],
            area_ko=area_line(sts), area_en=area_line(stations_en(rows), more='+{}'),
        )

        rows = [s for s in p_shops if s['city'] == slug]
        data[('pokemon-cards', slug)] = dict(
            n=len(rows),
            figs=[('PSA 취급', 'PSA cards', f'{sum(1 for s in rows if "graded" in s["tags"])}곳',
                   str(sum(1 for s in rows if "graded" in s["tags"]))),
                  ('오리파', 'Sealed', f'{sum(1 for s in rows if "oripa" in s["tags"])}곳',
                   str(sum(1 for s in rows if "oripa" in s["tags"]))),
                  ('최단 도보', 'Walk', f'{min(s["walk"] for s in rows)}분', f'{min(s["walk"] for s in rows)} min')],
            area_ko=area_line([s['area']['ko'] for s in rows]),
            area_en=area_line([s['area']['en'] for s in rows], more='+{}'),
        )

        rows = sorted((c for c in clinics if c['regionKey'] == slug),
                      key=lambda c: (c.get('tiers', {}).get('2.5', {}).get('m1') is None,
                                     c.get('tiers', {}).get('2.5', {}).get('m1') or 0))
        lo2 = min(c['tiers']['2.5']['m1'] for c in rows if c.get('tiers', {}).get('2.5', {}).get('m1'))
        lo5 = min(c['tiers']['5']['m1'] for c in rows if c.get('tiers', {}).get('5', {}).get('m1'))
        kr = sum(1 for c in rows if c['lang']['ko']['level'] in ('full', 'staff'))
        data[('jmh', slug)] = dict(
            n=len(rows),
            figs=[('2.5mg 최저', '2.5 mg', f'{yen(lo2)}~', f'{yen(lo2)}~'),
                  ('5mg 최저', '5 mg', f'{yen(lo5)}~', f'{yen(lo5)}~'),
                  ('한국어 상담', 'Korean consult', f'{kr}곳', str(kr))],
            area_ko=area_line([c['area']['ko'] for c in rows]),
            area_en=area_line([c['area']['en'] for c in rows], more='+{}'),
        )
    return data


def load_luxury() -> dict:
    """Counts for the /luxury/ shortcut (31 items, 15 stores) from the app's inline data."""
    src = (REPO / 'luxury' / 'index.html').read_text(encoding='utf-8')
    items = json.loads(re.search(r'var ITEMS = (\[.*?\]);', src, re.S).group(1))
    stores = json.loads(re.search(r'var STORES = (\[.*?\]);', src, re.S).group(1))
    cats = {}
    for it in items:
        cats[it.get('cat')] = cats.get(it.get('cat'), 0) + 1
    cities = {}
    for st in stores:
        cities[st.get('city')] = cities.get(st.get('city'), 0) + 1
    return dict(items=len(items), stores=len(stores), fashion=cats.get('fashion', 0),
                watch=cats.get('watch', 0), jewelry=cats.get('jewelry', 0),
                tokyo=cities.get('tokyo', 0), osaka=cities.get('osaka', 0))


# ------------------------------------------------------------------ paths ---
def app_path(tool: str, lang: str) -> str:
    base = '/Japan-mounjaro-helper/' if tool == 'jmh' else f'/{tool}/'
    return base + ('en/' if lang == 'en' else '')


def guide_path(tool: str, slug: str, lang: str) -> str:
    return app_path(tool, lang) + slug + '/'


# -------------------------------------------------------------------- CSS ---
CSS = """
@font-face{font-family:'PretendardQS';src:url('/fonts/pretendard-qs.woff2') format('woff2');font-weight:45 920;font-style:normal;font-display:swap}
:root{
  --bg:#f7f7f8;--glow:#f7f7f8;--glow-0:rgba(247,247,248,0);--card:#fff;
  --ink:#111111;--ink-2:#3f3f46;--muted:#71717a;--line:#e4e4e7;--line-soft:#f4f4f5;
  --brand:#111111;--indigo:#111111;--indigo-2:#111111;
  --radius:14px;--shadow:0 1px 2px rgba(17,17,17,.04);
  --font:'PretendardQS','Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Hiragino Sans','Noto Sans KR',system-ui,'Segoe UI',Roboto,sans-serif;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{font-family:var(--font);color:var(--ink);font-size:15px;line-height:1.6;letter-spacing:-.012em;
  background:var(--bg);
  -webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:break-word}
a{color:inherit;text-decoration:none}
.shell{max-width:540px;margin:0 auto;min-height:100vh;padding-bottom:34px}
@media(min-width:640px){body{background:#ececee}.shell{background:var(--bg);box-shadow:0 0 0 1px rgba(17,17,17,.05),0 18px 60px rgba(17,17,17,.10)}}
/* 상단 고정 브랜드 헤더 + 숏컷 타일 — A안 모던 에디토리얼 라이트 */
.qs-bar{
  position:sticky;top:0;z-index:34;
  background:#ffffff;
  border-bottom:1px solid #ebebee;
  padding:calc(10px + env(safe-area-inset-top)) 14px 9px;
  font-family:'PretendardQS','Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;
}
.brand-top{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0 2px 9px}
.brand-top .brand-home{display:inline-flex;align-items:center;gap:7px;min-width:0;text-decoration:none;color:#111111}
.brand-top .brand-logo{width:28px;height:28px;border-radius:50%;object-fit:contain;display:block;flex:0 0 auto}.brand-stamp{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:6px;background:#e11d48;color:#ffffff;font-size:13px;font-weight:900;line-height:1;letter-spacing:0;flex:0 0 auto}
.brand-top .brand-word{font-size:17px;font-weight:900;letter-spacing:-.04em;color:#111111;line-height:1;white-space:nowrap}
.brand-top .brand-home:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-row{
  display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;align-items:start;
}
.qs-pill{
  display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0;
  padding:0;border:0;background:none;text-decoration:none;
  font-family:inherit;font-size:11px;font-weight:600;line-height:13px;
  letter-spacing:-.02em;color:#71717a;white-space:nowrap;
  -webkit-tap-highlight-color:transparent;transition:color .15s;
}
.qs-ico{
  width:42px;height:42px;border-radius:13px;flex:0 0 auto;
  display:flex;align-items:center;justify-content:center;
  background:#f4f4f6;border:1px solid rgba(0,0,0,.04);
  transition:transform .12s,background .15s,border-color .15s,box-shadow .15s;
}
.qs-ico svg{width:22px;height:22px;display:block}
.qs-lbl{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qs-pill:active .qs-ico{transform:scale(.94)}
.qs-pill:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-pill.is-active{color:#111111;font-weight:800}
.qs-pill.is-active .qs-ico{
  background:#111111;border:1px solid #111111;
  box-shadow:0 4px 12px rgba(0,0,0,.14);
}
.qs-row{grid-template-columns:repeat(6,minmax(0,1fr));gap:5px}
/* header */
.head{padding:13px 16px 0}
.brand{display:flex;align-items:center;gap:11px}
.logo{width:40px;height:40px;border-radius:12px;flex:0 0 auto;display:grid;place-items:center;background:#111111;box-shadow:0 3px 10px rgba(17,17,17,.14)}
.brand-text{flex:1 1 auto;min-width:0}
.brand h1{margin:0;font-size:17px;line-height:1.26;letter-spacing:-.035em;font-weight:800}
.brand p{margin:2px 0 0;font-size:11.5px;color:var(--muted);font-weight:700}
.lang-switch{flex:0 0 auto;display:flex;gap:2px;background:#f4f4f6;border:1px solid #ececef;padding:3px;border-radius:999px}
.lang-btn{border:0;font-family:var(--font);font-size:11px;font-weight:800;color:#71717a;padding:5px 10px;border-radius:999px;min-width:34px;text-align:center;line-height:1.1;text-decoration:none}
.lang-btn.is-active{background:#111111;color:#ffffff}
/* hero */
main{padding:12px 14px 0}
.hero{position:relative;overflow:hidden;border-radius:var(--radius);color:#fff;padding:15px 16px 13px;
  background:#111111;box-shadow:0 12px 28px rgba(17,17,17,.16)}
.hero::after{display:none}
.hero-pill{display:inline-flex;align-items:center;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);
  color:#fff;font-size:11px;font-weight:800;letter-spacing:.04em;padding:5px 11px;border-radius:999px;line-height:1.1}
.hero h2{margin:8px 0 0;font-size:21px;line-height:1.3;letter-spacing:-.045em;font-weight:800;color:#fff}
.hero-sub{margin:6px 0 0;font-size:12px;line-height:1.5;color:rgba(255,255,255,.72);position:relative}
.hero-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-top:11px;position:relative}
.stat{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:7px 7px 8px;min-width:0}
.stat span{display:block;font-size:10px;font-weight:700;color:#a1a1aa;line-height:1.25}
.stat strong{display:block;margin-top:3px;font-size:16px;font-weight:800;letter-spacing:-.03em;color:#fff;line-height:1.15;font-variant-numeric:tabular-nums}
.points{margin:9px 3px 0;font-size:11px;font-weight:700;color:var(--muted);line-height:1.5}
/* city jump */
.jump{display:flex;align-items:center;gap:6px;margin:14px 2px 0;flex-wrap:wrap}
.jump b{font-size:11px;font-weight:800;color:var(--muted);letter-spacing:-.01em}
.jump a{display:inline-flex;align-items:center;gap:5px;background:#fff;border:1px solid var(--line);border-radius:999px;
  padding:7px 11px;font-size:12px;font-weight:800;color:var(--ink-2);box-shadow:0 1px 2px rgba(17,17,17,.05)}
.jump a em{font-style:normal;font-size:10.5px;font-weight:800;color:#111111}
/* tool section */
.tool{margin-top:26px}
.tool.shopping{--accent:#111111;--accent-soft:#f4f4f5;--accent-line:#e4e4e7;--accent-ink:#111111}
.tool.jmh{--accent:#111111;--accent-soft:#f4f4f5;--accent-line:#e4e4e7;--accent-ink:#111111}
.tool.whisky{--accent:#111111;--accent-soft:#f4f4f5;--accent-line:#e4e4e7;--accent-ink:#111111}
.tool.pokemon-cards{--accent:#111111;--accent-soft:#f4f4f5;--accent-line:#e4e4e7;--accent-ink:#111111}
.tool.luxury{--accent:#111111;--accent-soft:#f4f4f5;--accent-line:#e4e4e7;--accent-ink:#111111}
.t-head{display:flex;align-items:center;gap:9px}
.t-ico{width:34px;height:34px;border-radius:11px;flex:0 0 auto;display:grid;place-items:center;background:#ffffff;
  box-shadow:0 0 0 1px #e4e4e7}
.t-ico img{width:24px;height:24px;object-fit:contain;display:block}
.t-head h3{margin:0;font-size:15.5px;line-height:1.28;letter-spacing:-.035em;font-weight:800;flex:1 1 auto;min-width:0}
.t-n{flex:0 0 auto;font-size:11.5px;font-weight:800;color:var(--accent-ink);background:var(--accent-soft);
  border:1px solid var(--accent-line);border-radius:999px;padding:4px 9px;line-height:1.1;font-variant-numeric:tabular-nums}
.t-sub{margin:7px 2px 0;font-size:11.5px;line-height:1.5;color:var(--muted);font-weight:600}
.gs{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin-top:9px}
.g{position:relative;display:block;min-width:0;background:var(--card);border:1px solid var(--line);
  border-radius:14px;padding:11px 13px 12px;box-shadow:var(--shadow)}
.g:active{transform:scale(.995)}
.g-top{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.g-top b{font-size:18px;letter-spacing:-.04em;font-weight:800;line-height:1.2}
.g-n{flex:0 0 auto;font-size:22px;font-weight:800;letter-spacing:-.04em;line-height:1;color:#111111;
  font-variant-numeric:tabular-nums}
.g-n small{font-size:11.5px;font-weight:800;color:var(--muted);margin-left:1px;letter-spacing:-.02em}
.g-figs{display:flex;flex-wrap:wrap;gap:5px;margin-top:9px}
.g-figs span{display:inline-flex;align-items:baseline;gap:4px;background:var(--accent-soft);border:1px solid var(--accent-line);
  border-radius:999px;padding:4px 8px;min-width:0}
.g-figs i{font-style:normal;font-size:9.5px;font-weight:700;color:var(--muted);letter-spacing:-.01em}
.g-figs b{font-size:11.5px;font-weight:800;color:var(--accent-ink);letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.g-area{margin:8px 0 0;font-size:11px;line-height:1.42;color:var(--muted);font-weight:700;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.t-app{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:8px;padding:9px 12px;
  border-radius:12px;border:1px dashed var(--accent-line);background:var(--accent-soft);
  font-size:12px;font-weight:800;color:var(--accent-ink);letter-spacing:-.02em}
/* city view */
.cities{margin-top:30px}
h3.sec{display:flex;align-items:baseline;gap:7px;margin:0 2px 9px;font-size:16px;letter-spacing:-.035em;font-weight:800}
h3.sec small{font-size:11px;font-weight:700;color:var(--muted);letter-spacing:-.01em}
.city{margin-top:12px}
.c-head{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin:0 2px 7px}
.c-head b{font-size:16.5px;letter-spacing:-.04em;font-weight:800}
.c-head span{font-size:11px;font-weight:700;color:var(--muted)}
.c-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.cl{display:flex;align-items:center;gap:7px;background:#fff;border:1px solid var(--line);border-radius:12px;
  padding:9px 10px;box-shadow:0 1px 2px rgba(17,17,17,.04);min-width:0}
.cl-ico{font-size:14px;line-height:1;flex:0 0 auto;font-family:'Apple Color Emoji','Segoe UI Emoji','Noto Color Emoji',sans-serif}
.cl-name{font-size:12px;font-weight:800;letter-spacing:-.03em;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink-2)}
.cl-n{flex:0 0 auto;margin-left:auto;font-size:11px;font-weight:800;color:var(--muted);font-variant-numeric:tabular-nums}
.c-more{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:8px;padding:8px 12px;border-radius:11px;
  border:1px dashed var(--line);font-size:11.5px;font-weight:800;color:var(--indigo)}
/* footer */
.foot{margin:28px 2px 0;font-size:10.5px;line-height:1.7;color:var(--muted)}
.foot a{color:var(--ink-2);font-weight:800;border-bottom:1px solid var(--line)}
/* 카드 2px 샴페인 골드 테두리 (#c9a24d) */
.g{border:2px solid #c9a24d;box-shadow:0 2px 12px rgba(201,162,77,.16)}
/* dark */

"""

QS_ICON = {
    '🏠': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#fb923c" d="M3 10.5 12 3l9 7.5V20a1.5 1.5 0 0 1-1.5 1.5H14v-6h-4v6H4.5A1.5 1.5 0 0 1 3 20v-9.5z"/><path fill="#fed7aa" d="M10 15.5h4v6h-4z"/></svg>',
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#60a5fa" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="m14.2 5.2 4.6 4.6-7.6 7.6a1.5 1.5 0 0 1-1.06.44H6.5v-3.64c0-.4.16-.78.44-1.06l7.26-7.94Z" fill="#10b981"/><path d="m16.5 3 4.5 4.5M18.8 5.2l-1.8 1.8M6.5 17.5 3 21" stroke="#047857" stroke-width="1.9" stroke-linecap="round"/><path d="m11 9.5 2 2m-4.2.7 2 2" stroke="#ecfdf5" stroke-width="1.6" stroke-linecap="round"/></svg>',
    '🥃': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M9 4.5h6l.8 5.2c.3 2-.8 4-2.8 4.6v3.7h2.5v1.5h-7V18H11v-3.7c-2-.6-3.1-2.6-2.8-4.6L9 4.5Z" fill="#fef3c7" stroke="#92400e" stroke-width="1.5" stroke-linejoin="round"/><path d="M8.4 10.5c0 1.8 1.4 3.3 3.6 3.3s3.6-1.5 3.6-3.3H8.4Z" fill="#f59e0b"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#ffffff"/><path fill="none" stroke="#111111" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
}

QS = [
    ('/', '🏠', '홈', 'Home'),
    ('/shopping/', '🛒', '쇼핑', 'Shopping'),
    ('/Japan-mounjaro-helper/', '💉', '마운자로', 'Mounjaro'),
    ('/whisky/', '🥃', '위스키', 'Whisky'),
    ('/pokemon-cards/', '🃏', '포켓몬', 'Cards'),
    ('/guides/', '🗂️', '가이드', 'Guides'),
]


def qs_bar(lang: str) -> str:
    pills = []
    for base, ico, ko, en in QS:
        label = ko if lang == 'ko' else en
        if base == '/guides/':
            pills.append(f'<span class="qs-pill is-active" aria-current="page">'
                         f'<span class="qs-ico" aria-hidden="true">{QS_ICON[ico]}</span><span class="qs-lbl">{label}</span></span>')
            continue
        href = base + ('en/' if lang == 'en' else '')
        pills.append(f'<a class="qs-pill" href="{href}"><span class="qs-ico" aria-hidden="true">{QS_ICON[ico]}</span>'
                     f'<span class="qs-lbl">{label}</span></a>')
    aria = 'jpsave.com 사이트 이동' if lang == 'ko' else 'jpsave.com site switcher'
    home = '/en/' if lang == 'en' else '/'
    aria_home = 'Home' if lang == 'en' else '홈'
    ko_cls = 'lang-btn is-active' if lang == 'ko' else 'lang-btn'
    en_cls = 'lang-btn is-active' if lang == 'en' else 'lang-btn'
    switch = ('<div class="lang-switch" role="group" aria-label="Language">'
              f'<a class="{ko_cls}" href="https://jpsave.com/guides/" hreflang="ko">한국어</a>'
              f'<a class="{en_cls}" href="https://jpsave.com/guides/en/" hreflang="en">EN</a></div>')
    brand_top = (f'<div class="brand-top"><a class="brand-home" href="{home}" aria-label="JP-SAVE {aria_home}">'
                 '<img class="brand-logo" src="/jpsave-logo.png" alt="JP-SAVE" width="28" height="28"><span class="brand-word">JP-SAVE</span></a>'
                 f'{switch}</div>')
    return (f'<nav class="qs-bar" aria-label="{aria}">{brand_top}'
            f'<div class="qs-row">{"".join(pills)}</div></nav>')


def lang_router() -> str:
    target = '/guides/en/'
    return f"""<script>
(function(){{
  try{{
    var ua=(navigator.userAgent||'');
    if(navigator.webdriver||/(bot|crawler|spider|crawl|slurp|googlebot|bingbot|yandex|baiduspider|duckduckbot|naver|yeti|gptbot|chatgpt|perplexitybot|claudebot|anthropic|applebot|bytespider|petalbot|semrush|ahrefs|mj12bot)/i.test(ua))return;
    var p=new URLSearchParams(location.search),q=(p.get('lang')||'').toString().toLowerCase();
    if(q.indexOf('ko')===0)return;
    if(q.indexOf('en')!==0){{
      var m=null;try{{m=localStorage.getItem('jpsave_lang_manual');}}catch(e){{}}
      if(m==='ko')return;
      var ls=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||''];
      for(var i=0;i<ls.length;i++){{if(String(ls[i]||'').toLowerCase().indexOf('ko')===0)return;}}
    }}
    location.replace('{target}'+(q.indexOf('en')===0?'?lang=en':''));
  }}catch(e){{}}
}})();
</script>"""


def guide_card(tool: dict, slug: str, lang: str, row: dict) -> str:
    city = {'tokyo': ('도쿄', 'Tokyo'), 'osaka': ('오사카', 'Osaka'), 'fukuoka': ('후쿠오카', 'Fukuoka')}[slug]
    name = city[0] if lang == 'ko' else city[1]
    unit = '곳' if lang == 'ko' else ''
    figs = ''.join(
        f'<span><i>{esc(f[0] if lang == "ko" else f[1])}</i><b>{esc(f[2] if lang == "ko" else f[3])}</b></span>'
        for f in row['figs'])
    area = row['area_ko'] if lang == 'ko' else row['area_en']
    return (f'<a class="g" href="{guide_path(tool["key"], slug, lang)}">'
            f'<div class="g-top"><b>{esc(name)}</b><span class="g-n">{row["n"]}<small>{unit}</small></span></div>'
            f'<div class="g-figs">{figs}</div>'
            f'<p class="g-area">{esc(area)}</p></a>')


def tool_section(tool: dict, lang: str, data: dict) -> str:
    total = sum(data[(tool['key'], s)]['n'] for s, _, _ in CITIES)
    count = (f'도시 3 · {total}곳' if lang == 'ko' else f'3 cities · {total}')
    if tool['key'] == 'jmh':
        count = (f'도시 3 · {total}곳 (앱 전체 {data["_jmh_total"]}곳)' if lang == 'ko'
                 else f'3 cities · {total} ({data["_jmh_total"]} in the app)')
    elif tool['key'] == 'pokemon-cards':
        count = (f'도시 3 · {total}곳 (앱 전체 {data["_pk_total"]}곳)' if lang == 'ko'
                 else f'3 cities · {total} ({data["_pk_total"]} in the app)')
    sub = tool['sub_ko'] if lang == 'ko' else tool['sub_en']
    cards = ''.join(guide_card(tool, slug, lang, data[(tool['key'], slug)]) for slug, _, _ in CITIES)
    open_txt = '앱 전체 열기' if lang == 'ko' else 'Open the full tool'
    return (f'<section class="tool {tool["key"]}" id="tool-{tool["key"]}">\n'
            f'  <div class="t-head"><span class="t-ico"><img src="{tool["icon"]}" alt="" width="24" height="24" '
            f'loading="lazy" decoding="async"></span><h3>{esc(tool["ko"] if lang == "ko" else tool["en"])}</h3>'
            f'<span class="t-n">{esc(count)}</span></div>\n'
            f'  <p class="t-sub">{esc(sub)}</p>\n'
            f'  <div class="gs">{cards}</div>\n'
            f'  <a class="t-app" href="{app_path(tool["key"], lang)}">{esc(open_txt)} →</a>\n'
            f'</section>\n')


def luxury_section(lang: str, lx: dict) -> str:
    """Direct link to the fifth tool (/luxury/). It has no Tokyo/Osaka/Fukuoka guide pages yet."""
    ko = lang == 'ko'
    name = '일본 명품·패션·시계 절약 도우미' if ko else 'Japan Luxury & Watch Saver'
    badge = '앱에서 보기' if ko else 'Open the app'
    if ko:
        sub = (f'도시별 가이드 없이 앱에서 바로 봅니다. 명품·패션·시계 {lx["items"]}종 한·일 가격 · '
               f'US$800 관세 계산 · 매장 {lx["stores"]}곳')
        top = '명품·패션·시계'
        unit = '종'
        figs = [('패션', f'{lx["fashion"]}종'), ('시계', f'{lx["watch"]}종'), ('주얼리', f'{lx["jewelry"]}종')]
        area = f'공식가 2026-12-25 확인 · 매장 {lx["stores"]}곳(도쿄 {lx["tokyo"]}·오사카 {lx["osaka"]})'
        open_txt = '앱 전체 열기'
    else:
        sub = (f'No city guides yet — open the app directly. {lx["items"]} luxury, fashion and watch items, '
               f'US$800 customs calculator, {lx["stores"]} stores')
        top = 'Luxury, fashion & watches'
        unit = ' items'
        figs = [('Fashion', f'{lx["fashion"]}'), ('Watches', f'{lx["watch"]}'), ('Jewellery', f'{lx["jewelry"]}')]
        area = f'Official prices checked 2026-12-25 · {lx["stores"]} stores (Tokyo {lx["tokyo"]}, Osaka {lx["osaka"]})'
        open_txt = 'Open the full tool'
    figs_html = ''.join(f'<span><i>{esc(a)}</i><b>{esc(b)}</b></span>' for a, b in figs)
    app = app_path('luxury', lang)
    return (f'<section class="tool luxury" id="tool-luxury">\n'
            f'  <div class="t-head"><span class="t-ico"><img src="/img/nav/luxury.png" alt="" width="24" height="24" '
            f'loading="lazy" decoding="async"></span><h3>{esc(name)}</h3>'
            f'<span class="t-n">{esc(badge)}</span></div>\n'
            f'  <p class="t-sub">{esc(sub)}</p>\n'
            f'  <div class="gs"><a class="g" href="{app}"><div class="g-top"><b>{esc(top)}</b>'
            f'<span class="g-n">{lx["items"]}<small>{unit}</small></span></div>'
            f'<div class="g-figs">{figs_html}</div><p class="g-area">{esc(area)}</p></a></div>\n'
            f'  <a class="t-app" href="{app}">{esc(open_txt)} →</a>\n'
            f'</section>\n')


def city_section(lang: str, data: dict) -> str:
    blocks = []
    for slug, ko, en in CITIES:
        name = ko if lang == 'ko' else en
        total = sum(data[(t['key'], slug)]['n'] for t in TOOLS)
        head = (f'가이드 4개 · {total}곳' if lang == 'ko' else f'4 guides · {total}')
        links = ''.join(
            f'<a class="cl" href="{guide_path(t["key"], slug, lang)}"><span class="cl-ico" aria-hidden="true">{t["ico"]}</span>'
            f'<span class="cl-name">{esc(t["short_ko"] if lang == "ko" else t["short_en"])}</span>'
            f'<span class="cl-n">{data[(t["key"], slug)]["n"]}</span></a>' for t in TOOLS)
        blocks.append(f'<div class="city" id="city-{slug}">\n'
                      f'  <div class="c-head"><b>{esc(name)}</b><span>{esc(head)}</span></div>\n'
                      f'  <div class="c-grid">{links}</div>\n'
                      f'</div>')
    title = '도시 하나로 보기' if lang == 'ko' else 'One city, at a glance'
    small = '· 이 도시의 가이드 4편' if lang == 'ko' else '· the four city guides for this city'
    return (f'<section class="cities" id="cities">\n  <h3 class="sec">{esc(title)} <small>{esc(small)}</small></h3>\n'
            + '\n'.join(blocks) + '\n</section>\n')


def page(lang: str, data: dict) -> str:
    shops = sum(data[(t['key'], s)]['n'] for t in TOOLS if t['key'] != 'jmh' for s, _, _ in CITIES)
    clinics = sum(data[('jmh', s)]['n'] for s, _, _ in CITIES)
    snap = data.get('_snap', TODAY)
    total = shops + clinics
    ko = lang == 'ko'
    ko_url, en_url = ORIGIN + '/guides/', ORIGIN + '/guides/en/'
    url = ko_url if ko else en_url

    if ko:
        title = '도쿄·오사카·후쿠오카 가이드 24페이지 — 쇼핑·마운자로·위스키·포켓몬'
        desc = (f'쇼핑·마운자로·위스키·포켓몬 카드의 도쿄·오사카·후쿠오카 가이드를 한국어·영어 24페이지로 모았습니다. '
                f'매장 {shops}곳·클리닉 {clinics}곳의 영업시간·도보·면세·공개가를 도구별·도시별로, 명품·시계 도우미 바로가기도 함께.')
        og_title = '가이드 24개 — 도쿄·오사카·후쿠오카 한눈에'
        og_desc = f'쇼핑·마운자로·위스키·포켓몬 카드 도시별 가이드 24개. 매장·클리닉 {total}곳의 영업시간·도보·면세·공개가.'
        tw_title = 'jpsave.com — 도시별 가이드 24개'
        tw_desc = '도쿄·오사카·후쿠오카 × 쇼핑·마운자로·위스키·포켓몬 가이드 한 페이지.'
        og_alt = 'jpsave.com 도시별 가이드 24개 — 도쿄·오사카·후쿠오카'
        h1, h1_sub = '전체 가이드', '가이드 12개 · 한국어/영어 24페이지'
        pill = 'ALL GUIDES · KO 12 / EN 12'
        hero_h2 = '쇼핑·마운자로·위스키·포켓몬,<br>도시별 가이드 24페이지'
        hero_sub = '도쿄·오사카·후쿠오카를 도구별로, 같은 도시를 한 번에. 카드를 누르면 가이드가 열립니다.'
        stats = [('도구', '5'), ('도시', '3'), ('가이드', '24'), ('매장·클리닉', f'{total}곳')]
        points = (f'{TODAY} 기준 · 가이드 24페이지 = 도시 12개 × 한국어/영어. 영업시간·도보·면세·공개가는 각 가이드에 적힌 확인일 기준입니다. '
                  f'가이드는 도쿄·오사카·후쿠오카 3도시만 다루며, 클리닉 {clinics}곳(앱 전체 {data["_jmh_total"]}곳 중)과 '
                  f'포켓몬 카드숍 {sum(data[("pokemon-cards", s)]["n"] for s, _, _ in CITIES)}곳(앱 전체 {data["_pk_total"]}곳 중)이 실려 있습니다. 명품·시계 도우미(' + f'{data["_luxury"]["items"]}종·매장 {data["_luxury"]["stores"]}곳)' + '는 도시별 가이드 없이 앱에서 바로 봅니다.' + ' 아래 ‘심화 가이드 13편’에서 면세·통관·쇼핑·위스키·카드·교통·숙소·환율을 자세히 다룹니다.')
        jump_label = '도시로 바로 가기'
        jump = ''.join(f'<a href="#city-{s}">{esc(c)} <em>{sum(data[(t["key"], s)]["n"] for t in TOOLS)}</em></a>'
                       for s, c, _ in CITIES)
        foot_src = (f'출처: 각 도구 앱의 매장·클리닉 데이터와 Google 지도 영업시간(2026-11-28~29), '
                    f'클리닉 공개가(2026-12 확인), 포켓몬 카드 시세 스냅숏({snap}). '
                    f'가이드의 수치는 각 페이지에서 확인한 값이며 매장·가격은 바뀔 수 있습니다. '
                    f'판매·중개·의료 알선을 하지 않는 정보 사이트입니다.')
        foot_links = '<a href="/">jpsave.com 홈</a> · <a href="/about/">소개</a> · <a href="/terms/">이용약관</a> · <a href="/privacy/">개인정보처리방침 · 면책</a> · <a href="/guides/">가이드</a>'
        item_name = 'jpsave.com 도시별 가이드 12개 (한국어)'
    else:
        title = 'Tokyo, Osaka & Fukuoka guides — 24 pages, 4 city-guide tools'
        desc = (f'Every Tokyo, Osaka and Fukuoka guide of the shopping, mounjaro, whisky and Pokémon card '
                f'tools on one page: 24 pages in Korean and English, covering {shops} shops and {clinics} '
                f'clinics with hours, walk times, tax-free status and published prices, plus a direct link '
                f'to the Luxury & Watch Saver.')
        og_title = 'All 24 city guides — Tokyo, Osaka, Fukuoka'
        og_desc = (f'Shopping, mounjaro, whisky and Pokémon card guides for Tokyo, Osaka and Fukuoka: '
                   f'{shops} shops and {clinics} clinics with hours, walk times and prices.')
        tw_title = 'jpsave.com — all 24 city guides'
        tw_desc = 'Tokyo, Osaka, Fukuoka × shopping, mounjaro, whisky, Pokémon cards on one page.'
        og_alt = 'jpsave.com city guides for Tokyo, Osaka and Fukuoka'
        h1, h1_sub = 'All guides', '12 guides · 24 pages (KO / EN)'
        pill = 'ALL GUIDES · KO 12 / EN 12'
        hero_h2 = 'Tokyo, Osaka &amp; Fukuoka —<br>every guide in one place'
        hero_sub = 'Tokyo, Osaka and Fukuoka by tool, and each city in one place. Tap a card to open the guide.'
        stats = [('Tools', '5'), ('Cities', '3'), ('Guides', '24'), ('Places', str(total))]
        points = (f'Checked {TODAY} · 24 pages = 12 city guides in Korean and English. Hours, walk times, tax-free status and prices are as of the date on each guide. '
                  f'The guides cover Tokyo, Osaka and Fukuoka only: {clinics} of the {data["_jmh_total"]} clinics in the mounjaro app and '
                  f'{sum(data[("pokemon-cards", s)]["n"] for s, _, _ in CITIES)} of the {data["_pk_total"]} card shops in the Pokémon app '
                  f'(Nagoya and Sapporo listings appear in the apps only). The luxury & watch tool ('
                  f'{data["_luxury"]["items"]} items, {data["_luxury"]["stores"]} stores) has no city guides and opens directly in the app.')
        jump_label = 'Jump to a city'
        jump = ''.join(f'<a href="#city-{s}">{esc(en_c)} <em>{sum(data[(t["key"], s)]["n"] for t in TOOLS)}</em></a>'
                       for s, _, en_c in CITIES)
        foot_src = ('Sources: shop and clinic data from each tool, Google Maps hours (2026-11-28 to 29), '
                    'clinic published prices (checked 2026-12), Pokémon card price snapshot (' + snap + '). '
                    'Figures are as checked on each guide; shops and prices change. '
                    'An information site — no sales, brokerage or medical referrals.')
        foot_links = '<a href="/en/">jpsave.com home</a> · <a href="/about/">About</a> · <a href="/terms/">Terms</a> · <a href="/privacy/">Privacy &amp; disclaimer</a> · <a href="/guides/en/">Guides</a>'
        item_name = 'City guides on jpsave.com (Korean)'

    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2,
                 'name': '전체 가이드' if ko else 'All guides', 'item': url},
            ]},
            {'@type': 'WebPage', '@id': url + '#page', 'url': url,
             'name': title, 'description': desc, 'inLanguage': lang, 'dateModified': TODAY,
             'isPartOf': {'@type': 'WebSite', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'about': {'@type': 'Thing',
                       'name': 'Tokyo, Osaka and Fukuoka city guides for shopping, mounjaro, whisky and Pokémon cards'}},
            {'@type': 'ItemList', '@id': url + '#guides', 'name': item_name, 'numberOfItems': len(TOOLS) * len(CITIES),
             'itemListElement': [
                 {'@type': 'ListItem', 'position': i + 1,
                  'name': (f'{c_ko} {t["short_ko"]} 가이드 — {data[(t["key"], s)]["n"]}곳' if ko
                           else f'{c_en} {t["short_en"].lower()} guide — {data[(t["key"], s)]["n"]}'),
                  'url': ORIGIN + guide_path(t['key'], s, lang)}
                 for i, (t, (s, c_ko, c_en)) in enumerate(
                     (t, c) for t in TOOLS for c in CITIES)
             ]},
        ],
    }

    stats_html = ''.join(f'<div class="stat"><span>{esc(k)}</span><strong>{esc(v)}</strong></div>' for k, v in stats)
    router = '' if not ko else lang_router()
    og_img = f'{ORIGIN}/img/og/guides-{"ko" if ko else "en"}.png'
    lang_attr = 'lang="ko" data-page-lang="ko"' if ko else 'lang="en" data-page-lang="en"'
    switch_ko = 'lang-btn is-active' if ko else 'lang-btn'
    switch_en = 'lang-btn is-active' if not ko else 'lang-btn'
    favicon = '/jpsave-logo.png'

    return f"""<!DOCTYPE html>
<html {lang_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{router}
<meta name="theme-color" content="#ffffff">
<meta name="color-scheme" content="light">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ko" href="{ko_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{ko_url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="jpsave.com">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(og_desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{'ko_KR' if ko else 'en_US'}">
<meta property="og:locale:alternate" content="{'en_US' if ko else 'ko_KR'}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(tw_title)}">
<meta name="twitter:description" content="{esc(tw_desc)}">
<meta name="twitter:image" content="{og_img}">
<meta name="twitter:image:alt" content="{esc(og_alt)}">
<link rel="icon" type="image/png" href="{favicon}">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" as="font" type="font/woff2" href="/fonts/pretendard-qs.woff2" crossorigin>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2489401647123304" crossorigin="anonymous"></script>
</head>
<body>
<div class="shell">
{qs_bar(lang)}
<header class="head">
  <div class="brand">
    <div class="logo" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><rect x="4.5" y="3.5" width="15" height="17" rx="2.5" stroke="#ffffff" stroke-width="1.8"/><path d="M8.5 8.5h7M8.5 12h7M8.5 15.5h4.5" stroke="#ffffff" stroke-width="1.7" stroke-linecap="round"/></svg></div>
    <div class="brand-text">
      <h1>{esc(h1)}</h1>
      <p>{esc(h1_sub)}</p>
    </div>
  </div>
</header>
<main>
  <section class="hero">
    <span class="hero-pill">{esc(pill)}</span>
    <h2>{hero_h2}</h2>
    <p class="hero-sub">{esc(hero_sub)}</p>
    <div class="hero-stats">{stats_html}</div>
  </section>
  <p class="points">{esc(points)}</p>

  <nav class="jump" aria-label="{esc(jump_label)}">
    <b>{esc(jump_label)}</b>{jump}
  </nav>

{articles_section(lang)}
{''.join(tool_section(t, lang, data) for t in TOOLS)}
{luxury_section(lang, data['_luxury'])}
{city_section(lang, data)}

  <footer class="foot">
    <p>{esc(foot_src)}</p>
    <p>{foot_links}</p>
  </footer>
</main>
</div>
<script data-goatcounter="https://swbae12345.goatcounter.com/count"
        async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
"""


def main():
    data = build_data()
    data['_luxury'] = load_luxury()
    written = []
    for lang, rel in (('ko', Path('guides/index.html')), ('en', Path('guides/en/index.html'))):
        path = REPO / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page(lang, data), encoding='utf-8')
        written.append(path)
        print(f'wrote {rel}  {path.stat().st_size / 1024:.1f} KB')
    total = sum(data[(t['key'], s)]['n'] for t in TOOLS for s, _, _ in CITIES)
    print(f'guides: {len(TOOLS) * len(CITIES)} x 2 languages = {2 * len(TOOLS) * len(CITIES)} pages  places listed: {total}')


if __name__ == '__main__':
    main()
