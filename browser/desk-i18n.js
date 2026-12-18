// Bind only the text and attributes in the original desk template. Never scan
// imported articles or replace text inside user input when switching languages.
const deskEnglish = {
  "Curiosity Press · 开源 AI 个人日报与周报编辑台": "Curiosity Press · Open-source AI newspaper editor",
  "Curiosity Press · 创建我的日报网站": "Curiosity Press · Create your newspaper",
  "打开稿件 ↗": "Open draft ↗",
  "创建报纸": "Create a newspaper",
  "定制日报": "Customize",
  "审稿预览": "Review",
  "获取网址": "Publish",
  "你想办一份怎样的日报？": "What would you like to read every day?",
  "说说你是谁、关心什么、常看哪些来源、怎么选稿。把要求发给你常用的 AI，粘回回答就能看到自己的网站。": "Tell your AI about your interests, trusted sources and editorial choices. Paste its reply here to see your newspaper.",
  "用一段话定制": "Describe your paper",
  "用示例改一改": "Try an example",
  "我是一名景观设计师，对海岸生态感兴趣。日报叫《城市与海》，分城市设计、海岸生态两栏。从观鸟站周报和设计师日志选 5 篇，附原文和推荐理由。": "I'm a landscape designer interested in coastal ecology. Call my paper “City & Sea”. Pick five stories from bird observatory bulletins and design journals for two sections, Urban Design and Coastal Ecology. Include original links and explain why each story matters.",
  "选择报纸配色": "Choose a color palette",
  "纸色": "Paper",
  "薄荷": "Mint",
  "夜读": "Night",
  "试看版面 ↗": "Preview layout ↗",
  "附上已导入的报纸设置和上期原文链接，续编一期": "Include the imported settings and previous source links to prepare the next issue",
  "复制要求，发给我的 AI →": "Copy prompt for my AI →",
  "已有回答，直接粘贴": "Paste an AI reply",
  "身份选填。你决定把哪些内容发给 AI。本页不自动上传或保存稿件。": "Your background is optional. Choose what to share with your AI. This desk never automatically uploads or saves drafts.",
  "想每天只审稿？设置私人编辑部 ↗": "Prefer daily drafts ready for review? Set up a private newsroom ↗",
  "查看完整指令": "View full prompt",
  "完整指令": "Full prompt",
  "下次继续用这份偏好": "Reuse these preferences",
  "偏好单独存成私人文本，不会写入网站。下次可打开上期 press.json，再读取偏好。请勿将私人文件上传至公开仓库。": "Download preferences as a private text file. They stay out of the newspaper. Next time, open your previous press.json and load these preferences. Keep private files out of public repositories.",
  "保存偏好": "Save preferences",
  "读取偏好": "Load preferences",
  "虚构样刊": "Fictional sample",
  "版面预览": "Layout preview",
  "虚构样稿 · 02 篇": "Sample · 2 stories",
  "潮汐观察报": "The Tidal Observer",
  "潮水退去，台阶留下了什么？": "What the tide left on the steps",
  "沿堤走一圈，记下青苔在石缝里长到的高度。一张手绘潮线图从这里开始。": "A walk along the seawall reveals a line of moss in the cracks. A hand-drawn tide chart starts here.",
  "写「日报叫《…》」换刊名": "Rename with Call my paper “…”",
  "用样稿练习改稿 →": "Edit the sample →",
  "← 返回定制": "← Customize",
  "粘贴 AI 的回答": "Paste your AI’s reply",
  "要求已复制。打开你平常使用的 AI 对话，粘贴并发送，再把完整回答复制回来。": "Prompt copied. Send it in your usual AI chat, then bring the complete reply back here.",
  "粘贴完整回答，保留说明和代码框也可以。": "Paste the entire reply, including any commentary or code fences.",
  "AI 的完整回答": "Complete AI reply",
  "在这里粘贴回答…": "Paste your reply here…",
  "沿用原刊的刊名、署名、版式和其他设置，仅替换期次与文章": "Keep the previous name, byline, layout and settings. Replace only the issue and its stories.",
  "生成我的日报网站 →": "Build my newspaper →",
  "打开稿件文件": "Open draft file",
  "已保留原稿。把下面的指令发回原对话，再粘贴修正版。": "Your draft is intact. Send this correction prompt in the same chat, then paste the revised reply here.",
  "修正指令": "Correction prompt",
  "复制修正指令": "Copy correction prompt",
  "如何拿到稿件？": "Where do I get a draft?",
  "回到「定制日报」，写下想法，点「复制要求，发给我的 AI」。": "Go to Customize, describe your paper and click “Copy prompt for my AI”.",
  "在自己的 AI 对话中发送。若它无法联网，请给它你有权使用的原文、日期和链接。": "Send the prompt to your AI. If it cannot browse, provide original material you have permission to use, plus links and dates.",
  "把它的完整回答粘贴到这里。遇到格式错误，可以把错误提示发给 AI 请它重写。": "Paste the full reply here. If a field needs fixing, send the correction prompt back to your AI.",
  "先用虚构样刊试试 →": "Try a fictional issue →",
  "审稿预览   /   02": "Review / 02",
  "预览网站": "Preview site",
  "获取网址 →": "Publish →",
  "改刊名和风格": "Edit name and style",
  "换一份稿件": "Replace draft",
  "保存可编辑稿": "Save editable draft",
  "这是虚构样稿。请用自己的稿件替换后再正式发布。": "Fictional sample. Replace these stories with your own before publishing.",
  "· 请核对事实、日期、推荐理由和授权。勾选仅供本次自查，移除不宜公开的稿件。下载不会发布。": "· Check facts, dates, reasons to read and permissions. Check marks are private to this session. Remove anything you cannot share. Downloading keeps the files on your device.",
  "复制复核指令": "Copy review prompt",
  "请 AI 再核对一次": "Ask your AI for another review",
  "将这段指令发回原对话。它只针对 AI 上次的稿件，手动修改请先下载保存。点「换一份稿件」粘贴新回答，可勾选沿用原刊设置。": "Send this to the original chat to review the last AI response. Save any manual edits first. Use “Replace draft” to paste the revision and choose whether to keep the existing settings.",
  "复核指令": "Review prompt",
  "请做一次独立复核，只用本对话最初给的材料和办报要求，逐句核对你上一版稿件。原文没说的事一律保持未知，不可从缺少肯定推成否定。例如只说“两晚”，连续与否都未知。发布日期不能当作事件日期。保留数字、未测量的限制和原始链接，不从相关性推因果。逐字保留读者明确指定的刊名和署名。推荐理由给出安全、可实践的观察或问题，建议不要混进事实。只返回修订后的完整 Curiosity Press JSON，不要改变字段结构。原材料不足时请先向我索取，不要猜测。": "Review the previous draft sentence by sentence against the original sources and my editorial brief. Treat missing evidence as unknown. For instance, “two nights” leaves open whether they were consecutive. Separate publication dates from event dates. Preserve numbers, limitations, unmeasured factors and original links. Avoid causal claims based on correlation alone. Keep my exact publication name and byline. Give a specific, safe question or observation for each recommendation. Separate suggestions from facts. Return only the complete corrected Curiosity Press JSON with the same fields and language. Ask for any missing evidence before proceeding.",
  "＋ 增加一篇": "+ Add a story",
  "定制我的日报": "Customize my paper",
  "报纸名称": "Newspaper name",
  "署名": "Byline",
  "出刊日期": "Issue date",
  "介绍": "Description",
  "版式": "Layout",
  "经典": "Classic",
  "配色": "Palette",
  "报纸": "Paper",
  "强调色": "Accent",
  "焦点": "Spotlight",
  "阅读清单": "Reading list",
  "可选 · 赞助或订阅链接": "Optional sponsorship or subscription",
  "链接文字": "Link label",
  "支持我们": "Support us",
  "HTTPS 网址": "HTTPS URL",
  "已有网址，生成订阅和站点地图": "Use an existing URL for feeds and sitemap",
  "发布根地址": "Public site URL",
  "首次建站可跳过。使用真实站址时，完整 ZIP 包含 RSS 和站点地图。": "Skip this for a new site. With a real site URL, the full ZIP includes RSS and a sitemap.",
  "下载单期网站 ZIP ↓": "Download single-issue ZIP ↓",
  "预览修改": "Preview changes",
  "本地预览": "Local preview",
  "打开本期网站 ↗": "Open this issue ↗",
  "下载网站 ZIP ↓": "Download website ZIP ↓",
  "分开下载，保留多期归档": "Download settings and issues separately",
  "paper.json 保存报纸设置。每期另存为一个日期文件，放进 issues/ 目录。": "Keep your settings in paper.json and each issue in its own dated file under issues/.",
  "下载报纸设置": "Download settings",
  "下载本期文章": "Download issue",
  "让别人读到你的日报": "Share your newspaper",
  "← 返回审稿": "← Back to review",
  "1　下载网站": "1　Download your site",
  "先做我的日报 →": "Create my paper →",
  "已有网站 ZIP？直接看下一步。": "Already have a website ZIP? Go to the next step.",
  "检查原文、署名和授权。下载只会保存到本机。": "Check sources, credits and permissions. The download stays on your device.",
  "2　上传到自己的账号": "2　Upload to your account",
  "打开 Cloudflare Pages ↗": "Open Cloudflare Pages ↗",
  "并登录。点": "and sign in. Choose ",
  "。起个站名，拖入刚下载的 ZIP。": ". Name the site and drag in your ZIP.",
  "3　分享网址": "3　Share the URL",
  "确认可以公开，再点": "When ready to go public, choose ",
  "。打开以": ". Open the address ending in ",
  "结尾的网址，核对日期和头条，把这个网址发给读者。": ", check the date and lead story, then share the URL.",
  "网页编辑台一次发布一期，同址更新会替换上期。": "Publishing another single issue at the same URL replaces the previous one. ",
  "查看上传说明 ↗": "Upload instructions ↗",
  "打算每天出刊，保留往期？": "Want to publish daily and keep past issues?",
  "在": "In the ",
  "私人编辑部": "private newsroom",
  "首次绑定个人网站，配置定时备稿，以后审好就能确认发布。": ", connect your site once, schedule drafts, then review and approve each issue.",
  "用 GitHub Pages 发布多期，或上传已有的 press.json": "Publish multiple issues with GitHub Pages or upload an existing press.json",
  "已有副本，生成上传链接和读者网址 ↓": "Already have a fork? Get links for uploading and reading ↓",
  "下载本期 press.json ↓": "Download press.json ↓",
  "第一次，准备自己的站点": "Set up your site once",
  "创建我的副本 ↗": "Create my fork ↗",
  "。选自己的账号，保留仓库名": ". Choose your own account, keep the repository name ",
  "，点": " and click ",
  "。后面都在自己的副本里操作。": ". Continue in your own fork.",
  "打开": "Open ",
  "，按提示启用工作流。再到": " and enable workflows if prompted. Under ",
  "，将": ", set ",
  "设为": " to ",
  "每期，上传一份定稿": "Upload one approved issue at a time",
  "回到副本首页，点": "From your fork, choose ",
  "。只上传名为": ". Upload only the approved ",
  "的定稿，放在": " file at the root of ",
  "最外层，与 README.md 同级。检查后提交到": ", next to README.md. Check the file, then commit to ",
  "。提交会公开内容并启动部署。": ". This makes your issue public and starts deployment.",
  "打开本次运行。等": ", open this run. When ",
  "成功后，点": " succeeds, click ",
  "。确认刊名、日期和文章后，把打开的网址分享给读者。": ". Verify the name, date and stories before sharing the URL.",
  "下期用新日期和新稿件，仍上传同名文件。网站会保留已发布的往期。请勿上传项目 ZIP、个人设置、私人备份或密钥。": "Next time, upload the same filename with new stories and a new date. Prior issues stay on the site. Never upload the project ZIP, private preferences, backups or credentials.",
  "MY PRESS   /   快捷入口": "MY PRESS / Shortcuts",
  "生成我的发布链接": "Get publishing links",
  "你的 GitHub 用户名": "GitHub username",
  "填写账号名，无需密码": "Username only, no password",
  "仅在浏览器里拼出链接，不登录、不上传，也不检查站点是否已经上线。": "Your browser builds the links locally. It does not sign in, upload or check whether the site is live.",
  "读者网址": "Reader URL",
  "https://你的用户名.github.io/curiosity-press/": "https://username.github.io/curiosity-press/",
  "适用于默认仓库名和域名。发布成功后，以 Visit site 打开的网址为准。": "For the default repository name and domain. After deployment, use the address shown by Visit site.",
  "我在用私人编辑部": "I use a private newsroom",
  "已绑定个人副本？在「今日审稿」预览后点「确认并公开发布」，再次确认，等校验通过后点「打开线上站点」。无需手动上传。": "Already connected a personal fork? Preview the issue in your newsroom, confirm public release twice and open the verified site. No manual upload is needed.",
  "只在本机归档？从「历史归档」下载最新一期 press.json，按本页步骤发布这一期。未上传的旧刊不会自动带上。": "Archiving locally? Download the latest press.json from your archive and follow these instructions. Earlier local issues remain private.",
  "还没有 press.json，或网址打不开？": "Missing press.json or having trouble opening your site?",
  "用「已有回答，直接粘贴」载入 AI 回答，审稿后点「保存可编辑稿」。如果本机文件名多了 (1)，上传前请改回原名。": "Use “Paste an AI reply”, review the stories, then click “Save editable draft”. Remove any extra suffix such as (1) from the filename before uploading.",
  "查看完整发布指南和排查方法 ↗": "Publishing guide and troubleshooting ↗",
  "单期试读": "Single-issue preview",
  "手机视图": "Phone view",
  "虚构样稿 · 仅试版": "Fictional sample · Preview only",
  "下载 ZIP": "Download ZIP",
  "单期网站预览": "Website preview",
  "翻阅多期样报 ↗": "Read the full sample archive ↗",
  "下载离线编辑台": "Download the offline desk",
  "。": ".",
  "报纸语言": "Newspaper language",
  "报纸语言决定读者网站的按钮和栏目提示。导入的文章内容保持原样。": "This sets the reader site’s controls and labels. Imported stories keep their original text.",
  "简体中文": "Simplified Chinese"
};
function deskLanguage() {
  const requested = new URL(location.href).searchParams.get('lang');
  if (requested === 'en' || requested === 'zh-CN') return requested;
  try { if (localStorage.getItem('curiosity.language') === 'en') return 'en'; }
  catch { /* Storage is optional, including for local files. */ }
  return 'zh-CN';
}
let uiLanguage = document.documentElement ? deskLanguage() : 'zh-CN';
const tr = (zh, en) => uiLanguage === 'en' ? en : zh;
function deskTemplate() {
  if (!document.documentElement) return () => {};
  const bindings = [];
  function bind(raw, set) {
    const key = raw.trim();
    if (Object.hasOwn(deskEnglish, key)) {
      const en = raw.replace(key, () => deskEnglish[key]).replace(/^ +([,.])/, '$1');
      bindings.push(() => set(tr(raw, en)));
    }
  }
  const walker = document.createTreeWalker(document, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.parentElement?.closest('script,style,svg')) bind(node.data, value => node.data = value);
  }
  for (const name of ['aria-label', 'title', 'placeholder']) {
    document.querySelectorAll('['+name+']').forEach(el => {
      bind(el.getAttribute(name), value => el.setAttribute(name, value));
    });
  }
  for (const a of document.querySelectorAll('a[href]')) {
    const base = a.getAttribute('href');
    if (base.endsWith('#私人编辑部')) bindings.push(() => a.href = tr(base, base.replace('#私人编辑部','#private-newsroom')));
    if (base.endsWith('/sample/')) bindings.push(() => a.href = tr(base, base+'en/archive/'));
    if (base.endsWith('/docs/PUBLISH.md')) bindings.push(() =>
      a.href = tr(base, base.replace('PUBLISH.md', 'EN.md#manually-maintain-an-archive-on-github-pages')));
  }
  return () => {
    document.documentElement.lang = uiLanguage;
    for (const set of bindings) set();
    document.getElementById('switchLanguage').textContent = tr('English', '中文');
    document.getElementById('switchLanguage').lang = tr('en', 'zh-CN');
  };
}
const localizeTemplate = deskTemplate();
localizeTemplate();
