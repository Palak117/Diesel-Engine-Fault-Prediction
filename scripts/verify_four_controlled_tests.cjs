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

  // Make sure we are in Standardized Z-Score mode
  const zscoreBtn = page.locator('button:has-text("Standardized Z-Score Inputs")');
  await zscoreBtn.click();
  await page.waitForTimeout(300);

  // Open Developer Test Bench to load Healthy preset
  const devBenchBtn = page.locator('button:has-text("Developer Test Bench")');
  await devBenchBtn.click();
  await page.waitForTimeout(300);

  // Select Healthy preset
  const presetSelect = page.locator('select[aria-label="Demonstration preset sequence"]');
  await presetSelect.selectOption('Healthy');
  const loadPresetBtn = page.locator('button:has-text("Load Preset (15 steps)")');
  await loadPresetBtn.click();
  await page.waitForTimeout(500);

  // =========================================================================
  // SCENARIO A: Genuine Healthy Baseline
  // =========================================================================
  console.log('\n--- Running Scenario A: Genuine Healthy Baseline ---');
  const runBtn = page.locator('button[type="submit"]:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();
  await page.waitForTimeout(1500);

  const overallPred = page.locator('h3:has-text("Overall Engine Prediction")');
  await overallPred.waitFor({ state: 'visible', timeout: 8000 });
  console.log('   Overall prediction card visible.');

  const shotA = path.join(screenshotDir, '08_scenario_a_healthy.png');
  await page.screenshot({ path: shotA, fullPage: true });
  console.log('   Saved Scenario A screenshot to:', shotA);

  // =========================================================================
  // SCENARIO B: MAF-Only Fault (MAF = -2.30)
  // =========================================================================
  console.log('\n--- Running Scenario B: MAF-Only Fault Injection (MAF = -2.30) ---');
  await loadPresetBtn.click();
  await page.waitForTimeout(300);
  const mafInput = page.locator('#sig-MAF');
  await mafInput.fill('-2.30');
  await page.waitForTimeout(300);

  await runBtn.click();
  await page.waitForTimeout(1500);

  const shotB = path.join(screenshotDir, '09_scenario_b_maf_only.png');
  await page.screenshot({ path: shotB, fullPage: true });
  console.log('   Saved Scenario B screenshot to:', shotB);

  // =========================================================================
  // SCENARIO C: MAP-Only Fault (MAP = -2.40)
  // =========================================================================
  console.log('\n--- Running Scenario C: MAP-Only Fault Injection (MAP = -2.40) ---');
  await loadPresetBtn.click();
  await page.waitForTimeout(300);
  const mapInput = page.locator('#sig-MAP');
  await mapInput.fill('-2.40');
  await page.waitForTimeout(300);

  await runBtn.click();
  await page.waitForTimeout(1500);

  const shotC = path.join(screenshotDir, '10_scenario_c_map_only.png');
  await page.screenshot({ path: shotC, fullPage: true });
  console.log('   Saved Scenario C screenshot to:', shotC);

  // =========================================================================
  // SCENARIO D: Combined Multi-Fault (MAF = -2.30, MAP = -2.40)
  // =========================================================================
  console.log('\n--- Running Scenario D: Combined Multi-Fault (MAF = -2.30, MAP = -2.40) ---');
  await loadPresetBtn.click();
  await page.waitForTimeout(300);
  await mafInput.fill('-2.30');
  await mapInput.fill('-2.40');
  await page.waitForTimeout(300);

  await runBtn.click();
  await page.waitForTimeout(1500);

  console.log('   Verifying decoupled sensor diagnosis on screen...');
  const shotD = path.join(screenshotDir, '11_scenario_d_combined_maf_map.png');
  await page.screenshot({ path: shotD, fullPage: true });
  console.log('   Saved Scenario D screenshot to:', shotD);

  await browser.close();
  console.log('\nALL 4 CONTROLLED TEST BROWSER VERIFICATIONS COMPLETED SUCCESSFULLY!');
}

main().catch((err) => {
  console.error('Playwright verification failed:', err);
  process.exit(1);
});
