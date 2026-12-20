/**
 * Minimal end-to-end harness.
 *
 * These checks drive the real app in a real browser against a running backend, which is
 * the only place several of the product principles can actually be verified: that no
 * tab crashes, that Ask refuses the questions it must refuse, that deleting an account
 * really signs you out, and that every page is free of WCAG A/AA violations.
 *
 * It is deliberately a plain script rather than a test-runner setup - it has one job and
 * no configuration. The important part is that a failed check sets the exit code, so
 * this can gate a release instead of printing into the void.
 */

const path = require("path");
const fs = require("fs");

let failures = 0;
let checks = 0;

/** Record one check. Truthy passes, anything else fails and fails the run. */
function ok(label, value) {
  checks += 1;
  if (!value) failures += 1;
  console.log(`${value ? "PASS" : "FAIL"}  ${label}`);
  return Boolean(value);
}

/** Directory for screenshots. Gitignored - they are debugging aids, not artefacts. */
const SHOTS = path.join(__dirname, "screenshots");

function shotPath(name) {
  fs.mkdirSync(SHOTS, { recursive: true });
  return path.join(SHOTS, name);
}

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:3000";

/** Wrap a driver so an exception or any failed check exits non-zero. */
function run(name, driver) {
  driver()
    .then(() => {
      console.log(`\n${name}: ${checks - failures}/${checks} checks passed`);
      process.exit(failures === 0 ? 0 : 1);
    })
    .catch((error) => {
      console.error(`\n${name} ABORTED: ${error.message}`);
      process.exit(1);
    });
}

module.exports = { ok, run, shotPath, BASE_URL };
