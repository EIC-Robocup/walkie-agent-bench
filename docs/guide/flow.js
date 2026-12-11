// Runs in the page before it is printed. Gives every top-level block of a
// chapter an id, then applies the page-flow actions build.py worked out from
// the previous print: start a subsection on a new page, or draw a figure a
// few percent smaller so it stays on the page of the text that introduces it.
(() => {
  const FLOW = window.FLOW || { actions: [], probe: false };
  const blocks = [];
  document.querySelectorAll('section.doc').forEach(sec => {
    for (const el of sec.children) {
      const b = el.tagName === 'HEADER' ? el.querySelector('h1') : el;
      if (!b.id) b.id = 'b' + blocks.length;
      blocks.push(b);
    }
  });
  for (const a of FLOW.actions) {
    const el = document.getElementById(a.id);
    if (!el) continue;
    if (a.do === 'shrink') el.querySelector('img').style.maxHeight = a.mm.toFixed(1) + 'mm';
    if (a.do === 'break') el.classList.add('newpage');
    if (a.do === 'runon') el.classList.add('runon');
  }
  if (!FLOW.probe) return;
  // one link per block: Chrome writes a named destination for every link
  // target, and that is how build.py reads back where each block landed
  const s = document.createElement('section');
  s.style.cssText = 'break-before:page;font-size:1px;line-height:1px';
  s.innerHTML = blocks.map(b => `<a href="#${b.id}">.</a>`).join(' ');
  document.body.append(s);
  // the document order, the kind and the height of each block, for build.py
  const info = [];
  document.querySelectorAll('section.doc').forEach((sec, si) => {
    for (const el of sec.children) {
      const b = el.tagName === 'HEADER' ? el.querySelector('h1') : el;
      const nx = el.nextElementSibling;
      const r = el.getBoundingClientRect();
      const adv = nx ? nx.getBoundingClientRect().top - r.top : r.height;
      const img = el.tagName === 'FIGURE' ? el.querySelector('img') : null;
      info.push({ id: b.id, sec: si, tag: el.tagName.toLowerCase(), cls: el.className,
                  adv, h: r.height, img: img ? img.getBoundingClientRect().height : 0 });
    }
  });
  document.body.setAttribute('data-flow', JSON.stringify(info));
})();
