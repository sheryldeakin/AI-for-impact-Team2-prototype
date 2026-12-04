/* The kinds of answer, tested without a browser.
       node tests/test_inputs.js
   How each kind is tidied when the person leaves the field, and when a note is shown. A note
   never blocks, so these only check what is kept and what is said. Exit 1 on any fault. */
"use strict";
var path = require("path");
var I = require(path.join(__dirname, "..", "src", "inputs.js"));

var fails = 0, passed = 0;
function eq(got, want, label) { if (got === want) passed++; else { fails++; console.log("FAIL  " + label + "\n      got  " + JSON.stringify(got) + "\n      want " + JSON.stringify(want)); } }
function ok(c, label) { if (c) passed++; else { fails++; console.log("FAIL  " + label); } }

/* Counties: Indiana has 92, each once, in order. */
eq(I.COUNTIES.length, 92, "92 counties");
eq(new Set(I.COUNTIES).size, 92, "no county twice");
[["marion", "Marion"], ["  MARION county ", "Marion"], ["st joseph", "St. Joseph"], ["Saint Joseph", "St. Joseph"], ["laporte", "LaPorte"], ["La Porte", "LaPorte"], ["dekalb", "DeKalb"], ["De Kalb County", "DeKalb"]].forEach(function (c) {
  eq(I.format("county", c[0]), c[1], "county " + JSON.stringify(c[0]));
  eq(I.note("county", c[0]), "", "no note for county " + JSON.stringify(c[0]));
});
eq(I.format("county", "Marian"), "Marian", "a misspelt county is kept as typed");
ok(/not the name of an Indiana county/.test(I.note("county", "Marian")), "a misspelt county gets a note");
eq(I.note("county", ""), "", "an empty county gets no note here: the petition's own requirement covers it");

/* Dates. */
[["1/2/1980", "01/02/1980"], ["01021980", "01/02/1980"], ["1-2-1980", "01/02/1980"], ["12.31.2025", "12/31/2025"], ["1/2/80", "01/02/1980"]].forEach(function (c) { eq(I.format("date", c[0]), c[1], "date " + c[0]); });
eq(I.format("date", "last spring"), "last spring", "a date that is not one is kept as typed");
ok(/MM\/DD\/YYYY/.test(I.note("date", "last spring")), "and gets the format note");
ok(/no such date/.test(I.note("date", "02/30/2024")), "30 February gets a note");
eq(I.note("date", "02/29/2024"), "", "29 February 2024 is a date");
ok(/no such date/.test(I.note("date", "13/01/2024")), "month 13 gets a note");
ok(/future/.test(I.note("dob", "01/01/2999")), "a birth date in the future gets a note");
eq(I.note("date", "01/01/2999"), "", "a plain date may be in the future");

/* Phones. */
[["3175550100", "(317) 555-0100"], ["317-555-0100", "(317) 555-0100"], ["1 (317) 555 0100", "(317) 555-0100"], ["317.555.0100", "(317) 555-0100"]].forEach(function (c) { eq(I.format("phone", c[0]), c[1], "phone " + c[0]); eq(I.note("phone", c[0]), "", "no note for " + c[0]); });
eq(I.format("phone", "555-0100"), "555-0100", "seven digits are kept as typed");
ok(/has 7/.test(I.note("phone", "555-0100")), "seven digits get a note saying seven");

/* Email. */
eq(I.format("email", " ann @example.com "), "ann@example.com", "spaces come out of an email");
eq(I.note("email", "ann@example.com"), "", "a plain email gets no note");
ok(/looks like/.test(I.note("email", "ann.example.com")), "no @ gets a note");
ok(/looks like/.test(I.note("email", "ann@example")), "no ending gets a note");
eq(I.note("email", "Ann@Example.com", { other: "ann@example.com", same: "SAME" }), "SAME", "the same email as another answer gets that answer's note");
eq(I.note("email", "ann@example.com", { other: "", same: "SAME" }), "", "no other answer, no note");

/* Social Security number, money, state. */
eq(I.format("ssn", "123456789"), "123-45-6789", "ssn");
ok(/has 8/.test(I.note("ssn", "12345678")), "eight digits get a note");
eq(I.format("money", "$1,250"), "1250.00", "money");
eq(I.format("money", "about 200"), "about 200", "words in an amount are kept");
ok(/numbers/.test(I.note("money", "about 200")), "and get a note");
eq(I.format("state", "in"), "Indiana", "state by letters");
eq(I.format("state", "new york"), "New York", "state by name");
ok(I.note("state", "Indy") !== "", "not a state gets a note");

/* Race, hair color and eye color: the lists are the court's own filing portal's, word for word and in its order. */
var PORTAL = require(path.join(__dirname, "..", "sources", "portal", "dropdowns-PO_0100.json")).lists;
eq(I.RACES.join("|"), PORTAL.Race.join("|"), "race choices are the portal's");
eq(I.HAIR.join("|"), PORTAL.HairColor.join("|"), "hair color choices are the portal's");
eq(I.EYES.join("|"), PORTAL.EyeColor.join("|"), "eye color choices are the portal's");
eq(I.STATES.map(function (s) { return s[1]; }).sort().join("|"), PORTAL.UsStates.slice().sort().join("|"), "the states are the portal's 51, by its names");
eq(I.format("state", "District of Columbia"), "Washington D.C.", "the District of Columbia is kept by the portal's name");
[["race", "white", "White"], ["race", "african american", "Black"], ["race", "Native American", "American Indian - Alaskan Native"], ["hair", "blond", "Blonde or Strawberry"], ["hair", "GREY", "Gray"], ["hair", "bald", "Unknown/Bald"], ["eyes", "hazel", "Hazel"], ["eyes", "grey", "Gray"]].forEach(function (c) {
  eq(I.format(c[0], c[1]), c[2], c[0] + " " + JSON.stringify(c[1]));
  eq(I.note(c[0], c[1]), "", "no note for " + c[0] + " " + JSON.stringify(c[1]));
});
eq(I.format("hair", "dark with a streak"), "dark with a streak", "a description that is not a choice is kept as typed");
ok(/not one of the choices on the court/.test(I.note("hair", "dark with a streak")), "and gets a note naming the portal");
eq(I.note("race", ""), "", "an empty race gets no note");

/* Suffix, title, kind of mark and case type: the portal's lists, handed over whole. */
eq(I.KINDS.suffix.list.join("|"), PORTAL.Suffix.join("|"), "suffix choices are the portal's");
eq(I.KINDS.title.list.join("|"), PORTAL.NameTitles.join("|"), "title choices are the portal's");
eq(I.KINDS.mark.list.join("|"), PORTAL.Extensions.join("|"), "kinds of mark are the portal's");
eq(I.KINDS.casetype.list.length, 103, "all 103 case types are offered");
[["suffix", "jr.", "JR"], ["suffix", "iii", "III"], ["title", "Dr", "Doctor"], ["title", "mrs.", "Misses"], ["mark", "tattoos", "Tattoo"], ["casetype", "po", "PO - Order for Protection"], ["casetype", "dc - domestic relations with children", "DC - Domestic Relations with Children"]].forEach(function (c) {
  eq(I.format(c[0], c[1]), c[2], c[0] + " " + JSON.stringify(c[1]));
  eq(I.note(c[0], c[1]), "", "no note for " + c[0] + " " + JSON.stringify(c[1]));
});
eq(I.format("casetype", "cb"), "cb", "two letters shared by several case types are kept as typed");
ok(I.note("casetype", "cb") !== "", "and get a note");
eq(I.format("title", "Ms"), "Ms", "a title the portal does not list is kept as typed");

/* Addresses: tidied here, never looked up. */
[["1 main st, indianapolis, in 46204", "1 Main St\nIndianapolis, IN 46204"],
 ["1 MAIN ST\nINDIANAPOLIS IN 46204", "1 Main St\nIndianapolis, IN 46204"],
 ["12 N Elm Street, Apt 4, South Bend, Indiana 46601-1234", "12 N Elm Street, Apt 4\nSouth Bend, IN 46601-1234"],
 ["po box 12, gary, in 46401", "PO Box 12\nGary, IN 46401"],
 ["1 Main St\nIndianapolis, IN 46204", "1 Main St\nIndianapolis, IN 46204"]].forEach(function (c) {
  var t = I.tidyAddress(c[0]);
  eq(t.text, c[1], "address " + JSON.stringify(c[0]));
  eq(t.missing.length, 0, "nothing missing in " + JSON.stringify(c[0]));
  eq(I.tidyAddress(t.text).text, t.text, "tidying twice changes nothing: " + JSON.stringify(c[1]));
});
eq(I.tidyAddress("1 Main St, Indianapolis").missing.join(), "ZIP code,state", "no state and no ZIP are both named");
ok(/no ZIP code and no state/.test(I.note("address", "1 Main St, Indianapolis")), "and the note names both");
eq(I.tidyAddress("x").text, "X", "one word is left as a word");
eq(I.tidyAddress("").text, "", "an empty address stays empty");
eq(I.format("address", " 1 main st, indianapolis, in 46204 "), "1 main st, indianapolis, in 46204", "an address is not rewritten without the person choosing it");

/* Best times: the picks add to and take from what is typed. */
eq(I.togglePick("", "Mornings"), "Mornings", "first pick");
eq(I.togglePick("Mornings", "Weekends"), "Mornings, Weekends", "second pick");
eq(I.togglePick("Mornings, Weekends", "mornings"), "Weekends", "picking again takes it out");
eq(I.togglePick("after 5pm", "Evenings"), "after 5pm, Evenings", "typed words are kept");
ok(I.hasPick("Mornings, after 5", "mornings") && !I.hasPick("after 5", "Mornings"), "which picks are on");

/* Every kind gives attributes, and tidying is the same the second time. */
Object.keys(I.KINDS).forEach(function (k) {
  ["", "x", "1/2/1980", "3175550100", "ann@example.com", "marion"].forEach(function (v) {
    var once = I.format(k, v);
    eq(I.format(k, once), once, k + ": tidying twice changes nothing for " + JSON.stringify(v));
    ok(typeof I.note(k, v) === "string", k + ": a note is always text");
  });
});

console.log(passed + " passed, " + fails + " failed");
process.exit(fails ? 1 : 0);
