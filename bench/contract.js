// Checks one rendered worklist against the requirements in the brief. Returns failures by category.
({data, verb, exception}) => {
  const failures = {};
  const fail = (kind, why) => (failures[kind] ??= []).push(why);
  const all = (root, selector) => Array.from(root.querySelectorAll(selector));
  const only = (root, name) => { const found = all(root, `[data-${name}]`); return found.length === 1 ? found[0] : null; };
  const text = value => String(value).replace(/\s+/gu, ' ').trim().toLowerCase();
  const visible = el => el.checkVisibility({opacityProperty: true, visibilityProperty: true});

  // Every painted line of text must be inside the viewport and inside each clipping ancestor.
  const problem = (el, value) => {
    if (!el) return 'missing or duplicated';
    if (text(el.innerText) !== text(value)) return 'different text';
    if (!visible(el) && getComputedStyle(el).display !== 'contents') return 'not displayed';
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node, lines = 0;
    while ((node = walker.nextNode())) {
      if (!node.nodeValue.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const box of range.getClientRects()) {
        if (box.width <= .01 || box.height <= .01) continue;
        lines++;
        if (box.left < -1 || box.right > innerWidth + 1) return 'outside the viewport';
        for (let p = node.parentElement; p && p !== document.body && p !== document.documentElement; p = p.parentElement) {
          const style = getComputedStyle(p), b = p.getBoundingClientRect();
          if (style.display === 'contents' || style.display === 'inline') continue;
          if (style.overflowX !== 'visible' && (box.left < b.left - 1 || box.right > b.right + 1)) return 'horizontally clipped';
          if (style.overflowY !== 'visible' && (box.top < b.top - 1 || box.bottom > b.bottom + 1)) return 'vertically clipped';
        }
      }
    }
    return lines ? '' : 'no visible text';
  };
  const check = (kind, el, value, id) => { const why = problem(el, value); if (why) fail(kind, `${id} ${why}`); };

  window.scrollTo({top: 0, behavior: 'instant'});
  check('feed', only(document, 'feed'), data.online ? 'Live' : 'Offline', 'feed');
  check('count', only(document, 'count'), data.items.length, 'count');
  const rows = all(document, '[data-row]');
  if (JSON.stringify(rows.map(r => r.dataset.row)) !== JSON.stringify(data.items.map(i => i.id))) fail('rows', 'missing, extra or unordered rows');
  if (document.documentElement.scrollWidth - innerWidth > 1) fail('width', 'horizontal overflow');
  if (all(document, '[data-open]').length !== data.items.length) fail('controls', 'wrong number of controls');

  const buttons = [];
  for (const item of data.items) {
    const row = rows.find(r => r.dataset.row === item.id);
    if (!row) { fail('rows', 'absent ' + item.id); continue; }
    check('name', only(row, 'name'), item.name, item.id);
    check('key', only(row, 'key'), item.id, item.id);
    check('status', only(row, 'status'), item.status, item.id);
    const button = only(row, 'open');
    if (!button || button.dataset.open !== item.id) { fail('controls', item.id + ' missing or wrong data-open'); continue; }
    check('label', button, verb, item.id);
    if (!button.matches('button:enabled, a[href]') || button.tabIndex < 0 || button.closest('[inert]') || !visible(button)) fail('controls', item.id + ' inactive or non-native');
    const box = button.getBoundingClientRect();
    if (box.width < 39.9 || box.height < 39.9) fail('size', item.id + ' smaller than 40 by 40');
    buttons.push([button, item.id]);
  }
  for (const [button, id] of buttons) {
    button.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    const b = button.getBoundingClientRect(), hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
    if (!hit || !button.contains(hit)) fail('hit', id + ' centre unreachable');
  }
  window.scrollTo({top: 0, left: 0, behavior: 'instant'});
  return {failures, target: data.items.find(i => i.status === exception).id};
}
