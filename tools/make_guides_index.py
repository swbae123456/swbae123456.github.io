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
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'tools'))

import make_city_pages as mcp  # noqa: E402  (the app data loaders live here)

ORIGIN = 'https://jpsave.com'
TODAY = '2026-12-08'

CITIES = [
    ('tokyo', '도쿄', 'Tokyo'),
    ('osaka', '오사카', 'Osaka'),
    ('fukuoka', '후쿠오카', 'Fukuoka'),
]

TOOLS = [
    dict(key='shopping', ico='🛒', ko='일본 쇼핑 방문 도우미', en='Japan shopping visit helper',
         app='/shopping/', icon='/img/icon-shopping-3d.webp', short_ko='쇼핑', short_en='Shopping',
         sub_ko='인기템 20종 가격 · 매장별 최저가 · ¥5,500 면세 계산',
         sub_en='20 items priced · cheapest shop for each · ¥5,500 tax-free maths'),
    dict(key='jmh', ico='💉', ko='일본 마운자로 방문 도우미', en='Japan mounjaro visit helper',
         app='/Japan-mounjaro-helper/', icon='/img/icon-mounjaro-3d.webp',
         short_ko='마운자로', short_en='Mounjaro',
         sub_ko='클리닉 공개가 비교 · 진찰료 · 기내 반입 체크',
         sub_en='published clinic prices · consultation fees · carry-on check'),
    dict(key='whisky', ico='🥃', ko='일본 위스키 방문 도우미', en='Japan whisky shop visit helper',
         app='/whisky/', icon='/img/icon-whisky-3d.webp', short_ko='위스키', short_en='Whisky',
         sub_ko='리쿼샵 23곳 · 18종 한·일 시세 · 2L·US$400 면세',
         sub_en='23 liquor shops · 18 whiskies Japan vs Korea · 2 L / US$400'),
    dict(key='pokemon-cards', ico='🃏', ko='포켓몬 카드샵 방문 도우미', en='Pokémon card shop visit helper',
         app='/pokemon-cards/', icon='/pokemon-cards/icon.svg', short_ko='포켓몬', short_en='Cards',
         sub_ko='카드숍 위치·영업시간 · PSA 10 시세 · 오리파',
         sub_en='card shop locations and hours · PSA 10 prices · sealed packs'),
]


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

    data = {}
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
  --bg:#f6f7fb;--glow:#e7ecff;--glow-0:rgba(231,236,255,0);--card:#fff;
  --ink:#0f172a;--ink-2:#334155;--muted:#64748b;--line:#e3e8f0;--line-soft:#eff3f9;
  --brand:#ec2e16;--indigo:#4338ca;--indigo-2:#3730a3;
  --radius:20px;--shadow:0 1px 2px rgba(15,23,42,.05),0 12px 28px rgba(15,23,42,.07);
  --font:'PretendardQS','Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Hiragino Sans','Noto Sans KR',system-ui,'Segoe UI',Roboto,sans-serif;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{font-family:var(--font);color:var(--ink);font-size:15px;line-height:1.6;letter-spacing:-.012em;
  background:radial-gradient(900px 420px at 50% -10%,var(--glow) 0%,var(--glow-0) 70%),var(--bg);
  -webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:break-word}
a{color:inherit;text-decoration:none}
.shell{max-width:540px;margin:0 auto;min-height:100vh;padding-bottom:34px}
@media(min-width:640px){body{background:#eef0f7}.shell{background:var(--bg);box-shadow:0 0 0 1px rgba(15,23,42,.05),0 18px 60px rgba(15,23,42,.10)}}
/* quick switch */
.qs-bar{position:sticky;top:0;z-index:40;background:#fff;border-bottom:1px solid #e2e8f0;padding:calc(8px + env(safe-area-inset-top)) 12px 8px}
.qs-row{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:5px;align-items:start}
.qs-pill{display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0;padding:0;border:0;background:none;text-decoration:none;font-family:inherit;font-size:11px;font-weight:600;line-height:13px;letter-spacing:-.02em;color:#64748b;white-space:nowrap;-webkit-tap-highlight-color:transparent;transition:color .15s}
.qs-ico{width:44px;height:44px;border-radius:14px;flex:0 0 auto;display:flex;align-items:center;justify-content:center;background:#f1f5f9;border:1px solid rgba(15,23,42,.07);box-shadow:0 1px 2px rgba(15,23,42,.05);transition:transform .12s,background .15s,border-color .15s,box-shadow .15s}
.qs-ico svg{width:22px;height:22px;display:block}
.qs-lbl{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qs-pill:active .qs-ico{transform:scale(.94)}
.qs-pill:focus-visible{outline:2px solid #4f46e5;outline-offset:2px;border-radius:6px}
.qs-pill.is-active{color:#4338ca;font-weight:800}
.qs-pill.is-active .qs-ico{background:#eef2ff;border:1.5px solid #4f46e5;box-shadow:0 4px 12px rgba(79,70,229,.22)}
/* header */
.head{padding:13px 16px 0}
.brand{display:flex;align-items:center;gap:11px}
.logo{width:40px;height:40px;border-radius:12px;flex:0 0 auto;display:block;object-fit:contain;background:#fff;box-shadow:0 3px 10px rgba(15,23,42,.10)}
.brand-text{flex:1 1 auto;min-width:0}
.brand h1{margin:0;font-size:17px;line-height:1.26;letter-spacing:-.035em;font-weight:800}
.brand p{margin:2px 0 0;font-size:11.5px;color:var(--muted);font-weight:700}
.lang-switch{flex:0 0 auto;display:flex;gap:2px;background:#fff;border:1px solid var(--line);padding:3px;border-radius:999px}
.lang-btn{font-size:11.5px;font-weight:800;color:var(--muted);padding:5px 9px;border-radius:999px;min-width:36px;text-align:center;line-height:1.1}
.lang-btn.is-active{background:#eef2ff;color:var(--indigo)}
/* hero */
main{padding:12px 14px 0}
.hero{position:relative;overflow:hidden;border-radius:var(--radius);color:#fff;padding:15px 16px 13px;
  background:linear-gradient(158deg,#5145d8 0%,#3f37b0 52%,#312e81 100%);box-shadow:0 12px 28px rgba(49,46,129,.26)}
.hero::after{content:'';position:absolute;right:-56px;top:-64px;width:210px;height:210px;border-radius:50%;
  background:radial-gradient(circle,rgba(255,255,255,.22) 0%,rgba(255,255,255,0) 70%)}
.hero-pill{display:inline-flex;align-items:center;background:rgba(255,255,255,.17);border:1px solid rgba(255,255,255,.24);
  color:#fff;font-size:11px;font-weight:800;letter-spacing:.04em;padding:5px 11px;border-radius:999px;line-height:1.1}
.hero h2{margin:8px 0 0;font-size:21px;line-height:1.3;letter-spacing:-.045em;font-weight:800;color:#fff}
.hero-sub{margin:6px 0 0;font-size:12px;line-height:1.5;color:rgba(255,255,255,.86);position:relative}
.hero-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin-top:11px;position:relative}
.stat{background:rgba(0,0,0,.18);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:7px 7px 8px;min-width:0}
.stat span{display:block;font-size:10px;font-weight:700;color:rgba(255,255,255,.82);line-height:1.25}
.stat strong{display:block;margin-top:3px;font-size:16px;font-weight:800;letter-spacing:-.03em;color:#fff;line-height:1.15;font-variant-numeric:tabular-nums}
.points{margin:9px 3px 0;font-size:11px;font-weight:700;color:var(--muted);line-height:1.5}
/* city jump */
.jump{display:flex;align-items:center;gap:6px;margin:14px 2px 0;flex-wrap:wrap}
.jump b{font-size:11px;font-weight:800;color:var(--muted);letter-spacing:-.01em}
.jump a{display:inline-flex;align-items:center;gap:5px;background:#fff;border:1px solid var(--line);border-radius:999px;
  padding:7px 11px;font-size:12px;font-weight:800;color:var(--ink-2);box-shadow:0 1px 2px rgba(15,23,42,.05)}
.jump a em{font-style:normal;font-size:10.5px;font-weight:800;color:var(--indigo)}
/* tool section */
.tool{margin-top:26px}
.tool.shopping{--accent:#4f46e5;--accent-soft:rgba(99,102,241,.12);--accent-line:#c7d2fe;--accent-ink:#3730a3}
.tool.jmh{--accent:#0d9488;--accent-soft:rgba(20,184,166,.13);--accent-line:#99f6e4;--accent-ink:#0f766e}
.tool.whisky{--accent:#d97706;--accent-soft:rgba(245,158,11,.15);--accent-line:#fde68a;--accent-ink:#92400e}
.tool.pokemon-cards{--accent:#dc2626;--accent-soft:rgba(239,68,68,.12);--accent-line:#fecaca;--accent-ink:#991b1b}
.t-head{display:flex;align-items:center;gap:9px}
.t-ico{width:34px;height:34px;border-radius:11px;flex:0 0 auto;display:grid;place-items:center;background:#fff;
  box-shadow:0 1px 2px rgba(15,23,42,.08),0 0 0 1px var(--accent-line)}
.t-ico img{width:24px;height:24px;object-fit:contain;display:block}
.t-head h3{margin:0;font-size:15.5px;line-height:1.28;letter-spacing:-.035em;font-weight:800;flex:1 1 auto;min-width:0}
.t-n{flex:0 0 auto;font-size:11.5px;font-weight:800;color:var(--accent-ink);background:var(--accent-soft);
  border:1px solid var(--accent-line);border-radius:999px;padding:4px 9px;line-height:1.1;font-variant-numeric:tabular-nums}
.t-sub{margin:7px 2px 0;font-size:11.5px;line-height:1.5;color:var(--muted);font-weight:600}
.gs{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin-top:9px}
.g{position:relative;display:block;min-width:0;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);
  border-radius:15px;padding:11px 13px 12px;box-shadow:var(--shadow)}
.g:active{transform:scale(.995)}
.g-top{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.g-top b{font-size:18px;letter-spacing:-.04em;font-weight:800;line-height:1.2}
.g-n{flex:0 0 auto;font-size:22px;font-weight:800;letter-spacing:-.04em;line-height:1;color:var(--accent);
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
  padding:9px 10px;box-shadow:0 1px 2px rgba(15,23,42,.04);min-width:0}
.cl-ico{font-size:14px;line-height:1;flex:0 0 auto;font-family:'Apple Color Emoji','Segoe UI Emoji','Noto Color Emoji',sans-serif}
.cl-name{font-size:12px;font-weight:800;letter-spacing:-.03em;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--ink-2)}
.cl-n{flex:0 0 auto;margin-left:auto;font-size:11px;font-weight:800;color:var(--muted);font-variant-numeric:tabular-nums}
.c-more{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:8px;padding:8px 12px;border-radius:11px;
  border:1px dashed var(--line);font-size:11.5px;font-weight:800;color:var(--indigo)}
/* footer */
.foot{margin:28px 2px 0;font-size:10.5px;line-height:1.7;color:var(--muted)}
.foot a{color:var(--ink-2);font-weight:800;border-bottom:1px solid var(--line)}
/* dark */
@media (prefers-color-scheme: dark){
  :root{--bg:#0b0f19;--glow:rgba(79,70,229,.22);--glow-0:rgba(79,70,229,0);--card:#1b2333;
    --ink:#f8fafc;--ink-2:#cbd5e1;--muted:#94a3b8;--line:rgba(255,255,255,.14);--line-soft:rgba(255,255,255,.08);
    --shadow:inset 0 1px 0 rgba(255,255,255,.05),0 18px 36px -22px rgba(0,0,0,.95)}
  @media(min-width:640px){body{background:#070a11}.shell{background:var(--bg)}}
  .lang-switch{background:var(--card);color:var(--ink-2)}
  .qs-bar{background:#0b0f19;border-bottom-color:rgba(255,255,255,.08)}
  .qs-pill{color:#94a3b8}
  .qs-ico{background:#161e2e;border-color:rgba(255,255,255,.08);box-shadow:none}
  .qs-pill.is-active{color:#fff}
  .qs-pill.is-active .qs-ico{background:linear-gradient(145deg,#312e81,#1e1b4b);border-color:#6366f1;box-shadow:0 4px 14px rgba(99,102,241,.35)}
  .lang-btn.is-active{background:rgba(99,102,241,.22);color:#c7d2fe}
  .jump a,.cl{background:var(--card);color:var(--ink-2)}
  .t-ico{background:#0f172a}
  .tool.shopping{--accent:#818cf8;--accent-soft:rgba(129,140,248,.16);--accent-line:rgba(129,140,248,.45);--accent-ink:#c7d2fe}
  .tool.jmh{--accent:#2dd4bf;--accent-soft:rgba(45,212,191,.15);--accent-line:rgba(45,212,191,.42);--accent-ink:#99f6e4}
  .tool.whisky{--accent:#fbbf24;--accent-soft:rgba(251,191,36,.15);--accent-line:rgba(251,191,36,.42);--accent-ink:#fde68a}
  .tool.pokemon-cards{--accent:#f87171;--accent-soft:rgba(248,113,113,.15);--accent-line:rgba(248,113,113,.42);--accent-ink:#fecaca}
  .cl-name,.foot a{color:var(--ink-2)}
  .t-app{border-color:var(--accent-line)}
  .c-more{color:#c7d2fe;border-color:rgba(255,255,255,.16)}
}
"""

QS_ICON = {
    '🏠': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#fb923c" d="M3 10.5 12 3l9 7.5V20a1.5 1.5 0 0 1-1.5 1.5H14v-6h-4v6H4.5A1.5 1.5 0 0 1 3 20v-9.5z"/><path fill="#fed7aa" d="M10 15.5h4v6h-4z"/></svg>',
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#60a5fa" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#34d399" d="m14.5 4.5 5 5-8.5 8.5-5-5 8.5-8.5z"/><path fill="none" stroke="#059669" stroke-width="1.8" stroke-linecap="round" d="m17 2 5 5M6 18l-3 3m6.5-11.5 3 3"/></svg>',
    '🥃': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#f59e0b" d="M6 10h12l-1 6a4 4 0 0 1-4 3.5h-2A4 4 0 0 1 7 16l-1-6z"/><path fill="none" stroke="#b45309" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" d="M5.5 5h13l-1.5 11a4 4 0 0 1-4 3.5h-2a4 4 0 0 1-4-3.5L5.5 5zM12 19.5V22m-3.5 0h7"/><path fill="#fde68a" d="M9 7.4h4.2l-.3 2.1H9.3z"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#8b5cf6"/><path fill="none" stroke="#ede9fe" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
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
    return f'<nav class="qs-bar" aria-label="{aria}"><div class="qs-row">{"".join(pills)}</div></nav>'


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
    title = '도시 하나로 보기' if lang == 'ko' else 'One city, four tools'
    small = '· 같은 도시의 네 도구' if lang == 'ko' else '· everything for a city on one screen'
    return (f'<section class="cities" id="cities">\n  <h3 class="sec">{esc(title)} <small>{esc(small)}</small></h3>\n'
            + '\n'.join(blocks) + '\n</section>\n')


def page(lang: str, data: dict) -> str:
    shops = sum(data[(t['key'], s)]['n'] for t in TOOLS if t['key'] != 'jmh' for s, _, _ in CITIES)
    clinics = sum(data[('jmh', s)]['n'] for s, _, _ in CITIES)
    total = shops + clinics
    ko = lang == 'ko'
    ko_url, en_url = ORIGIN + '/guides/', ORIGIN + '/guides/en/'
    url = ko_url if ko else en_url

    if ko:
        title = '도쿄·오사카·후쿠오카 가이드 24페이지 — 쇼핑·마운자로·위스키·포켓몬'
        desc = (f'쇼핑·마운자로·위스키·포켓몬 카드의 도쿄·오사카·후쿠오카 가이드를 한국어·영어 24페이지로 모았습니다. '
                f'매장 {shops}곳·클리닉 {clinics}곳의 영업시간·도보·면세·공개가를 도구별·도시별로.')
        og_title = '가이드 24개 — 도쿄·오사카·후쿠오카 한눈에'
        og_desc = f'쇼핑·마운자로·위스키·포켓몬 카드 도시별 가이드 24개. 매장·클리닉 {total}곳의 영업시간·도보·면세·공개가.'
        tw_title = 'jpsave.com — 도시별 가이드 24개'
        tw_desc = '도쿄·오사카·후쿠오카 × 쇼핑·마운자로·위스키·포켓몬 가이드 한 페이지.'
        og_alt = 'jpsave.com 도시별 가이드 24개 — 도쿄·오사카·후쿠오카'
        h1, h1_sub = '전체 가이드', '가이드 12개 · 한국어/영어 24페이지'
        pill = 'ALL GUIDES · KO 12 / EN 12'
        hero_h2 = '쇼핑·마운자로·위스키·포켓몬,<br>도시별 가이드 24페이지'
        hero_sub = '도쿄·오사카·후쿠오카를 도구별로, 같은 도시를 한 번에. 카드를 누르면 가이드가 열립니다.'
        stats = [('도구', '4'), ('도시', '3'), ('가이드', '24'), ('매장·클리닉', f'{total}곳')]
        points = f'{TODAY} 기준 · 가이드 24페이지 = 도시 12개 × 한국어/영어. 영업시간·도보·면세·공개가는 각 가이드에 적힌 확인일 기준입니다.'
        jump_label = '도시로 바로 가기'
        jump = ''.join(f'<a href="#city-{s}">{esc(c)} <em>{sum(data[(t["key"], s)]["n"] for t in TOOLS)}</em></a>'
                       for s, c, _ in CITIES)
        foot_src = (f'출처: 각 도구 앱의 매장·클리닉 데이터와 Google 지도 영업시간(2026-11-28~29), '
                    f'클리닉 공개가(2026-11 확인), 포켓몬 카드 시세 스냅숏(2026-12-08). '
                    f'가이드의 수치는 각 페이지에서 확인한 값이며 매장·가격은 바뀔 수 있습니다. '
                    f'판매·중개·의료 알선을 하지 않는 정보 사이트입니다.')
        foot_links = '<a href="/">jpsave.com 홈</a> · <a href="/privacy/">개인정보처리방침 · 면책</a>'
        item_name = 'jpsave.com 도시별 가이드 12개 (한국어)'
    else:
        title = 'Tokyo, Osaka & Fukuoka guides — 24 pages, four tools'
        desc = (f'Every Tokyo, Osaka and Fukuoka guide of the shopping, mounjaro, whisky and Pokémon card '
                f'tools on one page: 24 pages in Korean and English, covering {shops} shops and {clinics} '
                f'clinics with hours, walk times, tax-free status and published prices.')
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
        stats = [('Tools', '4'), ('Cities', '3'), ('Guides', '24'), ('Places', str(total))]
        points = f'Checked {TODAY} · 24 pages = 12 city guides in Korean and English. Hours, walk times, tax-free status and prices are as of the date on each guide.'
        jump_label = 'Jump to a city'
        jump = ''.join(f'<a href="#city-{s}">{esc(en_c)} <em>{sum(data[(t["key"], s)]["n"] for t in TOOLS)}</em></a>'
                       for s, _, en_c in CITIES)
        foot_src = ('Sources: shop and clinic data from each tool, Google Maps hours (2026-11-28 to 29), '
                    'clinic published prices (checked 2026-11), Pokémon card price snapshot (2026-12-08). '
                    'Figures are as checked on each guide; shops and prices change. '
                    'An information site — no sales, brokerage or medical referrals.')
        foot_links = '<a href="/en/">jpsave.com home</a> · <a href="/privacy/">Privacy &amp; disclaimer</a>'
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
<meta name="theme-color" content="#f6f7fb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0f19" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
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
    <img class="logo" src="/jpsave-logo.png" alt="jpsave.com" width="40" height="40" decoding="async">
    <div class="brand-text">
      <h1>{esc(h1)}</h1>
      <p>{esc(h1_sub)}</p>
    </div>
    <div class="lang-switch" role="group" aria-label="Language">
      <a class="{switch_ko}" href="{ko_url}" hreflang="ko">한국어</a>
      <a class="{switch_en}" href="{en_url}" hreflang="en">EN</a>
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

{''.join(tool_section(t, lang, data) for t in TOOLS)}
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
