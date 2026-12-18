// AI Gatecrashers Store — Vanilla JS
(function () {
  'use strict';

  // ================================================================
  // INIT
  // ================================================================

  document.addEventListener('DOMContentLoaded', init);

  function init() {
    setupFilters();
    setupSearch();
    setupSort();
    setupFAQ();
    setupMobileMenu();
    setupSmoothScroll();
    setupFadeAnimations();
    setupScrollTopButton();
  }

  // ================================================================
  // CATEGORY FILTERS
  // ================================================================

  function setupFilters() {
    var pills = document.querySelectorAll('.filter-pill');
    var cards = document.querySelectorAll('.product-card');

    if (!pills.length) return;

    pills.forEach(function (pill) {
      pill.addEventListener('click', function () {
        var category = pill.dataset.filter || pill.dataset.category || 'all';

        pills.forEach(function (p) { p.classList.remove('active'); });
        pill.classList.add('active');

        cards.forEach(function (card) {
          var match = cardMatchesCategory(card, category);
          applyCardVisibility(card, match);
        });
      });
    });
  }

  function cardMatchesCategory(card, category) {
    if (category === 'all') return true;
    var tagsAttr = (card.dataset.tags || card.dataset.category || '').toLowerCase();
    var tags = tagsAttr.split(',').map(function (t) { return t.trim(); });
    return tags.indexOf(category) !== -1;
  }

  function applyCardVisibility(card, visible) {
    if (visible) {
      card.classList.remove('hidden');
      card.style.display = '';
      requestAnimationFrame(function () {
        card.style.opacity = '1';
        card.style.transform = '';
      });
    } else {
      card.style.opacity = '0';
      card.style.transform = 'scale(0.97)';
      setTimeout(function () {
        if (card.style.opacity === '0') {
          card.style.display = 'none';
          card.classList.add('hidden');
        }
      }, 250);
    }
  }

  // ================================================================
  // SEARCH
  // ================================================================

  function setupSearch() {
    var input = document.getElementById('store-search-input');
    if (!input) return;

    var cards = document.querySelectorAll('.product-card');
    var empty = document.getElementById('store-empty');

    function doSearch() {
      var q = (input.value || '').trim().toLowerCase();
      var anyVisible = false;

      cards.forEach(function (card) {
        if (q === '') {
          applyCardVisibility(card, true);
          anyVisible = true;
          return;
        }
        var title = (card.querySelector('.card-title') || {}).textContent || '';
        var desc  = (card.querySelector('.card-desc')  || {}).textContent || '';
        var tags  = card.dataset.tags || '';
        var hay = (title + ' ' + desc + ' ' + tags).toLowerCase();
        var match = hay.indexOf(q) !== -1;
        applyCardVisibility(card, match);
        if (match) anyVisible = true;
      });

      if (empty) empty.style.display = (q !== '' && !anyVisible) ? 'block' : 'none';

      document.querySelectorAll('.category-section').forEach(function (section) {
        var visibleInSection = section.querySelectorAll('.product-card:not(.hidden)').length;
        section.style.display = (q !== '' && visibleInSection === 0) ? 'none' : '';
      });
    }

    var t = null;
    input.addEventListener('input', function () {
      clearTimeout(t);
      t = setTimeout(doSearch, 120);
    });

    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        input.value = '';
        doSearch();
      }
    });
  }

  // ================================================================
  // SORT
  // ================================================================

  function setupSort() {
    var select = document.getElementById('store-sort-select');
    if (!select) return;

    select.addEventListener('change', function () {
      var mode = select.value;
      document.querySelectorAll('[data-category-grid]').forEach(function (grid) {
        var cards = Array.prototype.slice.call(grid.querySelectorAll('.product-card'));
        cards.sort(function (a, b) { return sortFn(a, b, mode); });
        cards.forEach(function (c) { grid.appendChild(c); });
      });
    });
  }

  function sortFn(a, b, mode) {
    switch (mode) {
      case 'price-asc':  return num(a, 'price') - num(b, 'price');
      case 'price-desc': return num(b, 'price') - num(a, 'price');
      case 'newest':     return (b.dataset.date || '').localeCompare(a.dataset.date || '');
      case 'popular':
      default:           return num(b, 'popularity') - num(a, 'popularity');
    }
  }

  function num(el, key) {
    var v = parseFloat(el.dataset[key]);
    return isNaN(v) ? 0 : v;
  }

  // ================================================================
  // FAQ ACCORDION
  // ================================================================

  function setupFAQ() {
    document.querySelectorAll('.faq-section details').forEach(function (detail) {
      detail.addEventListener('toggle', function () {
        if (detail.open) {
          var siblings = detail.parentElement.querySelectorAll('details[open]');
          siblings.forEach(function (other) {
            if (other !== detail) other.open = false;
          });
        }
      });
    });
  }

  // ================================================================
  // MOBILE MENU
  // ================================================================

  function setupMobileMenu() {
    var toggle = document.querySelector('.mobile-menu-toggle');
    var nav    = document.querySelector('.mobile-nav') || document.querySelector('.nav-links');

    if (!toggle || !nav) return;

    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = nav.classList.toggle('active');
      toggle.classList.toggle('active', isOpen);
      toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });

    nav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        nav.classList.remove('active');
        toggle.classList.remove('active');
        toggle.setAttribute('aria-expanded', 'false');
      });
    });

    document.addEventListener('click', function (e) {
      if (nav.classList.contains('active') &&
          !nav.contains(e.target) &&
          !toggle.contains(e.target)) {
        nav.classList.remove('active');
        toggle.classList.remove('active');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // ================================================================
  // SMOOTH SCROLL
  // ================================================================

  function setupSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        var href = a.getAttribute('href');
        if (!href || href === '#') return;
        var target = document.querySelector(href);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  // ================================================================
  // FADE-IN ANIMATIONS
  // ================================================================

  function setupFadeAnimations() {
    if (!('IntersectionObserver' in window)) {
      document.querySelectorAll('.fade-in').forEach(function (el) {
        el.classList.add('visible');
      });
      return;
    }

    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1, rootMargin: '0px 0px -40px 0px' }
    );

    document.querySelectorAll('.fade-in').forEach(function (el) {
      observer.observe(el);
    });
  }

  // ================================================================
  // SCROLL-TO-TOP
  // ================================================================

  function setupScrollTopButton() {
    var btn = document.querySelector('.scroll-top');
    if (!btn) return;

    window.addEventListener('scroll', function () {
      btn.classList.toggle('visible', window.scrollY > 400);
    }, { passive: true });

    btn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

})();
