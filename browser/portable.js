/* Curiosity Press | dependency-free, single-issue export. Input: reviewed Desk packet. */
(() => {
  'use strict';
  const escape = value => String(value).replace(/[&<>"']/g,
    c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  function url(value, secure = false) {
    const u = new URL(value);
    if (!/^https?:\/\//i.test(value) || /[\\\s<>"']/.test(value) ||
        !['https:', 'http:'].includes(u.protocol) || u.username || u.password ||
        (secure && u.protocol !== 'https:')) throw Error(window.document?.documentElement?.lang === 'en'
          ? 'Check public URLs and HTTPS image links.' : '请核对公开网址及 HTTPS 图片链接');
    return escape(value);
  }
  const base = p => url(p.baseUrl.replace(/\/+$/, '') + '/');
  const pad = n => String(n).padStart(2, '0');

  // This fixed function is shipped with the issue. No article text becomes JavaScript.
  function reader(address, feed, labels) {
    const $ = id => document.getElementById(id);
    const stories = [...document.querySelectorAll('article.story')];
    const sections = [...document.querySelectorAll('[data-section]')];
    const query = $('query'), saved = $('saved'), key = 'cp.portable:' + address;
    const normalize = value => value.normalize('NFKC').toLowerCase();
    const text = stories.map(el => normalize(el.textContent));
    const urls = stories.map(el => el.querySelector('.original').href);
    let section = '', bookmarks = new Set(), current;
    try {
      const ids = JSON.parse(localStorage.getItem(key) || '[]');
      if (Array.isArray(ids)) bookmarks = new Set(ids);
    } catch { /* Session-only mode for opaque origins or restricted storage. */ }

    function sync() {
      const detail = stories.find(el => '#' + el.id === location.hash);
      const words = normalize(query.value).trim().split(/\s+/);
      const onlySaved = saved.getAttribute('aria-pressed') === 'true';
      let count = 0;
      $('browse').hidden = !!detail;
      $('back').hidden = !detail;
      if ($('list')) $('list').hidden = !!detail || onlySaved || !!section || !!query.value;
      document.body.classList.toggle('detail', !!detail);
      stories.forEach((story, i) => {
        const isSaved = bookmarks.has(urls[i]);
        const button = story.querySelector('[data-save]');
        button.textContent = isSaved ? labels.saved : labels.save;
        button.setAttribute('aria-pressed', String(isSaved));
        const matches = (!section || section === story.dataset.category) &&
          (!onlySaved || isSaved) && words.every(w => text[i].includes(w));
        story.hidden = detail ? story !== detail : !matches;
        story.classList.toggle('lead', !story.hidden && count === 0);
        if (!story.hidden) count++;
        if (detail !== current && story.querySelector('details'))
          story.querySelector('details').open = story === detail;
      });
      $('count').textContent = count ? count + (count === 1 ? labels.one : labels.many) : labels.none;
      $('clear').hidden = !section && !onlySaved && !query.value;
      sections.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.section === section)));
      if (detail !== current) {
        current = detail;
        const target = detail || $('browse');
        target.focus({preventScroll:true});
        target.scrollIntoView({block:'start'});
      }
    }
    query.oninput = sync;
    sections.forEach(button => button.onclick = () => { section = button.dataset.section; sync(); });
    saved.onclick = () => {
      saved.setAttribute('aria-pressed', String(saved.getAttribute('aria-pressed') !== 'true'));
      sync();
    };
    $('clear').onclick = () => {
      section = ''; query.value = ''; saved.setAttribute('aria-pressed', 'false'); sync();
    };
    stories.forEach((story, i) => {
      story.querySelector('[data-save]').onclick = () => {
        const id = urls[i];
        if (bookmarks.has(id)) bookmarks.delete(id); else bookmarks.add(id);
        try { localStorage.setItem(key, JSON.stringify([...bookmarks])); }
        catch { $('session').hidden = false; }
        sync();
      };
      const load = story.querySelector('[data-load]');
      if (load) load.onclick = () => {
        const img = document.createElement('img');
        img.referrerPolicy = 'no-referrer'; img.alt = load.dataset.alt;
        img.onerror = () => { img.remove(); load.hidden = false; load.textContent = labels.retry; };
        load.hidden = true; load.after(img); img.src = load.dataset.load;
      };
    });
    window.addEventListener('hashchange', sync);
    // A sandboxed srcdoc inherits the desk's base URL. Keep fragments inside the proof.
    if (location.protocol === 'about:') {
      for (const a of document.querySelectorAll('a')) {
        const target = a.getAttribute('href');
        if (target.startsWith('#')) a.onclick = event => {
          event.preventDefault();
          location.hash = target;
        };
        else if (target === feed) a.hidden = true;
        else a.target = '_blank';
      }
    }
    sync();
  }

  function illustration() {
    const lines = Array.from({length:19}, (_,i) =>
      'M0 '+(84+i*3)+' C60 '+(100+i*3)+' 105 '+(64+i*4)+' 171 '+(89+i*3)+' S300 '+(69+i*4)+' 360 '+(82+i*3)).join('');
    const hills = Array.from({length:21}, (_,i) =>
      'M134 '+(82+i*3)+' Q160 '+(75+i*3)+' 207 '+(46+i*3)+' T280 '+(38+i*3)+' T360 '+(6+i*3)).join('');
    return `<svg aria-hidden="true" viewBox="0 0 360 122" stroke="currentColor" fill="none">
      <circle cx="111" cy="45" r="29" stroke="none" fill="#df5933"/>
      <path stroke-width="1.5" d="M22 44q6-2 10 2q3-6 10-7 M56 22q8 0 12 5q4-7 10-7 M44 33q6-1 8 2q3-5 8-6"/>
      <path stroke-width="1.35" d="${hills}"/><path fill="var(--paper)" d="M0 74H360V126H0Z"/>
      <path stroke-width="1" d="M0 78H89 M142 78H360 M0 81H99 M129 81H360"/>
      <path fill="var(--paper)" d="M0 84C60 100 105 64 171 89S300 69 360 82V126H0Z"/>
      <path stroke-width="2" d="${lines}"/></svg>`;
  }

  function card(a, i, total, t, labels) {
    const photo = a.image, note = a.note;
    const figure = photo ? `<figure>
      <button data-load="${url(photo.url,true)}" data-alt="${escape(photo.alt)}">${t('加载外部图片','Load external image')} · ${escape(photo.alt)}</button>
      <figcaption>${escape(photo.credit)} · ${escape(photo.license)} ·
      <a rel="noreferrer" href="${url(photo.page,true)}">${t('图片出处 ↗','Image source ↗')}</a></figcaption></figure>` : '';
    const extra = note ? `<details><summary>${escape(note.title)}</summary><p>${escape(note.text)}</p></details>` : '';
    return `<article class="story${i === 0 ? ' lead' : ''}" data-category="${escape(a.section)}" id="story-${i+1}" tabindex="-1">
      <div class="copy">
        <div class="tags"><span>${pad(i+1)}　${escape(a.section)}</span><time>${t('来源日期','Published')} ${escape(a.date)}</time></div>
        <h2><a href="#story-${i+1}">${escape(a.title)}</a></h2>
        <p>${escape(a.summary)}</p>${figure}${extra}
        <div class="meta">
          <a rel="noreferrer" href="${url(a.sourceUrl)}">${escape(a.source)}</a>
          <a rel="noreferrer" class="original" href="${url(a.url)}">${t('阅读原文 ↗','Read original ↗')}</a>
          <button data-save aria-pressed="false">${labels.save}</button>
        </div>
      </div>
      <aside><strong>${t('为什么值得读','Why read this')}</strong>${escape(a.whyRead)}</aside>
      <div class="next">${i ? `<a href="#story-${i}">${t('← 上一篇','← Previous story')}</a>` : ''}
      ${i+1 < total ? `<a href="#story-${i+2}">${t('下一篇 →','Next story →')}</a>` : `<a href="#browse">${t('回到目录 ↑','Back to contents ↑')}</a>`}</div>
    </article>`;
  }

  function html({paper:p,issue}, css, {unknownAddress = false, demo = false} = {}) {
    const en = p.language === 'en';
    const t = (zh, english) => en ? english : zh;
    const labels = {
      saved:t('★ 已收藏','★ Saved'), save:t('☆ 收藏','☆ Save'),
      one:t(' 篇',' story'), many:t(' 篇',' stories'),
      none:t('没有匹配的文章','No matching stories'), retry:t('加载失败，重试','Image unavailable. Retry')
    };
    const rows = issue.articles;
    const counts = new Map();
    for (const a of rows) counts.set(a.section, (counts.get(a.section) || 0) + 1);
    const logo = escape(p.name), date = escape(issue.date);
    const spotlight = p.modules.includes('spotlight');
    const nav = Array.from(counts, ([name,n]) =>
      `<button data-section="${escape(name)}" aria-pressed="false">${escape(name)}${spotlight ? ` <small>${pad(n)}</small>` : ''}</button>`).join('');
    const list = p.modules.includes('reading-list') ? `<section id="list"><h2>${t('原文清单','Original sources')}</h2><ol>${rows.map(a =>
      `<li><a rel="noreferrer" href="${url(a.url)}">${escape(a.title)} <small>${escape(a.source)} ↗</small></a></li>`).join('')}</ol></section>` : '';
    const support = p.support ? `<a class="support" href="${url(p.support.url,true)}" rel="noreferrer sponsored">${escape(p.support.label)} ↗</a>` : '';
    const example = value => /(^|\.)example\.(org|net|com)$/i.test(new URL(value).hostname);
    const fictional = demo || (unknownAddress ? rows.every(a => example(a.url)) : example(p.baseUrl));
    const label = fictional ? t('虚构样刊 · ', 'Fictional sample · ') : '';
    const metadata = unknownAddress ? '' :
      `<link rel="canonical" href="${base(p)}"><link rel="alternate" type="application/rss+xml" href="rss.xml">`;
    const feed = unknownAddress ? '' : '<a href="rss.xml">RSS</a>';
    // Both branches are fixed code. Never interpolate a user-supplied URL into script.
    const readerArgs = unknownAddress ? 'location.origin + location.pathname, undefined' :
      "document.querySelector('link[rel=canonical]').href, 'rss.xml'";
    if (!/^#[0-9a-f]{6}$/i.test(p.accent) || /<\/style/i.test(css)) throw Error(t('请检查样式','Check the style settings.'));
    const rgb = p.accent.slice(1).match(/../g).map(n=>parseInt(n,16));
    const y = rgb[0]*.299 + rgb[1]*.587 + rgb[2]*.114;
    const dark = p.style === 'night';
    const accent = (dark && y < 150) ? rgb.map(v=>Math.round(154+.39*v)) :
      (!dark && y > 133) ? rgb.map(v=>Math.round(.43*v)) : rgb;
    return `<!doctype html>
<html lang="${en ? 'en' : 'zh-CN'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src https:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>${logo} · ${date}</title><meta name="description" content="${escape(p.description)}">
${metadata}
<style>${css}</style></head>
<body class="${escape(p.style)} ${escape(p.theme)}" style="--accent:rgb(${accent.join(',')})">
<header><div class="top"><span>${label}${escape(p.byline)}</span><time>${date}</time></div>
<div class="mast"><div><h1><a href="#browse">${logo}</a></h1><p>${escape(p.description)}</p></div>${illustration()}</div></header>
<main>
<div id="browse" tabindex="-1">
  <nav aria-label="${t('栏目','Sections')}"><button data-section="" aria-pressed="true">${t('本期选读','This issue')}</button>${nav}</nav>
  <div class="finder"><input id="query" type="search" placeholder="${t('搜索本期标题、来源与正文','Search stories and sources')}" aria-label="${t('搜索本期','Search this issue')}">
  <button id="saved" aria-pressed="false">${t('我的收藏','Saved stories')}</button>
  <button id="clear" hidden>${t('清除筛选','Clear filters')}</button><output id="count" aria-live="polite">${rows.length}${rows.length === 1 ? labels.one : labels.many}</output></div>
</div>
<a id="back" href="#browse" hidden>${t('← 返回本期','← Back to this issue')}</a>
<p id="session" hidden role="status">${t('当前浏览器限制存储，收藏仅在本次阅读中保留。','Storage is blocked. Saved stories will last only for this session.')}</p>
<div class="stories">${rows.map((a,i)=>card(a,i,rows.length,t,labels)).join('')}</div>
${list}</main>
<footer><span>${logo}　/　${escape(p.byline)}</span>${support}${feed}<a href="#browse">${t('本期目录 ↑','Contents ↑')}</a></footer>
<scr` + 'ipt>(' + reader.toString() + ')(' + readerArgs + ', ' + JSON.stringify(labels) + ');</scr' + 'ipt></body></html>\n';
  }

  function rss({paper, issue}) {
    const items = issue.articles.map(a =>
      `<item><title>${escape(a.title)}</title><link>${url(a.url)}</link><guid>${url(a.url)}</guid>` +
      `<category>${escape(a.section)}</category><description>${escape(escape(a.summary + '　' + a.whyRead))}</description></item>`).join('');
    return `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>${escape(paper.name)}</title>` +
      `<link>${base(paper)}</link><description>${escape(paper.description)}</description><language>${paper.language === 'en' ? 'en' : 'zh-cn'}</language>` +
      `<pubDate>${new Date(issue.date + 'T00:00:00Z').toUTCString()}</pubDate>${items}</channel></rss>`;
  }

  // ZIP32 store mode. UTF-8 names, fixed DOS date, CRC-32, no dependencies or clock inputs.
  const crcTable = Array.from({length:256}, (_, n) => {
    for (let i=0; i<8; i++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
    return n;
  });
  function crc32(bytes) {
    let value = -1;
    for (const b of bytes) value = crcTable[(value ^ b) & 255] ^ (value >>> 8);
    return ~value;
  }
  function archive(files) {
    const encode = new TextEncoder();
    const local = [], central = [];
    const u16 = x => [x & 255, x >>> 8 & 255];
    const u32 = x => [...u16(x), ...u16(x >>> 16)];
    let offset = 0, length = 0;
    for (const [filename, content] of Object.entries(files)) {
      const name = encode.encode(filename), data = encode.encode(content);
      const fields = [...u16(20), ...u16(0x800), ...u16(0), ...u16(0), ...u16(33),
        ...u32(crc32(data)), ...u32(data.length), ...u32(data.length), ...u16(name.length), ...u16(0)];
      const record = Uint8Array.from([...u32(0x04034b50), ...fields, ...name]);
      const directory = Uint8Array.from([...u32(0x02014b50), ...u16(20), ...fields,
        ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(offset), ...name]);
      local.push(record, data); central.push(directory);
      offset += record.length + data.length; length += directory.length;
    }
    const end = Uint8Array.from([...u32(0x06054b50), ...u16(0), ...u16(0),
      ...u16(central.length), ...u16(central.length), ...u32(length), ...u32(offset), ...u16(0)]);
    return new Blob([...local, ...central, end], {type:'application/zip'});
  }
  function zip(packet, css, options) {
    if (options?.unknownAddress === true)
      return archive({'index.html': html(packet, css, options), LICENSE});
    const sitemap = '<?xml version="1.0" encoding="UTF-8"?>' +
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>' +
      base(packet.paper) + '</loc></url></urlset>';
    return archive({'index.html': html(packet, css, options), 'rss.xml': rss(packet), 'sitemap.xml': sitemap, LICENSE});
  }
  const LICENSE = `
MIT License

Copyright (c) 2026 montaneh and Curiosity Press contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
`.trimStart();
  window.PressPortable = Object.freeze({html,zip});
})();
