/* How much effort each petition question asks of the person, read from the step table.
       node tests/friction.js [--report out.html]
   For every question it lists what has to be typed and what can be picked, the help each typed
   answer has (a list, a keyboard, a tidy-up, a note), and what still costs effort. It exits 1
   when an answer of a known kind (a date, a phone number, an email, a ZIP code, a county, a
   state, an amount, an age, a height or weight, a Social Security number) is left as plain typing, so a new question
   cannot be added without its kind. Everything else it prints is for a person to read and judge. */
"use strict";
var fs = require("fs"), path = require("path");
var root = path.join(__dirname, "..");
global.window = global;
/* PETITION_DATA points at another copy of the step table, which is how this check is shown to fail. */
new Function(fs.readFileSync(process.env.PETITION_DATA || path.join(root, "src/petition-data.js"), "utf8"))();
var I = require(path.join(root, "src/inputs.js"));
var P = global.PETITION3;

var HELP = {
  county: "pick from Indiana’s 92 counties or type; spelling and capitals fixed",
  state: "pick from the states or type; two letters accepted",
  court: "pick from the courts in the county already given (court directory; Allen from the portal), or type; optional",
  race: "pick from the court portal’s 5 choices or type",
  hair: "pick from the court portal’s 13 choices or type",
  eyes: "pick from the court portal’s 10 choices or type",
  suffix: "pick from the court portal’s 8 suffixes or type",
  title: "pick from the court portal’s 4 titles or type",
  mark: "pick from the court portal’s 3 kinds or type",
  casetype: "pick from the court portal’s 103 case types, or type its two letters",
  date: "number keyboard; slashes added; impossible dates noted",
  dob: "number keyboard; slashes added; impossible and future dates noted",
  phone: "phone keyboard; brackets and dash added; wrong number of digits noted",
  email: "email keyboard; a missing @ or ending noted",
  ssn: "number keyboard; dashes added; wrong number of digits noted",
  money: "number keyboard; written as dollars and cents",
  years: "number keyboard",
  times: "six quick choices, or type",
  zip: "number keyboard; 5 digits or 5+4 kept with its dash; wrong number of digits noted",
  feet: "number keyboard, one digit; outside 3 to 8 noted",
  inches: "number keyboard, two digits; outside 0 to 11 noted",
  pounds: "number keyboard, three digits; outside 40 to 700 noted"
};

/* The kind an answer should have, told from its label, the question's title and its id. */
function expected(label, id, group) {
  var l = String(label || "");
  if (id === "county") return "county";
  if (/social security/i.test(l)) return "ssn";
  if (/email/i.test(l)) return "email";
  if (/\$/.test(l)) return "money";
  if (/birth/i.test(l)) return "dob";
  if (/\bdate\b/i.test(l) && !/date of birth, sex/i.test(l)) return "date";
  if (/^state$/i.test(l)) return "state";
  if (/^race$/i.test(l)) return "race";
  if (/^hair color$/i.test(l)) return "hair";
  if (/^eye color$/i.test(l)) return "eyes";
  if (/^suffix/i.test(l)) return "suffix";
  if (/^title/i.test(l)) return "title";
  if (/^kind of mark/i.test(l)) return "mark";
  if (/^case type$/i.test(l)) return "casetype";
  if (/^age$|how old/i.test(l)) return "years";
  if (/^zip code$/i.test(l)) return "zip";
  if (/^height: feet$/i.test(l)) return "feet";
  if (/^inches$/i.test(l)) return "inches";
  if (/^weight in pounds$/i.test(l)) return "pounds";
  if (/^(cell|home|work)$/i.test(l) && group && group.some(function (g) { return /^cell$/i.test(g.label); })) return "phone";
  if (/best times/i.test(l)) return "times";
  return null;
}
/* Answers that look as if they come from a short known list, where the list is the court's to give. */
function couldBeList(label) { return /school corporation|wireless provider|^court$/i.test(label); }

var faults = [], rows = [];
P.STEPS.forEach(function (s) {
  var f = s.field, asks = [];
  function typed(label, id, spec, area, group) {
    asks.push({ label: label, id: id, kind: spec.as || null, want: expected(label, id, group), area: !!area, placeholder: spec.placeholder || "", list: couldBeList(label) });
  }
  function items(list) {
    list.forEach(function (it) {
      if (it.kind === "choice") asks.push({ label: it.label, pick: it.options.length });
      else typed(it.label, it.id, it, false, list);
    });
  }
  switch (f.type) {
    case "text": typed(s.title, s.id, f, false); break;
    case "textarea": typed(s.title, s.id, f, true); break;
    case "choice": case "multi": asks.push({ label: s.title, pick: f.options.length, many: f.type === "multi" }); break;
    case "tiers": asks.push({ label: s.title, pick: f.tiers.reduce(function (n, t) { return n + t.options.length; }, 0), many: true }); break;
    case "group": items(f.items); break;
    case "records": items(f.items); break;
    case "incidents":
      asks.push({ label: "When (exact date, or month and year, or not sure)", id: "inc.exact", kind: "date", want: "date" });
      asks.push({ label: "Where", id: "inc.place", kind: null, want: null });
      asks.push({ label: "What happened", id: "inc.what", kind: null, want: null, area: true, own: true });
      asks.push({ label: "Who was there", id: "inc.present", kind: null, want: null });
      break;
    default: return; // a page to read, the review, the documents
  }
  var cost = [], help = [], typedN = 0, pickN = 0;
  asks.forEach(function (q) {
    if (q.pick != null) { pickN++; if (q.pick > 8) cost.push(q.pick + " choices in one list"); return; }
    typedN++;
    if (q.want && !q.kind) faults.push(s.id + ": “" + q.label + "” is a " + q.want + " and is left as plain typing");
    if (q.kind) help.push((asks.length > 1 ? q.label + ": " : "") + (HELP[q.kind] || q.kind));
    else if (q.list) cost.push("“" + q.label + "” is typed, and may be a short list on the court’s form");
    else if (q.area) cost.push((asks.length > 1 ? "“" + q.label + "”: " : "") + "written in the person’s own words");
  });
  if (asks.length > 5) cost.push(asks.length + " things asked on one screen");
  if (f.type === "records") cost.push("repeated for each " + f.itemLabel.toLowerCase());
  rows.push({ s: s, typed: typedN, picks: pickN, help: help, cost: cost });
});

var kinded = 0, plain = 0;
rows.forEach(function (r) { kinded += r.help.length; plain += r.typed - r.help.length; });
console.log(rows.length + " questions; " + kinded + " typed answers have a kind, " + plain + " are plain typing; " + rows.filter(function (r) { return r.cost.length; }).length + " questions with something that still costs effort");
faults.forEach(function (x) { console.log("FAIL  " + x); });

var at = process.argv.indexOf("--report");
if (at > 0 && process.argv[at + 1]) {
  var esc = function (v) { return String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); };
  var body = P.SECTIONS.map(function (name, sec) {
    var mine = rows.filter(function (r) { return r.s.section === sec; });
    if (!mine.length) return "";
    return "<h2>" + esc(name) + "</h2><table><thead><tr><th>Question</th><th>What the person does</th><th>Help it has now</th><th>What still costs effort</th></tr></thead><tbody>" + mine.map(function (r) {
      var does = [r.picks ? r.picks + (r.picks === 1 ? " choice to make" : " choices to make") : "", r.typed ? r.typed + (r.typed === 1 ? " answer to type" : " answers to type") : ""].filter(Boolean).join(", ");
      return "<tr><td><b>" + esc(r.s.title) + "</b>" + (r.s.optional ? " <span class=o>optional</span>" : "") + (r.s.show ? " <span class=o>only for some answers</span>" : "") + "</td><td>" + esc(does) + "</td><td>" + (r.help.length ? "<ul><li>" + r.help.map(esc).join("</li><li>") + "</li></ul>" : "<span class=n>none needed</span>") + "</td><td>" + (r.cost.length ? "<ul><li>" + r.cost.map(esc).join("</li><li>") + "</li></ul>" : "<span class=n>nothing found</span>") + "</td></tr>";
    }).join("") + "</tbody></table>";
  }).join("");
  var page = "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Effort per question</title><style>" +
    "body{font:15px/1.5 system-ui,Segoe UI,sans-serif;color:#141a33;background:#fafbfd;max-width:1180px;margin:0 auto;padding:32px 20px 60px}h1{font-size:28px;margin:0 0 6px}h2{font-size:18px;margin:34px 0 8px}" +
    "p.lead{color:#48506b;max-width:70ch;margin:0 0 6px}.sum{display:flex;gap:28px;flex-wrap:wrap;margin:18px 0 6px}.sum b{display:block;font-size:30px;line-height:1.1}.sum span{color:#48506b;font-size:13px}" +
    "table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;vertical-align:top;padding:9px 12px 9px 0;border-top:1px solid #d9deea;overflow-wrap:anywhere}th{font-size:12.5px;color:#48506b;font-weight:600}" +
    "th:nth-child(1){width:30%}th:nth-child(2){width:16%}ul{margin:0;padding-left:17px}.o{font-size:12px;color:#48506b;border:1px solid #d9deea;border-radius:99px;padding:0 7px;white-space:nowrap}.n{color:#7a8198}" +
    "@media(max-width:760px){table,thead,tbody,tr,th,td{display:block;width:auto}thead{display:none}td{border:0;padding:2px 0}tr{border-top:1px solid #d9deea;padding:10px 0}}" +
    "</style><h1>Effort per question</h1><p class=lead>Every question on the petition pages, with what the person has to do, the help each typed answer has, and what still costs effort. Written by <code>node tests/friction.js</code> from the petition’s step table, so it changes when a question does.</p>" +
    "<div class=sum><div><b>" + rows.length + "</b><span>questions</span></div><div><b>" + kinded + "</b><span>typed answers with help of their kind</span></div><div><b>" + plain + "</b><span>typed answers that are plain typing</span></div><div><b>" + faults.length + "</b><span>answers of a known kind left without it</span></div></div>" + body + "</html>";
  fs.writeFileSync(process.argv[at + 1], page);
  console.log("wrote " + process.argv[at + 1]);
}
process.exit(faults.length ? 1 : 0);
