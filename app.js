(function () {
  "use strict";

  var data = window.SITE_DATA || { site: {}, entries: [], lexicon: [] };
  var SITE = data.site || {};
  var ENTRIES = data.entries || data.treatises || [];
  var LEXICON = data.lexicon || [];

  var SERIES_TITLES = {
    REF: "REF · 思想录",
    EPI: "EPI · 读书录",
    ACU: "ACU · 音乐录"
  };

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

  function buildEntryListHTML(list) {
    if (!list || !list.length) {
      return "";
    }
    return list
      .map(function (item) {
        var summaryHTML = item.summary
          ? '<p class="ledger-summary">' + escapeHTML(item.summary) + "</p>"
          : "";
        return (
          '<li class="ledger-item">' +
          '  <div class="ledger-row-codex">' +
          '    <span class="ledger-code">' +
          escapeHTML(item.code || item.series || "") +
          "</span>" +
          '    <a href="#/note/' +
          encodeURIComponent(item.slug) +
          '" class="ledger-title-link">' +
          escapeHTML(item.title) +
          "</a>" +
          '    <span class="ledger-meta">' +
          escapeHTML(item.date || "") +
          "</span>" +
          "  </div>" +
          summaryHTML +
          "</li>"
        );
      })
      .join("");
  }

  function renderHome() {
    document.title = SITE.title || "Zixuan Liang";
    setActiveNav("home");

    var epigraphHTML = SITE.epigraph
      ? '<blockquote class="epigraph"><p>' + escapeHTML(SITE.epigraph) + "</p></blockquote>"
      : "";

    var introArr = SITE.intro || SITE.manifesto || [];
    var introHTML = introArr.length
      ? '<section class="manifesto-prose">' +
        introArr
          .map(function (p) {
            return "<p>" + escapeHTML(p) + "</p>";
          })
          .join("") +
        "</section>"
      : "";

    var listHTML = buildEntryListHTML(ENTRIES);
    var entriesSection = listHTML
      ? '<section class="ledger-section"><ul class="ledger-list">' + listHTML + "</ul></section>"
      : "";

    appEl.innerHTML = epigraphHTML + introHTML + entriesSection;
    renderMath(appEl);
  }

  function renderSeries(seriesKey) {
    var title = SERIES_TITLES[seriesKey] || seriesKey;
    document.title = title + " — " + (SITE.title || "Zixuan Liang");
    setActiveNav(seriesKey.toLowerCase());

    var filtered = ENTRIES.filter(function (item) {
      return (item.series || "").toUpperCase() === seriesKey;
    });

    var listHTML = buildEntryListHTML(filtered);
    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">' +
      escapeHTML(title) +
      "</h1>" +
      "</header>" +
      (listHTML
        ? '<ul class="ledger-list">' + listHTML + "</ul>"
        : "");

    renderMath(appEl);
  }

  function renderLexicon() {
    document.title = "Lexicon — " + (SITE.title || "Zixuan Liang");
    setActiveNav("lexicon");

    var itemsHTML = LEXICON.length
      ? '<ul class="ledger-list">' +
        LEXICON.map(function (entry) {
          return (
            '<li class="ledger-item">' +
            '  <div class="ledger-row">' +
            '    <span><span class="lexicon-term">' +
            escapeHTML(entry.term) +
            '</span>' +
            (entry.alias
              ? '<span class="lexicon-alias">' + escapeHTML(entry.alias) + "</span>"
              : "") +
            "</span>" +
            '    <span class="ledger-code">' +
            escapeHTML(entry.code || "") +
            "</span>" +
            "  </div>" +
            (entry.definition
              ? '<p class="lexicon-def">' + escapeHTML(entry.definition) + "</p>"
              : "") +
            "</li>"
          );
        }).join("") +
        "</ul>"
      : "";

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Lexicon</h1>' +
      "</header>" +
      itemsHTML;

    renderMath(appEl);
  }

  function renderEntry(slug) {
    var entry = null;
    for (var i = 0; i < ENTRIES.length; i++) {
      if (ENTRIES[i].slug === slug) {
        entry = ENTRIES[i];
        break;
      }
    }

    if (!entry) {
      renderNotFound();
      return;
    }

    var series = (entry.series || "").toUpperCase();
    document.title = entry.title + " — " + (SITE.title || "Zixuan Liang");
    setActiveNav(series ? series.toLowerCase() : "home");

    var kickerParts = [];
    if (entry.code) kickerParts.push(entry.code);
    if (entry.date) kickerParts.push(entry.date);
    var kickerHTML = kickerParts.length
      ? '<p class="treatise-kicker">' + escapeHTML(kickerParts.join(" · ")) + "</p>"
      : "";

    var subtitleHTML = entry.subtitle
      ? '<p class="treatise-subtitle">' + escapeHTML(entry.subtitle) + "</p>"
      : "";

    var listeningHTML = entry.listening
      ? '<div class="listening-bar" aria-label="Recommended Listening">' +
        '  <span class="listening-label">Recommended Listening</span>' +
        '  <span class="listening-track">' +
        escapeHTML(entry.listening) +
        "</span>" +
        "</div>"
      : "";

    var backHash = SERIES_TITLES[series] ? "#/" + series.toLowerCase() : "#/";

    appEl.innerHTML =
      '<a href="' +
      backHash +
      '" class="return-link">&larr; Return</a>' +
      "<article>" +
      '  <header class="treatise-header">' +
      kickerHTML +
      '    <h1 class="treatise-title">' +
      escapeHTML(entry.title) +
      "</h1>" +
      subtitleHTML +
      '    <div class="treatise-byline">' +
      escapeHTML(SITE.title || "Zixuan Liang") +
      "</div>" +
      "  </header>" +
      listeningHTML +
      '  <div class="treatise-body">' +
      entry.body +
      "  </div>" +
      '  <footer class="treatise-endmatter">' +
      '    <a href="' +
      backHash +
      '" class="return-link" style="margin-bottom:0;">&larr; Return</a>' +
      (entry.code || entry.date
        ? '<span class="treatise-stamp">' + escapeHTML(entry.code || entry.date) + "</span>"
        : "") +
      "  </footer>" +
      "</article>";

    renderMath(appEl);
  }

  function renderNotFound() {
    document.title = "404 — " + (SITE.title || "Zixuan Liang");
    setActiveNav("");

    appEl.innerHTML =
      '<a href="#/" class="return-link">&larr; Index</a>' +
      '<header class="page-intro">' +
      '  <h1 class="page-title">Not Found</h1>' +
      "</header>";
  }

  function parseRoute() {
    var rawHash = window.location.hash || "#/";
    var path = rawHash.replace(/^#/, "");
    if (!path || path === "/") {
      return { view: "home" };
    }
    var normalized = path.replace(/\/+$/, "");
    if (normalized === "/ref") return { view: "series", series: "REF" };
    if (normalized === "/epi") return { view: "series", series: "EPI" };
    if (normalized === "/acu") return { view: "series", series: "ACU" };
    if (normalized === "/lexicon") return { view: "lexicon" };
    if (normalized.indexOf("/note/") === 0) {
      return { view: "entry", slug: decodeURIComponent(normalized.slice("/note/".length)) };
    }
    if (normalized.indexOf("/treatise/") === 0) {
      return { view: "entry", slug: decodeURIComponent(normalized.slice("/treatise/".length)) };
    }
    return { view: "not_found" };
  }

  function dispatchRoute() {
    var route = parseRoute();
    if (route.view === "home") {
      renderHome();
    } else if (route.view === "series") {
      renderSeries(route.series);
    } else if (route.view === "lexicon") {
      renderLexicon();
    } else if (route.view === "entry") {
      renderEntry(route.slug);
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
