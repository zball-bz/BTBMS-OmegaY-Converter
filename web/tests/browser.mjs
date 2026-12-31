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
  assert.equal(await $("#mount").getAttribute("aria-pressed"), "true");
  assert.equal(await $("#mountain .ridgeCell").count(), 69);
  assert.equal(await $("#mountain .branches .rightLeg").count(), 54);
  assert.equal(await $("#mountain .branches .leftLeg").count(), 54);
  assert.deepEqual(await $("#mountain .ridgeAxis").allTextContents(), [
    "0",
    "1",
    "2",
    "3",
    "4",
    "ω",
    "ω+1",
    "ω+2",
    "ω·2",
    "ω²",
  ]);
  assert.equal(await $("#mountain .ridgeBand[data-degree='2'] line").count(), 2);
  assert.equal(await $("#output sup").count(), 3);
  await fits();
  if (mode) await page.screenshot({ path: resolve(mode, "preview-" + width + ".png"), fullPage: true });
  const cell = $("[data-cell='11-5']");
  await cell.click();
  assert.equal(await $("#cellDetail .ridgeMath").textContent(), "13 − 5 = 8");
  assert.equal(await $("#mountain .ridgeCell.parent").getAttribute("data-cell"), "10-3");
  assert.equal(await $("#mountain .ridgeCell.below").getAttribute("data-cell"), "11-4");
  assert.equal(await $("#mountain .emphasis path").count(), 2);
  await cell.press("ArrowUp");
  // Force a pointerenter at another position after focus moved. It must
  // not replace the selected difference, even with horizontal scrolling.
  await $("[data-cell='13-5']").dispatchEvent("pointerenter", { pointerType: "mouse" });
  assert.equal(await $("#cellDetail .ridgeMath").textContent(), "8 − 3 = 5");
  assert.equal(await $(".ridgeCell.selected").getAttribute("data-cell"), "11-6");
  assert.equal(await $(".ridgeCell.selected").getAttribute("aria-pressed"), "true");
  await page.keyboard.press("Escape");
  assert.equal(await $(".ridgeCell.selected").count(), 0);
  await cell.click();
  await $("[data-cell='13-5']").dispatchEvent("pointerenter", { pointerType: "mouse" });
  assert.equal(await $("#cellDetail .ridgeMath").textContent(), "13 − 5 = 8");
  await $("#rowBase").click();
  assert.equal(await $("#mountain .ridgeAxis").first().textContent(), "1");
  assert.equal(await $("#mountain .ridgeAxis").nth(5).textContent(), "ω");
  await $("#rowBase").click();
  await $("#zoomIn").click();
  assert.equal(await $("#zoomReset").textContent(), "125%");
  await $("#zoomReset").click();
  await $("#enlarge").click();
  assert(await $("#largeDiagram").isVisible());
  await $("#closeDiagram").click();
  await $("#largeDiagram").waitFor({ state: "hidden" });
  await $("#diagram:visible").waitFor();
  const downloadPromise = page.waitForEvent("download");
  await $("#download").click();
  const saved = await downloadPromise;
  assert.equal(saved.suggestedFilename(), "omega-y-mountain.svg");
  const exported = await readFile(await saved.path(), "utf8");
  assert.match(exported, /ω²/);
  assert(!exported.includes("<script"));
  const parsed = await page.evaluate((source) => {
    const doc = new DOMParser().parseFromString(source, "image/svg+xml");
    return [doc.querySelectorAll("parsererror").length, doc.querySelectorAll(".ridgeCell").length];
  }, exported);
  assert.deepEqual(parsed, [0, 69]);
  await $("#plot").click();
  assert.equal(await $(".node").count(), 15);
  assert.equal(await $(".edge").count(), 18);
  assert.equal(await $(".edge.other").count(), 4);
  await $(".node").nth(5).click();
  assert.match(await $("#selection").innerText(), /\(3,1\)/);
  await $("#list").click();
  assert.equal(await $("tbody tr").count(), 19);
  await $("#mount").click();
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
  assert(await $("#mountainView").isVisible());
  assert.match(await $("#ridgeMessage").innerText(), /原词/);
  await run("1,4,8,18,48,32");
  await error();
  assert.equal(await $("#mountain .ridgeAxis").last().textContent(), "ω⁴");
  assert.equal(await $("#mountain .ridgeCell.bottom").count(), 6);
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
  assert(await $("#mountainView").isVisible());
  assert.match(await $("#ridgeMessage").innerText(), /4097/);
  assert.equal(await $("#mountain .bottom").count(), 256);
  await run("∅");
  await success();
  assert.equal(await $("#output").textContent(), "∅");
  assert(await $("#diagram").isHidden());
  await $("#live").check({ force: true });
  for (let j = 0; j < 8; ++j) {
    await $("#examples button").nth(j).click();
    await success();
    await fits();
    if (j === 5) {
      assert.equal(await $("#mountain .ridgeAxis").last().textContent(), "ω²+1");
      assert.equal(await $("#mountain .ridgeCell").count(), 27);
    }
    if (j === 6) {
      assert.equal(await $("#mountain .ridgeAxis").last().textContent(), "ω³");
      assert.equal(await $("#mountain .ridgeCell").count(), 43);
    }
  }
  assert(await $("#ridgeMessage").isVisible());
  assert.equal(await $("#mountain .bottom").count(), 15);
  assert(await $("#mountScroll").evaluate((v) => v.scrollTop + v.clientHeight >= v.scrollHeight - 2));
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
  await page.evaluate(() => {
    location.hash = "y=1,4,18,48,32";
  });
  await page.waitForFunction(() => document.querySelector("#entry").value === "1,4,18,48,32");
  await success();
  assert.equal(await $("#mountain .ridgeCell").count(), 27);
  assert.equal(await $("#mountain .ridgeAxis").last().textContent(), "ω²+1");
  await page.evaluate(() => {
    location.hash = "bt=M[0]";
  });
  await page.waitForFunction(() => document.querySelector("#entry").value === "M[0]");
  await success();
  assert.equal(await $("#mountain .ridgeCell.bottom").count(), 9);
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
