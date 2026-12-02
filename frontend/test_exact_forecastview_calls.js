import { chromium } from "playwright-core";

const CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const LIVE_URL = "https://autoguard-ai-frontend-h74t.onrender.com/";
const ENGINE_ID = "DUAL-MODE-FINAL-TEST-01";

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });

  console.log("Navigating to frontend...");
  await page.goto(LIVE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(3000);

  console.log("Executing exact ForecastView Promise.all in browser console for DUAL-MODE-FINAL-TEST-01 (zscore)...");
  const testZscore = await page.evaluate(async (engineId) => {
    const BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1";
    const mode = "standardized_zscore";
    const results = {};

    try {
      const res = await fetch(`${BASE}/forecast/requirements`);
      results.req = { status: res.status, ok: res.ok };
    } catch (e) {
      results.req = { error: e.message };
    }

    try {
      const res = await fetch(`${BASE}/monitoring/${encodeURIComponent(engineId)}/stream?limit=25&input_mode=${encodeURIComponent(mode)}`);
      results.stream = { status: res.status, ok: res.ok, data: await res.json() };
    } catch (e) {
      results.stream = { error: e.message };
    }

    try {
      const res = await fetch(`${BASE}/forecast/history?engine_id=${encodeURIComponent(engineId)}&limit=15`);
      results.history = { status: res.status, ok: res.ok, count: (await res.json()).items?.length };
    } catch (e) {
      results.history = { error: e.message };
    }

    try {
      const res = await fetch(`${BASE}/forecast/${encodeURIComponent(engineId)}/verifications`);
      results.verif = { status: res.status, ok: res.ok, count: (await res.json()).verifications?.length };
    } catch (e) {
      results.verif = { error: e.message };
    }

    return results;
  }, ENGINE_ID);

  console.log("Z-Score evaluation results:", JSON.stringify(testZscore, null, 2));

  console.log("\nExecuting exact ForecastView Promise.all in browser console for DUAL-MODE-FINAL-TEST-01 (physical)...");
  const testPhys = await page.evaluate(async (engineId) => {
    const BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1";
    const mode = "physical_measurement";
    const results = {};

    try {
      const res = await fetch(`${BASE}/monitoring/${encodeURIComponent(engineId)}/stream?limit=25&input_mode=${encodeURIComponent(mode)}`);
      results.stream = { status: res.status, ok: res.ok, data: await res.json() };
    } catch (e) {
      results.stream = { error: e.message };
    }

    return results;
  }, ENGINE_ID);

  console.log("Physical evaluation results:", JSON.stringify(testPhys, null, 2));

  await browser.close();
}

main().catch(console.error);
