/* Wiki search and filters. The wiki pages are built ahead of time by tools/pull_docs.py; this script only reads wiki/search-index.json
   (same origin), scores sections in the browser and writes results with DOM calls (never HTML strings). Filters and the query live in the
   URL hash (#q=...&p=project&t=tag), nothing is stored. On a wiki page it adds a small search box that opens the wiki home with the query. */
(function () {
  'use strict';
  var mode = document.body.getAttribute('data-wiki');
  if (!mode) { return; }
  var base = mode === 'index' ? '' : '../';

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) { e.className = cls; }
    if (text != null) { e.textContent = text; }
    return e;
  }
  function words(s) { return (s.toLowerCase().match(/[a-z0-9_]+/g) || []); }
  function parseHash() {
    var o = { q: '', p: [], t: [] };
    location.hash.replace(/^#/, '').split('&').forEach(function (kv) {
      var i = kv.indexOf('='); if (i < 0) { return; }
      var k = kv.slice(0, i), raw = kv.slice(i + 1).replace(/\+/g, ' '), v = '';
      function dec(x) { try { return decodeURIComponent(x); } catch (e) { return ''; } }
      v = dec(raw);
      if (k === 'q') { o.q = v.slice(0, 100); }
      if (k === 'p' && raw) { o.p = raw.split(',').map(dec).filter(Boolean).slice(0, 20); }
      if (k === 't' && raw) { o.t = raw.split(',').map(dec).filter(Boolean).slice(0, 20); }

    });
    return o;
  }
  function writeHash(st) {
    var parts = [];
    if (st.q) { parts.push('q=' + encodeURIComponent(st.q)); }
    if (st.p.length) { parts.push('p=' + st.p.map(encodeURIComponent).join(',')); }
    if (st.t.length) { parts.push('t=' + st.t.map(encodeURIComponent).join(',')); }
    var h = parts.length ? '#' + parts.join('&') : '';
    if (h !== location.hash) { history.replaceState(null, '', location.pathname + location.search + h); }
  }

  // A small search box on every wiki page: it opens the wiki home with the query.
  if (mode === 'page') {
    var nav = document.querySelector('.wikinav');
    if (nav) {
      var f = el('form', 'wikibar'); f.setAttribute('role', 'search');
      var inp = el('input'); inp.type = 'search'; inp.placeholder = 'search the wiki'; inp.maxLength = 100;
      inp.setAttribute('aria-label', 'Search the wiki');
      f.appendChild(inp);
      f.addEventListener('submit', function (ev) {
        ev.preventDefault();
        location.href = '../index.html#q=' + encodeURIComponent(inp.value.trim().slice(0, 100));
      });
      nav.insertBefore(f, nav.firstChild);
    }
    return;
  }

  var data = null, st = parseHash();
  var searchForm = document.getElementById('wikiform');
  if (searchForm) { searchForm.addEventListener('submit', function (ev) { ev.preventDefault(); }); }
  var input = document.getElementById('wq'), box = document.getElementById('wikifilters'),
      list = document.getElementById('wikiresults'), count = document.getElementById('wikicount');
  if (!input || !box || !list || !count) { return; }
  input.value = st.q;

  function score(e, toks) {
    var title = words(e.t), page = words(e.page), text = words(e.x), s = 0;
    for (var i = 0; i < toks.length; i++) {
      var t = toks[i], hit = 0;
      if (title.indexOf(t) >= 0) { hit += 12; } else if (title.some(function (w) { return w.indexOf(t) === 0; })) { hit += 7; }
      if (page.indexOf(t) >= 0) { hit += 5; }
      var n = 0;
      for (var j = 0; j < text.length && n < 5; j++) { if (text[j] === t) { n += 2; } else if (text[j].indexOf(t) === 0) { n += 1; } }
      hit += n;
      if (!hit) { return 0; } // every word must match
      s += hit;
    }
    return s;
  }
  function snippet(e, toks) {
    var txt = e.x, low = txt.toLowerCase(), at = -1;
    for (var i = 0; i < toks.length && at < 0; i++) { at = low.indexOf(toks[i]); }
    var from = Math.max(0, (at < 0 ? 0 : at) - 50);
    return (from > 0 ? '... ' : '') + txt.slice(from, from + 170) + (from + 170 < txt.length ? ' ...' : '');
  }
  function marked(parent, text, toks) {
    if (!toks.length) { parent.appendChild(document.createTextNode(text)); return; }
    var re = new RegExp('(' + toks.map(function (t) { return t.replace(/[^a-z0-9_]/g, ''); }).filter(Boolean).join('|') + ')', 'ig');
    var last = 0, m;
    while ((m = re.exec(text)) !== null) {
      if (m[0] === '') { re.lastIndex++; continue; }
      parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      parent.appendChild(el('mark', null, m[0]));
      last = m.index + m[0].length;
    }
    parent.appendChild(document.createTextNode(text.slice(last)));
  }
  function toggle(arr, v) { var i = arr.indexOf(v); if (i >= 0) { arr.splice(i, 1); } else { arr.push(v); } }

  function drawFilters(allTags) {
    box.textContent = '';
    function group(label, items, sel, key) {
      var g = el('div', 'fgroup'); g.appendChild(el('span', 'k', label));
      items.forEach(function (it) {
        var b = el('button', sel.indexOf(it.id) >= 0 ? 'on' : '', it.label);
        b.type = 'button'; b.setAttribute('aria-pressed', sel.indexOf(it.id) >= 0 ? 'true' : 'false');
        b.addEventListener('click', function () { toggle(st[key], it.id); run(); });
        g.appendChild(b);
      });
      box.appendChild(g);
    }
    group('project', data.projects.map(function (p) { return { id: p.id, label: p.title }; }), st.p, 'p');
    group('type', allTags.map(function (t) { return { id: t, label: t }; }), st.t, 't');
    if (st.q || st.p.length || st.t.length) {
      var c = el('button', 'clear', 'clear all'); c.type = 'button';
      c.addEventListener('click', function () { st.q = ''; st.p = []; st.t = []; input.value = ''; run(); });
      box.appendChild(c);
    }
  }

  function run() {
    if (!data) { return; }
    st.q = input.value.trim().slice(0, 100);
    writeHash(st);
    var toks = words(st.q), tags = {};
    var unsearchable = st.q && !toks.length;
    data.entries.forEach(function (e) { e.tags.forEach(function (t) { tags[t] = 1; }); });
    drawFilters(Object.keys(tags).sort());
    var res = [];
    data.entries.forEach(function (e) {
      if (st.p.length && st.p.indexOf(e.p) < 0) { return; }
      if (st.t.length && !st.t.some(function (t) { return e.tags.indexOf(t) >= 0; })) { return; }
      var s = toks.length ? score(e, toks) : 1;
      if (s) { res.push({ e: e, s: s }); }
    });
    if (toks.length) { res.sort(function (a, b) { return b.s - a.s; }); }
    list.textContent = '';
    if (unsearchable) { count.textContent = 'No searchable words in "' + st.q + '". Use letters or digits.'; list.appendChild(el('li', 'none', 'Try a word such as a name or a command.')); return; }
    count.textContent = (toks.length || st.p.length || st.t.length ? res.length + ' of ' + data.entries.length : data.entries.length) + ' sections' +
      (st.q ? ' for "' + st.q + '"' : '');
    var shown = res.slice(0, 60);
    shown.forEach(function (r) {
      var li = el('li'), e = r.e;
      var a = el('a'); a.href = e.url;
      marked(a, e.t, toks); li.appendChild(a);
      li.appendChild(el('span', 'where', ' ' + e.p + ' / ' + e.page));
      e.tags.forEach(function (t) { li.appendChild(document.createTextNode(' ')); li.appendChild(el('span', 'tag', t)); });
      var sn = el('span', 'd'); marked(sn, snippet(e, toks), toks); li.appendChild(sn);
      list.appendChild(li);
    });
    if (!res.length) { list.appendChild(el('li', 'none', 'Nothing matches. Try fewer words or clear a filter.')); }
    else if (res.length > shown.length) { list.appendChild(el('li', 'none', 'Showing the first ' + shown.length + '; narrow the search to see the rest.')); }
  }

  input.addEventListener('input', run);
  window.addEventListener('hashchange', function () { var h = parseHash(); st = h; input.value = h.q; run(); });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === '/' && document.activeElement !== input && !/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || '') && !(document.activeElement || {}).isContentEditable) { ev.preventDefault(); input.focus(); }
  });
  fetch(base + 'search-index.json').then(function (r) { if (!r.ok) { throw new Error(String(r.status)); } return r.json(); })
    .then(function (d) { data = d; run(); })
    .catch(function () { count.textContent = 'The search index could not be loaded.'; });
})();
