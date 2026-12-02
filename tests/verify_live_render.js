const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

const ARTIFACT_DIR = 'C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a';
const SCREENSHOT_PATH = path.join(ARTIFACT_DIR, 'live_forecasting_verified.png');
const LIVE_URL = 'https://autoguard-ai-frontend-h74t.onrender.com/';

(async () => {
  console.log(`Connecting to live frontend at ${LIVE_URL}...`);
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error] ${msg.text()}`);
  });

  await page.goto(LIVE_URL, { waitUntil: 'networkidle', timeout: 45000 });
  console.log('Page loaded successfully. Title:', await page.title());

  // If retry button is visible, click it to wake up connection
  const retryBtn = page.locator('button:has-text("Retry Connection")');
  if (await retryBtn.isVisible()) {
    console.log('Retry Connection button found, clicking to retry bootstrap...');
    await retryBtn.click();
    await page.waitForTimeout(4000);
  }

  // 1. Navigate to Future Forecasting
  console.log('Navigating to Future Forecasting tab...');
  const forecastTab = page.locator('button, a').filter({ hasText: 'Future Forecasting' }).first();
  await forecastTab.click();
  await page.waitForTimeout(2000);

  // 2. Select Engine
  console.log('Selecting engine...');
  const engineSelect = page.locator('select').first();
  if (await engineSelect.count() > 0) {
    const options = await engineSelect.locator('option').allTextContents();
    console.log('Available engines in dropdown:', options.slice(0, 5));
    // Select ENG-PHYS-FC or DUAL-MODE-TEST-01
    const targetEng = options.find(o => o.includes('ENG-PHYS-FC') || o.includes('DUAL-MODE-TEST-01')) || options[0];
    console.log(`Selecting engine option: ${targetEng}`);
    await engineSelect.selectOption({ label: targetEng });
    await page.waitForTimeout(2500);
  }

  // 3. Confirm Dual Mode Buttons
  const zscoreBtn = page.locator('button').filter({ hasText: 'Standardized Z-Score Forecasting' }).first();
  const physBtn = page.locator('button').filter({ hasText: 'Actual Physical Measurement Forecasting' }).first();
  console.log('Z-score mode button present:', await zscoreBtn.count() > 0);
  console.log('Physical mode button present:', await physBtn.count() > 0);

  // 4. Click Actual Physical Measurement Forecasting
  if (await physBtn.count() > 0) {
    console.log('Activating Physical Measurement mode...');
    await physBtn.click();
    await page.waitForTimeout(3000);
  }

  // 5. Wait for readiness and Click Forecast Button
  console.log('Waiting for engine stream to be ready...');
  const runBtn = page.locator('button').filter({ hasText: /Forecast (ENG-|DUAL-)/ }).first();
  try {
    await page.waitForSelector('text=Ready: Forecast will use strictly', { timeout: 10000 });
    console.log('Stream is ready! Clicking forecast execution button...');
    await runBtn.click();
    await page.waitForTimeout(4000);
  } catch (e) {
    console.log('Could not find Ready text or run button not ready:', e.message);
  }

  // 6. Check for Warnings Banner
  const alertWarns = await page.locator('.alert-warn, .alert-warning').allTextContents();
  console.log('Alert warning boxes found:', alertWarns.length);
  alertWarns.forEach((w, idx) => console.log(`Warning [${idx + 1}]: ${w.trim().slice(0, 150)}...`));

  // Check if the old 16-line wall of "outside training range" exists
  const hasOld16WarningWall = alertWarns.some(w => w.includes('TempEGR outside training range [-2.064, 2.198]'));
  console.log('Old 16-line unit mismatch warning wall present:', hasOld16WarningWall);

  // 7. Check Numerical Forecast Table
  const tableHeaders = await page.locator('table th').allTextContents();
  console.log('Table headers:', tableHeaders);
  const rowsCount = await page.locator('table tbody tr').count();
  console.log('Forecast rows rendered:', rowsCount);

  // 8. Capture Full-Page Screenshot
  await page.screenshot({ path: SCREENSHOT_PATH, fullPage: true });
  console.log(`Screenshot saved to: ${SCREENSHOT_PATH}`);

  await browser.close();
  console.log('Verification finished successfully!');
})().catch(err => {
  console.error('Verification failed:', err);
  process.exit(1);
});
