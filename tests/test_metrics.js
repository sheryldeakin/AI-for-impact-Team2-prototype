/* The dashboard's counts: time per part, button presses, what a sent petition adds. */
var assert = require("assert"), path = require("path");
var M = require(path.join(__dirname, "..", "src", "metrics.js"));
var t = 0, m = M.create(function () { return t; });

var s = m.snapshot();
assert.deepStrictEqual(s.partSeconds, [0, 0, 0, 0, 0, 0], "starts with no time");
assert.strictEqual(s.sent + s.help + s.back + s.unknownTotal + s.returned, 0, "starts with no counts");

m.part(0); t += 30000; m.part(2); t += 90000; m.pause(); t += 500000; m.part(2); t += 10000;
s = m.snapshot();
assert.deepStrictEqual(s.partSeconds, [30, 0, 100, 0, 0, 0], "time is kept per part and stops while paused");
assert.strictEqual(s.totalSeconds, 130);
t += 5000;
assert.strictEqual(m.snapshot().partSeconds[2], 105, "a snapshot does not stop the clock");
m.part(2);
assert.strictEqual(m.snapshot().partSeconds[2], 105, "naming the same part again does not reset its time");

m.help(); m.help(); m.back(); m.unknown("What is their date of birth?"); m.unknown("What is their date of birth?"); m.unknown("Where do they work?");
s = m.snapshot();
assert.strictEqual(s.help, 2); assert.strictEqual(s.back, 1); assert.strictEqual(s.unknownTotal, 3);
assert.deepStrictEqual(s.unknown[0], ["What is their date of birth?", 2], "questions are ranked by count");

m.sent([{ title: "What is their current address?", text: "typed words must not be kept" }], { email: true, text: false });
m.sent([], { email: false, text: true });
m.sent([], { email: false, text: false });
m.returned();
s = m.snapshot();
assert.strictEqual(s.sent, 3); assert.strictEqual(s.sentClean, 2); assert.strictEqual(s.returned, 1);
assert.deepStrictEqual(s.flagged, [["What is their current address?", 1]]);
assert.deepStrictEqual(s.channel, [["Email", 1], ["Text message", 1], ["No updates chosen", 1]]);
assert.ok(JSON.stringify(s).indexOf("typed words") < 0, "nothing but the question's title is kept from a flagged item");

m.reset();
assert.strictEqual(m.snapshot().sent, 0, "reset clears the counts");
console.log("metrics: all assertions passed");
