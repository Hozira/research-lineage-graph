const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const html = readFileSync(join(__dirname, "../viewer/index.html"), "utf8");
const [, script] = html.match(/<script id="evidence-paths">([\s\S]*?)<\/script>/);
const resolve = runInNewContext(script + "\nresolveEvidence", { URL });
const base = "https://example.org/topics/a/graph.json";

test("relative evidence stays under the topic and preserves literal filename characters", () => {
  const path = "runs/结果 #1?%.csv";
  assert.deepEqual(Array.from(resolve({ path }).parts), ["runs", "结果 #1?%.csv"]);
  assert.equal(resolve({ path }, base).href, "https://example.org/topics/a/runs/" + encodeURIComponent("结果 #1?%.csv"));
  assert.equal(resolve({ path: "../other.txt" }, base).href, undefined);
  assert.equal(resolve({ path: "..\\other.txt" }).parts, undefined);
});

test("absolute filesystem paths keep their local meaning when the graph is served over HTTP", () => {
  for (const [path, href] of [
    ["/tmp/a b#c?.txt", "file:///tmp/a%20b%23c%3F.txt"],
    ["C:\\报告\\a #?.txt", "file:///C:/" + encodeURIComponent("报告") + "/a%20%23%3F.txt"],
    ["\\\\fileserver\\share\\a#b.txt", "file://fileserver/share/a%23b.txt"],
  ]) {
    assert.equal(resolve({ path }, base).href, href);
    assert.equal(resolve({ path }).parts, undefined);
  }
});

test("URL fields use URL semantics and accept only supported protocols after parsing", () => {
  assert.equal(resolve({ url: "/reports/a?q=1#row" }, base).href, "https://example.org/reports/a?q=1#row");
  for (const url of ["http://example.org/r", "https://example.org/r", "file:///tmp/a%20b"]) {
    assert.equal(resolve({ url }, base).href, url);
  }
  for (const url of ["mailto:research@example.org", "custom:", "\tcustom:", "cus\ntom:", "javascript:", "data:"]) {
    assert.equal(resolve({ url }, base).href, undefined);
  }
});
