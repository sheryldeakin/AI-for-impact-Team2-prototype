/* The clerk dashboard. Two views behind one switch: a sample view drawn from made-up figures
   (dashboard-sample.json), labeled as such, and this session's counts from this browser tab
   (metrics.js). Every figure is a count. No answer or name is shown.

   The sample view has five tabs. Overview holds the headline numbers, the weekly chart, what
   changed between the first and last four weeks, and three short panels that each lead to a
   tab. Each other tab has summary numbers, its main chart and a table of the same numbers.

   Every number on the page is worked out here from the lists in the sample file. Nothing is typed
   in, so a headline can never disagree with the table under it.

   Chart colours: navy for the main series, gold for the one thing the text calls out or the
   second series, grey for the rest. A change is marked with an arrow and words, never colour alone. */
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
  function vals(rows) { return rows.map(function (r) { return r[1]; }); }

  /* ---- pieces ---- */
  function spark(values, cls) {
    var max = Math.max.apply(null, values), min = Math.min.apply(null, values), span = max - min || 1, n = values.length;
    var pts = values.map(function (v, i) { return ((i * 200) / (n - 1)).toFixed(1) + "," + (32 - ((v - min) / span) * 28).toFixed(1); });
    return '<svg class="dz-spark' + (cls ? " " + cls : "") + '" viewBox="0 0 200 36" preserveAspectRatio="none" aria-hidden="true"><polyline points="' + pts.join(" ") + '"/></svg>';
  }
  /* A change between two periods. kind is "good", "worse" or "same"; the arrow and the words carry it. */
  function chip(kind, arrow, text, words) {
    return '<span class="dz-chip ' + kind + '"><span aria-hidden="true">' + arrow + " </span>" + esc(text) + '<span class="sr"> ' + esc(words) + "</span></span>";
  }
  function tile(label, value, note, o) {
    o = o || {};
    return '<div class="dz-tile"><p class="dz-l">' + esc(label) + '</p><p class="dz-vrow"><span class="dz-v">' + esc(value) + "</span>" + (o.chip || "") + "</p>" +
      (o.spark ? spark(o.spark, o.sparkCls) : "") + (note ? '<p class="dz-n">' + esc(note) + "</p>" : "") + "</div>";
  }
  function table(head, rows, o) {
    o = o || {};
    return '<div class="dz-tw" tabindex="0" role="region" aria-label="Table of the numbers, scrolls sideways on a small screen"><table class="dz-table"><thead><tr>' + head.map(function (h, k) { return '<th scope="col"' + (k ? ' class="num"' : "") + ">" + esc(h) + "</th>"; }).join("") + "</tr></thead><tbody>" +
      rows.map(function (r, i) { return "<tr" + (o.mark && o.mark(i) ? ' class="hl"' : "") + ">" + r.map(function (c, k) { return (k ? '<td class="num">' : '<th scope="row">') + esc(c) + (k ? "</td>" : "</th>"); }).join("") + "</tr>"; }).join("") + "</tbody></table></div>";
  }
  function numbers(head, rows) { return '<details class="dz-nums"><summary>Show the numbers</summary>' + table(head, rows) + "</details>"; }
  function card(title, sub, body, cls, link) {
    return '<section class="card dz-chart' + (cls ? " " + cls : "") + '"><div class="dz-ch"><div><h3>' + esc(title) + "</h3>" + (sub ? '<p class="dz-csub">' + esc(sub) + "</p>" : "") + "</div>" +
      (link ? '<button type="button" class="link" data-tab="' + link[1] + '">' + esc(link[0]) + ' <span aria-hidden="true">→</span></button>' : "") + "</div>" + body + "</section>";
  }
  function empty(text, how) { return '<div class="dz-empty"><p>' + esc(text) + "</p>" + (how ? "<p>" + esc(how) + "</p>" : "") + "</div>"; }
  function legend(items) { return '<ul class="dz-legend">' + items.map(function (it) { return '<li><span class="dz-sw ' + it[0] + '"></span>' + esc(it[1]) + "</li>"; }).join("") + "</ul>"; }

  /* Each week's petitions as one bar, split by what happened at the check, with the first-time
     pass rate as a line read against the right-hand axis. One wide hover target per week. */
  function weekChart(S) {
    var W = 760, H = 250, L = 36, R = 44, T = 10, B = 28, n = S.weeks.length, pw = W - L - R, ph = H - T - B;
    var top = Math.ceil(Math.max.apply(null, S.sent) / 4) * 4 || 4, slot = pw / n, bw = slot * 0.56;
    function y(v) { return T + ph - (v / top) * ph; }
    function yr(p) { return T + ph - (p / 100) * ph; }
    var g = "", k;
    for (k = 0; k <= 4; k++) {
      var v = (top / 4) * k;
      g += '<line class="dz-grid-l" x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text class="dz-ax" x="' + (L - 8) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + '</text><text class="dz-ax" x="' + (W - R + 8) + '" y="' + (y(v) + 4) + '">' + (k * 25) + "%</text>";
    }
    var pts = [];
    S.weeks.forEach(function (wk, i) {
      var x = L + slot * i + (slot - bw) / 2, p = S.passedFirst[i], r = S.returned[i], w = S.sent[i] - p - r, rate = pctN(p, S.sent[i]);
      var y1 = y(p), y2 = y(p + r), y3 = y(p + r + w);
      g += '<rect class="dz-b a" x="' + x.toFixed(1) + '" y="' + y1.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0, y(0) - y1).toFixed(1) + '"/>' +
        '<rect class="dz-b b" x="' + x.toFixed(1) + '" y="' + y2.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0, y1 - y2 - 2).toFixed(1) + '"/>' +
        (w ? '<rect class="dz-b c" x="' + x.toFixed(1) + '" y="' + y3.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(0, y2 - y3 - 2).toFixed(1) + '"/>' : "") +
        '<text class="dz-ax" x="' + (x + bw / 2).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle">' + (i + 1) + "</text>";
      pts.push((x + bw / 2).toFixed(1) + "," + yr(rate).toFixed(1));
    });
    var last = pts[n - 1].split(",");
    g += '<polyline class="dz-line rate" points="' + pts.join(" ") + '"/><circle class="dz-dot rate" cx="' + last[0] + '" cy="' + last[1] + '" r="4.5"/>';
    S.weeks.forEach(function (wk, i) {
      var p = S.passedFirst[i], r = S.returned[i], w = S.sent[i] - p - r;
      var tip = wk + ": " + S.sent[i] + " sent, " + p + " passed first time, " + r + " returned, " + w + " still with the clerk. First-time pass rate " + pctN(p, S.sent[i]) + "%.";
      g += '<g class="dz-hit" data-tip="' + esc(tip) + '"><rect x="' + (L + slot * i).toFixed(1) + '" y="' + T + '" width="' + slot.toFixed(1) + '" height="' + ph + '"/></g>';
    });
    return legend([["a", "Passed first time"], ["b", "Returned"], ["c", "Still with the clerk"], ["rate", "First-time pass rate"]]) +
      '<svg class="dz-svg" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Petitions for each of ' + n + ' weeks, split by what happened at the check, with the first-time pass rate. The numbers are in the table below.">' + g + "</svg>" +
      numbers(["Week", "Sent", "Passed first time", "Returned", "Still with the clerk", "First-time pass rate"], S.weeks.map(function (wk, i) {
        return [wk, S.sent[i], S.passedFirst[i], S.returned[i], S.sent[i] - S.passedFirst[i] - S.returned[i], pctN(S.passedFirst[i], S.sent[i]) + "%"];
      }));
  }
  /* Before and after: a hollow dot for the earlier period and a solid one for the later, on one track. */
  function dumbbell(rows) {
    return '<ul class="dz-db">' + rows.map(function (r) {
      var track = "";
      if (r.max) {
        var a = (r.a / r.max) * 100, b = (r.b / r.max) * 100;
        track = '<span class="dz-dbt" aria-hidden="true"><span class="dz-dbl" style="left:' + Math.min(a, b) + "%;width:" + Math.abs(b - a) + '%"></span><span class="dz-dbd was" style="left:' + a + '%"></span><span class="dz-dbd now" style="left:' + b + '%"></span></span>';
      }
      return "<li><span class=\"dz-name\">" + esc(r.name) + "</span>" + track + '<span class="dz-dbv"><span>' + esc(r.at) + '</span><span aria-hidden="true"> → </span><span class="sr"> then </span><b>' + esc(r.bt) + "</b></span></li>";
    }).join("") + "</ul>";
  }
  /* Ranked bars: sorted, one measure, the number beside each bar. mark is the row the text calls out. */
  function ranked(rows, unit, fmt, mark) {
    var max = rows.reduce(function (m, r) { return Math.max(m, r[1]); }, 0);
    if (!max) return "";
    return '<ul class="dz-bars">' + rows.map(function (r, i) {
      var val = fmt ? fmt(r[1]) : String(r[1]);
      return '<li data-tip="' + esc(r[0] + ": " + (unit ? plural(r[1], unit) : val)) + '"' + (mark === i ? ' class="mark"' : "") + '><span class="dz-name">' + esc(r[0]) + '</span><span class="dz-num">' + esc(val) + '</span><span class="dz-track"><span class="dz-bar" style="width:' + (r[1] ? Math.max(2, Math.round((r[1] / max) * 100)) : 0) + '%"></span></span></li>';
    }).join("") + "</ul>";
  }
  /* Upright columns for a distribution or a short fixed set. mark is the bin the text refers to. */
  function columns(rows, fmt, mark) {
    var max = rows.reduce(function (m, r) { return Math.max(m, r[1]); }, 0);
    if (!max) return "";
    return '<ol class="dz-cols">' + rows.map(function (r, i) {
      var val = fmt ? fmt(r[1]) : String(r[1]);
      return '<li data-tip="' + esc(r[0] + ": " + val) + '"' + (mark === i ? ' class="mark"' : "") + '><span class="dz-cv">' + esc(val) + '</span><span class="dz-ct"><span class="dz-cb" style="height:' + (r[1] ? Math.max(3, Math.round((r[1] / max) * 100)) : 0) + '%"></span></span><span class="dz-cn">' + esc(r[0]) + "</span></li>";
    }).join("") + "</ol>";
  }
  /* Three or fewer parts of one whole: a single bar, and rows that carry the count and the share. */
  function split(rows, unit) {
    var total = sum(vals(rows));
    if (!total) return "";
    var cls = ["a", "b", "c"];
    return '<div class="dz-split" role="img" aria-label="' + esc(rows.map(function (r) { return r[0] + " " + pctN(r[1], total) + "%"; }).join(", ")) + '">' +
      rows.map(function (r, i) { return r[1] ? '<span class="' + cls[i] + '" style="flex:' + r[1] + '" data-tip="' + esc(r[0] + ": " + plural(r[1], unit) + ", " + pctN(r[1], total) + "%") + '"></span>' : ""; }).join("") + "</div>" +
      '<ul class="dz-legend rows">' + rows.map(function (r, i) { return '<li><span class="dz-sw ' + cls[i] + '"></span><span class="dz-lg-n">' + esc(r[0]) + '</span><span class="dz-lg-v">' + r[1] + '</span><span class="dz-lg-p">' + pctN(r[1], total) + "%</span></li>"; }).join("") + "</ul>";
  }
  /* How many filers were still going after each part. The striped piece is those who stopped there. */
  function funnel(started, stopped) {
    var left = started, rows = [["Started", started, 0]];
    stopped.forEach(function (s) { left -= s[1]; rows.push(["After “" + s[0] + "”", left, s[1]]); });
    return '<ol class="dz-steps">' + rows.map(function (r) {
      return '<li data-tip="' + esc(r[0] + ": " + r[1] + " of " + started + " still going" + (r[2] ? ", " + r[2] + " stopped here" : "")) + '"><span class="dz-name">' + esc(r[0]) + '</span><span class="dz-track"><span class="dz-bar" style="width:' + ((r[1] / started) * 100).toFixed(1) + '%"></span>' +
        (r[2] ? '<span class="dz-gone" style="width:' + ((r[2] / started) * 100).toFixed(1) + '%"></span>' : "") + '</span><span class="dz-num">' + r[1] + '</span><span class="dz-drop">' + (r[2] ? "−" + r[2] : "") + "</span></li>";
    }).join("") + "</ol>";
  }

  var STATUSES = ["Accepted the first time", "Returned, waiting on the filer", "Fixed and accepted", "With the clerk"];
  var ST_CLS = ["a", "b", "ok", "c"];
  /* One row per petition, built from the weekly lists so the table always agrees with the charts.
     In each week the first petitions passed the first time, the next were returned, and the rest
     are still with the clerk. Returned petitions count as fixed, oldest first, until the days-to-fix
     list is used up; the newest returned ones are still waiting on the filer. */
  function petitions(S) {
    var out = [], num = 0, fixedLeft = sum(vals(S.fixDays)), days = [], itemsLeft = sum(vals(S.missing));
    S.fixDays.forEach(function (r) { for (var k = 0; k < r[1]; k++) days.push(r[0]); });
    var returnedTotal = sum(S.returned), two = Math.max(0, itemsLeft - returnedTotal), seenReturned = 0;
    S.weeks.forEach(function (wk, i) {
      for (var k = 0; k < S.sent[i]; k++) {
        num += 1;
        var p = { id: "S-" + ("000" + num).slice(-4), week: wk, status: 3, listed: 0, fix: null };
        if (k < S.passedFirst[i]) p.status = 0;
        else if (k < S.passedFirst[i] + S.returned[i]) {
          p.listed = seenReturned < two ? 2 : 1;
          if (fixedLeft > 0) { p.status = 2; p.fix = days[(seenReturned * 7) % days.length]; fixedLeft -= 1; } else p.status = 1;
          seenReturned += 1;
        }
        out.push(p);
      }
    });
    return out.reverse();
  }

  var TABS = [["over", "Overview"], ["check", "The automatic check"], ["stops", "Where filers stop"], ["fixes", "Returns and fixes"], ["sent", "Updates sent"]];

  function create(o) {
    var el = o.root, sw = o.switchRoot, S = o.sample, PARTS = o.parts, mode = "sample", tab = "over", tip = null, filter = "all";

    /* Everything the sample view shows, worked out once from the weekly lists. */
    function figures() {
      var n = S.weeks.length, q = 4, F = {};
      function first(a) { return sum(a.slice(0, q)); }
      function last(a) { return sum(a.slice(n - q)); }
      F.n = n; F.sent = sum(S.sent); F.passed = sum(S.passedFirst); F.returned = sum(S.returned);
      F.sentA = first(S.sent); F.sentB = last(S.sent);
      F.rateA = pctN(first(S.passedFirst), F.sentA); F.rateB = pctN(last(S.passedFirst), F.sentB);
      F.retA = pctN(first(S.returned), F.sentA); F.retB = pctN(last(S.returned), F.sentB);
      F.notSent = S.started - F.sent;
      F.fixed = sum(vals(S.fixDays));
      var run = 0; F.mid = 0;
      S.fixDays.some(function (r, i) { run += r[1]; F.mid = i; return run >= F.fixed / 2; });
      F.items = sum(vals(S.missing));
      F.unknown = sum(vals(S.unknown));
      /* per part: how many reached it, how many stopped in it */
      var left = S.started; F.parts = S.stopped.map(function (s, i) { var reached = left; left -= s[1]; return { name: s[0], reached: reached, stopped: s[1], share: pctN(s[1], reached), min: S.partMinutes[i][1] }; });
      F.worst = F.parts.slice().sort(function (a, b) { return b.stopped - a.stopped; })[0];
      F.lastA = "weeks 1 to " + q; F.lastB = "weeks " + (n - q + 1) + " to " + n;
      return F;
    }
    function ptsChip(a, b, upIsGood) {
      var d = b - a;
      if (!d) return chip("same", "•", "no change", "");
      var good = (d > 0) === upIsGood;
      return chip(good ? "good" : "worse", d > 0 ? "▲" : "▼", Math.abs(d) + " pts", (d > 0 ? "up" : "down") + ", " + (good ? "better" : "worse"));
    }

    function overview(F) {
      var grow = pctN(F.sentB - F.sentA, F.sentA);
      var top3 = function (rows) { return rows.slice().sort(function (a, b) { return b[1] - a[1]; }).slice(0, 3); };
      var miss = top3(S.missing);
      return '<div class="dz-tiles five">' +
        tile("Petitions sent", String(F.sent), F.sentA + " in " + F.lastA + ", " + F.sentB + " in " + F.lastB, { chip: chip("good", grow >= 0 ? "▲" : "▼", Math.abs(grow) + "%", grow >= 0 ? "more" : "fewer"), spark: S.sent }) +
        tile("Passed the check first time", pctN(F.passed, F.sent) + "%", F.rateA + "% in " + F.lastA + ", " + F.rateB + "% in " + F.lastB, { chip: ptsChip(F.rateA, F.rateB, true), spark: S.sent.map(function (v, i) { return pctN(S.passedFirst[i], v); }) }) +
        tile("Returned for correction", pctN(F.returned, F.sent) + "%", F.returned + " of " + F.sent + " petitions; " + F.retA + "% in " + F.lastA + ", " + F.retB + "% in " + F.lastB, { chip: ptsChip(F.retA, F.retB, false), spark: S.sent.map(function (v, i) { return pctN(S.returned[i], v); }), sparkCls: "b" }) +
        tile("Started but not sent", String(F.notSent), "of " + S.started + " started; " + pctN(F.notSent, S.started) + "% stop before sending") +
        tile("Middle time to fix", S.fixDays[F.mid][0], "of " + F.fixed + " returns that were fixed") +
        "</div>" +
        '<div class="dz-grid two">' +
        card("Petitions by week, and the first-time pass rate", "Each bar is one week’s petitions, split by what happened at the check", weekChart(S), "wide") +
        card("What changed", F.lastA.replace("w", "W") + " compared with " + F.lastB, dumbbell([
          { name: "First-time pass rate", a: F.rateA, b: F.rateB, max: 100, at: F.rateA + "%", bt: F.rateB + "%" },
          { name: "Returned for correction", a: F.retA, b: F.retB, max: 100, at: F.retA + "%", bt: F.retB + "%" },
          { name: "Petitions sent per week", at: String(F.sentA / 4), bt: String(F.sentB / 4) }
        ]) + '<p class="dz-note">Most returns are for <b>' + esc(miss[0][0].charAt(0).toLowerCase() + miss[0][0].slice(1)) + "</b> or <b>" + esc(miss[1][0].charAt(0).toLowerCase() + miss[1][0].slice(1)) + '</b>. See <button type="button" class="link" data-tab="check">The automatic check</button>.</p>') +
        "</div>" +
        '<div class="dz-grid three">' +
        card("Most often missing", "Top three, of " + F.items + " items flagged", ranked(miss, "petitions", null, 0), "", ["All", "check"]) +
        card("Where filers stop", F.notSent + " of " + S.started + " stopped before sending", ranked(top3(S.stopped), "filers", null, 0), "", ["Detail", "stops"]) +
        card("How filers chose to hear", F.sent + " petitions sent", split(S.channel, "filers"), "", ["Detail", "sent"]) +
        "</div>";
    }
    function checkTab(F) {
      var sorted = S.missing.slice().sort(function (a, b) { return b[1] - a[1]; });
      return '<div class="dz-tiles">' +
        tile("Passed the check first time", pctN(F.passed, F.sent) + "%", F.passed + " of " + F.sent + " petitions", { chip: ptsChip(F.rateA, F.rateB, true) }) +
        tile("Returned for correction", pctN(F.returned, F.sent) + "%", F.returned + " of " + F.sent + " petitions", { chip: ptsChip(F.retA, F.retB, false) }) +
        tile("Items flagged", String(F.items), "across " + F.returned + " returned petitions") +
        tile("Most often missing", String(sorted[0][1]), sorted[0][0]) +
        "</div>" +
        '<div class="dz-grid two">' +
        card("Petitions by week, and the first-time pass rate", "Each bar is one week’s petitions, split by what happened at the check", weekChart(S), "wide") +
        card("What the check listed", "Each bar is the number of petitions with that item missing", ranked(sorted, "petitions", null, 0)) +
        "</div>" +
        card("By item", "Highlighted: the item most often missing", table(["Item", "Petitions", "Share of items flagged"], sorted.map(function (r) { return [r[0], r[1], pctN(r[1], F.items) + "%"]; }), { mark: function (i) { return i === 0; } }), "full");
    }
    function stopsTab(F) {
      return '<div class="dz-tiles">' +
        tile("Started", String(S.started), "petitions begun in " + F.n + " weeks") +
        tile("Sent", String(F.sent), pctN(F.sent, S.started) + "% of those started") +
        tile("Stopped in “" + F.worst.name + "”", String(F.worst.stopped), "the largest single drop, " + F.worst.share + "% of those who reached it") +
        tile("Marked “I don’t know yet”", String(F.unknown), "times, across " + S.unknown.length + " questions") +
        "</div>" +
        card("How many filers reach each part", "Bars show filers still going after each part; the striped piece is those who stopped there", funnel(S.started, S.stopped), "full") +
        card("By part", "Highlighted where one in ten or more stopped", table(["Part", "Reached", "Stopped here", "Share who stopped", "Middle time"], F.parts.map(function (p, i) {
          return [(i + 1) + ". " + p.name, p.reached, p.stopped, p.share + "%", p.min + " min"];
        }), { mark: function (i) { return F.parts[i].share >= 10; } }), "full") +
        '<div class="dz-grid two even">' +
        card("Middle time spent on each part", "Minutes", columns(S.partMinutes, null, F.parts.indexOf(F.worst))) +
        card("Questions most often marked “I don’t know yet”", "These are counted, not read. The answers themselves are never seen.", ranked(S.unknown, "times", null, 0)) +
        "</div>";
    }
    function fixesTab(F) {
      var list = petitions(S), waiting = list.filter(function (p) { return p.status === 1; }).length;
      return '<div class="dz-tiles">' +
        tile("Returned for correction", String(F.returned), "of " + F.sent + " petitions sent") +
        tile("Fixed and accepted", String(F.fixed), pctN(F.fixed, F.returned) + "% of those returned") +
        tile("Waiting on the filer", String(waiting), "returned and not yet fixed") +
        tile("Middle time to fix", S.fixDays[F.mid][0], "of " + F.fixed + " returns that were fixed") +
        "</div>" +
        '<div class="dz-grid two even">' +
        card("Days from a return to the fix", "Each column is the number of returned petitions fixed in that time. The dark column holds the middle one.", columns(S.fixDays, null, F.mid)) +
        card("By days", "Highlighted: the middle time", table(["Days", "Petitions"], S.fixDays, { mark: function (i) { return i === F.mid; } })) +
        "</div>" + statusCard(list);
    }
    function sentTab(F) {
      return '<div class="dz-tiles">' + S.channel.map(function (r) { return tile(r[0], String(r[1]), pctN(r[1], F.sent) + "% of " + F.sent + " petitions sent"); }).join("") + "</div>" +
        '<div class="dz-grid two even">' +
        card("How filers chose to hear", "One bar for all " + F.sent + " petitions sent, split by the filer’s choice", split(S.channel, "filers")) +
        card("By choice", "", table(["Choice", "Filers", "Share"], S.channel.map(function (r) { return [r[0], r[1], pctN(r[1], F.sent) + "%"]; }))) +
        "</div>" +
        '<p class="dz-note">A message says only that there is an update and where to see it. It never says what a filing is about.</p>';
    }
    function sampleHtml() {
      var F = figures(), body = tab === "check" ? checkTab(F) : tab === "stops" ? stopsTab(F) : tab === "fixes" ? fixesTab(F) : tab === "sent" ? sentTab(F) : overview(F);
      return '<p class="dz-banner"><span class="dz-tag made">Made up</span> ' + esc(S.period.charAt(0).toUpperCase() + S.period.slice(1)) + ". These figures come from no court and no real filing.</p>" +
        '<div class="dz-tabrow"><div class="dz-tabs" role="tablist" aria-label="Dashboard pages">' + TABS.map(function (t) {
          return '<button type="button" role="tab" id="dzt-' + t[0] + '" data-tab="' + t[0] + '" aria-selected="' + (tab === t[0]) + '" aria-controls="dz-panel"' + (tab === t[0] ? "" : ' tabindex="-1"') + ">" + t[1] + "</button>";
        }).join("") + '</div><button type="button" class="dz-ask" data-openguide="1"><i aria-hidden="true">?</i>Questions about this page</button></div>' +
        '<div id="dz-panel" class="dz-panel" role="tabpanel" aria-labelledby="dzt-' + tab + '" data-tab-shown="' + tab + '">' + body + "</div>";
    }
    /* The status of every petition, newest first, with a count for each status that also filters
       the list. A status is a mark and its words, never the colour alone. */
    function statusCard(list) {
      var counts = STATUSES.map(function (s, k) { return list.filter(function (p) { return p.status === k; }).length; });
      var rows = list.filter(function (p) { return filter === "all" || p.status === +filter; });
      var chips = '<button type="button" data-st="all" aria-pressed="' + (filter === "all") + '">All <b>' + list.length + "</b></button>" +
        STATUSES.map(function (s, k) { return '<button type="button" data-st="' + k + '" aria-pressed="' + (filter === String(k)) + '"><span class="dz-sw ' + ST_CLS[k] + '"></span>' + esc(s) + " <b>" + counts[k] + "</b></button>"; }).join("");
      var body = rows.map(function (p) {
        return "<tr><th scope=\"row\">" + esc(p.id) + "</th><td>" + esc(p.week) + '</td><td><span class="dz-st"><span class="dz-sw ' + ST_CLS[p.status] + '"></span>' + esc(STATUSES[p.status]) + "</span></td><td>" +
          (p.listed ? plural(p.listed, "items") : "Nothing") + "</td><td>" + (p.fix === null ? "" : esc(p.fix)) + "</td></tr>";
      }).join("");
      return '<section class="card dz-chart full dz-status"><div class="dz-ch"><div><h3>Status of every petition</h3><p class="dz-csub">' + list.length + " petitions, newest first. Choose a status to see only those. Filing numbers are made up, and no name is shown.</p></div></div>" +
        '<div class="dz-chips" role="group" aria-label="Show petitions with this status">' + chips + "</div>" +
        '<div class="dz-scroll" tabindex="0" role="region" aria-label="Petitions and their status"><table class="dz-table"><thead><tr><th scope="col">Filing</th><th scope="col">Sent</th><th scope="col">Status</th><th scope="col">Listed by the automatic check</th><th scope="col">Return to fix</th></tr></thead><tbody>' + body + "</tbody></table></div>" +
        '<p class="dz-count" aria-live="polite">Showing ' + rows.length + " of " + list.length + ".</p></section>";
    }
    function sessionHtml() {
      var m = o.metrics.snapshot();
      var parts = PARTS.map(function (p, k) { return [p.name, m.partSeconds[k]]; });
      // Usability testing: starting and stopping sections
      // Convert petition step IDs into readable page names.
      function usabilityPageName(id) {
  var steps = window.PETITION3.STEPS;

  var step = steps.find(function (s) {
    return s.id === id;
  });

  if (step) return step.title || step.id;

  if (/^[0-5]$/.test(id) && PARTS[Number(id)]) {
    return PARTS[Number(id)].name;
  }

  return String(id);
}

var startRows = m.startParts.map(function (r) {
  return [usabilityPageName(r[0]), r[1]];
});

var stopRows = m.stopParts.map(function (r) {
  return [usabilityPageName(r[0]), r[1]];
});

var any = m.sent || m.totalSeconds || m.help ||
          m.back || m.unknownTotal || m.formsStarted;
      return '<p class="dz-banner"><span class="dz-tag live">Counted here</span> Counted in this browser tab since it was opened, and gone when it closes. Only counts are kept: no answer, name or typed text reaches this page.</p>' +
        (any ? "" : empty("Nothing has been counted yet.", "Log out, sign in as the demo petitioner, answer a few questions and send the petition, then come back.")) +
        '<div class="dz-tiles">' +
        tile(m.sent === 1 ? "petition sent" : "petitions sent", String(m.sent)) +
        tile("passed the automatic check the first time", m.sent ? pctN(m.sentClean, m.sent) + "%" : "None yet", m.sent ? m.sentClean + " of " + m.sent : "") +
        tile("returned for correction", String(m.returned)) +
        tile("spent on the petition", mins(m.totalSeconds)) +
        tile("average form completion time", m.completedForms ? mins(m.avgCompletionSeconds) : "None yet") +
        tile("forms started", String(m.formsStarted)) +
        tile("forms completed", String(m.completedForms)) +
        tile("incomplete forms", String(m.incompleteForms)) +
        tile("forms in progress", String(m.activeForms)) +
        tile("completion rate", m.completedForms + m.incompleteForms > 0 ? m.completionRate + "%" : "None yet") +
        tile("incident descriptions recorded", String(m.incidentCount)) +
        tile("average incident description length", m.incidentCount ? m.avgIncidentWords + " words" : "None yet") +
        tile("average incident character count", m.incidentCount ? m.avgIncidentChars + " chars" : "None yet") +
        tile("times a help button was opened", String(m.help)) +
        tile("“I don’t know yet” answers", String(m.unknownTotal)) +
        tile("times Back was pressed", String(m.back)) +
        "</div>" +
        '<div class="dz-grid two even">' +
        card("Where users start", "Starting page of each petition attempt",
          ranked(startRows, "attempts") ||
          empty("No attempts started yet.", "It fills when a demo petitioner begins.")) +
          
        card("Where users stop", "Last page reached before an incomplete attempt ends",
          ranked(stopRows, "attempts") ||
          empty("No incomplete attempts yet.", "It fills when a petitioner restarts or logs out before submitting.")) +
        card("Time spent on each part", "Each column is one part of the petition", m.totalSeconds ? columns(parts, mins) : empty("No time on the petition yet.", "It fills as the demo petitioner answers questions.")) +
        card("What the automatic check listed", "Each bar is one item, by times listed", ranked(m.flagged, "times") || empty("No petition has been sent yet.", "It fills when the demo petitioner sends one.")) +
        card("Questions marked “I don’t know yet”", "Each bar is one question, by times marked", ranked(m.unknown, "times") || empty("No question has been marked yet.", "It fills when a question is marked “I don’t know yet”.")) +
        card("How filers chose to hear", "One bar for every petition sent from this tab", m.sent ? split(m.channel, "filers") : empty("No petition has been sent yet.", "It fills when the demo petitioner sends one.")) +
        "</div>";
    }
    function render() {
      if (sw) sw.innerHTML = '<div class="dz-switch" role="group" aria-label="Which figures to show">' +
        '<button type="button" data-dz="sample" aria-pressed="' + (mode === "sample") + '">Sample figures</button>' +
        '<button type="button" data-dz="session" aria-pressed="' + (mode === "session") + '">This browser tab</button></div>';
      el.innerHTML = '<div class="dz-view" data-mode="' + mode + '">' + (mode === "sample" ? sampleHtml() : sessionHtml()) + "</div>" +
        '<p class="dz-foot">Mouse movement and session recordings are not collected here. A separate tool for test sessions with made-up data is planned.</p>' +
        '<div class="dz-tip" role="status" hidden></div>';
      tip = el.querySelector(".dz-tip");
    }
    if (sw) sw.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-dz]") : null;
      if (!b) return;
      mode = b.getAttribute("data-dz");
      render();
      sw.querySelector('[data-dz="' + mode + '"]').focus();
    });
    el.addEventListener("click", function (e) {
      var st = e.target.closest ? e.target.closest("[data-st]") : null;
      if (st) {
        filter = st.getAttribute("data-st");
        var y = window.scrollY;
        render();
        window.scrollTo(0, y);
        el.querySelector('[data-st="' + filter + '"]').focus();
        return;
      }
      var t = e.target.closest ? e.target.closest("[data-tab]") : null;
      if (t) {
        var wasTab = t.getAttribute("role") === "tab";
        tab = t.getAttribute("data-tab");
        render();
        if (!wasTab) window.scrollTo(0, 0);
        el.querySelector("#dzt-" + tab).focus();
        return;
      }
      if (e.target.closest && e.target.closest("[data-openguide]") && o.onOpenGuide) o.onOpenGuide();
    });
    /* Left and right arrows move between the dashboard's tabs, as a tab list does. */
    el.addEventListener("keydown", function (e) {
      if (!e.target.matches || !e.target.matches(".dz-tabs [role=tab]") || (e.key !== "ArrowRight" && e.key !== "ArrowLeft")) return;
      var i = TABS.map(function (t) { return t[0]; }).indexOf(tab);
      tab = TABS[(i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length][0];
      render();
      el.querySelector("#dzt-" + tab).focus();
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
