#!/usr/bin/env python3
"""Build the city guide pages for the whisky and Pokémon card helpers.

Reads the data straight out of the two app pages (single source of truth) and
writes 12 static pages:

    /whisky/tokyo/  /whisky/osaka/  /whisky/fukuoka/          (Korean)
    /whisky/en/tokyo/ …                                      (English)
    /pokemon-cards/tokyo/ …  /pokemon-cards/en/tokyo/ …

Nothing new is invented: shops, hours, walk times, tax-free flags, bottle
prices and card prices all come from SHOPS / PRICES in the app HTML and
pokemon-cards/cards.json. Re-run after those change:

    python3 tools/make_city_pages.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ORIGIN = 'https://jpsave.com'
TODAY = '2026-12-21'


# --------------------------------------------------------------- JS literals
class _P:
    __slots__ = ('s', 'i')

    def __init__(self, s: str, i: int = 0):
        self.s = s
        self.i = i


def _ws(p: _P) -> None:
    s = p.s
    while p.i < len(s):
        c = s[p.i]
        if c in ' \t\r\n\ufeff':
            p.i += 1
        elif s.startswith('/*', p.i):
            j = s.find('*/', p.i + 2)
            p.i = len(s) if j < 0 else j + 2
        elif s.startswith('//', p.i):
            j = s.find('\n', p.i)
            p.i = len(s) if j < 0 else j + 1
        else:
            return


def _string(p: _P) -> str:
    q = p.s[p.i]
    p.i += 1
    out = []
    while True:
        c = p.s[p.i]
        if c == '\\':
            n = p.s[p.i + 1]
            p.i += 2
            if n == 'n':
                out.append('\n')
            elif n == 't':
                out.append('\t')
            elif n == 'r':
                out.append('\r')
            elif n == 'u':
                out.append(chr(int(p.s[p.i:p.i + 4], 16)))
                p.i += 4
            elif n == 'b':
                out.append('\b')
            elif n == 'f':
                out.append('\f')
            else:
                out.append(n)
            continue
        if c == q:
            p.i += 1
            return ''.join(out)
        out.append(c)
        p.i += 1


def _number(p: _P):
    m = re.match(r'-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', p.s[p.i:])
    if not m:
        raise ValueError('bad number at %d: %r' % (p.i, p.s[p.i:p.i + 30]))
    p.i += m.end()
    raw = m.group(0)
    return float(raw) if ('.' in raw or 'e' in raw.lower()) else int(raw)


def _value(p: _P):
    _ws(p)
    c = p.s[p.i]
    if c == '{':
        p.i += 1
        obj = {}
        while True:
            _ws(p)
            if p.s[p.i] == '}':
                p.i += 1
                return obj
            if p.s[p.i] in '"\'':
                k = _string(p)
            else:
                m = re.match(r'[A-Za-z_$][\w$]*', p.s[p.i:])
                k = m.group(0)
                p.i += m.end()
            _ws(p)
            if p.s[p.i] != ':':
                raise ValueError('expected : at %d' % p.i)
            p.i += 1
            obj[k] = _value(p)
            _ws(p)
            if p.s[p.i] == ',':
                p.i += 1
    if c == '[':
        p.i += 1
        arr = []
        while True:
            _ws(p)
            if p.s[p.i] == ']':
                p.i += 1
                return arr
            arr.append(_value(p))
            _ws(p)
            if p.s[p.i] == ',':
                p.i += 1
    if c in '"\'':
        return _string(p)
    if c.isdigit() or c == '-':
        return _number(p)
    for word, val in (('true', True), ('false', False), ('null', None), ('undefined', None)):
        if p.s.startswith(word, p.i):
            p.i += len(word)
            return val
    raise ValueError('unexpected %r at %d' % (p.s[p.i:p.i + 20], p.i))


def js_var(src: str, name: str):
    """Parse `var NAME = …` out of a JS source blob."""
    m = re.search(r'\b%s\s*=\s*' % re.escape(name), src)
    if not m:
        raise SystemExit('could not find %s' % name)
    return _value(_P(src, m.end()))


# ------------------------------------------------------------------- helpers
def esc(v) -> str:
    return html.escape(str(v), quote=True)


def yen(n) -> str:
    return '¥' + format(int(round(n)), ',')


def won(n) -> str:
    return '₩' + format(int(round(n)), ',')


def usd(n) -> str:
    return 'US$' + format(int(round(n)), ',')


def won_short(n, lang: str = 'ko') -> str:
    """Compact won for card prices. KO: 만/억; EN: K/M (e.g. ₩6.68M)."""
    n = float(n)
    if lang == 'en':
        if n >= 100_000_000:
            return f'₩{n / 1_000_000:,.0f}M'
        if n >= 1_000_000:
            return f'₩{n / 1_000_000:.2f}M'
        if n >= 1_000:
            return f'₩{round(n / 1_000):,}K'
        return f'₩{round(n):,}'
    if n >= 100_000_000:
        return f'₩{n / 100_000_000:.2f}억'
    if n >= 10_000:
        return f'₩{round(n / 10_000):,}만'
    return f'₩{round(n):,}'


def multi(n: float) -> str:
    return f'{n:.1f}배'


def size_en(size: str) -> str:
    """English unit label for a Korean item size such as '10매' / '60정' / '12개'."""
    m = re.match(r'^\s*([0-9.,]+)\s*(.+)$', size or '')
    if not m:
        return size
    n, unit = m.group(1), m.group(2).strip()
    if unit in ('g', 'ml', 'L', 'kg', 'cm'):
        return f'{n}{unit}'
    unit_map = {'매': 'pcs', '정': 'tablets', '포': 'sachets', '식': 'servings', '개': 'pcs', '입': 'pcs'}
    if unit in unit_map:
        u = unit_map[unit]
        if u == 'pcs' and n in ('1', '1.0'):
            u = 'pc'
        return f'{n} {u}'
    return size


# -------------------------------------------------------------------- data in
WHISKY_HTML = REPO / 'whisky' / 'index.html'
POKEMON_HTML = REPO / 'pokemon-cards' / 'index.html'
SHOPPING_HTML = REPO / 'shopping' / 'index.html'
CARDS_JSON = REPO / 'pokemon-cards' / 'cards.json'


def load_whisky():
    src = WHISKY_HTML.read_text('utf-8')
    shops = js_var(src, 'var SHOPS')
    prices = js_var(src, 'var PRICES')
    rate = js_var(src, 'var rate')
    m = re.search(r"var RATE_DATE = '([^']+)'", src)
    rate_date = m.group(1) if m else '2026-11-28'
    return shops, prices, rate, rate_date


def load_pokemon():
    src = POKEMON_HTML.read_text('utf-8')
    shops = js_var(src, 'var SHOPS')
    data = json.loads(CARDS_JSON.read_text('utf-8'))
    return shops, data


def load_shopping():
    src = SHOPPING_HTML.read_text('utf-8')
    shops = js_var(src, 'var SHOPS')
    items = js_var(src, 'var ITEMS')
    hotels = js_var(src, 'var HOTELS')
    rules = js_var(src, 'var RULES')
    preps = js_var(src, 'var PREPS')
    rate = js_var(src, 'var rate')
    m = re.search(r"var RATE_DATE = '([^']+)'", src)
    rate_date = m.group(1) if m else '2026-11-29'
    return shops, items, hotels, rules, preps, rate, rate_date


# ------------------------------------------------------------------ copy ----
CITY = {
    'tokyo': {'ko': '도쿄', 'en': 'Tokyo', 'label_ko': '도쿄', 'label_en': 'Tokyo'},
    'osaka': {'ko': '오사카', 'en': 'Osaka', 'label_ko': '오사카', 'label_en': 'Osaka'},
    'fukuoka': {'ko': '후쿠오카', 'en': 'Fukuoka', 'label_ko': '후쿠오카', 'label_en': 'Fukuoka'},
}

WH = {
    'ko': {
        'site': '일본 위스키 절약 도우미',
        'oshort': '위스키',
        'checked': '확인 2026-11-28',
        'crumb': '위스키 절약 도우미',
        'shop_sec': '리쿼샵',
        'shop_sub': '영업시간 · 도보 · 면세',
        'hours': '영업시간',
        'bottles': '대표 취급 병',
        'map': '지도',
        'app_open': '앱에서 이 도시 필터로 열기',
        'taxfree': '면세 O',
        'no_taxfree': '면세 미확인',
        'walk': '도보',
        'price_sec': '대표 위스키 6종, 일본 참고가 vs 한국 시세',
        'price_sub': '참고가 · 2026-11 실측',
        'bottle_col': '병',
        'jp_col': '일본 참고가',
        'kr_col': '한국 시세',
        'cmp_col': '배수',
        'price_note': ('일본 참고가는 2026-10~11 도쿄·오사카 리쿼샵 실측과 라쿠텐·아마존 최저가에서 본 참고가이고, '
                       '한국 시세는 2026-11-27~28 국내 최저 매물가입니다. 배수는 한국 시세 ÷ 일본 참고가(원화 환산)입니다. '
                       '매장 재고와 가격은 매일 바뀌고, 인기 병은 일본에서도 추첨·1인 1병 제한이 붙습니다.'),
        'duty_sec': '면세 한도와 환급',
        'duty_sub': '2026-11-01부터',
        'duty': [
            ('한국 입국 주류 면세는 2L · US$400', '술은 병수와 상관없이 합계 2L 이하이면서 총 가격 US$400 이하일 때 면세입니다. 2025-03-21부터 병수 제한(2병)은 폐지되어 용량과 금액으로 판정합니다. 일반물품 800달러 면세와는 따로 계산합니다.'),
            ('초과분이 아니라 병 단위로 과세', '한도를 넘으면 병 단위로 면세·과세를 나누고, 과세되는 병은 그 병 가격 전체가 과세가격이 됩니다. 위스키에는 관세 20%·주세 72%·교육세·부가세 10%가 붙고, 자진신고하면 관세의 30%(최대 20만 원)를 감면받습니다.'),
            ('일본 소비세는 출국 후 환급', '2026-11-01 구매분부터 매장에서 세금을 빼주지 않고, 세금 포함 가격으로 결제한 뒤 출국할 때 세관 확인을 거쳐 돌려받습니다. 세전 5,000엔 이상 한 번의 구매가 대상이고, 구매일부터 90일 안에 출국해야 합니다.'),
            ('700ml 병은 기내 반입 불가', '국제선 기내 액체류는 용기 100ml 이하·1L 지퍼백 1개라 700ml 병은 위탁 수하물로 부쳐야 합니다. 2026-11-01부터는 출국 전 세관 확인이 필수이니 짐을 부치기 전에 받으세요.'),
        ],
        'tips_sec': '에서 살 때 확인할 것',
        'tips_sub': '동선 · 재고',
        'faq_sec': '자주 묻는 질문',
        'app_cta_b': '앱에서 {city} 리쿼샵만 필터로 열기',
        'app_cta_p': '매장 검색·영업시간·2L·US$400 면세 계산기·여행 준비 체크리스트가 한 앱에 있습니다.',
        'app_cta_a': '{city} 리쿼샵 열기',
        'nav_title': '다른 도시·전체 보기',
        'all': '전체 {n}곳',
        'foot': ('출처: Google 지도 영업시간·도보(2026-11-28) · 산토리·닛카·기린·맥캘란 공개 가격 · '
                 '위스키핫·데일리샷 국내 시세 · 관세청 여행자 휴대품 안내. 정보 도우미이며 판매·알선하지 않습니다.'),
        'privacy': '개인정보처리방침 · 면책',
        'about': '소개', 'terms': '이용약관', 'guides': '가이드',
        'stat3': '면세 가능',
        'points': '역별 리쿼샵 · 면세 · 6종 한국 시세 비교',
        'lead_price_src': '',
    },
    'en': {
        'site': 'Japan Whisky Shop Visit Helper',
        'oshort': 'Whisky',
        'checked': 'Checked 2026-11-28',
        'crumb': 'Whisky shop helper',
        'shop_sec': 'Liquor shops',
        'shop_sub': 'hours · walk · tax-free',
        'hours': 'Hours',
        'bottles': 'Typical bottles',
        'map': 'Map',
        'app_open': 'Open this city in the app',
        'taxfree': 'Tax-free',
        'no_taxfree': 'Tax-free unconfirmed',
        'walk': 'walk',
        'price_sec': 'Six bottles: Japan reference price vs Korea',
        'price_sub': 'reference · Nov 2026',
        'bottle_col': 'Bottle',
        'jp_col': 'Japan (ref.)',
        'kr_col': 'Korea',
        'cmp_col': 'Ratio',
        'price_note': ('Japan figures are reference street prices seen in Tokyo and Osaka shops in Oct–Nov 2026 '
                       'plus Rakuten/Amazon lows; Korean figures are the lowest domestic listings on 2026-11-27~28. '
                       'The ratio is the Korean price divided by the Japanese price converted to won. Shelves and '
                       'prices move daily, and popular bottles are lottery or one-per-person even in Japan.'),
        'duty_sec': "Korea's allowance and Japan's refund",
        'duty_sub': 'from 2026-11-01',
        'duty': [
            ('Korea: 2 L and US$400', "Liquor is duty-free when the total is 2 L or less and worth US$400 or less — bottle count no longer matters since 21 March 2025. It is worked out separately from the US$800 allowance for ordinary goods."),
            ('Taxed bottle by bottle', 'Over the line, bottles are split one by one and a taxed bottle is charged on its full price. Whisky carries 20% duty, 72% liquor tax, an education tax and 10% VAT; declaring voluntarily cuts 30% of the duty, up to KRW 200,000.'),
            ('Japan: refunded at departure', 'Purchases from 1 Nov 2026 are paid tax-included, and the consumption tax is refunded after customs confirms the goods when you leave. One purchase of ¥5,000 before tax qualifies, and you must depart within 90 days.'),
            ('A 700 ml bottle cannot fly in the cabin', 'Cabin liquids are capped at 100 ml per container in one 1 L bag, so a 700 ml bottle goes in checked luggage. From 1 Nov 2026 customs must see the goods before you check the bag.'),
        ],
        'tips_sec': ' before you go',
        'tips_sub': 'route · stock',
        'faq_sec': 'Frequently asked',
        'app_cta_b': 'Open only the {city} shops in the app',
        'app_cta_p': 'Shop search, hours, the 2 L / US$400 duty-free calculator and a trip-prep checklist in one app.',
        'app_cta_a': 'Open {city} shops',
        'nav_title': 'Other cities & all shops',
        'all': 'All {n} shops',
        'foot': ('Sources: Google Maps hours and walk times (2026-11-28); Suntory, Nikka, Kirin and Macallan published '
                 'prices; Whisky Hot and Dailyshot Korean listings; Korea Customs traveller guidance. An information '
                 'helper — it does not sell or broker.'),
        'privacy': 'Privacy policy & disclaimer',
        'about': 'About', 'terms': 'Terms of use', 'guides': 'Guides',
        'stat3': 'Tax-free',
        'points': 'By station · duty-free · 6 bottles vs Korea',
        'lead_price_src': '',
    },
}

PK = {
    'ko': {
        'site': '포켓몬 카드샵 절약 도우미',
        'oshort': '포켓몬',
        'checked': '시세 2026-12-05',
        'crumb': '포켓몬 카드샵 절약 도우미',
        'shop_sec': '카드숍',
        'shop_sub': '위치 · 영업시간 · 취급',
        'hours': '영업시간',
        'daily': '연중무휴',
        'walk': '도보',
        'map': '지도',
        'web': '웹사이트',
        'app_open': '앱에서 이 도시 필터로 열기',
        'price_sec': '대표 카드 시세',
        'price_sub': '2026-12-05 스냅샷',
        'card_col': '카드',
        'set_col': '세트',
        'raw_col': '미등급',
        'psa_col': 'PSA 10',
        'price_note': ('TCGdex(TCGplayer 시장가)와 PriceCharting(미등급·PSA 10) 공개 값을 2026-12-05 09:00 KST에 '
                       '갱신한 스냅샷입니다. 달러 표시이고 옆의 원화는 같은 날 환율로 환산한 참고 금액입니다. '
                       '실제 매장·거래 가격과 다를 수 있습니다.'),
        'tips_sec': '에서 확인할 것',
        'tips_sub': '오리파 · PSA · 미등급',
        'faq_sec': '자주 묻는 질문',
        'app_cta_b': '앱에서 {city} 카드숍만 필터로 열기',
        'app_cta_p': '팩 28종·3,750여 장 시세, PSA 10 비교, 급등락, JPY·KRW·USD 환산이 한 앱에 있습니다.',
        'app_cta_a': '{city} 카드숍 열기',
        'nav_title': '다른 도시·전체 보기',
        'all': '전체 {n}곳',
        'foot': ('출처: Google 지도 위치·영업시간(2026-11-28) · 매장 공식 페이지 · TCGdex·PriceCharting 공개 시세 '
                 '(2026-12-05) · ExchangeRate-API 환율. 정보 도우미이며 판매·알선하지 않습니다.'),
        'privacy': '개인정보처리방침 · 면책',
        'about': '소개', 'terms': '이용약관', 'guides': '가이드',
        'stat3': '오리파 취급',
        'points': '역별 카드숍 · 오리파 · PSA 시세 비교',
        't_ko': 'ko',
    },
    'en': {
        'site': 'Japan Pokémon Card Shop Visit Helper',
        'oshort': 'Cards',
        'checked': 'Prices 2026-12-05',
        'crumb': 'Pokémon card shop helper',
        'shop_sec': 'Card shops',
        'shop_sub': 'location · hours · stock type',
        'hours': 'Hours',
        'daily': 'Open daily',
        'walk': 'walk',
        'map': 'Map',
        'web': 'Website',
        'app_open': 'Open this city in the app',
        'price_sec': 'Card prices in the set',
        'price_sub': 'snapshot 2026-12-05',
        'card_col': 'Card',
        'set_col': 'Set',
        'raw_col': 'Ungraded',
        'psa_col': 'PSA 10',
        'price_note': ('A snapshot of TCGdex (TCGplayer market) and PriceCharting (ungraded, PSA 10) published values, '
                       'refreshed 2026-12-05 09:00 KST. Figures are in USD; the won figure is converted at that day’s '
                       'rate for reference. Shops and actual sales can differ.'),
        'tips_sec': ' before you go',
        'tips_sub': 'oripa · PSA · raw',
        'faq_sec': 'Frequently asked',
        'app_cta_b': 'Open only the {city} card shops in the app',
        'app_cta_p': 'Prices for 28 sets and 3,750+ cards, PSA 10 against raw, movers and a JPY/KRW/USD converter.',
        'app_cta_a': 'Open {city} shops',
        'nav_title': 'Other cities & all shops',
        'all': 'All {n} shops',
        'foot': ('Sources: Google Maps locations and hours (2026-11-28); shop official pages; TCGdex and PriceCharting '
                 'published prices (2026-12-05); ExchangeRate-API rates. An information helper — it does not sell or broker.'),
        'privacy': 'Privacy policy & disclaimer',
        'about': 'About', 'terms': 'Terms of use', 'guides': 'Guides',
        'stat3': 'Oripa',
        'points': 'By station · oripa · PSA prices',
    },
}

WH_CITY = {
    'tokyo': {
        'kicker_ko': '긴자 · 신주쿠 · 시부야 · 도쿄역 · 아키하바라',
        'kicker_en': 'Ginza · Shinjuku · Shibuya · Tokyo Stn · Akihabara',
        'tips_ko': [
            '리카마운틴 긴자777은 위스키 약 1,000종을 들여놓고 10ml 유료 시음까지 합니다. 한 병을 고르기 전에 몇 종을 비교해 보기 좋습니다.',
            '리카마운틴 신주쿠 가부키초는 월–토 16:00–04:00, 일요일 휴무입니다. 낮에는 닫혀 있으니 오전 일정에 넣지 마세요.',
            '하세가와 사케텐 그란스타 도쿄는 도쿄역 개찰 안 B1이라 입장권이 필요합니다. 사케 중심이고 위스키는 일부만 둡니다.',
            '빅카메라 유라쿠초·신주쿠 니시구치와 요도바시 아키바의 주류 코너는 야마자키·하쿠슈를 추첨으로 풉니다. 그날 물량이 있으면 정가로 살 수 있습니다.',
            'MEGA 돈키호테 시부야와 돈키호테 아키하바라는 24시간이라 심야·새벽에 들르기 좋습니다. 인기 병은 아침에 빠집니다.',
        ],
        'tips_en': [
            'Liquor Mountain Ginza 777 stocks about 1,000 whiskies and pours 10 ml samples for a fee — handy for comparing a few before you buy a bottle.',
            'Liquor Mountain Kabukicho runs Mon–Sat 16:00–04:00 and is closed on Sundays, so do not put it in a morning plan.',
            'Hasegawa Saketen Gransta Tokyo is inside the Tokyo Station gates on B1 and needs a platform ticket. It is sake-led, with only a few whiskies.',
            'The liquor floors at BicCamera Yurakucho and Shinjuku West, and at Yodobashi Akiba, release Yamazaki and Hakushu by lottery. If stock is on the shelf that day, you pay list price.',
            'MEGA Don Quijote Shibuya and Don Quijote Akihabara are open 24 hours — good late at night. Popular bottles go by morning.',
        ],
        'faq_ko': [
            ('도쿄에서 야마자키·하쿠슈를 정가로 살 수 있나요?',
             '빅카메라 유라쿠초·신주쿠 니시구치와 요도바시 아키바의 주류 코너가 정가 판매처입니다. 다만 야마자키·하쿠슈는 추첨으로 푸는 경우가 많고, 리카마운틴·시나노야는 시세 병을 다룹니다. 2026-11 실측으로 야마자키 12년은 도쿄 매장에서 23,000엔이었습니다.'),
            ('면세는 매장에서 바로 빼주나요?',
             '아닙니다. 2026-11-01 구매분부터 세금 포함 가격으로 결제하고 출국할 때 세관 확인을 거쳐 소비세를 돌려받는 리펀드 방식입니다. 세전 5,000엔 이상 한 번의 구매가 대상이고, 구매일부터 90일 안에 출국해야 합니다.'),
            ('700ml 위스키를 기내에 들고 탈 수 있나요?',
             '국제선 기내 액체류는 용기 100ml 이하·1L 지퍼백 1개라 700ml 병은 기내에 들고 탈 수 없습니다. 면세점 밖에서 산 병은 위탁 수하물로 부치고, 2026-11-01부터는 출국 전 세관 확인을 먼저 받아야 합니다.'),
        ],
        'faq_en': [
            ('Can I buy Yamazaki or Hakushu at list price in Tokyo?',
             'The liquor floors at BicCamera Yurakucho and Shinjuku West, and Yodobashi Akiba, sell at list price — though Yamazaki and Hakushu are often released by lottery there, while Liquor Mountain and Shinanoya carry street-priced bottles. In Nov 2026 Yamazaki 12 measured ¥23,000 in a Tokyo shop.'),
            ('Is the tax taken off at the till?',
             'No. Purchases from 1 Nov 2026 are paid tax-included and the consumption tax is refunded after customs confirms the goods at departure. One purchase of ¥5,000 before tax qualifies, and you must leave within 90 days.'),
            ('Can I take a 700 ml bottle in the cabin?',
             'Cabin liquids are capped at 100 ml per container in one 1 L bag, so a 700 ml bottle cannot fly with you. Bottles bought outside a duty-free shop go in checked luggage, and from 1 Nov 2026 customs must see them before you check the bag.'),
        ],
    },
    'osaka': {
        'kicker_ko': '난바 · 심사이바시 · 우메다 · 나가호리바시',
        'kicker_en': 'Namba · Shinsaibashi · Umeda · Nagahoribashi',
        'tips_ko': [
            '리카마운틴 타타미야마치는 17:00–04:00, 일요일 휴무입니다. 낮에 가면 닫혀 있으니 저녁 일정에 넣으세요.',
            '빅카메라 난바는 주류 매장이 따로 있고 주류에 3% 할인 쿠폰이 붙습니다. 같은 병을 조금 더 싸게 사는 방법입니다.',
            '가쿠빈은 오사카 리카마운틴에서 1,672엔 실측(2026-11-28)이었습니다. 하이볼용으로 여러 병 살 때 기준이 됩니다.',
            '아오는 간사이공항 면세에서 5,640엔에 나온 기록이 있습니다. 시내에서 살지 공항에서 살지 비교해 보세요.',
            '리카마운틴 소우에몬초는 도톤보리 바로 옆에서 월–토 05:00까지 엽니다. 식사 뒤에 들르기 좋습니다.',
        ],
        'tips_en': [
            'Liquor Mountain Tatamiyamachi runs 17:00–04:00 and is closed on Sundays — an evening stop, not a midday one.',
            'BicCamera Namba has a separate liquor shop and applies a 3% coupon to alcohol, which is one way to shave a little off the same bottle.',
            'Kakubin measured ¥1,672 at a Liquor Mountain in Osaka (2026-11-28) — a useful benchmark when buying several bottles for highballs.',
            'Ao has been recorded at ¥5,640 in Kansai Airport duty-free; compare that with the city price before you decide where to buy.',
            'Liquor Mountain Suomachi sits right beside Dotonbori and stays open to 05:00 Mon–Sat.',
        ],
        'faq_ko': [
            ('오사카에서 도톤보리 근처 위스키 매장은 어디인가요?',
             '리카마운틴 소우에몬초(난바역 도보 12분, 월–토 12:00–05:00), 돈키호테 도톤보리(난바역 도보 5분, 24시간), 빅카메라 난바(난바역 도보 3분, 10:00–22:00)가 도톤보리·난바 안에 있습니다.'),
            ('오사카 매장이 도쿄보다 싼가요?',
             '같은 병이라도 매장과 시기에 따라 다릅니다. 2026-11 실측으로 야마자키 12년은 오사카 매장에서 19,500엔, 도쿄에서 23,000엔이었습니다. 다만 그때 그 매장의 실측가이고, 재고가 없으면 시세가 더 높아집니다.'),
            ('면세는 매장에서 바로 빼주나요?',
             '아닙니다. 2026-11-01 구매분부터 세금 포함 가격으로 결제하고 출국할 때 세관 확인을 거쳐 소비세를 돌려받는 리펀드 방식입니다. 세전 5,000엔 이상 한 번의 구매가 대상이고, 구매일부터 90일 안에 출국해야 합니다.'),
        ],
        'faq_en': [
            ('Which Osaka shops are near Dotonbori?',
             'Liquor Mountain Suomachi (12 min from Namba, Mon–Sat 12:00–05:00), Don Quijote Dotonbori (5 min, 24 hours) and BicCamera Namba (3 min, 10:00–22:00) are all in the Dotonbori and Namba area.'),
            ('Is Osaka cheaper than Tokyo?',
             'It varies by shop and by week. In Nov 2026 Yamazaki 12 measured ¥19,500 in an Osaka shop and ¥23,000 in Tokyo — but that is one sighting at one shop, and the street price climbs when stock runs out.'),
            ('Is the tax taken off at the till?',
             'No. Purchases from 1 Nov 2026 are paid tax-included and refunded after customs confirms the goods at departure. One purchase of ¥5,000 before tax qualifies, and you must leave within 90 days.'),
        ],
    },
    'fukuoka': {
        'kicker_ko': '하카타 · 나카스 · 텐진',
        'kicker_en': 'Hakata · Nakasu · Tenjin',
        'tips_ko': [
            '스미요시 슈한 하카타역은 하카타역 미야게몬 시장 안, 매일 9:00–21:00입니다. 출국 전 마지막 한 병을 사기 좋습니다.',
            '야마야 다이묘는 가격표에 면세가를 함께 적어 두는 매장입니다. 계산대에서 다시 계산하지 않아도 됩니다.',
            '리카마운틴 나카스는 16:00–02:00, 일요일 휴무입니다. 저녁 식사 뒤에 들르는 동선이 맞습니다.',
            '텐진은 빅카메라 텐진 2호관·돈키호테 텐진·야마야 다이묘가 도보 5~8분 안에 있어 한 번에 비교하기 좋습니다.',
            '하카타역 미야게몬 시장은 사케·기념품 중심이라 위스키 종류가 많지 않습니다. 후쿠오카 공항 면세점 가격은 이 사이트에서 확인하지 않았습니다.',
        ],
        'tips_en': [
            'Sumiyoshi Shuhan Hakata is inside Hakata Station’s Miyagemon market, open daily 9:00–21:00 — a good last bottle before you fly.',
            'Yamaya Daimyo prints tax-free prices on the shelf tag, so you do not have to recalculate at the till.',
            'Liquor Mountain Nakasu runs 16:00–02:00 and is closed on Sundays; it fits after dinner rather than at midday.',
            'In Tenjin, BIC CAMERA Tenjin 2nd, Don Quijote Tenjin and Yamaya Daimyo are 5–8 minutes apart, so you can compare them in one loop.',
            'Hakata Station’s Miyagemon market is sake and souvenirs, with only a few whiskies. Fukuoka Airport duty-free prices are not checked on this site.',
        ],
        'faq_ko': [
            ('후쿠오카에서 위스키를 사기 좋은 동선은?',
             '텐진에 빅카메라 텐진 2호관(매일 10:00–21:00)·돈키호테 텐진(24시간)·야마야 다이묘(매일 10:00–22:00)가 도보 5~8분 안에 있습니다. 하카타에서는 리카마운틴 나카스(월–토 16:00–02:00, 일 휴무)와 스미요시 슈한 하카타역(매일 9:00–21:00)을 쓰면 됩니다.'),
            ('하카타역에서 출국 전에 위스키를 살 수 있나요?',
             '스미요시 슈한 하카타역점이 하카타역 미야게몬 시장 안에서 매일 9:00–21:00 엽니다. 다만 사케·기념품 중심이고 위스키는 일부만 둡니다.'),
            ('면세는 매장에서 바로 빼주나요?',
             '아닙니다. 2026-11-01 구매분부터 세금 포함 가격으로 결제하고 출국할 때 세관 확인을 거쳐 소비세를 돌려받는 리펀드 방식입니다. 세전 5,000엔 이상 한 번의 구매가 대상이고, 구매일부터 90일 안에 출국해야 합니다.'),
        ],
        'faq_en': [
            ('What is the easiest whisky route in Fukuoka?',
             'In Tenjin, BIC CAMERA Tenjin 2nd (daily 10:00–21:00), Don Quijote Tenjin (24 hours) and Yamaya Daimyo (daily 10:00–22:00) are 5–8 minutes apart. In Hakata, use Liquor Mountain Nakasu (Mon–Sat 16:00–02:00, closed Sundays) and Sumiyoshi Shuhan Hakata (daily 9:00–21:00).'),
            ('Can I buy whisky at Hakata Station before my flight?',
             'Sumiyoshi Shuhan Hakata opens daily 9:00–21:00 inside the station’s Miyagemon market. It is sake and souvenirs first, though, with only a few whiskies.'),
            ('Is the tax taken off at the till?',
             'No. Purchases from 1 Nov 2026 are paid tax-included and refunded after customs confirms the goods at departure. One purchase of ¥5,000 before tax qualifies, and you must leave within 90 days.'),
        ],
    },
}

PK_CITY = {
    'tokyo': {
        'kicker_ko': '아키하바라 · 이케부쿠로 · 시부야 · 마치다',
        'kicker_en': 'Akihabara · Ikebukuro · Shibuya · Machida',
        'tips_ko': [
            '아키하바라 4곳 중 카드러시 0호점 TC와 카드라보 라디오회관은 역에서 도보 1분입니다. 오픈 시간이 10:00~13:00으로 달라, 늦게 여는 곳을 마지막에 두세요.',
            '이케부쿠로 LAMB는 도보 1분에 오리파와 PSA 감정품을 함께 둡니다. 같은 역의 카드러시 이케부쿠로(도보 4분)와 이어서 보기 좋습니다.',
            '시부야는 래키트레카(도보 7분)가 오리파, 풀콤프 시부야 동구점(도보 1분)이 싱글 카드 중심입니다.',
            '마치다 4곳은 오다큐·JR 마치다역에서 도보 1~5분 안에 붙어 있어 반나절 코스로 돌 수 있습니다.',
            '미개봉 팩은 매장마다 입고일이 다릅니다. 태그로 후보를 줄이고, 매장 이름을 일본어로 복사해 지도 앱에서 확인하세요.',
        ],
        'tips_en': [
            'Card Rush Akihabara 0 and CardLabo Radio Kaikan are 1 minute from the station. Opening times run from 10:00 to 13:00, so put the late opener last.',
            'LAMB Ikebukuro is 1 minute away with sealed packs and PSA-graded cards together; Card Rush Ikebukuro (4 minutes) continues the same stop.',
            'In Shibuya, Lucky Toreca (7 minutes) leans on sealed packs and Fullcomp Shibuya East (1 minute) on single cards.',
            'The four Machida shops are 1–5 minutes from Odakyu / JR Machida Station, close enough for a half-day loop.',
            'Restock days differ by shop. Narrow the list with the tags, then copy a shop’s Japanese name into your maps app.',
        ],
        'faq_ko': [
            ('도쿄에서 카드숍을 하루에 몇 곳 돌 수 있나요?',
             '아키하바라 4곳이 도보 1~6분 안에 있어 반나절이면 충분하고, 이케부쿠로·시부야까지 넣으면 하루가 됩니다. 오픈 시간이 10:00~13:00으로 달라 늦게 여는 매장을 마지막에 두면 기다리지 않습니다.'),
            ('미등급(Raw)과 PSA 10은 어떻게 다른가요?',
             '미등급은 감정하지 않은 맨카드, PSA 10은 PSA가 최고 등급으로 감정한 카드입니다. 같은 카드가 PSA 10에서 몇 배에서 수십 배가 되기도 합니다. 이 사이트 시세는 PriceCharting 공개 값이라 실제 낙찰가와 다를 수 있으니 비싼 카드는 원문에서 한 번 더 확인하세요.'),
            ('오리파(미개봉 팩)는 어디서 살 수 있나요?',
             '도쿄에서는 하레츠 아키하바라 타워·카드러시 아키하바라 0호점 TC·LAMB 이케부쿠로·래키트레카 시부야·호비스테이션 마치다·풀콤프 마치다·카드숍 ADO가 오리파를 취급합니다.'),
        ],
        'faq_en': [
            ('How many Tokyo shops can I do in a day?',
             'The four Akihabara shops are 1–6 minutes apart, so half a day covers them; add Ikebukuro and Shibuya and it becomes a full day. Opening times run 10:00–13:00, so save the late opener for last.'),
            ('What is the difference between ungraded and PSA 10?',
             'Ungraded is a raw card nobody has graded; PSA 10 is a card PSA graded at the top mark. The same card can fetch several times to tens of times more in PSA 10. The figures here come from PriceCharting and can differ from an actual sale, so check the source page for expensive cards.'),
            ('Where can I buy sealed packs (oripa) in Tokyo?',
             'Hareruya Akihabara Tower, Card Rush Akihabara 0, LAMB Ikebukuro, Lucky Toreca Shibuya, Hobby Station Machida, Fullcomp Machida and Card Shop ADO all carry sealed packs.'),
        ],
    },
    'osaka': {
        'kicker_ko': '니혼바시 · 오타로드',
        'kicker_en': 'Nipponbashi · Ota-road',
        'tips_ko': [
            '카데크스 오사카 니혼바시점은 PSA 감정품을 두고 12:00–22:00에 엽니다. 등급 카드를 보려면 여기부터 들르세요.',
            'magi 오사카 오타로드점은 13:00–19:30으로 마감이 이릅니다. 늦게 가면 문을 닫습니다.',
            '호비스테이션 니혼바시 본점은 도보 10분으로 가장 멉니다. 니혼바시역 동선에서는 마지막에 두세요.',
            '류세이노아라시 니혼바시점은 평일 12:00–22:00, 주말 10:00–22:00입니다. 주말 아침이 가장 여유롭습니다.',
        ],
        'tips_en': [
            'CardeX Osaka Nipponbashi carries PSA-graded cards and opens 12:00–22:00 — start here for graded stock.',
            'magi Osaka Ota-road closes at 19:30, the earliest of the four; a late stop will find it shut.',
            'Hobby Station Nipponbashi head shop is the furthest at 10 minutes on foot — leave it for last on a Nippombashi loop.',
            'Arashi Nipponbashi runs 12:00–22:00 on weekdays and 10:00–22:00 at weekends; a weekend morning is the quietest.',
        ],
        'faq_ko': [
            ('오사카 카드숍은 니혼바시에 모여 있나요?',
             '4곳 중 3곳이 니혼바시역 도보 7~13분 거리입니다. 나머지 magi 오사카 오타로드점도 도보 9분이라 걸어서 한 번에 돌 수 있습니다.'),
            ('오사카에서 PSA 감정품을 볼 수 있는 곳은?',
             '카데크스 오사카 니혼바시점이 PSA 감정품과 싱글 카드를 함께 두고 매일 12:00–22:00에 엽니다.'),
            ('미등급(Raw)과 PSA 10은 어떻게 다른가요?',
             '미등급은 감정하지 않은 맨카드, PSA 10은 PSA가 최고 등급으로 감정한 카드입니다. 이 사이트 시세는 PriceCharting 공개 값이라 실제 낙찰가와 다를 수 있습니다.'),
        ],
        'faq_en': [
            ('Are the Osaka card shops all in Nipponbashi?',
             'Three of the four are 7–13 minutes on foot from Nippombashi Station; magi on Ota-road is 9 minutes more, so the four walk in one loop.'),
            ('Where can I see PSA-graded cards in Osaka?',
             'CardeX Osaka Nipponbashi carries PSA-graded cards alongside singles and opens daily 12:00–22:00.'),
            ('What is the difference between ungraded and PSA 10?',
             'Ungraded is a raw card nobody has graded; PSA 10 is the top PSA grade. The figures here come from PriceCharting and can differ from an actual sale.'),
        ],
    },
    'fukuoka': {
        'kicker_ko': '하카타 · 텐진',
        'kicker_en': 'Hakata · Tenjin',
        'tips_ko': [
            '트레카블루 하카타는 나카스카와바타역 도보 2분, 매일 10:00–22:00입니다. 오리파와 PSA 감정품을 함께 봅니다.',
            '도라고운 하카타는 JR 하카타역 도보 5분으로, 가챠와 대전 공간이 있습니다.',
            'magi 후쿠오카 텐진점은 13:00–19:00으로 여는 시간이 짧습니다. 대전 공간이 있는 매장입니다.',
            '트레카도라쿠 후쿠오카 텐진점은 평일 13:00–22:00, 일요일 11:00–20:00입니다.',
        ],
        'tips_en': [
            'Toreca Blue Hakata is 2 minutes from Nakasu-Kawabata Station, open daily 10:00–22:00, with sealed packs and PSA-graded cards.',
            'Dragoon Hakata is 5 minutes from JR Hakata Station and has gacha machines and play space.',
            'magi Fukuoka Tenjin keeps short hours, 13:00–19:00, and has play space.',
            'Toreca Doraku Fukuoka Tenjin runs 13:00–22:00 on weekdays and 11:00–20:00 on Sundays.',
        ],
        'faq_ko': [
            ('후쿠오카 카드숍은 어디에 모여 있나요?',
             '하카타에 2곳(트레카블루·도라고운), 텐진에 2곳(트레카도라쿠·magi)이 있습니다. 하카타 두 곳은 JR 하카타역과 나카스카와바타역 사이에 있습니다.'),
            ('후쿠오카에서 오리파를 살 수 있나요?',
             '트레카블루 하카타와 트레카도라쿠 후쿠오카 텐진점이 오리파를 취급합니다.'),
            ('미등급(Raw)과 PSA 10은 어떻게 다른가요?',
             '미등급은 감정하지 않은 맨카드, PSA 10은 PSA가 최고 등급으로 감정한 카드입니다. 이 사이트 시세는 PriceCharting 공개 값이라 실제 낙찰가와 다를 수 있습니다.'),
        ],
        'faq_en': [
            ('Where are the Fukuoka card shops?',
             'Two in Hakata (Toreca Blue and Dragoon) and two in Tenjin (Toreca Doraku and magi). The Hakata pair sits between JR Hakata Station and Nakasu-Kawabata Station.'),
            ('Can I buy sealed packs in Fukuoka?',
             'Toreca Blue Hakata and Toreca Doraku Fukuoka Tenjin both carry sealed packs.'),
            ('What is the difference between ungraded and PSA 10?',
             'Ungraded is a raw card nobody has graded; PSA 10 is the top PSA grade. The figures here come from PriceCharting and can differ from an actual sale.'),
        ],
    },
}


SH = {
    'ko': {
        'site': '일본 쇼핑 절약 도우미',
        'oshort': '쇼핑',
        'crumb': '쇼핑 절약 도우미',
        'checked': '가격 확인 2026-11-29',
        'shop_sec': '드럭스토어 · 돈키호테 · 다이소',
        'shop_sub': '역 · 영업시간 · 면세',
        'hours': '영업시간',
        'cheap': '잘 나가는 것',
        'map': '지도',
        'walk': '도보',
        'tf': '면세 O',
        'no_tf': '면세 X',
        'app_open': '앱에서 이 도시 필터로 열기',
        'price_sec': '한국보다 싼 인기템 상위 10',
        'price_sub': '일본 참고가 vs 한국 최저가',
        'item_col': '상품',
        'jp_col': '일본 참고가',
        'kr_col': '한국 최저가',
        'cmp_col': '배수',
        'price_note': ('일본 참고가는 돈키호테·드럭스토어·다이소 실제 판매가와 공개 최저가에서 본 값이고, '
                       '한국 최저가는 국내 약국·쿠팡·직구 최저 매물가입니다. 배수는 한국 최저가 ÷ 일본 참고가(원화 환산)입니다. '
                       '매장 재고와 가격은 매일 바뀌고, 환율에 따라 원화 환산액도 달라집니다.'),
        'rule_sec': '면세 환급과 반입 규칙',
        'rule_sub': '2026-11-01부터',
        'prep_sec': '출국 전 체크리스트',
        'prep_sub': '짐 싸기',
        'hotel_sec': '쇼핑 동선에 좋은 숙소',
        'hotel_sub': '도보 5분 안팎',
        'aff': '제휴',
        'hotel_cta': '숙소 보기',
        'hotel_cta_aff': '제휴 링크로 보기',
        'hotel_note': ('도보 시간은 2026-11-30 Google 지도 기준입니다. 제휴 링크로 예약해도 결제 금액은 같고 '
                       '사이트 운영에 일부 수수료가 돌아옵니다.'),
        'faq_sec': '자주 묻는 질문',
        'app_cta_b': '앱에서 {city} 매장만 필터로 열기',
        'app_cta_p': '인기템 20종 가격·절약률, 매장별 영업시간·면세 여부, 5,500엔 면세 계산기와 출국 체크리스트가 한 앱에 있습니다.',
        'app_cta_a': '{city} 매장 열기',
        'nav_title': '다른 도시·전체 보기',
        'all': '전체 {n}곳',
        'foot': ('출처: 매장 위치·영업시간 Google 지도(2026-11-30) · 돈키호테·마츠모토키요시·선드럭·다이소 공개 판매가 · '
                 '관세청 여행자 휴대품 안내. 정보 도우미이며 판매·알선하지 않습니다.'),
        'privacy': '개인정보처리방침 · 면책',
        'about': '소개', 'terms': '이용약관', 'guides': '가이드',
        'stat1': '매장',
        'stat2': '면세 가능',
        'stat3': '24시간 영업',
        'points': '역별 매장 · 면세 여부 · 한국 최저가 비교',
    },
    'en': {
        'site': 'Japan Shopping Visit Helper',
        'oshort': 'Shop',
        'crumb': 'Shopping helper',
        'checked': 'Prices checked 2026-11-29',
        'shop_sec': 'Drugstores, Don Quijote and Daiso',
        'shop_sub': 'station · hours · tax-free',
        'hours': 'Hours',
        'cheap': 'Known for',
        'map': 'Map',
        'walk': 'walk',
        'tf': 'Tax-free',
        'no_tf': 'No tax-free',
        'app_open': 'Open this city in the app',
        'price_sec': 'Ten items that cost less than in Korea',
        'price_sub': 'Japan reference vs Korean low',
        'item_col': 'Item',
        'jp_col': 'Japan (ref.)',
        'kr_col': 'Korea (low)',
        'cmp_col': 'Ratio',
        'price_note': ('Japan figures are shelf prices seen at Don Quijote, drugstores and Daiso plus published lows; '
                       'Korean figures are the lowest pharmacy, Coupang and direct-import listings. The ratio is the '
                       'Korean price divided by the Japanese price converted to won. Shelves and prices move daily, '
                       'and the won figure shifts with the exchange rate.'),
        'rule_sec': 'Tax refund and bringing it home',
        'rule_sub': 'from 2026-11-01',
        'prep_sec': 'Before you fly',
        'prep_sub': 'packing',
        'hotel_sec': 'Stays close to the shopping streets',
        'hotel_sub': 'about 5 minutes on foot',
        'aff': 'Affiliate',
        'hotel_cta': 'See the hotel',
        'hotel_cta_aff': 'Open via affiliate link',
        'hotel_note': ('Walking times are from Google Maps (2026-11-30). Booking through an affiliate link costs the '
                       'same, and a small commission goes to running the site.'),
        'faq_sec': 'Frequently asked',
        'app_cta_b': 'Open only the {city} shops in the app',
        'app_cta_p': 'Twenty items with prices and savings, shop hours and tax-free status, the ¥5,500 tax-free calculator and a departure checklist in one app.',
        'app_cta_a': 'Open {city} shops',
        'nav_title': 'Other cities & all shops',
        'all': 'All {n} shops',
        'foot': ('Sources: shop locations and hours from Google Maps (2026-11-30); published prices at Don Quijote, '
                 'Matsumotokiyoshi, Sundrug and Daiso; Korea Customs traveller guidance. An information helper — it '
                 'does not sell or broker.'),
        'privacy': 'Privacy policy & disclaimer',
        'about': 'About', 'terms': 'Terms of use', 'guides': 'Guides',
        'stat1': 'Shops',
        'stat2': 'Tax-free',
        'stat3': '24 hours',
        'points': 'By station · tax-free status · vs Korean prices',
    },
}

SH_CITY = {
    'tokyo': {
        'kicker_ko': '우에노 · 신주쿠 · 긴자 · 시부야 · 하라주쿠 · 아키하바라',
        'kicker_en': 'Ueno · Shinjuku · Ginza · Shibuya · Harajuku · Akihabara',
        'tips_ko': [
            '24시간 매장이 3곳입니다 — 마츠키요 신주쿠 히가시구치, MEGA 돈키호테 시부야, 돈키호테 아키하바라. 심야·새벽에 짐을 사기 좋습니다.',
            'OS드럭 우에노는 상비약·파스가 싸지만 면세가 없고 현금만 받습니다(매일 10:00–19:45). 다른 매장의 면세가와 비교해 보세요.',
            '코쿠민 아트레 아키하바라는 역 건물 3층이라 비 오는 날 편하고, 다이소 하라주쿠는 역에서 도보 1분입니다.',
            '마츠키요 신주쿠 히가시구치와 선드럭 신주쿠 니시구치는 쿠폰 5~7%와 면세를 같이 받습니다. 계산 전에 쿠폰을 먼저 보여주세요.',
            '늦은 시간까지 할인을 보려면 23시까지 하는 마츠키요 긴자 본점이 낫습니다. 다만 관광객이 몰려 면세 줄이 길어 저녁 시간대가 빠릅니다.',
        ],
        'tips_en': [
            'Three shops are open 24 hours — Matsumotokiyoshi Shinjuku East, MEGA Don Quijote Shibuya and Don Quijote Akihabara — handy for a late-night run.',
            'OS Drug Ueno is the cheapest for medicine and patches, but it has no tax-free counter and takes cash only (daily 10:00–19:45). Compare with a tax-free price elsewhere.',
            'Kokumin Atré Akihabara is on the third floor of the station building, handy in rain; Daiso Harajuku is 1 minute from the station.',
            'Matsumotokiyoshi Shinjuku East and Sundrug Shinjuku West both take a 5–7% coupon on top of tax-free. Show the coupon before paying.',
            'For a late-evening run, Matsumotokiyoshi Ginza is open to 23:00, though the tourist tax-free queue is shorter later in the day.',
        ],
    },
    'osaka': {
        'kicker_ko': '난바 · 신사이바시',
        'kicker_en': 'Namba · Shinsaibashi',
        'tips_ko': [
            '난바 4곳이 도보 0~5분 안에 붙어 있습니다 — 선드럭 난바(도보 0분), OS드럭 난바(2분), 코쿠민 난바시티(3분), 돈키호테 도톤보리(5분).',
            '코쿠민 난바시티는 아침 7시부터 열고 지하철과 바로 이어집니다. 출국 전 마지막 상비약을 사기 좋습니다.',
            '선드럭 난바는 난바 1번가 지하가 안이라 비·더위에 강합니다.',
            'OS드럭 난바는 현금만 받고 면세가 없습니다. 카드로 결제하고 환급까지 받으려면 다른 매장으로 가세요.',
            '다이소 신사이바시는 3층 규모로 넓고 22시까지 합니다. 110엔 균일 잡화를 한 번에 사기 좋습니다.',
        ],
        'tips_en': [
            'Four Namba shops sit 0–5 minutes apart: Sundrug Namba (0 min), OS Drug Namba (2), Kokumin Namba City (3) and Don Quijote Dotonbori (5).',
            'Kokumin Namba City opens at 07:00 and connects straight to the subway — good for a last purchase before the airport.',
            'Sundrug Namba is inside the Namba 1-ban-gai arcade, so rain or heat does not matter.',
            'OS Drug Namba takes cash only and does no tax-free. For a card payment and a refund, go to another shop.',
            'Daiso Shinsaibashi spreads over three floors and stays open to 22:00 — one stop for ¥110 travel goods.',
        ],
    },
    'fukuoka': {
        'kicker_ko': '텐진 · 하카타',
        'kicker_en': 'Tenjin · Hakata',
        'tips_ko': [
            '텐진 3곳(돈키호테 텐진·마츠키요 미나 텐진·선드럭 텐진)이 도보 3~10분 거리라 한 번에 돌 수 있습니다.',
            '돈키호테 텐진은 24시간이라 하카타·텐진 쇼핑의 마무리로 좋습니다.',
            '마츠키요 미나 텐진은 아침 8시부터, 지하철과 이어진 빌딩 안입니다.',
            '다이소는 하카타 버스터미널 5층 한 곳입니다. 하카타역 앞이라 기차 타기 전에 들르기 좋습니다.',
            '텐진 3곳 모두 면세와 쿠폰이 됩니다. 선드럭 텐진은 23시까지 해 저녁 마지막 코스로 쓰기 좋습니다.',
        ],
        'tips_en': [
            'The three Tenjin shops (Don Quijote Tenjin, Matsumotokiyoshi Mina Tenjin and Sundrug Tenjin) are 3–10 minutes apart, so one loop covers them.',
            'Don Quijote Tenjin is open 24 hours — a good last stop after a Tenjin shopping day.',
            'Matsumotokiyoshi Mina Tenjin opens at 08:00 in a building linked to the subway.',
            'Daiso is the single Hakata stop, on the fifth floor of the bus terminal right by Hakata Station — easy before a train.',
            'All three Tenjin shops do tax-free and take coupons; Sundrug Tenjin runs to 23:00 for a late finish.',
        ],
    },
}


# ------------------------------------------------- same-city cross-linking --
XT_TOOLS = [
    ('shopping', '🛒', '쇼핑', 'Shop', '매장 · 인기템 가격 · 면세', 'shops, prices, tax-free'),
    ('jmh', '💉', '마운자로', 'Mounjaro', '클리닉 공개가 · 진찰료', 'clinic prices, fees'),
    ('whisky', '🥃', '위스키', 'Whisky', '리쿼샵 · 2L·US$400', 'shops, 2 L / US$400'),
    ('pokemon-cards', '🃏', '포켓몬', 'Cards', '카드숍 · PSA 시세', 'card shops, PSA prices'),
]
XT_PATH = {'shopping': '/shopping/{slug}/', 'jmh': '/Japan-mounjaro-helper/{slug}/',
           'whisky': '/whisky/{slug}/', 'pokemon-cards': '/pokemon-cards/{slug}/'}


def cross_tool(slug, lang, current):
    """Same city, other tools — the link ring between the four city guides."""
    city = CITY[slug]
    cards = []
    for key, ico, ko, en, sub_ko, sub_en in XT_TOOLS:
        if key == current:
            continue
        if lang == 'en':
            href = ('/Japan-mounjaro-helper/en/' + slug + '/') if key == 'jmh' else ('/' + key + '/en/' + slug + '/')
        else:
            href = XT_PATH[key].format(slug=slug)
        label = (city['en'] + ' ' + en) if lang == 'en' else (city['ko'] + ' ' + ko)
        sub = sub_en if lang == 'en' else sub_ko
        cards.append(f'<a class="xt-card" href="{href}"><span class="xt-ico" aria-hidden="true">{ico}</span>'
                     f'<b>{esc(label)}</b><em>{esc(sub)}</em></a>')
    title = '같은 도시의 다른 도구' if lang == 'ko' else 'Same city, other tools'
    if lang == 'ko':
        head = f'{city["ko"]} 하나로 보기'
    else:
        head = f'Plan {city["en"]} in one place'
    more = ('가이드 전체 보기 · 24페이지' if lang == 'ko' else 'All city guides · 24 pages')
    all_href = '/guides/en/' if lang == 'en' else '/guides/'
    more_aria = '가이드 전체 보기' if lang == 'ko' else 'All city guides'
    return (f'<nav class="xtool" aria-label="{esc(title)}">\n'
            f'  <h3 class="sec">{esc(title)} <small>· {esc(head)}</small></h3>\n'
            f'  <div class="xt-grid">{"".join(cards)}</div>\n'
            f'  <a class="xt-all" href="{all_href}" aria-label="{esc(more_aria)}">{esc(more)} →</a>\n'
            f'</nav>\n')


# --------------------------------------------------------------------- CSS --
CSS = """
@font-face{font-family:'PretendardQS';src:url('/fonts/pretendard-qs.woff2') format('woff2');font-weight:45 920;font-style:normal;font-display:swap}
:root{
  --bg:%(bg)s;--card:#fff;--ink:%(ink)s;--ink-2:%(ink2)s;--muted:%(muted)s;
  --line:%(line)s;--line-2:%(line2)s;--brand:%(brand)s;--brand-2:%(brand2)s;--brand-soft:%(soft)s;
  --radius:14px;--shadow:0 1px 2px rgba(17,17,17,.04);
  --font:'Pretendard Variable',Pretendard,'Plus Jakarta Sans',system-ui,sans-serif;
  --num:'Plus Jakarta Sans','Pretendard Variable',Pretendard,system-ui,sans-serif;
}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0}
body{font-family:var(--font);background:var(--bg);color:var(--ink);font-size:15px;line-height:1.62;letter-spacing:-.012em;-webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:break-word}
a{color:var(--brand-2);text-decoration:none}
.shell{max-width:560px;margin:0 auto;min-height:100vh;padding-bottom:30px}
@media(min-width:620px){body{background:%(bgout)s}.shell{box-shadow:0 0 0 1px rgba(17,17,17,.05),0 18px 60px rgba(17,17,17,.10)}}
/* 상단 고정 브랜드 헤더 + 크림식 누끼 숏컷 바 — A안 모던 에디토리얼 라이트 */
.qs-bar{
  position:sticky;top:0;z-index:34;
  background:#ffffff;
  border-bottom:1px solid #ebebee;
  padding:calc(10px + env(safe-area-inset-top)) 0 0;
  font-family:var(--font);
  -webkit-font-smoothing:antialiased;
}
.brand-top{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0 auto 6px;padding:0 16px}
.brand-top .brand-home{display:inline-flex;align-items:center;gap:7px;min-width:0;text-decoration:none;color:#111111}
.brand-top .brand-logo{width:28px;height:28px;border-radius:50%%;object-fit:contain;display:block;flex:0 0 auto}.brand-stamp{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:6px;background:#e11d48;color:#ffffff;font-size:13px;font-weight:900;line-height:1;letter-spacing:0;flex:0 0 auto}
.brand-top .brand-word{font-family:var(--num);font-size:17px;font-weight:800;letter-spacing:-.04em;color:#111111;line-height:1;white-space:nowrap}
.brand-top .brand-home:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-row{
  display:flex;align-items:flex-start;gap:0;padding:0 2px 9px;
}
.qs-pill{
  flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;gap:0;
  padding:0;border:0;background:none;text-decoration:none;position:relative;
  font-family:inherit;font-size:11.5px;font-weight:500;line-height:14px;
  letter-spacing:-.3px;color:#666666;white-space:nowrap;
  -webkit-tap-highlight-color:transparent;transition:color .15s;
}
.qs-ico{
  width:52px;height:52px;flex:0 0 auto;display:flex;align-items:center;justify-content:center;
  background:transparent;border:0;border-radius:0;transition:transform .12s;
}
.qs-ico img{display:block;width:100%%;height:100%%;object-fit:contain;background:#ffffff;border-radius:0}
.qs-lblwrap{display:inline-flex;align-items:flex-start;gap:2px;max-width:100%%;min-width:0;margin-top:1px}
.qs-lbl{display:block;max-width:100%%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qs-dot{flex:0 0 auto;width:6px;height:6px;border-radius:50%%;background:#e0354b;margin-top:2px}
.qs-mark{display:block;width:16px;height:3px;border-radius:2px;background:transparent;margin-top:3px}
.qs-pill:active .qs-ico{transform:scale(.94)}
.qs-pill:focus-visible{outline:2px solid #111111;outline-offset:2px;border-radius:6px}
.qs-pill.is-active{color:#111111;font-weight:800}
.qs-pill.is-active .qs-mark{background:#c9a24d}
.head{padding:14px 16px 10px}
.brand{display:flex;align-items:center;gap:11px}
.logo{width:42px;height:42px;border-radius:12px;flex:0 0 auto;display:block;object-fit:contain;background:#fff;border:1px solid #e4e4e7;box-shadow:0 1px 2px rgba(17,17,17,.04);padding:2px}
.brand-text{flex:1 1 auto;min-width:0}
.brand h1{margin:0;font-size:17px;line-height:1.26;letter-spacing:-.035em;font-weight:800}
.brand p{margin:2px 0 0;font-size:11.5px;color:var(--muted);font-weight:600;letter-spacing:-.01em}
.lang-switch{flex:0 0 auto;display:flex;gap:2px;background:#f4f4f6;border:1px solid #ececef;padding:3px;border-radius:999px}
.lang-btn{border:0;font-family:var(--font);font-size:11px;font-weight:800;color:#71717a;padding:5px 10px;border-radius:999px;min-width:34px;text-align:center;line-height:1.1;text-decoration:none}
.lang-btn.is-active{background:#111111;color:#ffffff}
.meta-row{display:flex;align-items:center;gap:6px;margin-top:9px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:5px;border:1px solid var(--line);background:#fff;color:var(--ink-2);font-size:10.5px;font-weight:700;line-height:1;padding:6px 9px;border-radius:999px}
.pill.brand{background:var(--brand-soft);border-color:var(--brand-soft);color:var(--brand-2)}
.verified{font-size:10.5px;color:var(--muted);font-weight:700;margin-left:auto;white-space:nowrap}
.crumb{display:flex;flex-wrap:wrap;align-items:center;gap:4px;padding:2px 16px 0;font-size:11.5px;color:var(--muted)}
.crumb a{color:var(--brand-2);font-weight:700}
.crumb i{font-style:normal;color:#a1a1aa}
main{padding:10px 14px 0}
.hero{background:linear-gradient(158deg,%(g1)s 0%%,%(g2)s 55%%,%(g3)s 100%%);border-radius:var(--radius);padding:12px 15px 11px;color:#fff;box-shadow:0 10px 26px %(glow)s}
.hero-pill{display:inline-flex;align-items:center;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);color:#fff;font-size:11px;font-weight:700;padding:5px 11px;border-radius:999px;line-height:1.1}
.hero h2{margin:7px 0 0;font-size:20.5px;line-height:1.26;letter-spacing:-.045em;font-weight:800;color:#fff}
.hero-sub{margin:4px 0 0;font-size:12px;line-height:1.42;color:rgba(255,255,255,.72)}
.hero-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:9px}
.stat{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:7px 8px 8px;min-width:0}
.stat span{display:block;font-size:10.5px;font-weight:600;color:#a1a1aa;line-height:1.3}
.stat strong{display:block;margin-top:3px;font-size:16px;font-weight:800;letter-spacing:-.03em;color:#fff;line-height:1.2;font-variant-numeric:tabular-nums;font-family:var(--num)}
.lead{margin:12px 2px 0;font-size:13px;line-height:1.74;color:var(--ink-2)}
.points{margin:8px 2px 0;font-size:11.5px;font-weight:700;color:var(--muted);letter-spacing:-.01em;line-height:1.45}
h3.sec{margin:24px 2px 9px;font-size:16.5px;letter-spacing:-.035em;font-weight:800;display:flex;align-items:baseline;gap:7px}
h3.sec.first{margin-top:15px}
h3.sec small{font-size:11px;font-weight:700;color:var(--muted);letter-spacing:-.01em}
h4.area{margin:14px 2px 0;font-size:11.5px;font-weight:800;color:var(--brand-2);letter-spacing:-.01em;display:flex;align-items:center;gap:6px}
h4.area em{font-style:normal;color:var(--muted);font-weight:700}
h4.area::after{content:'';flex:1 1 auto;height:1px;background:var(--line)}
.shop{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);padding:13px 13px 12px;margin-top:9px}
.s-top{display:flex;align-items:flex-start;gap:8px}
.s-name{flex:1 1 auto;min-width:0}
.s-name b{display:block;font-size:14.5px;line-height:1.35;letter-spacing:-.03em;font-weight:800}
.s-name span{display:block;margin-top:1px;font-size:11px;color:var(--muted);letter-spacing:-.01em}
.tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.tag{font-size:10px;font-weight:700;padding:4px 8px;border-radius:999px;border:1px solid var(--line);background:#f8fafb;color:var(--muted)}
.tag.area{background:var(--brand-soft);border-color:var(--brand-soft);color:var(--brand-2)}
.tag.ok{background:#eef7ee;border-color:#d6ead6;color:#2f6b35}
.tag.no{background:#f8f5f2;border-color:#efe7df;color:#9a6a3a}
dl.kv{margin:9px 0 0;display:grid;gap:5px}
dl.kv div{display:grid;grid-template-columns:64px 1fr;gap:8px;font-size:12px;line-height:1.6}
dl.kv dt{color:var(--muted);font-weight:700;font-size:10.5px;padding-top:2px}
dl.kv dd{margin:0;color:var(--ink-2)}
.btl{display:flex;flex-wrap:wrap;gap:4px}
.btl span{font-size:10.5px;font-weight:700;background:#f8fafb;border:1px solid var(--line);border-radius:8px;padding:3px 7px;color:var(--ink-2);font-variant-numeric:tabular-nums;font-family:var(--num)}
.s-acts{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:5px;height:36px;padding:0 13px;border-radius:11px;font-size:12px;font-weight:700;letter-spacing:-.02em;border:1px solid var(--line);background:#fff;color:var(--ink-2)}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}
.btn svg{width:13px;height:13px;flex:0 0 auto}
.applink{display:inline-flex;align-items:center;gap:5px;margin-top:9px;font-size:11px;font-weight:700;color:var(--brand-2)}
.tbl-wrap{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);-webkit-overflow-scrolling:touch}
table.cmp{width:100%%;border-collapse:collapse;font-size:11.5px;font-variant-numeric:tabular-nums;font-family:var(--num)}
table.cmp th,table.cmp td{padding:9px 8px;border-bottom:1px solid var(--line-2);text-align:right;white-space:nowrap}
table.cmp thead th{font-size:10px;color:var(--muted);font-weight:700;background:#f8fafb}
table.cmp th:first-child,table.cmp td:first-child{text-align:left;position:sticky;left:0;background:#fff;font-weight:700;color:var(--ink);min-width:132px;box-shadow:1px 0 0 var(--line-2);white-space:normal}
table.cmp thead th:first-child{background:#f8fafb;z-index:2}
table.cmp tbody tr:last-child th,table.cmp tbody tr:last-child td{border-bottom:0}
table.cmp th em,table.cmp td em{display:block;font-style:normal;font-size:9.5px;color:var(--muted);font-weight:600}
table.cmp td.hi{font-weight:800;color:#b91c1c}
table.cmp td.lo{font-weight:800;color:#15803d}
.tbl-note{margin:8px 3px 0;font-size:10.5px;color:var(--muted);line-height:1.65}
.box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:13px 14px;box-shadow:var(--shadow)}
.box ul{margin:0;padding-left:17px;font-size:12.5px;line-height:1.7;color:var(--ink-2)}
.box li{margin-top:8px}
.box li:first-child{margin-top:0}
.box li b{color:var(--ink);font-weight:800}
.faq{display:grid;gap:8px}
.faq details{background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);overflow:hidden}
.faq summary{list-style:none;cursor:pointer;padding:12px 13px;font-size:12.5px;font-weight:700;line-height:1.5;color:var(--ink);display:flex;gap:8px;align-items:flex-start}
.faq summary::-webkit-details-marker{display:none}
.faq summary::after{content:'+';margin-left:auto;color:var(--brand);font-size:15px;line-height:1.2}
.faq details[open] summary::after{content:'–'}
.faq .a{padding:0 13px 13px;font-size:12px;line-height:1.72;color:var(--ink-2)}
.cta{margin-top:20px;background:linear-gradient(150deg,%(g2)s,%(g3)s);border-radius:var(--radius);padding:16px;color:#fff;box-shadow:0 10px 26px %(glow)s}
.cta b{display:block;font-size:15px;letter-spacing:-.03em;line-height:1.4}
.cta p{margin:4px 0 0;font-size:11.5px;color:rgba(255,255,255,.86);line-height:1.6}
.cta a{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:11px;height:42px;border-radius:12px;background:#fff;color:var(--brand-2);font-size:13px;font-weight:800}
.cta a svg{width:15px;height:15px}
.citynav{margin-top:20px}
.citynav .row{display:flex;flex-wrap:wrap;gap:7px}
.citynav a{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:8px 12px;font-size:12px;font-weight:700;color:var(--ink-2)}
.citynav a.is-on{background:var(--brand);border-color:var(--brand);color:#fff}
.citynav em{font-style:normal;font-size:10.5px;color:var(--muted);font-weight:600}
.citynav a.is-on em{color:rgba(255,255,255,.85)}
.foot{margin:22px 4px 0;font-size:10.5px;color:var(--muted);line-height:1.7}
.foot a{color:var(--brand-2);font-weight:700}
/* 같은 도시 다른 도구 카드 */
.xtool{margin-top:20px}
.xt-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.xt-card{display:block;background:#fff;border:1px solid var(--line);border-radius:14px;padding:11px 12px;box-shadow:var(--shadow);text-decoration:none;color:var(--ink)}
.xt-card .xt-ico{display:block;font-size:17px;line-height:1.2}
.xt-card b{display:block;margin-top:3px;font-size:12.5px;letter-spacing:-.02em;color:var(--ink)}
.xt-card em{display:block;margin-top:2px;font-style:normal;font-size:10.5px;line-height:1.45;color:var(--muted);font-weight:600}
.xt-card:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.xt-all{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:8px;padding:9px 12px;border-radius:12px;border:1px dashed var(--line);background:#fff;font-size:11.5px;font-weight:800;color:var(--brand-2);letter-spacing:-.02em}
.xt-all:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
/* 쇼핑 숙소 카드 */
.htl{margin-top:10px;background:#fff;border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);overflow:hidden}
.htl img{display:block;width:100%%;height:auto;aspect-ratio:320/200;object-fit:cover;background:#eef0f6}
.htl-b{padding:11px 13px 13px}
.htl-b h4{margin:5px 0 0;font-size:14px;letter-spacing:-.02em;line-height:1.35}
.htl-b .ja{margin:2px 0 0;font-size:11px;color:var(--muted);font-weight:600;line-height:1.4}
.htl-b p{margin:6px 0 0;font-size:12px;line-height:1.55;color:var(--ink-2);font-weight:600}
.htl-b p.meta{margin-top:4px;font-size:10.5px;color:var(--muted);font-weight:700}
.htl-b a{display:flex;align-items:center;justify-content:center;margin-top:9px;background:#111111;color:#fff;border-radius:10px;padding:10px 12px;font-size:12.5px;font-weight:800;letter-spacing:-.02em}
.htl-tag{display:inline-block;background:#f4f4f5;color:#3f3f46;border:1px solid #e4e4e7;border-radius:999px;font-size:10px;font-weight:800;padding:2px 7px;line-height:1.3}
:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
/* 카드 2px 샴페인 골드 테두리 (#c9a24d) */
.shop,.htl{border:2px solid #c9a24d;box-shadow:0 2px 12px rgba(201,162,77,.16)}
"""

THEME = {
    'whisky': {
        'bg': '#f7f7f8', 'bgout': '#ececee', 'ink': '#111111', 'ink2': '#3f3f46',
        'muted': '#71717a', 'line': '#e4e4e7', 'line2': '#f4f4f5',
        'brand': '#111111', 'brand2': '#111111', 'soft': '#f4f4f5',
        'g1': '#111111', 'g2': '#111111', 'g3': '#111111',
        'glow': 'rgba(17,17,17,.18)',
    },
    'pokemon-cards': {
        'bg': '#f7f7f8', 'bgout': '#ececee', 'ink': '#111111', 'ink2': '#3f3f46',
        'muted': '#71717a', 'line': '#e4e4e7', 'line2': '#f4f4f5',
        'brand': '#111111', 'brand2': '#111111', 'soft': '#f4f4f5',
        'g1': '#111111', 'g2': '#111111', 'g3': '#111111',
        'glow': 'rgba(17,17,17,.18)',
    },
    'shopping': {
        'bg': '#f7f7f8', 'bgout': '#ececee', 'ink': '#111111', 'ink2': '#3f3f46',
        'muted': '#71717a', 'line': '#e4e4e7', 'line2': '#f4f4f5',
        'brand': '#111111', 'brand2': '#111111', 'soft': '#f4f4f5',
        'g1': '#111111', 'g2': '#111111', 'g3': '#111111',
        'glow': 'rgba(17,17,17,.18)',
    },
}

SVG_PIN = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round"><path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/>'
           '<circle cx="12" cy="10" r="2.4"/></svg>')
SVG_WEB = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 3 2.6 15 0 18M12 3c-2.6 3-2.6 15 0 18"/></svg>')
SVG_ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
             'stroke-linejoin="round"><path d="M5 12h13M13 6l6 6-6 6"/></svg>')

QS_ICON = {
    '🏠': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#fb923c" d="M3 10.5 12 3l9 7.5V20a1.5 1.5 0 0 1-1.5 1.5H14v-6h-4v6H4.5A1.5 1.5 0 0 1 3 20v-9.5z"/><path fill="#fed7aa" d="M10 15.5h4v6h-4z"/></svg>',
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#60a5fa" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="m14.2 5.2 4.6 4.6-7.6 7.6a1.5 1.5 0 0 1-1.06.44H6.5v-3.64c0-.4.16-.78.44-1.06l7.26-7.94Z" fill="#10b981"/><path d="m16.5 3 4.5 4.5M18.8 5.2l-1.8 1.8M6.5 17.5 3 21" stroke="#047857" stroke-width="1.9" stroke-linecap="round"/><path d="m11 9.5 2 2m-4.2.7 2 2" stroke="#ecfdf5" stroke-width="1.6" stroke-linecap="round"/></svg>',
    '🥃': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M9 4.5h6l.8 5.2c.3 2-.8 4-2.8 4.6v3.7h2.5v1.5h-7V18H11v-3.7c-2-.6-3.1-2.6-2.8-4.6L9 4.5Z" fill="#fef3c7" stroke="#92400e" stroke-width="1.5" stroke-linejoin="round"/><path d="M8.4 10.5c0 1.8 1.4 3.3 3.6 3.3s3.6-1.5 3.6-3.3H8.4Z" fill="#f59e0b"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#8b5cf6"/><path fill="none" stroke="#ede9fe" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
}

QS_ICON_ON = {
    '🛒': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#ffffff" d="M5 8h14l-1.2 12.2A1.5 1.5 0 0 1 16.3 21.5H7.7a1.5 1.5 0 0 1-1.5-1.3L5 8z"/><path fill="none" stroke="#c7c7cf" stroke-width="2" stroke-linecap="round" d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    '💉': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="m14.2 5.2 4.6 4.6-7.6 7.6a1.5 1.5 0 0 1-1.06.44H6.5v-3.64c0-.4.16-.78.44-1.06l7.26-7.94Z" fill="#10b981"/><path d="m16.5 3 4.5 4.5M18.8 5.2l-1.8 1.8M6.5 17.5 3 21" stroke="#6ee7b7" stroke-width="1.9" stroke-linecap="round"/><path d="m11 9.5 2 2m-4.2.7 2 2" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round"/></svg>',
    '🥃': '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M9 4.5h6l.8 5.2c.3 2-.8 4-2.8 4.6v3.7h2.5v1.5h-7V18H11v-3.7c-2-.6-3.1-2.6-2.8-4.6L9 4.5Z" fill="#fef3c7" stroke="#fde68a" stroke-width="1.5" stroke-linejoin="round"/><path d="M8.4 10.5c0 1.8 1.4 3.3 3.6 3.3s3.6-1.5 3.6-3.3H8.4Z" fill="#f59e0b"/></svg>',
    '🃏': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9.5" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12a9.5 9.5 0 0 1 19 0z" fill="#ef4444" stroke="#1e293b" stroke-width="1.5"/><path d="M2.5 12h19" stroke="#1e293b" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="#ffffff" stroke="#1e293b" stroke-width="1.8"/><circle cx="12" cy="12" r="1.2" fill="#cbd5e1"/></svg>',
    '🗂️': '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3.5" y="4" width="17" height="16" rx="3" fill="#ffffff"/><path fill="none" stroke="#111111" stroke-width="1.5" stroke-linecap="round" d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5.5"/></svg>',
}

QS = {
    'ko': [('https://jpsave.com/', 'home', '홈', 'home'), ('https://jpsave.com/shopping/', 'shopping', '쇼핑', 'shopping'),
           ('https://jpsave.com/Japan-mounjaro-helper/', 'mounjaro', '마운자로', 'jmh'),
           ('https://jpsave.com/whisky/', 'whisky', '위스키', 'whisky'),
           ('https://jpsave.com/pokemon-cards/', 'pokemon', '포켓몬', 'pokemon-cards'),
           ('https://jpsave.com/luxury/', 'luxury', '명품·시계', 'luxury')],
    'en': [('https://jpsave.com/en/', 'home', 'Home', 'home'), ('https://jpsave.com/shopping/en/', 'shopping', 'Shopping', 'shopping'),
           ('https://jpsave.com/Japan-mounjaro-helper/en/', 'mounjaro', 'Mounjaro', 'jmh'),
           ('https://jpsave.com/whisky/en/', 'whisky', 'Whisky', 'whisky'),
           ('https://jpsave.com/pokemon-cards/en/', 'pokemon', 'Pokémon', 'pokemon-cards'),
           ('https://jpsave.com/luxury/en/', 'luxury', 'Luxury', 'luxury')],
}


def qs_bar(lang: str, tool: str, ko_url: str, en_url: str) -> str:
    pills = []
    for href, ico, label, active_id in QS[lang]:
        on = active_id == tool
        cls = 'qs-pill is-active' if on else 'qs-pill'
        aria = ' aria-current="page"' if on else ''
        img = ('<span class="qs-ico" aria-hidden="true"><img src="/img/nav/%s.png" alt="" width="52" height="52" '
               'decoding="async"></span>' % ico)
        dot = '<i class="qs-dot" aria-hidden="true"></i>' if ico == 'luxury' else ''
        lbl = '<span class="qs-lblwrap"><span class="qs-lbl">%s</span>%s</span><i class="qs-mark" aria-hidden="true"></i>' % (label, dot)
        inner = img + lbl
        pills.append(f'<a class="{cls}" href="{href}"{aria}>{inner}</a>' if not on
                     else f'<span class="{cls}"{aria}>{inner}</span>')
    aria = 'jpsave.com 사이트 이동' if lang == 'ko' else 'jpsave.com site switcher'
    home = '/en/' if lang == 'en' else '/'
    aria_home = 'Home' if lang == 'en' else '홈'
    ko_cls = 'lang-btn is-active' if lang == 'ko' else 'lang-btn'
    en_cls = 'lang-btn is-active' if lang == 'en' else 'lang-btn'
    switch = (f'<div class="lang-switch" role="group" aria-label="Language">'
              f'<a class="{ko_cls}" href="{ko_url}" hreflang="ko">한국어</a>'
              f'<a class="{en_cls}" href="{en_url}" hreflang="en">EN</a></div>')
    brand_top = (f'<div class="brand-top"><a class="brand-home" href="{home}" aria-label="JP-SAVE {aria_home}">'
                 '<img class="brand-logo" src="/jpsave-logo.png" alt="JP-SAVE" width="28" height="28"><span class="brand-word">JP-SAVE</span></a>'
                 f'{switch}</div>')
    return (f'<nav class="qs-bar" aria-label="{aria}">{brand_top}'
            f'<div class="qs-row">{"".join(pills)}</div></nav>')


def lang_router(tool: str, slug: str) -> str:
    target = f'/{tool}/en/{slug}/'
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


# ------------------------------------------------------------- page builder -
STATION_KO = {
    '銀座駅': '긴자역', '渋谷駅': '시부야역', '新宿駅': '신주쿠역', '東京駅': '도쿄역',
    '有楽町駅': '유라쿠초역', '秋葉原駅': '아키하바라역', 'なんば駅': '난바역',
    '心斎橋駅': '심사이바시역', '大阪梅田駅': '오사카 우메다역', '長堀橋駅': '나가호리바시역',
    '中洲川端駅': '나카스카와바타역', '天神駅': '텐진역', '博多駅': '하카타역', '難波駅': '난바역',
    '上野駅': '우에노역', '原宿駅': '하라주쿠역',
}


def st_label(s, lang):
    """Station name for the reader, with the Japanese name kept for maps."""
    if lang == 'en':
        return s['stEn']
    ko = STATION_KO.get(s['st'], s['st'])
    return f'{ko} ({s["st"]})' if ko != s['st'] else ko


def paid_shop_cards_whisky(shops, lang):
    """Group whisky shops by station and render cards."""
    t = WH[lang]
    groups = {}
    order = []
    for s in shops:
        key = st_label(s, lang)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(s)
    out = []
    for key in order:
        rows = groups[key]
        unit = '곳' if lang == 'ko' else (' shop' if len(rows) == 1 else ' shops')
        out.append(f'<h4 class="area">{esc(key)} <em>{len(rows)}{unit}</em></h4>')
        for s in rows:
            name = s['en'] if lang == 'en' else s['ko']
            ja = s['ja']
            hours = s['hEn'] if lang == 'en' else s['h']
            hl = s['hlEn'] if lang == 'en' else s['hl']
            tf = s.get('tf')
            tf_tag = (f'<span class="tag ok">{esc(t["taxfree"])}</span>' if tf
                      else f'<span class="tag no">{esc(t["no_taxfree"])}</span>')
            btl = []
            for b in s.get('btl', []):
                bname = b[1] if lang == 'en' else b[0]
                bprice = b[2]
                if bprice:
                    btl.append(f'<span>{esc(bname)} {yen(bprice)}</span>')
                else:
                    btl.append(f'<span>{esc(bname)}</span>')
            maps = ('https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                    + '&query_place_id=' + quote(s['pid']))
            walk = (f'{t["walk"]} {s["w"]} min' if lang == 'en' else f'도보 {s["w"]}분')
            station = st_label(s, lang)
            out.append(f"""
    <article class="shop">
      <div class="s-top"><div class="s-name"><b>{esc(name)}</b><span>{esc(ja)}</span></div></div>
      <div class="tags"><span class="tag area">{esc(walk)}</span>{tf_tag}</div>
      <dl class="kv">
        <div><dt>{esc(t['hours'])}</dt><dd>{esc(hours)}</dd></div>
        <div><dt>{esc(t['bottles'])}</dt><dd class="btl">{''.join(btl)}</dd></div>
      </dl>
      <p class="lead" style="margin:8px 0 0;font-size:11.5px;color:var(--muted)">{esc(hl)}</p>
      <div class="s-acts">
        <a class="btn primary" href="{esc(maps)}" target="_blank" rel="noopener">{SVG_PIN}{esc(t['map'])}</a>
      </div>
    </article>""")
    return ''.join(out)


def paid_shop_cards_pokemon(shops, lang):
    t = PK[lang]
    groups = {}
    order = []
    for s in shops:
        key = s['area']['en'] if lang == 'en' else s['area']['ko']
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(s)
    out = []
    for key in order:
        rows = groups[key]
        unit = '곳' if lang == 'ko' else (' shop' if len(rows) == 1 else ' shops')
        out.append(f'<h4 class="area">{esc(key)} <em>{len(rows)}{unit}</em></h4>')
        for s in rows:
            name = s['ja'] if lang == 'en' else s['ko']
            ja = '' if lang == 'en' else s['ja']
            hrs = ' · '.join(h[1] for h in s['hours'])
            days = {'all': '매일' if lang == 'ko' else 'Daily', 'weekday': '평일' if lang == 'ko' else 'Weekdays',
                    'weekend': '주말' if lang == 'ko' else 'Weekends', 'sat': '토' if lang == 'ko' else 'Sat',
                    'sun': '일' if lang == 'ko' else 'Sun', 'exthu': '목 제외' if lang == 'ko' else 'excl. Thu'}
            hours = ' · '.join(f'{days.get(h[0], h[0])} {h[1]}' for h in s['hours'])
            tags = []
            for k in s['tags']:
                lbl = {'pokemon': ('포켓몬 카드', 'Pokémon cards'), 'singles': ('싱글', 'Singles'),
                       'oripa': ('오리파', 'Sealed packs'), 'gacha': ('가챠', 'Gacha'),
                       'graded': ('PSA 감정품', 'PSA graded'), 'play': ('대전 공간', 'Play space')}[k]
                cls = 'tag area' if k == 'oripa' else 'tag'
                tags.append(f'<span class="{cls}">{esc(lbl[0] if lang == "ko" else lbl[1])}</span>')
            closed = s.get('closed')
            if closed == 'none':
                tags.append(f'<span class="tag ok">{esc(t["daily"])}</span>')
            elif closed:
                tags.append('<span class="tag no">%s</span>' % esc(
                    ('%s 휴무' % {'thu': '목요일', 'wed': '수요일', 'tue': '화요일'}.get(closed, closed))
                    if lang == 'ko' else ('Closed %s' % closed.capitalize())))
            maps = ('https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                    + '&query_place_id=' + quote(s['pid']))
            walk = (f'{t["walk"]} {s["walk"]} min' if lang == 'en' else f'도보 {s["walk"]}분')
            station = s['st']['en'] if lang == 'en' else s['st']['ko']
            web = s.get('url') or ''
            actions = [f'<a class="btn primary" href="{esc(maps)}" target="_blank" rel="noopener">{SVG_PIN}{esc(t["map"])}</a>']
            if web:
                actions.append(f'<a class="btn" href="{esc(web)}" target="_blank" rel="noopener nofollow">{SVG_WEB}{esc(t["web"])}</a>')
            out.append(f"""
    <article class="shop">
      <div class="s-top"><div class="s-name"><b>{esc(name)}</b>{f'<span>{esc(ja)}</span>' if ja else ''}</div></div>
      <div class="tags">{''.join(tags)}</div>
      <dl class="kv">
        <div><dt>{'역' if lang == 'ko' else 'Station'}</dt><dd>{esc(station)} · {esc(walk)}</dd></div>
        <div><dt>{esc(t['hours'])}</dt><dd>{esc(hours)}</dd></div>
      </dl>
      <div class="s-acts">{''.join(actions)}</div>
    </article>""")
    return ''.join(out)


def shop_cards_shopping(shops, lang):
    """Group the shopping shops by station and render cards."""
    t = SH[lang]
    groups = {}
    order = []
    for s in shops:
        key = st_label(s, lang)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(s)
    out = []
    for key in order:
        rows = groups[key]
        unit = '곳' if lang == 'ko' else (' shop' if len(rows) == 1 else ' shops')
        out.append(f'<h4 class="area">{esc(key)} <em>{len(rows)}{unit}</em></h4>')
        for s in rows:
            name = s['en'] if lang == 'en' else s['ko']
            ja = '' if lang == 'en' else s['ja']
            hours = s['hEn'] if lang == 'en' else s['h']
            hl = s['hlEn'] if lang == 'en' else s['hl']
            cheap = s['cheapEn'] if lang == 'en' else s['cheap']
            tf_tag = (f'<span class="tag ok">{esc(t["tf"])}</span>' if s.get('tf')
                      else f'<span class="tag no">{esc(t["no_tf"])}</span>')
            walk = (f'{t["walk"]} {s["w"]} min' if lang == 'en' else f'도보 {s["w"]}분')
            maps = ('https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                    + '&query_place_id=' + quote(s['pid']))
            out.append(f"""
    <article class="shop">
      <div class="s-top"><div class="s-name"><b>{esc(name)}</b>{f'<span>{esc(ja)}</span>' if ja else ''}</div></div>
      <div class="tags"><span class="tag area">{esc(walk)}</span>{tf_tag}</div>
      <dl class="kv">
        <div><dt>{esc(t['hours'])}</dt><dd>{esc(hours)}</dd></div>
        <div><dt>{esc(t['cheap'])}</dt><dd>{esc(cheap)}</dd></div>
      </dl>
      <p class="lead" style="margin:8px 0 0;font-size:11.5px;color:var(--muted)">{esc(hl)}</p>
      <div class="s-acts">
        <a class="btn primary" href="{esc(maps)}" target="_blank" rel="noopener">{SVG_PIN}{esc(t['map'])}</a>
      </div>
    </article>""")
    return ''.join(out)


def hotel_cards_shopping(hotels, slug, lang):
    t = SH[lang]
    out = []
    for h in hotels:
        if h['city'] != CITY[slug]['ko']:
            continue
        name = h['en'] if lang == 'en' else h['ko']
        why = h['whyEn'] if lang == 'en' else h['why']
        meta = h['metaEn'] if lang == 'en' else h['meta']
        tag = f'<span class="htl-tag">{esc(t["aff"])}</span>' if h.get('aff') else ''
        rel = 'sponsored noopener' if h.get('aff') else 'noopener'
        cta = t['hotel_cta_aff'] if h.get('aff') else t['hotel_cta']
        out.append(f"""
    <article class="htl">
      <img src="/shopping/img/hotel-{esc(h['id'])}.webp" alt="{esc(name)}" width="320" height="200" loading="lazy" decoding="async">
      <div class="htl-b">{tag}<h4>{esc(name)}</h4><p class="ja">{esc(h['ja'])}</p>
      <p>{esc(why)}</p><p class="meta">{esc(meta)}</p>
      <a href="{esc(h['href'])}" target="_blank" rel="{rel}">{esc(cta)}</a></div>
    </article>""")
    return ''.join(out)


def _close_min(hours):
    """Closing time in minutes from a shop hours string ('24시간', '매일 10:00–19:45')."""
    if '24시간' in hours or '24 hours' in hours.lower():
        return 24 * 60
    m = re.search(r'[–~-]\s*(\d{1,2}):(\d{2})', hours)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else -1


def build_shopping_page(slug, lang, shops_all, items, hotels, rules, preps, rate, rate_date):
    t = SH[lang]
    city = CITY[slug]
    c = SH_CITY[slug]
    ko_city = city['ko']
    shops = [s for s in shops_all if s['city'] == ko_city]
    n = len(shops)
    tf_shops = [s for s in shops if s.get('tf')]
    no_tf = [s for s in shops if not s.get('tf')]
    min_walk = min(s['w'] for s in shops)
    open24 = sum(1 for s in shops if _close_min(s['h']) >= 24 * 60)
    krw_per_yen = rate['KRW'] / rate['JPY']

    ko_url = f'{ORIGIN}/shopping/{slug}/'
    en_url = f'{ORIGIN}/shopping/en/{slug}/'
    canonical = en_url if lang == 'en' else ko_url

    priced = [it for it in items if it.get('jp') and it.get('kr')]
    top = sorted(priced, key=lambda x: -(x['kr'] / (x['jp'] * krw_per_yen)))[:10]
    rows = []
    for it in top:
        mult = it['kr'] / (it['jp'] * krw_per_yen)
        name = it['en'] if lang == 'en' else it['ko']
        size_txt = size_en(it['size']) if lang == 'en' else it['size']
        mult_txt = f'{mult:.1f}×' if lang == 'en' else multi(mult)
        rows.append(f'<tr><th scope="row">{esc(name)}<em>{esc(size_txt)} · {esc(it["ja"])}</em></th>'
                    f'<td>{yen(it["jp"])}<em>{won(it["jp"] * krw_per_yen)}</em></td>'
                    f'<td>{won(it["kr"])}</td><td class="hi">{mult_txt}</td></tr>')

    ntf = len(tf_shops)
    title = (f'{city["ko"]} 쇼핑 매장 {n}곳 — 드럭스토어·돈키호테·다이소 영업시간·면세'
             if lang == 'ko' else
             f'{city["en"]} drugstores & Daiso: {n} shops, hours, tax-free')
    desc = (f'{city["ko"]} 드럭스토어·돈키호테·다이소 매장 {n}곳의 위치·영업시간·도보·면세 여부와 인기템 한국 대비 가격, '
            f'5,500엔 면세 기준, 출국 체크리스트.'
            if lang == 'ko' else
            f'{n} drugstore, Don Quijote and Daiso shops in {city["en"]} with hours, walking times and '
            f'tax-free status, plus popular items priced against Korea and the ¥5,500 tax-free line.')
    h1 = f'{city["ko"]} 쇼핑 매장' if lang == 'ko' else f'{city["en"]} shopping shops'
    h1_sub = (f'{n}곳 · 영업시간·면세·가격' if lang == 'ko' else f'{n} shops · hours · tax-free · prices')
    hero = (f'{city["ko"]}에서 뭐가 어디서 싼가' if lang == 'ko'
            else f'Where to buy what in {city["en"]}')

    # ---- FAQ, everything derived from the app data
    faqs = []
    tf_names = ' · '.join(s['ko'] if lang == 'ko' else s['en'] for s in tf_shops)
    ntf_names = ' · '.join(s['ko'] if lang == 'ko' else s['en'] for s in no_tf)
    if lang == 'ko':
        q1 = f'{city["ko"]}에서 면세가 되는 매장은 어디인가요?'
        a1 = (f'게시된 면세 여부 기준으로 {n}곳 중 {ntf}곳입니다. ' + tf_names + '.')
        if no_tf:
            a1 += f' {ntf_names}는 면세 처리가 되지 않습니다.'
        a1 += ' 면세는 같은 날 같은 매장에서 세전 5,000엔(세금 포함 5,500엔)을 넘겨야 환급 대상이 됩니다.'
        faqs.append((q1, a1))

        close = max(_close_min(s['h']) for s in shops)
        late = [s['ko'] for s in shops if _close_min(s['h']) == close]
        hh, mm = divmod(close, 60)
        late_hours = '24시간' if close >= 24 * 60 else f'{hh:02d}:{mm:02d}'
        faqs.append((f'{city["ko"]}에서 가장 늦게까지 여는 매장은?',
                     f'가장 늦게까지 하는 곳은 {" · ".join(late)}입니다({late_hours}). '
                     '나머지 매장은 대부분 19:45~23:00에 닫으니 저녁 일정 뒤에 들를 때 확인하세요.'))

        near = [s for s in shops if s['w'] == min_walk]
        faqs.append(('역에서 가장 가까운 매장은?',
                     f'{near[0]["ko"]}({st_label(near[0], "ko")})가 도보 {min_walk}분입니다. '
                     '같은 역에 여러 곳이 모여 있으면 도보가 짧은 곳부터 도는 편이 좋습니다.'))

        daiso = [s['ko'] for s in shops if 'ダイソー' in s['ja']]
        faqs.append(('다이소도 있나요?',
                     (' · '.join(daiso) + ' — 110엔 균일 매장이 이 도시에 있습니다.') if daiso
                     else '게시된 매장 중 이 도시에 다이소는 없습니다. 다른 도시 가이드에서 확인하세요.'))

        faqs.append(('일본 소비세는 언제, 어떻게 돌려받나요?',
                     '2026-11-01부터 매장에서 세금을 빼주지 않습니다. 세금 포함 가격으로 결제한 뒤 출국할 때 세관 확인을 거쳐 '
                     '환급받습니다. 세전 5,000엔 이상을 같은 날 같은 매장에서 사야 하고, 구매일부터 90일 안에 출국해야 합니다.'))

        faqs.append(('상비약을 한국에 가져갈 때 제한이 있나요?',
                     '의약품은 1인당 수량 제한(보통 6개)이 있습니다. 이브 A정·이브 퀵 등 알릴이소프로필아세틸우레아(아프로날) '
                     '성분 제품은 2025년 4월부터 국내 반입이 막혀 있으니 성분표를 확인하세요.'))
    else:
        q1 = f'Which {city["en"]} shops do tax-free?'
        a1 = f'{ntf} of the {n} shops, on the tax-free flag shown here: ' + tf_names + '.'
        if no_tf:
            a1 += f' {ntf_names} does not.' if len(no_tf) == 1 else f' {ntf_names} do not.'
        a1 += ' Tax-free needs ¥5,000 before tax (¥5,500 on a tax-included tag) at one shop on one day.'
        faqs.append((q1, a1))

        close = max(_close_min(s['hEn']) for s in shops)
        late = [s['en'] for s in shops if _close_min(s['hEn']) == close]
        hh, mm = divmod(close, 60)
        late_hours = '24 hours' if close >= 24 * 60 else f'{hh:02d}:{mm:02d}'
        faqs.append((f'Which shop in {city["en"]} stays open latest?',
                     f'Open latest: {" · ".join(late)} ({late_hours}). Most others close between 19:45 and '
                     '23:00, so check before adding one to an evening.'))

        near = [s for s in shops if s['w'] == min_walk]
        faqs.append(('Which shop is closest to a station?',
                     f'{near[0]["en"]} ({near[0]["stEn"]}) at {min_walk} min on foot. Where several shops share '
                     'a station, start with the shortest walk.'))

        daiso = [s['en'] for s in shops if 'ダイソー' in s['ja']]
        faqs.append(('Is there a Daiso?',
                     (' · '.join(daiso) + ' — the flat ¥110 shop is in this city.') if daiso
                     else 'None of the listed shops in this city is a Daiso; see another city guide.'))

        faqs.append(('When and how is Japanese consumption tax refunded?',
                     'Since 2026-11-01 the shop no longer deducts it. You pay the tax-included price, then claim it back after '
                     'customs confirms the goods when you leave. One purchase of ¥5,000 before tax at one shop on one day '
                     'qualifies, and you must depart within 90 days.'))

        faqs.append(('Are there limits on bringing medicine into Korea?',
                     'Medicine has a per-person quantity limit, usually six. EVE A and EVE Quick contain '
                     'allylisopropylacetylurea (apronal) and Korea has blocked their import since April 2025 — check the '
                     'ingredient panel.'))

    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': t['site'], 'item': ORIGIN + '/shopping/'},
                {'@type': 'ListItem', 'position': 3, 'name': city[lang], 'item': canonical},
            ]},
            {'@type': 'WebPage', '@id': canonical + '#page', 'url': canonical, 'name': title,
             'description': desc, 'inLanguage': lang, 'dateModified': TODAY,
             'isPartOf': {'@type': 'WebSite', 'name': t['site'], 'url': ORIGIN + '/shopping/'},
             'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'about': {'@type': 'Thing', 'name': 'Drugstores, Don Quijote and Daiso shops in ' + city['en']}},
            {'@type': 'ItemList', 'name': (f'{city["ko"]} 쇼핑 매장' if lang == 'ko'
                                           else f'Shopping shops in {city["en"]}'),
             'numberOfItems': n,
             'itemListElement': [
                 {'@type': 'ListItem', 'position': i, 'name': s['en'] if lang == 'en' else s['ko'],
                  'url': 'https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                         + '&query_place_id=' + quote(s['pid'])}
                 for i, s in enumerate(shops, 1)]},
            {'@type': 'FAQPage', 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                for q, a in faqs]},
        ],
    }

    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p class="a">{esc(a)}</p></details>' for q, a in faqs)
    rule_html = ''.join(f'<li><b>{esc(k)}</b> — {esc(v)}</li>' for k, v in rules[lang])
    prep_html = ''.join(f'<li><b>{esc(k)}</b> — {esc(v)}</li>' for k, v in preps[lang])
    tips_html = ''.join(f'<li>{esc(x)}</li>' for x in c['tips_ko' if lang == 'ko' else 'tips_en'])
    shop_html = shop_cards_shopping(shops, lang)
    hotel_html = hotel_cards_shopping(hotels, slug, lang)
    nav = city_nav('shopping', slug, lang, {s: len([x for x in shops_all if x['city'] == CITY[s]['ko']]) for s in CITY},
                   len(shops_all))
    app_href = f'/shopping/en/?city={slug}' if lang == 'en' else f'/shopping/?city={slug}'
    note = t['price_note'].replace('2026-11-29', rate_date)

    return page_shell(
        tool='shopping', lang=lang, slug=slug, title=title, desc=desc, canonical=canonical,
        ko_url=ko_url, en_url=en_url, ld=ld, h1=h1, h1_sub=h1_sub,
        hero_pill=('정보 도우미 · 알선 아님' if lang == 'ko' else 'Information only · not a broker'),
        meta_note=t['checked'].replace('2026-11-29', rate_date),
        hero_h2=hero, hero_sub=c['kicker_ko' if lang == 'ko' else 'kicker_en'],
        stats=[(t['stat1'], f'{n}곳' if lang == 'ko' else str(n)),
               (t['stat2'], f'{ntf}곳' if lang == 'ko' else str(ntf)),
               (t['stat3'], f'{open24}곳' if lang == 'ko' else str(open24))],
        points=t['points'],
        body=f"""
  <h3 class="sec first">{esc(t['shop_sec'])} <small>{n}{'곳' if lang == 'ko' else ' shops'}</small></h3>
  {shop_html}

  <h3 class="sec">{esc(t['price_sec'])} <small>{esc(t['price_sub'])}</small></h3>
  <div class="tbl-wrap"><table class="cmp">
    <thead><tr><th scope="col">{esc(t['item_col'])}</th><th scope="col">{esc(t['jp_col'])}</th><th scope="col">{esc(t['kr_col'])}</th><th scope="col">{esc(t['cmp_col'])}</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
  <p class="tbl-note">{esc(note)} <a href="/shopping/{'' if lang == 'ko' else 'en/'}?tab=items">{esc('인기템 20종 전체 보기' if lang == 'ko' else 'All 20 items in the app')}</a></p>

  <h3 class="sec">{esc(city['ko'] if lang == 'ko' else city['en'])}{'에서 살 때 확인할 것' if lang == 'ko' else ': before you go'} <small>{esc(t['shop_sub'])}</small></h3>
  <div class="box"><ul>{tips_html}</ul></div>

  <h3 class="sec">{esc(t['rule_sec'])} <small>{esc(t['rule_sub'])}</small></h3>
  <div class="box"><ul>{rule_html}</ul></div>

  <h3 class="sec">{esc(t['prep_sec'])} <small>{esc(t['prep_sub'])}</small></h3>
  <div class="box"><ul>{prep_html}</ul></div>

  <h3 class="sec">{esc(t['hotel_sec'])} <small>{esc(t['hotel_sub'])}</small></h3>
  {hotel_html}
  <p class="tbl-note">{esc(t['hotel_note'])}</p>

  <h3 class="sec">{esc(t['faq_sec'])} <small>FAQ</small></h3>
  <div class="faq">{faq_html}</div>

  <div class="cta">
    <b>{esc(t['app_cta_b'].format(city=city[lang]))}</b>
    <p>{esc(t['app_cta_p'])}</p>
    <a href="{app_href}">{esc(t['app_cta_a'].format(city=city[lang]))} {SVG_ARROW}</a>
  </div>

  <nav class="citynav" aria-label="{esc(t['nav_title'])}">
    <h3 class="sec" style="margin-top:0">{esc(t['nav_title'])}</h3>
    <div class="row">{nav}</div>
  </nav>

  <p class="foot">{esc(t['foot'])}<br><a href="/about/">{esc(t['about'])}</a> · <a href="/terms/">{esc(t['terms'])}</a> · <a href="/privacy/">{esc(t['privacy'])}</a> · <a href="/guides/">{esc(t['guides'])}</a></p>""",
    )


def quote(s: str) -> str:
    from urllib.parse import quote as q
    return q(s)


def build_whisky_page(slug, lang, shops_all, prices, rate, rate_date):
    t = WH[lang]
    city = CITY[slug]
    c = WH_CITY[slug]
    shops = [s for s in shops_all if (s['cityEn'].lower() == slug)]
    n = len(shops)
    tf = sum(1 for s in shops if s.get('tf'))
    min_walk = min(s['w'] for s in shops)
    areas = []
    for s in shops:
        k = s['stEn'] if lang == 'en' else s['st']
        if k not in areas:
            areas.append(k)

    ko_url = f'{ORIGIN}/whisky/{slug}/'
    en_url = f'{ORIGIN}/whisky/en/{slug}/'
    canonical = en_url if lang == 'en' else ko_url

    # ---- representative bottles
    pick = ['yamazaki12', 'hakushu12', 'hibiki-harmony', 'hibiki-bc', 'ichiro-white', 'kakubin']
    byid = {p['id']: p for p in prices}
    rows = []
    for bid in pick:
        p = byid.get(bid)
        if not p:
            continue
        street = p['street']
        street_krw = street / rate['JPY'] * rate['KRW']
        ratio = p['kr'] / street_krw if street_krw else 0
        cls = 'hi' if ratio >= 1.5 else ('lo' if ratio < 1.0 else '')
        nm = p['nEn'] if lang == 'en' else p['n']
        sub = p['vol'] + ((' · ' + p['abv']) if p.get('abv') else '')
        rows.append(f'<tr><th scope="row">{esc(nm)}<em>{esc(sub)}</em></th>'
                    f'<td>{yen(street)}</td><td>{won(p["kr"])}</td>'
                    f'<td class="{cls}">{(f"{ratio:.1f}×" if lang == "en" else multi(ratio))}</td></tr>')

    # ---- city-specific price sightings from the data notes
    kw = ('Tokyo', 'Osaka') if lang == 'en' else ('도쿄', '오사카')
    city_kw = kw[0] if slug == 'tokyo' else (kw[1] if slug == 'osaka' else None)
    sight = []
    if city_kw:
        for p in prices:
            note = p.get('mEn') if lang == 'en' else p.get('m')
            if note and city_kw in note:
                sight.append(f'{p["nEn"] if lang == "en" else p["n"]}: {note}')
    if sight:
        sight_html = ('<p class="tbl-note"><b>%s</b> %s</p>' % (
            esc('이 도시 실측' if lang == 'ko' else 'Seen in this city'), ' / '.join(esc(x) for x in sight)))
    else:
        sight_html = ('<p class="tbl-note">%s</p>' % esc(
            '이 도시 매장 실측가는 공개 데이터에 없어 전국 참고가로 표시했습니다.'
            if lang == 'ko' else
            'No shop measurement for this city is in the published data, so the national reference prices are shown.'))

    title = (f'{city["ko"]} 리쿼샵 {n}곳 — 영업시간·도보·면세·위스키 시세' if lang == 'ko'
             else f'{city["en"]} whisky shops: {n} stores, hours, duty-free')
    desc = (f'{city["ko"]} 리쿼샵 {n}곳의 영업시간·역 도보·면세 여부와 야마자키·하쿠슈 등 6종의 일본 참고가·한국 시세, 2L·US$400 면세 요약.'
            if lang == 'ko' else
            f'{n} {city["en"]} whisky shops with hours, walk time and tax-free status, plus six bottles priced against Korea and the 2 L / US$400 duty-free rules.')
    h1 = f'{city["ko"]} 위스키 리쿼샵' if lang == 'ko' else f'{city["en"]} whisky shops'
    h1_sub = (f'{n}곳 · 영업시간·도보·면세' if lang == 'ko' else f'{n} shops · hours · walk · tax-free')
    hero = (f'{city["ko"]} 리쿼샵 {n}곳, 한 화면에' if lang == 'ko'
            else f'{n} whisky shops in {city["en"]}, on one screen')
    stat1_l = '매장' if lang == 'ko' else 'Shops'
    stat2_l = '면세 O' if lang == 'ko' else 'Tax-free'
    stat3_l = '최단 도보' if lang == 'ko' else 'Closest'
    stat3_v = f'{min_walk}분' if lang == 'ko' else f'{min_walk} min'
    stat2_v = f'{tf}곳' if lang == 'ko' else str(tf)

    shop_html = paid_shop_cards_whisky(shops, lang)
    faqs = list(c['faq_ko' if lang == 'ko' else 'faq_en'])

    # ---- Sunday-open derived question (data-driven, appended as the 4th)
    sun_open, sun_closed = [], []
    for s in shops:
        h = s['hEn'] if lang == 'en' else s['h']
        nm = s['en'] if lang == 'en' else s['ko']
        if ('closed Sun' in h) or ('일 휴무' in h):
            sun_closed.append(nm)
        elif ('Daily' in h) or ('매일' in h) or ('24 hours' in h) or ('24시간' in h) or ('Sun ' in h) or ('일 ' in h):
            sun_open.append(nm)
    sun_q = ('이 도시에서 일요일에도 여는 리쿼샵은?' if lang == 'ko'
             else 'Which shops here open on Sundays?')
    if lang == 'ko':
        if len(sun_open) == n:
            sun_a = f'게시된 영업시간 기준으로 이 도시 {n}곳 모두 일요일에도 엽니다.'
        elif sun_open:
            sun_a = '일요일에 여는 곳은 ' + ' · '.join(sun_open) + '입니다.'
        else:
            sun_a = '일요일 영업이 확인된 곳이 없습니다.'
        if sun_closed:
            sun_a += ' ' + ' · '.join(sun_closed) + '는 일요일 휴무입니다.'
        sun_a += ' 영업시간은 바뀔 수 있으니 방문 전에 매장에 확인하세요.'
    else:
        if len(sun_open) == n:
            sun_a = f'On the published hours, all {n} shops here open on Sundays too.'
        elif sun_open:
            sun_a = 'Open on Sundays: ' + ', '.join(sun_open) + '.'
        else:
            sun_a = 'No Sunday opening is confirmed here.'
        if sun_closed:
            sun_a += ' Closed on Sundays: ' + ', '.join(sun_closed) + '.'
        sun_a += ' Hours can change, so check with the shop before you go.'
    faqs.append((sun_q, sun_a))

    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': t['site'], 'item': ko_url},
                {'@type': 'ListItem', 'position': 3, 'name': city[lang], 'item': canonical},
            ]},
            {'@type': 'WebPage', '@id': canonical + '#page', 'url': canonical, 'name': title,
             'description': desc, 'inLanguage': lang, 'dateModified': TODAY,
             'isPartOf': {'@type': 'WebSite', 'name': t['site'], 'url': ORIGIN + '/whisky/'},
             'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'about': {'@type': 'Thing', 'name': 'Whisky and liquor shops in ' + city['en']}},
            {'@type': 'ItemList', 'name': (f'{city["ko"]} 위스키 리쿼샵' if lang == 'ko'
                                           else f'Whisky shops in {city["en"]}'),
             'numberOfItems': n,
             'itemListElement': [
                 {'@type': 'ListItem', 'position': i, 'name': s['en'] if lang == 'en' else s['ko'],
                  'url': 'https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                         + '&query_place_id=' + quote(s['pid'])}
                 for i, s in enumerate(shops, 1)]},
            {'@type': 'FAQPage', 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                for q, a in faqs]},
        ],
    }

    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p class="a">{esc(a)}</p></details>' for q, a in faqs)
    duty_html = ''.join(f'<li><b>{esc(k)}</b> — {esc(v)}</li>' for k, v in t['duty'])
    tips_html = ''.join(f'<li>{esc(x)}</li>' for x in c['tips_ko' if lang == 'ko' else 'tips_en'])
    nav = city_nav('whisky', slug, lang, {s: len([x for x in shops_all if x['cityEn'].lower() == s]) for s in CITY},
                   len(shops_all))
    app_href = f'/whisky/en/?city={slug}' if lang == 'en' else f'/whisky/?city={slug}'

    return page_shell(
        tool='whisky', lang=lang, slug=slug, title=title, desc=desc, canonical=canonical,
        ko_url=ko_url, en_url=en_url, ld=ld, h1=h1, h1_sub=h1_sub,
        hero_pill=('정보 도우미 · 알선 아님' if lang == 'ko' else 'Information only · not a broker'),
        meta_note=t['checked'], hero_h2=hero, hero_sub=c['kicker_ko' if lang == 'ko' else 'kicker_en'],
        stats=[(stat1_l, f'{n}곳' if lang == 'ko' else str(n)), (stat2_l, stat2_v), (stat3_l, stat3_v)],
        points=t['points'],
        body=f"""
  <h3 class="sec first">{esc(t['shop_sec'])} <small>{n}{'곳' if lang == 'ko' else ' shops'}</small></h3>
  {shop_html}

  <h3 class="sec">{esc(t['price_sec'])} <small>{esc(t['price_sub'])}</small></h3>
  <div class="tbl-wrap"><table class="cmp">
    <thead><tr><th scope="col">{esc(t['bottle_col'])}</th><th scope="col">{esc(t['jp_col'])}</th><th scope="col">{esc(t['kr_col'])}</th><th scope="col">{esc(t['cmp_col'])}</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
  <p class="tbl-note">{esc(t['price_note'])}</p>
  {sight_html}

  <h3 class="sec">{esc(t['duty_sec'])} <small>{esc(t['duty_sub'])}</small></h3>
  <div class="box"><ul>{duty_html}</ul></div>

  <h3 class="sec">{esc(city['ko'] if lang == 'ko' else city['en'])}{esc(t['tips_sec'])} <small>{esc(t['tips_sub'])}</small></h3>
  <div class="box"><ul>{tips_html}</ul></div>

  <h3 class="sec">{esc(t['faq_sec'])} <small>FAQ</small></h3>
  <div class="faq">{faq_html}</div>

  <div class="cta">
    <b>{esc(t['app_cta_b'].format(city=city[lang]))}</b>
    <p>{esc(t['app_cta_p'])}</p>
    <a href="{app_href}">{esc(t['app_cta_a'].format(city=city[lang]))} {SVG_ARROW}</a>
  </div>

  <nav class="citynav" aria-label="{esc(t['nav_title'])}">
    <h3 class="sec" style="margin-top:0">{esc(t['nav_title'])}</h3>
    <div class="row">{nav}</div>
  </nav>

  <p class="foot">{esc(t['foot'])}<br><a href="/about/">{esc(t['about'])}</a> · <a href="/terms/">{esc(t['terms'])}</a> · <a href="/privacy/">{esc(t['privacy'])}</a> · <a href="/guides/">{esc(t['guides'])}</a></p>""",
    )


def build_pokemon_page(slug, lang, shops_all, cards, rate_date):
    t = PK[lang]
    city = CITY[slug]
    c = PK_CITY[slug]
    shops = [s for s in shops_all if s['city'] == slug]
    n = len(shops)
    oripa = sum(1 for s in shops if 'oripa' in s['tags'])
    min_walk = min(s['walk'] for s in shops)
    tw = cards['meta']['fx']['rates']
    krw_per_usd = tw['KRW']
    snap = cards['meta']['snapshot']

    ko_url = f'{ORIGIN}/pokemon-cards/{slug}/'
    en_url = f'{ORIGIN}/pokemon-cards/en/{slug}/'
    canonical = en_url if lang == 'en' else ko_url

    sets = cards['sets']
    graded = [c for c in cards['cards'] if (c.get('pc') or {}).get('raw')]
    top = sorted(graded, key=lambda x: -(x['pc'].get('raw') or 0))[:6]
    rows = []
    for card in top:
        pc = card.get('pc') or {}
        raw = pc.get('raw')
        psa10 = pc.get('psa10')
        nm = card['n']
        setn = (sets.get(card['set']) or {}).get('name', card['set'])
        sub = '#' + str(card.get('num', ''))
        raw_cell = (f'{usd(raw)}<em>{won_short(raw * krw_per_usd, lang)}</em>' if raw else '—')
        psa_cell = (f'{usd(psa10)}<em>{won_short(psa10 * krw_per_usd, lang)}</em>' if psa10 else '—')
        rows.append(f'<tr><th scope="row">{esc(nm)}<em>{esc(setn)} {esc(sub)}</em></th>'
                    f'<td>{raw_cell}</td><td>{psa_cell}</td></tr>')

    title = (f'{city["ko"]} 포켓몬 카드숍 {n}곳 — 위치·영업시간·오리파·PSA' if lang == 'ko'
             else f'{city["en"]} Pokémon card shops: {n} stores, hours, oripa')
    desc = (f'{city["ko"]} 포켓몬 카드숍 {n}곳의 위치·영업시간·도보 시간과 오리파·PSA 감정품 구분, 대표 카드 미등급·PSA 10 시세, 앱 딥링크.'
            if lang == 'ko' else
            f'{n} Pokémon card shops in {city["en"]} with locations, hours and walking times, oripa and PSA grading notes, and top card prices ungraded vs PSA 10.')
    h1 = f'{city["ko"]} 포켓몬 카드숍' if lang == 'ko' else f'{city["en"]} Pokémon card shops'
    h1_sub = (f'{n}곳 · 위치·영업시간·취급' if lang == 'ko' else f'{n} shops · location · hours · stock')
    hero = (f'{city["ko"]} 카드숍 {n}곳, 위치와 시세' if lang == 'ko'
            else f'{n} card shops in {city["en"]}, with prices')
    stat1_l = '매장' if lang == 'ko' else 'Shops'
    stat2_l = t['stat3']
    stat3_l = '최단 도보' if lang == 'ko' else 'Closest'

    shop_html = paid_shop_cards_pokemon(shops, lang)
    faqs = list(c['faq_ko' if lang == 'ko' else 'faq_en'])

    # Sunday-open, derived from the hours data
    sun_open, sun_closed = [], []
    for s in shops:
        nm = s['ja'] if lang == 'en' else s['ko']
        keys = [h[0] for h in s['hours']]
        if s.get('closed') in ('sun',) or 'sun' not in keys and 'all' not in keys and 'weekend' not in keys:
            sun_closed.append(nm)
        else:
            sun_open.append(nm)
    sun_q = ('이 도시에서 일요일에도 여는 카드숍은?' if lang == 'ko' else 'Which card shops here open on Sundays?')
    if lang == 'ko':
        if len(sun_open) == n:
            sun_a = f'게시된 영업시간 기준으로 이 도시 {n}곳 모두 일요일에도 엽니다.'
        elif sun_open:
            sun_a = '일요일에도 여는 곳은 ' + ' · '.join(sun_open) + '입니다.'
        else:
            sun_a = '일요일 영업이 확인된 곳이 없습니다.'
        if sun_closed:
            sun_a += ' ' + ' · '.join(sun_closed) + '는 게시된 영업시간에 일요일이 없습니다.'
        sun_a += ' 영업시간은 바뀔 수 있으니 방문 전에 매장에 확인하세요.'
    else:
        if len(sun_open) == n:
            sun_a = f'On the published hours, all {n} shops here open on Sundays too.'
        elif sun_open:
            sun_a = 'Open on Sundays: ' + ', '.join(sun_open) + '.'
        else:
            sun_a = 'No Sunday opening is published here.'
        if sun_closed:
            sun_a += ' Sunday is not listed for ' + ', '.join(sun_closed) + '.'
        sun_a += ' Hours can change, so check with the shop before you go.'
    faqs.append((sun_q, sun_a))

    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'jpsave.com', 'item': ORIGIN + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': t['site'], 'item': ko_url},
                {'@type': 'ListItem', 'position': 3, 'name': city[lang], 'item': canonical},
            ]},
            {'@type': 'WebPage', '@id': canonical + '#page', 'url': canonical, 'name': title,
             'description': desc, 'inLanguage': lang, 'dateModified': TODAY,
             'isPartOf': {'@type': 'WebSite', 'name': t['site'], 'url': ORIGIN + '/pokemon-cards/'},
             'publisher': {'@type': 'Organization', 'name': 'jpsave.com', 'url': ORIGIN + '/'},
             'about': {'@type': 'Thing', 'name': 'Pokémon card shops in ' + city['en']}},
            {'@type': 'ItemList', 'name': (f'{city["ko"]} 포켓몬 카드숍' if lang == 'ko'
                                           else f'Pokémon card shops in {city["en"]}'),
             'numberOfItems': n,
             'itemListElement': [
                 {'@type': 'ListItem', 'position': i, 'name': s['ja'] if lang == 'en' else s['ko'],
                  'url': 'https://www.google.com/maps/search/?api=1&query=' + quote(s['ja'])
                         + '&query_place_id=' + quote(s['pid'])}
                 for i, s in enumerate(shops, 1)]},
            {'@type': 'FAQPage', 'inLanguage': lang, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                for q, a in faqs]},
        ],
    }

    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p class="a">{esc(a)}</p></details>' for q, a in faqs)
    tips_html = ''.join(f'<li>{esc(x)}</li>' for x in c['tips_ko' if lang == 'ko' else 'tips_en'])
    nav = city_nav('pokemon-cards', slug, lang, {s: len([x for x in shops_all if x['city'] == s]) for s in CITY},
                   len(shops_all))
    app_href = f'/pokemon-cards/en/?city={slug}' if lang == 'en' else f'/pokemon-cards/?city={slug}'
    note = t['price_note'].replace('2026-12-05', snap)

    return page_shell(
        tool='pokemon-cards', lang=lang, slug=slug, title=title, desc=desc, canonical=canonical,
        ko_url=ko_url, en_url=en_url, ld=ld, h1=h1, h1_sub=h1_sub,
        hero_pill=('정보 도우미 · 알선 아님' if lang == 'ko' else 'Information only · not a broker'),
        meta_note=t['checked'].replace('2026-12-05', snap),
        hero_h2=hero, hero_sub=c['kicker_ko' if lang == 'ko' else 'kicker_en'],
        stats=[(stat1_l, f'{n}곳' if lang == 'ko' else str(n)),
               (stat2_l, f'{oripa}곳' if lang == 'ko' else str(oripa)),
               (stat3_l, f'{min_walk}분' if lang == 'ko' else f'{min_walk} min')],
        points=t['points'],
        body=f"""
  <h3 class="sec first">{esc(t['shop_sec'])} <small>{n}{'곳' if lang == 'ko' else ' shops'}</small></h3>
  {shop_html}

  <h3 class="sec">{esc(t['price_sec'])} <small>{esc(t['price_sub'].replace('2026-12-05', snap))}</small></h3>
  <div class="tbl-wrap"><table class="cmp">
    <thead><tr><th scope="col">{esc(t['card_col'])}</th><th scope="col">{esc(t['raw_col'])}</th><th scope="col">{esc(t['psa_col'])}</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
  <p class="tbl-note">{esc(note)} <a href="/pokemon-cards/{'' if lang == 'ko' else 'en/'}?tab=rank">{esc('팩별 랭킹 전체 보기' if lang == 'ko' else 'Full set-by-set ranking')}</a></p>

  <h3 class="sec">{esc(city['ko'] if lang == 'ko' else city['en'])}{esc(t['tips_sec'])} <small>{esc(t['tips_sub'])}</small></h3>
  <div class="box"><ul>{tips_html}</ul></div>

  <h3 class="sec">{esc(t['faq_sec'])} <small>FAQ</small></h3>
  <div class="faq">{faq_html}</div>

  <div class="cta">
    <b>{esc(t['app_cta_b'].format(city=city[lang]))}</b>
    <p>{esc(t['app_cta_p'].replace('3,750여', format(cards['meta'].get('cardCount', 0), ',') + '여').replace('3,750+', format(cards['meta'].get('cardCount', 0), ',') + '+'))}</p>
    <a href="{app_href}">{esc(t['app_cta_a'].format(city=city[lang]))} {SVG_ARROW}</a>
  </div>

  <nav class="citynav" aria-label="{esc(t['nav_title'])}">
    <h3 class="sec" style="margin-top:0">{esc(t['nav_title'])}</h3>
    <div class="row">{nav}</div>
  </nav>

  <p class="foot">{esc(t['foot'].replace('2026-12-05', snap))}<br><a href="/about/">{esc(t['about'])}</a> · <a href="/terms/">{esc(t['terms'])}</a> · <a href="/privacy/">{esc(t['privacy'])}</a> · <a href="/guides/">{esc(t['guides'])}</a></p>""",
    )


def city_nav(tool, slug, lang, counts, total):
    t = WH[lang] if tool == 'whisky' else (SH[lang] if tool == 'shopping' else PK[lang])
    out = []
    for s, city in CITY.items():
        href = f'/{tool}/en/{s}/' if lang == 'en' else f'/{tool}/{s}/'
        cls = ' class="is-on"' if s == slug else ''
        cnt = f'{counts[s]}곳' if lang == 'ko' else f'{counts[s]}'
        out.append(f'<a{cls} href="{href}">{esc(city[lang])}<em>{cnt}</em></a>')
    all_href = f'/{tool}/en/' if lang == 'en' else f'/{tool}/'
    out.append(f'<a href="{all_href}">{esc(t["all"].format(n=total))}</a>')
    return ''.join(out)


def page_shell(*, tool, lang, slug, title, desc, canonical, ko_url, en_url, ld, h1, h1_sub,
               hero_pill, hero_h2, hero_sub, stats, points, body, meta_note):
    theme = CSS % THEME[tool]
    t = WH[lang] if tool == 'whisky' else (SH[lang] if tool == 'shopping' else PK[lang])
    router = '' if lang == 'en' else lang_router(tool, slug)
    og_img = f'{ORIGIN}/img/og/{tool}-{"en" if lang == "en" else "ko"}.png'
    icon = '/pokemon-cards/icon.svg' if tool == 'pokemon-cards' else '/jpsave-logo.png'
    logo = ('/pokemon-cards/icon.svg' if tool == 'pokemon-cards'
            else ('/img/icon-shopping-3d.webp' if tool == 'shopping' else '/img/icon-whisky-3d.webp'))
    switch_ko = 'lang-btn' if lang == 'en' else 'lang-btn is-active'
    switch_en = 'lang-btn is-active' if lang == 'en' else 'lang-btn'
    lang_attr = 'lang="en" data-page-lang="en"' if lang == 'en' else 'lang="ko" data-page-lang="ko"'
    ld_json = json.dumps(ld, ensure_ascii=False)
    stats_html = ''.join(f'<div class="stat"><span>{esc(k)}</span><strong>{esc(v)}</strong></div>'
                         for k, v in stats)
    home = 'jpsave.com'
    body = body.replace('  <p class="foot">', cross_tool(slug, lang, tool) + '  <p class="foot">', 1)
    return f"""<!DOCTYPE html>
<html {lang_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap">
{router}
<meta name="theme-color" content="#ffffff">
<meta name="color-scheme" content="light">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ko" href="{ko_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{ko_url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(t['site'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'ko_KR'}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{og_img}">
<link rel="icon" href="{icon}">
<link rel="apple-touch-icon" href="{icon}">
<link rel="preload" as="font" type="font/woff2" href="/fonts/pretendard-qs.woff2" crossorigin>
<script type="application/ld+json">{ld_json}</script>
<style>{theme}</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2489401647123304" crossorigin="anonymous"></script>
</head>
<body>
<div class="shell">
{qs_bar(lang, tool, ko_url, en_url)}
<header class="head">
  <div class="brand">
    <img class="logo" src="{logo}" alt="" width="42" height="42" loading="eager" decoding="async">
    <div class="brand-text">
      <h1>{esc(h1)}</h1>
      <p>{esc(h1_sub)}</p>
    </div>
  </div>
  <div class="meta-row">
    <a class="pill brand" href="{f'/whisky/en/' if lang == 'en' and tool == 'whisky' else ('/pokemon-cards/en/' if lang == 'en' else f'/{tool}/')}">{esc(t['site'])}</a>
    <span class="verified">{esc(meta_note)}</span>
  </div>
</header>
<nav class="crumb" aria-label="Breadcrumb">
  <a href="/">{home}</a><i>›</i>
  <a href="{('/' + tool + '/en/') if lang == 'en' else ('/' + tool + '/')}">{esc(t['crumb'])}</a><i>›</i>
  <span>{esc(CITY[slug][lang])}</span>
</nav>
<main>
  <section class="hero">
    <span class="hero-pill">{esc(hero_pill)}</span>
    <h2>{esc(hero_h2)}</h2>
    <p class="hero-sub">{esc(hero_sub)}</p>
    <div class="hero-stats">{stats_html}</div>
  </section>
  <p class="points">{esc(points)}</p>
{body}
</main>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------------- main
def main():
    w_shops, w_prices, w_rate, w_rate_date = load_whisky()
    p_shops, p_cards = load_pokemon()
    s_shops, s_items, s_hotels, s_rules, s_preps, s_rate, s_rate_date = load_shopping()
    written = []
    for slug in CITY:
        for lang in ('ko', 'en'):
            if lang == 'ko':
                path = REPO / 'whisky' / slug / 'index.html'
            else:
                path = REPO / 'whisky' / 'en' / slug / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(build_whisky_page(slug, lang, w_shops, w_prices, w_rate, w_rate_date), 'utf-8')
            written.append(path)
    for slug in CITY:
        for lang in ('ko', 'en'):
            if lang == 'ko':
                path = REPO / 'pokemon-cards' / slug / 'index.html'
            else:
                path = REPO / 'pokemon-cards' / 'en' / slug / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(build_pokemon_page(slug, lang, p_shops, p_cards, w_rate_date), 'utf-8')
            written.append(path)
    for slug in CITY:
        for lang in ('ko', 'en'):
            if lang == 'ko':
                path = REPO / 'shopping' / slug / 'index.html'
            else:
                path = REPO / 'shopping' / 'en' / slug / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(build_shopping_page(slug, lang, s_shops, s_items, s_hotels, s_rules,
                                                s_preps, s_rate, s_rate_date), 'utf-8')
            written.append(path)
    print(f'wrote {len(written)} pages')
    for p in written:
        print(f'  {p.relative_to(REPO)}  {p.stat().st_size/1024:.1f} KB')


if __name__ == '__main__':
    main()
