const path = require('path');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function testPersistence() {
  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });

  console.log('1. Loading http://127.0.0.1:5173...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);

  // Fill in all 17 signals using JSON import
  console.log('2. Entering all 17 sensor values via JSON import on Workbench...');
  const jsonImportBtn = await page.waitForSelector('button:has-text("JSON Import")');
  await jsonImportBtn.click();
  await page.waitForTimeout(500);

  const sampleJson = JSON.stringify({
    EngRPM: 0.0012, EngTq: -0.0023, InThrPos: 0.0015, EGR_position_desired: 22.0,
    MAF: 0.0005, MAP: -0.0011, PrsEGR: 0.0008, TempEGR: -0.0019, TempCoEGR: 0.0022,
    HPCInPrs: 0.0001, HPCOutTemp: -0.0007, CACOutTemp: 0.0014, InTemp: 0.0003,
    ExTemp: -0.0016, LPTOutTemp: 0.0009, O2concEx: 0.0002, NOxconcEx: -0.0018
  });

  const textarea = await page.waitForSelector('textarea.textarea');
  await textarea.fill(sampleJson);
  const applyBtn = await page.waitForSelector('button:has-text("Apply JSON")');
  await applyBtn.click();
  await page.waitForTimeout(500);

  // Click Run diagnosis
  console.log('3. Running diagnosis...');
  const runBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();
  await page.waitForTimeout(2000);

  // Verify result card appeared
  const resultCard = await page.$('text=Overall Engine Prediction');
  console.log('Result card visible before tab switch:', !!resultCard);
  if (!resultCard) throw new Error('Result card did not appear after running diagnosis!');

  // Switch to Future Forecasting tab
  console.log('4. Switching to Future Forecasting tab...');
  const fcTab = await page.waitForSelector('button:has-text("Future Forecasting")');
  await fcTab.click();
  await page.waitForTimeout(1500);

  // Verify forecasting is visible
  const fcTitle = await page.$('text=Engine Sensor Forecasting');
  console.log('Forecasting view visible:', !!fcTitle);
  if (!fcTitle) throw new Error('Forecasting view not rendered!');

  // Switch back to Diagnostic Workbench tab
  console.log('5. Switching back to Diagnostic Workbench tab...');
  const wbTab = await page.waitForSelector('button:has-text("Diagnostic Workbench")');
  await wbTab.click();
  await page.waitForTimeout(1000);

  // Check sensor inputs value
  const rpmVal = await page.$eval('#sig-EngRPM', (el) => el.value);
  const tqVal = await page.$eval('#sig-EngTq', (el) => el.value);
  console.log(`Preserved Inputs -> EngRPM: "${rpmVal}", EngTq: "${tqVal}"`);

  if (rpmVal !== '0.0012' || tqVal !== '-0.0023') {
    throw new Error(`Inputs were wiped on tab switch! Expected "0.0012" and "-0.0023", got "${rpmVal}", "${tqVal}"`);
  }

  // Check result card still visible
  const resultCardAfter = await page.$('text=Overall Engine Prediction');
  console.log('Result card visible after tab switch:', !!resultCardAfter);
  if (!resultCardAfter) {
    throw new Error('Prediction result was wiped on tab switch!');
  }

  // Now test Clear button
  console.log('6. Testing Clear button...');
  const clearBtn = await page.waitForSelector('button:has-text("Clear")');
  await clearBtn.click();
  await page.waitForTimeout(500);

  const rpmCleared = await page.$eval('#sig-EngRPM', (el) => el.value);
  const resultCleared = await page.$('text=Overall Engine Prediction');
  console.log(`After Clear button -> EngRPM: "${rpmCleared}", Result Card visible: ${!!resultCleared}`);

  if (rpmCleared !== '' || resultCleared !== null) {
    throw new Error('Clear button failed to reset fields or results!');
  }

  console.log('SUCCESS! Diagnostic Workbench sensor values and prediction results persist across tab switches and ONLY clear when clicking Clear!');
  await browser.close();
}

testPersistence().catch((err) => {
  console.error('Test failed:', err);
  process.exit(1);
});
