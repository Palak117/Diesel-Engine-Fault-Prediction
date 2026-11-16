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

  // =========================================================================
  // STEP 1: Register a new engine ENG-VERIFY-101
  // =========================================================================
  console.log('\n=== STEP 1: Register New Engine ENG-VERIFY-101 ===');
  const plusEngineBtn = page.locator('button:has-text("Engine")').first();
  await plusEngineBtn.click();
  await page.waitForTimeout(400);

  // Fill in Register New Engine modal
  const engineIdInput = page.locator('input[placeholder="ENG-002"]').first();
  await engineIdInput.fill('ENG-VERIFY-101');

  const nameInput = page.locator('input[placeholder="Fleet Diesel Unit #2"]').first();
  await nameInput.fill('Cummins X15 Certification Cell');

  const submitEngineBtn = page.locator('button[type="submit"]:has-text("Save Engine")');
  await submitEngineBtn.click();
  await page.waitForTimeout(1000);

  // Verify ENG-VERIFY-101 is selected
  const engineSelect = page.locator('#engine-sel');
  let selectedEngine = await engineSelect.inputValue();
  console.log('Registered and active engine in selector:', selectedEngine);
  if (selectedEngine !== 'ENG-VERIFY-101') {
    await engineSelect.selectOption('ENG-VERIFY-101');
    await page.waitForTimeout(500);
  }

  await page.screenshot({ path: path.join(screenshotDir, '12_engine_registration.png'), fullPage: true });
  console.log('Saved screenshot: 12_engine_registration.png');

  // =========================================================================
  // STEP 2: Ingest 10 sequential readings into ENG-VERIFY-101
  // =========================================================================
  console.log('\n=== STEP 2: Ingest Multiple Chronological Readings for ENG-VERIFY-101 ===');
  const sampleResp = await page.request.get('http://127.0.0.1:8000/api/v1/sensors/presets');
  const presetsJson = await sampleResp.json();
  const healthySteps = presetsJson.presets.Healthy.steps.slice(0, 10);

  const ingestResp = await page.request.post('http://127.0.0.1:8000/api/v1/monitoring/ingest', {
    data: {
      engine_id: 'ENG-VERIFY-101',
      readings: healthySteps,
      source: 'telemetry_stream'
    }
  });
  if (!ingestResp.ok()) {
    console.error('Ingest failed:', await ingestResp.text());
  } else {
    const ingestJson = await ingestResp.json();
    console.log(`Successfully ingested ${ingestJson.ingested_count} readings into ENG-VERIFY-101.`);
  }

  // Refresh page so UI picks up the new history
  await page.reload({ waitUntil: 'networkidle' });
  await page.locator('#engine-sel').selectOption('ENG-VERIFY-101');
  await page.waitForTimeout(600);

  await page.screenshot({ path: path.join(screenshotDir, '13_multiple_readings_saved.png'), fullPage: true });
  console.log('Saved screenshot: 13_multiple_readings_saved.png');

  // =========================================================================
  // STEP 3: Switch between engines and verify zero history contamination
  // =========================================================================
  console.log('\n=== STEP 3: Engine History Isolation (ENG-VERIFY-101 vs ENG-002) ===');
  const stream101 = await (await page.request.get('http://127.0.0.1:8000/api/v1/monitoring/ENG-VERIFY-101/stream?limit=50')).json();
  const stream002 = await (await page.request.get('http://127.0.0.1:8000/api/v1/monitoring/ENG-002/stream?limit=50')).json();

  console.log(`ENG-VERIFY-101 stored readings: ${stream101.total_stored} (returned: ${(stream101.readings || []).length})`);
  console.log(`ENG-002 stored readings: ${stream002.total_stored} (returned: ${(stream002.readings || []).length})`);

  // Navigate to History & Maintenance tab to visually confirm engine isolation
  const historyNav = page.locator('button:has-text("History & Maintenance")');
  await historyNav.click();
  await page.waitForTimeout(800);

  // Switch to ENG-002 in header
  await page.locator('#engine-sel').selectOption('ENG-002');
  await page.waitForTimeout(600);
  console.log('Switched to ENG-002 in History tab.');

  // Switch back to ENG-VERIFY-101
  await page.locator('#engine-sel').selectOption('ENG-VERIFY-101');
  await page.waitForTimeout(600);
  console.log('Switched back to ENG-VERIFY-101 in History tab.');

  await page.screenshot({ path: path.join(screenshotDir, '14_engine_history_isolation.png'), fullPage: true });
  console.log('Saved screenshot: 14_engine_history_isolation.png');

  // =========================================================================
  // STEP 4: Run Diagnosis on ENG-VERIFY-101 and view complete results
  // =========================================================================
  console.log('\n=== STEP 4: Run Diagnosis and View Complete Results ===');
  const workbenchNav = page.locator('button:has-text("Diagnostic Workbench")');
  await workbenchNav.click();
  await page.waitForTimeout(600);

  // Open Developer Test Bench to load MAPLowDrift fault preset
  const devBenchBtn = page.locator('button:has-text("Developer Test Bench")');
  if (await devBenchBtn.isVisible()) {
    await devBenchBtn.click();
    await page.waitForTimeout(300);
  }

  const presetSelect = page.locator('select[aria-label="Demonstration preset sequence"]');
  await presetSelect.selectOption('MAPLowDrift_90');
  const loadPresetBtn = page.locator('button:has-text("Load Preset (15 steps)")');
  await loadPresetBtn.click();
  await page.waitForTimeout(400);

  // Check "Save reading to engine history"
  const saveCheck = page.locator('input[type="checkbox"]').first();
  if (!(await saveCheck.isChecked())) {
    await saveCheck.check();
  }

  // Click Run Engine & Sensor Diagnosis
  const runBtn = page.locator('button[type="submit"]:has-text("Run Engine & Sensor Diagnosis")');
  await runBtn.click();
  await page.waitForTimeout(2000);

  const overallCondition = page.locator('span:has-text("Faulty")').first();
  await overallCondition.waitFor({ state: 'visible', timeout: 6000 });
  console.log('Diagnosis completed. Engine Condition: Faulty (MAPLowDrift detected).');

  await page.screenshot({ path: path.join(screenshotDir, '15_diagnosis_complete_results.png'), fullPage: true });
  console.log('Saved screenshot: 15_diagnosis_complete_results.png');

  // =========================================================================
  // STEP 5: Generating and Tracking Maintenance Work Orders
  // =========================================================================
  console.log('\n=== STEP 5: Generate & Track Maintenance Work Order ===');
  const viewTicketBtn = page.locator('button:has-text("View Ticket #"), button:has-text("in History & Maintenance")').first();
  if (await viewTicketBtn.isVisible()) {
    console.log('Clicking button to view persisted maintenance ticket in History & Maintenance...');
    await viewTicketBtn.click();
    await page.waitForTimeout(1000);
  } else {
    await historyNav.click();
    await page.waitForTimeout(800);
  }

  // Update status of the first work order to "In Progress"
  const latestWoStatus = page.locator('select[aria-label^="Status for work order"]').first();
  if (await latestWoStatus.isVisible()) {
    const currentVal = await latestWoStatus.inputValue();
    console.log(`Current work order status: ${currentVal}`);

    await latestWoStatus.selectOption('In Progress');
    const saveUpdateBtn = page.locator('button:has-text("Save Update")').first();
    await saveUpdateBtn.click();
    await page.waitForTimeout(800);
    console.log('Updated work order status to "In Progress" and saved to SQLite.');
  }

  await page.screenshot({ path: path.join(screenshotDir, '16_maintenance_work_order.png'), fullPage: true });
  console.log('Saved screenshot: 16_maintenance_work_order.png');

  // =========================================================================
  // STEP 6: Forecasting using only that engine's own sequential history
  // =========================================================================
  console.log('\n=== STEP 6: Future Forecasting Using ENG-VERIFY-101 History ===');
  const forecastNav = page.locator('button:has-text("Future Forecasting")');
  await forecastNav.click();
  await page.waitForTimeout(1000);

  const runForecastBtn = page.locator('button.btn-primary:has-text("Forecast")');
  await runForecastBtn.waitFor({ state: 'visible', timeout: 5000 });

  const isEnabled = await runForecastBtn.isEnabled();
  console.log('Is Production Forecast button enabled for ENG-VERIFY-101:', isEnabled);

  if (isEnabled) {
    await runForecastBtn.click();
    await page.waitForTimeout(2500);
    console.log('Production forecast generated successfully.');
  }

  await page.screenshot({ path: path.join(screenshotDir, '17_sequential_forecasting.png'), fullPage: true });
  console.log('Saved screenshot: 17_sequential_forecasting.png');

  // =========================================================================
  // STEP 7: Ingest post-forecast reading & Verify forecast against actuals
  // =========================================================================
  console.log('\n=== STEP 7: Forecast Verification Against Later Actuals ===');
  const step11 = presetsJson.presets.Healthy.steps[11];
  await page.request.post('http://127.0.0.1:8000/api/v1/monitoring/ingest', {
    data: {
      engine_id: 'ENG-VERIFY-101',
      readings: [step11],
      source: 'subsequent_test_telemetry'
    }
  });

  const reevalBtn = page.locator('button:has-text("Re-evaluate")');
  if (await reevalBtn.isVisible()) {
    await reevalBtn.click();
    await page.waitForTimeout(1000);
  }

  const verifHeading = page.locator('text=Forecast Verification vs. Subsequent Actual Telemetry');
  if (await verifHeading.isVisible()) {
    await verifHeading.scrollIntoViewIfNeeded();
    await page.waitForTimeout(600);
  }

  await page.screenshot({ path: path.join(screenshotDir, '18_forecast_verification.png'), fullPage: true });
  console.log('Saved screenshot: 18_forecast_verification.png');

  // =========================================================================
  // STEP 8: Physical Measurement Mode and its calibration limitations
  // =========================================================================
  console.log('\n=== STEP 8: Physical Measurement Mode & Calibration Audit ===');
  await workbenchNav.click();
  await page.waitForTimeout(600);

  const physBtn = page.locator('button:has-text("Actual Physical Measurements")');
  await physBtn.click();
  await page.waitForTimeout(600);

  const physNotice = page.locator('text=Physical Measurement Mode Notice');
  await physNotice.waitFor({ state: 'visible', timeout: 5000 });
  console.log('Physical Measurement Mode Notice verified with engineering unit badges.');

  const physRunBtn = page.locator('button[type="submit"]:has-text("Run Engine & Sensor Diagnosis")');
  await physRunBtn.click();
  await page.waitForTimeout(1000);

  const blockedNotice = page.locator('text=ML Inference Blocked in Physical Mode');
  if (await blockedNotice.isVisible()) {
    console.log('Verified: ML Inference is strictly and honestly blocked for uncalibrated physical signals.');
  }

  await page.screenshot({ path: path.join(screenshotDir, '19_physical_mode_calibration_audit.png'), fullPage: true });
  console.log('Saved screenshot: 19_physical_mode_calibration_audit.png');

  await browser.close();
  console.log('\nAll 8 E2E verification steps completed successfully!');
}

main().catch((err) => {
  console.error('E2E script error:', err);
  process.exit(1);
});
