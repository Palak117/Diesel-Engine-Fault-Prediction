import os
import time
from playwright.sync_api import sync_playwright

OUTPUT_DIR = r"C:\Users\PALAK\.gemini\antigravity\brain\de7c49ae-676a-429e-a86b-60b4ae711e3a\screenshots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def capture_all():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 960})
        page = context.new_page()

        # 1. Diagnostic Workbench
        print("Capturing 25_diagnostic_workbench_hero_parity.png...")
        page.goto("http://127.0.0.1:5173", wait_until="networkidle")
        time.sleep(2)
        # Switch to Physical Measurement Mode
        phys_btn = page.locator("button:has-text('Actual Physical Measurements')")
        if phys_btn.count() > 0:
            phys_btn.first.click()
            time.sleep(1)
        # Click Run Diagnosis
        run_btn = page.locator("button:has-text('Run AutoGuard V2 Diagnosis')")
        if run_btn.count() > 0:
            run_btn.first.click()
            time.sleep(2)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "25_diagnostic_workbench_hero_parity.png"), full_page=True)

        # 2. Future Forecasting
        print("Capturing 26_future_forecasting_strict_5_step.png...")
        page.locator("button:has-text('Future Forecasting')").click()
        time.sleep(2)
        # If there is a forecast button, run it
        fc_btn = page.locator("button:has-text('Generate Supervised Forecast')")
        if fc_btn.count() > 0:
            fc_btn.first.click()
            time.sleep(2)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "26_future_forecasting_strict_5_step.png"), full_page=True)

        # 3. Digital Twin & Stream
        print("Capturing 27_digital_twin_topology_and_file_import.png...")
        page.locator("button:has-text('Digital Twin & Stream')").click()
        time.sleep(2)
        # Open batch import modal
        import_btn = page.locator("button:has-text('Import Telemetry Batch')")
        if import_btn.count() > 0:
            import_btn.first.click()
            time.sleep(1)
            # Enter sample CSV or JSON to show live validation preview
            sample_json = '[{"EngRPM": 0.5, "EngTq": 0.2, "TempEGR": 0.1, "TempCoEGR": 0.0, "PrsEGR": 0.1, "EGR_position_desired": 35.0, "MAF": 0.3, "MAP": 0.2, "HPCInPrs": 0.0, "HPCOutTemp": 0.1, "CACOutTemp": 0.1, "InTemp": 0.0, "InThrPos": 0.0, "ExTemp": 0.2, "LPTOutTemp": 0.1, "O2concEx": 0.0, "NOxconcEx": 0.0}]'
            textarea = page.locator("textarea.textarea")
            if textarea.count() > 0:
                textarea.first.fill(sample_json)
                time.sleep(1)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "27_digital_twin_topology_and_file_import.png"), full_page=True)

        # 4. History & Maintenance
        print("Capturing 28_history_and_maintenance_lifecycle.png...")
        page.locator("button:has-text('History & Maintenance')").click()
        time.sleep(2)
        # Open verification drawer on the first work order if present
        verify_btn = page.locator("button:has-text('Verify Post-Repair Health')")
        if verify_btn.count() > 0:
            verify_btn.first.click()
            time.sleep(1)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "28_history_and_maintenance_lifecycle.png"), full_page=True)

        # 5. Analytics & Audit
        print("Capturing 29_analytics_fleet_classification_audit.png...")
        page.locator("button:has-text('Analytics & Audit')").click()
        time.sleep(2)
        # Click All Engines
        fleet_btn = page.locator("button:has-text('All Engines')")
        if fleet_btn.count() > 0:
            fleet_btn.first.click()
            time.sleep(1)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "29_analytics_fleet_classification_audit.png"), full_page=True)

        browser.close()
        print("All screenshots successfully captured!")

if __name__ == "__main__":
    capture_all()

