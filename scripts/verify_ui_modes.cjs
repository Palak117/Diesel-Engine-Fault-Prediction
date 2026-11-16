const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function main() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
  }

  const chromePath = fs.existsSync('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
    ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
    : 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';

  console.log('Launching browser via executable:', chromePath);
  const browser = await chromium.launch({
    executablePath: chromePath,
    headless: true,
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  console.log('Navigating to http://127.0.0.1:5173 ...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });

  // 1. Verify Mode selector is present
  console.log('1. Checking Mode selector buttons...');
  const zscoreBtn = page.locator('button:has-text("Standardized Z-Score Inputs")');
  const physBtn = page.locator('button:has-text("Actual Physical Measurements")');
  await zscoreBtn.waitFor({ state: 'visible', timeout: 8000 });
  await physBtn.waitFor({ state: 'visible', timeout: 8000 });
  console.log('   Mode buttons verified.');

  // 2. Switch to Physical Measurement Mode
  console.log('2. Clicking "Actual Physical Measurements"...');
  await physBtn.click();
  await page.waitForTimeout(500);

  // Verify physical mode notice and units
  const notice = page.locator('text=Physical Measurement Mode Notice');
  await notice.waitFor({ state: 'visible', timeout: 5000 });
  console.log('   Physical Measurement Notice verified.');

  const rpmLabel = page.locator('label:has-text("EngRPM [RPM]")');
  await rpmLabel.waitFor({ state: 'visible', timeout: 5000 });
  console.log('   Engineering units [RPM] displayed on sensor input box.');

  const egrBadge = page.locator('.sensor-input-box:has-text("EGR_position_desired") .badge-normal:has-text("Verified 1:1")');
  await egrBadge.waitFor({ state: 'visible', timeout: 5000 });
  console.log('   EGR_position_desired displays "Verified 1:1" badge.');

  const uncalBadge = page.locator('.sensor-input-box:has-text("EngRPM") .badge-warn:has-text("Uncalibrated")');
  await uncalBadge.waitFor({ state: 'visible', timeout: 5000 });
  console.log('   EngRPM displays "Uncalibrated" badge.');

  // 3. Fill Realistic Diesel Physical Bench Readings
  console.log('3. Clicking "Fill Realistic Diesel Physical Bench Readings"...');
  const fillSampleBtn = page.locator('button:has-text("Fill Realistic Diesel Physical Bench Readings")');
  await fillSampleBtn.click();
  await page.waitForTimeout(500);

  // 4. Click Run Engine & Sensor Diagnosis
  console.log('4. Clicking "Run Engine & Sensor Diagnosis" in Physical Mode...');
  const runBtn = page.locator('button[type="submit"]:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();
  await page.waitForTimeout(1500);

  // 5. Verify Physical Measurement Audit & Conversion Report
  const auditReport = page.locator('h3:has-text("Physical Measurement Audit & Conversion Report")');
  await auditReport.waitFor({ state: 'visible', timeout: 8000 });
  console.log('   Physical Measurement Audit & Conversion Report verified on screen.');

  const zeroGuessing = page.locator('text=AutoGuard AI Zero-Guessing Engineering Guarantee');
  await zeroGuessing.waitFor({ state: 'visible', timeout: 5000 });
  console.log('   Zero-Guessing Engineering Guarantee verified.');

  const physShotPath = path.join(screenshotDir, '06_physical_mode_uncalibrated_audit.png');
  await page.screenshot({ path: physShotPath, fullPage: true });
  console.log('   Saved screenshot to:', physShotPath);

  // 6. Switch back to Standardized Z-Score mode
  console.log('6. Switching back to Standardized Z-Score Mode...');
  const switchBackBtn = page.locator('button:has-text("Switch to Standardized Z-Score Mode")');
  if (await switchBackBtn.isVisible()) {
    await switchBackBtn.click();
  } else {
    await zscoreBtn.click();
  }
  await page.waitForTimeout(500);

  // 7. Verify Z-Score Mode is restored and isolated
  console.log('7. Verifying Z-Score Mode...');
  const devBenchBtn = page.locator('button:has-text("Developer Test Bench")');
  await devBenchBtn.click();
  await page.waitForTimeout(300);

  const loadPresetBtn = page.locator('button:has-text("Load Preset (15 steps)")');
  await loadPresetBtn.click();
  await page.waitForTimeout(500);

  console.log('8. Running diagnosis in Standardized Z-Score mode...');
  await runBtn.click();
  await page.waitForTimeout(1500);

  const overallPred = page.locator('h3:has-text("Overall Engine Prediction")');
  await overallPred.waitFor({ state: 'visible', timeout: 8000 });
  console.log('   Supervised ML diagnosis verified in Z-Score mode.');

  const zscoreShotPath = path.join(screenshotDir, '07_standardized_zscore_mode.png');
  await page.screenshot({ path: zscoreShotPath, fullPage: true });
  console.log('   Saved screenshot to:', zscoreShotPath);

  await browser.close();
  console.log('ALL BROWSER E2E MODE CHECKS PASSED SUCCESSFULLY!');
}

main().catch((err) => {
  console.error('Browser check failed:', err);
  process.exit(1);
});
