const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

const ARTIFACT_DIR = 'C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a';
const SCREENSHOT_WORKBENCH = path.join(ARTIFACT_DIR, 'live_dual_mode_workbench.png');
const SCREENSHOT_FORECAST = path.join(ARTIFACT_DIR, 'live_dual_mode_forecasting.png');
const SCREENSHOT_HISTORY = path.join(ARTIFACT_DIR, 'live_dual_mode_history.png');
const LIVE_URL = 'https://autoguard-ai-frontend-h74t.onrender.com/';
const TARGET_ENGINE = 'DUAL-MODE-FINAL-TEST-01';

(async () => {
  console.log(`Launching Chrome and navigating to ${LIVE_URL}...`);
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error] ${msg.text()}`);
  });

  await page.goto(LIVE_URL, { waitUntil: 'networkidle', timeout: 45000 });
  console.log('Page loaded. Title:', await page.title());

  // 1. Select DUAL-MODE-FINAL-TEST-01 in Top Dropdown
  const engineSelect = page.locator('#engine-sel, select').first();
  await page.waitForTimeout(2000);
  const options = await engineSelect.locator('option').allTextContents();
  console.log('Available engines:', options.slice(0, 8));
  const optToSelect = options.find(o => o.includes(TARGET_ENGINE));
  if (optToSelect) {
    console.log(`Selecting: ${optToSelect}`);
    await engineSelect.selectOption({ label: optToSelect });
  } else {
    console.log(`Option ${TARGET_ENGINE} not found in dropdown labels, trying by value...`);
    await engineSelect.selectOption({ value: TARGET_ENGINE });
  }
  await page.waitForTimeout(3000);

  // 2. Capture Diagnostic Workbench
  console.log('Capturing Diagnostic Workbench screenshot...');
  await page.screenshot({ path: SCREENSHOT_WORKBENCH, fullPage: true });
  console.log(`Saved: ${SCREENSHOT_WORKBENCH}`);

  // 3. Navigate to Future Forecasting
  console.log('Navigating to Future Forecasting tab...');
  const forecastNav = page.locator('button, a').filter({ hasText: 'Future Forecasting' }).first();
  await forecastNav.click();
  await page.waitForTimeout(3500);

  // Check Dual Mode buttons
  const zBtn = page.locator('button:has-text("Standardized Z-Score Forecasting")');
  const pBtn = page.locator('button:has-text("Actual Physical Measurement Forecasting")');
  console.log('Z-Score toggle button present:', await zBtn.count() > 0);
  console.log('Physical Measurement toggle button present:', await pBtn.count() > 0);

  // Click Physical Measurement mode
  await pBtn.click();
  await page.waitForTimeout(3000);

  // Check if Ready status or Forecast button is present
  const runBtn = page.locator('button').filter({ hasText: /Forecast DUAL-MODE-FINAL-TEST-01/ }).first();
  console.log('Forecast button found:', await runBtn.count() > 0, 'enabled:', await runBtn.isEnabled());

  // Capture Future Forecasting
  console.log('Capturing Future Forecasting screenshot...');
  await page.screenshot({ path: SCREENSHOT_FORECAST, fullPage: true });
  console.log(`Saved: ${SCREENSHOT_FORECAST}`);

  // 4. Navigate to History & Maintenance
  console.log('Navigating to History & Maintenance tab...');
  const historyNav = page.locator('button, a').filter({ hasText: 'History & Maintenance' }).first();
  await historyNav.click();
  await page.waitForTimeout(3000);

  // If error banner is present, click Refresh to retry
  const histRefresh = page.locator('button:has-text("Refresh")').first();
  const alertErr = page.locator('.alert-danger').first();
  if (await alertErr.count() > 0 && await alertErr.isVisible()) {
    console.log('Clicking Refresh in History & Maintenance...');
    await histRefresh.click();
    await page.waitForTimeout(4000);
  }

  console.log('Capturing History & Maintenance screenshot...');
  await page.screenshot({ path: SCREENSHOT_HISTORY, fullPage: true });
  console.log(`Saved: ${SCREENSHOT_HISTORY}`);

  await browser.close();
  console.log('Live browser verification finished successfully!');
})().catch(err => {
  console.error('Browser verification failed:', err);
  process.exit(1);
});
