#!/usr/bin/env python3
"""Build the editorial pages of jpsave.com:

    /about/                     site introduction (who/what/how facts are checked)
    /terms/                     terms of use
    /guides/<slug>/             in-depth Korean guides (13 articles)

Article bodies live in tools/guides_src/<slug>.html (HTML fragments: <section>, <h2>,
<p>, <table>, <ul>). This script wraps them in the shared JP-SAVE editorial shell
(white page, PretendardQS, TOC, sources, related-tool buttons, footer nav, AdSense).

Run:  python3 tools/make_editorial_pages.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = Path(__file__).resolve().parent / 'guides_src'
ORIGIN = 'https://jpsave.com'
TODAY = '2026-12-22'
# about / terms were updated on this date (the 13 in-depth articles keep their 2026-12-22 check date).
UPDATED = '2026-12-26'
ADSENSE = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
           '?client=ca-pub-2489401647123304" crossorigin="anonymous"></script>')
GOAT = ('<script data-goatcounter="https://swbae12345.goatcounter.com/count"\n'
        '        async src="https://gc.zgo.at/count.js"></script>')

FONT = ("'PretendardQS','Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,"
        "'Apple SD Gothic Neo','Malgun Gothic','Hiragino Sans','Noto Sans KR',system-ui,sans-serif")

DOC_CSS = """
@font-face{font-family:'PretendardQS';src:url('/fonts/pretendard-qs.woff2') format('woff2');font-weight:45 920;font-style:normal;font-display:swap}
:root{--bg:#f7f7f8;--card:#ffffff;--ink:#111111;--ink-2:#3f3f46;--muted:#71717a;--line:#e4e4e7;--line-soft:#f4f4f5;--gold:#c9a24d;--warn:#fff7ed;--warn-line:#fed7aa;--warn-ink:#9a3412}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:%FONT%;font-size:15px;line-height:1.75;letter-spacing:-.012em;word-break:keep-all;overflow-wrap:break-word;-webkit-font-smoothing:antialiased}
a{color:inherit}
.wrap{max-width:760px;margin:0 auto;padding:0 16px 44px}
@media(min-width:680px){body{background:#ececee}.wrap{background:var(--bg);box-shadow:0 0 0 1px rgba(17,17,17,.05),0 18px 60px rgba(17,17,17,.10);padding:0 26px 48px}}
.topbar{position:sticky;top:0;z-index:20;display:flex;align-items:center;justify-content:space-between;gap:6px;padding:10px 0 9px;background:linear-gradient(var(--bg) 82%,rgba(247,247,248,0));margin-bottom:6px}
.brand{display:inline-flex;align-items:center;gap:6px;text-decoration:none;font-weight:900;font-size:15px;letter-spacing:-.04em;flex:0 0 auto;white-space:nowrap}
.brand img{width:28px;height:28px;border-radius:50%;display:block}
.topnav{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end;min-width:0}
.topnav a{display:inline-flex;align-items:center;gap:4px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 8px;font-size:11px;font-weight:800;color:var(--ink-2);text-decoration:none;white-space:nowrap}
.topnav a:hover{border-color:var(--ink);color:var(--ink)}
.crumb{font-size:12px;color:var(--muted);font-weight:700;margin:2px 0 10px}
.crumb a{color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--line)}
.kicker{display:inline-block;font-size:11.5px;font-weight:800;letter-spacing:.02em;color:#7c5a12;background:#fbf3df;border:1px solid #ecd6a3;border-radius:999px;padding:4px 11px}
h1{font-size:26px;line-height:1.32;letter-spacing:-.04em;font-weight:850;margin:10px 0 8px}
.lead{margin:0 0 8px;color:var(--ink-2);font-size:15px;line-height:1.7}
.meta{margin:0 0 6px;font-size:12px;color:var(--muted);font-weight:700}
.toc{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:13px 16px;margin:16px 0 20px;box-shadow:0 1px 2px rgba(17,17,17,.04)}
.toc b{display:block;font-size:12px;color:var(--muted);letter-spacing:.06em;margin-bottom:6px}
.toc ol{margin:0;padding-left:19px;font-size:13.5px;font-weight:700}
.toc li{margin:3px 0}
.toc a{color:var(--ink-2);text-decoration:none}
.toc a:hover{color:var(--gold);text-decoration:underline}
article section{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 17px 8px;margin:0 0 12px;box-shadow:0 1px 2px rgba(17,17,17,.04)}
article h2{font-size:18px;line-height:1.4;letter-spacing:-.03em;font-weight:830;margin:0 0 10px;display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
article h2 .n{font-size:12px;font-weight:800;color:#9a7a2e;font-variant-numeric:tabular-nums}
article h3{font-size:15.5px;letter-spacing:-.025em;font-weight:800;margin:14px 0 6px}
article p,article li{font-size:14.5px;color:var(--ink-2);line-height:1.78}
article p{margin:0 0 10px}
article ul,article ol{margin:0 0 11px;padding-left:19px}
article li{margin:0 0 5px}
article b,article strong{color:var(--ink);font-weight:780}
article a{color:#1d4ed8;text-underline-offset:2px}
.tbl{overflow-x:auto;margin:8px 0 12px;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.55}
th,td{border-bottom:1px solid var(--line);padding:8px 7px;text-align:left;vertical-align:top;word-break:keep-all}
thead th{background:var(--line-soft);font-weight:800;color:var(--ink);white-space:nowrap}
tbody th{font-weight:750;color:var(--ink);background:#fafafa}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.callout{background:var(--warn);border:1px solid var(--warn-line);border-radius:12px;padding:11px 13px;margin:8px 0 12px}
.callout p{margin:0;color:var(--warn-ink);font-size:13.5px}
.note{background:var(--line-soft);border-radius:12px;padding:10px 13px;margin:8px 0 12px;font-size:13px;color:var(--muted)}
.note p{font-size:13px;margin:0 0 6px;color:var(--ink-2)}
.note p:last-child{margin:0}
.checklist{list-style:none;padding:0;margin:4px 0 12px}
.checklist li{position:relative;padding-left:24px;margin:0 0 6px}
.checklist li::before{content:'☑';position:absolute;left:0;top:0;font-size:14px;color:#9a7a2e;font-weight:900}
.calc{background:#f8fafc;border:1px solid #dbe3ee;border-radius:12px;padding:11px 13px;margin:8px 0 12px;font-size:13.5px}
.calc p{margin:0 0 5px;font-size:13.5px}
.sources{margin-top:16px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px 8px}
.sources h2{font-size:14px;margin:0 0 8px;font-weight:800}
.sources ul{margin:0 0 8px;padding-left:18px}
.sources li{font-size:12px;color:var(--muted);line-height:1.65;margin:0 0 4px}
.related{margin-top:14px}
.related b{display:block;font-size:12px;color:var(--muted);letter-spacing:.05em;margin:0 0 8px}
.rel-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.rel{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:11px 13px;text-decoration:none;box-shadow:0 1px 2px rgba(17,17,17,.04)}
.rel:hover{border-color:var(--gold)}
.rel strong{display:block;font-size:13.5px;font-weight:800;letter-spacing:-.02em}
.rel span{display:block;font-size:11.5px;color:var(--muted);margin-top:2px;line-height:1.4}
footer.site-foot{margin:26px 0 0;border-top:1px solid var(--line);padding-top:15px;font-size:12px;color:var(--muted);line-height:1.7}
footer.site-foot p{margin:0 0 7px}
.foot-nav{display:flex;flex-wrap:wrap;gap:6px 10px;font-weight:800}
.foot-nav a{color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--line)}
.foot-nav a:hover{color:var(--gold);border-color:var(--gold)}
.back-home{display:inline-flex;align-items:center;gap:6px;margin-top:10px;font-size:13px;font-weight:800;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:9px 14px;text-decoration:none}
.back-home:hover{border-color:var(--gold);color:var(--gold)}
""".replace('%FONT%', FONT)

FOOTER_HTML = """  <footer class="site-foot">
    <p class="foot-nav"><a href="/about/">소개</a> · <a href="/terms/">이용약관</a> · <a href="/privacy/">개인정보처리방침</a> · <a href="/guides/">가이드</a></p>
    <p>jpsave.com은 판매·중개·의료 알선을 하지 않는 무료 정보 사이트입니다. 가격·영업시간·규정은 확인한 시점 기준이며 실제와 다를 수 있습니다.</p>
    <p><a href="/">jpsave.com 홈</a></p>
  </footer>
"""


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def topbar(active: str = '') -> str:
    return """<div class="topbar">
  <a class="brand" href="/"><img src="/jpsave-logo.png" alt="JP-SAVE 로고" width="28" height="28"><span>JP-SAVE</span></a>
  <nav class="topnav" aria-label="사이트 안내">
    <a href="/guides/">가이드</a>
    <a href="/about/">소개</a>
    <a href="/terms/">이용약관</a>
    <a href="/privacy/">개인정보</a>
  </nav>
</div>"""


def doc_page(*, path: str, title: str, desc: str, kicker: str, h1: str, lead: str,
             crumb: str, body: str, ld: dict, updated: bool = True, date: str = None) -> str:
    date = date or TODAY
    url = ORIGIN + path
    ld_txt = json.dumps(ld, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#ffffff">
<meta name="color-scheme" content="light">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ko" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="jpsave.com">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ko_KR">
<meta property="og:image" content="{ORIGIN}/img/og/home-ko.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="icon" type="image/png" href="/jpsave-logo.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" as="font" type="font/woff2" href="/fonts/pretendard-qs.woff2" crossorigin>
<script type="application/ld+json">{ld_txt}</script>
<style>{DOC_CSS}</style>
{ADSENSE}
</head>
<body>
<div class="wrap">
{topbar()}
  <nav class="crumb" aria-label="Breadcrumb"><a href="/">홈</a> › {crumb}</nav>
  <header>
    <span class="kicker">{esc(kicker)}</span>
    <h1>{esc(h1)}</h1>
    <p class="lead">{lead}</p>
    <p class="meta">확인·개정 {date} · jpsave.com 편집</p>
  </header>
  <main>
{body}
  </main>
{FOOTER_HTML}
</div>
{GOAT}
</body>
</html>
"""


# ----------------------------------------------------------------- about / terms
def make_about() -> str:
    body = SRC.joinpath('about_body.html').read_text(encoding='utf-8')
    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'AboutPage', '@id': ORIGIN + '/about/#page', 'url': ORIGIN + '/about/',
             'name': '사이트 소개 — jpsave.com', 'inLanguage': 'ko', 'dateModified': UPDATED,
             'isPartOf': {'@type': 'WebSite', 'name': 'jpsave.com', 'url': ORIGIN + '/'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': '소개', 'item': ORIGIN + '/about/'},
            ]},
        ],
    }
    return doc_page(
        path='/about/', title='사이트 소개 — jpsave.com | 데이터 출처·검증·운영 방식',
        desc=('jpsave.com(일본 쇼핑·마운자로·위스키·포켓몬 카드샵·명품·시계 절약 도우미)의 운영 목적, '
              '데이터 수집·검증 방식, 가격·할인 산출 방식, 광고(Google AdSense)·제휴 링크 투명성 고지, '
              '오류 제보 경로를 안내합니다.'),
        kicker='ABOUT JP-SAVE', h1='jpsave.com, 어떤 사이트이고 어떻게 만드나요?',
        lead='일본 여행·쇼핑 전에 값을 미리 확인하려고 만든 무료 정보 사이트입니다. 어떤 자료를 어디서 가져와 '
             '어떻게 확인하는지, 계산은 어떤 식으로 하는지, 광고와 제휴가 어디에 붙는지 투명하게 적었습니다.',
        crumb='<span>소개</span>', body=body, ld=ld, date=UPDATED)
    # body already carries the article markup inside <main>


def make_terms() -> str:
    body = SRC.joinpath('terms_body.html').read_text(encoding='utf-8')
    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'WebPage', '@id': ORIGIN + '/terms/#page', 'url': ORIGIN + '/terms/',
             'name': '이용약관 — jpsave.com', 'inLanguage': 'ko', 'dateModified': UPDATED,
             'isPartOf': {'@type': 'WebSite', 'name': 'jpsave.com', 'url': ORIGIN + '/'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': '이용약관', 'item': ORIGIN + '/terms/'},
            ]},
        ],
    }
    return doc_page(
        path='/terms/', title='이용약관 — jpsave.com',
        desc=('jpsave.com 이용약관: 서비스 성격(무료 정보, 판매·중개·의료 알선 아님), 정보의 정확성과 변경, '
              '면세·세관·의료·투자·환율 면책, 지식재산권과 출처 표시, 외부 링크·제휴 고지, 약관 변경과 문의 경로.'),
        kicker='TERMS OF USE · 시행일 2026-12-26', h1='이용약관',
        lead='jpsave.com과 그 아래 다섯 개의 일본 여행 도우미(쇼핑·마운자로·위스키·포켓몬 카드샵·명품·패션·시계) 및 '
             '심화 가이드를 이용할 때 적용되는 조건입니다. 회원가입과 결제가 없는 무료 정보 사이트입니다.',
        crumb='<span>이용약관</span>', body=body, ld=ld, date=UPDATED)


# ----------------------------------------------------------------- articles
ARTICLES = [
    dict(slug='tax-free', cat='면세·통관',
         title='일본 쇼핑 면세 완벽 가이드 (2026-11-01 리펀드 시행) — 환급 조건·계산·출국 절차',
         h1='일본 쇼핑 면세 완벽 가이드 — 2026년 11월 1일부터 달라진 리펀드 방식',
         kicker='GUIDE 01 · 면세·통관', read_min=7,
         desc=('2026-11-01부터 일본 소비세 면세는 매장에서 바로 빼주는 방식이 아니라, 세금 포함 가격으로 결제하고 '
               '출국 때 세관 확인을 거쳐 돌려받는 리펀드(환급) 방식입니다. 조건(같은 날 같은 매장 세전 5,000엔), '
               '90일 규칙, 소모품 특수포장 폐지, 출국 공항 절차, 계산 예시, 체크리스트를 정리했습니다.'),
         lead='2026년 11월 1일 구매분부터 일본의 소비세 면세 제도가 리펀드(환급) 방식으로 바뀌었습니다. '
              '매장에서 빼주던 10%가 사라진 것이 아니라, "세금 포함으로 결제 → 출국 때 세관 확인 → 환급" 순서로 '
              '바뀐 것입니다. 바뀐 기준과 자주 걸리는 부분을 공식 안내 기준으로 정리했습니다.',
         related=[('/shopping/?tab=calc', '면세·쿠폰 계산기', '5,500엔 기준·쿠폰·환급'),
                  ('/shopping/', '일본 쇼핑 절약 도우미', '매장 18곳·인기템 20종'),
                  ('/guides/drugstore-coupons/', '드럭스토어 쿠폰 전략', '쿠폰 6종 비교'),
                  ('/guides/korea-customs-guide/', '한국 귀국 세관 가이드', '800달러·신고')],
         sources=[
             '国税庁, 「輸出物品販売場制度は令和8年11月1日からリファンド方式に移行します」 (2025年4月 발행 팸플릿)',
             '国税庁, 「輸出物品販売場制度に関するQ&A（リファンド方式）」 (令和8年7月, 消費税室)',
             '観光庁 消費税免税店サイト 「旅行者向け特設ページ」 (2026-11-01 이후 안내)',
             'Japan Customs, “Tax Exemption (Refund) Program for Foreign Visitors”',
             '관세청 여행자 휴대품 통관 안내 (2026-12-22 확인)',
         ]),
    dict(slug='drugstore-coupons', cat='쇼핑',
         title='일본 드럭스토어 할인·쿠폰 실전 전략 — 돈키호테·마츠키요·스기·선드럭·츠루하·빅카메라 비교',
         h1='일본 드럭스토어 할인·쿠폰 실전 전략 — 6개 매장 쿠폰 비교와 계산 예시',
         kicker='GUIDE 02 · 쇼핑', read_min=7,
         desc=('돈키호테·마츠모토키요시·스기약국·빅카메라·선드럭·츠루하 드럭의 공식 할인 쿠폰 조건(금액 구간·만료일·'
               '면세 중복 여부)을 비교하고, 쿠폰과 리펀드(환급) 10%가 겹치면 실제 부담이 얼마인지 계산 예시로 풀었습니다.'),
         lead='일본 드럭스토어는 같은 물건도 어느 매장에서 어떤 쿠폰을 쓰느냐에 따라 5~15%가 달라집니다. '
              '6개 대표 체인의 공식 쿠폰 조건과 금액 기준(세전·세금 포함)을 나란히 놓고, 쿠폰과 면세 환급을 '
              '같이 쓸 때 실제 결제액이 얼마가 되는지 계산 예시로 풀었습니다.',
         related=[('/shopping/', '일본 쇼핑 절약 도우미', '인기템 20종 최저가 매장'),
                  ('/shopping/?tab=shops', '매장 18곳 목록', '영업시간·면세·도보'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '2026-11-01 리펀드'),
                  ('/guides/airport-duty-free/', '공항 면세점 활용법', '사전예약·가격 비교')],
         sources=[
             '돈키호테 공식 할인 쿠폰 포털 (japanportal.donki-global.com, 2026-12-21 확인)',
             '마츠모토키요시·코코카라파인 공식 쿠폰 페이지 (kr.matsumotokiyoshi.net/coupon, 2026-12-21 확인)',
             '스기약국 공식 쿠폰 페이지 (sugi-net.jp/kr/coupon, 2026-12-21 확인)',
             '빅카메라·선드럭·츠루하 드럭 공식 쿠폰 페이지 (LIVE JAPAN 공식 제휴 페이지, 2026-12-21 확인)',
             '国税庁·観光庁 리펀드 방식 안내 (2026-11-01 시행)',
         ]),
    dict(slug='airport-duty-free', cat='면세·통관',
         title='나리타·하네다 공항 면세점 활용법 — 사전 예약 할인과 시내 매장 가격 비교',
         h1='나리타·하네다 공항 면세점 활용법 — 5개 사전예약 사이트와 시내 매장 비교',
         kicker='GUIDE 03 · 면세·통관', read_min=7,
         desc=('나리타·하네다 공항 면세점(출국심사 후)의 구조와 Fa-So-La·JAL DUTYFREE·ANA DUTY FREE 등 5개 공식 '
               '사전예약 사이트의 할인·마감 조건을 정리하고, 시내 드럭스토어(쿠폰+면세)와 공항 면세 가격을 '
               '어떻게 비교할지 계산 예시와 체크리스트로 안내합니다.'),
         lead='공항 면세점은 값을 똑같이 세금 없이 사는 곳이 아니라, "어디서·언제·어떤 할인으로 사느냐"가 '
              '다른 곳입니다. 나리타·하네다의 출국 면세점 구조와 공식 사전예약 사이트 5곳의 조건, 시내 '
              '드럭스토어와의 가격 비교법을 정리했습니다.',
         related=[('/shopping/?tab=duty-free', '공항 면세 29종', '사진·면세가·예약 링크'),
                  ('/shopping/?tab=calc', '면세·쿠폰 계산기', '담은 품목으로 바로 계산'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '시내 면세 리펀드'),
                  ('/whisky/?tab=tax', '위스키 면세·세금 계산', '2L·US$400 기준')],
         sources=[
             'Fa-So-La 成田空港 免税店 公式 사이트 (fasola-shop.com) — 사전예약 5%·예약 기간 2026-12 확인',
             'JAL DUTYFREE 공식 이용가이드·할인특전 (成田第2·羽田第3, 2026-12-02 확인)',
             'ANA DUTY FREE SHOP 공식 이용가이드 (2026-12-02 확인)',
             '観光庁 消費税免税店サイト 및 国税庁 리펀드 안내 (2026-11-01 시행)',
             'jpsave.com 쇼핑 도우미 공항 면세 데이터 (2026-12-21 확인)',
         ]),
    dict(slug='whisky-import-tax', cat='위스키',
         title='일본 위스키 한국 반입 세금 계산 가이드 — 2L·US$400 면세 한도와 초과 세액 예시',
         h1='일본 위스키 구매 & 한국 반입 세금 계산 — 2L·US$400, 넘으면 얼마 내나',
         kicker='GUIDE 04 · 위스키', read_min=7,
         desc=('한국 입국 시 주류 면세 한도(합계 2리터 이하·미화 400달러 이하, 병 수 제한 없음)와 초과 시 '
               '관세 20%·주세 72%·교육세 30%·부가세 10%의 4단계 복합세율, 자진신고 30% 감면(최대 20만 원)을 '
               '실제 계산 예시로 풀었습니다.'),
         lead='일본에서 위스키를 사 올 때 가장 많이 하는 실수가 "2병까지는 괜찮다"거나 "400달러를 넘으면 '
              '넘은 만큼만 세금을 낸다"고 생각하는 것입니다. 2025년 3월부터는 병 수 제한이 없어진 대신 '
              '용량과 금액을 둘 다 따지고, 넘으면 그 병 값 전체에 세금이 붙습니다.',
         related=[('/whisky/?tab=tax', '위스키 세금 계산기', '병별로 입력해 바로 계산'),
                  ('/whisky/', '일본 위스키 절약 도우미', '리쿼샵 23곳·시세 24종'),
                  ('/guides/whisky-city-guide/', '도시별 위스키 성지', '도쿄·오사카·후쿠오카'),
                  ('/guides/korea-customs-guide/', '한국 귀국 세관 가이드', '800달러·향수·신고')],
         sources=[
             '관세청 「여행자 및 승무원 휴대품 통관에 관한 고시」 (관세청고시 제2026-16호, 2026-04-01 시행) 제18·19조',
             '관세법 시행규칙 제48조 (주류 2L·US$400 별도 면세)',
             '관세청 여행자 휴대품 예상 세액 조회 시스템 안내 (2026-12-22 확인)',
             '관세법 제96조 제2항(자진신고 30% 경감, 20만 원 한도)·제241조 제5항(가산세 40%)',
             '관세율표·주세법·교육세법 (위스키 관세 20%, 주세 72%, 교육세 30%, 부가세 10%)',
         ]),
    dict(slug='whisky-city-guide', cat='위스키',
         title='도쿄·오사카·후쿠오카 위스키 성지 비교 — 리쿼마운틴·빅카메라·돈키호테 구매 팁',
         h1='도쿄·오사카·후쿠오카 위스키 성지 비교 — 23곳을 도시별·용도별로',
         kicker='GUIDE 05 · 위스키', read_min=7,
         desc=('도쿄 12곳·오사카 6곳·후쿠오카 5곳의 리쿼샵을 리쿼마운틴·빅카메라·돈키호테·야마야 등 체인별 '
               '특징과 면세 여부, 역에서 도보 시간으로 비교했습니다. 어디서 어떤 위스키를 사야 하는지 정리했습니다.'),
         lead='도쿄·오사카·후쿠오카의 위스키 매장은 종류가 많은 리쿼마운틴과 쿠폰·면세가 강한 빅카메라, '
              '늦게까지 여는 돈키호테, 가성비 좋은 야마야로 역할이 나뉩니다. 사이트에 정리한 23곳을 '
              '체인별·도시별로 비교하고, 상황에 맞는 구매 동선을 짚었습니다.',
         related=[('/whisky/?tab=shops', '리쿼샵 23곳 지도', '영업시간·도보·면세'),
                  ('/whisky/?tab=prices', '위스키 24종 시세', '한국가 vs 일본가'),
                  ('/guides/whisky-import-tax/', '위스키 반입 세금 계산', '2L·US$400·초과 세액'),
                  ('/whisky/tokyo/', '도쿄 위스키 가이드', '12곳·대표 병 시세')],
         sources=[
             'jpsave.com 위스키 도우미 매장 데이터 (2026-11-30 Google 지도 영업시간 확인)',
             '각 매장 공개 안내(리쿼마운틴·빅카메라·돈키호테·야마야·시나노야·하세가와 사케텐 등)',
             '빅카메라 공식 할인 쿠폰 (주류 3% + 면세 10%, 2027-04-30까지, 2026-12-21 확인)',
         ]),
    dict(slug='pokemon-cards-guide', cat='포켓몬 카드',
         title='포켓몬·원피스 카드 일본 구매 & 한국 시세 비교 가이드 — 공인 매장·PSA 등급·면세',
         h1='포켓몬·원피스 카드 일본 구매 & 한국 시세 비교 — 어디서, 얼마에, 어떻게',
         kicker='GUIDE 06 · 포켓몬 카드', read_min=8,
         desc=('일본 카드숍 23곳의 역할(미개봉 팩·싱글·PSA 감정품·가챠)과 일본·한국 시세 비교 방법, '
               'PSA 등급 접수 경로와 비용(Value $39.99·Bulk $31.99·국내 BRG), 면세와 한국 반입 800달러 기준까지 '
               '정리했습니다.'),
         lead='일본 카드숍은 파는 물건이 다릅니다. 미개봉 박스·팩은 카드숍이나 포켓몬 센터, 싱글은 카드숍별 '
              '가격 차이가 크고, PSA 감정품은 취급하는 곳이 적습니다. 어디서 무엇을 사면 좋은지, 한국 시세와 '
              '비교해 손익을 보는 법, PSA 접수 비용까지 정리했습니다.',
         related=[('/pokemon-cards/?tab=rank', '포켓몬 카드 시세', '3,793종·28세트'),
                  ('/pokemon-cards/?tab=psa', 'PSA 10 vs 미등급', '등급별 시세 비교'),
                  ('/pokemon-cards/?tab=shops', '카드숍 23곳', '도쿄·오사카·후쿠오카·나고야'),
                  ('/pokemon-cards/?tab=promo', '프로모 카드 25건', '포켓몬·원피스 행사')],
         sources=[
             'jpsave.com 포켓몬 카드샵 도우미 스냅숏 (2026-12-22 09:00 KST, TCGdex·PriceCharting 시세)',
             'PSA 공식 요금 안내 (Value $39.99, Bulk $31.99, Collectors Club $149/년, 2026-12-15 확인)',
             '관세청 여행자 휴대품 통관 안내 (기본면세 800달러, 2026-12-22 확인)',
             '국내 BRG 그레이딩 안내 (20장 이상 벌크 장당 13,800원, 2026-12-15 확인)',
         ]),
    dict(slug='transport-esim', cat='교통·통신',
         title='일본 여행 교통·통신 절약 체크리스트 — eSIM vs 로밍 vs 유심, 스카이라이너·공항철도 비용',
         h1='일본 여행 부록: 교통·통신 절약 체크리스트 — eSIM과 공항철도 요금 비교',
         kicker='GUIDE 07 · 교통·통신', read_min=7,
         desc=('일본 여행 데이터 요금을 eSIM·통신사 로밍·현지 유심·포켓와이파이로 비교하고, 나리타(스카이라이너 '
               '2,580엔·할인 2,310엔)와 하네다(게이큐 330엔·모노레일 520엔) 공항철도 요금·소요시간을 '
               '2026년 12월 기준으로 정리했습니다.'),
         lead='일본 4박 5일 기준으로 데이터 요금은 eSIM이 2,100~3,100원, 통신사 로밍은 25,000~29,000원 '
              '선입니다. 공항에서 시내로 나가는 철도도 나리타와 하네다에서 갈립니다. 출국 전에 정해야 하는 '
              '교통·통신 항목을 한 번에 비교했습니다.',
         related=[('/guides/hotel-hidden-costs/', '숙소 숨은 비용 줄이기', '숙박세·보관·체크인'),
                  ('/guides/yen-exchange/', '엔화 환율·실구매가 계산', '트래블카드·수수료'),
                  ('/guides/tokyo-shopping-route/', '도쿄 실전 동선', '쇼핑·위스키·카드'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '2026-11-01 리펀드')],
         sources=[
             '게이세이 전철 스카이라이너 공식 요금·할인 티켓 안내 (2026-11-29 확인)',
             '게이세이 2026-11-06 보도자료 (2027-03-13부터 스카이라이너 요금 성인 200엔 인상 예정)',
             '하네다공항·게이큐·도쿄 모노레일 공식 안내 (2026-11-24 확인)',
             'SK텔레콤·KT·LG유플러스 공식 로밍 요금 (2026-12-20 확인), eSIM 판매가 (2026-12-22 확인)',
         ]),
    dict(slug='hotel-hidden-costs', cat='숙소·환율',
         title='일본 숙소 숨은 비용 줄이기 — 숙박세·입욕세·체크인·수하물 보관 전략',
         h1='일본 숙소 예약 시 숨은 비용 줄이기 — 숙박세·입욕세·보관·조식',
         kicker='GUIDE 08 · 숙소·환율', read_min=7,
         desc=('도쿄·오사카·후쿠오카·교토·삿포로의 1인 1박 숙박세와 2027년 도쿄 정률 3% 개정, 입욕세, '
               '세금 별도 표시·현장 결제, 체크인 전후 수하물 보관과 택배 운반으로 숨은 비용을 줄이는 방법을 '
               '정리했습니다.'),
         lead='일본 숙소 요금표에 적힌 금액이 실제 결제액과 다른 경우가 많습니다. 숙박세와 입욕세가 현장에서 '
              '따로 붙고, 세금 별도 표시·조식·늦은 체크인·수하물 보관에서 비용이 새어 나갑니다. 도시별 '
              '숙박세 기준과 숨은 비용을 줄이는 방법을 정리했습니다.',
         related=[('/shopping/?tab=hotels', '쇼핑하기 좋은 숙소', '도보 5분 안팎·제휴 링크'),
                  ('/guides/yen-exchange/', '엔화 환율·실구매가 계산', '트래블카드·수수료'),
                  ('/guides/transport-esim/', '교통·통신 절약 체크리스트', 'eSIM·공항철도'),
                  ('/guides/korea-customs-guide/', '한국 귀국 세관 가이드', '800달러·신고')],
         sources=[
             '도쿄도 주세국 숙박세 안내 (2026-12-08 확인) — 2027-04-01 숙박분부터 3% 정률',
             '오사카부 숙박세 안내 (2025-09-01 숙박분부터 개정 요율)',
             '후쿠오카시·후쿠오카현 숙박세 안내 (2020-04-01부터)',
             '교토시 숙박세 안내 (2026-03-01 개정), 삿포로시 숙박세 안내 (2026-04-01부터)',
         ]),
    dict(slug='yen-exchange', cat='숙소·환율',
         title='엔화 환율 변동 시 일본 쇼핑 실구매가 계산법 — 트래블카드·환전 우대·해외결제 수수료 비교',
         h1='엔화 환율과 일본 쇼핑 실구매가 계산법 — 환전 수수료가 숨어 있는 곳',
         kicker='GUIDE 09 · 숙소·환율', read_min=7,
         desc=('매매기준율과 현찰 살 때 스프레드의 차이, 은행 창구·앱 우대·트래블카드(트래블월렛·트래블로그 등)의 '
               '환전 비용을 10만 엔 기준으로 비교하고, 면세 환급·쿠폰을 반영한 실구매가 계산 공식을 예시로 풀었습니다.'),
         lead='"환율 우대 90%"는 엔화 값을 90% 깎아준다는 뜻이 아닙니다. 기준 환율에 붙는 수수료(스프레드)를 '
              '줄여주는 말입니다. 같은 날 같은 금액을 바꿔도 방법에 따라 10만 엔에 1만 4천 원 넘게 차이가 납니다. '
              '환전·해외결제 수수료 구조와 실구매가 계산법을 정리했습니다.',
         related=[('/whisky/?tab=prices', '위스키 한일 시세', '원화 환산 비교'),
                  ('/shopping/?tab=calc', '면세·쿠폰 계산기', '환급 반영 결제액'),
                  ('/pokemon-cards/?tab=fx', 'JPY/KRW/USD 환율 환산', '카드 시세 환산'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '2026-11-01 리펀드')],
         sources=[
             '하나은행 고시환율 (2026-12-11 1회차, 매매기준율 100엔당 816.53원·현찰 살 때 830.81원)',
             '트래블월렛·하나 트래블로그·신한 SOL트래블·KB 트래블러스·토스뱅크 공식 안내 (2026-12-01~14 확인)',
             '일본 유초은행·세븐은행·이온은행 ATM 해외카드 안내 (2026-12-12 확인)',
             'ExchangeRate-API 공개 환율 (jpsave.com 계산기 사용)',
         ]),
    dict(slug='mounjaro-customs', cat='면세·통관',
         title='일본 의약품·마운자로 한국 반입 체크리스트 — 세관 규정·영문 처방전·기내 반입',
         h1='일본 의약품·마운자로 한국 반입 체크리스트 — 절차와 서류만 정리',
         kicker='GUIDE 10 · 면세·통관', read_min=7,
         desc=('2026-11-12부터 해외에서 정상 처방·구매한 자가치료용 의약품은 최대 6병(초과 시 용법상 3개월 '
               '복용량)까지 본인 휴대 반입이 가능합니다. 관세청·식약처 기준과 기내 보냉·영문 처방전·세관 신고 '
               '절차를 사실 정보만 정리했습니다. 의료 조언이 아닙니다.'),
         lead='이 페이지는 복용법·효능·구매를 권하지 않습니다. 해외에서 정상적으로 처방받은 자가치료용 의약품을 '
              '한국으로 가져올 때 확인할 절차(반입 수량 기준, 세관 신고, 기내 보냉·보안검색, 서류)만 공식 '
              '안내 기준으로 정리했습니다. 복용과 처방은 의료진이 결정합니다.',
         related=[('/Japan-mounjaro-helper/', '일본 마운자로 절약 도우미', '클리닉 11곳 공개가'),
                  ('/Japan-mounjaro-helper/?tab=import', '기내 반입 체크리스트', '보냉·서류 준비'),
                  ('/guides/korea-customs-guide/', '한국 귀국 세관 가이드', '800달러·신고'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '처방약·면세 대상 아님')],
         sources=[
             '식품의약품안전처·관세청 보도자료 (2026-11-11 배포, 2026-11-12 시행) — 자가 치료용 의약품 휴대 반입 허용',
             '관세청 여행자 휴대품 통관 안내 — 의약품 자가사용 인정기준(6병 또는 3개월 복용량)',
             '관세법 시행규칙 제45조 제2항 제1호, 수입통관 사무처리에 관한 고시 별표 11',
             '국토교통성·나리타공항 액체류 기내 반입 규정 (보냉제 100g 이하·1L 지퍼백)',
             'jpsave.com 마운자로 도우미 반입 체크리스트 (2026-12-07 갱신)',
         ]),
    dict(slug='tokyo-shopping-route', cat='도시 동선',
         title='도쿄 쇼핑·위스키·카드 실전 동선 — 우에노·아키하바라·긴자·신주쿠 반나절 코스',
         h1='도쿄 실전 동선 — 쇼핑·위스키·포켓몬 카드를 하루에 도는 방법',
         kicker='GUIDE 11 · 도시 동선', read_min=7,
         desc=('도쿄의 드럭스토어·돈키호테·리쿼샵·포켓몬 카드숍을 우에노·아키하바라·긴자·유라쿠초·신주쿠·'
               '시부야 구역별로 묶어 도보 시간·영업시간·면세 여부와 함께 반나절 코스로 정리했습니다.'),
         lead='도쿄는 같은 체인이라도 지점마다 영업시간과 면세 여부가 다릅니다. 우에노·아키하바라·긴자·신주쿠를 '
              '축으로 묶으면 하루 안에 드럭스토어 쇼핑, 위스키 구매, 포켓몬 카드 나들이를 모두 돌 수 있습니다. '
              '사이트에 정리한 도쿄 매장을 구역별로 엮어 동선으로 만들었습니다.',
         related=[('/shopping/tokyo/', '도쿄 쇼핑 가이드', '매장 8곳·면세·도보'),
                  ('/whisky/tokyo/', '도쿄 위스키 가이드', '리쿼샵 12곳'),
                  ('/pokemon-cards/tokyo/', '도쿄 포켓몬 가이드', '카드숍 12곳'),
                  ('/guides/drugstore-coupons/', '드럭스토어 쿠폰 전략', '쿠폰 6종 비교')],
         sources=[
             'jpsave.com 도쿄 도시별 가이드 (쇼핑 8곳·위스키 12곳·포켓몬 12곳, Google 지도 2026-11-30 확인)',
             '각 매장 공개 안내(영업시간·면세 여부, 2026-11~12 확인)',
             'OS드럭 우에노 공개 가격 안내(현금 전용·면세 없음, 10:00–19:45)',
         ]),
    dict(slug='osaka-fukuoka-route', cat='도시 동선',
         title='오사카·후쿠오카 쇼핑·위스키·카드 실전 동선 — 난바·심사이바시·텐진·하카타',
         h1='오사카·후쿠오카 실전 동선 — 난바·심사이바시, 텐진·하카타 한 바퀴',
         kicker='GUIDE 12 · 도시 동선', read_min=7,
         desc=('오사카(난바·심사이바시·우메다·니혼바시)와 후쿠오카(텐진·하카타·나카스)의 쇼핑·위스키·포켓몬 '
               '매장을 구역별로 묶고, 도보 시간·영업시간·면세 여부와 효율적인 순서를 정리했습니다.'),
         lead='오사카와 후쿠오카는 주요 매장이 몇 개 역 안에 몰려 있어 반나절이면 충분합니다. 다만 오사카의 '
              '리쿼마운틴은 면세가 되지 않는 곳이 있고, 후쿠오카는 텐진과 하카타로 상권이 나뉩니다. 구역별로 '
              '묶어 효율적인 순서로 정리했습니다.',
         related=[('/shopping/osaka/', '오사카 쇼핑 가이드', '매장 6곳'), ('/whisky/osaka/', '오사카 위스키 가이드', '리쿼샵 6곳'),
                  ('/pokemon-cards/osaka/', '오사카 포켓몬 가이드', '카드숍 4곳'),
                  ('/shopping/fukuoka/', '후쿠오카 쇼핑 가이드', '매장 4곳'),
                  ('/whisky/fukuoka/', '후쿠오카 위스키 가이드', '리쿼샵 5곳'),
                  ('/pokemon-cards/fukuoka/', '후쿠오카 포켓몬 가이드', '카드숍 4곳')],
         sources=[
             'jpsave.com 오사카·후쿠오카 도시별 가이드 (Google 지도 2026-11-30 확인)',
             '각 매장 공개 안내(영업시간·면세 여부, 2026-11~12 확인)',
         ]),
    dict(slug='korea-customs-guide', cat='면세·통관',
         title='한국 귀국 세관 통관 가이드 — 800달러 면세 한도·신고 방법·가산세·의약품',
         h1='한국 귀국 세관 통관 가이드 — 800달러, 술·담배·향수, 신고와 가산세',
         kicker='GUIDE 13 · 면세·통관', read_min=8,
         desc=('한국 입국 시 여행자 휴대품 면세 한도(기본 800달러, 주류 2L·US$400·향수 100mL·담배 200개비 별도), '
               '간이세율(일반 15%·의류·신발 18%), 자진신고 30% 감면(최대 20만 원), 미신고 가산세 40·60%, '
               '의약품·농축산물 기준을 정리했습니다.'),
         lead='해외에서 산 물건, 출국·시내·입국장 면세점에서 산 물건은 모두 합쳐 1인 800달러 안에서 면세입니다. '
              '술·담배·향수는 800달러와 별도 한도가 있고, 800달러를 넘으면 품목별 간이세율이 붙습니다. '
              '통관 기준과 계산 예시, 신고해야 하는 경우를 정리했습니다.',
         related=[('/guides/whisky-import-tax/', '위스키 반입 세금 계산', '주류 4단계 세율'),
                  ('/guides/mounjaro-customs/', '의약품·마운자로 반입', '6병·3개월분·기내'),
                  ('/guides/tax-free/', '일본 면세 완벽 가이드', '일본 소비세 환급'),
                  ('/shopping/?tab=tips', '쇼핑 팁·반입 금지 성분', 'EVE·아프로날 주의')],
         sources=[
             '관세법 시행규칙 제48조 (기본면세 800달러, 주류 2L·US$400, 향수 100mL, 담배)',
             '관세청 「여행자 및 승무원 휴대품 통관에 관한 고시」 (제2026-16호, 2026-04-01 시행)',
             '관세법 제81조·제96조·제241조, 시행령 별표 2 (간이세율 15%·18%·19%·21%, 자진신고 30% 감면, 가산세 40%·60%)',
             '관세청 여행자 휴대품 예상 세액 조회 시스템 (2026-12-22 확인)',
             '식품의약품안전처·관세청 자가 치료용 의약품 휴대 반입 안내 (2026-11-12 시행)',
         ]),
]


def plain_len(fragment: str) -> int:
    s = re.sub(r'<[^>]+>', '', fragment)
    s = html.unescape(s)
    return len(re.sub(r'\s+', '', s))


def build_article(meta: dict) -> tuple[str, int]:
    slug = meta['slug']
    frag = SRC.joinpath(slug + '.html').read_text(encoding='utf-8')
    # number sections & build TOC from <h2 id="...">
    n = 0

    def h2(m):
        nonlocal n
        n += 1
        hid, inner = m.group(1), m.group(2)
        return f'<h2 id="{hid}"><span class="n">{n:02d}</span>{inner}</h2>'

    body = re.sub(r'<h2 id="([^"]+)">(.*?)</h2>', h2, frag, flags=re.S)
    toc_items = re.findall(r'<h2 id="([^"]+)"><span class="n">\d+</span>(.*?)</h2>', body, flags=re.S)

    toc = '<nav class="toc" aria-label="목차"><b>목차</b><ol>' + ''.join(
        f'<li><a href="#{i}">{re.sub(r"<[^>]+>", "", t)}</a></li>' for i, t in toc_items) + '</ol></nav>'

    rel = ''.join(
        f'<a class="rel" href="{u}"><strong>{esc(t)}</strong><span>{esc(d)}</span></a>'
        for u, t, d in meta['related'])
    srcs = ''.join(f'<li>{esc(s)}</li>' for s in meta['sources'])

    article_html = f"""{toc}
<article>
{body}
</article>
<section class="sources" aria-label="출처와 확인 기준">
  <h2>출처 · 확인 기준</h2>
  <ul>{srcs}</ul>
  <div class="note"><p>모든 수치와 규정은 {TODAY} 확인 기준입니다. 제도·요금·영업시간은 바뀔 수 있으니 결정 전에 링크된 공식 기관·공식 페이지에서 다시 확인하세요. 이 글은 정보 안내이며 구매·투약·투자 권유가 아닙니다.</p></div>
</section>
<section class="related" aria-label="관련 도구">
  <b>관련 도구 바로가기</b>
  <div class="rel-grid">{rel}</div>
</section>
<p><a class="back-home" href="/guides/">← 가이드 전체 목록</a></p>"""

    path = f'/guides/{slug}/'
    url = ORIGIN + path
    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'Article', '@id': url + '#article', 'headline': meta['title'],
             'description': meta['desc'], 'inLanguage': 'ko', 'datePublished': TODAY,
             'dateModified': TODAY, 'mainEntityOfPage': url,
             'author': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': '가이드', 'item': ORIGIN + '/guides/'},
                {'@type': 'ListItem', 'position': 3, 'name': meta['h1'], 'item': url},
            ]},
        ],
    }
    page = doc_page(
        path=path, title=meta['title'] + ' — jpsave.com', desc=meta['desc'], kicker=meta['kicker'],
        h1=meta['h1'], lead=meta['lead'],
        crumb=f'<a href="/guides/">가이드</a> › <span>{esc(meta["cat"])}</span>', body=article_html, ld=ld)
    meta_line = f'확인·개정 {TODAY} · jpsave.com 편집 · 읽는 시간 약 {meta["read_min"]}분'
    page = page.replace(f'확인·개정 {TODAY} · jpsave.com 편집', meta_line, 1)
    return page, plain_len(body)


def main() -> None:
    (REPO / 'about').mkdir(parents=True, exist_ok=True)
    (REPO / 'terms').mkdir(parents=True, exist_ok=True)
    (REPO / 'about' / 'index.html').write_text(make_about(), encoding='utf-8')
    print('wrote about/index.html')
    (REPO / 'terms' / 'index.html').write_text(make_terms(), encoding='utf-8')
    print('wrote terms/index.html')
    total = 0
    for meta in ARTICLES:
        page, n = build_article(meta)
        out = REPO / 'guides' / meta['slug'] / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding='utf-8')
        total += n
        flag = 'OK' if n >= 1500 else 'SHORT!'
        print(f'guides/{meta["slug"]}/  text={n:,} chars  {flag}  ({len(page)/1024:.1f} KB)')
    print(f'articles: {len(ARTICLES)}, total body text: {total:,} chars')


if __name__ == '__main__':
    main()
