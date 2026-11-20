/* Track view: the nine stages and their smaller updates, drawn from the tracker's data
   (tracker-data.js, rows copied from the design spec). It shows only events it is given;
   it computes no dates and estimates no times. Lookups go to the guide through onLookup. */
(function (root) {
  "use strict";

  var SHORT = ["Sent", "Waiting", "Reviewing", "Needs you", "With a judge", "Correction", "Decision", "Order out", "In force"];
  var LV = { A: 1, B: 2, C: 3 };

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function fmt(iso) {
    var d = new Date(iso);
    var day = d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" }).replace(",", "");
    var h = d.getHours(), m = d.getMinutes();
    return day + ", " + ((h % 12) || 12) + ":" + (m < 10 ? "0" : "") + m + (h < 12 ? " a.m." : " p.m.");
  }

  /* The short form used down the left of the updates list: "Mon 9 Nov, 1:58 p.m." */
  function fmtShort(iso) {
    var d = new Date(iso), h = d.getHours(), m = d.getMinutes();
    return d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }).replace(",", "") + ", " + ((h % 12) || 12) + ":" + (m < 10 ? "0" : "") + m + (h < 12 ? " a.m." : " p.m.");
  }

  function create(opts) {
    var D = opts.D, onLookup = opts.onLookup, onStage = opts.onStage;
    var STAGES = D.STAGES, UP = D.UP, scen = D.SCEN;
    var sel = null, data = null;
    var $ = function (id) { return document.getElementById(id); };

    function help(row, label, time) {
      return '<button class="help" type="button" data-row="' + row + '"' + (time ? ' data-time="1"' : "") + ' data-label="' + esc(label) + '"><i aria-hidden="true">?</i>What is this?</button>';
    }
    function shown(u, lvl) { return !u.courtOnly && LV[u.level] <= LV[lvl]; }
    function compute() {
      var s = scen[$("scenario").value], lvl = $("level").value, by = {};
      s.events.forEach(function (ev, ix) {
        var u = UP[ev[0]]; if (!shown(u, lvl)) return;
        (by[u.stage] = by[u.stage] || []).push({ u: u, t: ev[1], x: ev[2] || {}, ix: ix });
      });
      Object.keys(by).forEach(function (k) { by[k].sort(function (a, b) { return a.t === b.t ? a.ix - b.ix : (a.t < b.t ? 1 : -1); }); });
      data = { s: s, by: by };
    }
    function stateOf(n) {
      var c = data.s.current;
      if (n < c) return (!data.by[n] && (n === 4 || n === 6)) ? "skipped" : "done";
      return n === c ? "current" : "future";
    }
    function render() {
      var s = data.s, c = s.current, cur = STAGES[c - 1];
      $("fnum").textContent = s.num;
      $("fsent").textContent = fmt(s.events[0][1]);
      $("tk-step").textContent = "Stage " + c + " of 9 · Now";
      $("tk-name").textContent = cur.n;
      $("tk-plain").textContent = cur.plain;
      var fix = (data.by[c] || []).filter(function (e) { return e.u.k === "U08"; })[0], fx = $("tk-fix");
      if (fix) { fx.hidden = false; fx.innerHTML = '<span class="fx-l">Fix by</span><span class="fx-d">' + esc(String(fix.x.label).replace(/^Fix by\s+/, "")) + '</span><span class="fx-n">as the notice states</span>'; } else fx.hidden = true;
      var segs = $("segs"); segs.innerHTML = "";
      STAGES.forEach(function (st, i) {
        var n = i + 1, stt = stateOf(n), li = document.createElement("li");
        li.className = "seg " + stt + (n === sel ? " sel" : "");
        var word = { done: "done", skipped: "not needed", current: "now", future: "not yet" }[stt];
        li.innerHTML = '<button type="button" data-seg="' + n + '" aria-pressed="' + (n === sel) + '" aria-label="Stage ' + n + ", " + esc(st.n) + ", " + word + '"><span class="pill"></span><span class="lab"><span class="num">' + n + "</span> <span class=\"lab-t\">" + SHORT[i] + "</span></span></button>";
        segs.appendChild(li);
      });
      detail();
    }
    function detail() {
      var n = sel, st = STAGES[n - 1], stt = stateOf(n), ups = data.by[n] || [];
      var badge = { done: "Done", skipped: "Not needed", current: "Now", future: "Not yet" }[stt];
      var h = '<div class="d-head"><h2>Updates in stage ' + n + '</h2><span class="state' + (stt === "current" ? " now" : "") + '">' + badge + "</span>" + help(st.k, st.n) + "</div>" +
        (n === data.s.current ? "" : '<p class="d-plain"><b>' + esc(st.n) + ".</b> " + esc(st.plain) + "</p>");
      if (st.time) h += '<div class="rule"><span class="rl">Time limit</span><span class="rt">' + st.time + "</span>" + help(st.k, st.n, true) + "</div>";
      if (ups.length) {
        h += '<ol class="ups">';
        ups.forEach(function (e) {
          var label = e.x.label || e.u.text;
          h += '<li class="up"><time datetime="' + e.t + '" title="' + esc(fmt(e.t)) + '">' + fmtShort(e.t) + '</time><div><span class="txt">' + esc(label) + "</span>" + (e.x.detail ? '<span class="more">' + e.x.detail + "</span>" : "") + "</div>" + help(e.u.k, label) + "</li>";
        });
        h += "</ol>";
      } else {
        h += '<p class="empty">' + (stt === "future" ? "Nothing has happened in this stage yet." : stt === "skipped" ? "Your filing did not need this stage." : "No updates in this stage yet.") + "</p>";
      }
      if (n === 3 && stt === "current") h += '<p class="empty">If your filing shows “Receipted”, contact the court or the clerk.</p>';
      $("detail").innerHTML = h;
    }
    function reset() { compute(); sel = data.s.current; render(); if (onStage) onStage(sel); }

    document.addEventListener("click", function (e) {
      var b = e.target.closest("#view-track .help");
      if (b) { onLookup(b.dataset.row, b.dataset.label, !!b.dataset.time); return; }
      var g = e.target.closest("#view-track [data-seg]");
      if (g) { sel = +g.dataset.seg; render(); if (onStage) onStage(sel); var nb = document.querySelector('#view-track [data-seg="' + sel + '"]'); if (nb) nb.focus(); }
    });
    ["scenario", "level"].forEach(function (id) { $(id).addEventListener("change", reset); });

    return {
      reset: reset,
      stage: function () { return sel; },
      addScenario: function (key, s) { scen[key] = s; },
      show: function (key) { $("scenario").value = key; reset(); }
    };
  }

  root.TRACKER = { create: create, esc: esc };
})(typeof window !== "undefined" ? window : this);
