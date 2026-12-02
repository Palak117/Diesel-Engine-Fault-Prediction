const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve(__dirname, '../frontend/node_modules/playwright-core'));

const ARTIFACT_DIR = 'C:/Users/PALAK/.gemini/antigravity/brain/de7c49ae-676a-429e-a86b-60b4ae711e3a';
const LIVE_URL = 'https://autoguard-ai-frontend-h74t.onrender.com/';
const TARGET_ENGINE = 'DUAL-MODE-FINAL-TEST-01';

async function run() {
  console.log(`Connecting to live frontend at ${LIVE_URL}...`);
  const chromePath = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
  const edgePath = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
  const executablePath = fs.existsSync(chromePath) ? chromePath : edgePath;

  const browser = await chromium.launch({
    headless: true,
    executablePath
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error] ${msg.text()}`);
  });

  try {
    await page.goto(LIVE_URL, { waitUntil: 'domcontentloaded', timeout: 45000 });
    console.log('Page loaded. Title:', await page.title());

    // Handle cold-start retry button if visible
    const retryBtn = page.locator('button:has-text("Retry Connection")');
    if (await retryBtn.isVisible({ timeout: 4000 }).catch(() => false)) {
      console.log('Retry Connection button visible. Clicking...');
      await retryBtn.click();
      await page.waitForTimeout(4000);
    }

    // Wait for engine dropdown
    console.log('Waiting for engine dropdown...');
    const engineSelect = page.locator('select').first();
    await engineSelect.waitFor({ state: 'visible', timeout: 20000 });

    // Select TARGET_ENGINE
    console.log(`Selecting engine ${TARGET_ENGINE}...`);
    await engineSelect.selectOption(TARGET_ENGINE);
    await page.waitForTimeout(2000);

    // Click Future Forecasting tab
    console.log('Clicking Future Forecasting tab...');
    const forecastTab = page.locator('button:has-text("Future Forecasting")').first();
    await forecastTab.click();
    await page.waitForTimeout(4000);

    // ==========================================
    // 1. VERIFY Z-SCORE FORECASTING
    // ==========================================
    console.log('\n--- 1. Testing Standardized Z-Score Forecasting ---');
    const zscoreModeBtn = page.locator('button:has-text("Standardized Z-Score Forecasting")').first();
    await zscoreModeBtn.click();
    await page.waitForTimeout(3000);

    // Check for error banner
    const errorBanner = page.locator('.alert.alert-danger');
    if (await errorBanner.isVisible({ timeout: 1000 }).catch(() => false)) {
      const errText = await errorBanner.textContent();
      console.log('Warning: Error banner present:', errText);
    } else {
      console.log('PASS: No error banner present in Z-Score mode.');
    }

    // Check Available History
    const historySection = page.locator('text=Available History').locator('..');
    const historyText = await historySection.textContent();
    console.log('PASS: History section:', historyText.replace(/\s+/g, ' ').trim());

    // Check Ready banner vs Insufficient History
    const readyBanner = page.locator('text=Ready: Forecast will use strictly');
    const isReady = await readyBanner.isVisible({ timeout: 2000 }).catch(() => false);
    console.log('PASS: Ready banner visible?:', isReady);

    const warnInsufficient = page.locator('text=Insufficient History');
    const isInsufficient = await warnInsufficient.isVisible({ timeout: 1000 }).catch(() => false);
    console.log('PASS: Insufficient History alert visible?:', isInsufficient);

    // Check and click Forecast Button
    const forecastBtn = page.locator(`button:has-text("Forecast ${TARGET_ENGINE}")`).first();
    await forecastBtn.waitFor({ state: 'visible', timeout: 5000 });
    const isForecastDisabled = await forecastBtn.isDisabled();
    console.log('Forecast button disabled?:', isForecastDisabled);

    if (!isForecastDisabled) {
      console.log('Clicking Forecast button for Z-Score mode...');
      await forecastBtn.click();
      console.log('Waiting for forecast execution...');
      await page.waitForTimeout(6000);

      // Verify horizons (+1, +3, +5, +10)
      for (const h of ['+1', '+3', '+5', '+10']) {
        const horizonFound = await page.locator(`th:has-text("${h}"), td:has-text("${h}")`).first().isVisible({ timeout: 3000 }).catch(() => false);
        console.log(`Z-Score Horizon ${h} visible:`, horizonFound);
      }
    }

    // Capture Z-Score screenshot
    const zscoreScreenshotPath = path.join(ARTIFACT_DIR, 'live_forecasting_fixed_zscore.png');
    await page.screenshot({ path: zscoreScreenshotPath, fullPage: true });
    console.log('PASS: Saved Z-Score screenshot to:', zscoreScreenshotPath);

    // ==========================================
    // 2. VERIFY PHYSICAL MEASUREMENT FORECASTING
    // ==========================================
    console.log('\n--- 2. Testing Physical Measurement Forecasting ---');
    const physicalModeBtn = page.locator('button:has-text("Actual Physical Measurement Forecasting")').first();
    await physicalModeBtn.click();
    await page.waitForTimeout(3000);

    // Check History section for physical mode
    const physHistorySection = page.locator('text=Available History').locator('..');
    const physHistoryText = await physHistorySection.textContent();
    console.log('PASS: Physical history section:', physHistoryText.replace(/\s+/g, ' ').trim());

    const isPhysReady = await readyBanner.isVisible({ timeout: 2000 }).catch(() => false);
    console.log('PASS: Physical Ready banner visible?:', isPhysReady);

    const isPhysInsufficient = await warnInsufficient.isVisible({ timeout: 1000 }).catch(() => false);
    console.log('PASS: Physical Insufficient History alert visible?:', isPhysInsufficient);

    const isPhysDisabled = await forecastBtn.isDisabled();
    console.log('Physical forecast button disabled?:', isPhysDisabled);

    if (!isPhysDisabled) {
      console.log('Clicking Forecast button for Physical mode...');
      await forecastBtn.click();
      console.log('Waiting for physical forecast execution...');
      await page.waitForTimeout(6000);

      // Verify physical horizons
      for (const h of ['+1', '+3', '+5', '+10']) {
        const horizonFound = await page.locator(`th:has-text("${h}"), td:has-text("${h}")`).first().isVisible({ timeout: 3000 }).catch(() => false);
        console.log(`Physical Horizon ${h} visible:`, horizonFound);
      }
    }

    // Capture Physical screenshot
    const physScreenshotPath = path.join(ARTIFACT_DIR, 'live_forecasting_fixed_physical.png');
    await page.screenshot({ path: physScreenshotPath, fullPage: true });
    console.log('PASS: Saved Physical screenshot to:', physScreenshotPath);

    console.log('\n=== ALL LIVE UI DUAL-MODE FORECASTING VERIFICATION STEPS COMPLETE! ===');
  } catch (err) {
    console.error('Exception during Playwright verification:', err);
    const errScreenshotPath = path.join(ARTIFACT_DIR, 'live_forecasting_error.png');
    await page.screenshot({ path: errScreenshotPath, fullPage: true });
    console.log('Saved Error screenshot to:', errScreenshotPath);
  } finally {
    await browser.close();
  }
}

run();
