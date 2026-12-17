/* Optional English browser regression. Only fictional content, only local downloads. */
'use strict';
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const {pathToFileURL} = require('node:url');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname,'..');
const packet = require('../examples/press-en.json');
const desk = new URL(process.argv[2] || pathToFileURL(path.join(root,'desk.html')));
const scratch = fs.mkdtempSync(path.join(os.tmpdir(),'desk-en-'));
const english = text => assert.doesNotMatch(text, /[\u4e00-\u9fff]/u);
async function layout(page) {
  assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth + 1));
}
async function download(page, id) {
  const [file] = await Promise.all([page.waitForEvent('download'),page.click(id)]);
  const output = path.join(scratch,file.suggestedFilename());
  await file.saveAs(output);
  return output;
}
async function run(browser, width) {
  const p = await browser.newPage({viewport:{width,height:910}, acceptDownloads:true});
  const errors=[];
  p.on('pageerror', e=>errors.push(e.message));
  p.setDefaultTimeout(6000);
  await p.addInitScript(()=>{
    Object.defineProperty(navigator,'clipboard',{value:{async writeText(s){window.copied=s}}});
  });
  desk.searchParams.set('lang','en');
  await p.goto(desk.href);
  assert.equal(await p.locator('html').getAttribute('lang'),'en');
  await layout(p);
  assert(await p.locator('footer a[href$="/sample/en/archive/"]').count());
  assert(await p.locator('a[href$="/docs/EN.md#manually-maintain-an-archive-on-github-pages"]').count());
  await p.click('#example');
  assert.equal(await p.innerText('#mockName'),'City & Sea');
  await p.click('#readDemo');
  const proof = p.frameLocator('#proof');
  await proof.locator('article').first().waitFor();
  assert.equal(await proof.locator('html').getAttribute('lang'),'en');
  english(await proof.locator('body').innerText());
  await p.click('#close');
  await p.fill('#brief','Call my paper “City & Sea”. Private interest marker.');
  await p.click('#copy');
  const prompt = await p.evaluate(()=>window.copied);
  english(prompt);
  assert.match(prompt,/Private interest marker/);
  assert.match(prompt,/"language":"en"/);
  await p.fill('#raw','{"paper":{"token":"private-marker"}}');
  await p.click('#parse');
  english(await p.innerText('#feedback'));
  const repair = await p.inputValue('#repair');
  english(repair);
  assert.match(repair,/credentials/);
  assert(!repair.includes('private-marker'));
  await p.fill('#raw', JSON.stringify(packet));
  await p.click('#switchLanguage');
  assert.equal(await p.locator('html').getAttribute('lang'),'zh-CN');
  assert.deepEqual(JSON.parse(await p.inputValue('#raw')),packet);
  await p.click('#switchLanguage');
  await p.click('#parse');
  await proof.locator('article').first().waitFor();
  assert.equal(await proof.locator('article').count(),packet.issue.articles.length);
  await p.click('#close');
  await p.locator('#headline').waitFor();
  await layout(p);
  english(await p.innerText('#review'));
  english(await p.inputValue('#secondPass'));
  await p.click('#articles article:first-child details summary');
  const edited='A different headline & <a> tag';
  await p.locator('#articles article:first-child .article-fields input').first().fill(edited);
  await p.locator('#articles article:first-child .source-check input').check();
  await p.click('#switchLanguage');
  assert.equal(await p.inputValue('#paperLanguage'),'en');
  assert.equal(await p.innerText('#articles article:first-child h3'),edited);
  await p.click('#switchLanguage');
  assert.match(await p.innerText('#progress'),/Checked 1/);
  assert.equal(await p.innerText('#articles article:first-child h3'),edited);
  assert.equal(await p.evaluate(()=>localStorage.getItem('curiosity.language')),'en');
  await p.selectOption('#paperLanguage','zh-CN');
  await p.click('#instant');
  await proof.locator('html[lang="zh-CN"]').waitFor();
  assert.equal(await proof.locator('h2 a').first().innerText(),edited);
  await p.click('#close');
  await p.selectOption('#paperLanguage','en');
  const saved = await download(p,'#save');
  const revised = structuredClone(packet);
  revised.issue.articles[0].title = edited;
  assert.deepEqual(JSON.parse(fs.readFileSync(saved,'utf8')),revised);
  if (desk.protocol==='http:' && ['localhost','127.0.0.1'].includes(desk.hostname)) {
    await p.click('#preview');
    await p.locator('#view').waitFor();
    const local = await browser.newPage({viewport:{width,height:910}});
    await local.goto(await p.getAttribute('#view','href'));
    assert.equal(await local.locator('html').getAttribute('lang'),'en');
    assert.equal(await local.locator('.lead h2').innerText(),edited);
    english(await local.innerText('body'));
    await layout(local);
    await local.close();
  }
  await p.click('#how');
  await p.click('#githubGuide > summary');
  await p.fill('#owner','another-editor');
  english(await p.innerText('#publish'));
  await layout(p);
  const zip = await download(p,'#siteZip');
  const html = path.join(scratch,'index.html');
  execFileSync('python3',['-B','-c',[
    'from zipfile import ZipFile',
    'from pathlib import Path',
    'from curiosity import press',
    'import sys',
    'press.from_packet(press.read(Path(sys.argv[1])))',
    'with ZipFile(sys.argv[2]) as z: z.extract("index.html", sys.argv[3])'
  ].join('\n'),saved,zip,scratch],{cwd:root});
  english(fs.readFileSync(html,'utf8'));
  await p.context().setOffline(true);
  await p.goto(pathToFileURL(html).href);
  await p.locator('[data-save]').first().click();
  await p.click('#saved');
  assert.equal(await p.innerText('#count'),'1 story');
  await p.fill('#query','unmatched');
  assert.equal(await p.innerText('#count'),'No matching stories');
  await p.click('#clear');
  assert.equal(await p.innerText('#count'),'3 stories');
  await layout(p);
  assert.deepEqual(errors,[]);
  await p.context().close();
  console.log('PASS English desk',width,'prompt, repair, bilingual editing, JSON, ZIP, offline reader');
}
(async()=>{
  const browser=await chromium.launch(process.env.PRESS_CHROME?{channel:'chrome'}:{});
  try{for(const w of [1280,390,320])await run(browser,w);}
  finally{await browser.close();fs.rmSync(scratch,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1});
