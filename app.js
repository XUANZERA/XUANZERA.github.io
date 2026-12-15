(function () {
  "use strict";

  var data = window.SITE_DATA || { site: {}, treatises: [], archive: [] };
  var SITE = data.site || {};
  var TREATISES = data.treatises || [];
  var ARCHIVE = data.archive || [];

  var appEl = document.getElementById("app");
  var navLinks = document.querySelectorAll(".nav-link");

  function escapeHTML(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderMath(container) {
    if (typeof window.renderMathInElement === "function") {
      window.renderMathInElement(container, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false }
        ],
        throwOnError: false,
        strict: false
      });
    }
  }

  function setActiveNav(routeName) {
    for (var i = 0; i < navLinks.length; i++) {
      var link = navLinks[i];
      var target = link.getAttribute("data-nav");
      if (target === routeName) {
        link.classList.add("is-active");
        link.setAttribute("aria-current", "page");
      } else {
        link.classList.remove("is-active");
        link.removeAttribute("aria-current");
      }
    }
  }

  function buildTreatiseListHTML(includeSummaries) {
    return TREATISES.map(function (t) {
      var summaryHTML =
        includeSummaries && t.summary
          ? '<p class="ledger-summary">' + escapeHTML(t.summary) + "</p>"
          : "";
      return (
        '<li class="ledger-item">' +
        '  <div class="ledger-row">' +
        '    <a href="#/treatise/' +
        encodeURIComponent(t.slug) +
        '" class="ledger-title-link">' +
        escapeHTML(t.title) +
        "</a>" +
        '    <span class="ledger-meta">' +
        escapeHTML(t.date) +
        "</span>" +
        "  </div>" +
        summaryHTML +
        "</li>"
      );
    }).join("");
  }

  function buildArchiveListHTML(includeNotes) {
    return ARCHIVE.map(function (entry) {
      var noteHTML =
        includeNotes && entry.note
          ? '<p class="archive-abstract">' + escapeHTML(entry.note) + "</p>"
          : "";
      var titleNode = entry.url
        ? '<a href="' +
          escapeHTML(entry.url) +
          '" class="ledger-title-link" target="_blank" rel="noopener noreferrer">' +
          escapeHTML(entry.title) +
          "</a>"
        : '<span class="ledger-title-static">' + escapeHTML(entry.title) + "</span>";
      return (
        '<li class="ledger-item">' +
        '  <div class="ledger-row">' +
        "    " +
        titleNode +
        '    <span class="ledger-meta">' +
        escapeHTML(entry.year) +
        "</span>" +
        "  </div>" +
        '  <p class="ledger-venue">' +
        escapeHTML(entry.venue) +
        "</p>" +
        noteHTML +
        "</li>"
      );
    }).join("");
  }

  function renderManifesto() {
    document.title = "Zixuan Liang — Treatises & Working Notes";
    setActiveNav("manifesto");

    var epigraph =
      SITE.epigraph ||
      "“Biological systems do not yield to benchmarks optimized in a vacuum; they yield only to physical invariants and unsparing verification.”";
    var paragraphs = (SITE.manifesto || [])
      .map(function (p) {
        return "  <p>" + escapeHTML(p) + "</p>";
      })
      .join("\n");

    appEl.innerHTML =
      '<blockquote class="epigraph">' +
      "  <p>" +
      escapeHTML(epigraph) +
      "</p>" +
      "</blockquote>" +
      '<section class="manifesto-prose" aria-label="Research manifesto">' +
      paragraphs +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-treatises">' +
      '  <h2 id="heading-treatises" class="section-heading">Section I — Treatises &amp; Working Notes</h2>' +
      '  <ul class="ledger-list">' +
      buildTreatiseListHTML(true) +
      "  </ul>" +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-archive">' +
      '  <h2 id="heading-archive" class="section-heading">Section II — Formal Archive</h2>' +
      '  <ul class="ledger-list">' +
      buildArchiveListHTML(false) +
      "  </ul>" +
      "</section>";

    renderMath(appEl);
  }

  function renderTreatisesIndex() {
    document.title = "Treatises & Working Notes — Zixuan Liang";
    setActiveNav("treatises");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Section I — Treatises &amp; Working Notes</h1>' +
      '  <p class="page-lead">Long-form technical notes interrogating measurement validity, statistical identifiability, and geometric invariants in computational pathology.</p>' +
      "</header>" +
      '<ul class="ledger-list">' +
      buildTreatiseListHTML(true) +
      "</ul>";

    renderMath(appEl);
  }

  function renderTreatise(slug) {
    var treatise = null;
    for (var i = 0; i < TREATISES.length; i++) {
      if (TREATISES[i].slug === slug) {
        treatise = TREATISES[i];
        break;
      }
    }

    if (!treatise) {
      renderNotFound();
      return;
    }

    document.title = treatise.title + " — Zixuan Liang";
    setActiveNav("treatises");

    var subtitleHTML = treatise.subtitle
      ? '    <p class="treatise-subtitle">' + escapeHTML(treatise.subtitle) + "</p>"
      : "";

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      "<article>" +
      '  <header class="treatise-header">' +
      '    <p class="treatise-kicker">' +
      escapeHTML(treatise.number) +
      " &middot; " +
      escapeHTML(treatise.date) +
      "</p>" +
      '    <h1 class="treatise-title">' +
      escapeHTML(treatise.title) +
      "</h1>" +
      subtitleHTML +
      '    <div class="treatise-byline">Zixuan Liang</div>' +
      "  </header>" +
      '  <div class="treatise-body">' +
      treatise.body +
      "  </div>" +
      '  <footer class="treatise-endmatter">' +
      '    <a href="#/" class="return-link" style="margin-bottom:0;">&larr; Return to index</a>' +
      '    <span class="treatise-stamp">Filed ' +
      escapeHTML(treatise.date) +
      "</span>" +
      "  </footer>" +
      "</article>";

    renderMath(appEl);
  }

  function renderArchive() {
    document.title = "Formal Archive — Zixuan Liang";
    setActiveNav("archive");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Section II — Formal Archive</h1>' +
      '  <p class="page-lead">Chronological ledger of formal manuscripts and peer-reviewed publications.</p>' +
      "</header>" +
      '<ul class="ledger-list">' +
      buildArchiveListHTML(true) +
      "</ul>";

    renderMath(appEl);
  }

  function renderNotFound() {
    document.title = "Entry Not Found — Zixuan Liang";
    setActiveNav("");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Entry Not Found</h1>' +
      '  <p class="page-lead">The requested treatise or archive record does not exist in this ledger.</p>' +
      "</header>";
  }

  function parseRoute() {
    var rawHash = window.location.hash || "#/";
    var path = rawHash.replace(/^#/, "");
    if (!path || path === "/") {
      return { view: "manifesto" };
    }
    var normalized = path.replace(/\/+$/, "");
    if (normalized === "/treatises") {
      return { view: "treatises" };
    }
    if (normalized === "/archive") {
      return { view: "archive" };
    }
    if (normalized.indexOf("/treatise/") === 0) {
      var slug = normalized.slice("/treatise/".length);
      return { view: "treatise", slug: decodeURIComponent(slug) };
    }
    return { view: "not_found" };
  }

  function dispatchRoute() {
    var route = parseRoute();
    if (route.view === "manifesto") {
      renderManifesto();
    } else if (route.view === "treatises") {
      renderTreatisesIndex();
    } else if (route.view === "treatise") {
      renderTreatise(route.slug);
    } else if (route.view === "archive") {
      renderArchive();
    } else {
      renderNotFound();
    }
    window.scrollTo(0, 0);
  }

  window.addEventListener("hashchange", dispatchRoute);

  function boot() {
    if (!window.location.hash) {
      if (window.history && window.history.replaceState) {
        window.history.replaceState(null, "", "#/");
      } else {
        window.location.hash = "#/";
      }
    }
    dispatchRoute();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  window.addEventListener("load", function () {
    renderMath(appEl);
  });
})();
