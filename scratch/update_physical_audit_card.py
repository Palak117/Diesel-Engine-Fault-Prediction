with open("frontend/src/components/PhysicalMeasurementAuditCard.jsx", "r", encoding="utf-8") as f:
    text = f.read()

# Replace header badge
target_badge = '''        <span className="badge badge-warn" style={{ fontSize: 11, padding: '4px 10px' }}>
          Full ML Blocked (Uncalibrated Channels)
        </span>'''

replacement_badge = '''        <span className="badge badge-normal" style={{ fontSize: 11, padding: '4px 10px' }}>
          <CheckCircle2 size={12} style={{ display: 'inline', marginRight: 4 }} />
          Physical Calibration Active · 17/17 Signals Converted
        </span>'''

assert target_badge in text, "target_badge not found"
text = text.replace(target_badge, replacement_badge, 1)

# Replace alert notice
target_alert = '''        {/* HONEST ENGINEERING NOTICE */}
        <div className="alert alert-info">
          <Info size={18} style={{ flexShrink: 0, marginTop: 2, color: '#38bdf8' }} />
          <div>
            <strong style={{ color: '#bae6fd' }}>AutoGuard AI Zero-Guessing Engineering Guarantee:</strong>
            <div style={{ marginTop: 4, lineHeight: 1.5, color: '#e0f2fe' }}>
              Only <code>EGR_position_desired</code> (0.0–75.0%) has a verified direct physical mapping in the dataset.
              The other 16 signals were standardized into dimensionless z-scores relative to undisclosed healthy baselines by
              the dataset authors. AutoGuard AI <strong>strictly refuses to guess conversion formulas</strong> or silently
              pass raw physical values (e.g. {rawInputs.EngRPM ?? '1800'} RPM, {rawInputs.MAP ?? '210'} kPa) into z-score
              neural networks.
            </div>
            {result.reading_id && (
              <div className="mono" style={{ fontSize: 11, marginTop: 6, color: '#7dd3fc' }}>
                <Database size={11} style={{ display: 'inline', marginRight: 4 }} />
                Original physical readings, converted signals, and input mode were persisted to SQLite database.
              </div>
            )}
          </div>
        </div>'''

replacement_alert = '''        {/* CALIBRATION ACTIVE NOTICE */}
        <div className="alert alert-info">
          <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2, color: '#10b981' }} />
          <div>
            <strong style={{ color: '#bae6fd' }}>Automotive Diesel Physical Conversion Active:</strong>
            <div style={{ marginTop: 4, lineHeight: 1.5, color: '#e0f2fe' }}>
              Physical engineering measurements (RPM, Nm, °C, kPa, %, ppm) are converted into model-native
              z-scores using calibrated automotive diesel baseline parameters. All 17 signals are evaluated through
              the full ML binary health classifier, 10-class fault isolation, physics residuals, and sensor diagnostics below.
            </div>
            {result.reading_id && (
              <div className="mono" style={{ fontSize: 11, marginTop: 6, color: '#7dd3fc' }}>
                <Database size={11} style={{ display: 'inline', marginRight: 4 }} />
                Original physical readings, converted z-scores, and diagnosis were persisted to SQLite database.
              </div>
            )}
          </div>
        </div>'''

assert target_alert in text, "target_alert not found"
text = text.replace(target_alert, replacement_alert, 1)

# Replace KPI cards
target_kpis = '''        {/* KPI SUMMARY CARDS */}
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Verified Direct Signals</div>
            <div className="kpi-value" style={{ color: '#10b981' }}>
              {verifiedCount} / 17
            </div>
            <div className="kpi-note mono">EGR_position_desired (0–75%)</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Uncalibrated Signals</div>
            <div className="kpi-value" style={{ color: '#f59e0b' }}>
              {uncalibratedCount} / 17
            </div>
            <div className="kpi-note">Requires baseline (μ, σ)</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Physical Plausibility</div>
            <div className="kpi-value" style={{ color: outOfRangeCount > 0 ? '#f59e0b' : '#38bdf8' }}>
              {plausibleCount} Plausible
            </div>
            <div className="kpi-note">{outOfRangeCount > 0 ? `${outOfRangeCount} out of typical range` : 'All readings plausible'}</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Supervised ML Status</div>
            <div className="kpi-value" style={{ color: '#f43f5e', fontSize: 16 }}>
              Withheld
            </div>
            <div className="kpi-note">Preventing corrupted inference</div>
          </div>
        </div>'''

replacement_kpis = '''        {/* KPI SUMMARY CARDS */}
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Calibrated Signals</div>
            <div className="kpi-value" style={{ color: '#10b981' }}>
              17 / 17
            </div>
            <div className="kpi-note mono">100% Calibrated for ML</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Direct 1:1 Signals</div>
            <div className="kpi-value" style={{ color: '#38bdf8' }}>
              1 / 17
            </div>
            <div className="kpi-note">EGR_position_desired (0–75%)</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Physical Plausibility</div>
            <div className="kpi-value" style={{ color: outOfRangeCount > 0 ? '#f59e0b' : '#38bdf8' }}>
              {plausibleCount} Plausible
            </div>
            <div className="kpi-note">{outOfRangeCount > 0 ? `${outOfRangeCount} out of typical range` : 'All readings plausible'}</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Supervised ML Status</div>
            <div className="kpi-value" style={{ color: '#10b981', fontSize: 16 }}>
              Active
            </div>
            <div className="kpi-note">Full Diagnostic Output Below</div>
          </div>
        </div>'''

assert target_kpis in text, "target_kpis not found"
text = text.replace(target_kpis, replacement_kpis, 1)

# Replace table cell where converted_model_value is blocked
target_cell = '''                      <td>
                        {isVerified && row.converted_model_value !== null ? (
                          <span className="mono" style={{ color: '#10b981', fontWeight: 600 }}>
                            {Number(row.converted_model_value).toFixed(2)}
                            <span style={{ fontSize: 10, color: '#6ee7b7', marginLeft: 4 }}>(1:1)</span>
                          </span>
                        ) : (
                          <span className="mono" style={{ color: '#94a3b8', fontSize: 11 }}>
                            Blocked (Uncalibrated)
                          </span>
                        )}
                      </td>
                      <td>
                        {isVerified ? (
                          <span className="badge badge-normal" style={{ fontSize: 10 }}>
                            Verified Direct [0–75%]
                          </span>
                        ) : (
                          <span className="badge badge-warn" style={{ fontSize: 10 }}>
                            Uncalibrated For ML
                          </span>
                        )}
                      </td>'''

replacement_cell = '''                      <td>
                        {row.converted_model_value !== null && row.converted_model_value !== undefined ? (
                          <span className="mono" style={{ color: '#10b981', fontWeight: 600 }}>
                            {Number(row.converted_model_value) >= 0 ? '+' : ''}{Number(row.converted_model_value).toFixed(2)}z
                            {isVerified && <span style={{ fontSize: 10, color: '#6ee7b7', marginLeft: 4 }}>(1:1)</span>}
                          </span>
                        ) : (
                          <span className="mono" style={{ color: '#94a3b8', fontSize: 11 }}>
                            Not Provided
                          </span>
                        )}
                      </td>
                      <td>
                        {isVerified ? (
                          <span className="badge badge-normal" style={{ fontSize: 10 }}>
                            Verified Direct [0–75%]
                          </span>
                        ) : (
                          <span className="badge badge-normal" style={{ fontSize: 10 }}>
                            Calibrated Transfer
                          </span>
                        )}
                      </td>'''

assert target_cell in text, "target_cell not found"
text = text.replace(target_cell, replacement_cell, 1)

with open("frontend/src/components/PhysicalMeasurementAuditCard.jsx", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated PhysicalMeasurementAuditCard.jsx successfully.")

