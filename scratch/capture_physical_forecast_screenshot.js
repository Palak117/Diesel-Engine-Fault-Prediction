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
  console.log('Navigating to http://127.0.0.1:5173...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });

  // 1. Select ENG-PHYS-FC in the engine dropdown
  console.log('Selecting ENG-PHYS-FC...');
  const engineSelect = await page.waitForSelector('#engine-sel');
  await engineSelect.selectOption('ENG-PHYS-FC');
  await page.waitForTimeout(600);

  // 2. Click "Future Forecasting" tab in sidebar
  console.log('Navigating to Future Forecasting tab...');
  const forecastTab = await page.waitForSelector('button:has-text("Future Forecasting")');
  await forecastTab.click();
  await page.waitForTimeout(600);

  // 3. Switch to "Actual Physical Measurement Forecasting"
  console.log('Switching to Actual Physical Measurement Forecasting mode...');
  const physModeBtn = await page.waitForSelector('button:has-text("Actual Physical Measurement Forecasting")');
  await physModeBtn.click();
  await page.waitForTimeout(600);

  // 4. Click "Forecast ENG-PHYS-FC (+1/+3/+5/+10)"
  console.log('Clicking Forecast button...');
  const runBtn = await page.waitForSelector('button:has-text("Forecast ENG-PHYS-FC")');
  await runBtn.click();

  // 5. Wait for forecast results
  console.log('Waiting for forecast results...');
  await page.waitForSelector('text=Numerical Forecast Table', { timeout: 15000 });
  await page.waitForTimeout(1000);

  // Click Show Technical Z-Score Audit
  const auditBtn = await page.$('button:has-text("Show Technical Z-Score Audit")');
  if (auditBtn) {
    console.log('Expanding Technical Z-Score Audit...');
    await auditBtn.click();
    await page.waitForTimeout(800);
  }

  const screenshotPath = path.join(screenshotDir, '22_physical_forecasting_full_view.png');
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log(`Forecast screenshot saved to: ${screenshotPath}`);

  await browser.close();
}

run().catch((err) => {
  console.error('Error running script:', err);
  process.exit(1);
});
