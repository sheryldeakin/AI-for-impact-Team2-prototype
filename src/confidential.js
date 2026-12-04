/* Confidential values in public answers (clerk side).
   Flags an answer that goes on the confidential form (PO-0104) when the same value also appears in an
   answer printed on the petition (PO-0100), which is public and may be sent to the respondent.
   It only flags: it never edits, blocks or decides, and no flag repeats the confidential value.
   check() takes rows in the database's shape (answer_text / confidential_text); fromAnswers() turns
   the petition's answers into those rows; flags() gives the clerk view's flag items. */
(function (root) {
  'use strict';

  // Public fields most likely to receive a confidential address by mistake.
  // Narrative fields are scanned too, for phone, email, SSN and date patterns.
  var ADDRESS_FIELDS = ['inc.place', 'stayAddrStreet', 'evictAddrStreet', 'pubAddrStreet'];
  var NARRATIVE_FIELDS = ['inc.what', 'inc.present', 'otherReliefText', 'stayHH', 'rplaces'];

  // Confidential fields we compare against, grouped by kind.
  var CONF = {
    address: ['phomeStreet', 'raddrStreet'],
    phone: ['pcell', 'phomePh', 'pwork', 'rcell', 'rhomePh', 'rworkPh'],
    email: ['privEmail', 'remail'],
    dob: ['pdob', 'rdob', 'hhPeople.dob'],
    ssn: ['rssn']
  };

  var SUFFIX = {
    street: 'st', st: 'st', avenue: 'ave', ave: 'ave', av: 'ave', road: 'rd', rd: 'rd',
    drive: 'dr', dr: 'dr', lane: 'ln', ln: 'ln', boulevard: 'blvd', blvd: 'blvd',
    court: 'ct', ct: 'ct', circle: 'cir', cir: 'cir', place: 'pl', pl: 'pl',
    parkway: 'pkwy', pkwy: 'pkwy', highway: 'hwy', hwy: 'hwy', terrace: 'ter', ter: 'ter',
    north: 'n', n: 'n', south: 's', s: 's', east: 'e', e: 'e', west: 'w', w: 'w',
    apartment: 'apt', apt: 'apt', unit: 'apt', suite: 'apt', ste: 'apt', '#': 'apt'
  };

  function tokens(s) {
    return String(s || '').toLowerCase()
      .replace(/#/g, ' # ')
      .replace(/[^a-z0-9# ]+/g, ' ')
      .split(/\s+/).filter(Boolean)
      .map(function (t) { return SUFFIX[t] || t; });
  }

  // Street line only: "1420 Maple Crest Ln, Apt 2, Fort Wayne, IN 46805"
  // -> ["1420","maple","crest","ln"] (unit kept separately).
  function streetKey(addr) {
    var parts = String(addr || '').split(',');
    var t = tokens(parts[0]);
    if (!t.length || !/^\d+[a-z]?$/.test(t[0])) return null; // needs a house number
    return t;
  }

  function containsSeq(hay, needle) {
    if (!needle || !needle.length) return false;
    for (var i = 0; i + needle.length <= hay.length; i++) {
      var ok = true;
      for (var j = 0; j < needle.length; j++) {
        if (hay[i + j] !== needle[j]) { ok = false; break; }
      }
      if (ok) return true;
    }
    return false;
  }

  function digits(s) { return String(s || '').replace(/\D/g, ''); }

  // Every common way a date of birth might be typed.
  function dateVariants(v) {
    var m = String(v || '').match(/(\d{4})-(\d{1,2})-(\d{1,2})/) ||
            null;
    var y, mo, d;
    if (m) { y = m[1]; mo = +m[2]; d = +m[3]; }
    else {
      m = String(v || '').match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
      if (!m) return [];
      mo = +m[1]; d = +m[2]; y = m[3];
    }
    var MONTHS = ['january','february','march','april','may','june','july','august',
      'september','october','november','december'];
    var mm = ('0' + mo).slice(-2), dd = ('0' + d).slice(-2);
    return [
      y + '-' + mm + '-' + dd,
      mo + '/' + d + '/' + y, mm + '/' + dd + '/' + y,
      mo + '-' + d + '-' + y, mm + '-' + dd + '-' + y,
      MONTHS[mo - 1] + ' ' + d + ' ' + y,
      MONTHS[mo - 1].slice(0, 3) + ' ' + d + ' ' + y
    ];
  }

  function normText(s) {
    return String(s || '').toLowerCase().replace(/,/g, ' ').replace(/\s+/g, ' ').trim();
  }

  // Show enough for a clerk to find it, never the whole confidential value.
  function mask(v) {
    var s = String(v || '');
    if (s.length <= 4) return '****';
    return s.slice(0, 4) + '…';
  }

  /*
   * check(filing)
   *   filing.public:       [{question_id, row_index, value}]  (answer_text rows)
   *   filing.confidential: [{question_id, row_index, value}]  (confidential_text rows)
   * returns [{public_field, row_index, matches_field, kind, confidence, hint}]
   */
  function check(filing) {
    var pub = filing.public || [];
    var conf = filing.confidential || [];
    var flags = [];

    function confOf(kind) {
      return conf.filter(function (r) {
        return CONF[kind].indexOf(r.question_id) >= 0 && String(r.value || '').trim();
      });
    }

    pub.forEach(function (p) {
      var val = String(p.value || '');
      if (!val.trim()) return;
      var t = tokens(val);
      var isAddr = ADDRESS_FIELDS.indexOf(p.question_id) >= 0;
      var isNarr = NARRATIVE_FIELDS.indexOf(p.question_id) >= 0;
      if (!isAddr && !isNarr) return;

      // 1. Addresses: same house number + street name.
      confOf('address').forEach(function (c) {
        var key = streetKey(c.value);
        if (key && containsSeq(t, key)) {
          flags.push(flag(p, c, 'address', 'exact'));
        }
      });

      if (!isNarr) return;

      // 2. Phones (last 10 digits).
      var pd = digits(val);
      confOf('phone').forEach(function (c) {
        var cd = digits(c.value).slice(-10);
        if (cd.length >= 7 && pd.indexOf(cd) >= 0) flags.push(flag(p, c, 'phone', 'exact'));
      });

      // 3. Private emails.
      confOf('email').forEach(function (c) {
        var em = String(c.value).toLowerCase().trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)) return; // not an email address, nothing to match
        if (val.toLowerCase().indexOf(em) >= 0) {
          flags.push(flag(p, c, 'email', 'exact'));
        }
      });

      // 4. Dates of birth, in any common format.
      var nt = normText(val);
      confOf('dob').forEach(function (c) {
        if (dateVariants(c.value).some(function (v) { return nt.indexOf(v) >= 0; })) {
          flags.push(flag(p, c, 'dob', 'exact'));
        }
      });

      // 5. SSN: the stored one, or anything SSN-shaped.
      confOf('ssn').forEach(function (c) {
        var cd = digits(c.value);
        if (cd.length === 9 && pd.indexOf(cd) >= 0) flags.push(flag(p, c, 'ssn', 'exact'));
      });
      if (/\b\d{3}-\d{2}-\d{4}\b/.test(val)) {
        flags.push(flag(p, { question_id: '(pattern)' }, 'ssn', 'pattern'));
      }
    });

    // 6. Home address left blank, but the same street address is used as both
    //    the stay-away place and the public mailing address. Could be the
    //    petitioner's home; a clerk should look.
    var hasHome = confOf('address').some(function (c) { return c.question_id === 'phomeStreet'; });
    if (!hasHome) {
      var stay = pub.filter(function (p) { return p.question_id === 'stayAddrStreet'; });
      var mail = pub.filter(function (p) { return p.question_id === 'pubAddrStreet'; });
      stay.forEach(function (s) {
        var k = streetKey(s.value);
        mail.forEach(function (m) {
          if (k && containsSeq(tokens(m.value), k)) {
            flags.push({
              public_field: 'pubAddrStreet', row_index: m.row_index, matches_field: 'stayAddrStreet',
              kind: 'possible_home', confidence: 'check',
              hint: 'Home address was left blank, and the public mailing address is the same as the stay-away address.'
            });
          }
        });
      });
    }

    return dedupe(flags);
  }

  var LABEL = {
    address: 'a confidential address', phone: 'a confidential phone number',
    email: 'a private email', dob: 'a confidential date of birth', ssn: 'a Social Security number'
  };

  function flag(p, c, kind, confidence) {
    return {
      public_field: p.question_id, row_index: p.row_index, matches_field: c.question_id,
      kind: kind, confidence: confidence,
      hint: 'This public field contains ' + LABEL[kind] +
        (c.question_id === '(pattern)' ? ' pattern' : ' entered on the confidential form (' + c.question_id + ')') +
        '. Public fields are printed on the petition, which is sent to the respondent.'
    };
  }

  function dedupe(flags) {
    var seen = {};
    return flags.filter(function (f) {
      var k = [f.public_field, f.row_index, f.matches_field, f.kind].join('|');
      if (seen[k]) return false;
      seen[k] = true; return true;
    });
  }

  /* The petition's answers (prepare.js) as database-shaped rows. */
  /* The petition step each answer belongs to. An answer on a step the filer no longer sees (say, a
     stay-away address after they unticked stay-away) is not printed, so it is not checked. */
  var STEP_OF = { 'inc.place': 'inc', 'inc.what': 'inc', 'inc.present': 'inc', stayAddrStreet: 'stayPlace', evictAddrStreet: 'evictAddr',
    pubAddrStreet: 'pubAddr', otherReliefText: 'otherReliefText', stayHH: 'stayHH', rplaces: 'rplaces',
    phomeStreet: 'phome', raddrStreet: 'raddr', privEmail: 'privEmail', 'hhPeople.dob': 'hhPeople',
    pcell: 'pphones', phomePh: 'pphones', pwork: 'pphones', pdob: 'pident', rdob: 'rdob', rssn: 'rssn',
    rcell: 'rcontact', rhomePh: 'rcontact', rworkPh: 'rcontact', remail: 'rcontact' };

  function fromAnswers(a, visible) {
    a = a || {};
    var pub = [], conf = [];
    function add(list, id, v, i) {
      if (visible && STEP_OF[id] && !visible(STEP_OF[id])) return;
      if (v != null && String(v).trim()) list.push({ question_id: id, row_index: i || 0, value: String(v) });
    }
    (a.inc || []).forEach(function (x, i) {
      add(pub, 'inc.place', x.place, i); add(pub, 'inc.what', x.what, i); add(pub, 'inc.present', x.present, i);
    });
    ['stayAddrStreet', 'evictAddrStreet', 'pubAddrStreet', 'otherReliefText', 'stayHH', 'rplaces'].forEach(function (id) { add(pub, id, a[id]); });
    ['phomeStreet', 'raddrStreet', 'pcell', 'phomePh', 'pwork', 'rcell', 'rhomePh', 'rworkPh', 'privEmail', 'remail', 'pdob', 'rdob', 'rssn']
      .forEach(function (id) { add(conf, id, a[id]); });
    (a.hhPeople || []).forEach(function (p, i) { if (p) add(conf, 'hhPeople.dob', p.dob, i); });
    return { public: pub, confidential: conf };
  }

  var WHERE = {
    'inc.place': function (r) { return 'Incident ' + (r + 1) + ', where it happened'; },
    'inc.what': function (r) { return 'Incident ' + (r + 1) + ', what happened'; },
    'inc.present': function (r) { return 'Incident ' + (r + 1) + ', who was there'; },
    stayAddrStreet: function () { return 'Place they should stay away from'; },
    evictAddrStreet: function () { return 'Home they should leave'; },
    pubAddrStreet: function () { return 'Public mailing address'; },
    otherReliefText: function () { return 'Other relief'; },
    stayHH: function () { return 'Places your household members go'; },
    rplaces: function () { return 'Where they work or are usually found'; }
  };
  var WHAT = {
    phomeStreet: 'the home address', raddrStreet: "the respondent's address",
    pcell: 'a phone number', phomePh: 'a phone number', pwork: 'a phone number',
    rcell: "the respondent's phone number", rhomePh: "the respondent's phone number", rworkPh: "the respondent's phone number",
    privEmail: 'the private email', remail: "the respondent's email",
    pdob: 'a date of birth', rdob: 'a date of birth', 'hhPeople.dob': 'a date of birth', rssn: 'a Social Security number'
  };

  /* Items for the clerk view's automatic check: { id, title, text, level }. One item per public answer,
     naming everything confidential it seems to contain, so a clerk is not shown the same answer twice. */
  function flags(a, visible) {
    var groups = [], byKey = {};
    check(fromAnswers(a, visible)).forEach(function (f) {
      var k = f.public_field + ':' + f.row_index;
      if (!byKey[k]) { byKey[k] = { f: f, what: [], home: false }; groups.push(byKey[k]); }
      if (f.kind === 'possible_home') byKey[k].home = true;
      else {
        var w = f.matches_field === '(pattern)' ? '(pattern)' : (WHAT[f.matches_field] || 'a value');
        if (byKey[k].what.indexOf(w) < 0) byKey[k].what.push(w);
      }
    });
    return groups.map(function (g) {
      var f = g.f, where = (WHERE[f.public_field] || function () { return f.public_field; })(+f.row_index || 0);
      var pattern = g.what.indexOf('(pattern)') >= 0;
      var what = g.what.filter(function (w) { return w !== '(pattern)'; });
      var text = g.what.length
        ? (what.length ? 'Contains ' + list(what) + ' given on the confidential form' + (pattern ? ', and what looks like a Social Security number' : '') : 'Contains what looks like a Social Security number') +
          '. The petition is a public document and a copy may be sent to the respondent.'
        : 'The home address was left blank, and this public address is the same as the place they should stay away from. It may be the home address.';
      return { id: 'conf:' + f.public_field + ':' + f.row_index, title: 'Confidential information in a public answer: ' + where, text: text, level: 'warn' };
    });
  }

  function list(xs) { return xs.length < 2 ? xs[0] : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1]; }

  var api = { check: check, fromAnswers: fromAnswers, flags: flags, streetKey: streetKey, tokens: tokens, dateVariants: dateVariants,
              ADDRESS_FIELDS: ADDRESS_FIELDS, NARRATIVE_FIELDS: NARRATIVE_FIELDS, CONF: CONF };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.CONFIDENTIAL = api;
})(typeof window !== 'undefined' ? window : this);
