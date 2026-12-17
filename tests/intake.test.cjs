'use strict';
const assert = require('node:assert/strict');
const sample = structuredClone(require('../examples/press.json'));
require('../browser/intake.js');
const {parse,repair}=globalThis.PressIntake;
const json=JSON.stringify;
const fence=text=>'\n```json\n'+text+'\n```\n';

sample.issue.articles[1].image={
  url:'https://art.example.org/pic.png',alt:'图 1',credit:'Editorial team',
  license:'Fictional sample only',page:'https://art.example.org/credits'
};
sample.issue.articles[2].note={title:'看见符号',text:'Nested { }, "quoted": "fields", ]\\[。🌱'};
sample.paper.support={label:'赞助',url:'https://press.example.org/support'};
const raw=json(sample);
const english = require('../examples/press-en.json');
assert.deepEqual(parse(json(english)), {value:english,warnings:[]});
const explicitChinese = structuredClone(sample);
explicitChinese.paper.language = 'zh-CN';
assert.deepEqual(parse(json(explicitChinese)).value,explicitChinese);
for(const language of ['fr','en-US','EN','',{},null,42]) {
  const incorrect = structuredClone(english);
  incorrect.paper.language = language;
  assert.throws(()=>parse(json(incorrect)),/paper.language/);
}
for (const obj of [sample,sample.paper,sample.issue]) {
  assert.deepEqual(parse(json(obj)),{value:obj,warnings:[]});
}
for (const text of [
  '本期如下：'+raw+'\n供你审阅。',
  '本期如下：'+fence(raw)+'资料见原文。',
  '~~~json\n'+raw+'\n~~~',
  '说明'+fence('{"readCount":4}')+fence(raw),
  fence(json(sample.paper))+fence(json(sample.issue)),
  json({choices:[{message:{content:fence(raw)},finish_reason:'stop'}]}),
  json({choices:[{message:{content:[{type:'text',text:raw}]}}]}),
  json({output_text:raw}),
  json({output:[{type:'message',content:[{type:'output_text',text:raw}]}]}),
  json({candidates:[{content:{parts:[{text:raw.slice(0,41)},{text:raw.slice(41)}]},finishReason:'STOP'}]}),
  json({role:'assistant',content:[{type:'text',text:'稿件 '+fence(raw)}],stop_reason:'end_turn'})
]) assert.deepEqual(parse(text).value,sample);

const chinese={
  报纸:{刊名:'海湾',署名:'读者',简介:'慢慢观察岸线',发布根地址:'https://shore.example.org/'},
  期次:{出刊日期:'2026-11-14',稿件:[{
    标题:'新岸线',发布日期:'2026-11-12',来源名称:'研究笔记',来源主页:'https://study.example.org/',
    原文链接:'https://study.example.org/1',栏目:'海岸',摘要:'海岸线研究',推荐理由:'有一份适合现场使用的量表。'
  }]}
};
const normalized=parse(json(chinese));
assert.ok(normalized.warnings.length>=2);
assert.equal(normalized.value.paper.theme,'default');
assert.equal(normalized.value.paper.support,null);
assert.equal(normalized.value.issue.articles[0].sourceUrl,'https://study.example.org/');
assert.deepEqual(parse(raw.replaceAll('"whyRead":','"why_read":')
  .replaceAll('"sourceUrl":','"source_url":').replaceAll('"articles":','"stories":')).value,sample);

function reject(text){assert.throws(()=>parse(text))}
for(const text of [
  '', 'not JSON', '[1]', '[{}]',json([sample]), raw.slice(0,-1),
  raw.replace('"paper":','"paper":null,"paper":'),raw.replace('"paper":','"paper":null,"p\\u0061per":'),
  raw.replace('"title":','"标题":"duplicate","title":'),
  raw.replace('"name":','"constructor":{"prototype":{"unsafe":true}},"name":'),
  raw.replace('"name":','"__proto__":{"unsafe":true},"name":'),
  json({payload:sample}),json({choices:[{message:{content:raw}},{message:{content:raw}}]}),
  json({choices:[{message:{content:raw},finish_reason:'length'}]}),
  json({role:'assistant',content:[{type:'tool_use',text:raw}]}),
  raw+fence(raw),json(sample.paper)+raw,
  json({issue:sample.issue}),json({paper:sample.paper}),
  '{'.repeat(100)+'}'.repeat(100), ' '.repeat(8*1024*1024+1)
]) reject(text);
assert.equal({}.unsafe,undefined);
for(const edit of [
  d=>delete d.paper.baseUrl, d=>delete d.issue.date,
  d=>delete d.issue.articles[1].sourceUrl, d=>delete d.issue.articles[1].image.license,
  d=>d.issue.articles[0].source='', d=>d.issue.articles[1].date='2026-02-29',
  d=>d.issue.articles[0].date='2027-12-15', d=>d.issue.articles[0].summary=d.issue.articles[0].whyRead,
  d=>d.issue.articles[0].url=d.issue.articles[1].url+'?utm_source=demo',
  d=>d.paper.api_key='secret', d=>d.paper.baseUrl='https://reader:pass@example.org/',
  d=>d.paper.support.url='http://shop.example.org/',
  d=>d.issue.articles[0].url='https://station.example.org/story?%74oken=example',
  d=>d.issue.articles[1].url='javascript:alert(1)', d=>d.issue.articles[1].note=null,
  d=>d.issue.articles=[], d=>d.paper.modules=['../file']
]){
  const clone=structuredClone(sample);edit(clone);reject(json(clone));
}
assert.ok(!repair('https://secret.example.org/?token=sensitive').includes('secret'));
assert.ok(repair('日期错误').includes('YYYY-MM-DD'));
console.log('PASS AI intake: exact packets, metadata, separate blocks, multilingual aliases, AI text envelopes, invalid and ambiguous input, private repair prompt');
