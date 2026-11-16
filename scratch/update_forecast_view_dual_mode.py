with open("frontend/src/components/ForecastView.jsx", "r", encoding="utf-8") as f:
    text = f.read()

# 1. Add SENSOR_PHYSICAL_UNITS near top
target_top = '''const DEFAULT_PLOT_SIGNALS = ['MAP', 'MAF', 'TempEGR', 'ExTemp', 'O2concEx'];
const ALL_17_SIGNALS = [
  'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
  'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
  'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx',
];'''

replacement_top = '''const DEFAULT_PLOT_SIGNALS = ['MAP', 'MAF', 'TempEGR', 'ExTemp', 'O2concEx'];
const ALL_17_SIGNALS = [
  'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
  'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
  'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx',
];

const SENSOR_PHYSICAL_UNITS = {
  EngRPM: 'RPM',
  EngTq: 'Nm',
  InThrPos: '%',
  EGR_position_desired: '%',
  MAF: 'g/s',
  MAP: 'kPa',
  PrsEGR: 'kPa',
  TempEGR: '°C',
  TempCoEGR: '°C',
  HPCInPrs: 'kPa',
  HPCOutTemp: '°C',
  CACOutTemp: '°C',
  InTemp: '°C',
  ExTemp: '°C',
  LPTOutTemp: '°C',
  O2concEx: '%',
  NOxconcEx: 'ppm',
};'''

assert target_top in text, "target_top not found"
text = text.replace(target_top, replacement_top, 1)

# 2. Add state for forecastInputMode and showTechnicalAudit
target_state = '''  const [selectedSignals, setSelectedSignals] = useState(DEFAULT_PLOT_SIGNALS);
  const [loading, setLoading] = useState(false);
  const [loadingStream, setLoadingStream] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);'''

replacement_state = '''  const [selectedSignals, setSelectedSignals] = useState(DEFAULT_PLOT_SIGNALS);
  const [forecastInputMode, setForecastInputMode] = useState('standardized_zscore'); // 'standardized_zscore' | 'physical_measurement'
  const [showTechnicalAudit, setShowTechnicalAudit] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadingStream, setLoadingStream] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);'''

assert target_state in text, "target_state not found"
text = text.replace(target_state, replacement_state, 1)

# 3. Update refreshEngineState to accept modeArg
target_refresh = '''  async function refreshEngineState(engineArg) {
    const engineToFetch = typeof engineArg === 'string' && engineArg ? engineArg : selectedEngineId;
    if (!engineToFetch) return;
    latestEngineRef.current = engineToFetch;
    setLoadingStream(true);
    try {
      const [req, streamRes, fcHist, verifRes] = await Promise.all([
        api.getForecastRequirements(),
        api.getMonitoringStream(engineToFetch, 25),
        api.listForecastHistory({ engine_id: engineToFetch, limit: 15 }),
        api.getForecastVerifications(engineToFetch).catch(() => ({ verifications: [] })),
      ]);'''

replacement_refresh = '''  async function refreshEngineState(engineArg, modeArg) {
    const engineToFetch = typeof engineArg === 'string' && engineArg ? engineArg : selectedEngineId;
    const modeToFetch = modeArg || forecastInputMode;
    if (!engineToFetch) return;
    latestEngineRef.current = engineToFetch;
    setLoadingStream(true);
    try {
      const [req, streamRes, fcHist, verifRes] = await Promise.all([
        api.getForecastRequirements(),
        api.getMonitoringStream(engineToFetch, 25, modeToFetch),
        api.listForecastHistory({ engine_id: engineToFetch, limit: 15 }),
        api.getForecastVerifications(engineToFetch).catch(() => ({ verifications: [] })),
      ]);'''

assert target_refresh in text, "target_refresh not found"
text = text.replace(target_refresh, replacement_refresh, 1)

# 4. Add handleModeSwitch and update runProductionForecast
target_run = '''  async function runProductionForecast() {
    if (!hasEnoughStored) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.runForecast({
        engine_id: selectedEngineId,
        save_to_history: true,
      });
      setResult(res);
      await refreshEngineState();
    } catch (e) {
      setError(e.message || 'Engine forecast failed.');
    } finally {
      setLoading(false);
    }
  }'''

replacement_run = '''  function handleModeSwitch(newMode) {
    setForecastInputMode(newMode);
    setResult(null);
    setError('');
    refreshEngineState(selectedEngineId, newMode);
  }

  async function runProductionForecast() {
    if (!hasEnoughStored) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.runForecast({
        engine_id: selectedEngineId,
        input_mode: forecastInputMode,
        save_to_history: true,
      });
      setResult(res);
      await refreshEngineState();
    } catch (e) {
      setError(e.message || 'Engine forecast failed.');
    } finally {
      setLoading(false);
    }
  }'''

assert target_run in text, "target_run not found"
text = text.replace(target_run, replacement_run, 1)

# 5. Add mode toggle buttons right under card-header
target_card_head = '''            <button type="button" className="btn btn-sm" onClick={refreshEngineState} disabled={loadingStream}>
              <RefreshCw size={13} /> Refresh
            </button>
          </div>

          <div className="kpi-grid" style={{ marginBottom: 12 }}>'''

replacement_card_head = '''            <button type="button" className="btn btn-sm" onClick={() => refreshEngineState()} disabled={loadingStream}>
              <RefreshCw size={13} /> Refresh
            </button>
          </div>

          {/* DUAL FORECASTING MODE TOGGLE */}
          <div className="mode-toggle-group" style={{ marginBottom: 12 }}>
            <button
              type="button"
              className={`mode-toggle-btn ${forecastInputMode === 'standardized_zscore' ? 'active' : ''}`}
              onClick={() => handleModeSwitch('standardized_zscore')}
            >
              <div className="mode-toggle-title">
                Standardized Z-Score Forecasting
              </div>
              <div className="mode-toggle-sub">
                Model Native Scale (Dimensionless · μ≈0, σ≈1)
              </div>
            </button>
            <button
              type="button"
              className={`mode-toggle-btn ${forecastInputMode === 'physical_measurement' ? 'active' : ''}`}
              onClick={() => handleModeSwitch('physical_measurement')}
            >
              <div className="mode-toggle-title">
                Actual Physical Measurement Forecasting
              </div>
              <div className="mode-toggle-sub">
                Engineering Units (RPM, °C, kPa, %, ppm)
              </div>
            </button>
          </div>

          <div className="kpi-grid" style={{ marginBottom: 12 }}>'''

assert target_card_head in text, "target_card_head not found"
text = text.replace(target_card_head, replacement_card_head, 1)

# 6. Update Numerical Forecast Table to support physical units and technical audit
target_table = '''          {/* Numeric Forecast Table | Sensor | Current | +1 | +3 | +5 | +10 | Trend */}
          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Numerical Forecast Table (Current vs +1 / +3 / +5 / +10)</h3>
              <span style={{ fontSize: 12, color: '#94a3b8' }}>
                Forecasted values indicate predicted trajectory direction, not confirmed physical hardware faults.
              </span>
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Sensor</th>
                    <th>Current</th>
                    <th>+1</th>
                    <th>+3</th>
                    <th>+5</th>
                    <th>+10</th>
                    <th>Direction (+10 vs Now)</th>
                  </tr>
                </thead>
                <tbody>
                  {ALL_17_SIGNALS.map((sig) => {
                    const cur = Number(result.current_values?.[sig] ?? 0);
                    const byH = {};
                    (result.forecasts || []).forEach((f) => {
                      byH[f.horizon_step] = Number(f[sig] ?? 0);
                    });
                    const delta10 = (byH[10] ?? cur) - cur;
                    return (
                      <tr key={sig}>
                        <td className="mono" style={{ fontWeight: 600 }}>{sig}</td>
                        <td className="mono">{cur.toFixed(4)}</td>
                        <td className="mono">{byH[1] !== undefined ? byH[1].toFixed(4) : '—'}</td>
                        <td className="mono">{byH[3] !== undefined ? byH[3].toFixed(4) : '—'}</td>
                        <td className="mono">{byH[5] !== undefined ? byH[5].toFixed(4) : '—'}</td>
                        <td className="mono">{byH[10] !== undefined ? byH[10].toFixed(4) : '—'}</td>
                        <td className="mono">
                          {Math.abs(delta10) < 0.02 ? (
                            <span style={{ color: '#94a3b8' }}>
                              <ArrowRight size={13} style={{ verticalAlign: 'middle' }} /> Steady ({delta10 >= 0 ? '+' : ''}{delta10.toFixed(3)})
                            </span>
                          ) : delta10 > 0 ? (
                            <span style={{ color: '#38bdf8' }}>
                              <ArrowUpRight size={13} style={{ verticalAlign: 'middle' }} /> +{delta10.toFixed(3)}
                            </span>
                          ) : (
                            <span style={{ color: '#fbbf24' }}>
                              <ArrowDownRight size={13} style={{ verticalAlign: 'middle' }} /> {delta10.toFixed(3)}
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>'''

replacement_table = '''          {/* Numeric Forecast Table | Sensor | Current | +1 | +3 | +5 | +10 | Trend */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">
                  Numerical Forecast Table (Current vs +1 / +3 / +5 / +10)
                  {result.input_mode === 'physical_measurement' && (
                    <span className="badge badge-normal" style={{ marginLeft: 8, fontSize: 11 }}>
                      Physical Units (RPM, °C, kPa, %, ppm)
                    </span>
                  )}
                </h3>
                <p className="section-sub">
                  {result.input_mode === 'physical_measurement'
                    ? 'Predicted trajectories are inverted back to physical engineering units via calibrated diesel baseline parameters.'
                    : 'Forecasted values indicate predicted trajectory direction, not confirmed physical hardware faults.'}
                </p>
              </div>
              {result.input_mode === 'physical_measurement' && (
                <button
                  type="button"
                  className="btn btn-sm btn-outline"
                  onClick={() => setShowTechnicalAudit((v) => !v)}
                  style={{ fontSize: 11 }}
                >
                  {showTechnicalAudit ? 'Hide Technical Z-Score Audit' : 'Show Technical Z-Score Audit'}
                </button>
              )}
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Sensor</th>
                    {result.input_mode === 'physical_measurement' && <th>Unit</th>}
                    <th>Current</th>
                    <th>+1</th>
                    <th>+3</th>
                    <th>+5</th>
                    <th>+10</th>
                    <th>Direction (+10 vs Now)</th>
                  </tr>
                </thead>
                <tbody>
                  {ALL_17_SIGNALS.map((sig) => {
                    const unit = SENSOR_PHYSICAL_UNITS[sig] || '';
                    const isPhys = result.input_mode === 'physical_measurement';
                    const cur = Number(result.current_values?.[sig] ?? 0);
                    const byH = {};
                    (result.forecasts || []).forEach((f) => {
                      byH[f.horizon_step] = Number(f[sig] ?? 0);
                    });
                    const delta10 = (byH[10] ?? cur) - cur;
                    const formatVal = (v) => {
                      if (v === undefined || v === null || !Number.isFinite(v)) return '—';
                      return isPhys ? `${v.toFixed(1)} ${unit}` : v.toFixed(4);
                    };

                    return (
                      <tr key={sig}>
                        <td className="mono" style={{ fontWeight: 600 }}>{sig}</td>
                        {isPhys && <td className="mono" style={{ color: '#38bdf8', fontSize: 11 }}>{unit}</td>}
                        <td className="mono">{formatVal(cur)}</td>
                        <td className="mono">{formatVal(byH[1])}</td>
                        <td className="mono">{formatVal(byH[3])}</td>
                        <td className="mono">{formatVal(byH[5])}</td>
                        <td className="mono">{formatVal(byH[10])}</td>
                        <td className="mono">
                          {Math.abs(delta10) < (isPhys ? 0.5 : 0.02) ? (
                            <span style={{ color: '#94a3b8' }}>
                              <ArrowRight size={13} style={{ verticalAlign: 'middle' }} /> Steady ({delta10 >= 0 ? '+' : ''}{delta10.toFixed(isPhys ? 1 : 3)}{isPhys ? ` ${unit}` : ''})
                            </span>
                          ) : delta10 > 0 ? (
                            <span style={{ color: '#38bdf8' }}>
                              <ArrowUpRight size={13} style={{ verticalAlign: 'middle' }} /> +{delta10.toFixed(isPhys ? 1 : 3)}{isPhys ? ` ${unit}` : ''}
                            </span>
                          ) : (
                            <span style={{ color: '#fbbf24' }}>
                              <ArrowDownRight size={13} style={{ verticalAlign: 'middle' }} /> {delta10.toFixed(isPhys ? 1 : 3)}{isPhys ? ` ${unit}` : ''}
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Technical Audit Section for Physical Mode */}
            {result.input_mode === 'physical_measurement' && showTechnicalAudit && (
              <div className="card-alt" style={{ marginTop: 14, background: '#0a101d', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8', marginBottom: 6 }}>
                  Underlying Model Z-Score Forecasts &amp; Conversion Audit
                </div>
                <div style={{ fontSize: 11.5, color: '#94a3b8', marginBottom: 10 }}>
                  Model-native forecasts produced by the frozen Ridge forecaster before inverse physical conversion (<code>x = z &times; &sigma; + &mu;</code>):
                </div>
                <div className="table-wrap">
                  <table className="table" style={{ fontSize: 11 }}>
                    <thead>
                      <tr>
                        <th>Sensor</th>
                        <th>Calibration Type</th>
                        <th>Inverse Formula</th>
                        <th>+1 (z)</th>
                        <th>+3 (z)</th>
                        <th>+5 (z)</th>
                        <th>+10 (z)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ALL_17_SIGNALS.map((sig) => {
                        const audit = result.calibration_audit?.channel_specs?.[sig] || {};
                        const stdByH = {};
                        (result.standardized_forecasts || []).forEach((f) => {
                          stdByH[f.horizon_step] = Number(f[sig] ?? 0);
                        });
                        return (
                          <tr key={sig}>
                            <td className="mono" style={{ fontWeight: 600 }}>{sig}</td>
                            <td>
                              <span className="badge badge-normal" style={{ fontSize: 9.5 }}>
                                {audit.calibration_type || 'calibrated'}
                              </span>
                            </td>
                            <td className="mono" style={{ color: '#94a3b8' }}>{audit.formula || '—'}</td>
                            <td className="mono">{stdByH[1] !== undefined ? stdByH[1].toFixed(4) : '—'}</td>
                            <td className="mono">{stdByH[3] !== undefined ? stdByH[3].toFixed(4) : '—'}</td>
                            <td className="mono">{stdByH[5] !== undefined ? stdByH[5].toFixed(4) : '—'}</td>
                            <td className="mono">{stdByH[10] !== undefined ? stdByH[10].toFixed(4) : '—'}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>'''

assert target_table in text, "target_table not found"
text = text.replace(target_table, replacement_table, 1)

with open("frontend/src/components/ForecastView.jsx", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated ForecastView.jsx successfully.")

