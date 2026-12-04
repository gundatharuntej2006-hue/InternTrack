/* InternTrack motion. No library, no dependency.
   - Content is always in the HTML and visible; this script only animates it in.
   - Everything is skipped when the person asks for reduced motion. */
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var root = document.documentElement;

  /* Live search: typing in the search box narrows the cards on this page at once (Apply filters still
     searches everything on the server). Works with reduced motion too. */
  var list = document.querySelector("[data-filterable]");
  var q = document.querySelector('form[role="search"] input[name="q"]');
  if (list && q) {
    var none = document.querySelector("[data-filter-empty]");
    q.addEventListener("input", function () {
      var term = q.value.trim().toLowerCase(), shown = 0;
      list.querySelectorAll(":scope > li").forEach(function (li) {
        var hit = !term || (li.getAttribute("data-search") || "").indexOf(term) !== -1;
        li.hidden = !hit; if (hit) shown++;
      });
      if (none) none.hidden = shown !== 0;
    });
  }

  function showAll() {
    document.querySelectorAll("[data-reveal]").forEach(function (el) { el.classList.add("is-in"); });
  }
  if (reduce || !("IntersectionObserver" in window)) { showAll(); return; }

  /* Count a number up to its value, once. The final text is already in the HTML. */
  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count") || el.textContent, 10);
    if (!isFinite(target) || target <= 0) return;
    var start = null, dur = Math.min(1400, 500 + target * 6);
    function step(t) {
      if (start === null) start = t;
      var p = Math.min(1, (t - start) / dur), eased = 1 - Math.pow(1 - p, 3);
      el.textContent = String(Math.round(target * eased));
      if (p < 1) requestAnimationFrame(step); else el.textContent = String(target);
    }
    requestAnimationFrame(step);
  }

  /* Reveal on scroll (landing) */
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.classList.add("is-in");
      e.target.querySelectorAll("[data-count]").forEach(countUp);
      io.unobserve(e.target);
    });
  }, { threshold: 0.18, rootMargin: "0px 0px -40px 0px" });
  document.querySelectorAll("[data-reveal]").forEach(function (el) { io.observe(el); });

  /* Journey line draws as the track enters */
  var track = document.querySelector("[data-track]");
  if (track) {
    track.style.setProperty("--progress", "0");
    new IntersectionObserver(function (es, obs) {
      es.forEach(function (e) { if (e.isIntersecting) { track.style.setProperty("--progress", "1"); obs.disconnect(); } });
    }, { threshold: 0.35 }).observe(track);
  }

  /* Hero: one application moves through its real statuses, on a loop */
  var steps = document.querySelectorAll("[data-steps] li"), reason = document.querySelector("[data-reason]");
  if (steps.length && reason) {
    var reasons = ["Application received.", "Strong analysis background.", "Northwind recommends a shortlist.", "Selected after the organisation's recommendation."];
    var i = 0;
    setInterval(function () {
      i = (i + 1) % steps.length;
      steps.forEach(function (li, n) { li.classList.toggle("is-done", n <= i); });
      reason.style.opacity = "0";
      setTimeout(function () { reason.textContent = reasons[i]; reason.style.opacity = "1"; }, 200);
    }, 2200);
  }

  /* App pages: the page's blocks rise in, staggered; count tiles count up */
  if (document.body.classList.contains("has-shell")) {
    var main = document.getElementById("main");
    var blocks = main ? main.querySelectorAll(":scope > h1, :scope > .lead, :scope > p, :scope > .counters > li, :scope > .cards > li, :scope > .panel, :scope > .tablewrap, :scope > form, :scope > .filters, :scope > .empty, :scope > h2, :scope > .timeline, :scope > ul:not(.messages) > li") : [];
    blocks.forEach(function (el, n) {
      if (!el.animate) return;
      el.animate([{ opacity: 0, transform: "translateY(14px)" }, { opacity: 1, transform: "none" }],
        { duration: 520, delay: Math.min(n, 12) * 55, easing: "cubic-bezier(.2,.7,.2,1)", fill: "backwards" });
    });
    document.querySelectorAll(".counters strong").forEach(countUp);
  }

  /* Cards marked data-tilt lean toward the pointer in 3D (mouse only). */
  if (window.matchMedia("(pointer: fine)").matches) {
    document.querySelectorAll("[data-tilt]").forEach(function (card) {
      card.addEventListener("pointermove", function (e) {
        var r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        card.style.transform = "perspective(900px) rotateX(" + (-y * 6).toFixed(2) + "deg) rotateY(" + (x * 8).toFixed(2) + "deg) translateY(-3px)";
      });
      card.addEventListener("pointerleave", function () { card.style.transform = ""; });
    });
  }
})();
