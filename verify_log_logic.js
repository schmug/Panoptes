
const assert = require('assert');

// Mock data
const chunks = [
  "INFO: Line 1\nINFO: Li",
  "ne 2\nINFO: Line 3",
  "\nINFO: Line 4\n"
];

const expectedLines = [
  "INFO: Line 1",
  "INFO: Line 2",
  "INFO: Line 3",
  "INFO: Line 4"
];

// --- Simulation of Component Logic ---

let finalizedLogs = [];
let pendingLog = '';

function fetchLogs(newChunk) {
  const currentPending = pendingLog;
  const combined = currentPending + newChunk;
  const parts = combined.split('\n');

  const newPending = parts[parts.length - 1];
  const completeLines = parts.slice(0, -1);

  const linesToParse = completeLines.filter(line => line.trim());

  if (linesToParse.length > 0) {
      // Simulate adding to state
      finalizedLogs = [...finalizedLogs, ...linesToParse];
  }

  pendingLog = newPending;
}

// Run simulation
console.log("Running incremental log parsing simulation...");

chunks.forEach((chunk, i) => {
  console.log(`Processing chunk ${i}: "${chunk.replace(/\n/g, '\\n')}"`);
  fetchLogs(chunk);
  console.log(`  Pending: "${pendingLog.replace(/\n/g, '\\n')}"`);
  console.log(`  Finalized Count: ${finalizedLogs.length}`);
});

// Verify results
console.log("\nVerifying results...");
assert.strictEqual(finalizedLogs.length, expectedLines.length, `Expected ${expectedLines.length} lines, got ${finalizedLogs.length}`);

finalizedLogs.forEach((line, i) => {
  assert.strictEqual(line, expectedLines[i], `Line ${i} mismatch`);
});

console.log("SUCCESS: Incremental logic matches expected output.");

// --- Verify Edge Case: Empty lines ---
console.log("\nVerifying edge cases (empty lines)...");

finalizedLogs = [];
pendingLog = '';
const edgeChunks = ["A\n", "\n", "B"];
// Expected: "A", "B" (assuming empty lines are filtered)

edgeChunks.forEach(chunk => fetchLogs(chunk));

// If we filter, we expect A and B.
// "A\n" -> complete "A", pending ""
// "\n" -> combined "\n" -> split ["", ""]. complete "", pending "". filtered -> nothing.
// "B" -> combined "B". split ["B"]. complete [], pending "B".

// Wait, if pending is "B", it's not in finalizedLogs yet.
// Logic says: combine finalized + pending for render.

const renderLogs = [...finalizedLogs];
if (pendingLog.trim()) {
    renderLogs.push(pendingLog);
}

console.log("Rendered Logs:", renderLogs);
assert.ok(renderLogs.includes("A"));
assert.ok(renderLogs.includes("B"));
console.log("SUCCESS: Edge cases handled.");
