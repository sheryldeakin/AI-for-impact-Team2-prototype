/* Stored questions for the clerk review view, in the same shape as the tracker's. Each answer is
   a fixed lead-in plus quotations the register holds; the build checks those quotations. */
(function (root) {
  "use strict";
  var A = function (q, intro, ids) { return { q: q, intro: intro, ids: ids }; };
  var R = function (q) { return { q: q, refuse: true }; };
  root.CLERK_ASK = {
    1: [
      A("When may a clerk reject a filing?", "Trial Rule 88 says:", ["S09", "S31"]),
      A("What happens to a filing that cannot be processed?", "Trial Rule 88 says:", ["S10"]),
      A("What about a filing that does not conform?", "Trial Rule 88 says:", ["S11"]),
      A("Does the filer keep the original filing date?", "Trial Rule 88 says:", ["S13"]),
      A("When does the clerk move a filing to the judge?", "The deskbook says:", ["S14"]),
      A("Which contact details does the clerk enter?", "The deskbook says:", ["S16"]),
      R("Should I return this filing?")
    ]
  };
})(typeof window !== "undefined" ? window : globalThis);
