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
  await page.goto(LIVE_URL, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(2000);

  console.log("Testing individual fetch calls from browser context...");
  const results = await page.evaluate(async (engineId) => {
    const BASE = "https://autoguard-ai-backend-h74t.onrender.com/api/v1";
    const tests = [
      { name: "1. requirements", url: `${BASE}/forecast/requirements` },
      { name: "2. stream zscore", url: `${BASE}/monitoring/${encodeURIComponent(engineId)}/stream?limit=25&input_mode=standardized_zscore` },
      { name: "3. stream physical", url: `${BASE}/monitoring/${encodeURIComponent(engineId)}/stream?limit=25&input_mode=physical_measurement` },
      { name: "4. forecast history", url: `${BASE}/forecast/history?engine_id=${encodeURIComponent(engineId)}&limit=15` },
      { name: "5. verifications", url: `${BASE}/forecast/${encodeURIComponent(engineId)}/verifications` },
      { name: "6. stream plain limit 30", url: `${BASE}/monitoring/${encodeURIComponent(engineId)}/stream?limit=30` },
      { name: "7. stream plain limit 30 ENG-001", url: `${BASE}/monitoring/ENG-001/stream?limit=30` },
    ];

    const out = [];
    for (const t of tests) {
      try {
        const res = await fetch(t.url);
        const text = await res.text();
        out.push({ name: t.name, status: res.status, ok: res.ok, bodyPreview: text.slice(0, 100) });
      } catch (err) {
        out.push({ name: t.name, error: err.message, type: err.name });
      }
    }
    return out;
  }, ENGINE_ID);

  console.log("\n--- BROWSER FETCH RESULTS ---");
  for (const r of results) {
    console.log(JSON.stringify(r));
  }

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
