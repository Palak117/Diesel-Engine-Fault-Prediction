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

  page.on("console", (msg) => console.log("BROWSER CONSOLE:", msg.type(), msg.text()));
  page.on("pageerror", (err) => console.log("PAGE ERROR:", err));
  page.on("requestfailed", (req) =>
    console.log("REQUEST FAILED:", req.method(), req.url(), req.failure()?.errorText)
  );
  page.on("response", (res) => {
    if (res.status() >= 400) {
      console.log("HTTP ERROR RESPONSE:", res.status(), res.url());
    } else {
      console.log("HTTP OK:", res.status(), res.url());
    }
  });

  console.log("Navigating to frontend...");
  await page.goto(LIVE_URL, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(2000);

  // Select DUAL-MODE-FINAL-TEST-01
  const selectElem = page.locator("select");
  if ((await selectElem.count()) > 0) {
    await selectElem.first().selectOption(ENGINE_ID);
    console.log(`Selected ${ENGINE_ID}`);
    await page.waitForTimeout(2000);
  }

  // Click Future Forecasting
  const fcBtn = page.locator("button:has-text('Future Forecasting')");
  if ((await fcBtn.count()) > 0) {
    console.log("Clicking Future Forecasting tab...");
    await fcBtn.first().click();
    await page.waitForTimeout(4000);
  }

  // Look for any error message on page
  const text = await page.locator("body").innerText();
  console.log("\n--- PAGE TEXT SNIPPET (forecasting section) ---");
  const lines = text
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l.length > 0 && (l.includes("History") || l.includes("Forecast") || l.includes("Error") || l.includes("fetch") || l.includes("Failed") || l.includes("reading") || l.includes("Reading") || l.includes("Step") || l.includes("Mode")));
  console.log(lines.slice(0, 30).join("\n"));

  await browser.close();
}

main().catch((err) => {
  console.error("Diagnostic error:", err);
  process.exit(1);
});
