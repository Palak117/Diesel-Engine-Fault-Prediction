with open("frontend/src/components/DiagnosticWorkbench.jsx", "r", encoding="utf-8") as f:
    text = f.read()

target = "{/* FULL 17-SIGNAL PREDICTION RESULT (Z-Score Mode Only) */}\n          {predictionResult && predictionResult.input_mode !== 'physical_measurement' && ("
replacement = "{/* FULL 17-SIGNAL PREDICTION RESULT */}\n          {predictionResult && ("

assert target in text, "target not found in DiagnosticWorkbench.jsx"
text = text.replace(target, replacement, 1)

with open("frontend/src/components/DiagnosticWorkbench.jsx", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated DiagnosticWorkbench.jsx successfully.")

