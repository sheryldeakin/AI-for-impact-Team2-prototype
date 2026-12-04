/*
 * Individual contribution: Usability Testing
 * Indiana Court Filing Prototype
 *
 * Tests:
 * 1. Incident description statistics
 * 2. Average form completion time
 * 3. Starting and stopping points
 * 4. Pause, resume and restart behavior
 */

"use strict";

const assert = require("assert");
const METRICS = require("../src/metrics.js");

let passed = 0;
let failed = 0;

// Create an independent analytics system for each test
function setup() {
  let clock = 0;

  const metrics = METRICS.create(function () {
    return clock;
  });

  return {
    metrics: metrics,

    advance: function (milliseconds) {
      clock += milliseconds;
    }
  };
}

// Run each test and report its result
function test(name, action) {
  try {
    action();
    passed++;
    console.log("PASS: " + name);
  } catch (error) {
    failed++;
    console.error("FAIL: " + name);
    console.error(error.message);
  }
}

// UT01: Initial statistics
test("UT01 - Initial statistics are zero", function () {
  const s = setup();
  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 0);
  assert.strictEqual(result.completedForms, 0);
  assert.strictEqual(result.incompleteForms, 0);
  assert.strictEqual(result.incidentCount, 0);
  assert.strictEqual(result.avgIncidentWords, 0);
  assert.strictEqual(result.avgCompletionSeconds, 0);
});

// UT02: Incident description averages
test("UT02 - Incident description averages", function () {
  const s = setup();

  s.metrics.recordIncident(40, 200);
  s.metrics.recordIncident(60, 300);
  s.metrics.recordIncident(80, 400);

  const result = s.metrics.snapshot();

  assert.strictEqual(result.incidentCount, 3);
  assert.strictEqual(result.incidentWords, 180);
  assert.strictEqual(result.avgIncidentWords, 60);
  assert.strictEqual(result.avgIncidentChars, 300);
});

// UT03: Invalid and empty descriptions
test("UT03 - Invalid descriptions are excluded", function () {
  const s = setup();

  s.metrics.recordIncident(0, 0);
  s.metrics.recordIncident(-5, 20);
  s.metrics.recordIncident(10, -1);
  s.metrics.recordIncident("invalid", 100);

  const result = s.metrics.snapshot();

  assert.strictEqual(result.incidentCount, 0);
  assert.strictEqual(result.avgIncidentWords, 0);
});

// UT04: Average form completion time
test("UT04 - Average completion time", function () {
  const s = setup();

  // First completed petition: 6 minutes
  s.metrics.part(0);
  s.advance(360000);
  s.metrics.sent([], {});

  // Second completed petition: 10 minutes
  s.metrics.part(0);
  s.advance(600000);
  s.metrics.sent([], {});

  const result = s.metrics.snapshot();

  assert.strictEqual(result.completedForms, 2);
  assert.strictEqual(result.avgCompletionSeconds, 480);
});

// UT05: Starting points
test("UT05 - Starting section is recorded", function () {
  const s = setup();

  s.metrics.part(0);
  s.metrics.part(1);
  s.metrics.part(2);

  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 1);
  assert.deepStrictEqual(result.startParts, [["0", 1]]);
  assert.strictEqual(result.activeForms, 1);
});

// UT06: Stopping points
test("UT06 - Incomplete stopping section", function () {
  const s = setup();

  s.metrics.part(0);
  s.metrics.part(1);
  s.metrics.part(2);
  s.metrics.part(3);

  // User leaves before submitting
  s.metrics.stopForm();

  const result = s.metrics.snapshot();

  assert.strictEqual(result.incompleteForms, 1);
  assert.strictEqual(result.completedForms, 0);
  assert.deepStrictEqual(result.stopParts, [["3", 1]]);
  assert.strictEqual(result.activeForms, 0);
});

// UT07: Pause and resume
test("UT07 - Pause time is excluded", function () {
  const s = setup();

  s.metrics.part(0);
  s.advance(60000);

  // Pause for two minutes
  s.metrics.pause();
  s.advance(120000);

  // Resume for one minute
  s.metrics.part(0);
  s.advance(60000);
  s.metrics.sent([], {});

  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 1);
  assert.strictEqual(result.completedForms, 1);
  assert.strictEqual(result.incompleteForms, 0);
  assert.strictEqual(result.avgCompletionSeconds, 120);
});

// UT08: Start over
test("UT08 - Restart records incomplete attempt", function () {
  const s = setup();

  s.metrics.part(0);
  s.metrics.part(2);
  s.advance(300000);

  // End incomplete attempt
  s.metrics.restartForm();

  // Begin a new attempt
  s.metrics.part(0);
  s.advance(120000);
  s.metrics.sent([], {});

  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 2);
  assert.strictEqual(result.incompleteForms, 1);
  assert.strictEqual(result.completedForms, 1);
  assert.strictEqual(result.avgCompletionSeconds, 120);
  assert.deepStrictEqual(result.stopParts, [["2", 1]]);
});

// UT09: Completion rate
test("UT09 - Completion rate calculation", function () {
  const s = setup();

  // Three completed attempts
  for (let i = 0; i < 3; i++) {
    s.metrics.part(0);
    s.advance(60000);
    s.metrics.sent([], {});
  }

  // Two incomplete attempts
  for (let i = 0; i < 2; i++) {
    s.metrics.part(0);
    s.metrics.part(3);
    s.metrics.stopForm();
  }

  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 5);
  assert.strictEqual(result.completedForms, 3);
  assert.strictEqual(result.incompleteForms, 2);
  assert.strictEqual(result.completionRate, 60);
});

// UT10: Reset
test("UT10 - Reset clears testing statistics", function () {
  const s = setup();

  s.metrics.part(0);
  s.metrics.recordIncident(20, 100);
  s.advance(60000);
  s.metrics.sent([], {});

  s.metrics.reset();

  const result = s.metrics.snapshot();

  assert.strictEqual(result.formsStarted, 0);
  assert.strictEqual(result.completedForms, 0);
  assert.strictEqual(result.incidentCount, 0);
  assert.strictEqual(result.avgCompletionSeconds, 0);
  assert.strictEqual(result.incompleteForms, 0);
});


// UT11: Actual petition page identifiers
test("UT11 - Page-level usability tracking", function () {
  const s = setup();

  s.metrics.part(0, "county");
  s.advance(2000);

  s.metrics.part(3, "inc");
  s.advance(3000);

  const run = s.metrics.currentRun();

  assert.strictEqual(run.first_step_id, "county");
  assert.strictEqual(run.last_step_id, "inc");
  assert.strictEqual(run.seconds_spent, 5);

  s.metrics.stopForm();

  const result = s.metrics.snapshot();

  assert.deepStrictEqual(
    result.startParts, [["county", 1]]
  );

  assert.deepStrictEqual(
    result.stopParts, [["inc", 1]]
  );

  assert.strictEqual(
    result.incompleteForms, 1
  );

  assert.strictEqual(
    s.metrics.currentRun(), null
  );
});

// Final testing report
console.log("\n==============================");
console.log("USABILITY ANALYTICS TEST REPORT");
console.log("==============================");
console.log("Total tests: " + (passed + failed));
console.log("Passed: " + passed);
console.log("Failed: " + failed);

if (failed === 0) {
  console.log("All usability analytics tests passed.");
} else {
  process.exitCode = 1;
}
