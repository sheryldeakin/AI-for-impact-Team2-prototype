/* Checks the automated messages against the safety rules in the design spec.
       node tests/test_messages.js
   A filer may share a phone or an email account with the person they are filing against, so
   no template may name the case type or the other person, and a text or call must not state
   what happened. Exit 1 on any fault. */
"use strict";
var fs = require("fs"), path = require("path");
var M = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "src", "messages.json"), "utf8"));

var BANNED = ["protection", "protective", "petition", "order", "respondent", "abuse", "violence", "harass", "stalk", "restrain", "domestic", "victim", "judge", "hearing", "denied", "granted", "accepted", "returned", "correction"];
/* Words a text or call must not carry because they state what happened. The email may say
   the clerk accepted a filing or that a correction is due; a text and a call may not. */
var STATUS = ["accepted", "returned", "correction", "granted", "denied", "judge", "hearing", "fix", "needs"];
var EMAIL_ALLOWED = ["accepted", "correction", "returned"];

var faults = 0;
function fail(msg) { faults++; console.log("FAIL  " + msg); }

Object.keys(M.kinds).forEach(function (k) {
  var kind = M.kinds[k];
  var texts = {
    "email subject": kind.email.subject, "email body": kind.email.body, "text": kind.text, "call": kind.call
  };
  Object.keys(texts).forEach(function (ch) {
    var t = texts[ch].toLowerCase();
    BANNED.forEach(function (w) {
      if (t.indexOf(w) < 0) return;
      var emailOk = ch.indexOf("email") === 0 && EMAIL_ALLOWED.indexOf(w) >= 0 && ["protection", "protective", "petition", "order", "respondent", "judge", "hearing", "granted", "denied"].indexOf(w) < 0;
      if (!emailOk) fail(k + " " + ch + " contains \"" + w + "\"");
    });
    if (ch === "text" || ch === "call") {
      STATUS.forEach(function (w) { if (t.indexOf(w) >= 0) fail(k + " " + ch + " states a status (\"" + w + "\")"); });
    }
  });
  if (kind.text.length > 160) fail(k + " text is longer than one message (" + kind.text.length + ")");
});
Object.keys(M.triggers).forEach(function (uid) {
  if (!M.kinds[M.triggers[uid]]) fail("trigger " + uid + " points at a missing message " + M.triggers[uid]);
});
console.log(faults + " fault(s) in " + Object.keys(M.kinds).length + " messages");
process.exit(faults ? 1 : 0);
