const path = require('path');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function run() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');

  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1300 } });
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });

  const physicalBtn = await page.waitForSelector('text=Actual Physical Measurements');
  await physicalBtn.click();
  await page.waitForTimeout(400);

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
    const inputEl = await page.waitForSelector(selector);
    if (inputEl) await inputEl.fill(val);
  }

  const runBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();

  await page.waitForSelector('text=Overall Engine Prediction', { timeout: 15000 });
  await page.waitForTimeout(1000);

  // Click Show Calibration Details
  const calibBtn = await page.waitForSelector('button:has-text("Show Calibration Details")');
  if (calibBtn) {
    await calibBtn.scrollIntoViewIfNeeded();
    await calibBtn.click();
    await page.waitForTimeout(600);
  }

  const screenshotPath = path.join(screenshotDir, '24_physical_mode_calibration_audit_expanded.png');
  await page.screenshot({ path: screenshotPath, fullPage: true });
  console.log(`Audit expanded screenshot saved to: ${screenshotPath}`);

  await browser.close();
}

run().catch((err) => {
  console.error('Error running script:', err);
  process.exit(1);
});

