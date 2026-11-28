import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  FlaskConical,
  History,
  LineChart,
  MoreVertical,
  Play,
  RefreshCw,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import { ForecastTrajectoryChart, statusBadgeClass } from './Charts';

const DEFAULT_PLOT_SIGNALS = ['MAP', 'MAF', 'TempEGR', 'ExTemp', 'O2concEx'];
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
};

function formatTs(ts) {
  if (!ts) return '—';
  return String(ts).replace('T', ' ').slice(0, 23);
}

export function ForecastView({ selectedEngineId, presets, onDataMutated, isActive }) {
  const [requirements, setRequirements] = useState(null);
  const [engineStream, setEngineStream] = useState([]);
  const [totalStored, setTotalStored] = useState(0);
  const [forecastHistory, setForecastHistory] = useState([]);
  const [verifications, setVerifications] = useState([]);
  const [expandedVerifId, setExpandedVerifId] = useState(null);

  // Record-level management state
  const [openMenuForecastId, setOpenMenuForecastId] = useState(null);
  const [openMenuVerifId, setOpenMenuVerifId] = useState(null);
  const [deleteForecastTarget, setDeleteForecastTarget] = useState(null);
  const [deleteVerifTarget, setDeleteVerifTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const [selectedSignals, setSelectedSignals] = useState(DEFAULT_PLOT_SIGNALS);
  const [forecastInputMode, setForecastInputMode] = useState('standardized_zscore'); // 'standardized_zscore' | 'physical_measurement'
  const [showTechnicalAudit, setShowTechnicalAudit] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadingStream, setLoadingStream] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  // Batch import helper when engine lacks 5+ readings
  const [importJson, setImportJson] = useState('');
  const [importing, setImporting] = useState(false);

  // Clearly separated Demonstration / Model-Testing Preset panel
  const [showDemoMode, setShowDemoMode] = useState(false);
  const [demoPresetKey, setDemoPresetKey] = useState('MAPLowDrift_70');
  const latestEngineRef = useRef(selectedEngineId);

  async function refreshEngineState(engineArg, modeArg) {
    const engineToFetch = typeof engineArg === 'string' && engineArg ? engineArg : selectedEngineId;
    const modeToFetch = modeArg || forecastInputMode;
    if (!engineToFetch) return;
    latestEngineRef.current = engineToFetch;
    setLoadingStream(true);

    // 1. Fetch the essential engine telemetry stream readings
    try {
      const streamRes = await api.getMonitoringStream(engineToFetch, 25, modeToFetch);
      if (latestEngineRef.current === engineToFetch) {
        setEngineStream(streamRes.readings || []);
        setTotalStored(streamRes.total_stored ?? (streamRes.readings || []).length);
        setError('');
      }
    } catch (streamErr) {
      if (latestEngineRef.current === engineToFetch) {
        setError(streamErr.message || 'Failed to load engine stream telemetry.');
      }
    }

    // 2. Load requirements, forecast history, and verifications with graceful non-blocking fallbacks
    try {
      const [req, fcHist, verifRes] = await Promise.all([
        requirements ? Promise.resolve(requirements) : api.getForecastRequirements().catch(() => null),
        api.listForecastHistory({ engine_id: engineToFetch, limit: 15 }).catch(() => ({ items: [] })),
        api.getForecastVerifications(engineToFetch).catch(() => ({ verifications: [] })),
      ]);
      if (latestEngineRef.current === engineToFetch) {
        if (req) setRequirements(req);
        if (fcHist?.items) setForecastHistory(fcHist.items);
        if (verifRes?.verifications) setVerifications(verifRes.verifications);
      }
    } catch {
      // Non-critical background metadata failure does not block reading history
    } finally {
      if (latestEngineRef.current === engineToFetch) {
        setLoadingStream(false);
      }
    }
  }

  useEffect(() => {
    if (!isActive) return;
    latestEngineRef.current = selectedEngineId;
    setResult(null);
    setError('');
    refreshEngineState(selectedEngineId, forecastInputMode);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEngineId, isActive]);

  useEffect(() => {
    function handleOutsideClick() {
      setOpenMenuForecastId(null);
      setOpenMenuVerifId(null);
    }
    window.addEventListener('click', handleOutsideClick);
    return () => window.removeEventListener('click', handleOutsideClick);
  }, []);

  const handleDeleteForecastConfirm = async () => {
    if (!deleteForecastTarget) return;
    setDeleting(true);
    try {
      await api.deleteForecast(deleteForecastTarget.id);
      setDeleteForecastTarget(null);
      await refreshEngineState();
      if (onDataMutated) onDataMutated();
    } catch (err) {
      setError(err.message || 'Failed to delete forecast run');
    } finally {
      setDeleting(false);
    }
  };

  const handleDeleteVerifConfirm = async () => {
    if (!deleteVerifTarget) return;
    setDeleting(true);
    try {
      await api.deleteForecastVerification(deleteVerifTarget.id);
      setDeleteVerifTarget(null);
      await refreshEngineState();
      if (onDataMutated) onDataMutated();
    } catch (err) {
      setError(err.message || 'Failed to delete forecast verification');
    } finally {
      setDeleting(false);
    }
  };

  const minSteps = 5;
  const recSteps = 5;
  const hasEnoughStored = engineStream.length >= minSteps;
  const latest5Stream = engineStream.slice(-5);

  function handleModeSwitch(newMode) {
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
  }

  async function runDemoPresetForecast() {
    const steps = presets?.[demoPresetKey]?.steps?.slice(0, 15);
    if (!steps || steps.length < 5) {
      setError('Selected demo preset lacks 5 consecutive steps.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await api.runForecast({
        engine_id: selectedEngineId,
        sequence: steps,
        save_to_history: false, // Never pollute real engine audit history with dataset presets
      });
      setResult(res);
    } catch (e) {
      setError(e.message || 'Demo preset forecast failed.');
    } finally {
      setLoading(false);
    }
  }

  async function handleImportChronologicalReadings() {
    setImporting(true);
    setError('');
    try {
      const parsed = JSON.parse(importJson);
      const arr = Array.isArray(parsed) ? parsed : parsed?.readings || parsed?.sequence;
      if (!Array.isArray(arr) || arr.length === 0) {
        throw new Error('Provide a non-empty JSON array of chronological 17-signal readings.');
      }
      await api.ingestMonitoringStream({
        engine_id: selectedEngineId,
        readings: arr,
        source: 'batch_import',
        input_mode: forecastInputMode,
        run_prediction_on_latest: false,
      });
      setImportJson('');
      await refreshEngineState();
      if (onDataMutated) onDataMutated();
    } catch (e) {
      setError(`Import error: ${e.message}`);
    } finally {
      setImporting(false);
    }
  }

  function toggleSignal(sig) {
    setSelectedSignals((prev) =>
      prev.includes(sig) ? (prev.length > 1 ? prev.filter((s) => s !== sig) : prev) : [...prev, sig]
    );
  }

  const latestStored = engineStream.length > 0 ? engineStream[engineStream.length - 1] : null;
  const relMetrics = requirements?.validation_and_test_metrics || result?.horizon_reliability || {};

  return (
    <div className="stack-md">
      {/* 1. Selected Engine History Readiness & Production Forecast Trigger */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <LineChart size={16} color="#22d3ee" />
                Engine Sensor Forecasting — <span className="mono">{selectedEngineId}</span>
              </h2>
              <p className="section-sub">
                Uses only <strong>{selectedEngineId}</strong>&apos;s stored chronological readings (+1, +3, +5, +10 steps).
              </p>
            </div>
            <button type="button" className="btn btn-sm" onClick={() => refreshEngineState()} disabled={loadingStream}>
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

          <div className="kpi-grid" style={{ marginBottom: 12 }}>
            <div className="kpi-card">
              <div className="kpi-label">Available History</div>
              <div className="kpi-value mono">{engineStream.length} steps</div>
              <div className="kpi-note">{totalStored} total saved for {selectedEngineId}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Forecast History Window</div>
              <div className="kpi-value mono">Strict 5 steps</div>
              <div className="kpi-note">Uses strictly latest 5 valid readings</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Latest Stored Reading</div>
              <div className="kpi-value mono" style={{ fontSize: 12.5 }}>
                {latestStored ? formatTs(latestStored.recorded_at) : 'None'}
              </div>
              <div className="kpi-note">{latestStored ? `Source: ${latestStored.source}` : 'No history yet'}</div>
            </div>
          </div>

          {!hasEnoughStored ? (
            <div className="alert alert-warn" style={{ marginBottom: 12 }}>
              <AlertTriangle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Insufficient History for {selectedEngineId}:</strong> Currently{' '}
                <strong className="mono">{engineStream.length}</strong> chronological reading(s) stored. Exactly{' '}
                <strong className="mono">{5 - engineStream.length} more</strong> consecutive reading(s) needed
                to reach the strict 5-reading requirement. Forecasting never duplicates snapshots or fabricates history.
                <div style={{ marginTop: 8 }}>
                  <textarea
                    className="textarea mono"
                    rows={3}
                    placeholder={`Paste chronological JSON array of readings to import into ${selectedEngineId}...`}
                    value={importJson}
                    onChange={(e) => setImportJson(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    style={{ marginTop: 6 }}
                    disabled={importing || !importJson.trim()}
                    onClick={handleImportChronologicalReadings}
                  >
                    <Upload size={13} /> {importing ? 'Importing...' : `Import Readings into ${selectedEngineId}`}
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="alert alert-info" style={{ marginBottom: 12 }}>
              <Clock size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                Ready: Forecast will use <strong>strictly the latest 5 chronological readings</strong> from{' '}
                <span className="mono">{formatTs(latest5Stream[0]?.recorded_at)}</span> to{' '}
                <span className="mono">{formatTs(latest5Stream[latest5Stream.length - 1]?.recorded_at)}</span>
                {engineStream.length > 5 && (
                  <span> (out of {engineStream.length} total available in {selectedEngineId}&apos;s history)</span>
                )}.
              </div>
            </div>
          )}

          {error && (
            <div className="alert alert-danger" style={{ marginBottom: 10 }}>
              <AlertTriangle size={15} />
              <div>{error}</div>
            </div>
          )}

          <div className="row-gap">
            <button
              type="button"
              className="btn btn-primary"
              disabled={!hasEnoughStored || loading}
              onClick={runProductionForecast}
            >
              <Play size={14} />
              {loading ? 'Forecasting...' : `Forecast ${selectedEngineId} (+1/+3/+5/+10)`}
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setShowDemoMode((v) => !v)}
            >
              <FlaskConical size={13} />
              {showDemoMode ? 'Hide Dataset Demo Tool' : 'Model-Testing Demo Only'}
            </button>
          </div>

          {showDemoMode && (
            <div className="card-alt" style={{ marginTop: 12, borderColor: 'rgba(245, 158, 11, 0.4)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#fbbf24', marginBottom: 6 }}>
                Demonstration / Model-Testing Only (Not a Real {selectedEngineId} Forecast)
              </div>
              <div className="row-gap">
                <select
                  className="select"
                  value={demoPresetKey}
                  onChange={(e) => setDemoPresetKey(e.target.value)}
                  style={{ flex: 1 }}
                >
                  {Object.keys(presets || {}).map((cls) => (
                    <option key={cls} value={cls}>
                      Dataset Sample: {cls} ({presets[cls]?.drive_cycle})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={loading}
                  onClick={runDemoPresetForecast}
                >
                  Run Demo Test
                </button>
              </div>
            </div>
          )}
        </div>

        {/* 2. Offline Forecast Model Reliability Metrics (Clearly Separated from Prediction Confidence) */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Forecast Model Reliability (Offline Test-Split Benchmark)</h3>
              <p className="section-sub">
                Historical Ridge Forecaster V2 evaluation on untouched test data (standardized feature units). Not
                the confidence of an individual forecast run.
              </p>
            </div>
          </div>

          <div className="table-wrap" style={{ marginBottom: 10 }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Horizon</th>
                  <th>Mean R&sup2;</th>
                  <th>Mean MAE (z units)</th>
                  <th>Horizon Reliability</th>
                </tr>
              </thead>
              <tbody>
                {[1, 3, 5, 10].map((h) => {
                  const row = relMetrics[String(h)] || relMetrics[h];
                  return (
                    <tr key={h}>
                      <td className="mono">+{h} step{h > 1 ? 's' : ''}</td>
                      <td className="mono">{row ? Number(row.test_mean_r2).toFixed(4) : '—'}</td>
                      <td className="mono">{row ? Number(row.test_mean_mae).toFixed(4) : '—'}</td>
                      <td style={{ color: '#94a3b8' }}>
                        {h <= 3 ? 'High short-horizon inertia' : h === 5 ? 'Moderate' : 'Lower (exogenous demand)'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <ul className="bullet-list" style={{ color: '#94a3b8', fontSize: 12 }}>
            {(requirements?.limitations || []).map((l, i) => (
              <li key={i}>{l}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* 3. Forecast Results Display */}
      {result && (
        <>
          {result.source === 'submitted_demo_sequence' && (
            <div className="alert alert-warn">
              <FlaskConical size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Demonstration Output Only:</strong> Showing forecast over untouched dataset sample{' '}
                <code>{demoPresetKey}</code> (not saved as {selectedEngineId} engine history).
              </div>
            </div>
          )}

          {result.warnings?.length > 0 && (
            <div className="alert alert-warn">
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Operating Envelope Notice ({result.warnings.length}):</strong>
                <div style={{ marginTop: 4, maxHeight: 140, overflowY: 'auto' }}>
                  {result.warnings.map((w, i) => (
                    <div key={i} style={{ fontSize: 12 }}>• {w}</div>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="grid-workbench" style={{ gridTemplateColumns: 'minmax(0, 1.65fr) minmax(300px, 1fr)' }}>
            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">
                    Forecasted Sensor Trajectories — {result.engine_id}
                  </h3>
                  <p className="section-sub mono">
                    Source: {result.source} · History rows: {result.history_rows_used} (Strict 5-step window){result.reading_ids_used?.length > 0 ? ` · Reading IDs: [${result.reading_ids_used.join(', ')}]` : ''}
                    {result.forecast_id ? ` · Saved Forecast #${result.forecast_id}` : ''}
                    {result.input_timestamps?.length > 0
                      ? ` · Window: ${formatTs(result.input_timestamps[0])} -> ${formatTs(result.input_timestamps[result.input_timestamps.length - 1])}`
                      : ''}
                  </p>
                </div>
              </div>

              <ForecastTrajectoryChart
                currentValues={result.current_values}
                forecasts={result.forecasts}
                selectedSignals={selectedSignals}
              />

              <div style={{ marginTop: 12 }}>
                <div style={{ fontSize: 11.5, color: '#94a3b8', marginBottom: 6 }}>
                  Select Supported Sensors to Plot:
                </div>
                <div className="row-gap">
                  {ALL_17_SIGNALS.map((sig) => (
                    <button
                      key={sig}
                      type="button"
                      className={`btn btn-sm mono ${selectedSignals.includes(sig) ? 'btn-primary' : ''}`}
                      onClick={() => toggleSignal(sig)}
                    >
                      {sig}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Projected Future Classifier Evaluation (with explicit limitations per Section 5.5) */}
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Classifier Screening on Projected Vectors</h3>
                <span className="badge badge-watch">Exploratory</span>
              </div>
              <p style={{ margin: '0 0 10px', fontSize: 12, color: '#94a3b8' }}>
                Evaluates V2 classifiers on Ridge-predicted +5 and +10 sensor vectors. Raw classifier scores are
                uncalibrated probabilities and do NOT represent guaranteed future failures or 100% certainty;
                forecast error compounds over horizon steps.
              </p>
              <div className="stack-sm">
                {Object.entries(result.projected_fault_risk || {}).map(([hk, hv]) => (
                  <div key={hk} className="card-alt">
                    <div className="row-between" style={{ marginBottom: 4 }}>
                      <strong className="mono">{hk.replace('horizon_', '+')} steps</strong>
                      <span className={statusBadgeClass(hv.projected_condition)}>
                        {hv.projected_condition}
                      </span>
                    </div>
                    <div className="row-between" style={{ fontSize: 12 }}>
                      <span style={{ color: '#94a3b8' }}>Projected Binary Fault Prob:</span>
                      <span className="mono">{(hv.projected_fault_probability * 100).toFixed(1)}%</span>
                    </div>
                    <div className="row-between" style={{ fontSize: 12 }}>
                      <span style={{ color: '#94a3b8' }}>Projected Category:</span>
                      <span className="mono">{hv.projected_fault_category}</span>
                    </div>
                    <div className="row-between" style={{ fontSize: 12 }}>
                      <span style={{ color: '#94a3b8' }}>Raw Category Score:</span>
                      <span className="mono">{(hv.projected_confidence * 100).toFixed(1)}% (uncalibrated)</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Numeric Forecast Table | Sensor | Current | +1 | +3 | +5 | +10 | Trend */}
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

            {/* Physical Forecast Safeguard Banner */}
            {result.input_mode === 'physical_measurement' && (result.forecasts || []).some((f) => f.has_out_of_range) && (
              <div className="alert alert-warning" style={{ margin: '0 16px 14px 16px' }}>
                <div>
                  <strong>Physical Forecast Safeguard Active:</strong> One or more forecast trajectories at extended horizons (+5, +10 steps) exceed typical verified operating bounds due to autoregressive error accumulation. Raw unclipped model estimates and native standardized z-scores are preserved for technical auditing; do not treat as confirmed physical failures without subsequent ground-truth readings.
                </div>
              </div>
            )}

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

                    const renderCell = (hStep) => {
                      const fObj = (result.forecasts || []).find((f) => f.horizon_step === hStep);
                      const val = byH[hStep];
                      const diag = fObj?.signal_diagnostics?.[sig];
                      const isOor = isPhys && diag?.is_out_of_range;
                      return (
                        <td
                          className="mono"
                          style={{ color: isOor ? '#f59e0b' : 'inherit' }}
                          title={diag?.note || (isOor ? `${sig} prediction exceeds typical physical range` : undefined)}
                        >
                          {formatVal(val)}
                          {isOor && (
                            <span
                              className="badge badge-watch mono"
                              style={{ fontSize: 9.5, padding: '1px 4px', marginLeft: 4 }}
                            >
                              OOR
                            </span>
                          )}
                        </td>
                      );
                    };

                    return (
                      <tr key={sig}>
                        <td className="mono" style={{ fontWeight: 600 }}>{sig}</td>
                        {isPhys && <td className="mono" style={{ color: '#38bdf8', fontSize: 11 }}>{unit}</td>}
                        <td className="mono">{formatVal(cur)}</td>
                        {renderCell(1)}
                        {renderCell(3)}
                        {renderCell(5)}
                        {renderCell(10)}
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
          </div>
        </>
      )}

      {/* 4. Persisted Forecast Audit History for Selected Engine */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            <History size={16} color="#22d3ee" />
            Saved Forecast Runs for {selectedEngineId} ({forecastHistory.length})
          </h3>
        </div>
        {forecastHistory.length === 0 ? (
          <p style={{ margin: 0, color: '#94a3b8' }}>No saved forecast runs for {selectedEngineId} yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Created At</th>
                  <th>Source</th>
                  <th>History Rows</th>
                  <th>Input Window Timestamps</th>
                  <th>Horizons</th>
                  <th style={{ width: 44, textAlign: 'center' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {forecastHistory.map((fc) => (
                  <tr key={fc.id}>
                    <td className="mono">#{fc.id}</td>
                    <td className="mono">{formatTs(fc.created_at)}</td>
                    <td className="mono">{fc.source}</td>
                    <td className="mono">{fc.history_rows_used}{fc.reading_ids_used?.length > 0 ? ` (IDs: ${fc.reading_ids_used.join(", ")})` : ""}</td>
                    <td className="mono" style={{ fontSize: 11.5 }}>
                      {fc.input_timestamps?.length > 0
                        ? `${formatTs(fc.input_timestamps[0])} -> ${formatTs(fc.input_timestamps[fc.input_timestamps.length - 1])}`
                        : '—'}
                    </td>
                    <td className="mono">{(fc.horizons || []).map((h) => `+${h}`).join(', ')}</td>
                    <td style={{ textAlign: 'center', position: 'relative' }}>
                      <button
                        type="button"
                        className="btn btn-sm btn-icon"
                        title="Actions"
                        aria-label={`Actions for forecast #${fc.id}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenMenuForecastId(openMenuForecastId === fc.id ? null : fc.id);
                          setOpenMenuVerifId(null);
                        }}
                      >
                        <MoreVertical size={14} />
                      </button>
                      {openMenuForecastId === fc.id && (
                        <div
                          style={{
                            position: 'absolute',
                            right: 4,
                            top: '100%',
                            zIndex: 40,
                            background: '#0f172a',
                            border: '1px solid #334155',
                            borderRadius: 6,
                            boxShadow: '0 4px 14px rgba(0,0,0,0.6)',
                            minWidth: 110,
                            padding: '4px',
                          }}
                          onClick={(e) => e.stopPropagation()}
                        >
                          <button
                            type="button"
                            className="btn btn-sm"
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 6,
                              width: '100%',
                              padding: '6px 8px',
                              background: 'transparent',
                              border: 'none',
                              color: '#f43f5e',
                              cursor: 'pointer',
                              fontSize: 12,
                              textAlign: 'left',
                              borderRadius: 4,
                            }}
                            onClick={() => {
                              setOpenMenuForecastId(null);
                              setDeleteForecastTarget(fc);
                            }}
                          >
                            <Trash2 size={13} /> Delete
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 5. Forecast Verification Against Subsequent Real Telemetry (Section 10) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <CheckCircle2 size={16} color="#10b981" />
              Forecast Verification vs. Subsequent Actual Telemetry ({verifications.length})
            </h3>
            <p className="section-sub">
              Empirical ground-truth verification: compares earlier multi-horizon predictions against actual sensor readings recorded after the forecast.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => refreshEngineState()}
            title="Re-evaluate forecast verifications with newly ingested telemetry"
          >
            <RefreshCw size={13} /> Re-evaluate
          </button>
        </div>

        {verifications.length === 0 ? (
          <div className="alert alert-info" style={{ margin: 0 }}>
            <div>
              <strong>No Verifications Recorded Yet:</strong> Generate a forecast and then record subsequent readings for {selectedEngineId} to verify accuracy against observed empirical measurements.
            </div>
          </div>
        ) : (
          <div className="stack-md">
            {verifications.map((v) => {
              const isExpanded = expandedVerifId === v.id;
              const hasHorizons = v.verified_horizons?.length > 0;
              return (
                <div
                  key={v.id}
                  className="card-alt"
                  style={{ borderLeft: `3px solid ${hasHorizons ? '#10b981' : '#f59e0b'}` }}
                >
                  <div className="row-between" style={{ marginBottom: 6 }}>
                    <div>
                      <strong className="mono" style={{ fontSize: 13 }}>
                        Forecast #{v.forecast_id}
                      </strong>
                      <span style={{ fontSize: 12, color: '#94a3b8', marginLeft: 8 }}>
                        Generated: {formatTs(v.forecast_created_at || v.created_at)} · Evaluated:{' '}
                        {formatTs(v.evaluated_at)}
                      </span>
                    </div>
                    <div className="row-gap" style={{ position: 'relative' }}>
                      <span className={hasHorizons ? 'badge badge-healthy' : 'badge badge-watch'}>
                        {v.status}
                      </span>
                      {hasHorizons && (
                        <button
                          type="button"
                          className="btn btn-sm"
                          onClick={() => setExpandedVerifId(isExpanded ? null : v.id)}
                        >
                          {isExpanded ? 'Hide Details' : 'View Comparison'}
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-sm btn-icon"
                        title="Actions"
                        aria-label={`Actions for verification #${v.id}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenMenuVerifId(openMenuVerifId === v.id ? null : v.id);
                          setOpenMenuForecastId(null);
                        }}
                      >
                        <MoreVertical size={14} />
                      </button>
                      {openMenuVerifId === v.id && (
                        <div
                          style={{
                            position: 'absolute',
                            right: 0,
                            top: '100%',
                            zIndex: 40,
                            background: '#0f172a',
                            border: '1px solid #334155',
                            borderRadius: 6,
                            boxShadow: '0 4px 14px rgba(0,0,0,0.6)',
                            minWidth: 110,
                            padding: '4px',
                            marginTop: 4,
                          }}
                          onClick={(e) => e.stopPropagation()}
                        >
                          <button
                            type="button"
                            className="btn btn-sm"
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 6,
                              width: '100%',
                              padding: '6px 8px',
                              background: 'transparent',
                              border: 'none',
                              color: '#f43f5e',
                              cursor: 'pointer',
                              fontSize: 12,
                              textAlign: 'left',
                              borderRadius: 4,
                            }}
                            onClick={() => {
                              setOpenMenuVerifId(null);
                              setDeleteVerifTarget(v);
                            }}
                          >
                            <Trash2 size={13} /> Delete
                          </button>
                        </div>
                      )}
                    </div>
                  </div>

                  <div
                    className="row-gap"
                    style={{
                      fontSize: 12.5,
                      flexWrap: 'wrap',
                      marginBottom: hasHorizons && isExpanded ? 10 : 0,
                    }}
                  >
                    <span>
                      Verified Horizons:{' '}
                      <strong className="mono">
                        {hasHorizons ? v.verified_horizons.map((h) => `+${h}`).join(', ') : 'None yet'}
                      </strong>
                    </span>
                    <span style={{ color: '#64748b' }}>|</span>
                    <span>
                      Mean Realized MAE:{' '}
                      <strong className="mono" style={{ color: '#38bdf8' }}>
                        {v.mean_mae !== null && v.mean_mae !== undefined ? v.mean_mae.toFixed(4) : '—'}
                      </strong>
                    </span>
                    <span style={{ color: '#64748b' }}>|</span>
                    <span>
                      Mean Realized RMSE:{' '}
                      <strong className="mono" style={{ color: '#a855f7' }}>
                        {v.mean_rmse !== null && v.mean_rmse !== undefined ? v.mean_rmse.toFixed(4) : '—'}
                      </strong>
                    </span>
                  </div>

                  {/* Expanded Side-by-Side Comparison for this verification */}
                  {hasHorizons && isExpanded && v.verification_details && (
                    <div style={{ marginTop: 10, borderTop: '1px solid #334155', paddingTop: 10 }}>
                      <div className="stack-md">
                        {Object.entries(v.verification_details).map(([hStep, hData]) => (
                          <div key={hStep} className="card-alt" style={{ background: '#0b1329' }}>
                            <div className="row-between" style={{ marginBottom: 6 }}>
                              <strong className="mono" style={{ color: '#38bdf8' }}>
                                Horizon +{hStep} step (Observed at {formatTs(hData.actual_recorded_at)}, Reading #{hData.actual_reading_id})
                              </strong>
                              <div className="row-gap" style={{ fontSize: 12 }}>
                                <span>
                                  MAE: <strong className="mono">{hData.mae?.toFixed(4)}</strong>
                                </span>
                                <span style={{ color: '#64748b' }}>|</span>
                                <span>
                                  RMSE: <strong className="mono">{hData.rmse?.toFixed(4)}</strong>
                                </span>
                              </div>
                            </div>

                            <div className="table-wrap">
                              <table className="table" style={{ fontSize: 11.5 }}>
                                <thead>
                                  <tr>
                                    <th>Sensor</th>
                                    <th>Predicted</th>
                                    <th>Subsequent Actual</th>
                                    <th>Realized Error (Act - Pred)</th>
                                    <th>Abs Error</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {Object.entries(hData.sensor_errors || {}).map(([sName, sErr]) => (
                                    <tr key={sName}>
                                      <td className="mono" style={{ fontWeight: 600 }}>
                                        {sName}
                                      </td>
                                      <td className="mono">{sErr.predicted?.toFixed(4)}</td>
                                      <td className="mono" style={{ color: '#34d399' }}>
                                        {sErr.actual?.toFixed(4)}
                                      </td>
                                      <td
                                        className="mono"
                                        style={{ color: sErr.error >= 0 ? '#38bdf8' : '#f59e0b' }}
                                      >
                                        {sErr.error >= 0
                                          ? `+${sErr.error?.toFixed(4)}`
                                          : sErr.error?.toFixed(4)}
                                      </td>
                                      <td className="mono">{sErr.abs_error?.toFixed(4)}</td>
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
      {/* Delete Confirmation Modal for Forecast Run */}
      {deleteForecastTarget && (
        <div className="modal-backdrop" onClick={() => !deleting && setDeleteForecastTarget(null)}>
          <div className="modal-card" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()}>
            <div className="row-between" style={{ marginBottom: 12 }}>
              <h3 className="card-title" style={{ color: '#f43f5e', display: 'flex', alignItems: 'center', gap: 6 }}>
                <AlertTriangle size={18} color="#f43f5e" />
                Confirm Forecast Deletion
              </h3>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setDeleteForecastTarget(null)}
                disabled={deleting}
              >
                <X size={14} />
              </button>
            </div>
            <p style={{ fontSize: 13, color: '#cbd5e1', lineHeight: 1.5, margin: '0 0 12px' }}>
              Are you sure you want to delete <strong>Forecast Run #{deleteForecastTarget.id}</strong> (Engine: {deleteForecastTarget.engine_id || selectedEngineId})?
            </p>
            <div className="alert alert-info" style={{ fontSize: 12, marginBottom: 14 }}>
              Deleting this forecast run permanently removes its multi-horizon projection audit record and its associated verification records.
              Original sensor readings, engine historical telemetry, and unrelated forecast runs remain completely intact.
            </div>
            <div className="row-between" style={{ justifyContent: 'flex-end', gap: 10 }}>
              <button
                type="button"
                className="btn btn-sm btn-outline"
                onClick={() => setDeleteForecastTarget(null)}
                disabled={deleting}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-sm btn-danger"
                onClick={handleDeleteForecastConfirm}
                disabled={deleting}
              >
                {deleting ? 'Deleting...' : 'Delete Forecast Run'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal for Forecast Verification */}
      {deleteVerifTarget && (
        <div className="modal-backdrop" onClick={() => !deleting && setDeleteVerifTarget(null)}>
          <div className="modal-card" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()}>
            <div className="row-between" style={{ marginBottom: 12 }}>
              <h3 className="card-title" style={{ color: '#f43f5e', display: 'flex', alignItems: 'center', gap: 6 }}>
                <AlertTriangle size={18} color="#f43f5e" />
                Confirm Verification Deletion
              </h3>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setDeleteVerifTarget(null)}
                disabled={deleting}
              >
                <X size={14} />
              </button>
            </div>
            <p style={{ fontSize: 13, color: '#cbd5e1', lineHeight: 1.5, margin: '0 0 12px' }}>
              Are you sure you want to delete <strong>Forecast Verification #{deleteVerifTarget.id}</strong> (associated with Forecast #{deleteVerifTarget.forecast_id})?
            </p>
            <div className="alert alert-info" style={{ fontSize: 12, marginBottom: 14 }}>
              Deleting this verification record removes only this specific empirical accuracy audit evaluation.
              The underlying forecast run, stored telemetry readings, and engine histories remain completely intact.
            </div>
            <div className="row-between" style={{ justifyContent: 'flex-end', gap: 10 }}>
              <button
                type="button"
                className="btn btn-sm btn-outline"
                onClick={() => setDeleteVerifTarget(null)}
                disabled={deleting}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-sm btn-danger"
                onClick={handleDeleteVerifConfirm}
                disabled={deleting}
              >
                {deleting ? 'Deleting...' : 'Delete Verification Record'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
