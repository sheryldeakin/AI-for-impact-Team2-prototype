/* Kinds of answer: what a field of each kind offers while it is filled in.

   A field in petition-data.js names its kind with `as`. For each kind this file gives the
   attributes the input carries (the keyboard a phone shows, a list to pick from), how the answer
   is tidied when the person leaves the field, and a note when it does not look like that kind of
   answer. A note never blocks: the person can leave the answer as typed and go on. Nothing here
   says what the answer should be, and nothing is sent anywhere: an address is tidied on this
   page, not looked up, because the address of a person asking for protection must not leave the
   browser.

   Browsers are told not to offer saved answers (autocomplete off) on every one of these fields.
   The person filing may share the device with the person they are filing against, so a saved
   address or phone number must not be offered or kept. */
(function (root) {
  "use strict";

  var COUNTIES = ["Adams", "Allen", "Bartholomew", "Benton", "Blackford", "Boone", "Brown", "Carroll", "Cass", "Clark", "Clay", "Clinton", "Crawford", "Daviess", "Dearborn", "Decatur", "DeKalb", "Delaware", "Dubois", "Elkhart", "Fayette", "Floyd", "Fountain", "Franklin", "Fulton", "Gibson", "Grant", "Greene", "Hamilton", "Hancock", "Harrison", "Hendricks", "Henry", "Howard", "Huntington", "Jackson", "Jasper", "Jay", "Jefferson", "Jennings", "Johnson", "Knox", "Kosciusko", "LaGrange", "Lake", "LaPorte", "Lawrence", "Madison", "Marion", "Marshall", "Martin", "Miami", "Monroe", "Montgomery", "Morgan", "Newton", "Noble", "Ohio", "Orange", "Owen", "Parke", "Perry", "Pike", "Porter", "Posey", "Pulaski", "Putnam", "Randolph", "Ripley", "Rush", "St. Joseph", "Scott", "Shelby", "Spencer", "Starke", "Steuben", "Sullivan", "Switzerland", "Tippecanoe", "Tipton", "Union", "Vanderburgh", "Vermillion", "Vigo", "Wabash", "Warren", "Warrick", "Washington", "Wayne", "Wells", "White", "Whitley"];

  var STATES = [["AL", "Alabama"], ["AK", "Alaska"], ["AZ", "Arizona"], ["AR", "Arkansas"], ["CA", "California"], ["CO", "Colorado"], ["CT", "Connecticut"], ["DE", "Delaware"], ["DC", "Washington D.C."], ["FL", "Florida"], ["GA", "Georgia"], ["HI", "Hawaii"], ["ID", "Idaho"], ["IL", "Illinois"], ["IN", "Indiana"], ["IA", "Iowa"], ["KS", "Kansas"], ["KY", "Kentucky"], ["LA", "Louisiana"], ["ME", "Maine"], ["MD", "Maryland"], ["MA", "Massachusetts"], ["MI", "Michigan"], ["MN", "Minnesota"], ["MS", "Mississippi"], ["MO", "Missouri"], ["MT", "Montana"], ["NE", "Nebraska"], ["NV", "Nevada"], ["NH", "New Hampshire"], ["NJ", "New Jersey"], ["NM", "New Mexico"], ["NY", "New York"], ["NC", "North Carolina"], ["ND", "North Dakota"], ["OH", "Ohio"], ["OK", "Oklahoma"], ["OR", "Oregon"], ["PA", "Pennsylvania"], ["RI", "Rhode Island"], ["SC", "South Carolina"], ["SD", "South Dakota"], ["TN", "Tennessee"], ["TX", "Texas"], ["UT", "Utah"], ["VT", "Vermont"], ["VA", "Virginia"], ["WA", "Washington"], ["WV", "West Virginia"], ["WI", "Wisconsin"], ["WY", "Wyoming"]];

  /* The choices the court's own filing portal offers for a person's description, in its order
     (sources/portal/dropdowns-PO_0100.json, captured 1 December 2026). The paper form leaves these
     as blanks. A test compares these lists with that file. */
  var RACES = ["Asian or Pacific Islander", "Unknown", "White", "American Indian - Alaskan Native", "Black"];
  var HAIR = ["Black", "Blonde or Strawberry", "Blue", "Brown", "Green", "Gray", "Orange", "Purple", "Pink", "Red", "White", "Sandy", "Unknown/Bald"];
  var EYES = ["Multicolored", "Black", "Brown", "Green", "Maroon", "Pink", "Blue", "Gray", "Hazel", "Unknown"];
  /* Other words people type for one of those choices. Each points at the portal's wording. */
  var ALSO = {
    race: { "asian": 0, "pacific islander": 0, "american indian": 3, "native american": 3, "alaskan native": 3, "alaska native": 3, "african american": 4 },
    hair: { "blonde": 1, "blond": 1, "strawberry": 1, "strawberry blonde": 1, "grey": 5, "bald": 12, "unknown": 12 },
    eyes: { "grey": 7, "multi": 0, "multicolor": 0 }
  };
  /* The portal's longer lists are not typed out here. The build hands them to the page from the saved
     portal file (window.PORTAL_LISTS); a test run reads the file itself. */
  var PORTAL = root.PORTAL_LISTS || (function () { try { return require("../sources/portal/dropdowns-PO_0100.json").lists; } catch (e) { return {}; } })();
  var CHOICES = { race: RACES, hair: HAIR, eyes: EYES, suffix: PORTAL.Suffix || [], title: PORTAL.NameTitles || [], mark: PORTAL.Extensions || [], casetype: PORTAL.CaseTypes || [] };
  ALSO.suffix = { "jr.": 0, "junior": 0, "sr.": 1, "senior": 1, "2nd": 2, "3rd": 3, "4th": 4 };
  ALSO.title = { "dr": 0, "dr.": 0, "mrs": 1, "mrs.": 1, "mr": 2, "mr.": 2 };
  ALSO.mark = { "scars": 0, "tattoos": 1, "needle mark": 2 };
  ALSO.casetype = {};
  function choice(kind, v) {
    var list = CHOICES[kind], k = String(v == null ? "" : v).replace(/\s+/g, " ").trim().toLowerCase(), i;
    for (i = 0; i < list.length; i++) if (list[i].toLowerCase() === k) return list[i];
    if (Object.prototype.hasOwnProperty.call(ALSO[kind], k)) return list[ALSO[kind][k]];
    /* A case type typed as its two letters ("PO") is the choice that starts with them, when only one does. */
    var starts = list.filter(function (x) { return x.toLowerCase().indexOf(k + " - ") === 0; });
    return starts.length === 1 ? starts[0] : null;
  }

  var TIMES = ["Mornings", "Afternoons", "Evenings", "Weekdays", "Weekends", "Any time"];

  function squeeze(v) { return String(v == null ? "" : v).replace(/[ \t]+/g, " ").trim(); }
  function key(v) { return squeeze(v).toLowerCase().replace(/[.']/g, "").replace(/\s+/g, " "); }
  function digits(v) { return String(v == null ? "" : v).replace(/\D/g, ""); }
  function pad(n) { return (n < 10 ? "0" : "") + n; }

  function county(v) {
    var k = key(v).replace(/^saint /, "st ").replace(/ county$/, "");
    for (var i = 0; i < COUNTIES.length; i++) if (key(COUNTIES[i]) === k || key(COUNTIES[i]).replace(/ /g, "") === k.replace(/ /g, "")) return COUNTIES[i];
    return null;
  }
  function state(v) {
    var k = key(v);
    if (k === "district of columbia" || k === "washington dc") k = "dc"; // the portal's list says "Washington D.C."
    for (var i = 0; i < STATES.length; i++) if (STATES[i][0].toLowerCase() === k || key(STATES[i][1]) === k) return STATES[i];
    return null;
  }

  /* A date typed as 1/2/1980, 1-2-80, 01021980 or 1.2.1980, read as month, day, year. */
  function dateParts(v) {
    var s = squeeze(v), m = s.match(/^(\d{1,2})[\/\-. ](\d{1,2})[\/\-. ](\d{2}|\d{4})$/) || s.match(/^(\d{2})(\d{2})(\d{4})$/);
    if (!m) return null;
    var mo = +m[1], d = +m[2], y = +m[3];
    if (m[3].length === 2) { var now = new Date().getFullYear() % 100; y += y > now ? 1900 : 2000; }
    var real = new Date(y, mo - 1, d);
    return { mo: mo, d: d, y: y, real: mo >= 1 && mo <= 12 && real.getFullYear() === y && real.getMonth() === mo - 1 && real.getDate() === d, when: real };
  }

  function titleCase(s) {
    if (s !== s.toLowerCase() && s !== s.toUpperCase()) return s; // typed with care already
    return s.toLowerCase().replace(/\b([a-z])([a-z']*)/g, function (_, a, b) { return a.toUpperCase() + b; })
      .replace(/\b(Ne|Nw|Se|Sw)\b/g, function (w) { return w.toUpperCase(); }).replace(/\bP\.?\s?O\.?\s+Box\b/i, "PO Box");
  }

  /* An address tidied on this page: spacing, capitals, the state's two letters, the ZIP code's
     shape. It is not checked against any list of real addresses. */
  function tidyAddress(v) {
    var flat = squeeze(String(v == null ? "" : v).replace(/\s*\n\s*/g, ", ")).replace(/\s+,/g, ",").replace(/,+/g, ",").replace(/,$/, "");
    var out = { text: flat, missing: [] };
    if (!flat) return out;
    var rest = flat, zip = "", st = null;
    var z = rest.match(/[,\s]+(\d{5})(?:[-\s]?(\d{4}))?$/);
    if (z) { zip = z[1] + (z[2] ? "-" + z[2] : ""); rest = rest.slice(0, z.index); } else out.missing.push("ZIP code");
    var words = rest.split(/[,\s]+/);
    for (var n = 3; n >= 1 && !st; n--) {
      var tail = words.slice(-n).join(" "), hit = words.length > n ? state(tail) : null;
      if (hit && (n > 1 || tail.length > 2 || tail === tail.toUpperCase() || z)) { st = hit; rest = rest.replace(new RegExp("[,\\s]+" + tail.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/ /g, "\\s+") + "$"), ""); }
    }
    if (!st) out.missing.push("state");
    var parts = rest.split(/\s*,\s*/).filter(Boolean).map(titleCase);
    var last = [st ? st[0] : "", zip].filter(Boolean).join(" ");
    if (parts.length >= 2) { var city = parts.pop(); out.text = parts.join(", ") + "\n" + city + (last ? ", " + last : ""); }
    else out.text = parts.join("") + (last ? ", " + last : "");
    return out;
  }

  var KINDS = {
    county: { list: COUNTIES, placeholder: "Start typing, or pick from the list" },
    state: { list: STATES.map(function (s) { return s[1]; }), placeholder: "State" },
    /* The courts offered depend on the county already given. With no county, or off the built page, there are none and the field is plain typing. */
    court: { list: function (answers) { return (root.COURTS_BY_COUNTY || {})[county(answers && answers.county) || ""] || []; }, placeholder: "Optional" },
    race: { list: RACES, placeholder: "Pick from the list" },
    hair: { list: HAIR, placeholder: "Pick from the list" },
    eyes: { list: EYES, placeholder: "Pick from the list" },
    suffix: { list: CHOICES.suffix, placeholder: "JR, SR, II" },
    title: { list: CHOICES.title },
    mark: { list: CHOICES.mark, placeholder: "Pick from the list" },
    casetype: { list: CHOICES.casetype, placeholder: "Pick from the list, or type its two letters" },
    date: { inputmode: "numeric", maxlength: 10, placeholder: "MM/DD/YYYY" },
    dob: { inputmode: "numeric", maxlength: 10, placeholder: "MM/DD/YYYY" },
    phone: { inputmode: "tel", maxlength: 20, placeholder: "(317) 555-0100" },
    email: { inputmode: "email", placeholder: "name@example.com" },
    ssn: { inputmode: "numeric", maxlength: 11, placeholder: "000-00-0000" },
    money: { inputmode: "decimal", maxlength: 12, placeholder: "0.00" },
    years: { inputmode: "numeric", maxlength: 3 },
    times: { picks: TIMES, placeholder: "Pick below, or type" },
    address: { placeholder: "Street address\nCity, State ZIP" }
  };

  function attrs(kind) { return KINDS[kind] || {}; }

  /* The answer as it is kept once the person leaves the field. An answer that does not parse is left alone. */
  function format(kind, v) {
    var s = squeeze(v), d, n;
    if (!s) return kind === "address" ? String(v || "").trim() : s;
    switch (kind) {
      case "county": return county(s) || s;
      case "state": d = state(s); return d ? d[1] : s;
      case "race": case "hair": case "eyes": case "suffix": case "title": case "mark": case "casetype": return choice(kind, s) || s;
      case "date": case "dob": d = dateParts(s); return d && d.real ? pad(d.mo) + "/" + pad(d.d) + "/" + d.y : s;
      case "phone": n = digits(s); if (n.length === 11 && n[0] === "1") n = n.slice(1); return n.length === 10 && !/[a-z]/i.test(s.replace(/\b(ext|x)\b.*$/i, "")) ? "(" + n.slice(0, 3) + ") " + n.slice(3, 6) + "-" + n.slice(6) : s;
      case "email": return s.replace(/\s+/g, "");
      case "ssn": n = digits(s); return n.length === 9 ? n.slice(0, 3) + "-" + n.slice(3, 5) + "-" + n.slice(5) : s;
      case "money": n = s.replace(/[$,\s]/g, ""); return /^\d+(\.\d{1,2})?$/.test(n) ? (+n).toFixed(2) : s;
      case "address": return String(v).trim();
      default: return s;
    }
  }

  /* One plain sentence when the answer does not look like its kind, or "". ctx.other is another answer to compare with. */
  function note(kind, v, ctx) {
    var s = squeeze(v), d, n;
    if (!s) return "";
    switch (kind) {
      case "county": return county(s) ? "" : "“" + s + "” is not the name of an Indiana county. Pick one from the list, or check the spelling.";
      case "state": return state(s) ? "" : "Use the state’s name or its two letters, like IN.";
      case "race": case "hair": case "eyes": case "suffix": case "title": case "mark": case "casetype": return choice(kind, s) ? "" : "“" + s + "” is not one of the choices on the court’s filing portal. Pick one from the list.";
      case "date": case "dob":
        d = dateParts(s);
        if (!d) return "Write the date as month, day, year: MM/DD/YYYY.";
        if (!d.real) return "There is no such date. Check the month and the day.";
        if (kind === "dob" && d.when > new Date()) return "This date is in the future.";
        return "";
      case "phone": n = digits(s); if (n.length === 11 && n[0] === "1") n = n.slice(1); return n.length === 10 ? "" : "A phone number has 10 digits with its area code. This one has " + n.length + ".";
      case "email":
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(s)) return "An email address looks like name@example.com.";
        return ctx && ctx.other && key(ctx.other) === key(s) ? ctx.same : "";
      case "ssn": n = digits(s); return n.length === 9 ? "" : "A Social Security number has 9 digits. This one has " + n.length + ".";
      case "money": return /^\d+(\.\d{1,2})?$/.test(s.replace(/[$,\s]/g, "")) ? "" : "Write the amount in numbers, like 125.50.";
      case "years": return /^\d{1,3}$/.test(s) ? "" : "Write the age as a number.";
      case "address": d = tidyAddress(v); return d.missing.length ? "This address has no " + d.missing.join(" and no ") + "." : "";
      default: return "";
    }
  }

  /* The quick picks under "best times": choosing one adds it to what is typed, choosing it again takes it out. */
  function togglePick(v, pick) {
    var list = squeeze(v).split(/\s*,\s*/).filter(Boolean), at = -1;
    list.forEach(function (x, i) { if (x.toLowerCase() === pick.toLowerCase()) at = i; });
    if (at >= 0) list.splice(at, 1); else list.push(pick);
    return list.join(", ");
  }
  function hasPick(v, pick) { return squeeze(v).split(/\s*,\s*/).some(function (x) { return x.toLowerCase() === pick.toLowerCase(); }); }

  var API = { KINDS: KINDS, COUNTIES: COUNTIES, STATES: STATES, TIMES: TIMES, RACES: RACES, HAIR: HAIR, EYES: EYES, CHOICES: CHOICES, attrs: attrs, format: format, note: note, tidyAddress: tidyAddress, togglePick: togglePick, hasPick: hasPick };
  root.INPUTS = API;
  if (typeof module !== "undefined" && module.exports) module.exports = API;
})(typeof window !== "undefined" ? window : this);
