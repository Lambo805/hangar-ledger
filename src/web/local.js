/* Talks to the Hangar Ledger program on this PC. Nothing here leaves the computer. */
window.hangar = (() => {
  async function api(path, body) {
    const r = await fetch('/api/' + path, body === undefined ? {} : {method: 'POST', headers: {'X-Hangar': '1', 'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    let d = null; try { d = await r.json(); } catch (e) {}
    if (!r.ok) throw Object.assign(new Error((d && d.error) || 'Hangar Ledger could not do that.'), {status: r.status});
    return d;
  }
  let rev = 0, docs = {};
  const watchers = [], meta = {fromCache: false, hasPendingWrites: false};
  const send = w => w.path.includes('/') ? w.fn({exists: w.path in docs, data: () => docs[w.path], metadata: meta})
    : w.fn({metadata: meta, docs: Object.keys(docs).filter(k => k.startsWith(w.path + '/')).map(k => ({id: k.slice(w.path.length + 1), data: () => docs[k]}))});
  let first = null;
  const load = async () => { const d = await api('docs'); rev = d.rev; docs = d.docs; };
  const listen = path => ({onSnapshot(fn, fail) { const w = {path, fn}; watchers.push(w); (first ||= load()).then(() => send(w), fail); }});
  const wrote = d => { if (d.rev > rev) rev = d.rev; };
  return {api,
    /* another window saved something: pick it up */
    async refresh(now) { if (now <= rev) return; await load(); watchers.forEach(send); },
    db: {collection: listen, doc: path => ({...listen(path), set: async data => { wrote(await api('set', {path, data})); docs[path] = data; }, delete: async () => { wrote(await api('delete', {path})); delete docs[path]; }})}};
})();
