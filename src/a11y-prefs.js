/* Accessibility settings: what is chosen, where it is kept, and how it is put on the page.
   Runs in <head>, before anything is drawn, so a chosen theme or text size shows from the first
   frame. The panel that changes them is a11y.js.

   Where it is kept: by default in this tab only (sessionStorage), gone when the tab closes, like
   the petition's answers. "Remember on this device" moves it to localStorage. That leaves a trace
   someone else on the device could find, so it is off unless the person turns it on.

   How it is put on the page: attributes and classes on <html> that a11y.css reads.
     data-theme     light | dark (absent: follow the device)      the site's own light and dark themes
     data-contrast  high                                           black, white and yellow, strong borders
     data-color     soft | gray                                    a filter over the whole page
     data-text      1 | 2 | 3                                      --ts, which every px font size is multiplied by (build.py)
     a11y-font, a11y-spacing, a11y-links, a11y-motion              easy-to-read font, wider spacing, links and focus marked, no motion */
window.A11Y_PREFS = (function () {
  "use strict";
  var KEY = "a11y-prefs";
  var DEFAULTS = { theme: "auto", contrast: "standard", color: "full", text: "0", font: false, spacing: false, links: false, motion: false, clickRead: false, rate: "1", voice: "", remember: false };
  var SCALE = { "0": 1, "1": 1.2, "2": 1.4, "3": 1.65 };
  var FONT_URL = "https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap";

  function store(name) { try { return window[name]; } catch (e) { return null; } }
  function read(name) { try { var s = store(name), v = s && s.getItem(KEY); return v ? JSON.parse(v) : null; } catch (e) { return null; } }
  function clean(p) {
    var out = {}, k;
    for (k in DEFAULTS) out[k] = p && typeof p[k] === typeof DEFAULTS[k] ? p[k] : DEFAULTS[k];
    if (!SCALE[out.text]) out.text = "0";
    return out;
  }
  function load() {
    var kept = read("localStorage");
    if (kept) { kept.remember = true; return clean(kept); }
    return clean(read("sessionStorage"));
  }
  /* Writes to one store and removes from the other, so turning "remember" off leaves nothing behind. */
  function save(p) {
    var keep = p.remember ? store("localStorage") : store("sessionStorage"), drop = p.remember ? store("sessionStorage") : store("localStorage");
    try { if (drop) drop.removeItem(KEY); } catch (e) {}
    try { if (keep) keep.setItem(KEY, JSON.stringify(p)); } catch (e) {}
  }
  function attr(el, name, value) { if (value) el.setAttribute(name, value); else el.removeAttribute(name); }
  function loadFont() {
    if (document.getElementById("a11y-font-css")) return;
    var l = document.createElement("link");
    l.id = "a11y-font-css"; l.rel = "stylesheet"; l.href = FONT_URL;
    document.head.appendChild(l);
  }
  function apply(p) {
    var r = document.documentElement;
    attr(r, "data-theme", p.theme === "auto" ? "" : p.theme);
    attr(r, "data-contrast", p.contrast === "high" ? "high" : "");
    attr(r, "data-color", p.color === "full" ? "" : p.color);
    attr(r, "data-text", p.text === "0" ? "" : p.text);
    r.style.setProperty("--ts", String(SCALE[p.text] || 1));
    r.classList.toggle("a11y-font", !!p.font);
    r.classList.toggle("a11y-spacing", !!p.spacing);
    r.classList.toggle("a11y-links", !!p.links);
    r.classList.toggle("a11y-motion", !!p.motion);
    if (p.font) loadFont();  // the easy-to-read font is fetched only when someone turns it on
  }

  var current = load();
  apply(current);
  return {
    DEFAULTS: DEFAULTS,
    get: function () { return clean(current); },
    set: function (p) { current = clean(p); apply(current); save(current); return clean(current); },
    reset: function () { var keep = current.remember; current = clean(null); current.remember = keep; apply(current); save(current); return clean(current); }
  };
})();
