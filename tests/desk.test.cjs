/* Offline checks of the prompt, editorial import and export. No browser or provider required. */
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const path = require('node:path');
const html = require('node:fs').readFileSync(path.join(__dirname, '..', 'desk.html'), 'utf8');
const ids = Array.from(html.matchAll(/\bid="([^"]+)"/g), m => m[1]);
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
  confirm:()=>true, URL:URLs, Blob
});
const run=code=>vm.runInContext(code,ctx);
run(html.split('<script>')[1].split('</script>')[0]);
assert.equal(ui.preview.hidden,true);
ui.brief.value='每周两条河口生态短讯';
ui.brief.oninput();
assert.ok(ui.prompt.value.includes(ui.brief.value));
ui.demo.onclick();
const sample=JSON.parse(run('JSON.stringify(sample)'));
assert.equal(ui.articles.children.length,2);
ui.name.value='海边的报纸';
ui.review.oninput();
ui.reusePaper.checked=true;
ui.reusePaper.onchange();
assert.ok(ui.prompt.value.includes(ui.name.value));
ui.save.onclick();
assert.equal(filename,'press.json');
(async()=>{
  const raw=await downloaded.text();
  assert.equal(JSON.parse(raw).paper.name,ui.name.value);
  ui.raw.value='Here\n```json\n'+raw+'\n```';
  ui.parse.onclick();
  assert.deepEqual(JSON.parse(run('JSON.stringify(data)')),JSON.parse(raw));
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
