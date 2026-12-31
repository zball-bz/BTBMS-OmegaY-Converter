// Same wire format as the native --batch command. No Python is loaded.
import { createInterface } from "node:readline";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const { default: create } = await import(pathToFileURL(resolve(process.argv[2])));
const runtime = await create();
for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
  const i = line.indexOf("\t");
  const kind = line.slice(0, i);
  if (i < 0 || !["y", "bt"].includes(kind)) throw Error("Expected y<TAB>word or bt<TAB>table");
  const result = runtime.ccall(
    "convert_ordinal",
    "string",
    ["number", "string"],
    [+(kind === "bt"), line.slice(i + 1)],
  );
  console.log(result);
}
