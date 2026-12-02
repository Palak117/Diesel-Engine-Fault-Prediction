import { chromium } from "playwright-core";

const CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const LIVE_URL = "https://autoguard-ai-frontend-h74t.onrender.com/";

async function main() {
  const browser = await chromium.launch({ executablePath: CHROME_PATH, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });

  await page.goto(LIVE_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(2000);

  const selects = await page.locator("select").all();
  console.log(`Found ${selects.length} select elements on the page:`);
  for (let i = 0; i < selects.length; i++) {
    const id = await selects[i].getAttribute("id");
    const cls = await selects[i].getAttribute("class");
    const val = await selects[i].inputValue();
    console.log(`[${i}] id='${id}' class='${cls}' value='${val}'`);
  }

  // Check the value of #engine-sel
  const engineSel = page.locator("#engine-sel");
  console.log("#engine-sel exists:", (await engineSel.count()) > 0);
  if ((await engineSel.count()) > 0) {
    console.log("#engine-sel current value:", await engineSel.inputValue());
  }

  await browser.close();
}

main().catch(console.error);
