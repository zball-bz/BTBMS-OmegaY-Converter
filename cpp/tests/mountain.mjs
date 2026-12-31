// Optional parity check against Phyrion1343's independent column-first
// implementation. Pass the path to that project's omega-y/engine.js.
// The reference engine is never used by the converter at runtime.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const [reference, binary = "build/native/btbms", wasm = "build/wasm/engine.mjs", ...files] =
  process.argv.slice(2);
if (!reference) throw Error("Supply the path to omega-y/engine.js");
const oracle = createRequire(import.meta.url)(resolve(reference));
const { default: create } = await import(pathToFileURL(resolve(wasm)));
const core = await create();
const wasmGraph = (word) => JSON.parse(core.ccall("build_mountain", "string", ["string"], [word]));
const corpus = new Set([
  "1",
  "1,3",
  "1,321",
  "1,512",
  "1,1,1",
  "1,2,4",
  "1,2,4,5,8",
  "1,4,18,48,32",
  "1,4,8,18,48,32",
  "1,5,26,134,115,284",
  "1,3,10,29,36",
  "1,4,17,18,2,6,23,38,43",
  "1,4,5,2,6,9,17,13,5,16,26,61,54,82,93",
]);
let seed = 481516;
for (let i = 0; i < 800; i++) {
  const next = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0);
  const word = [1];
  const n = (next() % 10) + 2;
  while (word.length < n) word.push(1 + (next() % 26));
  corpus.add(word.join(","));
}
for (const file of files)
  for (const line of readFileSync(file, "utf8").trimEnd().split("\n")) {
    const y = line.split("\t")[0];
    if (y && y !== "∅") corpus.add(y);
  }

function expected(raw) {
  const m = oracle.build(raw.split(",").map(BigInt));
  const rank = new Map(m.rows.map((h, i) => [h.join(","), i]));
  const point = (x) => (x ? [x.column, rank.get(x.row.join(","))] : null);
  const rows = m.rows.map((h) => h.flatMap((c, i) => (c ? [[i, c]] : [])).reverse());
  const columns = m.columns.map((col) =>
    col.map((n) => ({
      value: n.value.toString(),
      row: rank.get(n.row.join(",")),
      left: point(n.left),
      right: point(n.right),
    })),
  );
  return { ok: true, originalColumns: columns.length, moreRows: false, rows, columns };
}
let checked = 0,
  nodes = 0,
  edges = 0,
  partial = 0;
const words = [...corpus];
for (let offset = 0; offset < words.length; offset += 256) {
  const batch = words.slice(offset, offset + 256);
  const input = batch.map((y) => "mountain\t" + y + "\n").join("");
  const result = spawnSync(binary, ["--batch"], { input, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  assert.equal(result.status, 0, result.error?.message || result.stderr);
  const lines = result.stdout.trimEnd().split("\n");
  assert.equal(lines.length, batch.length);
  for (let j = 0; j < lines.length; j++) {
    const y = batch[j],
      a = JSON.parse(lines[j]);
    assert.deepEqual(wasmGraph(y), a, y);
    const inputs = y.split(",");
    assert.equal(a.originalColumns, inputs.length);
    assert.equal(a.columns.length, Math.min(inputs.length, 256));
    // The union of occupied rows and hence the indices change when a
    // suffix is hidden. Recompute the oracle on the same visible prefix.
    const b = expected(inputs.slice(0, a.columns.length).join(","));
    b.originalColumns = inputs.length;
    if (a.moreRows) {
      assert(b.rows.length > a.rows.length, y);
      b.rows.length = a.rows.length;
      b.columns = b.columns.map((col) => col.filter((cell) => cell.row < a.rows.length));
      b.moreRows = true;
      partial++;
    }
    if (a.columns.length < inputs.length && !a.moreRows) partial++;
    assert.deepEqual(a, b, y);
    for (const col of a.columns) {
      nodes += col.length;
      edges += col.length - 1;
    }
    checked++;
  }
  if (offset % 8192 === 0) console.log("checked", checked);
}
console.log({ checked, nodes, triangles: edges, partial });
