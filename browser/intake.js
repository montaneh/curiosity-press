// Local bridge for pasted AI answers. Input is text only, never executable.
(function (scope) {
  'use strict';

  const t = (zh,en) => scope.document?.documentElement?.lang === 'en' ? en : zh;
  const maxLength = 8 * 1024 * 1024;
  const own = (o, key) => Object.prototype.hasOwnProperty.call(o, key);
  const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  const keyOf = key => key.normalize('NFKC').replace(/[ _-]/g, '').toLowerCase();
  const check = (ok, msg) => { if (!ok) throw Error(msg); };
  const badJSON = () => t('JSON 不完整或格式错误。请保留完整的双引号和括号。', "Invalid or incomplete JSON. Keep all braces and double quotes.");
  const ambiguous = () => t('发现多份稿件或重复字段。请只保留一份确定的版本。', "Multiple drafts or duplicate fields found. Keep just one version.");
  const sensitive = () => t('检测到疑似凭据或不安全字段。请只导入可公开的内容。', "Possible credentials or unsafe fields found. Import only public material.");
  const noStory = () => t('未找到可导入的报纸设置或期次。请复制完整 JSON。', "No settings or issue found. Copy the complete JSON object.");

  function aliases(fields) {
    const map = new Map();
    for (const [key, names] of Object.entries(fields)) {
      for (const name of [key, ...names.split(' ')]) map.set(keyOf(name), key);
    }
    return map;
  }
  const packet = aliases({paper:'newspaper publication 报纸 报纸设置 刊物', issue:'edition 本期 期次 本期内容'});
  const paper = aliases({
    name:'title newspaperName paperName 刊名 名称 报纸名称 报刊名称 报头',
    byline:'editor author 署名 作者 编辑 编辑署名',
    description:'description tagline 简介 描述 报纸简介 一句话介绍',
    baseUrl:'siteUrl publishUrl 发布地址 发布根地址 网站地址 站点地址 根地址',
    style:'palette 配色 颜色风格', accent:'accentColor 强调色 主题色',
    language:'lang locale 语言 报纸语言', theme:'template layout 主题 版式 模板', modules:'模块 内容模块', support:'赞助 支持'
  });
  const issue = aliases({
    date:'issueDate editionDate 日期 出刊日 出刊日期 期次日期',
    articles:'items stories entries 文章 稿件 文章列表 条目'
  });
  const article = aliases({
    title:'headline 标题 文章标题', url:'link originalUrl articleUrl 原文链接 原文地址 原文网址 网址 链接',
    date:'sourceDate publishedDate publishedAt publicationDate 发布日期 发表日期 原文日期 来源日期 日期',
    source:'sourceName publisher 来源 来源名称 发布方 媒体',
    sourceUrl:'sourceHome sourceWebsite publisherUrl 来源地址 来源网址 来源主页 来源链接 媒体主页',
    section:'category column topic 栏目 分类 版块 主题',
    summary:'abstract synopsis 摘要 简介 内容摘要',
    whyRead:'reason whyItMatters recommendationReason why 推荐理由 为什么值得读 为什么值得看 阅读理由',
    note:'readingNote 笔记 阅读笔记 研究笔记', image:'photo 配图 图片'
  });
  const note = aliases({title:'heading 标题 笔记标题', text:'body content 正文 内容 笔记内容'});
  const image = aliases({
    url:'src 图片地址 图片网址', alt:'altText 替代文本 图片描述 描述',
    credit:'author 署名 图片署名', license:'licence 许可 使用许可', page:'sourcePage 图片出处 出处'
  });
  const support = aliases({label:'text 链接文字 文字', url:'link 链接 网址'});
  const secret = /^(?:accessToken|apiKey|auth|authorization|authToken|bearer|cookie|credentials|key|password|privateKey|refreshToken|secret|sessionToken|signature|token|xAmzSignature|密钥|密码|令牌)$/i;

  // Locate complete objects outside prose. While scanning, compare decoded
  // property names within each object before JSON.parse can discard duplicates.
  function objects(text) {
    const values = [], stack = [];
    let start = 0;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (!stack.length && c !== '{') {
        check(c !== '}',badJSON());
        continue;
      }
      if (c === '{' || c === '[') {
        if (!stack.length) start = i;
        check(stack.length < 48, badJSON());
        stack.push(c === '{' ? new Set() : null);
      } else if (c === '"') {
        const from = i;
        while (++i < text.length && text[i] !== '"') if (text[i] === '\\') i++;
        check(i < text.length, badJSON());
        let next = i + 1;
        while (next < text.length && /\s/.test(text[next])) next++;
        const keys = stack[stack.length - 1];
        if (keys && text[next] === ':') {
          const key = JSON.parse(text.slice(from, i + 1));
          check(!keys.has(key), ambiguous());
          check(!['__proto__','constructor','prototype'].includes(key) && !secret.test(keyOf(key)), sensitive());
          keys.add(key);
        }
      } else if (c === '}' || c === ']') {
        check((stack.pop() === null) === (c === ']'), badJSON());
        if (!stack.length) {
          check(values.length < 24, ambiguous());
          values.push(JSON.parse(text.slice(start, i + 1)));
        }
      }
    }
    check(stack.length === 0, badJSON());
    return values;
  }

  function content(parts) {
    if (typeof parts === 'string') return parts;
    check(Array.isArray(parts) && parts.length > 0, noStory());
    return parts.map(part => {
      check(object(part) && (!own(part, 'type') || ['text','output_text'].includes(part.type)) &&
            typeof part.text === 'string' && part.thought !== true, noStory());
      return part.text;
    }).join('');
  }

  // Unwrap only recognized text fields. Never inspect arbitrary nested data
  // as if it were an instruction, a tool result or a chosen publication.
  function envelope(obj) {
    if (own(obj, 'choices')) {
      check(Array.isArray(obj.choices) && obj.choices.length === 1, ambiguous());
      const choice = obj.choices[0];
      check(object(choice) && (!choice.finish_reason || choice.finish_reason === 'stop'), badJSON());
      if (object(choice.message)) {
        check(!choice.message.tool_calls && !choice.message.function_call && !choice.message.refusal, noStory());
        return content(choice.message.content);
      }
      return content(choice.text);
    }
    if (own(obj, 'candidates')) {
      check(Array.isArray(obj.candidates) && obj.candidates.length === 1, ambiguous());
      const candidate = obj.candidates[0];
      check(object(candidate) && (!candidate.finishReason || candidate.finishReason === 'STOP'), badJSON());
      return content(candidate.content?.parts);
    }
    if (own(obj,'content') && (Array.isArray(obj.content) || obj.role === 'assistant')) {
      check(!obj.stop_reason || ['end_turn','stop_sequence'].includes(obj.stop_reason), badJSON());
      return content(obj.content);
    }
    if (own(obj,'output_text')) return content(obj.output_text);
    if (Array.isArray(obj.output)) {
      const messages = obj.output.filter(item => item?.type === 'message');
      check(messages.length === 1 && obj.output.every(item => ['reasoning','message'].includes(item?.type)), ambiguous());
      return content(messages[0].content);
    }
    return null;
  }

  function fields(obj, map, name, warnings) {
    check(object(obj), name+t(' 需要 JSON 对象。', " must be a JSON object."));
    const result = {};
    for (const [raw, value] of Object.entries(obj)) {
      const key = map.get(keyOf(raw));
      check(key, name+t(' 含不支持的字段。请仅保留规定字段。', " contains unsupported fields. Keep only the specified fields."));
      check(!own(result,key), ambiguous());
      if (raw !== key) warnings.set('已将别名转换为标准字段，请核对。', "Field aliases were normalized. Check the result.");
      result[key] = value;
    }
    return result;
  }

  function text(value, field, size) {
    check(typeof value === 'string' && value.trim() && Array.from(value).length <= size &&
          !/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\uD800-\uDFFF\uFFFE\uFFFF]/u.test(value),
          field+t(' 缺失、为空或超过长度限制。', " is missing, empty or too long."));
    check(!/(?:\bBearer\s+[a-z0-9._-]{12,}|\bsk-[a-z0-9_-]{20,}|\bgh[pousr]_[a-z0-9]{20,}|-----BEGIN [^-]*PRIVATE KEY-----)/i.test(value),sensitive());
  }

  function url(value, field, https=false) {
    text(value, field, 4096);
    let u;
    try { u = new URL(value); } catch { throw Error(field+t(' 链接格式错误。', " contains an invalid URL.")); }
    check(/^https?:\/\/[^/?#@%]+(?:[/?#]|$)/i.test(value) && !/[\s\\<>"']/.test(value) &&
          u.port !== '0' && (!https || u.protocol === 'https:'), field+t(' 需要不含登录信息的公开网址。', " needs a public URL without credentials."));
    for (const key of u.searchParams.keys()) check(!secret.test(keyOf(key)), sensitive());
    check(!/[#&?](?:access_token|api_key|token|password|secret)=/i.test(u.hash),sensitive());
    return u;
  }

  function day(s) {
    check(typeof s === 'string' && /^\d{4}-\d\d-\d\d$/.test(s) && !s.startsWith('0000') &&
      Number.isFinite(Date.parse(s)) && new Date(s).toISOString().startsWith(s), t('日期缺失或无效。请使用 YYYY-MM-DD。', "Missing or invalid date. Use YYYY-MM-DD."));
  }

  function publication(raw, warnings) {
    const p = fields(raw, paper, 'paper', warnings);
    text(p.name,'name',120); text(p.byline,'byline',120); text(p.description,'description',512);
    if (own(p,'language')) check(['zh-CN','en'].includes(p.language),
      t('paper.language 只支持 zh-CN 或 en。', 'paper.language must be zh-CN or en.'));
    url(p.baseUrl,'baseUrl');
    check(/^https?:\/\/[^/?#]+(?:\/[a-z0-9_.-]+)*\/?$/i.test(p.baseUrl) &&
          !/\/\.{1,2}(?:\/|$)/.test(p.baseUrl), t('baseUrl 需使用整洁的站点根地址。', "Use a clean site root URL for baseUrl."));
    const defaults = {style:'paper',accent:'#006b60',theme:'default',modules:[],support:null};
    const added = [];
    for (const key of Object.keys(defaults)) {
      if (!own(p,key)) { p[key]=defaults[key]; added.push(key); }
    }
    if (added.length) warnings.set('已补充默认值 '+added.join('、')+'，请核对。', 'Please check these defaults for '+added.join(', ')+'.');
    const id = value => typeof value === 'string' && /^[a-z][a-z0-9-]{0,39}$/.test(value);
    check(['paper','mint','night'].includes(p.style) && typeof p.accent==='string' &&
          /^#[a-f0-9]{6}$/i.test(p.accent) && id(p.theme), t('配色或版式无效。', "Invalid palette or layout."));
    check(Array.isArray(p.modules) && p.modules.length <= 12 && p.modules.every(id) &&
          new Set(p.modules).size === p.modules.length, t('modules 需为不含重复项的模块列表。', "modules must be a list of unique module names."));
    if (p.support !== null) {
      p.support = fields(p.support,support,'support',warnings);
      text(p.support.label,'support.label',60); url(p.support.url,'support.url',true);
    }
    return p;
  }

  function edition(raw, warnings) {
    const i = fields(raw,issue,'issue',warnings);
    day(i.date);
    check(Array.isArray(i.articles)&&i.articles.length>=1&&i.articles.length<=100,t('每期需有 1–100 篇文章。', "Include 1–100 stories in each issue."));
    const links = new Set();
    const comparable = s => s.normalize('NFKC').toLowerCase().trim().replace(/\s+/g,' ');
    i.articles = i.articles.map((entry,n)=>{
      const label = t('第 ', "Story ")+(n+1)+t(' 篇', "");
      const a = fields(entry,article,label,warnings);
      for (const [key,max] of Object.entries({title:512,source:120,section:120,summary:20000,whyRead:4000})) {
        text(a[key],label+' '+key,max);
      }
      day(a.date);
      check(a.date<=i.date,label+t('来源日期晚于出刊日。', " has a source date after the issue date."));
      const u = url(a.url,label+' url');
      url(a.sourceUrl,label+' sourceUrl');
      u.hash='';
      for (const key of [...u.searchParams.keys()]) if (/^(utm_.*|gclid|fbclid)$/i.test(key)) u.searchParams.delete(key);
      u.searchParams.sort();
      check(!links.has(u.href), label+t('原文重复。', " repeats a source article."));
      links.add(u.href);
      check(![a.title,a.summary].map(comparable).includes(comparable(a.whyRead)),label+t('需要独立推荐理由。', " needs a distinct reason to read."));
      if (own(a,'note')) {
        a.note=fields(a.note,note,'note',warnings);
        text(a.note.title,'note.title',120); text(a.note.text,'note.text',20000);
      }
      if (own(a,'image')) {
        a.image=fields(a.image,image,'image',warnings);
        for (const key of ['alt','credit','license']) text(a.image[key],'image.'+key,512);
        for (const key of ['url','page']) url(a.image[key],'image.'+key,true);
      }
      return a;
    });
    return i;
  }

  function collect(text, depth, warnings, found) {
    check(depth <= 3 && typeof text === 'string' && text.length <= maxLength,badJSON());
    const clean = text.trim();
    const stripped = clean.replace(/^(?:```|~~~)(?:json|application\/json)?\s*/i,'')
                          .replace(/(?:```|~~~)$/,'').trim();
    check(!/^\[\s*[\[{]/.test(stripped), t('请提供完整的 JSON 对象，不能只粘贴数组。', "Provide a complete JSON object instead of just an array."));
    const blocks = objects(clean);
    function add(kind,value) {
      check(!own(found,kind),ambiguous());
      found[kind] = kind === 'paper' ? publication(value,warnings) : edition(value,warnings);
    }
    for (const block of blocks) {
      const keys = Object.keys(block).map(keyOf);
      const envelopes = ['choices','candidates','content','output_text','output'].filter(k=>own(block,k));
      check(envelopes.length <= 1,ambiguous());
      if (keys.some(k=>packet.has(k))) {
        const pair = fields(block,packet,'press.json',warnings);
        check(own(pair,'paper')&&own(pair,'issue'),t('press.json 必须同时包含 paper 和 issue。', "press.json must contain both paper and issue."));
        add('paper',pair.paper);
        add('issue',pair.issue);
      } else if (keys.some(k=>issue.get(k)==='articles')) {
        add('issue',block);
      } else if (keys.some(k=>['baseUrl','byline','name'].includes(paper.get(k)))) {
        add('paper',block);
      } else {
        const reply = envelope(block);
        if (reply !== null) {
          warnings.set('已提取 AI 接口的文本回答。', "Extracted the text from the AI response.");
          collect(reply,depth+1,warnings,found);
        } else {
          check(blocks.length>1, noStory());
          warnings.set('已略过与报纸无关的 JSON，未导入附加数据。', "Skipped unrelated JSON data.");
        }
      }
    }
    if (blocks.length>1) warnings.set('检测到多个 JSON 块，请核对导入结果。', "Several JSON blocks found. Check what was imported.");
  }

  function parse(input, labels) {
    const found={}, warnings=new Map();
    try { collect(input,0,warnings,found); }
    catch(e) {
      if (e instanceof SyntaxError || e instanceof TypeError || e instanceof RangeError) throw Error(badJSON());
      throw e;
    }
    check(found.paper||found.issue,noStory());
    if (labels) labels.push(...warnings);
    return {value:found.paper&&found.issue?found:found.paper||found.issue,
      warnings:[...warnings].map(([zh,en])=>t(zh,en))};
  }

  function repair(errorText) {
    // Never send back raw errors or excerpts. Choose a fixed diagnostic from a small vocabulary.
    const msg=String(errorText||'');
    const reason = /凭据|密钥|登录信息|credentials/i.test(msg)?t('重点去除账号、密钥、令牌和私密链接。', "Remove account details, credentials, tokens and private links."):
      /日期|date/.test(msg)?t('请核对真实日期，原文日期不能晚于出刊日。', "Verify the dates. The source date cannot be later than the issue date."):
      /地址|链接|url/i.test(msg)?t('请检查原文链接、来源主页和站点地址。', "Check article URLs, source homepages and the site URL."):
      /重复|多份|repeat|duplicate|multiple/i.test(msg)?t('只保留一份明确版本，删除重复键和重复原文。', "Keep one draft and remove duplicate keys and stories."):
      t('请检查 JSON 完整性、字段、类型和必填内容。', "Check JSON syntax, field names, types and required values.");
    return [
      t('请在本对话中修正上一份 Curiosity Press 稿件。', "Please correct the last Curiosity Press draft in this chat. ")+reason,
      t('只返回一个合法的 JSON 对象，字段名使用双引号，不要注释或附带解释。顶层仅含 paper 和 issue。', "Return a single valid JSON object with double-quoted keys, no comments or explanations, and only paper and issue at the top level."),
      t('paper 包含 name、byline、description、baseUrl、style、accent、theme、modules、support。style 选 paper、mint、night，accent 为 # 加六位十六进制色值，theme 选 default 或 folio，modules 为数组，support 默认 null。保留 paper.language（en 或 zh-CN）。', "paper must include name, byline, description, baseUrl, style (paper, mint or night), accent (# followed by six hex digits), theme (default or folio), modules (array), support (default null). Preserve paper.language (en or zh-CN). Use en for an English paper."),
      t('issue 包含 date 和 articles。每期 1–100 篇，每篇含 title、url、date、source、sourceUrl、section、summary、whyRead。推荐理由单独写。所有日期使用 YYYY-MM-DD。原文链接和来源主页均需为可公开的 HTTP(S) 网址。', "issue contains date and articles. Return 1–100 stories with title, url, date, source, sourceUrl, section, summary and a distinct whyRead. Use YYYY-MM-DD dates and public HTTP(S) article and source links."),
      t('有笔记时保留 note 的 title、text。有已获授权的图片时保留 image 的 url、alt、credit、license、page，图片地址和出处均使用 HTTPS。', "Keep note.title and note.text if provided. Only keep authorized images, with image.url, alt, credit, license and page. Use HTTPS for both image links."),
      t('保留已核实的事实，不猜测缺失的来源、日期或链接。证据不足时请先问我补充，禁止添加任何凭据或私密信息。', "Keep verified facts. Ask for missing evidence. Never invent sources, dates or links. Omit credentials and private details.")
    ].join('\n');
  }
  scope.PressIntake=Object.freeze({parse,repair});
})(typeof window !== 'undefined' ? window : globalThis);
