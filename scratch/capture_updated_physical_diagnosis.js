const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function run() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');

  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1300 } });
  console.log('Navigating to http://127.0.0.1:5173...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });

  console.log('Switching to Actual Physical Measurements mode...');
  const physicalBtn = await page.waitForSelector('text=Actual Physical Measurements');
  await physicalBtn.click();
  await page.waitForTimeout(500);

  // Exact Physical Measurements from Row 530100 (MAFLowDrift fault)
  const inputs = {
    EngRPM: '2620.2',
    EngTq: '501.8',
    InThrPos: '57.63',
    EGR_position_desired: '11.01',
    MAF: '102.6',
    MAP: '280.6',
    PrsEGR: '283.3',
    TempEGR: '397.2',
    TempCoEGR: '87.6',
    HPCInPrs: '104.52',
    HPCOutTemp: '178.6',
    CACOutTemp: '54.3',
    InTemp: '37.7',
    ExTemp: '658.7',
    LPTOutTemp: '380.5',
    O2concEx: '5.39',
    NOxconcEx: '1030.4'
  };

  for (const [key, val] of Object.entries(inputs)) {
    const selector = `#sig-${key}`;
    const inputEl = await page.waitForSelector(selector, { timeout: 2000 });
    if (inputEl) {
      await inputEl.fill(val);
    }
  }

  console.log('Submitting diagnosis...');
  const runBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();

  console.log('Waiting for diagnosis result...');
  await page.waitForSelector('text=Overall Engine Prediction', { timeout: 15000 });
  await page.waitForTimeout(1000);

  console.log('Expanding MAF sensor details...');
  const mafBtn = await page.waitForSelector('button[aria-label="Inspect sensor MAF"]');
  if (mafBtn) {
    await mafBtn.click();
    await page.waitForTimeout(500);
  }

  const screenshotPath = path.join(screenshotDir, '23_physical_mode_full_diagnostic_parity.png');
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log(`Updated physical diagnosis screenshot saved to: ${screenshotPath}`);

  await browser.close();
}

run().catch((err) => {
  console.error('Error running script:', err);
  process.exit(1);
});

