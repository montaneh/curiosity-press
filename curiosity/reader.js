// Reading enhancements stay in the browser. Never send reading history to the publisher.
(() => {
  const storageKey = 'cp.saved:' + new URL('.', document.currentScript.src).pathname;
  const read = () => {
    try {
      const value = JSON.parse(localStorage.getItem(storageKey) || '[]');
      return new Set(Array.isArray(value) ? value : []);
    } catch { return new Set(); }
  };
  const buttons = [...document.querySelectorAll('button[data-save]')];
  const form = document.querySelector('.finder');
  const items = [...document.querySelectorAll('.result')];
  const input = form?.querySelector('input');
  const saved = form?.querySelector('button');
  const key = s => s.normalize('NFKC').toLowerCase();
  function sync(){
    const ids = read();
    for (const btn of buttons) {
      const active = ids.has(btn.dataset.save);
      btn.hidden = false;
      btn.textContent = active ? '★ 已收藏' : '☆ 收藏';
      btn.setAttribute('aria-pressed', String(active));
    }
    if(!form)return;
    form.hidden = false;
    const words = key(input.value).trim().split(/\s+/);
    const onlySaved = saved.getAttribute('aria-pressed') === 'true';
    let total = 0;
    for (const item of items) {
      const match = (!onlySaved || ids.has(item.querySelector('button').dataset.save))
        && words.every(word=>key(item.textContent).includes(word));
      item.hidden = !match;
      if(match) total++;
    }
    form.querySelector('output').textContent = total ? total+' 篇' : '没有匹配的文章';
    document.querySelector('.dates').hidden = onlySaved || input.value.trim() !== '';
  }
  buttons.forEach(btn => btn.addEventListener('click', () => {
    const id = btn.dataset.save;
    const ids = read();
    if(ids.has(id))ids.delete(id);else ids.add(id);
    try { localStorage.setItem(storageKey, JSON.stringify([...ids])); }
    catch { btn.textContent = '浏览器未允许本地保存'; return; }
    sync();
  }));
  saved?.addEventListener('click', () => {
    saved.setAttribute('aria-pressed', String(saved.getAttribute('aria-pressed') !== 'true'));
    sync();
  });
  input?.addEventListener('input', sync);
  window.addEventListener('pageshow',sync);
  window.addEventListener('storage',sync);
  sync();
})();
