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

  console.log('Switching to Actual Physical Measurements mode...');
  const physicalBtn = await page.waitForSelector('text=Actual Physical Measurements');
  await physicalBtn.click();
  await page.waitForTimeout(500);

  // Fill in Set 1 (Cruising)
  const inputs = {
    EngRPM: '2000',
    EngTq: '180',
    InThrPos: '85',
    EGR_position_desired: '22',
    MAF: '48',
    MAP: '165',
    PrsEGR: '175',
    TempEGR: '280',
    TempCoEGR: '95',
    HPCInPrs: '98',
    HPCOutTemp: '110',
    CACOutTemp: '42',
    InTemp: '45',
    ExTemp: '420',
    LPTOutTemp: '300',
    O2concEx: '8.5',
    NOxconcEx: '320'
  };

  for (const [key, val] of Object.entries(inputs)) {
    const selector = `#sig-${key}`;
    const inputEl = await page.waitForSelector(selector, { timeout: 2000 });
    if (inputEl) {
      await inputEl.fill(val);
      console.log(`Filled ${key} = ${val}`);
    } else {
      console.warn(`Input not found: ${selector}`);
    }
  }

  console.log('Submitting diagnosis...');
  const runBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();

  console.log('Waiting for diagnosis result...');
  await page.waitForSelector('text=Overall Engine Prediction', { timeout: 15000 });
  await page.waitForTimeout(1500);

  const screenshotPath = path.join(screenshotDir, '20_physical_mode_full_prediction.png');
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log(`Screenshot saved to: ${screenshotPath}`);

  await browser.close();
}

run().catch((err) => {
  console.error('Error running script:', err);
  process.exit(1);
});
