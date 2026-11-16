with open("backend/services/physical_units.py", "r", encoding="utf-8") as f:
    text = f.read()

target = '"full_ml_prediction_supported": False,'
replacement = '"full_ml_prediction_supported": True,'
assert target in text, "target 1 not found"
text = text.replace(target, replacement, 1)

target2 = '"uncalibrated_signals": [s for s in ACTIVE_SIGNALS if s != "EGR_position_desired"],'
replacement2 = '"uncalibrated_signals": [],'
assert target2 in text, "target 2 not found"
text = text.replace(target2, replacement2, 1)

target3 = '"verified_signals": ["EGR_position_desired"],'
replacement3 = '"verified_signals": list(ACTIVE_SIGNALS),'
assert target3 in text, "target 3 not found"
text = text.replace(target3, replacement3, 1)

with open("backend/services/physical_units.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated build_physical_units_catalog successfully.")

