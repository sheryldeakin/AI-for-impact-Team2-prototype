
"use strict";

// Monal: check that both privacy features remain in the project.
const fs = require("fs");
const assert = require("assert");
const path = require("path");

const root = path.join(__dirname, "..");

const source = fs.readFileSync(
  path.join(root, "src", "prepare.js"),
  "utf8"
);

const website = fs.readFileSync(
  path.join(root, "indiana-filing.html"),
  "utf8"
);

// Feature 1: Before You Begin privacy guide.
assert.ok(
  source.includes("var privacyGuide = isIntro"),
  "Introductory privacy guide is missing"
);

assert.ok(
  source.includes("Before you begin: public and confidential information"),
  "Introductory privacy heading is missing"
);

// Feature 2: Public email warning.
assert.ok(
  source.includes('s.id === "pubEmail"'),
  "Public email condition is missing"
);

assert.ok(
  source.includes("Privacy reminder: public email address"),
  "Public email privacy message is missing"
);

// Verify the privacy reminders are included in screen rendering.
assert.ok(
  source.includes("privacyReminder + privacyGuide + explain + banner +"),
  "Privacy reminders are not connected to the screen"
);

// Verify the built website contains both headings.
assert.ok(
  website.includes("Before you begin: public and confidential information"),
  "Introductory privacy guide is missing from the build"
);

assert.ok(
  website.includes("Privacy reminder: public email address"),
  "Public email warning is missing from the build"
);

console.log("Monal privacy checks: 7 passed, 0 failed");
