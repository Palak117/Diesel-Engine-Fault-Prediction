const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function captureAll() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
  }

  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });

  console.log('1. Navigating to http://127.0.0.1:5173 (Diagnostic Workbench)...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);

  // Switch to Actual Physical Measurements mode
  const physicalBtn = await page.waitForSelector('text=Actual Physical Measurements');
  await physicalBtn.click();
  await page.waitForTimeout(500);

  // Fill in Cruising physical set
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
    }
  }

  console.log('Submitting physical diagnosis...');
  const runBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();
  await page.waitForTimeout(2000);

  const file25 = path.join(screenshotDir, '25_diagnostic_workbench_hero_parity.png');
  await page.screenshot({ path: file25, fullPage: true });
  console.log(`Saved: ${file25}`);

  // 2. Future Forecasting
  console.log('2. Switching to Future Forecasting...');
  const fcTab = await page.waitForSelector('text=Future Forecasting');
  await fcTab.click();
  await page.waitForTimeout(1500);

  const genFcBtn = await page.$('button:has-text("Generate Supervised Forecast")');
  if (genFcBtn) {
    await genFcBtn.click();
    await page.waitForTimeout(1500);
  }
  const file26 = path.join(screenshotDir, '26_future_forecasting_strict_5_step.png');
  await page.screenshot({ path: file26, fullPage: true });
  console.log(`Saved: ${file26}`);

  // 3. Digital Twin & Stream
  console.log('3. Switching to Digital Twin & Stream...');
  const dtTab = await page.waitForSelector('text=Digital Twin & Stream');
  await dtTab.click();
  await page.waitForTimeout(1500);

  const importBtn = await page.$('button:has-text("Import Telemetry Batch")');
  if (importBtn) {
    await importBtn.click();
    await page.waitForTimeout(500);

    const sampleCsv = 'EngRPM,EngTq,TempEGR,TempCoEGR,PrsEGR,EGR_position_desired,MAF,MAP,HPCInPrs,HPCOutTemp,CACOutTemp,InTemp,InThrPos,ExTemp,LPTOutTemp,O2concEx,NOxconcEx\n2000,180,280,95,175,22,48,165,98,110,42,45,85,420,300,8.5,320\n2010,182,282,96,176,22,49,166,98,111,43,45,85,422,301,8.4,322';
    const textarea = await page.$('textarea.textarea');
    if (textarea) {
      await textarea.fill(sampleCsv);
      await page.waitForTimeout(800);
    }
  }

  const file27 = path.join(screenshotDir, '27_digital_twin_topology_and_file_import.png');
  await page.screenshot({ path: file27, fullPage: true });
  console.log(`Saved: ${file27}`);

  // 4. History & Maintenance
  console.log('4. Switching to History & Maintenance...');
  const hmTab = await page.waitForSelector('text=History & Maintenance');
  await hmTab.click();
  await page.waitForTimeout(1500);

  const verifyBtn = await page.$('button:has-text("Verify Post-Repair Health")');
  if (verifyBtn) {
    await verifyBtn.click();
    await page.waitForTimeout(800);
  }

  const file28 = path.join(screenshotDir, '28_history_and_maintenance_lifecycle.png');
  await page.screenshot({ path: file28, fullPage: true });
  console.log(`Saved: ${file28}`);

  // 5. Analytics & Audit
  console.log('5. Switching to Analytics & Audit...');
  const aaTab = await page.waitForSelector('text=Analytics & Audit');
  await aaTab.click();
  await page.waitForTimeout(1500);

  const allEngBtn = await page.$('button:has-text("All Engines")');
  if (allEngBtn) {
    await allEngBtn.click();
    await page.waitForTimeout(1000);
  }

  const file29 = path.join(screenshotDir, '29_analytics_fleet_classification_audit.png');
  await page.screenshot({ path: file29, fullPage: true });
  console.log(`Saved: ${file29}`);

  await browser.close();
  console.log('ALL FINAL MASTER SCREENSHOTS CAPTURED SUCCESSFULLY!');
}

captureAll().catch((err) => {
  console.error('Screenshot capture failed:', err);
  process.exit(1);
});

