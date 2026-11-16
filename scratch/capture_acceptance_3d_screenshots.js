const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

async function run() {
  const screenshotDir = path.resolve('C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a/screenshots');
  const projectScreenshotDir = path.resolve(__dirname, '../screenshots');
  if (!fs.existsSync(screenshotDir)) fs.mkdirSync(screenshotDir, { recursive: true });
  if (!fs.existsSync(projectScreenshotDir)) fs.mkdirSync(projectScreenshotDir, { recursive: true });

  const browser = await chromium.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: true,
    args: ['--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--no-sandbox']
  });

  const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
  console.log('Navigating to AutoGuard AI V2 (http://127.0.0.1:5173)...');
  await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);

  // Helper to save screenshot to both artifact and project screenshot dirs
  async function saveScreenshot(filename, options = { fullPage: true }) {
    const p1 = path.join(screenshotDir, filename);
    const p2 = path.join(projectScreenshotDir, filename);
    await page.screenshot({ path: p1, ...options });
    fs.copyFileSync(p1, p2);
    console.log(`Saved screenshot: ${filename}`);
  }

  // 1. Diagnostic Workbench (Physical Mode Parity & Conflicting Evidence)
  console.log('1. Testing Diagnostic Workbench...');
  const diagTab = await page.waitForSelector('button:has-text("Diagnostic Workbench")');
  await diagTab.click();
  await page.waitForTimeout(1000);

  // Toggle Physical Mode
  const physToggle = await page.waitForSelector('button:has-text("Actual Physical Measurements")');
  await physToggle.click();
  await page.waitForTimeout(500);

  // Fill Physical Readings
  const fillBtn = await page.waitForSelector('button:has-text("Fill Realistic Diesel Physical Bench Readings")');
  await fillBtn.click();
  await page.waitForTimeout(500);

  // Diagnose
  const diagBtn = await page.waitForSelector('button:has-text("Run Engine & Sensor Diagnosis")');
  await diagBtn.click();
  await page.waitForTimeout(2000);
  await saveScreenshot('36_diagnostic_workbench_physical_benchmark.png');

  // 2. Future Forecasting (+1/+3/+5/+10 horizons)
  console.log('2. Testing Future Forecasting...');
  const forecastTab = await page.waitForSelector('button:has-text("Future Forecasting")');
  await forecastTab.click();
  await page.waitForTimeout(1000);

  const forecastBtn = await page.waitForSelector('button:has-text("(+1/+3/+5/+10)")');
  await forecastBtn.click();
  await page.waitForTimeout(2000);
  await saveScreenshot('37_future_forecasting_safeguards_active.png');

  // 3. Digital Twin & Stream + Section 8: Interactive 3D Diesel Engine Digital Twin
  console.log('3. Testing Digital Twin & 3D Diesel Engine...');
  const dtTab = await page.waitForSelector('button:has-text("Digital Twin & Stream")');
  await dtTab.click();
  await page.waitForTimeout(1500);

  // Scroll down to Section 8: Interactive 3D Diesel Engine Digital Twin
  const section3D = await page.waitForSelector('text=Interactive 3D Diesel Engine Digital Twin');
  await section3D.scrollIntoViewIfNeeded();
  await page.waitForTimeout(1500);
  await saveScreenshot('38_digital_twin_3d_engine_spatial_view.png', { fullPage: false });

  // Select a component chip (High-Pressure EGR Valve Assembly)
  console.log('Selecting EGR Valve Assembly chip...');
  const egrChip = await page.waitForSelector('button:has-text("High-Pressure EGR Valve Assembly")');
  await egrChip.click();
  await page.waitForTimeout(800);

  // Toggle Exploded View
  const explodedBtn = await page.waitForSelector('button:has-text("Exploded View")');
  await explodedBtn.click();
  await page.waitForTimeout(1000);
  await saveScreenshot('39_digital_twin_3d_exploded_component_inspector.png', { fullPage: false });

  // 4. History & Maintenance Work Orders
  console.log('4. Testing History & Maintenance...');
  const histTab = await page.waitForSelector('button:has-text("History & Maintenance")');
  await histTab.click();
  await page.waitForTimeout(1500);
  await saveScreenshot('40_history_maintenance_lifecycle_final.png');

  // 5. Analytics & Fleet Audit (Classification Filters)
  console.log('5. Testing Fleet Analytics Filters...');
  const auditTab = await page.waitForSelector('button:has-text("Analytics & Audit")');
  await auditTab.click();
  await page.waitForTimeout(1500);

  // Click Operational Filter
  const opBtn = await page.waitForSelector('button:has-text("Operational")');
  await opBtn.click();
  await page.waitForTimeout(800);
  await saveScreenshot('41_fleet_analytics_operational_filter.png');

  // 6. Manage Engine Modal (Archive & Permanent Deletion Safeguard)
  console.log('6. Testing Manage Engine Modal...');
  const manageBtn = await page.waitForSelector('button:has-text("Manage")');
  await manageBtn.click();
  await page.waitForTimeout(1000);
  await saveScreenshot('42_manage_engine_archive_deletion_modal.png');

  console.log('All 7 master browser acceptance screenshots captured successfully!');
  await browser.close();
}

run().catch((err) => {
  console.error('Acceptance testing error:', err);
  process.exit(1);
});
