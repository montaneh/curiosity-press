// Editorial questions only. The review state never enters an issue or leaves the page.
(() => {
  'use strict';
  const example = host => /(^|\.)example\.(com|org|net)\.?$/i.test(host);
  function hostOf(value) {
    try { return new URL(value).hostname.replace(/^www\./,''); } catch { return ''; }
  }
  const digits = value => value.normalize('NFKC').match(/\d+(?:[.,]\d+)*%?/g) || [];
  function checkIssue({paper,issue}, checked) {
    const counts = new Map(), reasons = new Set(), titles = new Set();
    const notes = [], rows = issue.articles;
    const articles = rows.map(a => {
      const warnings = [], host = hostOf(a.sourceUrl);
      if (host) counts.set(host, (counts.get(host)||0)+1);
      if (example(hostOf(a.url)) || example(host)) warnings.push('示例链接，公开前请换成自己的原始来源。');
      if (a.url.replace(/\/$/,'')===a.sourceUrl.replace(/\/$/,'')) warnings.push('原文指向来源首页，能定位到这篇文章吗？');
      if (a.date > issue.date) warnings.push('原文日期晚于本期。');
      if (Date.parse(issue.date)-Date.parse(a.date)>7*86400000) warnings.push('来源早于本期超过一周，补充它今天仍值得看的原因。');
      const copy = a.title + ' ' + a.summary;
      if (/连续|一直|首次|唯一|必然|导致|证明|显著|\b(?:first ever|consecutive|causes?|proves?)\b/i.test(copy))
        warnings.push('请对照原文核实时间连续性、范围或因果表述。');
      if (/\d{1,2}月\d{1,2}日|\d{4}-\d\d-\d\d/.test(copy))
        warnings.push('文中的日期是事件发生日，还是原文发布日期？');
      if (/待核实|待填写|待补充|\b(?:todo|tbd)\b/i.test(copy+' '+a.whyRead))
        warnings.push('请补齐未核实的内容，或移除这篇稿件。');
      const evidence = new Set(digits(copy));
      if (digits(a.whyRead).some(n=>!evidence.has(n))) warnings.push('推荐理由中另有数字，请回原文核对口径。');
      const why = a.whyRead.trim().toLowerCase(), title = a.title.trim().toLowerCase();
      if (why.length<8 || a.summary.includes(why) || reasons.has(why) || /^(?:本文|这篇文章)?(?:非常|十分|很)?值得(?:一读|阅读|关注)[！。!]*$/.test(why))
        warnings.push('推荐理由较短、空泛或重复，试着指出一个能让读者验证的细节。');
      if (titles.has(title)) warnings.push('同题稿件，请检查是否为转载。');
      titles.add(title);reasons.add(why);
      if (a.image) warnings.push('请确认图片许可覆盖本次用途和署名方式。');
      return warnings;
    });
    if (example(hostOf(paper.baseUrl))) notes.push('正在使用示例站址。公开 ZIP 前请替换发布根地址，GitHub 工作流会自动配置。');
    if (paper.support) notes.push('请确认赞助或订阅网址属于你认可的收款方。');
    if (rows.length>=4 && Math.max(...counts.values())>=rows.length*.75) notes.push('至少四分之三的稿件来自同一站点，请检查是否遗漏其他视角。');
    return {notes,articles,hosts:counts.size,verified:rows.filter(a=>checked.has(a)).length};
  }
  window.PressReview = Object.freeze({checkIssue});
})();
