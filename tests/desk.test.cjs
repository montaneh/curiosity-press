/* Offline checks of the prompt, editorial import and export. No browser or provider required. */
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const path = require('node:path');
const html = require('node:fs').readFileSync(path.join(__dirname, '..', 'desk.html'), 'utf8');
const ids = Array.from(html.split('<script>')[0].matchAll(/\bid="([^"]+)"/g), m => m[1]);
assert.equal(ids.length, new Set(ids).size);
let downloaded, filename;
class Node {
  classList = { toggle() {} };
  children = [];
  value = '';
  append(...items) {this.children.push(...items);}
  prepend(...items) {this.children.unshift(...items);}
  replaceChildren(...items) {this.children = items;}
  click() {filename=this.download;}
  remove() {}
  scrollIntoView() {}
  showModal() {this.open=true;}
}
const ui = Object.fromEntries(ids.map(id=>[id, new Node()]));
const document = {
  createElement:()=>new Node(), getElementById:id=>ui[id], body:new Node(),
  querySelectorAll:()=>[], querySelector:()=>ui.review
};
class URLs extends URL {
  static createObjectURL(blob){downloaded=blob; return 'blob:local';}
}
const ctx=vm.createContext({
  document, window:{scrollTo(){}}, location:{protocol:'file:'}, setTimeout(){}, clearTimeout(){},
  confirm:()=>true, URL:URLs, Blob, TextEncoder
});
const run=code=>vm.runInContext(code,ctx);
run(html.split('<script>')[1].split('</script>')[0]);
assert.equal(ui.preview.hidden,true);
const hint=html.match(/<textarea\b(?=[^>]*\bid="brief")[^>]*\bplaceholder="([^"]*)"/)?.[1];
assert.match(hint,/我是一名.*感兴趣/s);
ui.brief.value='最近读了《湿地》，想关注观鸟。';
ui.brief.oninput();
assert.equal(ui.mockName.textContent,'潮汐观察报');
ui.brief.value='日报叫《海的边缘》。只给编辑看的要求。';
ui.brief.oninput();
assert.equal(ui.mockName.textContent,'海的边缘');
ui.readDemo.onclick();
assert.match(ui.proof.srcdoc,/海的边缘/);
assert.doesNotMatch(ui.proof.srcdoc,/只给编辑/);
assert.equal(run('data'),null);
ui.brief.value='我是一名自然教育老师，对河口生态和湿地修复感兴趣。每周两条短讯。';
ui.brief.oninput();
for(const text of [ui.brief.value,'角色','兴趣领域','栏目','公开','真实姓名']){
  assert.ok(ui.prompt.value.includes(text),'编辑指令缺少 '+text);
}
ui.demo.onclick();
const sample=JSON.parse(run('JSON.stringify(sample)'));
assert.ok(!ui.prompt.value.includes(sample.issue.articles[1].url));
assert.equal(ui.articles.children.length,2);
ui.name.value='海边的报纸';
ui.review.oninput();
ui.reusePaper.checked=true;
ui.reusePaper.onchange();
assert.ok(ui.prompt.value.includes(ui.name.value));
assert.ok(ui.prompt.value.includes(sample.issue.articles[1].url));
ui.instant.onclick();
assert.ok(ui.reader.open);
assert.ok(ui.proof.srcdoc.includes(ui.name.value));
assert.ok(!ui.proof.srcdoc.includes(ui.brief.value));
ui.portable.onclick();
assert.equal(downloaded.type,'application/zip');
ui.owner.value='another-editor';
ui.owner.oninput();
assert.equal(ui.directions.children[0].href,'https://github.com/another-editor/curiosity-press/actions');
assert.equal(ui.directions.children[1].href,'https://github.com/another-editor/curiosity-press/settings/pages');
assert.equal(ui.directions.children[2].href,'https://github.com/another-editor/curiosity-press/upload/main');
assert.equal(ui.directions.children[3].href,'https://github.com/another-editor/curiosity-press/actions/workflows/press.yml');
assert.equal(ui.siteAddress.children[0].href,'https://another-editor.github.io/curiosity-press/');
for(const invalid of ['somebody/other','montaneH','wrong--owner','https://example.org','']){
  ui.owner.value=invalid;
  ui.owner.oninput();
  assert.equal(ui.directions.children.length,0);
}
ui.save.onclick();
assert.equal(filename,'press.json');
(async()=>{
  const raw=await downloaded.text();
  assert.ok(!raw.includes(ui.brief.value));
  ui.keepBrief.onclick();
  assert.equal(await downloaded.text(),ui.brief.value);
  assert.equal(filename,'curiosity-private.txt');
  ui.raw.value='{"paper":{"token":"PRIVATE"}}';
  ui.parse.onclick();
  assert.equal(ui.repairBox.hidden,false);
  assert.ok(!ui.repair.value.includes('PRIVATE'));
  const flagged=structuredClone(sample);
  flagged.issue.articles[0].summary='12月14日，街角组观察了两晚。';
  flagged.issue.articles[1].summary='街角组连续两晚记录灯下的人数。';
  const checks=ctx.window.PressReview.checkIssue(flagged,new WeakSet());
  assert.match(checks.articles[0].join(''),/事件发生日/);
  assert.match(checks.articles[1].join(''),/时间连续性/);
  assert.equal(JSON.parse(raw).paper.name,ui.name.value);
  ui.raw.value='Here\n```json\n'+raw+'\n```';
  ui.parse.onclick();
  assert.equal(ui.repairBox.hidden,true);
  assert.deepEqual(JSON.parse(run('JSON.stringify(data)')),JSON.parse(raw));
  ui.keepPaper.checked=true;
  ui.raw.value=JSON.stringify(sample);
  ui.parse.onclick();
  assert.deepEqual(JSON.parse(run('JSON.stringify(data)')),JSON.parse(raw));
  assert.equal(ui.keepPaper.checked,false);
  const attempt=fn=>{
    const copy=structuredClone(sample);
    fn(copy);
    ui.raw.value=JSON.stringify(copy);
    ui.parse.onclick();
    assert.deepEqual(JSON.parse(run('JSON.stringify(data)')),JSON.parse(raw));
  };
  attempt(d=>d.paper.extra=true);
  attempt(d=>d.paper.baseUrl='https://press.example.org/?key=example');
  attempt(d=>d.paper.support={label:'test',url:'http://support.example.org/'});
  attempt(d=>d.issue.articles[0].url='javascript:1');
  attempt(d=>d.issue.articles[0].date='9999-12-31');
  attempt(d=>d.issue.articles[0].whyRead=d.issue.articles[0].summary);
  attempt(d=>d.issue.articles.push(d.issue.articles[0]));
  attempt(d=>d.issue.articles=[]);
  attempt(d=>d.issue.articles[0].note={title:'bad',text:''});
  const image={url:'https://img.example.org/1',page:'https://img.example.org/',alt:'地图',credit:'制图组',license:'示意'};
  attempt(d=>d.issue.articles[0].image={...image,page:'http://example.org/'});
  attempt(d=>d.issue.articles[0].image={...image,credit:''});
  const rich=JSON.parse(raw);
  Object.assign(rich.issue.articles[0],{image,note:{title:'笔记',text:'内容'}});
  ui.raw.value=JSON.stringify(rich);ui.parse.onclick();
  const boxes=ui.articles.children[0].children.at(-1).children[1].children.slice(-2);
  const noteText=boxes[0].children[1].children[1].children[0];
  noteText.value='新内容';noteText.oninput();
  ui.save.onclick();
  rich.issue.articles[0].note.text='新内容';
  assert.deepEqual(JSON.parse(await downloaded.text()),rich);
  for(const box of boxes){
    const toggle=box.children[0].children[0];toggle.checked=false;toggle.onchange();
  }
  ui.save.onclick();
  assert.deepEqual(JSON.parse(await downloaded.text()),JSON.parse(raw));
  ui.articles.children[0].children.at(-1).children.at(-1).onclick();
  ui.issue.onclick();
  assert.equal(JSON.parse(await downloaded.text()).articles.length,1);
  console.log('PASS desk mock DOM: prompt, reuse, import, export, validation and removal');
})().catch(e=>{console.error(e);process.exitCode=1});
