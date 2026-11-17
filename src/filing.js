/* The one filing the two sides share. The filer's Track view and the clerk's review view both
   read and write it, so what the clerk does appears on the tracker without anyone retyping it.

   It holds events (an update id and a time, plus any text a notice supplies), the filer's
   chosen channels, the court's message settings, and the messages sent. It computes no dates:
   a fix-by date is whatever the clerk types from the notice. Messages come from the fixed
   templates in messages.json and are never generated. Nothing here sends anything; each
   message is recorded as if it had been. */
(function (root) {
  "use strict";

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function isoNow() {
    var d = new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "T" + pad(d.getHours()) + ":" + pad(d.getMinutes());
  }
  function fill(t, v) { return t.replace(/\{(\w+)\}/g, function (m, k) { return v[k] != null ? v[k] : m; }); }

  function create(opts) {
    var D = opts.D, M = opts.M, onChange = opts.onChange || function () {};
    var F = null, seq = 0;

    function defaults() {
      var s = {};
      Object.keys(M.kinds).forEach(function (k) { s[k] = { email: true, text: true, call: false }; });
      return s;
    }
    function rendered(kind, vals) {
      var k = M.kinds[kind];
      return {
        email: { subject: fill(k.email.subject, vals), body: fill(k.email.body, vals) },
        text: { body: fill(k.text, vals) },
        call: { body: fill(k.call, vals) }
      };
    }
    function valuesFor(extra) { return { num: F.num, link: F.link, date: (extra && extra.dateText) || "" }; }

    function trigger(uid, extra, iso) {
      var kind = M.triggers[uid];
      if (!kind) return;
      var msgs = rendered(kind, valuesFor(extra));
      M.channels.forEach(function (ch) {
        if (!F.prefs[ch] || !F.settings[kind][ch]) return;
        F.outbox.push({ t: iso, kind: kind, label: M.kinds[kind].label, channel: ch, subject: msgs[ch].subject || null, body: msgs[ch].body });
      });
    }

    var api = {
      exists: function () { return !!F; },
      /* What the automatic check found missing or not met in the petition as submitted. */
      flags: function () { return F.flags.slice(); },
      start: function (prefs, flags) {
        seq++;
        F = { flags: (flags || []).slice(), num: "49D02-2611-PO-" + ("000000" + (4200 + seq)).slice(-6), scen: null, prefs: { email: !!(prefs && prefs.email), text: !!(prefs && prefs.text), call: !!(prefs && prefs.call) }, outbox: [], settings: defaults(), link: "the court's tracker page" };
        F.scen = { num: F.num, current: 1, events: [] };
        api.add("U01");
        api.add("U03");
        return F.scen;
      },
      add: function (uid, extra) {
        var iso = isoNow();
        F.scen.events.push(extra ? [uid, iso, extra] : [uid, iso]);
        F.scen.current = D.UP[uid].stage;
        trigger(uid, extra, iso);
        onChange(uid);
      },
      /* What each channel would carry for a kind of message, and whether it would go out. */
      preview: function (kind, extra) {
        var msgs = rendered(kind, valuesFor(extra));
        return M.channels.map(function (ch) {
          return { channel: ch, subject: msgs[ch].subject || null, body: msgs[ch].body, willSend: !!(F.prefs[ch] && F.settings[kind][ch]), chosen: !!F.prefs[ch], allowed: !!F.settings[kind][ch] };
        });
      },
      scenario: function () { return F.scen; },
      num: function () { return F.num; },
      stage: function () { return F.scen.current; },
      lastUid: function () { var e = F.scen.events; return e.length ? e[e.length - 1][0] : null; },
      has: function (uid) { return F.scen.events.some(function (e) { return e[0] === uid; }); },
      prefs: function () { return F.prefs; },
      setPref: function (ch, on) { F.prefs[ch] = !!on; onChange("pref"); },
      outbox: function () { return F.outbox.slice(); },
      settings: function () { return F.settings; },
      setSetting: function (kind, ch, on) { F.settings[kind][ch] = !!on; onChange("setting"); },
      kinds: function () { return M.kinds; },
      channels: function () { return M.channels; },
      fmtDate: function (isoDate) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate || "");
        if (!m) return "";
        return new Date(+m[1], +m[2] - 1, +m[3]).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" }).replace(",", "");
      }
    };
    return api;
  }

  root.FILING = { create: create, isoNow: isoNow };
})(typeof window !== "undefined" ? window : this);
