/* =====================================================================
   Trash Talk shared site script
   - injects header + footer + cookie notice
   - the site sets no cookies; the notice dismissal is stored in localStorage
   ===================================================================== */

(function () {
  "use strict";

  var BRAND = "Trash Talk";
  var CONSENT_KEY = "tt_cookie_notice_v1";

  // Resolve relative path prefix so pages in /legal/ still find assets.
  var inSub = /\/legal\//.test(location.pathname);
  var ROOT = inSub ? "../" : "./";

  /* ---------- Header ---------- */
  function headerHTML() {
    var links = [
      ["Home", ROOT + "index.html"],
      ["News", ROOT + "news.html"],
      ["Contact", ROOT + "contact.html"],
      ["Partnership", ROOT + "partnership.html"]
    ];
    var items = links.map(function (l) {
      return '<a href="' + l[1] + '">' + l[0] + "</a>";
    }).join("");
    return (
      '<header class="site-header"><div class="container nav">' +
        '<a class="brand" href="' + ROOT + 'index.html" aria-label="Trash Talk home">' +
          '<img src="' + ROOT + 'assets/img/trash-talk-logo.svg" alt="" width="336" height="64" />' +
        "</a>" +
        '<button class="nav-toggle" aria-label="Menu" aria-expanded="false">☰</button>' +
        '<nav class="nav-links">' + items + "</nav>" +
      "</div></header>"
    );
  }

  /* ---------- Footer ---------- */
  function footerHTML() {
    var year = new Date().getFullYear();
    return (
      '<footer class="site-footer">' +
        '<div class="container footer-grid">' +
          "<div>" +
            "<h4>" + BRAND + "</h4>" +
            '<p style="color:var(--muted);max-width:340px">Your hub for sports news &mdash; ' +
              "football, cricket, NBA, NFL, F1 and more. Scores and headlines, updated daily.</p>" +
          "</div>" +
          "<div><h4>Quick Links</h4><ul>" +
            '<li><a href="' + ROOT + 'index.html">Home</a></li>' +
            '<li><a href="' + ROOT + 'news.html">News</a></li>' +
            '<li><a href="' + ROOT + 'contact.html">Contact</a></li>' +
            '<li><a href="' + ROOT + 'partnership.html">Partnership</a></li>' +
          "</ul></div>" +
          "<div><h4>Legal</h4><ul>" +
            '<li><a href="' + ROOT + 'legal/privacy.html">Privacy Policy</a></li>' +
            '<li><a href="' + ROOT + 'legal/cookies.html">Cookies Policy</a></li>' +
            '<li><a href="' + ROOT + 'legal/disclaimer.html">Disclaimer</a></li>' +
            '<li><a href="' + ROOT + 'legal/dmca.html">DMCA</a></li>' +
          "</ul></div>" +
        "</div>" +
        '<div class="disclaimer-strip container">DISCLAIMER: ' + BRAND +
          " publishes sports news and publicly available score data only. We do not host, " +
          "stream, or distribute any live match footage; highlight videos play from the leagues' official YouTube channels. " +
          "Always verify with official sources.</div>" +
        '<div class="footer-bottom">&copy; ' + year + " " + BRAND +
          '. All rights reserved. &middot; <a href="#" data-cookie-reopen>Cookie notice</a></div>' +
      "</footer>"
    );
  }

  /* ---------- Cookie notice ---------- */
  function cookieHTML() {
    return (
      '<div class="cookie-banner" role="dialog" aria-label="Cookie notice">' +
        "<p>Trash Talk sets no analytics or advertising cookies. We only keep " +
        "this notice's dismissal in your browser's local storage. " +
        'Read our <a href="' + ROOT + 'legal/cookies.html">Cookies Policy</a>.</p>' +
        '<div class="cookie-actions">' +
          '<button class="btn primary" data-dismiss-notice>Got it</button>' +
        "</div>" +
      "</div>"
    );
  }

  /* ---------- Boot ---------- */
  function boot() {
    var mount = function (id, html) {
      var el = document.getElementById(id);
      if (el) el.innerHTML = html;
    };
    mount("site-header", headerHTML());
    mount("site-footer", footerHTML());

    // cookie notice appended to body
    var wrap = document.createElement("div");
    wrap.innerHTML = cookieHTML();
    document.body.appendChild(wrap.firstChild);
    var banner = document.querySelector(".cookie-banner");

    // nav toggle
    var toggle = document.querySelector(".nav-toggle");
    var links = document.querySelector(".nav-links");
    if (toggle && links) {
      toggle.addEventListener("click", function () {
        var open = links.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(open));
      });
    }

    // cookie notice state (drop the old pre-rebrand key if present)
    try { localStorage.removeItem("sh_cookie_consent_v1"); } catch (e0) {}
    var saved = null;
    try { saved = localStorage.getItem(CONSENT_KEY); } catch (e) {}
    if (!saved && banner) {
      banner.classList.add("show");
    }

    // dismiss notice
    document.querySelectorAll("[data-dismiss-notice]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        try { localStorage.setItem(CONSENT_KEY, "dismissed"); } catch (e) {}
        if (banner) banner.classList.remove("show");
      });
    });

    // reopen from footer
    var reopen = document.querySelector("[data-cookie-reopen]");
    if (reopen && banner) {
      reopen.addEventListener("click", function (e) {
        e.preventDefault();
        try { localStorage.removeItem(CONSENT_KEY); } catch (e2) {}
        banner.classList.add("show");
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
