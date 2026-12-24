"use strict";
(function () {
  var data = null, sortKey = "pushed", sortSaid = false, showForks = false, conPage = 0;
  var CON_PER_PAGE = 10;
  var META = { "undecuple": 1, "me": 1 };
  var WIKI = { "loom": "loom", "spindle": "spindle", "project-helghast": "helghast", "project-pyrrhus": "pyrrhus", "qwarks-awakening": "qwarks-awakening" };
  var rowsEl = document.getElementById("rows");
  var forksBox = document.getElementById("forks");
  if (forksBox) showForks = forksBox.checked;
  var evEl = document.getElementById("events");
  var conEl = document.getElementById("contrib");

  function time(iso) { var t = iso ? Date.parse(iso) : NaN; return isNaN(t) ? 0 : t; }
  function ago(iso) {
    var t = time(iso);
    if (!t) return "-";
    var s = Math.max(0, (Date.now() - t) / 1000);
    if (s < 90) return "now";
    if (s < 5400) return Math.round(s / 60) + " min ago";
    if (s < 129600) return Math.round(s / 3600) + " h ago";
    return Math.round(s / 86400) + " d ago";
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function link(text, href) {
    var a = el("a", null, text);
    if (/^https:\/\/github\.com\//.test(href || "")) a.href = href;
    return a;
  }
  function num(v) { return v == null ? "?" : String(v); }
  function msg(body, cols, cls, text) {
    body.textContent = "";
    var tr = el("tr"), td = el("td", cls, text);
    td.colSpan = cols;
    tr.appendChild(td);
    body.appendChild(tr);
  }
  var ciRank = { fail: 0, wait: 1, ok: 2, none: 3, unknown: 4 };
  function cmp(a, b) {
    var byName = a.name.localeCompare(b.name);
    switch (sortKey) {
      case "name": return byName;
      case "stars": return ((b.stars || 0) - (a.stars || 0)) || byName;
      case "forks": return ((b.forks || 0) - (a.forks || 0)) || byName;
      case "ci": return (ciRank[a.ci.state] - ciRank[b.ci.state]) || byName;
      case "prs": return ((b.open_prs == null ? -1 : b.open_prs) - (a.open_prs == null ? -1 : a.open_prs)) || byName;
      case "release": return (time(b.release.date) - time(a.release.date)) || byName;
      default: return time(b.pushed_at) - time(a.pushed_at);
    }
  }
  function render() {
    if (!data) return;
    var list = data.repos.filter(function (r) { return showForks || !(r.fork || META[r.name]); }).sort(cmp);
    rowsEl.textContent = "";
    list.forEach(function (r) {
      var tr = el("tr");
      var c1 = el("td");
      c1.appendChild(link(r.name, r.url));
      if (r.fork) c1.appendChild(el("span", "fork", " (fork)"));
      if (r.description) c1.appendChild(el("span", "d", r.description));
      if (WIKI[r.name]) { c1.appendChild(document.createTextNode(" ")); var wa = el("a", "wl", "docs"); wa.href = "wiki/index.html#p=" + WIKI[r.name]; c1.appendChild(wa); }
      tr.appendChild(c1);
      var label = { ok: "pass", fail: "fail", wait: "running", none: "-", unknown: "?" }[r.ci.state];
      var c2 = el("td", r.ci.state, label);
      if (r.ci.total) c2.title = r.ci.summary;
      tr.appendChild(c2);
      tr.appendChild(el("td", null, ago(r.pushed_at)));
      var c4 = el("td");
      if (r.release.tag) c4.appendChild(link(r.release.tag + (r.release.pre ? " (pre)" : ""), r.release.url));
      else c4.appendChild(el("span", "none", r.release.unknown ? "?" : "-"));
      tr.appendChild(c4);
      tr.appendChild(el("td", "n", num(r.stars)));
      tr.appendChild(el("td", "n", num(r.forks)));
      tr.appendChild(el("td", "n", num(r.open_prs)));
      tr.appendChild(el("td", "n", num(r.open_issues)));
      rowsEl.appendChild(tr);
    });
    if (!list.length) msg(rowsEl, 8, "none", "nothing to show");
    var sm = document.getElementById("sortmsg");
    if (sm && sortSaid) sm.textContent = "sorted by " + sortKey + ", " + list.length + " projects";
  }
  function renderContrib() {
    var list = (data.contrib || []).slice().sort(function (a, b) { return time(b.updated) - time(a.updated); });
    var pages = Math.max(1, Math.ceil(list.length / CON_PER_PAGE));
    conPage = Math.min(Math.max(conPage, 0), pages - 1);
    conEl.textContent = "";
    list.slice(conPage * CON_PER_PAGE, (conPage + 1) * CON_PER_PAGE).forEach(function (c) {
      var tr = el("tr");
      var c1 = el("td");
      c1.appendChild(link(c.repo, "https://github.com/" + c.repo));
      tr.appendChild(c1);
      var c2 = el("td");
      c2.appendChild(link((c.pr ? "PR #" : "issue #") + c.number + " " + c.title, c.url));
      tr.appendChild(c2);
      tr.appendChild(el("td", c.state, c.state));
      tr.appendChild(el("td", null, ago(c.updated)));
      conEl.appendChild(tr);
    });
    if (!list.length) msg(conEl, 4, "none", "none found");
    var pager = document.getElementById("cpager");
    pager.hidden = pages < 2;
    document.getElementById("cpage").textContent = "page " + (conPage + 1) + " of " + pages;
    document.getElementById("cprev").disabled = conPage === 0;
    document.getElementById("cnext").disabled = conPage >= pages - 1;
  }
  function renderEvents() {
    var list = data.events.slice().sort(function (a, b) { return time(b.at) - time(a.at); }).slice(0, 20);
    evEl.textContent = "";
    list.forEach(function (e) {
      var li = el("li");
      li.appendChild(el("time", null, ago(e.at)));
      li.appendChild(document.createTextNode(e.what + " "));
      li.appendChild(link(e.repo, "https://github.com/" + e.repo));
      evEl.appendChild(li);
    });
    if (!list.length) evEl.appendChild(el("li", "none", "no public activity"));
  }
  function renderInfo() {
    var stars = 0, last = 0;
    data.repos.forEach(function (r) { stars += r.stars || 0; last = Math.max(last, time(r.pushed_at)); });
    document.getElementById("i-repos").textContent = String(data.repos.length);
    document.getElementById("i-stars").textContent = String(stars);
    document.getElementById("i-last").textContent = last ? ago(new Date(last).toISOString()) : "-";
  }
  function comments(g) {
    var box = document.getElementById("comments");
    if (!box || !g || !/^R_[A-Za-z0-9_-]+$/.test(g.repo_id || "") || !/^DIC_[A-Za-z0-9_-]+$/.test(g.category_id || "") ||
        !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(g.repo || "")) return;
    // nothing is requested from giscus.app until the visitor asks for the comments
    var ask = el("p", "none", "Comments load from giscus.app (it talks to GitHub) only after you click. ");
    var btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Show comments";
    btn.addEventListener("click", function () { box.tabIndex = -1; box.focus(); load(g, box); });
    ask.appendChild(btn);
    box.textContent = "";
    box.appendChild(ask);
  }
  function load(g, box) {
    var s = document.createElement("script");
    s.src = "https://giscus.app/client.js";
    s.async = true;
    s.crossOrigin = "anonymous";
    var attrs = { "data-repo": g.repo, "data-repo-id": g.repo_id, "data-category": String(g.category || ""),
      "data-category-id": g.category_id, "data-mapping": "specific", "data-term": "Site Discussions", "data-strict": "0", "data-reactions-enabled": "1",
      "data-emit-metadata": "0", "data-input-position": "top", "data-theme": "dark_dimmed", "data-lang": "en",
      "data-loading": "lazy" };
    Object.keys(attrs).forEach(function (k) { s.setAttribute(k, attrs[k]); });
    var loaded = false;
    s.addEventListener("load", function () { loaded = true; });
    s.addEventListener("error", function () { commentsFailed(g, box); });
    box.textContent = "";
    box.appendChild(s);
    setTimeout(function () { if (!loaded && !box.querySelector("iframe")) commentsFailed(g, box); }, 8000);
  }
  function commentsFailed(g, box) {
    if (box.querySelector("iframe") || box.getAttribute("data-failed")) return;
    box.setAttribute("data-failed", "1");
    box.textContent = "";
    var p = el("p", "none", "Comments could not load (the comment service may be blocked or down). ");
    p.appendChild(link("Open the discussion on GitHub", "https://github.com/" + g.repo + "/discussions"));
    box.appendChild(p);
  }
  // The project pages use this script too, for the profile box and the extras; they lack the tables below.
  function on(id, name, fn) { var e = document.getElementById(id); if (e) e.addEventListener(name, fn); }
  on("bar", "click", function (ev) {
    var k = ev.target && ev.target.getAttribute && ev.target.getAttribute("data-sort");
    if (!k) return;
    sortKey = k;
    sortSaid = true;
    var bs = document.querySelectorAll("#bar button");
    for (var i = 0; i < bs.length; i++) {
      bs[i].className = bs[i] === ev.target ? "on" : "";
      bs[i].setAttribute("aria-pressed", bs[i] === ev.target ? "true" : "false");
    }
    render();
  });
  on("cprev", "click", function () { conPage--; renderContrib(); });
  on("cnext", "click", function () { conPage++; renderContrib(); });
  on("forks", "change", function (ev) {
    showForks = ev.target.checked;
    render();
  });
  var mainEl = document.querySelector("main");
  var still = window.matchMedia("(prefers-reduced-motion: reduce)");
  function bounce() {
    mainEl.style.transformOrigin = "50% " + (window.scrollY + window.innerHeight - mainEl.getBoundingClientRect().top - window.scrollY) + "px";
    mainEl.classList.remove("bounce");
    void mainEl.offsetWidth;
    mainEl.classList.add("bounce");
  }
  mainEl.addEventListener("animationend", function () { mainEl.classList.remove("bounce"); });
  var flight = 0;
  ["wheel", "touchstart", "keydown"].forEach(function (n) { window.addEventListener(n, function () { flight++; }, { passive: true }); });
  function glide(y, dur, quiet) {
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var to = Math.max(0, Math.min(y, max)), from = window.scrollY, dist = to - from;
    var ms = dur || Math.min(600, 260 + Math.abs(dist) / 8), t0 = 0, mine = ++flight;
    if (!dist) { if (!quiet) bounce(); return; }
    function step(now) {
      if (mine !== flight) return;
      if (!t0) t0 = now;
      var p = Math.min(1, (now - t0) / ms);
      window.scrollTo(0, from + dist * (p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2));
      if (p < 1) requestAnimationFrame(step);
      else { flight++; if (!quiet) bounce(); }
    }
    requestAnimationFrame(step);
  }
  Array.prototype.forEach.call(document.querySelectorAll(".quick a[href^='#']"), function (a) {
    a.addEventListener("click", function (ev) {
      var t = document.getElementById(a.getAttribute("href").slice(1));
      if (!t) return;
      ev.preventDefault();
      if (history.pushState) history.pushState(null, "", a.getAttribute("href"));
      window.dispatchEvent(new Event("hashchange")); // pages that show one section at a time switch to it first
      t.setAttribute("tabindex", "-1");
      t.focus({ preventScroll: true });
      if (still.matches) { t.scrollIntoView(); return; }
      glide(t.getBoundingClientRect().top + window.scrollY);
    });
  });
  var topBtn = document.getElementById("totop");
  function topShown() { topBtn.hidden = window.scrollY < 400; }
  window.addEventListener("scroll", topShown, { passive: true });
  topShown();
  topBtn.addEventListener("click", function () {
    var h = document.querySelector("h1");
    h.setAttribute("tabindex", "-1");
    h.focus({ preventScroll: true });
    if (history.pushState && location.hash) history.pushState(null, "", location.pathname + location.search);
    if (still.matches) { window.scrollTo(0, 0); return; }
    glide(0);
  });
  var supportBtn = document.querySelector(".nfo .btn");
  var confettiOn = false;
  function confetti() {
    var cv = document.createElement("canvas"), dpr = window.devicePixelRatio || 1;
    var w = window.innerWidth, h = window.innerHeight;
    cv.width = w * dpr; cv.height = h * dpr;
    cv.setAttribute("aria-hidden", "true");
    cv.style.cssText = "position:fixed;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:20";
    document.body.appendChild(cv);
    var ctx = cv.getContext("2d");
    ctx.scale(dpr, dpr);
    var colors = ["#a7d8b0", "#e1ffe5", "#ac7f7b", "#997e95", "#8288a0", "#9f9e99"], bits = [], t0 = 0, last = 0;
    for (var i = 0; i < 220; i++) {
      bits.push({ x: rnd(0, w), y: rnd(-h * .35, -10), vx: rnd(-40, 40), vy: rnd(80, 220), s: rnd(6, 12), r: rnd(0, 6.28), vr: rnd(-8, 8),
        c: colors[i % colors.length], d: rnd(0, 6.28) });
    }
    function frame(now) {
      if (!cv.parentNode) return;
      if (!t0) t0 = last = now;
      var dt = Math.min(.05, (now - last) / 1000); last = now;
      ctx.clearRect(0, 0, w, h);
      bits.forEach(function (b) {
        b.vy += 420 * dt;
        b.x += (b.vx + Math.sin(now / 300 + b.d) * 30) * dt;
        b.y += b.vy * dt; b.r += b.vr * dt;
        ctx.save();
        ctx.translate(b.x, b.y); ctx.rotate(b.r);
        ctx.scale(1, Math.cos(now / 150 + b.d));
        ctx.fillStyle = b.c;
        ctx.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2);
        ctx.restore();
      });
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
    return cv;
  }
  if (supportBtn) {
    supportBtn.addEventListener("click", function (ev) {
      var href = supportBtn.href;
      if (still.matches || confettiOn || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey || ev.button !== 0) return;
      if (href.indexOf("https://ko-fi.com/") !== 0) return;
      ev.preventDefault();
      confettiOn = true;
      var cv = confetti();
      window.addEventListener("pageshow", function () { confettiOn = false; if (cv.parentNode) cv.parentNode.removeChild(cv); });
      setTimeout(function () { window.location.href = href; }, 1400);
    });
  }
  var ADS = [
    { c: "pw-dial", w: 250, t: "Free Offer - Web Wanderer", r: [["div", "pw-pre", "DIALUPPY"], ["div", "pw-big", "Free connection"], ["div", "pw-big", "Free modem"], ["div", "", "(it is a rock)"], ["div", "pw-cta", "Click here to find out more"]] },
    { c: "pw-win", w: 290, t: "Advertisement - Pixel Explorer", r: [["div", "pw-redbar", "Enter to WIN!  PRINTOMATIC"], ["div", "pw-blue", "WIN a 1,000,000-pixel Color Printer"], ["div", "", "World's fastest printer for under"], ["div", "pw-price", "$0.00"]] },
    { c: "pw-yougo", w: 300, t: "Special Offer - Try TURBO Free!", r: [["div", "pw-script", "Before you go, did you know..."], ["div", "", "You can add TURBO to your dial-up connection!"], ["div", "pw-small", "Works with any basic modem screech"], ["div", "pw-small", "Built-in protection for your family (mostly)"], ["div", "pw-cta", "GET A FREE TRIAL!  45 days FREE"]] },
    { c: "pw-news", w: 290, t: "What's New - Surfscape", r: [["div", "pw-h", "What's New"], ["div", "pw-li", "Science proves it: cursors drink coffee"], ["div", "pw-li", "Beware: popular bugs do THIS"], ["div", "pw-li", "What was found in the Stone Age cache"], ["div", "pw-li", "Strange space object mystery deepens"], ["div", "pw-li", "Delete this e-mail scam (it is just a joke)"]] },
    { c: "pw-rates", w: 270, t: "Lower your cost - Rates Explorer", r: [["div", "pw-h", "Are you paying too much for semicolons?"], ["div", "pw-green", "Rates are at historic lows!"], ["div", "", "Get free semicolons today"], ["div", "pw-pre", "SEMICOLON DEPOT"]] },
    { c: "pw-iq", w: 260, t: "Quiz-o-matic Tests - Explorer", r: [["div", "pw-h", "Take this free test!"], ["div", "", "The classic IQ and personality quiz:"], ["div", "pw-big", "Which semicolon are you?"], ["div", "pw-cta", "Start now"]] },
    { c: "pw-nap", w: 240, t: "Nap World - 15 FREE GIFTS!", r: [["div", "pw-star", "15 FREE POWER NAPS"], ["div", "", "Try 2 risk-free issues of"], ["div", "pw-pre", "NAP WORLD"], ["div", "pw-cta", "Click here"]] },
    { c: "pw-trip", w: 280, t: "Gnome Network - Explorer", r: [["div", "pw-pre", "ROAMING GNOME"], ["div", "pw-h", "This Week's Top Deals on the Internet"], ["div", "pw-li", "Moon trip, 3 nights ... 0.00"], ["div", "pw-li", "Cheap carrot beans ... 3.99"], ["div", "pw-li", "A nice chair ... 1 pixel"]] },
    { c: "pw-hot", w: 250, t: "Hot! - Explorer", r: [["div", "pw-big pw-hotred", "HOT SINGLE PIXELS IN YOUR AREA"], ["div", "", "They want to meet you"], ["div", "pw-cta", "Click here"]] },
    { c: "pw-visit", w: 270, t: "Congratulations! - Explorer", r: [["div", "pw-h", "Congratulations!"], ["div", "", "You are visitor number NaN"], ["div", "pw-cta", "Click here to claim your prize"], ["div", "pw-small", "(the prize is nothing)"]] }
  ];
  function shuffled(list) {
    var l = list.slice();
    for (var i = l.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = l[i]; l[i] = l[j]; l[j] = t; }
    return l;
  }
  var ADS_MAX = 30, adsLive = [], bannerClicks = 0, lastBannerClick = 0;
  var bannerEl = document.querySelector("svg.banner"), adsMsg = document.getElementById("popmsg");
  function dropAd(ad, now) {
    var i = adsLive.indexOf(ad);
    if (i < 0) return;
    adsLive.splice(i, 1);
    clearTimeout(ad.timer);
    if (now || still.matches) { ad.remove(); return; }
    ad.classList.add("bye");
    ad.addEventListener("transitionend", function () { ad.remove(); }, { once: true });
    setTimeout(function () { ad.remove(); }, 800);
  }
  function spawnAds() {
    shuffled(ADS).forEach(function (spec) {
      var ad = el("div", "pw " + spec.c), bar = el("div", "pw-title"), btns = el("span", "pw-btns"), body = el("div", "pw-body");
      ad.setAttribute("aria-hidden", "true");
      ad.style.width = Math.min(spec.w, window.innerWidth - 16) + "px";
      bar.appendChild(el("span", "pw-ttext", spec.t));
      ["_", "\u25a1", "\u00d7"].forEach(function (g) { btns.appendChild(el("span", "", g)); });
      bar.appendChild(btns);
      spec.r.forEach(function (row) { body.appendChild(el(row[0], row[1], row[2])); });
      body.appendChild(el("div", "pw-tag", "fake ad"));
      ad.appendChild(bar);
      ad.appendChild(body);
      ad.addEventListener("click", function (ev) { dropAd(ev.currentTarget, false); });
      document.body.appendChild(ad);
      var br = bannerEl ? bannerEl.getBoundingClientRect() : null, tries = 0, x, y;
      do {
        x = rnd(8, Math.max(8, window.innerWidth - ad.offsetWidth - 8));
        y = rnd(8, Math.max(8, window.innerHeight - ad.offsetHeight - 8));
        tries++;
      } while (br && tries < 12 && x < br.right && x + ad.offsetWidth > br.left && y < br.bottom && y + ad.offsetHeight > br.top);
      ad.style.left = x + "px";
      ad.style.top = y + "px";
      adsLive.push(ad);
      ad.timer = setTimeout(dropAd.bind(null, ad, false), 5000);
      while (adsLive.length > ADS_MAX) dropAd(adsLive[0], true);
    });
    adsMsg.textContent = "";
    setTimeout(function () { adsMsg.textContent = "Ten joke popups appeared; they go away in 5 seconds."; }, 50);
  }
  if (bannerEl) {
    bannerEl.addEventListener("click", function () {
      var now = Date.now();
      if (now - lastBannerClick > 1500) bannerClicks = 0;
      lastBannerClick = now;
      if (++bannerClicks >= 3) { bannerClicks = 0; spawnAds(); }
    });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") adsLive.slice().forEach(function (ad) { dropAd(ad, true); });
  });
  var wreckBtn = document.getElementById("wreck"), wreckMsg = document.getElementById("wreckmsg");
  function resetLabel() {
    var sha = data && data.build && /^[0-9a-f]{40}$/.test(data.build.sha || "") ? data.build.sha.slice(0, 7) : "main";
    return "git push --force-with-lease origin " + sha + ":main";
  }
  var PUSH_TIP = "What\u2019s the worst that can happen on a Friday?";
  var CRUMBS = "main .banner, .nfo > *, .quick h2, .quick li, section h2, .bar > *, th, #rows tr, #contrib tr, .events li, #cpager > *, #comments > p, footer pre, footer p, .back, section > p, .legend .lg, .action-diagram, .steps li, .ctl, .docs li";
  var crumbs = [], wrecked = false, busy = false;
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function whenDone(anims, fn) {
    var left = anims.length;
    if (!left) { fn(); return; }
    anims.forEach(function (an) { an.onfinish = an.oncancel = function () { if (--left === 0) fn(); }; });
  }
  function tf(dx, dy, rot) { return "translate(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px) rotate(" + rot.toFixed(1) + "deg)"; }
  function fall() {
    var sy = window.scrollY, floor = document.documentElement.scrollHeight - 40, longest = 0, anims = [];
    var mr = mainEl.getBoundingClientRect();
    var list = Array.prototype.map.call(document.querySelectorAll(CRUMBS), function (e) { return { e: e, r: e.getBoundingClientRect() }; })
      .filter(function (p) { return p.r.width && p.r.height; });
    crumbs = [];
    list.forEach(function (p) {
      var r = p.r;
      var dy = floor - rnd(0, 200) - (r.bottom + sy);
      var half = r.width / 2, dx = half * 2 < mr.width ? rnd(mr.left + half, mr.right - half) - (r.left + half) : 0;
      var tilt = Math.max(6, 55 - r.width / 6);
      var rot = rnd(-tilt, tilt), rest = tf(dx, dy, rot), hop = tf(dx, dy - rnd(8, 18), rot);
      var dur = 500 + Math.sqrt(Math.abs(dy)) * 22, delay = rnd(0, 450);
      longest = Math.max(longest, dur + delay);
      var an = p.e.animate([
        { offset: 0, transform: "none", easing: "cubic-bezier(.55,0,.95,.55)" },
        { offset: .84, transform: rest, easing: "cubic-bezier(.1,.5,.4,1)" },
        { offset: .92, transform: hop, easing: "cubic-bezier(.55,0,1,.45)" },
        { offset: 1, transform: rest }
      ], { duration: dur, delay: delay, fill: "both" });
      anims.push(an);
      crumbs.push({ e: p.e, rest: rest, dx: dx, dy: dy, rot: rot, anim: an, kick: null });
    });
    return { anims: anims, longest: longest };
  }
  var lastY = window.scrollY, lastKick = 0, landedAt = 0, touchY = 0, wreckFrom = 0;
  function kick(s) {
    var now = performance.now();
    if (!wrecked || busy || now - landedAt < 500 || now - lastKick < 120 || !(s > 0)) return;
    lastKick = now;
    s = Math.min(1, s);
    crumbs.forEach(function (c) {
      if (c.kick && c.kick.playState === "running") return;
      c.kick = c.e.animate([
        { offset: 0, transform: c.rest, easing: "cubic-bezier(.1,.5,.4,1)" },
        { offset: .4, transform: tf(c.dx + rnd(-70, 70) * s, c.dy - rnd(60, 260) * s, c.rot + rnd(-70, 70) * s), easing: "cubic-bezier(.55,0,1,.45)" },
        { offset: 1, transform: c.rest }
      ], { duration: rnd(700, 1100), delay: rnd(0, 120) });
    });
  }
  window.addEventListener("scroll", function () { var m = Math.abs(window.scrollY - lastY); lastY = window.scrollY; kick(m / 150); }, { passive: true });
  window.addEventListener("wheel", function (ev) { kick(Math.abs(ev.deltaY) * (ev.deltaMode === 1 ? 16 : 1) / 150); }, { passive: true });
  window.addEventListener("touchstart", function (ev) { touchY = ev.touches[0].clientY; }, { passive: true });
  window.addEventListener("touchmove", function (ev) { var y = ev.touches[0].clientY; kick(Math.abs(y - touchY) / 60); touchY = y; }, { passive: true });
  wreckBtn.addEventListener("click", function () {
    if (busy || still.matches) return;
    busy = true;
    wreckBtn.setAttribute("aria-disabled", "true");
    if (!wrecked) {
      document.documentElement.classList.add("wrecked");
      mainEl.inert = true;
      wreckFrom = window.scrollY;
      var f = fall();
      glide(document.documentElement.scrollHeight, f.longest, true);
      whenDone(f.anims, function () {
        var end = document.documentElement.scrollHeight - window.innerHeight;
        if (end - window.scrollY > 2) glide(end, 250, true);
        wrecked = true; busy = false; landedAt = performance.now();
        wreckBtn.textContent = resetLabel();
        wreckBtn.title = "Let\u2019s pretend that never happened.";
        wreckBtn.removeAttribute("aria-disabled");
        wreckMsg.textContent = "The page has fallen apart. Press the button to restore it.";
      });
    } else {
      crumbs.forEach(function (c) { if (c.kick) c.kick.cancel(); });
      var back = crumbs.map(function (c) {
        return c.e.animate([{ transform: c.rest }, { transform: "none" }],
          { duration: rnd(450, 850), delay: rnd(0, 250), easing: "cubic-bezier(.3,0,.2,1)", fill: "both" });
      });
      glide(wreckFrom, 900);
      whenDone(back, function () {
        crumbs.forEach(function (c) { c.anim.cancel(); });
        back.forEach(function (an) { an.cancel(); });
        crumbs = [];
        mainEl.inert = false;
        document.documentElement.classList.remove("wrecked");
        wrecked = false; busy = false;
        wreckBtn.textContent = "git push --force";
        wreckBtn.title = PUSH_TIP;
        wreckBtn.removeAttribute("aria-disabled");
        wreckMsg.textContent = "The page is restored.";
      });
    }
  });
  // Live overlay: status.json is rebuilt by a scheduled workflow that GitHub often delays, so the page also asks the GitHub API (two
  // anonymous calls from the visitor's browser) for stars, forks, last push and recent activity. CI, PRs, releases and contributions
  // stay as of the generated time. A failed call (for example the rate limit) leaves the page as status.json made it.
  function describe(ev) {
    var p = ev.payload || {}, t = ev.type, n, pr;
    if (t === "PushEvent") {
      n = p.size || (p.commits || []).length || 1;
      return "pushed " + n + " commit" + (n !== 1 ? "s" : "") + " to " + String(p.ref || "").replace("refs/heads/", "") + " in";
    }
    if (t === "PullRequestEvent") {
      pr = p.pull_request || {};
      return ((pr.merged || pr.merged_at) ? "merged" : (p.action || "updated")) + " pull request #" + (pr.number || "?") + " in";
    }
    if (t === "IssuesEvent") return (p.action || "updated") + " issue #" + ((p.issue || {}).number || "?") + " in";
    if (t === "IssueCommentEvent") return "commented on #" + ((p.issue || {}).number || "?") + " in";
    if (t === "ReleaseEvent") return (p.action || "published") + " release " + ((p.release || {}).tag_name || "") + " in";
    if (t === "CreateEvent") return "created " + (p.ref_type || "ref") + " in";
    return null;
  }
  function getJSON(url) {
    return fetch(url, { headers: { Accept: "application/vnd.github+json" } })
      .then(function (r) { if (!r.ok) throw new Error("status " + r.status); return r.json(); });
  }
  function live(d) {
    if (!rowsEl || !/^[A-Za-z0-9-]+$/.test(d.user || "")) return;
    var base = "https://api.github.com/users/" + d.user;
    Promise.all([getJSON(base + "/repos?type=owner&per_page=100&sort=pushed"), getJSON(base + "/events/public?per_page=30")])
      .then(function (res) {
        var byName = {};
        d.repos.forEach(function (r) { byName[r.full_name] = r; });
        res[0].forEach(function (g) {
          var r = byName[g.full_name];
          if (!r) return;
          r.stars = g.stargazers_count; r.forks = g.forks_count;
          if (time(g.pushed_at) > time(r.pushed_at)) r.pushed_at = g.pushed_at;
        });
        var evs = [];
        res[1].forEach(function (ev) {
          var what = describe(ev);
          if (what && ev.repo && /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(ev.repo.name || "")) evs.push({ at: ev.created_at, what: what, repo: ev.repo.name });
        });
        if (evs.length) d.events = evs;
        if (rowsEl) { render(); renderEvents(); }
        renderInfo();
        note("live: repositories and activity read from the GitHub API at " + new Date().toISOString().slice(11, 19) + " UTC");
      })
      .catch(function () { note("live update unavailable: showing the generated data"); });
  }
  function mood(hour, day, pushedAt) {
    var ms = Date.now() - pushedAt;
    if (pushedAt && ms >= 0 && ms < 600000) return "fresh push, still warm.";
    if (hour < 5) return "it is late. the builds will still be there in the morning.";
    if (day === 5) return "friday: ship nothing you cannot undo.";
    return "";
  }
  function extras(d) {
    var last = 0, n = 0, stars = 0;
    d.repos.forEach(function (r) { last = Math.max(last, time(r.pushed_at)); n++; stars += r.stars || 0; });
    var st = document.getElementById("stamp"), now = new Date(), m = mood(now.getHours(), now.getDay(), last);
    if (st && rowsEl && m) st.textContent += "\n-- " + m;
    try {
      console.log("%cundecuple", "color:#e1ffe5;background:#101113;padding:2px 6px", n + " repositories, " + stars + " stars, last push " + ago(new Date(last).toISOString()) + ". nothing hidden in here.");
    } catch (e) { /* no console */ }
  }
  var baseTitle = document.title;
  document.addEventListener("visibilitychange", function () {
    document.title = document.hidden ? "undecuple [away]" : baseTitle;
  });
  // Terminal extras, index page only: Konami code or :ansi (colour mode), "?" or ":" opens a command line.
  var eggBar = null, eggOut = null, eggIn = null, eggBack = null, eggTimers = [];
  var KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"], konamiAt = 0;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function toast(text) {
    var t = el("div", "toast", text);
    t.setAttribute("role", "status");
    document.body.appendChild(t);
    setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 4000);
  }
  function ansi() {
    var on = document.documentElement.classList.toggle("ansi");
    toast(on ? "ansi mode on. repeat the code, type :ansi or reload to restore." : "ansi mode off.");
  }
  function say(text) { eggOut.appendChild(el("div", null, text)); eggOut.scrollTop = eggOut.scrollHeight; }
  function closeBar() {
    eggTimers.forEach(clearTimeout); eggTimers = [];
    if (!eggBar) return;
    eggBar.parentNode.removeChild(eggBar);
    eggBar = eggOut = eggIn = null;
    if (eggBack && eggBack.focus) eggBack.focus();
  }
  var COMMANDS = {
    help: function () { say("commands: help, boot, greets, sky, top, forks, credits, ansi, exit (Esc also closes)"); },
    boot: function () {
      var lines = ["undecuple bios 1.0", "memory test: " + data.repos.length + " public repositories ... ok", "reading status.json ... " + (data.errors ? data.errors + " failed calls" : "ok"),
        "mounting github.com ... ok", "no game files found. none expected.", "ready."];
      lines.forEach(function (l, i) { if (reduceMotion) say(l); else eggTimers.push(setTimeout(function () { if (eggOut) say(l); }, 350 * i)); });
    },
    greets: function () { say("greets to: " + data.repos.map(function (r) { return r.name; }).join(", ")); },
    sky: function () {
      var stars = data.repos.reduce(function (n, r) { return n + (r.stars || 0); }, 0), row = "";
      for (var i = 0; i < Math.min(stars, 360); i++) { row += (i * 7 % 5 === 0) ? "+" : "."; if (i % 60 === 59) { say(row); row = ""; } }
      if (row) say(row);
      say(stars + " stars" + (stars > 360 ? " (first 360 drawn)" : ""));
    },
    top: function () {
      data.repos.slice().sort(function (a, b) { return (b.stars || 0) - (a.stars || 0); }).slice(0, 3)
        .forEach(function (r, i) { say((i + 1) + ". " + r.name + "  " + num(r.stars) + " stars"); });
    },
    forks: function () { say(data.repos.reduce(function (n, r) { return n + (r.forks || 0); }, 0) + " forks across " + data.repos.length + " repositories"); },
    credits: function () {
      var by = {};
      (data.contrib || []).forEach(function (c) { var b = by[c.repo] || (by[c.repo] = { m: 0, o: 0 }); if (c.state === "merged") b.m++; else if (c.state === "open") b.o++; });
      var names = Object.keys(by).sort();
      if (!names.length) { say("no credits yet."); return; }
      say("-- end credits --");
      names.forEach(function (n) { say(n + ": " + by[n].m + (by[n].m === 1 ? " patch" : " patches") + " landed, " + by[n].o + " in review"); });
    },
    ansi: ansi,
    exit: function () { closeBar(); }
  };
  function runCommand(raw) {
    var c = raw.replace(/^[:\s]+/, "").trim().toLowerCase();
    say("> " + c);
    if (!c) return;
    if (c === "?") c = "help";
    if (Object.prototype.hasOwnProperty.call(COMMANDS, c)) COMMANDS[c]();
    else say("unknown command: " + c + " (try help)");
  }
  function openBar(first) {
    if (!data) return;
    if (eggBar) { eggIn.focus(); if (first) runCommand(first); return; }
    eggBack = document.activeElement;
    eggBar = el("div", "eggbar");
    eggBar.setAttribute("role", "dialog");
    eggBar.setAttribute("aria-label", "command line");
    eggOut = el("div", "eggout");
    eggOut.setAttribute("role", "log");
    var form = el("form"), lab = el("label", null, ":");
    eggIn = el("input");
    eggIn.type = "text"; eggIn.autocomplete = "off"; eggIn.spellcheck = false; eggIn.setAttribute("aria-label", "command");
    lab.appendChild(eggIn); form.appendChild(lab);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); var v = eggIn.value; eggIn.value = ""; runCommand(v); });
    eggBar.appendChild(eggOut); eggBar.appendChild(form);
    document.body.appendChild(eggBar);
    eggIn.focus();
    if (first) runCommand(first); else say("type help");
  }
  if (rowsEl) {
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") { closeBar(); return; }
      if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
      var t = ev.target, typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
      if (typing) return;
      if ((ev.key === ":" || ev.key === "?") && data) { ev.preventDefault(); openBar(ev.key === "?" ? "help" : null); return; }
      var k = ev.key.length === 1 ? ev.key.toLowerCase() : ev.key;
      konamiAt = k === KONAMI[konamiAt] ? konamiAt + 1 : (k === KONAMI[0] ? 1 : 0);
      if (konamiAt === KONAMI.length) { konamiAt = 0; ansi(); }
    });
    var conHead = document.getElementById("con");
    if (conHead) conHead.addEventListener("click", function (ev) { if (ev.detail === 3) openBar("credits"); });
  }
  function note(text) {
    var st = document.getElementById("stamp");
    if (st) st.textContent = st.textContent.replace(/\nlive[^\n]*$/, "") + "\n" + text;
  }
  // the wiki pages live in sub-folders: their <body> names the way back to the site root in data-root ("../" or "../../")
  var root = /^(\.\.\/){0,2}$/.test(document.body.getAttribute("data-root") || "") ? document.body.getAttribute("data-root") || "" : "";
  fetch(root + "status.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("status " + r.status); return r.json(); })
    .then(function (d) {
      data = d;
      conPage = 0;
      var st = document.getElementById("stamp");
      if (st) st.textContent = "generated " + d.generated.replace("T", " ").replace("Z", " UTC") + " (" + ago(d.generated) + ")  |  " +
        d.repos.length + " public repositories" + (d.errors ? "\n?? " + d.errors + " API calls failed: fields marked ? are unknown" : "");
      var age = (Date.now() - time(d.generated)) / 3600000;
      if (st && age > 3) {
        st.textContent += "\n!! status.json is " + Math.round(age) + " h old: CI, pull requests, releases and contributions may be out of date";
        st.className = "bad";
      }
      if (rowsEl) { render(); renderContrib(); renderEvents(); }
      renderInfo();
      comments(d.giscus);
      extras(d);
      live(d);
    })
    .catch(function (e) {
      if (!rowsEl) return;
      msg(rowsEl, 8, "bad", "could not load status.json: " + e.message);
      msg(conEl, 4, "none", "-");
      evEl.textContent = "";
    });
})();
