// No listening server or external site required. Route the built files to a
// synthetic HTTPS subdirectory and exercise the second build over file://.
import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";
import { extname, resolve, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "playwright-core";

const root = fileURLToPath(new URL("../../", import.meta.url));
const folder = resolve(process.env.SITE_DIR || resolve(root, "dist/site"));
const standalone = resolve(process.env.OFFLINE_FILE || resolve(root, "dist/BTBMS-OmegaY-offline.html"));
const host = "https://example.test/tools/btbms/";
let executablePath = process.env.CHROME_BIN;
if (!executablePath) {
  for (const file of [
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ]) {
    try {
      await access(file);
      executablePath = file;
      break;
    } catch {}
  }
}
const browser = await chromium.launch(executablePath ? { executablePath } : { channel: "chrome" });
const mime = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".svg": "image/svg+xml",
  ".css": "text/css",
  ".wasm": "application/wasm",
  ".woff2": "font/woff2",
};
const expected = "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))";
const y = "1,4,5,2,6,9,17,13,5,16,26,61,54,82,93";
const mode = process.env.SCREENSHOTS;
async function test(offline, width, height) {
  const context = await browser.newContext({
    viewport: { width, height },
    colorScheme: "light",
    offline,
    locale: "zh-CN",
  });
  const page = await context.newPage();
  page.setDefaultTimeout(10000);
  const bad = [],
    requests = [];
  page.on("pageerror", (err) => bad.push(err.message));
  await context.route(/^https?:/, async (route) => {
    const url = route.request().url();
    requests.push(url);
    if (offline || !url.startsWith(host)) {
      bad.push("Unexpected remote access: " + url);
      await route.abort();
      return;
    }
    const file = resolve(folder, url.slice(host.length) || "index.html");
    assert(file.startsWith(folder + sep));
    await route.fulfill({ body: await readFile(file), contentType: mime[extname(file)] });
  });
  if (!offline)
    await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: new URL(host).origin });
  await page.goto(offline ? pathToFileURL(standalone).href : host);
  const $ = (s) => page.locator(s);
  const success = () => $("#notice[data-state=success]").waitFor();
  const error = () => $("#notice[data-state=error]").waitFor();
  const run = async (s) => {
    await $("#entry").fill(s);
    await $("#entry").press("Control+Enter");
  };
  async function fits() {
    const v = await page.evaluate(() => ({
      width: innerWidth,
      content: document.documentElement.scrollWidth,
      examples:
        document.querySelector("#examples").scrollWidth - document.querySelector("#examples").clientWidth,
      source: document.querySelector(".source").getBoundingClientRect().bottom,
      swap:
        document.querySelector("#swap").getBoundingClientRect().top +
        document.querySelector("#swap").offsetHeight / 2,
    }));
    assert(v.content <= v.width, JSON.stringify(v));
    assert(v.examples < 2, JSON.stringify(v));
    if (width <= 760) assert(Math.abs(v.source - v.swap) <= 2, "Swap control position");
  }
  await success();
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await $("#output").getAttribute("aria-label"), expected);
  assert.equal(await $(".node").count(), 15);
  assert.equal(await $(".edge").count(), 18);
  assert.equal(await $(".edge.other").count(), 4);
  assert.equal(await $("#output sup").count(), 3);
  await fits();
  if (mode) await page.screenshot({ path: resolve(mode, "preview-" + width + ".png"), fullPage: true });
  await $(".node").nth(5).click();
  assert.match(await $("#selection").innerText(), /\(3,1\)/);
  await $("#list").click();
  assert.equal(await $("tbody tr").count(), 19);
  await $("#plot").click();
  await $("#plain").click();
  assert.equal(await $("#output").textContent(), expected);
  if (!offline) {
    await $("#copy").click();
    assert.equal(await page.evaluate(() => navigator.clipboard.readText()), expected);
    await $("#paste").click();
    await page.waitForFunction((expected) => document.querySelector("#entry").value === expected, expected);
    await success();
    assert.equal(await $("#sourceTitle").textContent(), "BTBMS");
  } else {
    await $("#swap").click();
    await success();
  }
  assert.equal(await $("#output").textContent(), y);
  await $("#swap").click();
  await success();
  await $("#typeset").click();
  await $("#clear").click();
  assert.equal(await $("#entry").inputValue(), "");
  assert(await $("#copy").isDisabled());
  assert(await $("#diagram").isHidden());
  await $("#entry").fill("1，2，4，5，8");
  await error();
  assert.match(await $("#error").innerText(), /5/);
  assert(await $("#copy").isDisabled());
  await $("#entry").fill("1, 3");
  await $("#entry").fill("1, 4");
  await $("#entry").fill("1, 2, 4");
  await success();
  assert.equal(await $("#output").getAttribute("aria-label"), "(0)(1,1)");
  await $("#live").uncheck({ force: true });
  await $("#entry").fill("1,4,17,18,2,6,23,38,43");
  await page.waitForTimeout(400);
  assert(await $("#copy").isDisabled());
  await $("#run").click();
  await success();
  assert.equal(await $("#output").getAttribute("aria-label"), "(0)(1^(2,2)(2,2))");
  await $("#compact").check();
  assert.equal(await $("#output").getAttribute("aria-label"), "(0)(1^(2,2){2})");
  await $("#swap").click();
  await success();
  assert.equal(await $("#entry").inputValue(), "(0)(1^(2,2){2})");
  await run("(0)(1^(2,2)(3))");
  await error();
  await run("M[2][1][1]");
  await success();
  assert.equal((await $("#output").getAttribute("aria-label")).split(",").length, 33);
  await run("M[9]" + "[1]".repeat(9));
  await success();
  assert.equal((await $("#output").getAttribute("aria-label")).split(",").length, 4097);
  assert.equal(await $(".node").count(), 0);
  await run("∅");
  await success();
  assert.equal(await $("#output").textContent(), "∅");
  assert(await $("#diagram").isHidden());
  await $("#live").check({ force: true });
  for (let j = 0; j < 6; ++j) {
    await $("#examples button").nth(j).click();
    await success();
    await fits();
  }
  const million = await $("#entry").inputValue();
  await $("#swap").click();
  await success();
  assert.equal(await $("#output").getAttribute("aria-label"), million);
  await $("#language").click();
  assert.equal(await $("html").getAttribute("lang"), "en");
  await $("#theme").click();
  assert.equal(await $("html").getAttribute("data-theme"), "dark");
  await fits();
  await $("#help").click();
  assert(await $("#guide").isVisible());
  await page.keyboard.press("Escape");
  assert(await $("#guide").isHidden());
  await $("#examples button").first().click();
  await success();
  // Stop a running job, then start a clean instance.
  await page.evaluate(() => {
    document.querySelector("#run").click();
    document.querySelector("#run").click();
  });
  assert(await $("#copy").isDisabled());
  await $("#run").click();
  await success();
  if (offline) assert.equal(requests.length, 0);
  else assert(requests.some((x) => x.endsWith(".wasm")));
  assert.deepEqual(bad, []);
  await context.close();
  console.log((offline ? "offline" : "nested URL") + " " + width + " × " + height + " OK");
}

try {
  await test(false, 1440, 1024);
  await test(true, 390, 844);
  await test(false, 320, 740);
  await test(true, 930, 830);
} finally {
  await browser.close();
}
