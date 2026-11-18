/* Counts of what happens on the page, for the clerk dashboard. Counts only: it never receives an
   answer, a name or any text a filer typed. It holds the counts in memory, like the answers, so
   they are gone when the tab closes. */
(function (root) {
  "use strict";
  function create(now) {
    now = now || function () { return Date.now(); };
    var S, cur, t0;
    function reset() {
      S = { partMs: {}, help: 0, back: 0, unknown: {}, sent: 0, sentClean: 0, flagged: {}, returned: 0, channel: { email: 0, text: 0, none: 0 } };
      cur = null; t0 = null;
    }
    function flush() {
      if (cur !== null && t0 !== null) S.partMs[cur] = (S.partMs[cur] || 0) + Math.max(0, now() - t0);
      t0 = cur !== null ? now() : null;
    }
    function bump(map, key) { map[key] = (map[key] || 0) + 1; }
    function ranked(map) {
      return Object.keys(map).map(function (k) { return [k, map[k]]; }).sort(function (a, b) { return b[1] - a[1] || (a[0] < b[0] ? -1 : 1); });
    }
    reset();
    return {
      reset: reset,
      /* The filer is now on this part (0 to 5). Time is kept per part, not per question. */
      part: function (k) { if (k === cur) return; flush(); cur = k; t0 = now(); },
      /* The filer left the petition (another tab, the home page). The clock stops. */
      pause: function () { flush(); cur = null; t0 = null; },
      help: function () { S.help += 1; },
      back: function () { S.back += 1; },
      unknown: function (title) { bump(S.unknown, title); },
      /* A petition was sent. flags: what the automatic check listed (title only is kept). */
      sent: function (flags, prefs) {
        S.sent += 1;
        if (!flags || !flags.length) S.sentClean += 1;
        (flags || []).forEach(function (f) { bump(S.flagged, f.title); });
        bump(S.channel, prefs && prefs.email ? "email" : prefs && prefs.text ? "text" : "none");
      },
      returned: function () { S.returned += 1; },
      snapshot: function () {
        flush();
        var parts = [0, 1, 2, 3, 4, 5].map(function (k) { return Math.round((S.partMs[k] || 0) / 1000); });
        return {
          partSeconds: parts, totalSeconds: parts.reduce(function (a, b) { return a + b; }, 0),
          help: S.help, back: S.back, unknown: ranked(S.unknown), unknownTotal: ranked(S.unknown).reduce(function (a, r) { return a + r[1]; }, 0),
          sent: S.sent, sentClean: S.sentClean, flagged: ranked(S.flagged), returned: S.returned,
          channel: [["Email", S.channel.email], ["Text message", S.channel.text], ["No updates chosen", S.channel.none]]
        };
      }
    };
  }
  var api = { create: create };
  root.METRICS = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : this);
