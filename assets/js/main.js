/* David Naumann & Associates — main.js
 * Vanilla JS (IIFE). Progressive enhancement: every feature degrades cleanly
 * if its target nodes or APIs (e.g. IntersectionObserver) are missing.
 */
(function () {
  'use strict';

  // ---- Helpers -------------------------------------------------------------
  function safe(fn) {
    try { return fn(); } catch (_e) { /* swallow — non-critical */ }
  }

  var reduced = safe(function () {
    return window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }) || false;

  var hasIO = typeof window.IntersectionObserver === 'function';

  // ---- Hero entrance animation --------------------------------------------
  // Hero text words start translated below their line and become visible when
  // the .hero element gets the `.go` class. Trigger shortly after first paint.
  var hero = document.querySelector('.hero');
  if (hero) {
    if (reduced) {
      hero.classList.add('go');
    } else {
      requestAnimationFrame(function () {
        setTimeout(function () { hero.classList.add('go'); }, 80);
      });
    }
  }

  // ---- Header scroll state -------------------------------------------------
  var hdr = document.getElementById('hdr');
  if (hdr) {
    var onScroll = function () {
      hdr.classList.toggle('scrolled', window.scrollY > 4);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // ---- Primary-nav sliding brass indicator --------------------------------
  // Inject a thin brass underline that follows the hovered link, with a soft
  // resting position under the active page link.
  (function(){
    var navP = document.querySelector('.nav-primary');
    if (!navP) return;
    var links = Array.prototype.slice.call(navP.querySelectorAll('a'));
    if (!links.length) return;
    var ind = navP.querySelector('.nav-indicator');
    if (!ind) {
      ind = document.createElement('span');
      ind.className = 'nav-indicator';
      ind.setAttribute('aria-hidden', 'true');
      navP.appendChild(ind);
    }
    function positionTo(el) {
      if (!el) return;
      var navRect = navP.getBoundingClientRect();
      var elRect = el.getBoundingClientRect();
      var w = 18; // visual width of the brass dash
      var x = (elRect.left - navRect.left) + (elRect.width / 2) - (w / 2);
      ind.style.transform = 'translateX(' + x + 'px)';
      ind.style.width = w + 'px';
    }
    function activeLink() {
      return navP.querySelector('a.active') || links[0];
    }
    // Position it once on load (under active link), but stay hidden until hover
    requestAnimationFrame(function(){
      positionTo(activeLink());
      ind.classList.add('ready');
    });
    links.forEach(function(a){
      a.addEventListener('mouseenter', function(){ positionTo(a); });
      a.addEventListener('focus', function(){ positionTo(a); });
    });
    navP.addEventListener('mouseleave', function(){ positionTo(activeLink()); });
    window.addEventListener('resize', function(){ positionTo(activeLink()); });
  })();

  // ---- Scroll progress bar -------------------------------------------------
  var prog = document.getElementById('scroll-prog');
  if (prog) {
    var onProg = function () {
      var doc = document.documentElement;
      var max = (doc.scrollHeight - doc.clientHeight) || 1;
      var pct = Math.min(100, Math.max(0, (window.scrollY / max) * 100));
      prog.style.width = pct + '%';
    };
    window.addEventListener('scroll', onProg, { passive: true });
    window.addEventListener('resize', onProg);
    onProg();
  }

  // ---- Mobile nav toggle ---------------------------------------------------
  var navToggle = document.querySelector('.nav-toggle');
  var mobNav = document.getElementById('mob-nav');
  var mobClose = document.querySelector('.mob-nav-close');
  function openMob() {
    if (!mobNav) return;
    mobNav.classList.add('open');
    mobNav.setAttribute('aria-hidden', 'false');
    if (navToggle) navToggle.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
  }
  function closeMob() {
    if (!mobNav) return;
    mobNav.classList.remove('open');
    mobNav.setAttribute('aria-hidden', 'true');
    if (navToggle) navToggle.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }
  if (navToggle) navToggle.addEventListener('click', openMob);
  if (mobClose) mobClose.addEventListener('click', closeMob);
  if (mobNav) {
    mobNav.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', closeMob);
    });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeMob();
  });

  // ---- Reveal-on-scroll ----------------------------------------------------
  var reveals = document.querySelectorAll('.reveal, .reveal-stagger');
  if (reveals.length) {
    if (hasIO && !reduced) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            e.target.classList.add('in');
            io.unobserve(e.target);
          }
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
      reveals.forEach(function (el) { io.observe(el); });
    } else {
      reveals.forEach(function (el) { el.classList.add('in'); });
    }
  }

  // ---- Counter animation ---------------------------------------------------
  var counters = document.querySelectorAll('[data-counter]');
  if (counters.length) {
    var animate = function (el) {
      var target = parseFloat(el.getAttribute('data-counter')) || 0;
      var dur = 1400;
      var start = performance.now();
      var prefix = el.getAttribute('data-prefix') || '';
      var suffix = el.getAttribute('data-suffix') || '';
      var step = function (now) {
        var p = Math.min(1, (now - start) / dur);
        var eased = 1 - Math.pow(1 - p, 4);
        var val = target * eased;
        var formatted = target % 1 === 0
          ? Math.round(val).toLocaleString()
          : val.toFixed(1);
        el.textContent = prefix + formatted + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    if (hasIO && !reduced) {
      var cio = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            animate(e.target);
            cio.unobserve(e.target);
          }
        });
      }, { threshold: 0.4 });
      counters.forEach(function (el) { cio.observe(el); });
    } else {
      counters.forEach(function (el) {
        var target = parseFloat(el.getAttribute('data-counter')) || 0;
        var prefix = el.getAttribute('data-prefix') || '';
        var suffix = el.getAttribute('data-suffix') || '';
        var formatted = target % 1 === 0
          ? Math.round(target).toLocaleString()
          : target.toFixed(1);
        el.textContent = prefix + formatted + suffix;
      });
    }
  }

  // ---- FAQ accordion -------------------------------------------------------
  document.querySelectorAll('.faq-item').forEach(function (item) {
    var btn = item.querySelector('.faq-q');
    var ans = item.querySelector('.faq-a');
    if (!btn || !ans) return;
    btn.setAttribute('aria-expanded', 'false');
    btn.addEventListener('click', function () {
      var open = item.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });

  // ---- Contact / hero forms (mailto fallback) -----------------------------
  // Both the contact-page form and the hero-side lead form use [data-contact-form]
  // — handle every one. Show an inline thank-you the user can read while their
  // mail client opens.
  document.querySelectorAll('[data-contact-form]').forEach(function (form) {
    form.addEventListener('submit', function () {
      var status = form.querySelector('[data-form-status]');
      if (status) {
        setTimeout(function () {
          status.textContent = 'Thank you. Your message is being sent — we will respond today.';
          status.classList.add('show');
          status.style.display = 'block';
        }, 100);
      }
    });
  });

  // ---- Homepage practice-area hover preview --------------------------------
  // Each .pa-row carries data-num/data-title/data-desc/href. Hovering one swaps
  // the content inside the .practice-preview aside. Touch devices fall back to
  // the row's own link (no preview swap needed).
  (function(){
    var list = document.getElementById('pa-list');
    var preview = document.getElementById('pa-preview');
    if (!list || !preview) return;
    var pvNum = document.getElementById('pv-num');
    var pvTitle = document.getElementById('pv-title');
    var pvDesc = document.getElementById('pv-desc');
    var pvLink = document.getElementById('pv-link');
    if (!pvNum || !pvTitle || !pvDesc) return;
    var rows = Array.prototype.slice.call(list.querySelectorAll('.pa-row'));
    if (!rows.length) return;
    var fadeMs = 160;
    var fadeTimer = null;
    function swap(row){
      if (!row) return;
      var num = row.getAttribute('data-num') || '';
      var title = row.getAttribute('data-title') || '';
      var desc = row.getAttribute('data-desc') || '';
      var href = row.getAttribute('href') || '';
      if (preview.classList.contains('pv-fading')) clearTimeout(fadeTimer);
      preview.classList.add('pv-fading');
      fadeTimer = setTimeout(function(){
        pvNum.textContent = num + ' / Practice';
        pvTitle.textContent = title;
        pvDesc.textContent = desc;
        if (pvLink && href) pvLink.setAttribute('href', href);
        preview.classList.remove('pv-fading');
      }, fadeMs);
    }
    rows.forEach(function(r){
      r.addEventListener('mouseenter', function(){ swap(r); });
      r.addEventListener('focus', function(){ swap(r); });
    });
  })();

  // ---- Glossary search/filter (only loads on glossary.html) ---------------
  var glossary = document.getElementById('glossary');
  if (glossary) {
    var search = document.getElementById('search');
    var clearBtn = document.getElementById('search-clear');
    var catBtns = document.querySelectorAll('#cats button');
    var terms = Array.prototype.slice.call(document.querySelectorAll('.term'));
    var sections = Array.prototype.slice.call(document.querySelectorAll('.letter-section'));
    var alphaLinks = Array.prototype.slice.call(document.querySelectorAll('#alphabet a'));
    var noResults = document.getElementById('no-results');
    var statsEl = document.getElementById('stats');
    var activeCat = 'all';

    terms.forEach(function (t) {
      var n = t.querySelector('.term-name');
      var d = t.querySelector('.term-def');
      if (n) n.setAttribute('data-orig', n.textContent);
      if (d) d.setAttribute('data-orig', d.textContent);
    });

    function escHtml(s) {
      return s.replace(/[&<>]/g, function (c) {
        return c === '&' ? '&amp;' : c === '<' ? '&lt;' : '&gt;';
      });
    }
    function escRe(s) {
      return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }
    // innerHTML below is XSS-safe — orig text is escaped via escHtml().
    function highlight(el, q) {
      var orig = el.getAttribute('data-orig') || el.textContent;
      if (!q) { el.textContent = orig; return; }
      var re = new RegExp('(' + escRe(q) + ')', 'ig');
      el.innerHTML = escHtml(orig).replace(re, '<mark>$1</mark>');
    }

    function filter() {
      var q = (search ? search.value : '').toLowerCase().trim();
      if (clearBtn) clearBtn.classList.toggle('show', q.length > 0);
      var visible = 0;
      var secVis = {};
      terms.forEach(function (t) {
        var n = t.querySelector('.term-name');
        var d = t.querySelector('.term-def');
        var nT = (n.getAttribute('data-orig') || n.textContent).toLowerCase();
        var dT = (d.getAttribute('data-orig') || d.textContent).toLowerCase();
        var cats = (t.getAttribute('data-cats') || '').split(' ');
        var mQ = !q || nT.indexOf(q) >= 0 || dT.indexOf(q) >= 0;
        var mC = activeCat === 'all' || cats.indexOf(activeCat) >= 0;
        var show = mQ && mC;
        t.classList.toggle('hidden', !show);
        if (show) {
          visible++;
          highlight(n, q);
          highlight(d, q);
          var s = t.closest('.letter-section');
          if (s) secVis[s.id] = true;
        }
      });
      sections.forEach(function (s) {
        s.classList.toggle('hidden', !secVis[s.id]);
      });
      if (noResults) noResults.classList.toggle('show', visible === 0);
      if (statsEl) statsEl.textContent = visible;
      alphaLinks.forEach(function (a) {
        var id = (a.getAttribute('href') || '').slice(1);
        var sec = document.getElementById(id);
        if (sec) a.classList.toggle('empty', sec.classList.contains('hidden'));
        else a.classList.add('empty');
      });
    }

    if (search) {
      var deb;
      search.addEventListener('input', function () {
        clearTimeout(deb);
        deb = setTimeout(filter, 80);
      });
    }
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        if (search) { search.value = ''; search.focus(); }
        filter();
      });
    }
    catBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        catBtns.forEach(function (x) { x.classList.remove('active'); });
        b.classList.add('active');
        activeCat = b.getAttribute('data-cat') || 'all';
        filter();
      });
    });
    alphaLinks.forEach(function (a) {
      a.addEventListener('click', function (e) {
        var id = a.getAttribute('href');
        if (!id) return;
        var t = document.querySelector(id);
        if (!t) return;
        e.preventDefault();
        var off =
          (hdr ? hdr.offsetHeight : 0) +
          (document.querySelector('.glossary-controls') || { offsetHeight: 0 }).offsetHeight +
          (document.querySelector('.alphabet-bar') || { offsetHeight: 0 }).offsetHeight +
          12;
        window.scrollTo({
          top: t.getBoundingClientRect().top + window.scrollY - off,
          behavior: reduced ? 'auto' : 'smooth'
        });
      });
    });

    if (hasIO) {
      var spy = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            var id = e.target.id;
            alphaLinks.forEach(function (a) {
              a.classList.toggle('active', a.getAttribute('href') === '#' + id);
            });
          }
        });
      }, { rootMargin: '-200px 0px -65% 0px' });
      sections.forEach(function (s) { spy.observe(s); });
    }
    alphaLinks.forEach(function (a) {
      var id = (a.getAttribute('href') || '').slice(1);
      if (!document.getElementById(id)) a.classList.add('empty');
    });
  }

  // ---- Smooth scroll for in-page anchors ----------------------------------
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var id = a.getAttribute('href');
      if (!id || id.length < 2) return;
      var t = document.querySelector(id);
      if (!t) return;
      e.preventDefault();
      var off = (hdr ? hdr.offsetHeight : 0) + 24;
      window.scrollTo({
        top: t.getBoundingClientRect().top + window.scrollY - off,
        behavior: reduced ? 'auto' : 'smooth'
      });
    });
  });

  // ---- Initial-visit loading screen ---------------------------------------
  // The loader element is injected into every page's <head>+<body>. On the
  // first visit in this browser session it displays briefly while assets
  // load. Subsequent in-session navigations skip it via the loader-skip flag
  // set by the inline <script> in <head>.
  //
  // BULLETPROOF DISMISSAL: The loader MUST come down. We trigger dismissal
  // from multiple paths and a hard 2500ms ceiling so a slow CDN, a missing
  // file:// resource, or any unrelated JS error can never strand the loader.
  try {
    var pageLoader = document.getElementById('page-loader');
    if (pageLoader && !document.documentElement.classList.contains('loader-skip')) {
      var dismissed = false;
      var dismissLoader = function () {
        if (dismissed) return;
        dismissed = true;
        try { pageLoader.classList.add('done'); } catch (_e1) {}
        setTimeout(function () {
          try {
            if (pageLoader && pageLoader.parentNode) {
              pageLoader.parentNode.removeChild(pageLoader);
            }
          } catch (_e2) {}
        }, 650);
        try { sessionStorage.setItem('dnl_visited', '1'); } catch (_e3) {}
      };
      var minHold = 0;
      var hardCeiling = 2500;
      var perfNow = function () {
        return (window.performance && performance.now) ? performance.now() : Date.now();
      };
      var ts = perfNow();
      var fire = function () {
        var elapsed = perfNow() - ts;
        var wait = Math.max(0, minHold - elapsed);
        setTimeout(dismissLoader, wait);
      };
      // Hard ceiling — runs no matter what.
      setTimeout(dismissLoader, hardCeiling);
      // Immediate dismissal — main.js runs at end of body, so DOM is parsed.
      // Fire now, and also on load/DOMContentLoaded as backup paths.
      fire();
      if (document.readyState !== 'complete') {
        window.addEventListener('load', fire);
        document.addEventListener('DOMContentLoaded', fire);
      }
    }
  } catch (_loaderErr) {
    // Last resort: if anything threw while wiring the loader, remove it.
    try {
      var pl = document.getElementById('page-loader');
      if (pl && pl.parentNode) pl.parentNode.removeChild(pl);
    } catch (_e) {}
  }


  // (Custom cursor removed — let the OS cursor be the cursor.)

})();
