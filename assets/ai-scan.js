/* jpsave AI 사진 스캔 — 공용 위젯 (홈·위스키·쇼핑·명품 KO/EN)
 * · 버튼: 단색 라인 SVG 뷰파인더 [◉] (이모지 금지)
 * · 사진 촬영(capture=environment) / 앨범 선택(accept=image/*) → 1024px JPEG 0.75 리사이즈 → Worker /api/scan
 * · 응답 렌더(매칭 카드·감지 ¥가격·판정 배너·비교 영수증 / 미등록 안내) + 오류 안내
 * · 의존성 없음. API 키 등 비밀값 없음(키는 Worker Secret 전용).
 */
(function () {
  'use strict';

  var API_ENDPOINT = 'https://jpsave-api.jpsave.workers.dev/api/scan';
  var FX_FALLBACK = 8.1706;

  /* ───────────── 아이콘 — 단색 라인 SVG만 (이모지 금지) ───────────── */
  var ICON = {
    viewfinder: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.2V5.7A1.7 1.7 0 0 1 5.7 4h2.5"/><path d="M15.8 4h2.5A1.7 1.7 0 0 1 20 5.7v2.5"/><path d="M20 15.8v2.5a1.7 1.7 0 0 1-1.7 1.7h-2.5"/><path d="M8.2 20H5.7A1.7 1.7 0 0 1 4 18.3v-2.5"/><circle cx="12" cy="12" r="3.3"/><circle cx="12" cy="12" r="0.9" fill="currentColor" stroke="none"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    photo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="5" width="17" height="14" rx="2.4"/><circle cx="8.6" cy="10" r="1.4"/><path d="M4.5 17l4.6-4.2 3.3 2.9 2.6-2.3 4.4 3.9"/></svg>',
    chev: '<svg class="ais-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5.5l6.5 6.5L9 18.5"/></svg>',
    tag: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4.8V11l8.8 8.8a1.7 1.7 0 0 0 2.4 0l3.6-3.6a1.7 1.7 0 0 0 0-2.4L10 5H4.8A.8.8 0 0 0 4 4.8z"/><circle cx="8" cy="8" r="1.1" fill="currentColor" stroke="none"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12.5l5 5 10-11"/></svg>',
    arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    searchX: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.2"/><path d="M15.3 15.3L20 20M8.4 8.4l4.2 4.2M12.6 8.4l-4.2 4.2"/></svg>'
  };

  /* ───────────── 문구 (KO / EN) ───────────── */
  var STR = {
    ko: {
      btnLabel: '사진으로 상품과 가격표 스캔', btnTitle: '사진으로 스캔',
      kickerScan: 'SCAN', sourceTitle: '사진으로 스캔', close: '닫기',
      lead: '상품 라벨과 <b>¥ 가격표</b>가 함께 보이게 찍으면, AI가 상품을 찾아 한국 최저가와 바로 비교해 드려요.',
      optCam: '카메라로 촬영', optCamSub: '매장에서 바로 찍기',
      optAlbum: '앨범에서 선택', optAlbumSub: '이미 찍어 둔 사진 고르기',
      kickerScanning: 'SCANNING', loadingTitle: '사진 분석 중', loadingMain: '상품과 ¥ 가격표를 읽고 있어요',
      loadingSub: '보통 2~4초 걸려요 · 잠시만 기다려 주세요', loadingPrep: '사진을 줄여서 보내고 있어요',
      errorTitle: '스캔하지 못했어요', errHint: '상품 라벨과 ¥ 가격표가 함께 선명하게 보이는 사진을 찍어 주세요.', retry: '다시 스캔',
      kickerResult: 'SCAN RESULT', resultTitle: '스캔 결과',
      priceLabel: '가격표에서 읽은 매장가',
      priceSub: '사진 속 ¥ 가격표를 AI가 판독했어요 · 환율 ¥1 = ₩{fx}',
      priceSubSimple: '환율 ¥1 = ₩{fx} 기준',
      rowStore: '매장가 (가격표)', rowDbJp: '우리 DB 일본 참고가', rowKr: '한국 최저가', rowDbSave: 'DB 참고 SAVE',
      basisTaxFree: '면세 기준', basisStreet: '실판매 기준', basisRef: '참고가',
      saved: '{won} 절약', jpPricier: '일본이 비쌈',
      matchChip: '우리 DB 매칭 {n}%', aiChip: 'AI 인식', aiChipPct: 'AI 인식 {n}%',
      unmatchedTitle: '우리 DB 미등록 상품 — 참고 검색',
      unmatchedSub: 'jpsave에 아직 없는 상품이에요. 아래 검색어로 다시 찾아보거나 {cat} 페이지에서 비슷한 상품을 비교해 보세요.',
      copy: '복사', copied: '검색어를 복사했어요', copyFail: '복사하지 못했어요',
      viewCat: '{cat} 가격표에서 보기', viewCatPage: '{cat} 페이지에서 보기', rescan: '다시 스캔',
      notice: '참고가 기준 · 실제 결제 금액은 매장 가격·환율에 따라 달라질 수 있어요.',
      verdictBuy: '지금 사면 이득', verdictKorea: '한국이 더 쌈', verdictSim: '비슷함',
      unitSave: 'SAVE', unitMore: '더 비쌈', unitGap: '차이',
      subBuy: '한국 최저가 <b>{kr}</b>보다 <b>{diff}</b> 이득',
      subKorea: '한국 최저가 <b>{kr}</b>이 <b>{diff}</b> 더 저렴해요',
      subSim: '한국 최저가 <b>{kr}</b>와 <b>{diff}</b> 차이 · 비슷한 가격이에요',
      vsPos: '매장가가 DB 일본 참고가({ref})보다 {p}% 비싸요.',
      vsNeg: '매장가가 DB 일본 참고가({ref})보다 {p}% 싸요 — 좋은 가격이에요.',
      vsSame: '매장가가 DB 일본 참고가({ref})와 거의 같아요.',
      noShelf: '가격표(¥)가 사진에 없어서 매장가 계산은 못 했어요.',
      catWhisky: '위스키', catShopping: '쇼핑', catLuxury: '명품·시계', catPokemon: '포켓몬 카드', catOther: '기타',
      errRateMin: '사진 스캔이 너무 잦아요. 잠시 후 다시 시도해 주세요.',
      errRateDay: '오늘 스캔 한도를 다 썼어요. 내일 다시 이용해 주세요.',
      errBusy: '지금 스캔 요청이 많아요. 잠시 후 다시 시도해 주세요.',
      errNotId: '이 사진에서는 상품을 읽기 어려워요. 상품과 가격표가 함께 선명하게 보이게 다시 찍어 주세요.',
      errImage: '사진을 읽지 못했어요. 다른 사진으로 다시 시도해 주세요.',
      errUnavailable: '지금은 AI 스캔을 잠시 쓸 수 없어요. 잠시 후 다시 시도해 주세요.',
      errNetwork: '스캔 서버에 연결하지 못했어요. 네트워크를 확인하고 다시 시도해 주세요.',
      errNotImage: '이미지 파일만 스캔할 수 있어요.',
      errTooBigFile: '사진이 너무 커요. 20MB 이하 사진을 골라 주세요.',
      errProcess: '사진을 처리하지 못했어요. 다른 사진으로 다시 시도해 주세요.'
    },
    en: {
      btnLabel: 'Scan a product and price tag with a photo', btnTitle: 'Scan with a photo',
      kickerScan: 'SCAN', sourceTitle: 'Scan with a photo', close: 'Close',
      lead: 'Snap the product label together with the <b>¥ price tag</b> — AI finds the item and compares it with the lowest price in Korea.',
      optCam: 'Take a photo', optCamSub: 'Shoot right in the store',
      optAlbum: 'Choose from album', optAlbumSub: 'Pick a photo you already took',
      kickerScanning: 'SCANNING', loadingTitle: 'Analyzing photo', loadingMain: 'Reading the product and ¥ price tag',
      loadingSub: 'Usually takes 2–4 seconds', loadingPrep: 'Resizing and sending the photo',
      errorTitle: 'Could not scan', errHint: 'Take a photo where the product label and the ¥ price tag are both clear.', retry: 'Scan again',
      kickerResult: 'SCAN RESULT', resultTitle: 'Scan result',
      priceLabel: 'Shelf price read from the tag',
      priceSub: 'AI read the ¥ price tag in the photo · rate ¥1 = ₩{fx}',
      priceSubSimple: 'Rate ¥1 = ₩{fx}',
      rowStore: 'Store price (tag)', rowDbJp: 'Our DB Japan reference', rowKr: 'Lowest price in Korea', rowDbSave: 'DB reference SAVE',
      basisTaxFree: 'tax-free basis', basisStreet: 'street price basis', basisRef: 'reference',
      saved: '{won} saved', jpPricier: 'pricier in Japan',
      matchChip: 'DB match {n}%', aiChip: 'AI recognized', aiChipPct: 'AI recognized {n}%',
      unmatchedTitle: 'Not in our DB — search manually',
      unmatchedSub: 'This item is not on jpsave yet. Search with the query below or browse {cat} for similar items.',
      copy: 'Copy', copied: 'Search query copied', copyFail: 'Could not copy',
      viewCat: 'View on {cat} price list', viewCatPage: 'Open {cat} page', rescan: 'Scan again',
      notice: 'Based on reference prices · Final amount may vary by store price and exchange rate.',
      verdictBuy: 'Buy now — great price', verdictKorea: 'Cheaper in Korea', verdictSim: 'About the same',
      unitSave: 'SAVE', unitMore: 'more', unitGap: 'gap',
      subBuy: 'Save <b>{diff}</b> vs Korea lowest <b>{kr}</b>',
      subKorea: 'Korea lowest <b>{kr}</b> is <b>{diff}</b> cheaper',
      subSim: '<b>{diff}</b> gap vs Korea lowest <b>{kr}</b> · about the same',
      vsPos: 'Store price is {p}% above our DB Japan reference ({ref}).',
      vsNeg: 'Store price is {p}% below our DB Japan reference ({ref}) — good price.',
      vsSame: 'Store price is about the same as our DB Japan reference ({ref}).',
      noShelf: 'No ¥ price tag was found in the photo, so the store price was not calculated.',
      catWhisky: 'Whisky', catShopping: 'Shopping', catLuxury: 'Luxury & Watches', catPokemon: 'Pokémon Cards', catOther: 'Other',
      errRateMin: 'You are scanning too fast. Please try again in a moment.',
      errRateDay: 'You have reached today\'s scan limit. Please try again tomorrow.',
      errBusy: 'Scan requests are busy right now. Please try again in a moment.',
      errNotId: 'Could not read the product from this photo. Please retake it with the label and the ¥ price tag clearly visible.',
      errImage: 'Could not read this photo. Please try another one.',
      errUnavailable: 'AI scan is temporarily unavailable. Please try again later.',
      errNetwork: 'Could not connect to the scan server. Check your network and try again.',
      errNotImage: 'Only image files can be scanned.',
      errTooBigFile: 'This photo is too large. Please choose one under 20MB.',
      errProcess: 'Could not process this photo. Please try another one.'
    }
  };

  function getLang() {
    return /^en/i.test(document.documentElement.lang || '') ? 'en' : 'ko';
  }
  function t() { return STR[getLang()]; }
  function fmt(s, map) {
    return String(s).replace(/\{(\w+)\}/g, function (m, k) { return map && map[k] != null ? map[k] : m; });
  }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function num(n) {
    if (n == null || isNaN(n)) return '—';
    return Math.round(Number(n)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }
  function won(n) { return '₩' + num(n); }
  function yen(n) { return '¥' + num(n); }
  function pct(n) { return (Math.round(Number(n) * 10) / 10).toString(); }
  function fxText(n) { return (Math.round(Number(n) * 10000) / 10000).toString(); }

  function catLabel(cat) {
    var s = t();
    switch (cat) {
      case 'whisky': return s.catWhisky;
      case 'shopping': return s.catShopping;
      case 'luxury': return s.catLuxury;
      case 'pokemon': return s.catPokemon;
      default: return s.catOther;
    }
  }
  function categoryUrl(cat, lang) {
    if (!cat || cat === 'other') return null;
    var base = 'https://jpsave.com/' + cat + '/';
    if (lang === 'en') base += 'en/';
    return base;
  }
  function itemPageUrl(item, lang) {
    var base = categoryUrl(item.category, lang);
    if (!base) return item.url || 'https://jpsave.com/';
    return base + '?item=' + encodeURIComponent(item.id);
  }

  /* ───────────── 상태 ───────────── */
  var root = null, bodyEl = null, sheetEl = null, lastTrigger = null;
  var scanSeq = 0;
  var isOpen = false;
  var prevBodyOverflow = '';

  function openSheet(html) {
    bodyEl.innerHTML = html;
    if (!isOpen) {
      isOpen = true;
      root.classList.add('is-open');
      root.setAttribute('aria-hidden', 'false');
      prevBodyOverflow = document.body.style.overflow;
      document.body.style.overflow = 'hidden';
    }
    if (sheetEl) sheetEl.scrollTop = 0;
    var focusEl = bodyEl.querySelector('.ais-close');
    if (focusEl && focusEl.focus) { try { focusEl.focus({ preventScroll: true }); } catch (e) { try { focusEl.focus(); } catch (e2) {} } }
  }
  function closeSheet() {
    if (!isOpen) return;
    scanSeq++;
    isOpen = false;
    root.classList.remove('is-open');
    root.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = prevBodyOverflow || '';
    if (lastTrigger && lastTrigger.focus) { try { lastTrigger.focus({ preventScroll: true }); } catch (e) {} }
  }

  /* ───────────── 시트: 스캔 방법 선택 ───────────── */
  function showSourceSheet() {
    var s = t();
    openSheet(
      '<div class="ais-sheet-head"><div><span class="ais-kicker">' + s.kickerScan + '</span><h2 id="aisSheetTitle">' + esc(s.sourceTitle) + '</h2></div>' +
      '<button type="button" class="ais-close" data-ais-close aria-label="' + esc(s.close) + '">' + ICON.close + '</button></div>' +
      '<p class="ais-lead">' + s.lead + '</p>' +
      '<div class="ais-opt-list">' +
        '<button type="button" class="ais-opt" id="aisOptCamera"><span class="ais-opt-ico">' + ICON.viewfinder + '</span>' +
          '<span class="ais-opt-txt"><b>' + esc(s.optCam) + '</b><small>' + esc(s.optCamSub) + '</small></span>' + ICON.chev + '</button>' +
        '<button type="button" class="ais-opt" id="aisOptAlbum"><span class="ais-opt-ico">' + ICON.photo + '</span>' +
          '<span class="ais-opt-txt"><b>' + esc(s.optAlbum) + '</b><small>' + esc(s.optAlbumSub) + '</small></span>' + ICON.chev + '</button>' +
      '</div>'
    );
  }

  /* ───────────── 시트: 로딩 / 오류 ───────────── */
  function showLoading(extraText) {
    var s = t();
    openSheet(
      '<div class="ais-sheet-head"><div><span class="ais-kicker">' + s.kickerScanning + '</span><h2 id="aisSheetTitle">' + esc(s.loadingTitle) + '</h2></div>' +
      '<button type="button" class="ais-close" data-ais-close aria-label="' + esc(s.close) + '">' + ICON.close + '</button></div>' +
      '<div class="ais-loading"><div class="ais-scan-frame">' + ICON.viewfinder + '<span class="ais-scan-line"></span></div>' +
      '<b>' + esc(s.loadingMain) + '</b><small>' + esc(extraText || s.loadingSub) + '</small></div>'
    );
  }
  function showError(message) {
    var s = t();
    openSheet(
      '<div class="ais-sheet-head"><div><span class="ais-kicker">' + s.kickerScan + '</span><h2 id="aisSheetTitle">' + esc(s.errorTitle) + '</h2></div>' +
      '<button type="button" class="ais-close" data-ais-close aria-label="' + esc(s.close) + '">' + ICON.close + '</button></div>' +
      '<div class="ais-unmatched-box"><div class="ais-u-ico">' + ICON.searchX + '</div><b>' + esc(message || s.errorTitle) + '</b>' +
      '<small>' + esc(s.errHint) + '</small></div>' +
      '<div class="ais-actions"><button type="button" class="ais-btn ais-primary" data-ais-rescan>' + esc(s.retry) + '</button></div>'
    );
  }

  /* ───────────── 결과 렌더 ───────────── */
  function verdictBlock(v, item) {
    if (!v) return '';
    var s = t();
    var tone = v.tone === 'loss' ? 'ais-tone-loss' : v.tone === 'mid' ? 'ais-tone-mid' : '';
    var p = Math.abs(Number(v.savePct) || 0);
    var label, unit, sub;
    if (v.code === 'buy') {
      label = s.verdictBuy; unit = s.unitSave;
      sub = fmt(s.subBuy, { kr: won(v.krPrice), diff: won(Math.abs(v.diffKrw)) });
    } else if (v.code === 'korea') {
      label = s.verdictKorea; unit = s.unitMore;
      sub = fmt(s.subKorea, { kr: won(v.krPrice), diff: won(Math.abs(v.diffKrw)) });
    } else {
      label = s.verdictSim; unit = s.unitGap;
      sub = fmt(s.subSim, { kr: won(v.krPrice), diff: won(Math.abs(v.diffKrw)) });
    }
    if (v.code !== 'buy' && v.code !== 'korea' && v.label && getLang() === 'ko') label = v.label;
    return (
      '<div class="ais-verdict ' + tone + '">' +
        '<div class="ais-v-top"><span class="ais-v-badge">' + esc(label) + '</span><span class="ais-v-code">' + esc((item.nameEn || item.id || '').toUpperCase()) + '</span></div>' +
        '<div class="ais-v-main"><strong>' + esc(pct(p) + '%') + '</strong><span>' + esc(unit) + '</span></div>' +
        '<div class="ais-v-sub">' + sub + '</div>' +
      '</div>'
    );
  }

  function vsNote(vs) {
    if (!vs) return '';
    var s = t();
    var p = Number(vs.pct) || 0;
    var ref = yen(vs.jpPrice);
    if (p > 0.05) return fmt(s.vsPos, { ref: ref, p: pct(p) });
    if (p < -0.05) return fmt(s.vsNeg, { ref: ref, p: pct(Math.abs(p)) });
    return fmt(s.vsSame, { ref: ref });
  }

  function attachThumbFallback(monoText) {
    var img = bodyEl.querySelector('#aisThumbImg');
    if (!img) return;
    img.addEventListener('error', function () {
      if (!img.parentNode) return;
      var span = document.createElement('span');
      span.className = 'ais-mono';
      span.textContent = monoText;
      img.parentNode.replaceChild(span, img);
    });
  }

  function renderResult(data) {
    var s = t();
    var lang = getLang();
    var ai = data.ai || {};
    var match = data.match || {};
    var shelf = data.shelfPrice || null;
    var fx = data.fx || { jpyKrw: FX_FALLBACK };
    var fxStr = fxText(fx.jpyKrw || FX_FALLBACK);

    if (match.matched && match.item) {
      var item = match.item;
      var name = (lang === 'en' && item.nameEn) ? item.nameEn : (item.nameKo || item.nameEn || '');
      var catText = catLabel(item.category);
      var imgSrc = item.id && item.category && item.category !== 'other' && item.category !== 'pokemon'
        ? '/' + item.category + '/img/' + encodeURIComponent(item.id) + '.webp' : '';
      var mono = (catText || 'JP').slice(0, 2);
      var thumb = imgSrc
        ? '<img id="aisThumbImg" src="' + esc(imgSrc) + '" alt="' + esc(name) + '">'
        : '<span class="ais-mono">' + esc(mono) + '</span>';
      var brandLine = [item.brand || ai.brand || '', catText].filter(Boolean).join(' · ');
      var localName = ai.productNameLocal && ai.productNameLocal !== item.nameKo && ai.productNameLocal !== name ? ai.productNameLocal : '';
      var metaParts = [item.variant || ai.volumeOrVariant, localName].filter(Boolean);
      var priceBlock = shelf
        ? '<div class="ais-price-detected">' +
            '<div class="ais-pd-label">' + ICON.tag + ' ' + esc(s.priceLabel) + '</div>' +
            '<div class="ais-pd-main"><span class="ais-pd-jpy">' + yen(shelf.jpy) + '</span><span class="ais-pd-krw">≈ ' + won(shelf.krw) + '</span></div>' +
            '<div class="ais-pd-sub">' + esc(fmt(s.priceSub, { fx: fxStr })) + '</div>' +
          '</div>'
        : '';
      var rows = '';
      if (shelf) {
        rows += '<div class="ais-row"><span>' + esc(s.rowStore) + '</span><b>' + yen(shelf.jpy) + ' <em>≈ ' + won(shelf.krw) + '</em></b></div>';
      }
      var basis = item.jpPriceBasis === 'tax_free' ? s.basisTaxFree : item.jpPriceBasis === 'street' ? s.basisStreet : s.basisRef;
      rows += '<div class="ais-row"><span>' + esc(s.rowDbJp) + '</span><b>' + yen(item.jpPrice) + ' <em>' + esc(basis) + '</em></b></div>';
      rows += '<div class="ais-row"><span>' + esc(s.rowKr) + '</span><b>' + won(item.krPrice) + '</b></div>';
      var refJp = (item.saveBasis === 'tax_free' && item.jpTaxFree != null) ? item.jpTaxFree : item.jpPrice;
      var refKrw = Math.round(refJp * (Number(fx.jpyKrw) || FX_FALLBACK));
      var dbSaveKrw = item.krPrice - refKrw;
      var dbSaveEm = item.savePct < 0 ? s.jpPricier : fmt(s.saved, { won: won(Math.abs(dbSaveKrw)) });
      rows += '<div class="ais-row"><span>' + esc(s.rowDbSave) + '</span><b class="' + (item.savePct < 0 ? '' : 'ais-green') + '">' + pct(Math.abs(item.savePct)) + '% <em>' + esc(dbSaveEm) + '</em></b></div>';

      var noteText = [vsNote(match.vsDbJpPrice), shelf ? '' : s.noShelf].filter(Boolean).join(' ');

      openSheet(
        '<div class="ais-sheet-head"><div><span class="ais-kicker">' + s.kickerResult + '</span><h2 id="aisSheetTitle">' + esc(s.resultTitle) + '</h2></div>' +
        '<button type="button" class="ais-close" data-ais-close aria-label="' + esc(s.close) + '">' + ICON.close + '</button></div>' +
        '<div class="ais-result-product">' +
          '<div class="ais-rp-thumb">' + thumb + '</div>' +
          '<div class="ais-rp-info">' +
            '<div class="ais-rp-brand">' + esc(brandLine) + '</div>' +
            '<div class="ais-rp-name">' + esc(name) + '</div>' +
            '<div class="ais-rp-meta">' + metaParts.map(esc).join('<span class="ais-dot">·</span>') + '</div>' +
            '<div class="ais-rp-chips"><span class="ais-chip-db">' + ICON.check + ' ' + esc(fmt(s.matchChip, { n: Math.round((Number(match.score) || 0) * 100) })) + '</span></div>' +
          '</div>' +
        '</div>' +
        priceBlock +
        verdictBlock(match.verdict, item) +
        '<div class="ais-rows">' + rows + '</div>' +
        (noteText ? '<p class="ais-vs-note">' + esc(noteText) + '</p>' : '') +
        '<div class="ais-actions">' +
          '<a class="ais-btn ais-primary" href="' + esc(itemPageUrl(item, lang)) + '" target="_blank" rel="noopener">' + esc(fmt(s.viewCat, { cat: catText })) + ' ' + ICON.arrow + '</a>' +
          '<button type="button" class="ais-btn ais-ghost" data-ais-rescan>' + esc(s.rescan) + '</button>' +
        '</div>' +
        '<p class="ais-notice">' + esc(s.notice) + '</p>'
      );
      attachThumbFallback(mono);
      return;
    }

    /* 미등록 상품 */
    var searchQuery = match.searchQuery || [ai.brand, ai.productName].filter(Boolean).join(' ').trim() || ai.productNameLocal || '';
    var catUrl = categoryUrl(ai.categoryGuess, lang) || match.categoryUrl || null;
    var catGuessText = catLabel(ai.categoryGuess);
    var unPrice = shelf
      ? '<div class="ais-price-detected">' +
          '<div class="ais-pd-label">' + ICON.tag + ' ' + esc(s.priceLabel) + '</div>' +
          '<div class="ais-pd-main"><span class="ais-pd-jpy">' + yen(shelf.jpy) + '</span><span class="ais-pd-krw">≈ ' + won(shelf.krw) + '</span></div>' +
          '<div class="ais-pd-sub">' + esc(fmt(s.priceSubSimple, { fx: fxStr })) + '</div>' +
        '</div>'
      : '';
    var guessing = ai.categoryGuess && ai.categoryGuess !== 'other';
    var guessLabel = guessing ? catGuessText : s.aiChip;
    var unmatchedSub = fmt(s.unmatchedSub, { cat: esc(catGuessText) });
    openSheet(
      '<div class="ais-sheet-head"><div><span class="ais-kicker">' + s.kickerResult + '</span><h2 id="aisSheetTitle">' + esc(s.resultTitle) + '</h2></div>' +
      '<button type="button" class="ais-close" data-ais-close aria-label="' + esc(s.close) + '">' + ICON.close + '</button></div>' +
      '<div class="ais-result-product">' +
        '<div class="ais-rp-thumb"><span class="ais-mono">' + esc((catGuessText || 'JP').slice(0, 2)) + '</span></div>' +
        '<div class="ais-rp-info">' +
          '<div class="ais-rp-brand">' + esc([ai.brand, guessLabel].filter(Boolean).join(' · ')) + '</div>' +
          '<div class="ais-rp-name">' + esc(ai.productName || ai.productNameLocal || s.resultTitle) + '</div>' +
          '<div class="ais-rp-meta">' + esc([ai.volumeOrVariant, ai.productNameLocal].filter(Boolean).join(' · ')) + '</div>' +
          '<div class="ais-rp-chips"><span class="ais-chip-ai">' + esc(fmt(s.aiChipPct, { n: Math.round((Number(ai.confidence) || 0) * 100) })) + '</span></div>' +
        '</div>' +
      '</div>' +
      unPrice +
      '<div class="ais-unmatched-box">' +
        '<div class="ais-u-ico">' + ICON.searchX + '</div>' +
        '<b>' + esc(s.unmatchedTitle) + '</b>' +
        '<small>' + unmatchedSub + '</small>' +
      '</div>' +
      (searchQuery
        ? '<div class="ais-query-box"><span class="ais-q-txt">' + esc(searchQuery) + '</span><button type="button" data-ais-copy="' + esc(searchQuery) + '">' + esc(s.copy) + '</button></div>'
        : '') +
      '<div class="ais-actions">' +
        (catUrl ? '<a class="ais-btn ais-primary" href="' + esc(catUrl) + '" target="_blank" rel="noopener">' + esc(fmt(s.viewCatPage, { cat: catGuessText })) + ' ' + ICON.arrow + '</a>' : '') +
        '<button type="button" class="ais-btn ais-ghost" data-ais-rescan>' + esc(s.rescan) + '</button>' +
      '</div>' +
      '<p class="ais-notice">' + esc(s.notice) + '</p>'
    );
  }

  /* ───────────── 오류 문구 매핑 ───────────── */
  function errorMessage(status, data) {
    var s = t();
    var lang = getLang();
    var code = data && data.code ? String(data.code) : '';
    var msg = data && typeof data.message === 'string' ? data.message : '';
    if (code === 'rate_limited') {
      if (lang === 'ko' && msg && /[\uac00-\ud7a3]/.test(msg)) return msg;
      return (msg && /내일|전체/.test(msg)) ? s.errRateDay : s.errRateMin;
    }
    if (code === 'upstream_busy') return lang === 'ko' && msg ? msg : s.errBusy;
    if (code === 'not_identifiable') return lang === 'ko' && msg ? msg : s.errNotId;
    if (code === 'image_too_large' || code === 'invalid_image' || code === 'unsupported_mime' || code === 'invalid_request') return s.errImage;
    if (code === 'not_configured' || code === 'upstream_config' || code === 'upstream_error' || code === 'upstream_timeout' || code === 'origin_not_allowed') return s.errUnavailable;
    if (status === 429) return s.errRateMin;
    if (status === 413) return s.errImage;
    if (status === 422) return s.errNotId;
    if (status >= 500) return s.errUnavailable;
    if (lang === 'ko' && msg && /[\uac00-\ud7a3]/.test(msg)) return msg;
    if (lang === 'en' && msg && !/[\uac00-\ud7a3]/.test(msg)) return msg;
    return s.errNotImage;
  }

  /* ───────────── 이미지 리사이즈 (최대 1024px · JPEG 0.75) ───────────── */
  function loadImageFromFile(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('image_decode_failed')); };
      img.src = url;
    });
  }
  function resizeToJpeg(file, maxSide, quality) {
    maxSide = maxSide || 1024; quality = quality || 0.75;
    return loadImageFromFile(file).then(function (img) {
      var w0 = img.naturalWidth || img.width, h0 = img.naturalHeight || img.height;
      if (!w0 || !h0) throw new Error('empty_image');
      var scale = Math.min(1, maxSide / Math.max(w0, h0));
      var w = Math.max(1, Math.round(w0 * scale)), h = Math.max(1, Math.round(h0 * scale));
      var canvas = document.createElement('canvas');
      canvas.width = w; canvas.height = h;
      var ctx = canvas.getContext('2d');
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(img, 0, 0, w, h);
      return new Promise(function (resolve, reject) {
        canvas.toBlob(function (blob) {
          if (!blob) { reject(new Error('encode_failed')); return; }
          var fr = new FileReader();
          fr.onload = function () { resolve({ dataUrl: String(fr.result), width: w, height: h, bytes: blob.size }); };
          fr.onerror = function () { reject(new Error('read_failed')); };
          fr.readAsDataURL(blob);
        }, 'image/jpeg', quality);
      });
    });
  }

  /* ───────────── 스캔 실행 ───────────── */
  function processFile(file) {
    if (!file) return;
    var s = t();
    if (!/^image\//i.test(file.type || '')) { showError(s.errNotImage); return; }
    if (file.size > 20 * 1024 * 1024) { showError(s.errTooBigFile); return; }
    var seq = ++scanSeq;
    showLoading(s.loadingPrep);
    resizeToJpeg(file, 1024, 0.75).then(function (out) {
      if (seq !== scanSeq) return;
      showLoading(s.loadingMain + ' · ' + s.loadingSub);
      var ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var timer = setTimeout(function () { if (ctrl) { try { ctrl.abort(); } catch (e) {} } }, 40000);
      return fetch(API_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image: out.dataUrl }),
        signal: ctrl ? ctrl.signal : undefined
      }).then(function (res) {
        clearTimeout(timer);
        return res.json().catch(function () { return null; }).then(function (data) {
          if (seq !== scanSeq) return;
          if (!res.ok || !data || data.ok !== true) { showError(errorMessage(res.status, data)); return; }
          renderResult(data);
        });
      }, function () {
        clearTimeout(timer);
        if (seq !== scanSeq) return;
        showError(t().errNetwork);
      });
    }).catch(function () {
      if (seq !== scanSeq) return;
      showError(t().errProcess);
    });
  }

  /* ───────────── 토스트 · 복사 ───────────── */
  var toastTimer = null;
  function showToast(msg) {
    var el = document.getElementById('aisToast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('is-show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('is-show'); }, 1700);
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); document.execCommand('copy'); document.body.removeChild(ta);
      showToast(t().copied);
    } catch (e) { showToast(t().copyFail); }
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { showToast(t().copied); }, function () { fallbackCopy(text); });
    } else fallbackCopy(text);
  }

  /* ───────────── 루트·입력·이벤트 ───────────── */
  function ensureRoot() {
    if (document.getElementById('aiScanRoot')) return;
    root = document.createElement('div');
    root.id = 'aiScanRoot';
    root.className = 'ais-root';
    root.setAttribute('aria-hidden', 'true');
    root.innerHTML =
      '<div class="ais-backdrop" data-ais-close></div>' +
      '<section class="ais-sheet" role="dialog" aria-modal="true" aria-labelledby="aisSheetTitle">' +
        '<div class="ais-grab" aria-hidden="true"></div>' +
        '<div id="aisSheetBody"></div>' +
      '</section>';
    document.body.appendChild(root);
    sheetEl = root.querySelector('.ais-sheet');
    bodyEl = root.querySelector('#aisSheetBody');

    var toastWrap = document.createElement('div');
    toastWrap.className = 'ais-toast-wrap';
    toastWrap.setAttribute('aria-live', 'polite');
    toastWrap.innerHTML = '<div id="aisToast" class="ais-toast"></div>';
    document.body.appendChild(toastWrap);

    var cam = document.createElement('input');
    cam.id = 'aisCameraInput'; cam.className = 'ais-sr'; cam.type = 'file'; cam.accept = 'image/*';
    cam.setAttribute('capture', 'environment'); cam.tabIndex = -1; cam.setAttribute('aria-hidden', 'true');
    document.body.appendChild(cam);
    var alb = document.createElement('input');
    alb.id = 'aisAlbumInput'; alb.className = 'ais-sr'; alb.type = 'file'; alb.accept = 'image/*';
    alb.tabIndex = -1; alb.setAttribute('aria-hidden', 'true');
    document.body.appendChild(alb);

    [cam, alb].forEach(function (inp) {
      inp.addEventListener('change', function () {
        var f = inp.files && inp.files[0];
        inp.value = '';
        if (f) processFile(f);
      });
    });

    root.addEventListener('click', function (e) {
      var target = e.target;
      if (!target || !target.closest) return;
      if (target.closest('[data-ais-close]')) { e.preventDefault(); closeSheet(); return; }
      if (target.closest('[data-ais-rescan]')) { e.preventDefault(); showSourceSheet(); return; }
      var copyBtn = target.closest('[data-ais-copy]');
      if (copyBtn) { e.preventDefault(); copyText(copyBtn.getAttribute('data-ais-copy') || ''); return; }
      if (target.closest('#aisOptCamera')) { e.preventDefault(); var ci = document.getElementById('aisCameraInput'); if (ci) ci.click(); return; }
      if (target.closest('#aisOptAlbum')) { e.preventDefault(); var ai = document.getElementById('aisAlbumInput'); if (ai) ai.click(); return; }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && isOpen) closeSheet();
    });
  }

  function makeButton() {
    var s = t();
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ai-scan-btn';
    btn.setAttribute('aria-label', s.btnLabel);
    btn.setAttribute('title', s.btnTitle);
    btn.setAttribute('data-ai-scan', '1');
    btn.innerHTML = ICON.viewfinder;
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      lastTrigger = btn;
      showSourceSheet();
    });
    return btn;
  }

  function mount() {
    if (document.querySelector('.ai-scan-btn')) return;
    ensureRoot();
    var labels = document.querySelectorAll('label.search');
    if (labels.length) {
      Array.prototype.forEach.call(labels, function (label) {
        if (label.querySelector('.ai-scan-btn')) return;
        label.classList.add('has-ai-scan');
        var btn = makeButton();
        label.appendChild(btn);
      });
      return;
    }
    var menuBtn = document.querySelector('header.top .menu-btn, header.top .menu-link');
    if (menuBtn && menuBtn.parentNode) {
      var b = makeButton();
      menuBtn.parentNode.insertBefore(b, menuBtn);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else {
    mount();
  }
})();
