import { chromium } from "playwright-core";
import path from "path";
import fs from "fs";

const ARTIFACT_DIR = "C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a";
const CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const LIVE_URL = "https://autoguard-ai-frontend-h74t.onrender.com/";
const ENGINE_ID = "DUAL-MODE-FINAL-TEST-01";

async function main() {
  console.log("Launching headless Chrome...");
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
  });

  const context = await browser.newContext({
    viewport: { width: 1440, height: 960 },
  });
  const page = await context.newPage();

  console.log(`Navigating to ${LIVE_URL}...`);
  await page.goto(LIVE_URL, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(3000);

  // Select engine DUAL-MODE-FINAL-TEST-01 if not already selected
  const selectElem = page.locator("select");
  if (await selectElem.count() > 0) {
    try {
      await selectElem.first().selectOption(ENGINE_ID);
      console.log(`Selected engine ${ENGINE_ID}`);
      await page.waitForTimeout(2000);
    } catch (e) {
      console.log("Could not select engine via selectOption:", e.message);
    }
  }

  // 1. Capture Diagnostic Workbench
  console.log("Capturing live_final_10_workbench.png...");
  const wbPath = path.join(ARTIFACT_DIR, "live_final_10_workbench.png");
  await page.screenshot({ path: wbPath, fullPage: true });
  console.log(`Saved ${wbPath}`);

  // 2. Switch to Future Forecasting tab
  console.log("Navigating to Future Forecasting tab...");
  const fcTab = page.locator("button:has-text('Future Forecasting')");
  if (await fcTab.count() > 0) {
    await fcTab.first().click();
    await page.waitForTimeout(2000);
    const fcPath = path.join(ARTIFACT_DIR, "live_final_10_forecasting.png");
    await page.screenshot({ path: fcPath, fullPage: true });
    console.log(`Saved ${fcPath}`);
  }

  // 3. Switch to History & Maintenance / Logs tab
  console.log("Navigating to History & Maintenance tab...");
  const histTab = page.locator("button:has-text('History & Logs'), button:has-text('Maintenance'), button:has-text('History')");
  if (await histTab.count() > 0) {
    await histTab.first().click();
    await page.waitForTimeout(2000);
    const histPath = path.join(ARTIFACT_DIR, "live_final_10_history.png");
    await page.screenshot({ path: histPath, fullPage: true });
    console.log(`Saved ${histPath}`);
  }

  await browser.close();
  console.log("All screenshots captured successfully!");
}

main().catch((err) => {
  console.error("Error capturing screenshots:", err);
  process.exit(1);
});
