/* The clerk dashboard. Two views behind one switch: a sample view drawn from made-up figures
   (dashboard-sample.json), labeled as such, and this session's counts from this browser tab
   (metrics.js). Every figure is a count. No answer or name is shown.

   Charts: a line chart for change over weeks, columns for a distribution, ranked bars for
   "which most", a stepped list for where filers stop, and one split bar for shares of a whole.
   Each chart writes its numbers as text and has a "Show the numbers" table. */
(function (root) {
  "use strict";
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function sum(a) { return a.reduce(function (x, y) { return x + y; }, 0); }
  function pctN(a, b) { return b ? Math.round((a / b) * 100) : 0; }
  function mins(sec) {
    if (sec < 60) return sec + " sec";
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + " min" + (s ? " " + s + " sec" : "");
  }
  function plural(n, word) { return n + " " + (n === 1 ? word.replace(/s$/, "") : word); }

  /* ---- pieces ---- */
  function spark(values) {
    var max = Math.max.apply(null, values), min = Math.min.apply(null, values), span = max - min || 1, n = values.length;
    var pts = values.map(function (v, i) { return (2 + (i * 96) / (n - 1)).toFixed(1) + "," + (24 - ((v - min) / span) * 20).toFixed(1); });
    return '<svg class="dz-spark" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><polyline points="' + pts.join(" ") + '"/></svg>';
  }
  function tile(value, label, note, sparkValues, tone) {
    return '<div class="dz-tile"><p class="dz-v">' + esc(value) + '</p><p class="dz-l">' + esc(label) + "</p>" +
      (note ? '<p class="dz-n' + (tone ? " " + tone : "") + '">' + esc(note) + "</p>" : "") + (sparkValues ? spark(sparkValues) : "") + "</div>";
  }
  function numbers(head, rows) {
    return '<details class="dz-nums"><summary>Show the numbers</summary><table><thead><tr>' + head.map(function (h) { return '<th scope="col">' + esc(h) + "</th>"; }).join("") + "</tr></thead><tbody>" +
      rows.map(function (r) { return "<tr>" + r.map(function (c, k) { return (k ? "<td>" : '<th scope="row">') + esc(c) + (k ? "</td>" : "</th>"); }).join("") + "</tr>"; }).join("") + "</tbody></table></details>";
  }
  function card(title, sub, body, cls) {
    return '<section class="card dz-chart' + (cls ? " " + cls : "") + '"><h3>' + esc(title) + "</h3>" + (sub ? '<p class="dz-csub">' + esc(sub) + "</p>" : "") + body + "</section>";
  }
  function empty(text) { return '<p class="dz-empty">' + esc(text) + "</p>"; }

  /* Two lines over weeks, one y axis. Each week has a wide hover target that shows both values. */
  function lineChart(labels, series) {
    var W = 640, H = 250, L = 34, R = 118, T = 14, B = 30, n = labels.length;
    var max = Math.max.apply(null, series.map(function (s) { return Math.max.apply(null, s.values); }));
    var top = Math.ceil(max / 4) * 4 || 4, pw = W - L - R, ph = H - T - B;
    function x(i) { return L + (i * pw) / (n - 1); }
    function y(v) { return T + ph - (v / top) * ph; }
    var g = "";
    for (var k = 0; k <= 4; k++) {
      var v = (top / 4) * k;
      g += '<line class="dz-grid-l" x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text class="dz-ax" x="' + (L - 8) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    }
    labels.forEach(function (lb, i) { if (i % 2 === 0 || i === n - 1) g += '<text class="dz-ax" x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="middle">' + esc(lb.replace("Week ", "Wk ")) + "</text>"; });
    series.forEach(function (s, si) {
      var pts = s.values.map(function (v, i) { return x(i).toFixed(1) + "," + y(v).toFixed(1); }).join(" ");
      var lx = x(n - 1), ly = y(s.values[n - 1]);
      g += '<polyline class="dz-line s' + (si + 1) + '" points="' + pts + '"/><circle class="dz-dot s' + (si + 1) + '" cx="' + lx + '" cy="' + ly + '" r="4.5"/>' +
        '<text class="dz-end" x="' + (lx + 10) + '" y="' + (ly + 4) + '">' + esc(s.name) + "</text>";
    });
    labels.forEach(function (lb, i) {
      var tip = lb + ": " + series.map(function (s) { return s.values[i] + " " + s.name.toLowerCase(); }).join(", ");
      g += '<g class="dz-hit" data-tip="' + esc(tip) + '"><line class="dz-cross" x1="' + x(i) + '" x2="' + x(i) + '" y1="' + T + '" y2="' + (T + ph) + '"/>' +
        series.map(function (s, si) { return '<circle class="dz-dot s' + (si + 1) + '" cx="' + x(i) + '" cy="' + y(s.values[i]) + '" r="4"/>'; }).join("") +
        '<rect x="' + (x(i) - pw / (n - 1) / 2) + '" y="' + T + '" width="' + pw / (n - 1) + '" height="' + ph + '"/></g>';
    });
    var legend = '<ul class="dz-legend">' + series.map(function (s, si) { return '<li><span class="dz-sw s' + (si + 1) + '"></span>' + esc(s.name) + "</li>"; }).join("") + "</ul>";
    return legend + '<svg class="dz-svg" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(series.map(function (s) { return s.name; }).join(" and ") + " for each of " + n + " weeks. The numbers are in the table below.") + '">' + g + "</svg>" +
      numbers(["Week"].concat(series.map(function (s) { return s.name; })), labels.map(function (lb, i) { return [lb].concat(series.map(function (s) { return s.values[i]; })); }));
  }
  /* Upright columns for a distribution or a short fixed set. */
  function columns(rows, fmt, mark) {
    var max = rows.reduce(function (m, r) { return Math.max(m, r[1]); }, 0);
    if (!max) return "";
    return '<ol class="dz-cols">' + rows.map(function (r, i) {
      var val = fmt ? fmt(r[1]) : String(r[1]);
      return '<li data-tip="' + esc(r[0] + ": " + val) + '"' + (mark === i ? ' class="mark"' : "") + '><span class="dz-cv">' + esc(val) + '</span><span class="dz-ct"><span class="dz-cb" style="height:' + (r[1] ? Math.max(3, Math.round((r[1] / max) * 100)) : 0) + '%"></span></span><span class="dz-cn">' + esc(r[0]) + "</span></li>";
    }).join("") + "</ol>";
  }
  /* Ranked bars: one measure, one colour, the number written beside each bar. */
  function ranked(rows, unit, fmt) {
    var max = rows.reduce(function (m, r) { return Math.max(m, r[1]); }, 0);
    if (!max) return "";
    return '<ul class="dz-bars">' + rows.map(function (r) {
      var val = fmt ? fmt(r[1]) : (unit ? plural(r[1], unit) : String(r[1]));
      return '<li data-tip="' + esc(r[0] + ": " + val) + '"><span class="dz-name">' + esc(r[0]) + '</span><span class="dz-num">' + esc(val) + '</span><span class="dz-track"><span class="dz-bar" style="width:' + (r[1] ? Math.max(2, Math.round((r[1] / max) * 100)) : 0) + '%"></span></span></li>';
    }).join("") + "</ul>";
  }
  /* Shares of one whole: a single split bar with a gap between parts, and a legend that carries the numbers. */
  function split(rows, unit) {
    var total = sum(rows.map(function (r) { return r[1]; }));
    if (!total) return "";
    return '<div class="dz-split" role="img" aria-label="' + esc(rows.map(function (r) { return r[0] + " " + pctN(r[1], total) + "%"; }).join(", ")) + '">' +
      rows.map(function (r, i) { return r[1] ? '<span class="s' + (i + 1) + '" style="flex:' + r[1] + '" data-tip="' + esc(r[0] + ": " + plural(r[1], unit) + ", " + pctN(r[1], total) + "%") + '"></span>' : ""; }).join("") + "</div>" +
      '<ul class="dz-legend rows">' + rows.map(function (r, i) { return '<li><span class="dz-sw s' + (i + 1) + '"></span><span class="dz-lg-n">' + esc(r[0]) + '</span><span class="dz-lg-v">' + r[1] + '</span><span class="dz-lg-p">' + pctN(r[1], total) + "%</span></li>"; }).join("") + "</ul>";
  }
  /* How many filers were still going after each part, and how many stopped in it. */
  function steps(started, stopped, sentLabel) {
    var left = started, rows = [["Started a petition", started, 0]];
    stopped.forEach(function (s) { left -= s[1]; rows.push(["Finished “" + s[0] + "”", left, s[1]]); });
    rows[rows.length - 1][0] = sentLabel;
    return '<ol class="dz-steps">' + rows.map(function (r) {
      return '<li data-tip="' + esc(r[0] + ": " + r[1] + " of " + started + (r[2] ? ", " + r[2] + " stopped here" : "")) + '"><span class="dz-name">' + esc(r[0]) + '</span><span class="dz-num">' + r[1] + (r[2] ? ' <span class="dz-drop">' + r[2] + " stopped</span>" : "") + '</span><span class="dz-track"><span class="dz-bar" style="width:' + Math.round((r[1] / started) * 100) + '%"></span></span></li>';
    }).join("") + "</ol>";
  }

  function create(o) {
    var el = o.root, S = o.sample, PARTS = o.parts, mode = "sample", tip = null;

    function sampleHtml() {
      var n = S.weeks.length, sent = sum(S.sent), passed = sum(S.passedFirst), returned = sum(S.returned);
      var rate = S.sent.map(function (v, i) { return pctN(S.passedFirst[i], v); });
      var early = pctN(sum(S.passedFirst.slice(0, 4)), sum(S.sent.slice(0, 4))), late = pctN(sum(S.passedFirst.slice(n - 4)), sum(S.sent.slice(n - 4)));
      var fixed = sum(S.fixDays.map(function (r) { return r[1]; })), half = fixed / 2, run = 0, mid = 0;
      S.fixDays.some(function (r, i) { run += r[1]; mid = i; return run >= half; });
      var worst = S.stopped.slice().sort(function (a, b) { return b[1] - a[1]; })[0];
      return '<p class="dz-banner"><span class="dz-tag made">Made up</span> These figures are invented to show what a court would see over ' + esc(S.period) + ". They come from no court and no real filing.</p>" +
        '<div class="dz-tiles">' +
        tile(sent, "petitions sent", "from " + sum(S.sent.slice(0, 4)) + " in the first four weeks to " + sum(S.sent.slice(n - 4)) + " in the last four", S.sent) +
        tile(pctN(passed, sent) + "%", "passed the automatic check the first time", "up from " + early + "% in the first four weeks to " + late + "% in the last four", rate, "good") +
        tile(pctN(returned, sent) + "%", "returned for correction", returned + " of " + sent + " petitions", S.returned.map(function (v, i) { return pctN(v, S.sent[i]); })) +
        tile(S.fixDays[mid][0], "middle time from a return to the fix", fixed + " of " + returned + " returned petitions were fixed") +
        "</div>" +
        '<div class="dz-grid">' +
        card("Petitions each week", "Sent, and of those, how many passed the automatic check the first time", lineChart(S.weeks, [{ name: "Sent", values: S.sent }, { name: "Passed first time", values: S.passedFirst }]), "wide") +
        card("What happened to " + sent + " petitions", "", split([["Accepted the first time", passed], ["Returned for correction", returned], ["Still with the clerk", sent - passed - returned]], "petitions")) +
        card("Where filers stop", S.started + " people started a petition and " + sent + " sent one. Most who stopped did so in “" + worst[0] + "”.", steps(S.started, S.stopped, "Sent the petition")) +
        card("Most often missing", "What the automatic check listed, by number of petitions", ranked(S.missing, "petitions")) +
        card("Time on each part", "Middle time a filer spent, in minutes", columns(S.partMinutes, function (v) { return v + " min"; })) +
        card("Days from a return to the fix", fixed + " returned petitions that were fixed. The darker column holds the middle one.", columns(S.fixDays, null, mid) + numbers(["Days", "Petitions"], S.fixDays)) +
        card("Questions most often marked “I don’t know yet”", "", ranked(S.unknown, "times")) +
        card("How filers asked to be told", "", split(S.channel, "filers")) +
        "</div>";
    }
    function sessionHtml() {
      var m = o.metrics.snapshot();
      var parts = PARTS.map(function (p, k) { return [p.name, m.partSeconds[k]]; });
      var any = m.sent || m.totalSeconds || m.help || m.back || m.unknownTotal;
      return '<p class="dz-banner"><span class="dz-tag live">Counted here</span> Counted in this browser tab since it was opened, and gone when it closes. Only counts are kept: no answer, name or typed text reaches this page.</p>' +
        (any ? "" : '<p class="dz-empty card">Nothing has been counted yet. Log out, sign in as the demo petitioner, answer a few questions and send the petition, then come back.</p>') +
        '<div class="dz-tiles">' +
        tile(m.sent, m.sent === 1 ? "petition sent" : "petitions sent") +
        tile(m.sent ? pctN(m.sentClean, m.sent) + "%" : "None yet", "passed the automatic check the first time", m.sent ? m.sentClean + " of " + m.sent : "") +
        tile(m.returned, "returned for correction") +
        tile(mins(m.totalSeconds), "spent on the petition") +
        tile(m.help, "times a help button was opened") +
        tile(m.unknownTotal, "“I don’t know yet” answers") +
        tile(m.back, "times Back was pressed") +
        "</div>" +
        '<div class="dz-grid">' +
        card("Time spent on each part", "", m.totalSeconds ? columns(parts, mins) : empty("No time on the petition yet.")) +
        card("What the automatic check listed", "", ranked(m.flagged, "times") || empty("No petition has been sent yet.")) +
        card("Questions marked “I don’t know yet”", "", ranked(m.unknown, "times") || empty("No question has been marked yet.")) +
        card("How the filer asked to be told", "", m.sent ? split(m.channel, "filers") : empty("No petition has been sent yet.")) +
        "</div>";
    }
    function render() {
      el.innerHTML = '<div class="dz-switch" role="group" aria-label="Which figures to show">' +
        '<button type="button" data-dz="sample" aria-pressed="' + (mode === "sample") + '">Sample figures</button>' +
        '<button type="button" data-dz="session" aria-pressed="' + (mode === "session") + '">This session</button></div>' +
        '<div class="dz-view" data-mode="' + mode + '">' + (mode === "sample" ? sampleHtml() : sessionHtml()) + "</div>" +
        '<p class="dz-foot">Mouse movement and session recordings are not collected here. A separate tool for test sessions with made-up data is planned.</p>' +
        '<div class="dz-tip" role="status" hidden></div>';
      tip = el.querySelector(".dz-tip");
    }
    el.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-dz]") : null;
      if (!b) return;
      mode = b.getAttribute("data-dz");
      render();
      el.querySelector('[data-dz="' + mode + '"]').focus();
    });
    /* One tooltip for every mark that carries data-tip. */
    el.addEventListener("mousemove", function (e) {
      var t = e.target.closest ? e.target.closest("[data-tip]") : null;
      if (!tip) return;
      if (!t) { tip.hidden = true; return; }
      tip.textContent = t.getAttribute("data-tip");
      tip.hidden = false;
      var w = tip.offsetWidth, x = Math.min(window.innerWidth - w - 12, Math.max(12, e.clientX + 14));
      tip.style.left = x + "px"; tip.style.top = (e.clientY + 16) + "px";
    });
    el.addEventListener("mouseleave", function () { if (tip) tip.hidden = true; });
    return { render: render, show: function (m) { mode = m; render(); } };
  }
  root.DASHBOARD = { create: create };
})(typeof window !== "undefined" ? window : this);
