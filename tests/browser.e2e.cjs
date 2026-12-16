/* Optional browser QA. The newspaper and editor themselves need no dependencies. */
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'press-e2e-'));
const file=name=>pathToFileURL(path.resolve(name)).href;
const url=process.argv[2] || file(path.join(root,'desk.html'));
const text=filename=>fs.readFileSync(filename,'utf8');
const samples=process.argv[3]?JSON.parse(text(process.argv[3])):[JSON.parse(text(path.join(root,'examples/press.json')))];
async function width(frame) {
  const [scroll,screen]=await frame.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
  assert.ok(scroll<=screen+1,'horizontal overflow '+scroll+' > '+screen);
}
async function save(p,selector){
  const [d]=await Promise.all([p.waitForEvent('download'),p.click(selector)]);
  const dest=path.join(tmp,d.suggestedFilename());await d.saveAs(dest);return dest;
}
async function inspect(reader,total){
  await reader.locator('article.story').first().waitFor();
  await width(reader);
  await reader.locator('[data-save]').first().click();
  await reader.locator('#saved').click();
  assert.equal(await reader.locator('article.story:visible').count(),1);
  await reader.locator('#clear').click();
  await reader.locator('#query').fill('___absent___');
  assert.equal(await reader.locator('article.story:visible').count(),0);
  await reader.locator('#clear').click();
  await reader.locator('[data-section]').nth(1).click();
  await reader.locator('article h2 a').first().click();
  await reader.locator('#back').waitFor();
  await reader.locator('#back').click();
  await reader.locator('#browse').waitFor();
  await reader.locator('#clear').click();
  assert.equal(await reader.locator('article.story:visible').count(),total);
}
(async()=>{
  const browser=await chromium.launch(process.env.PRESS_CHROME?{channel:'chrome'}:{});
  try{
    console.log('Browser',browser.version(),new URL(url).protocol);
    for(const w of [1280,390,320]){
      const p=await browser.newPage({viewport:{width:w,height:860},acceptDownloads:true});
      p.setDefaultTimeout(5000);
      const errors=[],posts=[];
      p.on('pageerror',e=>errors.push(e.message));
      p.on('request',r=>{if(['fetch','xhr','image','beacon'].includes(r.resourceType())||r.method()!=='GET')posts.push(r.resourceType())});
      p.on('dialog',d=>d.accept());
      // Exercise the handoff without replacing the user's system clipboard.
      await p.addInitScript(()=>{
        Object.defineProperty(navigator,'clipboard',{value:{async writeText(value){window.copied=value}}});
      });
      await p.goto(new URL('#github',url).href);
      await p.locator('#owner').waitFor();
      assert.ok(await p.isHidden('#firstSite'));
      await p.goto(new URL('#publish',url).href);
      await p.locator('#publish').waitFor();
      assert.equal(await p.evaluate(()=>scrollY),0);
      assert.ok(await p.isHidden('#packetBar'));
      assert.equal(await p.getAttribute('[data-step=publish]','aria-current'),'step');
      assert.ok(await p.isHidden('#owner'));
      assert.ok(await p.isHidden('#siteZip'));
      assert.ok(await p.isVisible('#begin'));
      await p.click('#githubGuide > summary');
      await p.fill('#owner','Another-Editor');
      const base='https://github.com/another-editor/curiosity-press/';
      assert.deepEqual(await p.locator('#directions a').evaluateAll(links=>links.map(x=>x.href)),
        ['actions','settings/pages','upload/main','actions/workflows/press.yml'].map(x=>base+x));
      assert.equal(await p.getAttribute('#siteAddress a','href'),'https://another-editor.github.io/curiosity-press/');
      await width(p);
      await p.fill('#owner','montaneH');
      assert.equal(await p.locator('#directions a, #siteAddress a').count(),0);
      await p.fill('#owner','');
      await p.click('#githubGuide > summary');
      await p.click('#begin');
      await width(p);
      assert.equal(await p.locator('nav button').count(),3);
      await p.click('#example');
      assert.equal(await p.textContent('#mockName'),'城市与海');
      await p.fill('#brief','请关注《一本书》。日报叫《我的海岸》，按指定来源选稿。');
      await p.click('[data-color=night]');
      assert.equal(await p.textContent('#mockName'),'我的海岸');
      await p.click('#readDemo');
      await p.frameLocator('#proof').locator('body.night').waitFor();
      assert.match(await p.frameLocator('#proof').locator('h1').innerText(),/我的海岸/);
      assert.match(await p.frameLocator('#proof').locator('header').innerText(),/虚构样刊/);
      assert.ok(await p.isHidden('#share'));
      await p.click('#close');
      assert.ok(await p.isVisible('#brief'));
      await p.fill('#brief','测试用偏好，仅供编辑，不可导出');
      assert.equal(await p.textContent('#mockName'),'潮汐观察报');
      await p.getByText('下次继续用这份偏好').click();
      const preferences=await save(p,'#keepBrief');
      await p.fill('#brief','');
      await p.setInputFiles('#briefFile',preferences);
      await p.waitForFunction(()=>document.getElementById('brief').value.includes('测试用偏好'));
      await p.getByText('下次继续用这份偏好').click();
      await p.click('#readDemo');
      await p.locator('#reader[open]').waitFor();
      const proof=()=>p.frames().find(f=>f.name()==='proof'||f.url().startsWith('about:srcdoc'));
      await p.frameLocator('#proof').locator('#query').waitFor();
      await inspect(proof(),2);
      if(w>480){
        await p.click('#mode');await width(proof());await p.click('#mode');
      }
      await p.click('#close');
      await p.click('[data-color=mint]');
      await p.click('#copy');
      await p.locator('#raw').waitFor();
      const prompt=await p.evaluate(()=>window.copied);
      assert.match(prompt,/测试用偏好/);
      assert.match(prompt,/paper.style 请用 mint/);
      assert.ok(await p.isVisible('#sent'));
      for(const sample of samples){
        if(await p.isHidden('#raw'))await p.click('#again');
        await p.fill('#raw','{"paper":{"token":"DO_NOT_INCLUDE"}');
        await p.click('#parse');
        assert.ok(await p.isVisible('#repairBox'));
        assert.ok(!(await p.inputValue('#repair')).includes('DO_NOT_INCLUDE'));
        await p.fill('#raw',JSON.stringify(sample));
        await p.click('#parse');
        await p.frameLocator('#proof').locator('h1').waitFor();
        if(sample===samples[0])await p.frameLocator('#proof').locator('body.mint').waitFor();
        await p.click('#close');
        await p.locator('#headline').waitFor();
        await width(p);
        assert.equal(await p.textContent('#headline'),sample.paper.name);
        const total=sample.issue.articles.length;
        assert.equal(await p.locator('#articles article').count(),total);
        const first=p.locator('#articles article').first();
        await first.locator('.source-check input').check();
        assert.match(await p.textContent('#progress'),/已核对 1/);
        await first.locator('summary').click();
        await first.locator('input').nth(1).fill('核对稿 · '+sample.issue.articles[0].title);
        assert.match(await p.textContent('#progress'),/已核对 0/);
        await width(p);
        await p.click('#customize');
        await p.fill('#name','晚间编辑部');
        await p.selectOption('#style','night');
        await p.click('#instant');
        await p.frameLocator('#proof').locator('body.night').waitFor();
        await width(proof());
        const previewZip=fs.readFileSync(await save(p,'#take'));
        await p.click('#share');
        await p.locator('#siteZip').waitFor();
        const zip=await save(p,'#siteZip');
        assert.ok(fs.readFileSync(zip).equals(previewZip));
        assert.match(await p.innerText('#downloadNote'),/无需解压/);
        await p.click('#backReview');
        const json=await save(p,'#save');
        const obj=JSON.parse(text(json));
        assert.equal(obj.paper.name,'晚间编辑部');
        assert.ok(obj.issue.articles[0].title.startsWith('核对稿'));
        assert.ok(!text(json).includes('测试用偏好'));
        await p.click('#how');
        assert.equal(new URL(p.url()).hash,'#publish');
        assert.ok((await p.innerText('#packetName')).includes(obj.issue.date));
        if(await p.isHidden('#owner'))await p.click('#githubGuide > summary');
        await p.fill('#owner','another-editor');
        await width(p);
        assert.deepEqual(JSON.parse(text(await save(p,'#packetDownload'))),obj);
        await p.click('#backReview');
        assert.equal(await p.inputValue('#name'),obj.paper.name);
        assert.equal(new URL(p.url()).hash,'');
        execFileSync('python3',['-B','-c',[
          'import sys,pathlib,zipfile',
          'from curiosity import press',
          'press.from_packet(press.read(pathlib.Path(sys.argv[3])))',
          'with zipfile.ZipFile(sys.argv[1]) as z:',
          '    assert z.testzip() is None',
          '    assert sorted(z.namelist())==["LICENSE","index.html"]',
          '    z.extract("index.html",sys.argv[2])'
        ].join('\n'),zip,tmp,json],{cwd:root});
        const page=path.join(tmp,'index.html');
        assert.ok(!text(page).includes('测试用偏好'));
        assert.ok(!text(page).includes('rel="canonical"'));
        assert.ok(!text(page).includes('rss.xml'));
        const offline=await browser.newPage({viewport:{width:w,height:860}});
        offline.setDefaultTimeout(5000);
        await offline.context().setOffline(true);
        await offline.goto(file(page));
        await inspect(offline,total);
        await offline.close();
        await p.reload();
        await p.setInputFiles('#upload',json);
        await p.locator('#headline').waitFor();
        assert.equal(await p.textContent('#headline'),obj.paper.name);
        assert.deepEqual(JSON.parse(text(await save(p,'#save'))),obj);
        // A layout trial must not replace the real issue or overwrite the edited theme.
        await p.click('[data-step=start]');
        await p.click('#readDemo');
        await p.click('#close');
        await p.click('[data-step=review]');
        assert.deepEqual(JSON.parse(text(await save(p,'#save'))),obj);
        await p.click('#again');
        await p.check('#keepPaper');
        await p.fill('#raw',JSON.stringify(sample));
        await p.click('#parse');
        await p.click('#close');
        assert.equal(await p.textContent('#headline'),obj.paper.name);
      }
      assert.deepEqual(errors,[]);assert.deepEqual(posts,[]);
      await p.close();console.log('PASS',w+'px',samples.length,'packet(s), publish guide, demo, proof, edit, archive, offline reading, reimport');
    }
  }finally{await browser.close();fs.rmSync(tmp,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
