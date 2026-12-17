/* Optional Playwright integration test. Each synthetic paper gets a fresh private home. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const readline = require('node:readline');
const {spawn, execFileSync} = require('node:child_process');
const {chromium} = require('playwright');

const root = path.resolve(__dirname, '..');
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'press-newsroom-'));
const pictures = process.env.PRESS_SHOTS;
const env = {HOME:scratch, TMPDIR:scratch, PATH:process.env.PATH, PYTHONUTF8:'1', PYTHONPATH:root};
const run = {cwd:scratch, env};
const args = home => ['-B','-u','-m','curiosity.newsroom','--home',home];
const sample = JSON.parse(fs.readFileSync(path.join(root,'examples','press.json'),'utf8'));
function cli(home, ...cmd) {
  return JSON.parse(execFileSync('python3',[...args(home), ...cmd],run));
}

async function withService(home, fn) {
  const proc = spawn('python3', args(home), {...run, stdio:['ignore','pipe','ignore']});
  const lines = readline.createInterface({input:proc.stdout});
  let timer;
  try {
    const url = await new Promise((resolve,reject)=>{
      timer=setTimeout(()=>reject(Error('Newsroom startup timed out')),10000);
      lines.on('line',line=>{
        if (/^http:\/\/127\.0\.0\.1:\d+\/[\w-]+\/$/.test(line)) resolve(line);
      });
      proc.on('error',reject);
      proc.on('exit',()=>reject(Error('Newsroom exited unexpectedly')));
    });
    await fn(url);
  } finally {
    clearTimeout(timer);
    lines.close();
    if(proc.exitCode===null&&proc.signalCode===null){
      const stopped=new Promise(resolve=>proc.once('exit',resolve));
      proc.kill('SIGTERM');
      await stopped;
    }
  }
}

async function width(page) {
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
  assert.ok(overflow<=1,'unexpected horizontal overflow: '+overflow+'px');
}
async function capture(page,name) {
  await width(page);
  if(!pictures)return;
  fs.mkdirSync(pictures,{recursive:true});
  await page.evaluate(()=>window.scrollTo(0,0));
  // Transient success toasts can obscure an entire paragraph on small displays.
  await page.screenshot({path:path.join(pictures,name+'-'+page.viewportSize().width+'.png'),fullPage:true,
    style:'#message {visibility:hidden}'});
}
async function save(page,selector,folder){
  const [download]=await Promise.all([page.waitForEvent('download'),page.click(selector)]);
  const dest=path.join(folder,path.basename(download.suggestedFilename()));
  await download.saveAs(dest);
  return dest;
}
const guide='https://montaneh.github.io/curiosity-press/#github';
async function downloadEdition(page,home,section,id){
  const link=page.locator(section+' #'+id);
  assert.equal(await link.textContent(),'下载最新一期 press.json');
  const url=await link.getAttribute('href');
  assert.ok(url.startsWith(page.url()+'edition/'));
  assert.match(url.slice(page.url().length),/^edition\/[a-f0-9]{64}\/press\.json$/);
  const wizard=page.locator(section).getByRole('link',{name:'用 GitHub 发布这期 ↗'});
  assert.equal(await wizard.getAttribute('href'),guide);
  assert.match(await wizard.getAttribute('rel'),/noreferrer/);
  const file=await save(page,'#'+id,home);
  assert.equal(path.basename(file),'press.json');
  return JSON.parse(fs.readFileSync(file,'utf8'));
}
async function localState(page){
  const response=await page.request.get(new URL('api/state',page.url()).href,{
    headers:{'X-Press-Desk':'1','Accept-Language':await page.getAttribute('html','lang')}});
  return response.json();
}
// Check the public-target UI with synthetic responses only. Never bind, push or follow links.
async function boundView(page,pending){
  const target='synthetic-editor/curiosity-press';
  const released=await localState(page);
  let mock;
  await page.route('**/api/state',route=>route.fulfill({json:mock}));
  for(const status of ['pending','unsent','sent','verified']){
    mock={...(status==='pending'?pending:released),target,status};
    await page.reload();
    const area=page.locator(status==='pending'?'#destination':'#result');
    await area.getByText('读者网址',{exact:true}).waitFor();
    assert.equal(await area.getByText('查看 Actions 状态 ↗').getAttribute('href'),'https://github.com/'+target+'/actions');
    const reader='https://synthetic-editor.github.io/curiosity-press/';
    assert.equal(await area.getByText(reader).getAttribute('href'),reader);
    assert.equal(await page.locator('a[href$="/press.json"], a[href="'+guide+'"]').count(),0);
    if(status==='sent')assert.match(await area.textContent(),/尚未通过线上校验/);
    if(status==='verified')assert.match(await area.textContent(),/已核对线上版本/);
    await width(page);
  }
  await page.click('[data-page=settings]');
  await page.click('#modify');
  await page.click('#examine');
  await page.locator('#approval').waitFor();
  assert.ok(await page.isHidden('#binding'));
  assert.ok((await page.textContent('#bound')).includes(target));
}
async function preview(page,headline){
  const [proof]=await Promise.all([page.context().waitForEvent('page'),page.click('#proofLink')]);
  await proof.locator('main').waitFor();
  assert.ok((await proof.locator('main').textContent()).includes(headline));
  await width(proof);
  await proof.close();
}
async function approve(page){
  await page.click('#approve');
  await page.locator('#sheet[open]').waitFor();
  assert.match(await page.textContent('#question'),/本机/);
  await page.click('#yes');
  await page.locator('#result h2').waitFor();
  await page.getByRole('button',{name:'校验本机版本'}).click();
  await page.locator('#progress',{hasText:'已校验'}).waitFor();
}
const marker='SYNTHETIC-READING-275';
const privateNote='下次去看拍摄角度和木板的夹角。\n'+marker;
async function reading(page,headline){
  const results=page.locator('#readingResults');
  const story=results.locator('details',{hasText:headline});
  const field=story.getByRole('textbox');
  await page.click('#reading > summary');
  await story.locator('summary').waitFor();
  await page.fill('#findText','旧码头 拼缝');
  await page.press('#findText','Enter');
  await results.getByText('共 1 篇',{exact:true}).waitFor();
  await story.locator('summary').click();
  assert.equal(await field.inputValue(),'');
  await field.fill(privateNote);
  await page.fill('#findText',marker);
  await page.click('#findStories');
  await page.locator('#message',{hasText:'请先保存或撤销'}).waitFor();
  assert.equal(await field.inputValue(),privateNote);
  await story.getByText('保存笔记').click();
  await page.locator('#message',{hasText:'已保存到本机'}).waitFor();
  await field.fill('撤销测试');
  await story.getByText('撤销编辑').click();
  assert.equal(await field.inputValue(),privateNote);

  await page.reload();
  await page.click('[data-page=history]');
  await page.click('#reading > summary');
  await story.locator('summary').waitFor();
  await page.fill('#findText',marker.toLowerCase());
  await page.click('#findStories');
  await results.getByText('共 1 篇',{exact:true}).waitFor();
  await story.locator('summary').click();
  assert.equal(await field.inputValue(),privateNote);
  await capture(page,'reading');
  const [article]=await Promise.all([page.context().waitForEvent('page'),story.getByRole('link').click()]);
  const content=await article.locator('main').textContent();
  assert.ok(content.includes(headline)&&!content.includes(marker));
  await width(article);
  await article.close();

  await page.fill('#findText','没有这种木板');
  await page.click('#findStories');
  await results.getByText('共 0 篇',{exact:true}).waitFor();
  await page.fill('#findText','');
  await page.check('#onlyNotes');
  await page.click('#findStories');
  await results.getByText('共 1 篇',{exact:true}).waitFor();
  assert.equal(await results.locator('summary').textContent(),headline);
  await width(page);
}
async function demo(page,home){
  await capture(page,'welcome');
  await page.click('#demo');
  await page.locator('#queue').waitFor();
  await capture(page,'draft');
  assert.equal(await page.locator('#coverage li').count(),sample.issue.articles.length);
  assert.ok(await page.isHidden('#revision'));
  const rows=page.locator('#articles article');
  await rows.nth(1).getByText('设为头条').click();
  const first=rows.first(), edited='旧码头观察 · 木板的方向';
  await first.getByText('编辑',{exact:true}).click();
  await first.getByLabel('标题').fill(edited);
  await first.getByLabel('摘要').fill('观察员沿着步道查看雨后木板拼缝中的积水。');
  await first.getByLabel('推荐理由').fill('找出铺设方向发生变化的位置，对照同一阵雨后的水痕。');
  assert.ok(await page.isDisabled('#approve'));
  assert.ok(await page.isHidden('#proofLink'));
  await rows.last().getByText('移除',{exact:true}).click();
  await page.click('#yes');
  assert.equal(await rows.count(),sample.issue.articles.length-1);
  await page.click('#save');
  await page.locator('#approve:enabled').waitFor();
  await page.reload();
  await page.locator('#queue').waitFor();
  assert.equal(await first.locator('h3').textContent(),edited);
  await preview(page,edited);
  await approve(page);
  assert.equal(await page.locator('a[href$="/press.json"], a[href="'+guide+'"]').count(),0);
  await page.click('[data-page=history]');
  await capture(page,'archive');
  assert.equal(await page.locator('#past .sub').count(),2);
  await reading(page,edited);
  const backup=JSON.parse(fs.readFileSync(await save(page,'a[download][href$="backup.json"]',home),'utf8'));
  assert.equal(backup.history.length,2);
  assert.equal(backup.history.at(-1).articles[0].title,edited);
  assert.equal(backup.history.at(-1).articles.length,sample.issue.articles.length-1);
  assert.deepEqual(backup.notes,{[backup.history.at(-1).articles[0].url]:privateNote});
  assert.ok(!JSON.stringify(backup.history).includes(marker));
  assert.ok(!JSON.stringify(cli(home,'brief')).includes(marker));
  const site=await save(page,'a[download][href$="site.zip"]',home);
  execFileSync('python3',['-B','-c',[
    'import sys, zipfile',
    'with zipfile.ZipFile(sys.argv[1]) as z:',
    '    assert z.testzip() is None',
    '    assert {"index.html","archive/index.html","rss.xml","atom.xml"} <= set(z.namelist())',
    '    assert len([f for f in z.namelist() if f.startswith("issues/") and f.endswith("/index.html")]) == 2',
    '    assert sys.argv[2] in z.read("index.html").decode()',
    '    assert not any(f.endswith((".sqlite3", ".json")) for f in z.namelist())',
    '    assert all(sys.argv[3] not in f and sys.argv[3].encode() not in z.read(f) for f in z.namelist())'
  ].join('\n'),site,edited,marker],run);
  await page.click('#resetDemo');
  await page.click('#yes');
  await page.locator('#welcome').waitFor();
  assert.equal(await page.locator('#readingResults textarea').count(),0);
  assert.ok(!await page.isChecked('#onlyNotes'));
  assert.equal(cli(home,'status').status,'idle');
}

async function firstDestination(page){
  const local=page.getByRole('radio',{name:'只在本机试用'});
  const web=page.getByRole('radio',{name:'发布到我的网站'});
  assert.ok(await local.isChecked());
  assert.ok(await page.isHidden('#siteSetup'));
  assert.equal(await page.inputValue('#owner'),'');
  assert.equal(await page.textContent('#store'),'保存到本机');
  await capture(page,'setup-local');
  await web.check();
  assert.ok(await page.isDisabled('#store'));
  assert.equal(await page.getAttribute('#siteSetup a','href'),'https://github.com/montaneh/curiosity-press/fork');
  const links=page.locator('#siteLinks a');
  for(const invalid of ['MONTANEH','somebody/other','-name','a--b','x'.repeat(40)]){
    await page.fill('#owner',invalid);
    assert.ok(await page.isDisabled('#store'));
    assert.ok(await page.isVisible('#ownerError'));
    assert.equal(await links.count(),0);
    assert.equal(await page.textContent('#siteHint'),'');
  }
  await page.fill('#owner','Synthetic-Editor');
  const repo='https://github.com/synthetic-editor/curiosity-press/';
  assert.deepEqual(await links.evaluateAll(items=>items.map(a=>a.href)),[repo+'actions',repo+'settings/pages']);
  for(const a of await page.locator('#siteSetup a').all())assert.match(await a.getAttribute('rel'),/noreferrer/);
  const reader='https://synthetic-editor.github.io/curiosity-press/';
  assert.ok((await page.textContent('#siteHint')).includes(reader));
  await capture(page,'setup-web');
  await page.getByRole('button',{name:'核对发布目标 →'}).click();
  assert.match(await page.textContent('#question'),/synthetic-editor\/curiosity-press/);
  assert.ok((await page.textContent('#detail')).includes(reader));
  await page.click('#no');
  assert.equal((await localState(page)).target,'');
  // The previous username must not bind a site after switching back to local.
  await local.check();
  assert.ok(await page.isHidden('#siteSetup'));
  assert.equal(await links.count(),0);
  assert.equal(await page.textContent('#store'),'保存到本机');
}

async function handoff(page,home){
  const sources=sample.issue.articles.map(a=>({name:a.source,url:a.sourceUrl,section:a.section,format:'manual'}));
  const profile={interests:'海边的城市与人的日常生活',rules:'关注能在现场核对的观察方法。',paper:sample.paper,
    sources,mode:'agent',schedule:'daily',time:'00:00',maxItems:10};
  assert.match(await page.getAttribute('#brief','placeholder'),/我是一名.*感兴趣/s);
  const brief='我是一名社区规划师，对'+profile.interests+'感兴趣。';
  await page.fill('#brief',brief);
  const prompt=await page.inputValue('#prompt');
  for(const text of [brief,'角色','兴趣领域','栏目','公开','真实姓名']){
    assert.ok(prompt.includes(text),'设置指令缺少 '+text);
  }
  await page.click('#goImport');
  await page.fill('#package','```json\n'+JSON.stringify(profile)+'\n```');
  await page.click('#examine');
  assert.equal(await page.locator('#assetPreview article').count(),5);
  await firstDestination(page);
  await page.click('#store');
  await page.locator('#agent').waitFor();
  assert.equal((await localState(page)).target,'');
  assert.match(await page.inputValue('#delegation'),/curiosity\.newsroom brief/);
  await capture(page,'agent');
  await page.click('[data-page=settings]');
  await capture(page,'settings');
  assert.ok(await page.isVisible('#delegate'));
  await page.click('#newBrief');
  await page.fill('#brief','每周日最多三篇');
  const amendment=await page.inputValue('#prompt');
  assert.ok(amendment.includes(profile.rules)&&amendment.includes(sources[0].url));
  assert.ok(amendment.includes('每周日最多三篇'));
  assert.ok(!amendment.includes(sample.issue.articles[0].title));
  await page.fill('#brief','');
  await page.click('[data-page=today]');
  const initial=cli(home,'brief');
  assert.equal(initial.canPrepare,true);
  assert.ok(initial.prompt.includes(profile.interests));
  const articles=sample.issue.articles.slice(0,2).map(a=>({...a,date:initial.day}));
  const packet={issue:{date:initial.day,articles},coverage:['checked','checked','skipped']};
  function submit(version){
    const dest=path.join(home,'reply.json');
    fs.writeFileSync(dest,JSON.stringify(packet));
    assert.equal(cli(home,'submit',dest,'--version',String(version)).status,'pending');
  }
  submit(initial.version);
  await page.click('#refresh');
  await page.locator('#queue').waitFor();
  assert.equal(await page.locator('#coverage li').count(),3);
  await page.locator('#revision summary').click();
  const feedback='请把第一条的观测方法写得更具体。';
  await page.fill('#feedback',feedback);
  assert.ok(await page.isDisabled('#approve'));
  await page.click('#request');
  await page.locator('#waiting').waitFor();
  assert.equal(await page.textContent('#pendingFeedback'),feedback);
  assert.ok(await page.isDisabled('#approve'));
  await capture(page,'revision');
  const revision=cli(home,'brief');
  assert.equal(revision.revision,true);
  assert.equal(revision.canPrepare,true);
  assert.ok(revision.prompt.includes(feedback));
  const updated='沿着那一级台阶，辨认青苔的边缘';
  articles[0].title=updated;
  articles[0].summary='观察人在同一级台阶上比较背阴面和向阳面的青苔，在原图上描下边界。';
  submit(revision.version);
  await page.click('#refresh');
  await page.locator('#articles h3',{hasText:updated}).waitFor();
  assert.ok(await page.isHidden('#waiting'));
  await preview(page,updated);
  assert.equal(await page.locator('a[href$="/press.json"]').count(),0);
  const pending=await localState(page);
  await approve(page);
  assert.equal(cli(home,'status').status,'verified');
  await capture(page,'release');
  const edition=await downloadEdition(page,home,'#result','latestPacket');
  assert.deepEqual(edition.issue,packet.issue);
  // The sample's private notes and last filter must not affect the user's first issue.
  await page.click('[data-page=history]');
  await page.click('#reading > summary');
  assert.ok(!await page.isChecked('#onlyNotes'));
  assert.equal(await page.inputValue('#findText'),'');
  await page.locator('#readingResults summary',{hasText:updated}).waitFor();
  assert.equal(await page.locator('#readingResults summary').count(),articles.length);
  for(const field of await page.locator('#readingResults textarea').all())assert.equal(await field.inputValue(),'');
  const story=page.locator('#readingResults details',{hasText:updated});
  await story.locator('summary').click();
  await story.getByRole('textbox').fill(privateNote);
  await story.getByText('保存笔记').click();
  await page.locator('#message',{hasText:'已保存到本机'}).waitFor();
  const backup=JSON.parse(fs.readFileSync(await save(page,'a[download][href$="backup.json"]',home),'utf8'));
  assert.equal(backup.notes[articles[0].url],privateNote);
  assert.deepEqual(edition,{paper:backup.lastPaper,issue:backup.history.at(-1)});
  const archived=await downloadEdition(page,home,'#history','archivePacket');
  assert.deepEqual(archived,edition);
  for(const text of [marker,profile.interests,profile.rules,feedback]){
    assert.ok(!JSON.stringify(archived).includes(text),'private editorial content in press.json');
  }
  await capture(page,'publish');
  await boundView(page,pending);
}
// Exercise both languages without allowing the service to read a real newsroom or fork.
async function english(page,home,url){
  const show=async(selector)=>page.locator(selector).waitFor();
  const noChinese=async()=>{
    const visible=(await page.locator('body').innerText()).replaceAll('简体中文','');
    assert.doesNotMatch(visible,/[\u3400-\u9fff]|undefined/);
    await width(page);
  };
  await page.goto(url+'?lang=en');
  await show('#welcome');
  assert.equal(await page.getAttribute('html','lang'),'en');
  await noChinese();
  await capture(page,'en-welcome');
  const brief='I study public spaces. Focus on low tides and field observations.';
  await page.fill('#brief',brief);
  assert.match(await page.inputValue('#prompt'),/paper.language to en/);
  assert.doesNotMatch(await page.inputValue('#prompt'),/[\u3400-\u9fff]/);
  await page.selectOption('#promptLanguage','zh-CN');
  await page.click('#uiLanguage');
  assert.equal(await page.getAttribute('html','lang'),'zh-CN');
  assert.equal(await page.inputValue('#brief'),brief);
  await page.click('#uiLanguage');
  assert.equal(await page.inputValue('#promptLanguage'),'zh-CN');
  await page.selectOption('#promptLanguage','en');
  await page.click('#demo');
  await show('#queue');
  await noChinese();
  await capture(page,'en-review');
  const story=page.locator('#articles article').first();
  await story.getByRole('button',{name:'Edit',exact:true}).click();
  const text='保存修订 <private> & English';
  await story.getByLabel('Headline').fill(text);
  await page.click('#uiLanguage');
  assert.equal(await story.getByLabel('标题').inputValue(),text);
  assert.ok(await page.isDisabled('#approve'));
  await page.click('#uiLanguage');
  assert.equal(await story.getByLabel('Headline').inputValue(),text);
  assert.ok(await page.isHidden('#proofLink'));
  await story.getByLabel('Headline').fill('An evening walk at low tide');
  await page.click('#save');
  await show('#approve:enabled');
  await page.click('#approve');
  await show('#sheet[open]');
  assert.equal(await page.textContent('#yes'),'Archive locally');
  await noChinese();
  await page.click('#yes');
  await show('#result h2');
  await page.getByRole('button',{name:'Verify local site'}).click();
  await page.locator('#progress',{hasText:'Verified'}).waitFor();
  await page.click('[data-page=history]');
  await page.click('#reading > summary');
  const note=page.locator('#readingResults details').first();
  await note.locator('summary').click();
  await note.getByRole('textbox').fill('Private note stays here');
  await page.click('#uiLanguage');
  assert.equal(await note.getByRole('textbox').inputValue(),'Private note stays here');
  await page.click('#uiLanguage');
  await note.getByText('Save note').click();
  await page.locator('#message',{hasText:'Saved locally'}).waitFor();
  await noChinese();
  const site=await save(page,'a[download][href$="site.zip"]',home);
  execFileSync('python3',['-B','-c',[
    'import sys, zipfile',
    'with zipfile.ZipFile(sys.argv[1]) as z:',
    '    assert \'lang="en"\' in z.read("index.html").decode()',
    '    assert not any(b"Private note stays here" in z.read(n) for n in z.namelist())'
  ].join('\n'),site],run);
  await page.click('#resetDemo');
  await page.click('#yes');
  await show('#welcome');
  await page.goto(url);
  await show('#welcome');
  assert.equal(await page.getAttribute('html','lang'),'en');
  await page.click('#goImport');
  await page.fill('#package','bad');
  await page.click('#examine');
  assert.match(await page.textContent('#setupError'),/JSON/);
  const en=JSON.parse(fs.readFileSync(path.join(root,'examples','press-en.json'),'utf8'));
  const profile={
    paper:en.paper,interests:'New ideas for public spaces',rules:'Check sources and merge duplicates',
    sources:en.issue.articles.map(a=>({name:a.source,url:a.sourceUrl,section:a.section,format:'manual'})),
    mode:'agent',schedule:'daily',time:'00:00',maxItems:10
  };
  delete profile.paper.language;
  await page.fill('#package',JSON.stringify(profile));
  await page.click('#examine');
  await show('#approval');
  assert.equal(await page.inputValue('#paperLanguage'),'zh-CN');
  await page.selectOption('#paperLanguage','en');
  assert.equal(JSON.parse(await page.inputValue('#package')).paper.language,'en');
  await page.check('#webMode');
  await page.fill('#owner','synthetic-editor');
  await page.click('#uiLanguage');
  await page.click('#uiLanguage');
  assert.equal(await page.inputValue('#owner'),'synthetic-editor');
  assert.equal(await page.inputValue('#paperLanguage'),'en');
  await noChinese();
  await capture(page,'en-site');
  await page.click('#store');
  await show('#sheet[open]');
  assert.equal(await page.textContent('#yes'),'Connect and allow access');
  await page.click('#no');
  await page.check('#localMode');
  await page.click('#store');
  await show('#agent');
  await noChinese();
  await page.click('[data-page=settings]');
  await noChinese();
  await capture(page,'en-settings');
  await page.click('#newBrief');
  await page.fill('#brief','Update the schedule');
  assert.match(await page.inputValue('#prompt'),/current settings/);
  assert.match(await page.inputValue('#prompt'),/paper.language to en/);
  await page.click('[data-page=today]');
  await page.click('#agent > summary');
  assert.doesNotMatch(await page.inputValue('#delegation'),/[\u3400-\u9fff]/);
  assert.doesNotMatch(await page.inputValue('#dailyPrompt'),/[\u3400-\u9fff]/);
  const state=await localState(page);
  const reply={issue:{date:state.today,articles:en.issue.articles.map(a=>({...a,date:state.today}))},
    coverage:profile.sources.map(()=>'checked')};
  await page.fill('#submission',JSON.stringify(reply));
  await page.click('#submit');
  await show('#queue');
  await noChinese();
  await preview(page,reply.issue.articles[0].title);
  await page.click('#revision summary');
  await page.fill('#feedback','Please check where the source mentions the location.');
  await page.click('#request');
  await show('#waiting');
  await noChinese();
  await page.click('#cancelRequest');
  await show('#approve:enabled');
  // Only browser-side synthetic responses enter the public confirmation state.
  const pending={...(await localState(page)),target:'synthetic-editor/curiosity-press'};
  await page.route('**/api/state',route=>route.fulfill({json:pending}));
  await page.reload();
  await show('#queue');
  await page.click('#approve');
  await show('#sheet[open]');
  assert.equal(await page.textContent('#yes'),'Publish publicly');
  assert.match(await page.textContent('#detail'),/synthetic-editor\/curiosity-press/);
  await noChinese();
  await capture(page,'en-confirm');
  await page.click('#no');
}
(async()=>{
  const browser=await chromium.launch({...(process.env.PRESS_CHROME?{channel:'chrome'}:{}),env,
    args:['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  try{
    console.log('Browser',browser.version());
    for(const mode of ['en','zh-CN'])for(const w of [1280,390,320]){
      const home=path.join(scratch,'test-'+mode+'-'+w);
      await withService(home,async url=>{
        const context=await browser.newContext({viewport:{width:w,height:w>480?900:844},acceptDownloads:true,serviceWorkers:'block'});
        const errors=[];
        context.on('page',p=>p.on('pageerror',()=>errors.push('page script error')));
        await context.route('**/*',route=>{
          if(route.request().url().startsWith(url))return route.continue();
          errors.push('unexpected request outside isolated service');return route.abort();
        });
        const page=await context.newPage();
        page.setDefaultTimeout(6000);context.setDefaultTimeout(6000);
        if(mode==='en'){
          await english(page,home,url);
        }else{
          await page.goto(url);
          await page.locator('#welcome').waitFor();
          await demo(page,home);
          await handoff(page,home);
        }
        await context.close();
        assert.deepEqual(errors,[]);
      });
      console.log('PASS',mode,w+'px · review, preview, verification, private notes, archive search, downloads, reset and Agent round trip');
    }
  }finally{await browser.close()}
})().catch(e=>{
  console.error(String(e.stack).replace(/http:\/\/127\.0\.0\.1:\d+\/[^/\s]+/g,'[private newsroom]'));
  process.exitCode=1;
}).finally(()=>fs.rmSync(scratch,{recursive:true,force:true}));
