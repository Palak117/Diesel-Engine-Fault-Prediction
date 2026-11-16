with open("frontend/src/components/ForecastView.jsx", "r", encoding="utf-8") as f:
    text = f.read()

target = "Source: {result.source} \u00b7 History rows: {result.history_rows_used}"
replacement = "Source: {result.source} \u00b7 History rows: {result.history_rows_used} (Strict 5-step window){result.reading_ids_used?.length > 0 ? ` \u00b7 Reading IDs: [${result.reading_ids_used.join(', ')}]` : ''}"

assert target in text, "target not found"
text = text.replace(target, replacement, 1)

target2 = '<td className="mono">{fc.history_rows_used}</td>'
replacement2 = '<td className="mono">{fc.history_rows_used}{fc.reading_ids_used?.length > 0 ? ` (IDs: ${fc.reading_ids_used.join(", ")})` : ""}</td>'

assert target2 in text, "target2 not found"
text = text.replace(target2, replacement2, 1)

with open("frontend/src/components/ForecastView.jsx", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated ForecastView.jsx successfully.")

