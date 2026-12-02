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

  page.on("console", (msg) => console.log("CONSOLE:", msg.type(), msg.text()));
  page.on("pageerror", (err) => console.log("PAGEERROR:", err));
  page.on("requestfailed", (req) =>
    console.log("REQUEST FAILED:", req.method(), req.url(), req.failure()?.errorText)
  );
  page.on("response", (res) => {
    if (res.status() >= 400) {
      console.log("HTTP ERROR:", res.status(), res.url());
    } else if (res.url().includes("/forecast") || res.url().includes("/monitoring")) {
      console.log("HTTP OK:", res.status(), res.url());
    }
  });

  console.log("Navigating to frontend...");
  await page.goto(LIVE_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(2000);

  console.log(`Selecting engine ${ENGINE_ID}...`);
  await page.locator("#engine-sel").selectOption(ENGINE_ID);
  await page.waitForTimeout(3000);

  console.log("Clicking Future Forecasting tab...");
  await page.locator("button:has-text('Future Forecasting')").first().click();
  await page.waitForTimeout(4000);

  // Check what the UI text says
  const kpiGrid = page.locator(".kpi-grid");
  if (await kpiGrid.count() > 0) {
    console.log("KPI GRID TEXT:\n", await kpiGrid.first().innerText());
  }

  const alertWarn = page.locator(".alert-warn, .alert-error");
  if (await alertWarn.count() > 0) {
    console.log("ALERTS FOUND:\n", await alertWarn.first().innerText());
  }

  // Check the forecast button
  const fcBtn = page.locator("button:has-text('Forecast DUAL-MODE-FINAL-TEST-01')");
  console.log("Forecast button count:", await fcBtn.count());
  if (await fcBtn.count() > 0) {
    const disabled = await fcBtn.first().isDisabled();
    console.log("Forecast button disabled:", disabled);
    if (!disabled) {
      console.log("Clicking Forecast button...");
      await fcBtn.first().click();
      await page.waitForTimeout(5000);
      console.log("After click - any alert or result?");
      const resCard = page.locator(".card:has-text('Horizon Risk & Drift Projection')");
      console.log("Result card count:", await resCard.count());
    }
  }

  // Switch to Actual Physical Measurement mode
  console.log("\nSwitching to Actual Physical Measurement mode...");
  const physModeBtn = page.locator("button:has-text('Actual Physical Measurement Forecasting')");
  if (await physModeBtn.count() > 0) {
    await physModeBtn.first().click();
    await page.waitForTimeout(4000);
    console.log("PHYSICAL MODE KPI GRID TEXT:\n", await kpiGrid.first().innerText());
    if (await fcBtn.count() > 0) {
      const disabledPhys = await fcBtn.first().isDisabled();
      console.log("Physical mode forecast button disabled:", disabledPhys);
      if (!disabledPhys) {
        console.log("Clicking Physical Forecast button...");
        await fcBtn.first().click();
        await page.waitForTimeout(5000);
      }
    }
  }

  await browser.close();
}

main().catch(console.error);
