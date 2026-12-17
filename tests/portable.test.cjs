/* Offline checks for the browser-only page and its ZIP32, verified by a separate decoder. */
'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const read = name => readFileSync(join(__dirname, '..', name), 'utf8');
const source = read('browser/portable.js');
assert.doesNotMatch(source, /<\/?script/i);
const css = read('browser/portable.css');
const scope = vm.createContext({window:{}, Blob, TextEncoder, URL});
vm.runInContext(source, scope);
const {html, zip} = scope.window.PressPortable;
const english = JSON.parse(read('examples/press-en.json'));
const englishPage = html(english,css);
assert.match(englishPage,/<html lang="en">/);
assert.match(englishPage,/Search this issue/);
assert.match(englishPage,/Why read this/);
assert.doesNotMatch(englishPage,/[\u4e00-\u9fff]/u);
const mixed=structuredClone(english);
mixed.issue.articles[0].title='下载网站 ZIP ↓';
assert.ok(html(mixed,css).includes('下载网站 ZIP ↓'));
const sample = JSON.parse(read('examples/press.json'));
const packet = structuredClone(sample);
const hostile = '<img src=x onerror="x"> & </script><script>throw 1</script>';
packet.paper.name = hostile;
packet.paper.support = {label:hostile, url:'https://support.example.org/read'};
const article = packet.issue.articles[0];
Object.assign(article, {title:hostile, summary:hostile, section:hostile, source:hostile,
  url:'https://station.example.org/?n=42&y=83',
  note:{title:hostile,text:hostile},image:{url:'https://media.example.org/test.png',
    alt:hostile,credit:hostile,license:hostile,page:'https://media.example.org/source'}});
const page = html(packet, css);
assert.ok(page.includes(`<link rel="canonical" href="${packet.paper.baseUrl}">`));
assert.match(page, /<a href="rss\.xml">RSS<\/a>/);
assert.ok(page.includes(css));
assert.ok(!page.includes(hostile));
assert.ok(!page.includes('<img '));
assert.equal(page.match(/<script>/g).length,1);
assert.equal(page.match(/<article /g).length,packet.issue.articles.length);
assert.equal(page.match(/data-section="/g).length,4);
assert.match(page,/data-load="https:\/\/media\.example.org/);
assert.match(page,/class="support"/);
assert.match(page,/id="list"/);
assert.match(page,/href="#story-2"/);
assert.match(page,/id="query"/);
assert.match(page,/id="saved"/);
assert.doesNotThrow(()=>new vm.Script(page.split('<script>')[1].split('</script>')[0]));
for(const [obj, key, illegal] of [[article.image,'page','http://example.org/'],[article,'url','javascript:void(0)'],
    [packet.paper,'accent','#ffffff;display:none'],[packet.paper.support,'url','javascript:x()']]){
  const prev=obj[key]; obj[key]=illegal;
  assert.throws(()=>html(packet,css));obj[key]=prev;
}
assert.throws(()=>html(packet,'</style><img>'));
const plain=structuredClone(sample);
plain.paper.modules=[];plain.paper.theme='default';plain.paper.style='mint';
const basic=html(plain,css);
assert.match(basic,/class="mint default"/);
assert.doesNotMatch(basic,/id="list"/);
assert.doesNotMatch(basic,/class="support"/);
assert.doesNotMatch(basic,/data-load="/);
(async()=>{
  const englishZip=Buffer.from(await zip(english,css).arrayBuffer());
  const language=execFileSync('python3',['-B','-c',`
from io import BytesIO
import sys,zipfile,xml.etree.ElementTree as ET
with zipfile.ZipFile(BytesIO(sys.stdin.buffer.read())) as package:
    print(ET.fromstring(package.read("rss.xml")).findtext("channel/language"))
`],{input:englishZip,encoding:'utf8'});
  assert.equal(language.trim(),'en');
  const blob=zip(packet,css);
  assert.equal(blob.type,'application/zip');
  const bytes=Buffer.from(await blob.arrayBuffer());
  assert.deepEqual(bytes,Buffer.from(await zip(packet,css).arrayBuffer()));
  const result=JSON.parse(execFileSync('python3',['-B','-c',`
from io import BytesIO
import hashlib,json,sys,zipfile,xml.etree.ElementTree as ET
with zipfile.ZipFile(BytesIO(sys.stdin.buffer.read())) as package:
    assert package.testzip() is None
    assert sorted(package.namelist()) == ["LICENSE", "index.html", "rss.xml", "sitemap.xml"]
    feed = ET.fromstring(package.read("rss.xml"))
    site = ET.fromstring(package.read("sitemap.xml"))
    print(json.dumps({
        "hash": hashlib.sha256(package.read("index.html")).hexdigest(),
        "license": package.read("LICENSE").decode(),
        "site": site.findtext(".//{*}loc"),
        "title": feed.findtext("channel/title"),
        "links": [e.text for e in feed.findall("channel/item/link")],
    }))
`],{input:bytes,encoding:'utf8'}));
  assert.equal(result.hash,require('node:crypto').createHash('sha256').update(page).digest('hex'));
  assert.equal(result.license.trim(),read('LICENSE').trim());
  assert.equal(result.site,packet.paper.baseUrl);
  assert.equal(result.title,hostile);
  assert.deepEqual(result.links,packet.issue.articles.map(a=>a.url));
  const portable = zip(packet,css,{unknownAddress:true});
  const exported = JSON.parse(execFileSync('python3',['-B','-c',`
from io import BytesIO
import json,sys,zipfile
with zipfile.ZipFile(BytesIO(sys.stdin.buffer.read())) as package:
    assert package.testzip() is None
    assert sorted(package.namelist()) == ["LICENSE", "index.html"]
    print(json.dumps({name: package.read(name).decode() for name in package.namelist()}))
`],{input:Buffer.from(await portable.arrayBuffer()),encoding:'utf8'}));
  const detached=exported['index.html'];
  assert.equal(exported.LICENSE.trim(),read('LICENSE').trim());
  assert.doesNotMatch(detached,/canonical|rss\.xml|sitemap\.xml|application\/rss\+xml/i);
  assert.ok(!detached.includes(packet.paper.baseUrl));
  assert.ok(!detached.includes(hostile));
  assert.ok(detached.includes(article.sourceUrl));
  assert.ok(detached.includes(article.url.replace('&','&amp;')));
  assert.match(detached,/虚构样刊/);
  assert.match(detached,/class="support"/);
  assert.match(detached,/href="#story-2"/);
  assert.match(detached,/id="query"/);
  assert.match(detached,/id="saved"/);
  const unknown = structuredClone(packet);
  delete unknown.paper.baseUrl;
  assert.equal(html(unknown,css,{unknownAddress:true}),detached);
  assert.equal(html(packet,css),page);
  // Start the exported reader without a canonical link. No network or browser required.
  let readKey;
  const nodes = new Map();
  vm.runInNewContext(detached.split('<script>')[1].split('</script>')[0],{
    window:{addEventListener(){}},
    location:{protocol:'https:',origin:'https://reader.example.org',pathname:'/latest/',hash:'',search:'?x=1'},
    document:{
      body:{classList:{toggle(){}}},
      querySelectorAll:()=>[],
      getElementById(id){
        if(!nodes.has(id))nodes.set(id,{getAttribute:()=>null,value:''});
        return nodes.get(id);
      }
    },
    localStorage:{getItem(key){readKey=key;return null;}}
  });
  assert.equal(readKey,'cp.portable:https://reader.example.org/latest/');
  assert.equal(typeof nodes.get('query').oninput,'function');
  console.log('PASS portable HTML, escaping, ZIP CRC + exact contents, optional address, RSS, sitemap, MIT notice');
})().catch(error=>{console.error(error);process.exitCode=1});
