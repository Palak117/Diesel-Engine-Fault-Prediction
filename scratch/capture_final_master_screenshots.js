const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function run() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
  }

  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  console.log('Navigating to AutoGuard AI V2 (http://127.0.0.1:5173)...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);

  // -------------------------------------------------------------
  // Screenshot 5: History & Maintenance Work Orders
  // -------------------------------------------------------------
  console.log('5. History & Maintenance...');
  const histTab = await page.waitForSelector('button:has-text("History & Maintenance")');
  await histTab.click();
  await page.waitForSelector('text=Maintenance Work Orders', { timeout: 10000 });
  await page.waitForTimeout(1000);

  const p34 = path.join(screenshotDir, '34_history_and_maintenance_work_orders.png');
  await page.screenshot({ path: p34, fullPage: true });
  console.log(`Saved: ${p34}`);

  // -------------------------------------------------------------
  // Screenshot 6: Analytics & Audit (Fleet Classification Filters)
  // -------------------------------------------------------------
  console.log('6. Analytics & Audit...');
  const auditTab = await page.waitForSelector('button:has-text("Analytics & Audit")');
  await auditTab.click();
  await page.waitForSelector('text=Operational (', { timeout: 10000 });
  await page.waitForTimeout(1000);

  const p35 = path.join(screenshotDir, '35_analytics_fleet_classification_filters.png');
  await page.screenshot({ path: p35, fullPage: true });
  console.log(`Saved: ${p35}`);

  console.log('Screenshots 34 & 35 successfully captured!');
  await browser.close();
}

run().catch((err) => {
  console.error('Master screenshot capture error:', err);
  process.exit(1);
});
