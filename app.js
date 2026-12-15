(function () {
  "use strict";

  var data = window.SITE_DATA || { site: {}, treatises: [], lexicon: [], archive: [] };
  var SITE = data.site || {};
  var ENTRIES = data.treatises || [];
  var LEXICON = data.lexicon || [];
  var ARCHIVE = data.archive || [];

  var TREATISES = ENTRIES.filter(function (item) {
    return (item.series || "TECH") === "TECH";
  });

  var CODEX_ENTRIES = ENTRIES.filter(function (item) {
    return item.series === "REF" || item.series === "EPI" || item.series === "ACU";
  });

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

  function buildTreatiseListHTML(list, includeSummaries, useCodexCode) {
    if (!list || !list.length) {
      return '<li class="ledger-item"><span class="ledger-meta">—</span></li>';
    }
    return list
      .map(function (t) {
        var summaryHTML =
          includeSummaries && t.summary
            ? '<p class="ledger-summary">' + escapeHTML(t.summary) + "</p>"
            : "";
        if (useCodexCode) {
          return (
            '<li class="ledger-item">' +
            '  <div class="ledger-row-codex">' +
            '    <span class="ledger-code">' +
            escapeHTML(t.code || t.series) +
            "</span>" +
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
        }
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
      })
      .join("");
  }

  function buildArchiveListHTML(includeNotes) {
    if (!ARCHIVE || !ARCHIVE.length) {
      return '<li class="ledger-item"><span class="ledger-meta">—</span></li>';
    }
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
    document.title = "Zixuan Liang — Manifesto, Codex & Treatises";
    setActiveNav("manifesto");

    var epigraphHTML = SITE.epigraph
      ? '<blockquote class="epigraph">' +
        "  <p>" +
        escapeHTML(SITE.epigraph) +
        "</p>" +
        "</blockquote>"
      : "";

    var manifestoArr = SITE.manifesto || [];
    var manifestoHTML = manifestoArr.length
      ? '<section class="manifesto-prose" aria-label="Research manifesto">' +
        manifestoArr
          .map(function (p) {
            return "  <p>" + escapeHTML(p) + "</p>";
          })
          .join("\n") +
        "</section>"
      : "";

    appEl.innerHTML =
      epigraphHTML +
      manifestoHTML +
      '<section class="ledger-section" aria-labelledby="heading-treatises">' +
      '  <h2 id="heading-treatises" class="section-heading">Section I — Treatises &amp; Working Notes</h2>' +
      '  <ul class="ledger-list">' +
      buildTreatiseListHTML(TREATISES, true, false) +
      "  </ul>" +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-codex">' +
      '  <h2 id="heading-codex" class="section-heading">Section II — Codex (REF · EPI · ACU)</h2>' +
      '  <ul class="ledger-list">' +
      buildTreatiseListHTML(CODEX_ENTRIES, true, true) +
      "  </ul>" +
      "</section>" +
      '<section class="ledger-section" aria-labelledby="heading-archive">' +
      '  <h2 id="heading-archive" class="section-heading">Section III — Formal Archive</h2>' +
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
      buildTreatiseListHTML(TREATISES, true, false) +
      "</ul>";

    renderMath(appEl);
  }

  function renderCodexIndex(activeSeries) {
    var seriesFilter = activeSeries || "ALL";
    document.title = "Codex (REF · EPI · ACU) — Zixuan Liang";
    setActiveNav("codex");

    var filtered =
      seriesFilter === "ALL"
        ? CODEX_ENTRIES
        : CODEX_ENTRIES.filter(function (item) {
            return item.series === seriesFilter;
          });

    var tabs = [
      { id: "ALL", label: "All Series" },
      { id: "REF", label: "REF · 思想录" },
      { id: "EPI", label: "EPI · 读书录" },
      { id: "ACU", label: "ACU · 音乐录" }
    ];

    var filterHTML = tabs
      .map(function (tab) {
        var cls = tab.id === seriesFilter ? "series-tab is-active" : "series-tab";
        return (
          '<button type="button" class="' +
          cls +
          '" data-series="' +
          tab.id +
          '">' +
          tab.label +
          "</button>"
        );
      })
      .join("");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Codex — Reflections, Epistemology &amp; Acoustics</h1>' +
      '  <p class="page-lead">Non-chronological numbered ledger across philosophical axioms (REF), critical reading (EPI), and physical acoustics (ACU). No summaries, no TL;DR.</p>' +
      "</header>" +
      '<div class="series-filter" role="tablist" aria-label="Codex series filter">' +
      filterHTML +
      "</div>" +
      '<ul class="ledger-list">' +
      buildTreatiseListHTML(filtered, true, true) +
      "</ul>";

    var buttons = appEl.querySelectorAll(".series-tab");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener("click", function (ev) {
        renderCodexIndex(ev.currentTarget.getAttribute("data-series"));
      });
    }

    renderMath(appEl);
  }

  function renderLexicon() {
    document.title = "Shibboleth Lexicon — Zixuan Liang";
    setActiveNav("lexicon");

    var itemsHTML = LEXICON.length
      ? LEXICON.map(function (entry) {
          return (
            '<li class="ledger-item">' +
            '  <div class="ledger-row">' +
            '    <span><span class="lexicon-term">' +
            escapeHTML(entry.term) +
            '</span><span class="lexicon-alias">' +
            escapeHTML(entry.alias) +
            "</span></span>" +
            '    <span class="ledger-code">' +
            escapeHTML(entry.code) +
            "</span>" +
            "  </div>" +
            '  <p class="lexicon-def">' +
            escapeHTML(entry.definition) +
            "</p>" +
            "</li>"
          );
        }).join("")
      : '<li class="ledger-item"><span class="ledger-meta">—</span></li>';

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Return to index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Lexicon — Shibboleth &amp; Cross-Domain Vocabulary</h1>' +
      '  <p class="page-lead">Operational definitions transferring imaging, statistical, and acoustic invariants into epistemological coordinates.</p>' +
      "</header>" +
      '<ul class="ledger-list">' +
      itemsHTML +
      "</ul>";

    renderMath(appEl);
  }

  function renderTreatise(slug) {
    var treatise = null;
    for (var i = 0; i < ENTRIES.length; i++) {
      if (ENTRIES[i].slug === slug) {
        treatise = ENTRIES[i];
        break;
      }
    }

    if (!treatise) {
      renderNotFound();
      return;
    }

    document.title = treatise.title + " — Zixuan Liang";
    setActiveNav((treatise.series || "TECH") === "TECH" ? "treatises" : "codex");

    var subtitleHTML = treatise.subtitle
      ? '    <p class="treatise-subtitle">' + escapeHTML(treatise.subtitle) + "</p>"
      : "";

    var listeningHTML = treatise.listening
      ? '<div class="listening-bar" aria-label="Recommended acoustic companion">' +
        '  <span class="listening-label">Recommended Listening</span>' +
        '  <span class="listening-track">' +
        escapeHTML(treatise.listening) +
        "</span>" +
        "</div>"
      : "";

    var returnTarget =
      (treatise.series || "TECH") === "TECH" ? "#/" : "#/codex";
    var returnLabel =
      (treatise.series || "TECH") === "TECH"
        ? "&larr; Return to index"
        : "&larr; Return to codex";

    appEl.innerHTML =
      '<a href="' +
      returnTarget +
      '" class="return-link">' +
      returnLabel +
      "</a>" +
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
      listeningHTML +
      '  <div class="treatise-body">' +
      treatise.body +
      "  </div>" +
      '  <footer class="treatise-endmatter">' +
      '    <a href="' +
      returnTarget +
      '" class="return-link" style="margin-bottom:0;">' +
      returnLabel +
      "</a>" +
      '    <span class="treatise-stamp">Filed ' +
      escapeHTML(treatise.code || treatise.date) +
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
      '  <h1 class="page-title">Formal Archive</h1>' +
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
      '  <p class="page-lead">The requested treatise or codex record does not exist in this ledger.</p>' +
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
    if (normalized === "/codex") {
      return { view: "codex" };
    }
    if (normalized === "/lexicon") {
      return { view: "lexicon" };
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
    } else if (route.view === "codex") {
      renderCodexIndex("ALL");
    } else if (route.view === "lexicon") {
      renderLexicon();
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
