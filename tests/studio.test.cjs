/* Optional offline checks with Node 18+. This simulates DOM events, not browser layout. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const dir = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(dir, 'studio.html'), 'utf-8');
const read = name => JSON.parse(fs.readFileSync(path.join(dir, 'examples', name + '.json'), 'utf-8'));
const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m => m[1]);
assert.equal(new Set(ids).size, ids.length);
assert.doesNotMatch(html, /\b(?:src|href|action)\s*=\s*['"]https?:/i);
let download;
class Mock {
  constructor(tag = 'div') {
    this.tagName = tag.toUpperCase();
    this.items = [];
    this.attrs = {};
    this.dataset = {};
    this.style = {setProperty: (k, v) => { this.style[k] = v; }};
    this.classList = {toggle: (k, v) => { this.attrs[k] = v; }};
    this.lastChild = {textContent: 'label'};
  }
  append(...kids) { this.items.push(...kids); }
  add(kid) { this.append(kid); }
  prepend(kid) { this.items.unshift(kid); }
  addEventListener(type, handler) { this['on' + type] = handler; }
  setAttribute(k, v) { this.attrs[k] = v; }
  replaceChildren(...kids) { this.items = kids; }
  querySelector() { return new Mock('input'); }
  focus() {}
  click() {
    if (this.tagName === 'A') {
      assert.equal(this.download, 'my-daily.json');
      download = this.href;
    } else {
      this.onclick?.();
    }
  }
  remove() {}
}
const nodes = Object.fromEntries(ids.map(id => [id, new Mock()]));
const themes = ['paper', 'mint', 'night'].map(style => {
  const b = new Mock('button');
  b.dataset.style = style;
  return b;
});
const document = {
  createElement: t => new Mock(t),
  createElementNS: (n, t) => new Mock(t),
  getElementById: id => nodes[id],
  querySelectorAll: s => s === '.theme' ? themes : [],
  querySelector: () => new Mock(),
  body: new Mock('body')
};
const Option = class { constructor(text, value) { this.text = text; this.value = value; } };
const StubURL = class extends URL {
  static createObjectURL(blob) { return blob; }
  static revokeObjectURL() {}
};
const env = vm.createContext({
  document, Option, confirm: () => true, setTimeout: () => null, clearTimeout() {},
  Blob, URL: StubURL
});
vm.runInContext(html.split('<script>')[1].split('</script>')[0], env, {filename: 'studio.html'});
const state = () => JSON.parse(vm.runInContext('JSON.stringify(config)', env));
async function exported() {
  download = null;
  nodes.save.click();
  assert(download instanceof Blob);
  return JSON.parse(await download.text());
}
async function run() {
  assert.deepEqual(state(), read('coast'));
  assert.deepEqual(await exported(), read('coast'));
  nodes.language.click();
  assert.deepEqual(await exported(), read('coast-en'));
  nodes.language.click();
  assert.deepEqual(await exported(), read('coast'));
  // Even a file identical to the current example belongs to the user.
  for (const name of ['coast', 'coast-en']) {
    const imported = read(name);
    await nodes.file.onchange({target: {files: [new Blob([JSON.stringify(imported)])]}});
    nodes.language.click();
    assert.deepEqual(await exported(), imported);
    nodes.reset.click();
    assert.deepEqual(state(), read(name === 'coast' ? 'coast-en' : 'coast'));
  }
  const input = nodes.brand.items[0].items[0];
  input.value = '<b>样稿</b>';
  input.oninput();
  assert.equal(nodes.name.textContent, '<b>样稿</b>');
  const edited = state();
  nodes.language.click();
  assert.deepEqual(await exported(), edited);
  nodes.language.click();
  assert.deepEqual(await exported(), edited);
  themes[2].click();
  assert.equal(state().theme.style, 'night');
  nodes.narrow.click();
  assert(nodes.sheet.attrs.compact);
  nodes.wide.click();
  assert(!nodes.sheet.attrs.compact);
  nodes.read.click();
  assert(document.body.attrs.reading);
  nodes.edit.click();
  assert(!document.body.attrs.reading);
  for (const key of ['interests', 'sources']) {
    nodes[key].items.at(-1).click();
    assert.equal(state()[key].length, 3);
    download = null;
    nodes.save.click();
    assert(nodes.notice.attrs.error);
    assert.equal(download, null);
    nodes[key].items.at(-2).items[0].items[1].click();
    assert.equal(state()[key].length, 2);
  }
  const sky = read('sky');
  await nodes.file.onchange({target: {files: [new Blob([JSON.stringify(sky)])]}});
  assert.equal(nodes.name.textContent, '夜空来信');
  assert.deepEqual(await exported(), sky);
  nodes.reset.click();
  assert.deepEqual(state(), read('coast'));
  const changes = [
    c => c.sources[0].url = 'https://site.example/?token=example',
    c => c.sources[0].file = '../leak',
    c => c.sources[0].format = 'unknown',
    c => c.publish.baseUrl = 'https://name:sample@site.example',
    c => c.interests[0].id = '!x',
    c => c.issues = ['2026-02-29'],
    c => c.issues.reverse(),
    c => c.interests[0].keywords = ['a', 'A'],
    c => c.curation.minScore = 200,
    c => c.publish.baseUrl = 'https://site.example/../',
    c => c.sources.forEach(s => s.enabled = false),
    c => c.theme.accent = '#000',
    c => c.language = 'fr',
    c => c.extra = true
  ];
  for (const change of changes) {
    const bad = read('coast');
    change(bad);
    assert.throws(() => env.validate(bad), String(change));
  }
  console.log('PASS mock DOM: language switches, config exports, import, reset, preview text, modes, themes, list edits, ' + changes.length + ' invalid profiles');
}
run().catch(err => { console.error(err); process.exitCode = 1; });
