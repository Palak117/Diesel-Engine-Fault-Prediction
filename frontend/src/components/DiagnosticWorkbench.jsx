import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Eraser,
  FileJson,
  Gauge,
  Play,
  RefreshCw,
  ShieldCheck,
  Sliders,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { api } from '../api/client';
import { ProbabilityBars, ResidualBars, priorityBadgeClass, statusBadgeClass } from './Charts';
import { ModelPerformanceSection } from './ModelPerformanceSection';
import { PhysicalMeasurementAuditCard } from './PhysicalMeasurementAuditCard';
import { SensorDiagnosticsSection } from './SensorDiagnosticsSection';

const SIGNAL_GROUPS = [
  {
    title: 'Operating Point Drivers (2 Signals)',
    signals: ['EngRPM', 'EngTq'],
  },
  {
    title: 'EGR Valve & Cooler (4 Signals)',
    signals: ['TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired'],
  },
  {
    title: 'Turbocharger, Boost & Intake (7 Signals)',
    signals: ['MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos'],
  },
  {
    title: 'Combustion & Exhaust (4 Signals)',
    signals: ['ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx'],
  },
];

const ALL_17_SIGNALS = SIGNAL_GROUPS.flatMap((g) => g.signals);

const BLANK_FORM = Object.fromEntries(ALL_17_SIGNALS.map((s) => [s, '']));

const DIESEL_PHYSICAL_SAMPLE = {
  EngRPM: '2000',
  EngTq: '180',
  InThrPos: '85.0',
  EGR_position_desired: '22.0',
  MAF: '48.0',
  MAP: '165.0',
  PrsEGR: '175.0',
  TempEGR: '280.0',
  TempCoEGR: '95.0',
  HPCInPrs: '98.0',
  HPCOutTemp: '110.0',
  CACOutTemp: '42.0',
  InTemp: '45.0',
  ExTemp: '420.0',
  LPTOutTemp: '300.0',
  O2concEx: '8.5',
  NOxconcEx: '320.0',
};

const PHYSICAL_UNITS_CONFIG = {
  EngRPM: { unit: 'RPM', unitName: 'Revolutions Per Minute', typicalRange: '600–4800 RPM', isVerified: false },
  EngTq: { unit: 'Nm', unitName: 'Newton-Meters', typicalRange: '0–650 Nm', isVerified: false },
  InThrPos: { unit: '%', unitName: 'Throttle %', typicalRange: '0–100%', isVerified: false },
  EGR_position_desired: { unit: '%', unitName: 'Commanded Valve %', typicalRange: '0–75%', isVerified: true },
  MAF: { unit: 'g/s', unitName: 'Grams Per Second', typicalRange: '2–220 g/s', isVerified: false },
  MAP: { unit: 'kPa', unitName: 'KiloPascals', typicalRange: '85–350 kPa', isVerified: false },
  PrsEGR: { unit: 'kPa', unitName: 'KiloPascals', typicalRange: '90–380 kPa', isVerified: false },
  TempEGR: { unit: '°C', unitName: 'Celsius', typicalRange: '40–550 °C', isVerified: false },
  TempCoEGR: { unit: '°C', unitName: 'Celsius', typicalRange: '20–220 °C', isVerified: false },
  HPCInPrs: { unit: 'kPa', unitName: 'KiloPascals', typicalRange: '80–105 kPa', isVerified: false },
  HPCOutTemp: { unit: '°C', unitName: 'Celsius', typicalRange: '25–240 °C', isVerified: false },
  CACOutTemp: { unit: '°C', unitName: 'Celsius', typicalRange: '15–90 °C', isVerified: false },
  InTemp: { unit: '°C', unitName: 'Celsius', typicalRange: '15–85 °C', isVerified: false },
  ExTemp: { unit: '°C', unitName: 'Celsius', typicalRange: '120–880 °C', isVerified: false },
  LPTOutTemp: { unit: '°C', unitName: 'Celsius', typicalRange: '100–680 °C', isVerified: false },
  O2concEx: { unit: '%', unitName: 'O2 Volume %', typicalRange: '0.5–20.9%', isVerified: false },
  NOxconcEx: { unit: 'ppm', unitName: 'Parts Per Million', typicalRange: '5–1600 ppm', isVerified: false },
};

export function DiagnosticWorkbench({
  selectedEngineId,
  selectedEngine,
  schema,
  capabilities,
  presets,
  metrics,
  onDataMutated,
  onNavigateTab,
}) {
  const [selectedPresetKey, setSelectedPresetKey] = useState('Healthy');
  const [sequenceRows, setSequenceRows] = useState(null);
  const [inputSourceTag, setInputSourceTag] = useState('manual_workbench');
  const [inputMode, setInputMode] = useState('standardized_zscore'); // 'standardized_zscore' | 'physical_measurement'
  const [zscoreValues, setZscoreValues] = useState({ ...BLANK_FORM });
  const [physicalValues, setPhysicalValues] = useState({ ...BLANK_FORM });

  const [useHistoryContext, setUseHistoryContext] = useState(false);
  const [saveToHistory, setSaveToHistory] = useState(true);
  const [jsonDrawerOpen, setJsonDrawerOpen] = useState(false);
  const [devDrawerOpen, setDevDrawerOpen] = useState(false);
  const [rawJsonInput, setRawJsonInput] = useState('');
  const [showPhysicalAudit, setShowPhysicalAudit] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [predictionResult, setPredictionResult] = useState(null);
  const [partialResult, setPartialResult] = useState(null);
  const [clearingHistory, setClearingHistory] = useState(false);
  const [historyClearNotice, setHistoryClearNotice] = useState('');

  async function handleClearHistory() {
    if (!window.confirm(`Clear all stored telemetry readings for ${selectedEngineId}?`)) return;
    setClearingHistory(true);
    setHistoryClearNotice('');
    try {
      const res = await api.clearEngineReadings(selectedEngineId);
      setHistoryClearNotice(`Cleared ${res.cleared_readings_count} stored readings for ${selectedEngineId}.`);
      if (onDataMutated) onDataMutated();
      setTimeout(() => setHistoryClearNotice(''), 4000);
    } catch (e) {
      setError(`Failed to clear history: ${e.message}`);
    } finally {
      setClearingHistory(false);
    }
  }

  const formValues = inputMode === 'standardized_zscore' ? zscoreValues : physicalValues;

  const schemaMap = useMemo(() => {
    const map = {};
    (schema?.required_signals || []).forEach((s) => {
      map[s.name] = s;
    });
    return map;
  }, [schema]);

  const tierMap = useMemo(() => {
    const map = {};
    (capabilities?.reliable_primary_sensors || []).forEach((s) => {
      map[s.sensor] = 'Primary';
    });
    (capabilities?.contextual_secondary_sensors || []).forEach((s) => {
      map[s.sensor] = 'Contextual';
    });
    (capabilities?.operating_reference_inputs || []).forEach((s) => {
      map[s.sensor] = 'Op Ref';
    });
    return map;
  }, [capabilities]);

  // Clear previous prediction view cleanly when active engine changes
  useEffect(() => {
    setPredictionResult(null);
    setPartialResult(null);
    setError('');
  }, [selectedEngineId]);

  const testCount = Number(selectedEngine?.test_count ?? selectedEngine?.reading_count ?? 0);
  const isTestLimitReached = testCount >= 20;

  const filledCount = useMemo(
    () => ALL_17_SIGNALS.filter((s) => String(formValues[s] ?? '').trim() !== '').length,
    [formValues]
  );

  function handleModeSwitch(newMode) {
    setInputMode(newMode);
    setPredictionResult(null);
    setPartialResult(null);
    setError('');
  }

  function loadDemoPreset(key) {
    setSelectedPresetKey(key);
    const entry = presets?.[key];
    if (!entry || !Array.isArray(entry.steps) || entry.steps.length === 0) return;
    const steps = entry.steps.slice(0, 15);
    setSequenceRows(steps);
    setInputSourceTag('preset_simulation');
    setInputMode('standardized_zscore');
    setSaveToHistory(false); // Isolate developer dataset demo runs from real engine SQLite history by default
    const latest = steps[steps.length - 1];
    const nextForm = {};
    ALL_17_SIGNALS.forEach((sig) => {
      nextForm[sig] = latest[sig] !== undefined ? String(Number(latest[sig]).toFixed(4)) : '';
    });
    setZscoreValues(nextForm);
    setError('');
  }

  function handleSignalChange(sig, val) {
    setInputSourceTag('manual_workbench');
    if (inputMode === 'standardized_zscore') {
      setZscoreValues((prev) => ({ ...prev, [sig]: val }));
    } else {
      setPhysicalValues((prev) => ({ ...prev, [sig]: val }));
    }
  }

  function clearAllFields() {
    setSequenceRows(null);
    setInputSourceTag('manual_workbench');
    if (inputMode === 'standardized_zscore') {
      setZscoreValues({ ...BLANK_FORM });
    } else {
      setPhysicalValues({ ...BLANK_FORM });
    }
    setPredictionResult(null);
    setPartialResult(null);
    setError('');
  }

  function fillPartialExample() {
    setSequenceRows(null);
    setInputSourceTag('manual_workbench');
    setInputMode('standardized_zscore');
    setZscoreValues({
      ...BLANK_FORM,
      EngRPM: '0.2000',
      EngTq: '0.3000',
      MAP: '-2.5000',
    });
    setPredictionResult(null);
    setPartialResult(null);
    setError('');
  }

  function fillPhysicalSample() {
    setSequenceRows(null);
    setInputSourceTag('manual_physical_bench');
    setInputMode('physical_measurement');
    setPhysicalValues({ ...DIESEL_PHYSICAL_SAMPLE });
    setPredictionResult(null);
    setPartialResult(null);
    setError('');
  }

  function applyRawJsonSequence() {
    try {
      const parsed = JSON.parse(rawJsonInput);
      const arr = Array.isArray(parsed) ? parsed : parsed?.sequence || (parsed ? [parsed] : []);
      if (!arr.length) throw new Error('Expected a JSON object or array of readings.');
      setSequenceRows(arr);
      setInputSourceTag('batch_import');
      const latest = arr[arr.length - 1];
      const nextForm = {};
      ALL_17_SIGNALS.forEach((sig) => {
        nextForm[sig] = latest[sig] !== undefined && latest[sig] !== null ? String(latest[sig]) : '';
      });
      if (inputMode === 'standardized_zscore') {
        setZscoreValues(nextForm);
      } else {
        setPhysicalValues(nextForm);
      }
      setJsonDrawerOpen(false);
      setError('');
    } catch (e) {
      setError(`Invalid JSON input: ${e.message}`);
    }
  }

  async function handleRunSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const provided = {};
      let missingSignals = [];
      ALL_17_SIGNALS.forEach((sig) => {
        const raw = String(formValues[sig] ?? '').trim();
        if (raw === '') {
          missingSignals.push(sig);
        } else {
          const num = Number(raw);
          if (!Number.isFinite(num)) {
            throw new Error(`Signal '${sig}' must be a finite numeric value.`);
          }
          provided[sig] = num;
        }
      });

      if (Object.keys(provided).length === 0) {
        throw new Error('Enter at least one supported sensor reading before running diagnosis.');
      }

      if (inputMode === 'standardized_zscore') {
        // Guard against physical magnitudes in Z-score mode (e.g. 1850 RPM or 235 °C)
        for (const [sig, val] of Object.entries(provided)) {
          if (sig === 'EGR_position_desired') {
            if (val < -5 || val > 105) {
              throw new Error(`Signal '${sig}' value (${val}) is outside valid percentage range [0, 100%].`);
            }
          } else if (['EngRPM', 'TempEGR', 'ExTemp', 'MAP', 'HPCOutTemp', 'HPCInTemp', 'EngTq'].includes(sig) && Math.abs(val) > 50) {
            throw new Error(`Signal '${sig}' value (${val}) appears to be a physical measurement. Standardized Z-Score mode expects normalized values (-15σ to +15σ). Please switch to 'Actual Physical Measurements' mode to submit raw engineering units.`);
          } else if (Math.abs(val) > 25) {
            throw new Error(`Signal '${sig}' value (${val}σ) exceeds realistic standardized range (-25σ to +25σ). Please check your input or switch to 'Actual Physical Measurements' mode.`);
          }
        }
      }

      if (inputMode === 'physical_measurement') {
        // Physical Measurement Mode: Always audit and persist physical readings without guessing formulas
        if (missingSignals.length > 0) {
          const res = await api.diagnoseSensors({
            engine_id: selectedEngineId,
            input_mode: 'physical_measurement',
            reading: {
              ...provided,
              input_mode: 'physical_measurement',
            },
            use_history_context: useHistoryContext,
          });
          setPartialResult(res);
          setPredictionResult(null);
          if (onDataMutated) onDataMutated();
        } else {
          const payload = {
            engine_id: selectedEngineId,
            input_mode: 'physical_measurement',
            reading: {
              ...provided,
              input_mode: 'physical_measurement',
            },
            use_history_context: useHistoryContext,
            save_to_history: saveToHistory,
            source: inputSourceTag,
          };
          const res = await api.predict(payload);
          setPredictionResult(res);
          setPartialResult(null);
          if (saveToHistory && onDataMutated) onDataMutated();
        }
        return;
      }

      if (missingSignals.length > 0) {
        // Honest partial diagnosis — missing signals remain Not Provided (never zero-filled)
        const res = await api.diagnoseSensors({
          engine_id: selectedEngineId,
          input_mode: 'standardized_zscore',
          reading: provided,
          use_history_context: useHistoryContext,
        });
        setPartialResult(res);
        setPredictionResult(null);
        if (onDataMutated) onDataMutated();
      } else {
        // Complete 17-signal engine + sensor diagnosis in standardized z-score mode
        let payload;
        if (sequenceRows && sequenceRows.length > 1) {
          const mergedSeq = [
            ...sequenceRows.slice(0, -1).map((r) => {
              const clean = {};
              ALL_17_SIGNALS.forEach((sig) => {
                clean[sig] = Number(r[sig]);
              });
              return clean;
            }),
            provided,
          ];
          payload = {
            engine_id: selectedEngineId,
            input_mode: 'standardized_zscore',
            sequence: mergedSeq,
            use_history_context: useHistoryContext,
            save_to_history: saveToHistory,
            include_forecast: false,
            source: inputSourceTag,
          };
        } else {
          payload = {
            engine_id: selectedEngineId,
            input_mode: 'standardized_zscore',
            reading: provided,
            use_history_context: useHistoryContext,
            save_to_history: saveToHistory,
            include_forecast: false,
            source: inputSourceTag,
          };
        }

        const res = await api.predict(payload);
        setPredictionResult(res);
        setPartialResult(null);
        if (saveToHistory && onDataMutated) onDataMutated();
      }
    } catch (err) {
      setError(err.message || 'Diagnostic request failed.');
    } finally {
      setLoading(false);
    }
  }

  const activeSensorStatusMap = useMemo(() => {
    const list =
      predictionResult?.sensor_diagnostics?.sensor_statuses ||
      partialResult?.sensor_statuses ||
      [];
    const m = {};
    list.forEach((s) => {
      m[s.sensor_name] = s.status;
    });
    return m;
  }, [predictionResult, partialResult]);

  const primaryAbnormalSensors = useMemo(() => {
    const abns = predictionResult?.sensor_diagnostics?.abnormal_sensors || [];
    return abns.filter((s) => s.role_in_diagnosis === 'primary_fault_driver' || s.role_in_diagnosis === 'isolated_sensor_anomaly');
  }, [predictionResult]);

  const watchSensors = useMemo(() => {
    return predictionResult?.sensor_diagnostics?.elevated_watch_sensors || [];
  }, [predictionResult]);

  return (
    <div className="stack-md">
      {/* Offline Chronological Test Accuracy Summary & Metric Cards (without duplicate detailed comparison) */}
      <ModelPerformanceSection metrics={metrics} compact={true} showDetailedComparison={false} />

      <div className="grid-workbench">
        {/* LEFT COLUMN: SUPPORTED 17-SIGNAL INPUT FORM */}
        <form className="card" onSubmit={handleRunSubmit} noValidate>
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <Sliders size={16} color="#22d3ee" />
                Sensor Readings Input
              </h2>
              <p className="section-sub">
                Active Engine: <strong className="mono">{selectedEngineId}</strong> ·{' '}
                <span className="mono">{filledCount}/17</span> entered
                {filledCount > 0 && filledCount < 17 ? ' (Partial Sensor Check mode)' : ''} ·{' '}
                <span className={`badge ${isTestLimitReached ? 'badge-high' : 'badge-healthy'} mono`} style={{ fontSize: 11 }}>
                  Tests: {testCount}/20{isTestLimitReached ? ' (Limit Reached)' : ''}
                </span>
              </p>
            </div>
            <div className="row-gap" style={{ flexWrap: 'wrap' }}>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setJsonDrawerOpen((v) => !v)}
                title="Import readings as JSON array or single vector"
              >
                <FileJson size={13} /> JSON Import
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={clearAllFields}
                title="Clear all sensor input fields"
              >
                <Eraser size={13} /> Clear
              </button>
              <button
                type="button"
                className={`btn btn-sm ${devDrawerOpen ? 'btn-primary' : ''}`}
                onClick={() => setDevDrawerOpen((v) => !v)}
                title="Toggle Developer Testing & Offline Dataset Validation"
              >
                <Cpu size={13} /> Developer Test Bench
              </button>
            </div>
          </div>

          {/* TWO CLEARLY SEPARATED INPUT MODES */}
          <div className="mode-toggle-group" style={{ marginBottom: 12 }}>
            <button
              type="button"
              className={`mode-toggle-btn ${inputMode === 'standardized_zscore' ? 'active' : ''}`}
              onClick={() => handleModeSwitch('standardized_zscore')}
            >
              <div className="mode-toggle-title">
                <Sliders size={14} color={inputMode === 'standardized_zscore' ? '#22d3ee' : undefined} />
                Standardized Z-Score Inputs
              </div>
              <div className="mode-toggle-sub">
                Model Native Scale (Dimensionless · μ≈0, σ≈1)
              </div>
            </button>
            <button
              type="button"
              className={`mode-toggle-btn ${inputMode === 'physical_measurement' ? 'active' : ''}`}
              onClick={() => handleModeSwitch('physical_measurement')}
            >
              <div className="mode-toggle-title">
                <Gauge size={14} color={inputMode === 'physical_measurement' ? '#38bdf8' : undefined} />
                Actual Physical Measurements
              </div>
              <div className="mode-toggle-sub">
                Engineering Units (RPM, °C, kPa, %, ppm)
              </div>
            </button>
          </div>

          {/* Mode-Specific Scale & Units Notice */}
          {inputMode === 'standardized_zscore' ? (
            <div className="alert alert-info" style={{ marginBottom: 10 }}>
              <div>
                <strong>Standardized Z-Score Mode:</strong> 16 signals expect{' '}
                <strong>Healthy-standardized z-scores</strong> (Healthy mean 0, std &approx; 1). Only{' '}
                <code>EGR_position_desired</code> uses its raw <code>0–75</code> range. Full ML classification and
                residuals are supported on this scale.
              </div>
            </div>
          ) : (
            <div className="alert alert-info" style={{ marginBottom: 10 }}>
              <div>
                <strong>Physical Measurement Mode Active:</strong> Enter actual physical readings in engineering units
                (<code>RPM</code>, <code>Nm</code>, <code>°C</code>, <code>kPa</code>, <code>%</code>, <code>ppm</code>).
                <div style={{ marginTop: 4, fontSize: 11.5, color: '#e0f2fe' }}>
                  • All 17 signals are converted to model-native scales using calibrated automotive diesel baseline parameters.<br />
                  • Full supervised ML condition screening, 10-class fault isolation, physics residuals, and maintenance work orders run identically to Z-Score mode.
                </div>
                <div className="row-gap" style={{ marginTop: 8 }}>
                  <button
                    type="button"
                    className="btn btn-sm btn-outline"
                    onClick={fillPhysicalSample}
                    style={{ fontSize: 11, padding: '4px 10px' }}
                  >
                    <Gauge size={12} /> Fill Realistic Diesel Physical Bench Readings
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Optional JSON Import Drawer */}
          {jsonDrawerOpen && (
            <div className="card-alt" style={{ marginBottom: 12 }}>
              <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
                Import Telemetry from JSON (Single Vector or Consecutive Sequence)
              </div>
              <textarea
                className="textarea mono"
                rows={4}
                placeholder='Paste JSON array of readings [{"EngRPM": 0.1, ...}] or single object {"EngRPM": 0.2, ...}'
                value={rawJsonInput}
                onChange={(e) => setRawJsonInput(e.target.value)}
              />
              <div className="row-gap" style={{ marginTop: 6 }}>
                <button type="button" className="btn btn-sm btn-primary" onClick={applyRawJsonSequence}>
                  Apply JSON
                </button>
                <button type="button" className="btn btn-sm" onClick={() => setJsonDrawerOpen(false)}>
                  Cancel
                </button>
              </div>
            </div>
          )}

          {/* Dedicated Developer Testing & Offline Dataset Validation Workspace */}
          {devDrawerOpen && (
            <div className="card-alt" style={{ marginBottom: 12, border: '1px solid #3b82f6' }}>
              <div className="row-between" style={{ marginBottom: 6 }}>
                <div>
                  <strong style={{ fontSize: 12.5, color: '#60a5fa' }}>
                    Developer Testing &amp; Offline Dataset Validation Workspace
                  </strong>
                  <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>
                    For model auditing, regression verification, and evaluation against untouched test split benchmarks.
                  </div>
                </div>
                <button type="button" className="btn btn-sm" onClick={fillPartialExample}>
                  Partial Sample
                </button>
              </div>

              <div className="row-gap">
                <select
                  className="select"
                  aria-label="Demonstration preset sequence"
                  value={selectedPresetKey}
                  onChange={(e) => loadDemoPreset(e.target.value)}
                  style={{ flex: 1 }}
                >
                  {Object.keys(presets || {}).map((cls) => (
                    <option key={cls} value={cls}>
                      Offline Dataset: {cls} ({presets[cls]?.drive_cycle || 'test'})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => loadDemoPreset(selectedPresetKey)}
                >
                  Load Preset (15 steps)
                </button>
              </div>

              {sequenceRows && (
                <div style={{ fontSize: 11.5, color: '#93a4bf', marginTop: 6 }}>
                  Loaded <strong className="mono">{sequenceRows.length}</strong> chronological steps from offline dataset (
                  <code>{inputSourceTag}</code>). Final step values are populated below.
                </div>
              )}
            </div>
          )}

          {/* 17 Supported Signals Grouped Strictly per Section 2 */}
          {SIGNAL_GROUPS.map((grp) => (
            <div key={grp.title}>
              <div className="sensor-group-title">{grp.title}</div>
              <div className="sensor-field-grid">
                {grp.signals.map((sig) => {
                  const meta = schemaMap[sig] || {};
                  const tier = tierMap[sig] || 'Target';
                  const st = activeSensorStatusMap[sig];
                  const rawVal = formValues[sig] ?? '';
                  const numVal = rawVal !== '' ? Number(rawVal) : null;
                  const phys = PHYSICAL_UNITS_CONFIG[sig] || {};
                  const isPhysMode = inputMode === 'physical_measurement';

                  const outOfRange =
                    numVal !== null &&
                    Number.isFinite(numVal) &&
                    !isPhysMode &&
                    meta.training_min !== undefined &&
                    meta.training_max !== undefined &&
                    (numVal < meta.training_min || numVal > meta.training_max);

                  return (
                    <div
                      key={sig}
                      className={`sensor-input-box ${st ? `status-${st}` : ''} ${outOfRange ? 'out-of-range' : ''}`}
                    >
                      <div className="sensor-input-head">
                        <label className="mono" style={{ fontSize: 12, fontWeight: 600 }} htmlFor={`sig-${sig}`}>
                          {sig} {isPhysMode ? <span style={{ color: '#38bdf8', fontWeight: 700 }}>[{phys.unit}]</span> : ''}
                        </label>
                        {isPhysMode ? (
                          phys.isVerified ? (
                            <span className="badge badge-normal" style={{ fontSize: 9.5, padding: '1px 6px' }}>
                              Verified 1:1
                            </span>
                          ) : (
                            <span className="badge badge-normal" style={{ fontSize: 9.5, padding: '1px 6px' }}>
                              Calibrated
                            </span>
                          )
                        ) : (
                          <span className="badge badge-muted" style={{ fontSize: 9.5, padding: '1px 6px' }}>
                            {tier}
                          </span>
                        )}
                      </div>
                      <input
                        id={`sig-${sig}`}
                        type="number"
                        step="any"
                        className="input mono"
                        placeholder="Not Provided"
                        value={rawVal}
                        onChange={(e) => handleSignalChange(sig, e.target.value)}
                      />
                      <div
                        className="sensor-input-meta"
                        style={{ color: outOfRange ? '#fbbf24' : undefined }}
                        title={meta.description}
                      >
                        {isPhysMode
                          ? (phys.isVerified ? 'Verified direct [0–75%]' : `Typical: ${phys.typicalRange}`)
                          : (sig === 'EGR_position_desired' ? 'Raw [0–75]' : 'z-score')}
                        {!isPhysMode && meta.training_min !== undefined ? ` · bounds [${meta.training_min}, ${meta.training_max}]` : ''}
                        {outOfRange ? ' · OUT OF RANGE' : ''}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}

          {/* History & Persistence Options */}
          <div className="card-alt" style={{ marginTop: 14 }}>
            <div className="stack-sm">
              <label className="row-gap" style={{ fontSize: 12.5, cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={useHistoryContext}
                  onChange={(e) => setUseHistoryContext(e.target.checked)}
                />
                Use stored history for {selectedEngineId} (up to 9 prior steps) for rolling/diff context
              </label>
              <div style={{ fontSize: 11, color: '#94a3b8', marginLeft: 22, marginTop: -3 }}>
                Enable for sequential telemetry streaming. Keep <strong>unchecked</strong> when testing isolated benchmark snapshots.
              </div>
              <label className="row-gap" style={{ fontSize: 12.5, cursor: 'pointer' }}>
                <input
                  id="save-to-history-chk"
                  type="checkbox"
                  checked={saveToHistory}
                  onChange={(e) => setSaveToHistory(e.target.checked)}
                  disabled={filledCount > 0 && filledCount < 17}
                />
                Save reading, diagnosis &amp; work order (when Faulty/medium+) to SQLite history
                {inputSourceTag === 'preset_simulation' && !saveToHistory ? ' (Demo isolated — unlogged)' : ''}
              </label>
              <div className="row-gap" style={{ marginTop: 4 }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ fontSize: 11, padding: '3px 8px' }}
                  disabled={clearingHistory}
                  onClick={handleClearHistory}
                >
                  <RefreshCw size={11} /> {clearingHistory ? 'Clearing...' : `Clear Stored History for ${selectedEngineId}`}
                </button>
                {historyClearNotice && (
                  <span style={{ fontSize: 11.5, color: '#10b981' }}>{historyClearNotice}</span>
                )}
              </div>
            </div>
          </div>

          {isTestLimitReached && (
            <div className="alert alert-warning" style={{ marginTop: 12 }}>
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              <div style={{ flex: 1, fontSize: 12 }}>
                <strong>Test Limit Reached (20/20):</strong> Engine <code className="mono">{selectedEngineId}</code> has completed its full allowance of 20 test runs.
                Additional test submissions are disabled for this engine.
                To run further tests, please select another registered engine from the header or register a new one.
              </div>
            </div>
          )}

          {error && (
            <div className="alert alert-danger" style={{ marginTop: 12 }}>
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              <div>{error}</div>
            </div>
          )}

          <div className="row-gap" style={{ marginTop: 14 }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || isTestLimitReached}
              title={isTestLimitReached ? `Engine ${selectedEngineId} has completed all 20 allowed test runs (20/20).` : 'Run Engine & Sensor Diagnosis'}
              style={{ flex: 1, opacity: isTestLimitReached ? 0.6 : 1, cursor: isTestLimitReached ? 'not-allowed' : 'pointer' }}
            >
              <Play size={15} />
              {loading ? 'Running Backend Diagnosis...' : isTestLimitReached ? 'Test Limit Reached (20/20 Completed)' : 'Run Engine & Sensor Diagnosis'}
            </button>
          </div>
        </form>

        {/* RIGHT COLUMN: CONSOLIDATED OVERALL RESULT + CLICKABLE SENSOR LIST + OVERALL MAINTENANCE */}
        <div className="stack-md">
          {!predictionResult && !partialResult && (
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">
                  <Sparkles size={16} color="#22d3ee" />
                  Awaiting Sensor Submission for {selectedEngineId}
                </h3>
              </div>
              <p style={{ color: '#94a3b8', margin: 0 }}>
                Enter all <strong>17 supported signals</strong> (or load a chronological sequence) and click{' '}
                <strong>Run Engine &amp; Sensor Diagnosis</strong> to execute both V2 classifiers, cross-sensor
                physics residual diagnostics, and maintenance recommendations. Or leave incomplete fields blank to run
                honest <strong>Partial Sensor Diagnosis</strong> against Healthy operating-point baselines.
              </p>
            </div>
          )}

          {/* Range / Scaling Warnings */}
          {(predictionResult?.range_warnings?.length > 0 || partialResult?.range_warnings?.length > 0) && (
            <div className="alert alert-warn">
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Input Scaling / Range Warning:</strong>
                <ul className="bullet-list">
                  {(predictionResult?.range_warnings || partialResult?.range_warnings || []).map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* Partial Submission Honest Summary (Both Modes) */}
          {partialResult && (
            <>
              <div className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">
                      <Cpu size={16} color="#f59e0b" />
                      Partial Sensor Diagnosis — {partialResult.engine_id}
                    </h3>
                    <p className="section-sub mono">
                      Timestamp: {partialResult.diagnosed_at} · Source: {partialResult.data_source} · Run #{partialResult.diagnostic_run_id}
                    </p>
                  </div>
                  <span className="badge badge-watch">Partial Mode (Full ML Not Run)</span>
                </div>
                <div className="alert alert-info">
                  <div>
                    <strong>Honest Limitation:</strong> {partialResult.missing_required_signals?.length || 0} of 17
                    signals were omitted (<code>Not Provided</code>). Full binary/multiclass prediction and cross-sensor
                    residuals require all 17 signals; provided signals are checked only against Healthy operating-point
                    baselines when both <code>EngRPM</code> and <code>EngTq</code> are supplied.
                  </div>
                </div>
              </div>
              <SensorDiagnosticsSection
                diagnostics={partialResult}
                partialMode={true}
                inputMode={partialResult.input_mode}
                rawInputs={partialResult.raw_inputs}
                physicalEvaluations={partialResult.physical_evaluations}
                unitsConfig={PHYSICAL_UNITS_CONFIG}
              />
            </>
          )}

          {/* FULL 17-SIGNAL PREDICTION RESULT */}
          {predictionResult && (
            <>
              {/* Model Disagreement or Uncertainty Warnings */}
              {predictionResult.uncertainty_warnings?.length > 0 && (
                <div className="alert alert-warn">
                  <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <strong>
                      {predictionResult.model_disagreement
                        ? 'Model Disagreement & Uncertainty Notice:'
                        : 'Prediction Uncertainty Notice:'}
                    </strong>
                    <ul className="bullet-list">
                      {predictionResult.uncertainty_warnings.map((u, idx) => (
                        <li key={idx}>{u}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {/* 1. Overall Engine Prediction (All 9 required fields cleanly shown) */}
              <div className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">
                      <ShieldCheck
                        size={17}
                        color={
                          predictionResult.is_conflicting_evidence
                            ? '#f59e0b'
                            : predictionResult.condition === 'Healthy'
                              ? '#10b981'
                              : '#ef4444'
                        }
                      />
                      Overall Engine Prediction — {predictionResult.engine_id}
                    </h3>
                    <p className="section-sub mono">
                      Timestamp: {String(predictionResult.diagnostic_timestamp).slice(0, 23).replace('T', ' ')} UTC ·
                      Source: {predictionResult.data_source} · Context: {predictionResult.temporal_context_rows} rows ·{' '}
                      {predictionResult.latency_ms} ms
                    </p>
                  </div>
                  <div className="row-gap">
                    <span
                      className={statusBadgeClass(
                        predictionResult.is_conflicting_evidence
                          ? 'Conflicting Evidence'
                          : predictionResult.condition
                      )}
                    >
                      Condition:{' '}
                      {predictionResult.is_conflicting_evidence
                        ? 'Conflicting Evidence (Inspection Required)'
                        : predictionResult.condition}
                    </span>
                    <span className={priorityBadgeClass(predictionResult.priority)}>
                      {predictionResult.priority} Priority
                    </span>
                  </div>
                </div>

                {predictionResult.is_conflicting_evidence && (
                  <div className="alert alert-warning" style={{ margin: '12px 16px 0 16px' }}>
                    <div>
                      <strong>Conflicting Diagnostic Evidence:</strong> Supervised binary screening scored Healthy (probability {(predictionResult.fault_probability * 100).toFixed(1)}%), but physical cross-sensor residuals or subsystem evaluations detected abnormal excursions. Do not treat as confirmed mechanical failure without physical inspection.
                    </div>
                  </div>
                )}

                <div className="kpi-grid">
                  <div className="kpi-card">
                    <div className="kpi-label">Binary Fault Probability</div>
                    <div
                      className="kpi-value mono"
                      style={{ color: predictionResult.condition === 'Faulty' ? '#f87171' : '#34d399' }}
                    >
                      {(predictionResult.fault_probability * 100).toFixed(1)}%
                    </div>
                    <div className="kpi-note">
                      Binary classifier output (threshold {(predictionResult.binary_threshold * 100).toFixed(0)}%)
                    </div>
                  </div>
                  <div className="kpi-card">
                    <div className="kpi-label">Predicted Fault Category</div>
                    <div className="kpi-value mono" style={{ fontSize: 15.5 }}>
                      {predictionResult.predicted_fault_category}
                    </div>
                    <div className="kpi-note">10-class MLP classifier</div>
                  </div>
                  <div className="kpi-card">
                    <div className="kpi-label">Category Probability</div>
                    <div className="kpi-value mono">
                      {(predictionResult.multiclass_confidence * 100).toFixed(1)}%
                    </div>
                    <div className="kpi-note">Softmax class probability (not offline accuracy)</div>
                  </div>
                  <div className="kpi-card">
                    <div className="kpi-label">Physics Residual L2</div>
                    <div className="kpi-value mono">{predictionResult.health_residual_norm}</div>
                    <div className="kpi-note">
                      {predictionResult.prediction_id
                        ? `Saved Pred #${predictionResult.prediction_id}`
                        : 'Unsaved run'}
                    </div>
                  </div>
                </div>

                <div className="grid-2" style={{ marginTop: 14 }}>
                  <div className="card-alt">
                    <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 8 }}>
                      10-Class Predicted Probabilities
                    </div>
                    <ProbabilityBars
                      classProbabilities={predictionResult.class_probabilities}
                      predictedCategory={predictionResult.predicted_fault_category}
                    />
                  </div>
                  <div className="card-alt">
                    <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 8 }}>
                      Largest Cross-Sensor Physics Residuals
                    </div>
                    <ResidualBars residuals={predictionResult.top_sensor_residuals_z} />
                  </div>
                </div>
              </div>

              {/* Component-Level Health Assessment (EGR, Air Intake, Turbo/Boost, Exhaust) */}
              {predictionResult.component_health?.length > 0 && (
                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">
                        <Cpu size={16} color="#22d3ee" />
                        Component-Level Health Assessment (4 Core Subsystems)
                      </h3>
                      <p className="section-sub">
                        Each subsystem status and score is calculated strictly from its own member sensor residuals against Healthy training envelopes.
                      </p>
                    </div>
                  </div>

                  <div className="grid-2" style={{ gap: 12 }}>
                    {predictionResult.component_health.map((comp) => {
                      const st = comp.status;
                      const score = comp.health_score ?? 100;
                      const color = st === 'Abnormal' ? '#f87171' : (st.includes('Coupled') || st.includes('Secondary')) ? '#c084fc' : st === 'Watch' ? '#fbbf24' : '#34d399';
                      return (
                        <div key={comp.subsystem_id} className="card-alt" style={{ borderLeft: `3px solid ${color}` }}>
                          <div className="row-between" style={{ marginBottom: 6 }}>
                            <strong style={{ fontSize: 13 }}>{comp.name}</strong>
                            <span className={statusBadgeClass(st)}>{st}</span>
                          </div>
                          <div className="row-between" style={{ fontSize: 12, marginBottom: 6 }}>
                            <span className="mono" style={{ fontWeight: 700, fontSize: 16, color }}>
                              {score} <span style={{ fontSize: 11, color: '#94a3b8' }}>/ 100 Health</span>
                            </span>
                            <span className="mono" style={{ color: '#94a3b8' }}>
                              RMS Residual: <strong>{comp.residual_rms_z}z</strong>
                            </span>
                          </div>
                          <div className="progress-track" style={{ marginBottom: 8, height: 6 }}>
                            <div className="progress-fill" style={{ width: `${Math.max(4, score)}%`, background: color }} />
                          </div>
                          <p style={{ margin: '0 0 8px', fontSize: 12, color: '#cbd5e1' }}>
                            {comp.derivation_explanation}
                          </p>
                          <div className="row-gap" style={{ flexWrap: 'wrap', gap: 5 }}>
                            {Object.entries(comp.sensors || {}).map(([sName, sData]) => {
                              const isPhys = predictionResult.input_mode === 'physical_measurement';
                              const physVal = predictionResult.raw_inputs ? predictionResult.raw_inputs[sName] : null;
                              const unit = PHYSICAL_UNITS_CONFIG[sName]?.unit || '';
                              const tooltip = isPhys && physVal !== null && physVal !== undefined
                                ? `${sName}: ${Number(physVal).toFixed(1)} ${unit} (${sData.value >= 0 ? '+' : ''}${sData.value}z), residual=${sData.xs_residual_z}z`
                                : `${sName}: val=${sData.value}, residual=${sData.xs_residual_z}z`;
                              return (
                                <span
                                  key={sName}
                                  className={statusBadgeClass(sData.status)}
                                  style={{ fontSize: 10.5, padding: '1px 6px' }}
                                  title={tooltip}
                                >
                                  {sName}: {sData.status} ({sData.xs_residual_z >= 0 ? `+${sData.xs_residual_z}` : sData.xs_residual_z}z)
                                </span>
                              );
                            })}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Fault Evidence Consistency & Disagreement Analysis */}
              {predictionResult.fault_evidence_consistency && (
                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">
                        <AlertTriangle
                          size={16}
                          color={
                            predictionResult.fault_evidence_consistency.consistency_status === 'Consistent'
                              ? '#10b981'
                              : '#f59e0b'
                          }
                        />
                        Fault Prediction vs. Sensor Evidence Consistency
                      </h3>
                      <p className="section-sub">
                        Mathematical comparison of supervised MLP class prediction against physical cross-sensor deviations.
                      </p>
                    </div>
                    <span
                      className={
                        predictionResult.fault_evidence_consistency.consistency_status === 'Consistent'
                          ? 'badge badge-healthy'
                          : predictionResult.fault_evidence_consistency.consistency_status === 'Conflicting Evidence'
                          ? 'badge badge-danger'
                          : 'badge badge-watch'
                      }
                    >
                      {predictionResult.fault_evidence_consistency.consistency_status}
                    </span>
                  </div>

                  <p style={{ margin: '0 0 10px', fontSize: 12.8, color: '#e2e8f0' }}>
                    <strong>Evidence Summary:</strong> {predictionResult.fault_evidence_consistency.evidence_summary}
                  </p>

                  <div className="grid-2">
                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#34d399', marginBottom: 6 }}>
                        Supporting Physical Evidence
                      </div>
                      {predictionResult.fault_evidence_consistency.supporting_evidence?.length > 0 ? (
                        <ul className="bullet-list" style={{ fontSize: 12 }}>
                          {predictionResult.fault_evidence_consistency.supporting_evidence.map((ev, i) => (
                            <li key={i}>{ev}</li>
                          ))}
                        </ul>
                      ) : (
                        <div style={{ fontSize: 12, color: '#94a3b8' }}>No corroborating abnormal residuals.</div>
                      )}
                    </div>

                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#fbbf24', marginBottom: 6 }}>
                        Conflicting / Discrepant Evidence
                      </div>
                      {predictionResult.fault_evidence_consistency.conflicting_evidence?.length > 0 ? (
                        <ul className="bullet-list" style={{ fontSize: 12 }}>
                          {predictionResult.fault_evidence_consistency.conflicting_evidence.map((ev, i) => (
                            <li key={i} style={{ color: '#fca5a5' }}>{ev}</li>
                          ))}
                        </ul>
                      ) : (
                        <div style={{ fontSize: 12, color: '#94a3b8' }}>None; no conflicting residuals detected.</div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 2. Click-to-Expand Individual Sensor Statuses (Section 3.2 & 3.3) */}
              <SensorDiagnosticsSection
                diagnostics={predictionResult.sensor_diagnostics}
                inputMode={predictionResult.input_mode}
                rawInputs={predictionResult.raw_inputs}
                physicalEvaluations={predictionResult.physical_evaluations}
                unitsConfig={PHYSICAL_UNITS_CONFIG}
              />

              {/* Individual Sensor-Level Predictive Maintenance Recommendations (Section 12) */}
              <div className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">
                      <Wrench size={16} color="#38bdf8" />
                      Individual Sensor-Level Predictive Maintenance Recommendations
                    </h3>
                    <p className="section-sub">
                      Specific inspection protocols generated for every sensor flagged Abnormal or Watch.
                    </p>
                  </div>
                  <span className="badge badge-info">
                    {predictionResult.maintenance?.sensor_maintenance_recommendations?.length || 0} Flagged Sensor(s)
                  </span>
                </div>

                {predictionResult.maintenance?.sensor_maintenance_recommendations?.length > 0 ? (
                  <div className="stack-md">
                    {predictionResult.maintenance.sensor_maintenance_recommendations.map((smr) => (
                      <div
                        key={smr.sensor_name}
                        className="card-alt"
                        style={{ borderLeft: `3px solid ${smr.status === 'Abnormal' ? '#ef4444' : '#f59e0b'}` }}
                      >
                        <div className="row-between" style={{ marginBottom: 6 }}>
                          <div>
                            <strong className="mono" style={{ fontSize: 13.5 }}>{smr.sensor_name}</strong>
                            <span style={{ fontSize: 11.5, color: '#94a3b8', marginLeft: 8 }}>({smr.subsystem})</span>
                          </div>
                          <div className="row-gap">
                            <span className={statusBadgeClass(smr.status)}>{smr.status}</span>
                            <span className={priorityBadgeClass(smr.priority)}>{smr.priority} Priority</span>
                          </div>
                        </div>

                        <p style={{ margin: '0 0 8px', fontSize: 12.5, color: '#e2e8f0' }}>
                          <strong>Diagnostic Reason:</strong> {smr.diagnostic_reason}
                        </p>

                        <div className="alert alert-info" style={{ marginBottom: 8, padding: '6px 10px', fontSize: 12 }}>
                          <div>
                            <strong>Targeted Inspection:</strong> {smr.what_to_inspect}
                          </div>
                        </div>

                        <div style={{ marginBottom: 8 }}>
                          <div style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8', marginBottom: 4 }}>
                            Recommended Order of Inspection:
                          </div>
                          <ul className="bullet-list" style={{ fontSize: 12 }}>
                            {smr.inspection_order.map((step, idx) => (
                              <li key={idx}>{step}</li>
                            ))}
                          </ul>
                        </div>

                        <div style={{ fontSize: 11.5, color: '#fca5a5', fontStyle: 'italic' }}>
                          <strong>Non-Replacement Rule:</strong> {smr.no_replacement_rule}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="alert alert-healthy" style={{ margin: 0 }}>
                    <CheckCircle2 size={16} style={{ flexShrink: 0 }} />
                    <div style={{ fontSize: 12.5 }}>
                      <strong>All 17 Sensors Normal:</strong> No individual sensor exceeded Healthy residual thresholds (p95/p99). No sensor-level replacement or electrical troubleshooting required.
                    </div>
                  </div>
                )}
              </div>

              {/* Subsystem-Level Predictive Maintenance Recommendations (Section 13) */}
              {predictionResult.maintenance?.subsystem_maintenance_recommendations?.length > 0 && (
                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">
                        <Cpu size={16} color="#a855f7" />
                        Subsystem-Level Predictive Maintenance Recommendations
                      </h3>
                      <p className="section-sub">
                        Coordinated inspection protocols across all 4 engine subsystems (EGR, Air Intake, Turbo/MAP, Exhaust).
                      </p>
                    </div>
                  </div>

                  <div className="grid-2" style={{ gap: 12 }}>
                    {predictionResult.maintenance.subsystem_maintenance_recommendations.map((sub) => {
                      const color = sub.status === 'Abnormal' ? '#ef4444' : sub.status === 'Watch' ? '#f59e0b' : '#10b981';
                      return (
                        <div key={sub.subsystem_id} className="card-alt" style={{ borderLeft: `3px solid ${color}` }}>
                          <div className="row-between" style={{ marginBottom: 6 }}>
                            <strong style={{ fontSize: 13 }}>{sub.subsystem_name}</strong>
                            <div className="row-gap">
                              <span className={statusBadgeClass(sub.status)}>{sub.status}</span>
                              <span className={priorityBadgeClass(sub.priority)}>{sub.priority}</span>
                            </div>
                          </div>

                          <div style={{ fontSize: 12, marginBottom: 6, color: '#cbd5e1' }}>
                            <strong>Suspected Condition:</strong> {sub.suspected_issue}
                          </div>

                          <div style={{ fontSize: 12, marginBottom: 8 }}>
                            <div style={{ fontWeight: 600, color: '#a855f7', marginBottom: 4 }}>
                              Recommended Diagnostic Actions:
                            </div>
                            <ul className="bullet-list" style={{ fontSize: 11.5 }}>
                              {sub.recommended_actions.map((act, i) => (
                                <li key={i}>{act}</li>
                              ))}
                            </ul>
                          </div>

                          <div style={{ fontSize: 11.5, color: '#94a3b8', borderTop: '1px solid #334155', paddingTop: 6 }}>
                            <strong style={{ color: '#cbd5e1' }}>Pre-Replacement Verification:</strong> {sub.pre_replacement_verification}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* 3. Overall Predictive Maintenance Recommendation (Section 4) */}
              {predictionResult.maintenance && (
                <div className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">
                        <Wrench size={16} color="#f59e0b" />
                        Overall Predictive Maintenance Recommendation
                      </h3>
                      <p className="section-sub">
                        {predictionResult.maintenance_ticket_id
                          ? `Persisted as Open Maintenance Ticket #${predictionResult.maintenance_ticket_id}`
                          : 'No maintenance work order opened for Healthy Low-priority check.'}
                      </p>
                    </div>
                    <span className={priorityBadgeClass(predictionResult.maintenance.priority)}>
                      {predictionResult.maintenance.priority} Priority
                    </span>
                  </div>

                  <div className="kv-strip" style={{ marginTop: 0 }}>
                    <div className="kv-item">
                      <label>Confirmation Status</label>
                      <span>{predictionResult.maintenance.fault_confirmation_status || 'Suspected (Pending Inspection)'}</span>
                    </div>
                    <div className="kv-item">
                      <label>Main Suspected Fault</label>
                      <span>{predictionResult.maintenance.suspected_fault}</span>
                    </div>
                    <div className="kv-item">
                      <label>Primary Abnormal Sensors</label>
                      <span>
                        {primaryAbnormalSensors.length > 0
                          ? primaryAbnormalSensors.map((s) => s.sensor_name).join(', ')
                          : predictionResult.sensor_diagnostics?.abnormal_sensors?.length > 0
                            ? predictionResult.sensor_diagnostics.abnormal_sensors
                              .map((s) => s.sensor_name)
                              .join(', ')
                            : 'None'}
                      </span>
                    </div>
                    <div className="kv-item">
                      <label>Watch-Level Sensors (&gt;p95)</label>
                      <span>
                        {watchSensors.length > 0
                          ? watchSensors.map((w) => w.sensor_name).join(', ')
                          : 'None'}
                      </span>
                    </div>
                  </div>

                  {predictionResult.maintenance.no_replacement_rule && (
                    <div className="alert alert-info" style={{ marginBottom: 10 }}>
                      <AlertTriangle size={15} style={{ flexShrink: 0, marginTop: 1 }} />
                      <div style={{ fontSize: 12 }}>
                        <strong>Engineering Safety Rule:</strong> {predictionResult.maintenance.no_replacement_rule}
                      </div>
                    </div>
                  )}

                  <div className="grid-2" style={{ marginBottom: 10 }}>
                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#fbbf24', marginBottom: 4 }}>
                        What to Inspect
                      </div>
                      <p style={{ margin: 0, fontSize: 12.5 }}>
                        {predictionResult.maintenance.what_to_inspect || predictionResult.maintenance.recommended_inspection}
                      </p>
                    </div>
                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#22d3ee', marginBottom: 4 }}>
                        Why Inspection Is Required
                      </div>
                      <p style={{ margin: 0, fontSize: 12.5 }}>
                        {predictionResult.maintenance.why_inspect || predictionResult.maintenance.explanation}
                      </p>
                    </div>
                  </div>

                  <p style={{ margin: '0 0 10px', fontSize: 12.5, color: '#cbd5e1' }}>
                    <strong>Diagnostic Evidence Rationale:</strong> {predictionResult.maintenance.explanation}
                  </p>

                  <div className="grid-2">
                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#34d399', marginBottom: 4 }}>
                        Suggested Inspection Order
                      </div>
                      <ul className="bullet-list">
                        {(predictionResult.maintenance.inspection_order || predictionResult.maintenance.suggested_actions || []).map((a, i) => (
                          <li key={i}>{a}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="card-alt">
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#94a3b8', marginBottom: 4 }}>
                        Supporting Sensor Readings
                      </div>
                      {predictionResult.maintenance.relevant_sensors?.length > 0 ? (
                        <div className="table-wrap">
                          <table className="table" style={{ fontSize: 11.5 }}>
                            <thead>
                              <tr>
                                <th>Sensor</th>
                                <th>{predictionResult.input_mode === 'physical_measurement' ? 'Reading (Physical & Z-Score)' : 'Reading'}</th>
                                <th>XS Residual</th>
                              </tr>
                            </thead>
                            <tbody>
                              {predictionResult.maintenance.relevant_sensors.map((rs) => {
                                const isPhys = predictionResult.input_mode === 'physical_measurement';
                                const physVal = rs.physical_reading ?? (predictionResult.raw_inputs ? predictionResult.raw_inputs[rs.sensor] : null);
                                const unit = rs.engineering_unit || PHYSICAL_UNITS_CONFIG[rs.sensor]?.unit || '';
                                return (
                                  <tr key={rs.sensor}>
                                    <td className="mono">{rs.sensor}</td>
                                    <td className="mono">
                                      {isPhys && physVal !== null && physVal !== undefined ? (
                                        <>
                                          <strong style={{ color: '#38bdf8' }}>{Number(physVal).toFixed(1)} {unit}</strong>
                                          <span style={{ color: '#94a3b8', fontSize: 11, marginLeft: 6 }}>
                                            ({rs.value >= 0 ? `+${rs.value}` : rs.value}z)
                                          </span>
                                        </>
                                      ) : (
                                        rs.value
                                      )}
                                    </td>
                                    <td className="mono">
                                      {rs.cross_sensor_residual_z >= 0 ? `+${rs.cross_sensor_residual_z}` : rs.cross_sensor_residual_z}z
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <div style={{ fontSize: 12, color: '#94a3b8' }}>No deviating supporting readings.</div>
                      )}
                    </div>
                  </div>

                  {predictionResult.maintenance_ticket_id && onNavigateTab && (
                    <div style={{ marginTop: 10 }}>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => onNavigateTab('history')}
                      >
                        Manage Work Order #{predictionResult.maintenance_ticket_id} in History &amp; Maintenance
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* Physical Measurement Baseline Calibration & Technical Audit Section (Positioned Below Primary Diagnostic Results) */}
              {predictionResult.input_mode === 'physical_measurement' && (
                <div className="card" style={{ border: '1px solid rgba(2, 132, 199, 0.4)' }}>
                  <div
                    className="card-header"
                    style={{ cursor: 'pointer', paddingBottom: showPhysicalAudit ? 12 : 0 }}
                    onClick={() => setShowPhysicalAudit((prev) => !prev)}
                  >
                    <div>
                      <div className="row-gap" style={{ alignItems: 'center' }}>
                        <Gauge size={16} color="#38bdf8" />
                        <h3 className="card-title" style={{ margin: 0, color: '#38bdf8', fontSize: 13.5 }}>
                          Physical Measurement Calibration &amp; Conversion Audit (17 Signals)
                        </h3>
                      </div>
                      <p className="section-sub" style={{ margin: '3px 0 0' }}>
                        Technical inspection: Original engineering units (RPM, Nm, °C, kPa, %, ppm) converted to model-native scale.
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        setShowPhysicalAudit((prev) => !prev);
                      }}
                    >
                      {showPhysicalAudit ? 'Hide Audit Details' : 'Show Calibration Details'}
                    </button>
                  </div>

                  {showPhysicalAudit && (
                    <div style={{ marginTop: 12 }}>
                      <PhysicalMeasurementAuditCard
                        result={predictionResult}
                        onSwitchToZScore={() => handleModeSwitch('standardized_zscore')}
                      />
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
