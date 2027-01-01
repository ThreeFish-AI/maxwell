// 量全站每一页在手机宽度下会不会左右晃。先用隔离的 Playwright 打开要量的站点（线上，或 data/wiki/pending/site 起的本地服务），再 browser_evaluate 这一段。
// 12-31 07:12 在线上旧站（注入 PR #45 的顶栏规则）试过：141 页、21 秒，三种宽度都是 11 页超出，跟评审量的是同样 11 页。
// 「撑宽的元素」会把自己能滚的块里的内容也算进去，只当线索。
// 逐页放进指定宽度的 iframe，量 documentElement.scrollWidth；连带报出撑得最宽的是哪个元素。
async () => {
  const W = [390, 360, 320], N = 6, css = window.__extraCss || '';
  const seen = new Set(['/', '/maxwell/', '/wiki/']), queue = [...seen];
  const links = async (p) => { const d = new DOMParser().parseFromString(await (await fetch(p)).text(), 'text/html'); for (const a of d.querySelectorAll('a[href^="/"]')) { const u = a.getAttribute('href').split('#')[0]; if (u.endsWith('/') && !seen.has(u)) { seen.add(u); queue.push(u); } } };
  while (queue.length) await Promise.all(queue.splice(0, 12).map((p) => links(p).catch(() => {})));
  const pages = [...seen].sort(), out = [], todo = [...pages];
  const one = async (f) => { for (let p; (p = todo.shift()); ) {
    await new Promise((r) => { f.onload = r; f.src = p; });
    const d = f.contentDocument; if (css) { const s = d.createElement('style'); s.textContent = css; d.head.append(s); }
    await d.fonts?.ready; await new Promise((r) => setTimeout(r, 150));
    for (const w of W) { f.style.width = w + 'px'; await new Promise((r) => setTimeout(r, 40));
      const s = d.documentElement.scrollWidth; if (s > w) { let who = '', max = w; for (const e of d.querySelectorAll('main *')) { const b = e.getBoundingClientRect(); if (b.right > max + 1) { max = b.right; who = e.tagName.toLowerCase() + '.' + String(e.className?.baseVal ?? e.className).split(' ')[0]; } } out.push([p, w, s, who]); } } } };
  const frames = Array.from({ length: N }, () => { const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;left:0;top:0;height:844px;border:0;opacity:0;pointer-events:none'; document.body.append(f); return f; });
  await Promise.all(frames.map(one)); frames.forEach((f) => f.remove());
  return { 页数: pages.length, 超出: Object.fromEntries(W.map((w) => [w, out.filter((x) => x[1] === w).length])), 明细: out.filter((x) => x[1] === 390).sort((a, b) => b[2] - a[2]).map((x) => x.join(' ')) };
}
