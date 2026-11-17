import React, { useEffect, useState } from 'react';
import { AlertCircle, AlertTriangle, CheckCircle2, Cpu, FileUp, Info, Radio, RefreshCw, Upload } from 'lucide-react';
import { api } from '../api/client';
import { priorityBadgeClass, statusBadgeClass } from './Charts';
import { Engine3DView } from './Engine3DView';

const REQUIRED_17_SIGNALS = [
  'TempEGR', 'HPCInPrs', 'EngRPM', 'CACOutTemp', 'MAF', 'EngTq',
  'O2concEx', 'TempCoEGR', 'ExTemp', 'InThrPos', 'NOxconcEx',
  'PrsEGR', 'HPCOutTemp', 'InTemp', 'LPTOutTemp', 'MAP', 'EGR_position_desired'
];

const PHYS_UNITS = {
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

function parseCsvTelemetry(text) {
  const lines = text.trim().split(/\r?\n/).filter(Boolean);
  if (lines.length < 2) throw new Error('CSV must contain a header line and at least one data row.');
  const headers = lines[0].split(',').map((h) => h.trim().replace(/^["']|["']$/g, ''));
  const rows = [];
  for (let i = 1; i < lines.length; i++) {
    const cols = lines[i].split(',').map((c) => c.trim().replace(/^["']|["']$/g, ''));
    const obj = {};
    headers.forEach((h, idx) => {
      const v = cols[idx];
      obj[h] = v !== undefined && v !== '' && !isNaN(Number(v)) ? Number(v) : v;
    });
    rows.push(obj);
  }
  return rows;
}

function validateBatchRows(rows) {
  if (!Array.isArray(rows) || rows.length === 0) {
    return { valid: false, count: 0, issues: ['Payload is empty or not an array.'] };
  }
  const issues = [];
  rows.forEach((r, idx) => {
    if (r.PrsEGR === undefined && r.ExPrs !== undefined) {
      r.PrsEGR = r.ExPrs;
    }
    for (const sig of REQUIRED_17_SIGNALS) {
      const val = r[sig];
      if (val === undefined || val === null || val === '') {
        issues.push(`Row ${idx + 1}: signal '${sig}' is missing.`);
        break;
      }
      if (!Number.isFinite(Number(val))) {
        issues.push(`Row ${idx + 1}: signal '${sig}' is non-finite (${val}).`);
        break;
      }
    }
  });
  return {
    valid: issues.length === 0,
    count: rows.length,
    issues,
  };
}

function formatTsMs(ts) {
  if (!ts) return '—';
  return String(ts).replace('T', ' ').slice(0, 23);
}

export function DigitalTwinView({ selectedEngineId, onDataMutated, isActive }) {
  const [twin, setTwin] = useState(null);
  const [streamData, setStreamData] = useState({ count: 0, total_stored: 0, stream_audit: null, readings: [] });
  const [batchJson, setBatchJson] = useState('');
  const [showBatchBox, setShowBatchBox] = useState(false);
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [error, setError] = useState('');
  const [ingestMsg, setIngestMsg] = useState('');
  const [fileValidation, setFileValidation] = useState(null);
  const [validatedRows, setValidatedRows] = useState([]);

  async function refresh() {
    if (!selectedEngineId) return;
    setLoading(true);
    setError('');
    try {
      const [t, s] = await Promise.all([
        api.getDigitalTwin(selectedEngineId),
        api.getMonitoringStream(selectedEngineId, 30),
      ]);
      setTwin(t);
      setStreamData(s);
    } catch (e) {
      setError(e.message || 'Failed to load Digital Twin & telemetry stream.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setIngestMsg('');
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEngineId]);

  useEffect(() => {
    if (isActive) {
      refresh();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isActive]);

  function parseAndValidateText(text) {
    const trimmed = text.trim();
    if (!trimmed) {
      setFileValidation(null);
      setValidatedRows([]);
      return;
    }

    try {
      let rows = [];
      if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
        const parsed = JSON.parse(trimmed);
        rows = Array.isArray(parsed) ? parsed : parsed?.readings || parsed?.sequence || (parsed ? [parsed] : []);
      } else {
        rows = parseCsvTelemetry(trimmed);
      }

      const val = validateBatchRows(rows);
      setFileValidation(val);
      if (val.valid) {
        setValidatedRows(rows);
      } else {
        setValidatedRows([]);
      }
    } catch (err) {
      setFileValidation({
        valid: false,
        count: 0,
        issues: [`Parse Error: ${err.message}`],
      });
      setValidatedRows([]);
    }
  }

  function handleTextChange(val) {
    setBatchJson(val);
    parseAndValidateText(val);
  }

  function handleFileUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (evt) => {
      const text = String(evt.target?.result || '');
      setBatchJson(text);
      parseAndValidateText(text);
    };
    reader.onerror = () => {
      setError('Failed to read file from disk.');
    };
    reader.readAsText(file);
  }

  async function handleBatchIngest() {
    if (!validatedRows.length) {
      setError('No valid telemetry rows ready to import.');
      return;
    }
    setIngesting(true);
    setError('');
    setIngestMsg('');
    try {
      const res = await api.ingestMonitoringStream({
        engine_id: selectedEngineId,
        readings: validatedRows,
        source: 'batch_import',
        run_prediction_on_latest: true,
      });
      setIngestMsg(
        `Saved ${res.ingested_count} chronological reading(s) to ${selectedEngineId} (source=batch_import). ` +
        `Updated ML condition: ${res.latest_prediction?.condition} (${res.latest_prediction?.predicted_fault_category}).`
      );
      setBatchJson('');
      setFileValidation(null);
      setValidatedRows([]);
      setShowBatchBox(false);
      await refresh();
      if (onDataMutated) onDataMutated();
    } catch (e) {
      setError(`Ingest error: ${e.message}`);
    } finally {
      setIngesting(false);
    }
  }

  const subsystemMap = {};
  (twin?.subsystems || []).forEach((s) => {
    subsystemMap[s.subsystem_id] = s;
  });

  function subColor(status) {
    const st = String(status || '').toLowerCase();
    if (st === 'normal') return '#10b981';
    if (st === 'watch') return '#f59e0b';
    if (st === 'abnormal') return '#ef4444';
    return '#64748b';
  }

  const readings = streamData.readings || [];
  const audit = streamData.stream_audit || twin?.stream_audit;

  return (
    <div className="stack-md">
      {/* Top Bar & Honest Limitations (Section 6.5) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">
              <Cpu size={16} color="#22d3ee" />
              Digital Twin &amp; Telemetry Stream — <span className="mono">{selectedEngineId}</span>
            </h2>
            <p className="section-sub">
              Software-based Digital Twin built strictly from stored readings and V2 physics-residual diagnostics.
            </p>
          </div>
          <div className="row-gap">
            <button type="button" className="btn btn-sm" onClick={() => setShowBatchBox((v) => !v)}>
              <Upload size={14} /> Import Telemetry Batch
            </button>
            <button type="button" className="btn btn-sm" onClick={refresh} disabled={loading}>
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </div>

        <div className="alert alert-info" style={{ marginBottom: showBatchBox || ingestMsg || error ? 10 : 0 }}>
          <Info size={16} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Digital Twin Scope &amp; Limitations:</strong> Virtual representation calculated from{' '}
            <code>{selectedEngineId}</code>&apos;s stored 17-signal telemetry and physics residuals. Not connected to
            live ECU/CAN-bus hardware; 7 non-dataset channels (OilPrs, OilTemp, FuelFlow, CHT, Vibration, BatteryVoltage,
            AlternatorCurrent) are excluded rather than fabricated.
          </div>
        </div>

        {showBatchBox && (
          <div className="card-alt" style={{ marginTop: 10 }}>
            <div className="row-between" style={{ marginBottom: 8 }}>
              <div style={{ fontSize: 12.5, fontWeight: 600 }}>
                Import Chronological Telemetry (CSV or JSON) into {selectedEngineId}
              </div>
              <label className="btn btn-sm" style={{ cursor: 'pointer', margin: 0 }}>
                <FileUp size={13} /> Pick .CSV / .JSON File
                <input
                  type="file"
                  accept=".csv,.json,text/csv,application/json"
                  style={{ display: 'none' }}
                  onChange={handleFileUpload}
                />
              </label>
            </div>

            <textarea
              className="textarea mono"
              rows={4}
              placeholder='Paste JSON array of 17-signal objects or CSV rows (with 17-signal header)...'
              value={batchJson}
              onChange={(e) => handleTextChange(e.target.value)}
            />

            {fileValidation && (
              <div
                style={{
                  marginTop: 8,
                  padding: '8px 12px',
                  borderRadius: 6,
                  border: `1px solid ${fileValidation.valid ? '#059669' : '#dc2626'}`,
                  background: fileValidation.valid ? 'rgba(5, 150, 105, 0.1)' : 'rgba(220, 38, 38, 0.1)',
                  fontSize: 12,
                }}
              >
                <div className="row-gap" style={{ fontWeight: 600, color: fileValidation.valid ? '#34d399' : '#f87171' }}>
                  {fileValidation.valid ? (
                    <>
                      <CheckCircle2 size={14} /> Ready to Ingest: {fileValidation.count} valid sequential reading(s)
                    </>
                  ) : (
                    <>
                      <AlertCircle size={14} /> Validation Warning ({fileValidation.issues.length} issue(s) detected)
                    </>
                  )}
                </div>
                {!fileValidation.valid && (
                  <div style={{ marginTop: 4, color: '#fca5a5' }}>
                    {fileValidation.issues.slice(0, 3).map((iss, i) => (
                      <div key={i}>• {iss}</div>
                    ))}
                    {fileValidation.issues.length > 3 && (
                      <div>...and {fileValidation.issues.length - 3} more row(s)</div>
                    )}
                  </div>
                )}
              </div>
            )}

            <div className="row-gap" style={{ marginTop: 10 }}>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                disabled={ingesting || !validatedRows.length}
                onClick={handleBatchIngest}
              >
                {ingesting ? 'Saving Telemetry...' : `Save ${validatedRows.length || 0} Reading(s) & Update Twin`}
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setShowBatchBox(false);
                  setBatchJson('');
                  setFileValidation(null);
                  setValidatedRows([]);
                }}
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {ingestMsg && (
          <div className="alert alert-success" style={{ marginTop: 10 }}>
            <Radio size={15} style={{ flexShrink: 0, marginTop: 2 }} />
            <div>{ingestMsg}</div>
          </div>
        )}
        {error && (
          <div className="alert alert-danger" style={{ marginTop: 10 }}>
            <AlertTriangle size={15} />
            <div>{error}</div>
          </div>
        )}
      </div>

      {twin && !twin.has_telemetry && (
        <div className="card">
          <div className="alert alert-warn">
            <div>
              <strong>No telemetry stored for {selectedEngineId} yet.</strong> Submit readings from{' '}
              <strong>Diagnostic Workbench</strong> (with save enabled) or use <strong>Import Telemetry Batch</strong>{' '}
              above.
            </div>
          </div>
        </div>
      )}

      {twin && twin.has_telemetry && (
        <>
          {/* 6.1 Overall Engine Status & 6.2 Operating Point */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Overall Condition &amp; Prob</div>
              <div className="row-gap" style={{ marginTop: 4 }}>
                <span className={statusBadgeClass(twin.current_ml_state?.condition)}>
                  {twin.current_ml_state?.condition}
                </span>
                <span className="mono" style={{ fontSize: 15, fontWeight: 700 }}>
                  {(twin.current_ml_state?.fault_probability * 100).toFixed(1)}% P(Fault)
                </span>
              </div>
              <div className="kpi-note mono">{twin.current_ml_state?.predicted_fault_category}</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Digital Twin Health Index</div>
              <div className="kpi-value mono">{twin.overall_health_index} / 100</div>
              <div className="kpi-note">Composite residual index (not fault prob)</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Maintenance Priority</div>
              <div className="kpi-value">
                <span className={priorityBadgeClass(twin.current_ml_state?.priority)}>
                  {twin.current_ml_state?.priority}
                </span>
              </div>
              <div className="kpi-note mono">
                Timestamp: {formatTsMs(twin.last_recorded_at)} · {twin.last_source}
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                <span>Latest Operating Point</span>
                <span className="badge badge-info" style={{ fontSize: 10 }}>
                  {twin.last_input_mode === 'physical_measurement' ? 'Physical Mode' : 'Z-Score Mode'}
                </span>
              </div>
              {(() => {
                const rpmVal = Number(twin.operating_point?.EngRPM ?? 0);
                const isPhysMode = twin.last_input_mode === 'physical_measurement' || Math.abs(rpmVal) > 50;
                if (isPhysMode && (twin.operating_point_physical || Math.abs(rpmVal) > 50)) {
                  const p = twin.operating_point_physical || twin.operating_point;
                  return (
                    <>
                      <div className="kpi-value mono" style={{ fontSize: 13 }}>
                        {p?.EngRPM ?? '—'} RPM · {p?.EngTq ?? '—'} Nm
                      </div>
                      <div className="kpi-note mono">
                        MAP {p?.MAP ?? '—'} kPa · MAF {p?.MAF ?? '—'} g/s
                        {twin.operating_point_physical && twin.operating_point ? ` (model z: ${twin.operating_point?.EngRPM}σ, ${twin.operating_point?.MAF}σ)` : ''}
                      </div>
                    </>
                  );
                }
                return (
                  <>
                    <div className="kpi-value mono" style={{ fontSize: 13 }}>
                      RPM {twin.operating_point?.EngRPM}σ · Tq {twin.operating_point?.EngTq}σ
                    </div>
                    <div className="kpi-note mono">
                      Standardized Z-Score (μ≈0, σ≈1) · MAP {twin.operating_point?.MAP}σ · MAF {twin.operating_point?.MAF}σ
                    </div>
                  </>
                );
              })()}
            </div>
          </div>

          {/* 6.3 Engine Subsystem Topology (4 Groups) */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Diesel Engine Air-Path &amp; EGR Subsystem Topology</h3>
                <p className="section-sub">
                  Each subsystem&apos;s status (Normal / Watch / Abnormal) comes strictly from its own sensor residuals and
                  thresholds.
                </p>
              </div>
            </div>

            <svg viewBox="0 0 920 215" style={{ width: '100%', height: 'auto', display: 'block' }}>
              <defs>
                <marker id="arrowCyanDT" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
                </marker>
              </defs>

              <line x1="220" y1="88" x2="262" y2="88" stroke="#38bdf8" strokeWidth="2.5" markerEnd="url(#arrowCyanDT)" />
              <line x1="462" y1="88" x2="504" y2="88" stroke="#38bdf8" strokeWidth="2.5" markerEnd="url(#arrowCyanDT)" />
              <line x1="704" y1="88" x2="742" y2="88" stroke="#38bdf8" strokeWidth="2.5" markerEnd="url(#arrowCyanDT)" />
              <path d="M 790 132 L 790 185 L 362 185 L 362 132" fill="none" stroke="#f59e0b" strokeWidth="2" strokeDasharray="5 4" markerEnd="url(#arrowCyanDT)" />
              <text x="576" y="177" fill="#fbbf24" fontSize="11" textAnchor="middle" fontFamily="JetBrains Mono">
                EGR Recirculation Loop (TempEGR · TempCoEGR · PrsEGR · EGR_pos)
              </text>

              {[
                { id: 'intake_maf_subsystem', x: 20, label: '1. Air Intake & MAF' },
                { id: 'boost_map_subsystem', x: 264, label: '2. Turbo & Boost (MAP)' },
                { id: 'egr_subsystem', x: 506, label: '3. EGR Valve & Cooler' },
                { id: 'exhaust_subsystem', x: 744, label: '4. Exhaust & Emissions' },
              ].map((node) => {
                const sub = subsystemMap[node.id];
                const col = subColor(sub?.status);
                const w = node.id === 'exhaust_subsystem' ? 156 : 198;
                return (
                  <g key={node.id}>
                    <rect x={node.x} y="32" width={w} height="98" rx="10" fill="#0d1422" stroke={col} strokeWidth="2.2" />
                    <text x={node.x + 12} y="56" fill="#e2e8f0" fontSize="12.5" fontWeight="700">
                      {node.label}
                    </text>
                    <text x={node.x + 12} y="84" fill={col} fontSize="22" fontWeight="700" fontFamily="JetBrains Mono">
                      {sub ? `${sub.health_score}` : '--'}
                    </text>
                    <text x={node.x + 74} y="84" fill="#94a3b8" fontSize="11" fontFamily="JetBrains Mono">
                      / 100
                    </text>
                    <text x={node.x + 12} y="110" fill="#cbd5e1" fontSize="11" fontFamily="JetBrains Mono">
                      {sub ? `${sub.status} · RMS ${sub.residual_rms_z}z` : 'No data'}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {/* 6.4 Subsystem Sensor Evidence Tables */}
          <div className="grid-2">
            {(twin.subsystems || []).map((sub) => (
              <div key={sub.subsystem_id} className="card">
                <div className="card-header">
                  <div>
                    <h3 className="card-title">{sub.name}</h3>
                    <p className="section-sub mono">
                      Health Score: {sub.health_score}/100 · RMS Residual: {sub.residual_rms_z}z
                    </p>
                  </div>
                  <span className={statusBadgeClass(sub.status)}>{sub.status}</span>
                </div>

                <div className="progress-track" style={{ marginBottom: 10 }}>
                  <div
                    className="progress-fill"
                    style={{ width: `${sub.health_score}%`, background: subColor(sub.status) }}
                  />
                </div>

                <div className="table-wrap">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Sensor</th>
                        <th>{twin.last_input_mode === 'physical_measurement' ? 'Physical Reading (Model z)' : 'Model Input (z / EGR%)'}</th>
                        <th>XS Res (z)</th>
                        <th>OP Res (z)</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(sub.sensors || {}).map(([sig, sv]) => {
                        const isPhys = twin.last_input_mode === 'physical_measurement' && twin.last_raw_inputs?.[sig] != null;
                        const physVal = isPhys ? Number(twin.last_raw_inputs[sig]) : null;
                        const zDisplay = sig === 'EGR_position_desired'
                          ? `${Number(sv.value).toFixed(2)} % (0–75)`
                          : `${Number(sv.value).toFixed(3)} σ`;
                        return (
                          <tr key={sig}>
                            <td className="mono">{sig}</td>
                            <td className="mono">
                              {isPhys ? (
                                <span>
                                  {physVal.toFixed(2)} {PHYS_UNITS[sig] || ''}{' '}
                                  <span style={{ color: '#94a3b8', fontSize: 11 }}>({zDisplay})</span>
                                </span>
                              ) : (
                                zDisplay
                              )}
                            </td>
                            <td className="mono">{sv.xs_residual_z >= 0 ? `+${sv.xs_residual_z}` : sv.xs_residual_z}</td>
                            <td className="mono">{sv.op_residual_z >= 0 ? `+${sv.op_residual_z}` : sv.op_residual_z}</td>
                            <td>
                              <span className={statusBadgeClass(sv.status)}>{sv.status}</span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </div>

          {/* 6.4 Unavailable Physical Channels Notice */}
          <div className="card-alt" style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: '#cbd5e1', marginBottom: 4 }}>
              7 Unavailable Telemetry Channels (Excluded from 17-Signal Diesel Twin Architecture)
            </div>
            <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 10px 0' }}>
              AutoGuard AI V2 operates strictly on the 17 verified intake, boost, EGR, and exhaust sensors. The following physical engine channels are not instrumented on this test bench and are never fabricated:
            </p>
            <div className="row-gap" style={{ flexWrap: 'wrap' }}>
              {(twin.unavailable_channels || [
                { name: 'OilPrs', label: 'Engine Oil Pressure' },
                { name: 'OilTemp', label: 'Engine Oil Temperature' },
                { name: 'FuelFlow', label: 'Direct Fuel Flow Rate' },
                { name: 'CHT', label: 'Cylinder Head Temperature' },
                { name: 'Vibration', label: 'Block Vibration Accelerometer' },
                { name: 'BatteryVoltage', label: 'Battery Voltage' },
                { name: 'AlternatorCurrent', label: 'Alternator Current' },
              ]).map((ch) => (
                <span key={ch.name} className="badge badge-muted mono" title={ch.status || 'Hardware Channel Unavailable (Not Monitored)'}>
                  {ch.name}: {ch.label || 'Unavailable'}
                </span>
              ))}
            </div>
          </div>
        </>
      )}

      {/* 7. Telemetry Stream & Provenance Audit */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              Telemetry Stream — {selectedEngineId} ({readings.length} shown / {streamData.total_stored} stored)
            </h3>
            <p className="section-sub">
              {audit?.monitoring_mode || 'Stored / Manual Telemetry Monitoring'}
            </p>
          </div>
        </div>

        {audit && (
          <div className="card-alt" style={{ marginBottom: 12 }}>
            <div className="row-between" style={{ marginBottom: audit.warnings?.length ? 6 : 0 }}>
              <div className="row-gap">
                <span style={{ fontSize: 12, fontWeight: 600 }}>Source Audit:</span>
                {Object.entries(audit.source_breakdown || {}).map(([src, cnt]) => (
                  <span key={src} className="badge badge-info mono">
                    {src}: {cnt}
                  </span>
                ))}
                {audit.duplicate_consecutive_vectors > 0 && (
                  <span className="badge badge-watch mono">
                    {audit.duplicate_consecutive_vectors} consecutive duplicate(s)
                  </span>
                )}
              </div>
              <span className="badge badge-muted">Hardware ECU Connected: False</span>
            </div>
            {(audit.warnings || []).map((w, idx) => (
              <div key={idx} style={{ fontSize: 12, color: '#fde68a', marginTop: 4 }}>
                Audit Note: {w}
              </div>
            ))}
          </div>
        )}

        {readings.length === 0 ? (
          <p style={{ color: '#94a3b8', margin: 0 }}>No readings recorded for {selectedEngineId}.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Timestamp (UTC)</th>
                  <th>Source</th>
                  <th>Input Mode</th>
                  <th>EngRPM</th>
                  <th>EngTq</th>
                  <th>MAF</th>
                  <th>MAP</th>
                  <th>TempEGR</th>
                  <th>ExTemp</th>
                  <th>PrsEGR</th>
                  <th>O2concEx</th>
                </tr>
              </thead>
              <tbody>
                {[...readings].reverse().map((r) => {
                  const isPhys = r.input_mode === 'physical_measurement';
                  const fmtCell = (sig) => {
                    const phys = r.raw_inputs?.[sig];
                    const z = r.signals?.[sig];
                    if (isPhys && phys != null && Number.isFinite(Number(phys))) {
                      return (
                        <div>
                          <span>{Number(phys).toFixed(1)} {PHYS_UNITS[sig]}</span>
                          <div style={{ fontSize: 10, color: '#94a3b8' }}>z={Number(z ?? 0).toFixed(2)}σ</div>
                        </div>
                      );
                    }
                    return `${Number(z ?? 0).toFixed(3)} σ`;
                  };
                  return (
                    <tr key={r.id}>
                      <td className="mono">#{r.id}</td>
                      <td className="mono">{formatTsMs(r.recorded_at)}</td>
                      <td>
                        <span className="badge badge-muted mono">{r.source}</span>
                      </td>
                      <td>
                        <span className={`badge ${isPhys ? 'badge-info' : 'badge-muted'} mono`} style={{ fontSize: 10 }}>
                          {isPhys ? 'Physical' : 'Z-Score'}
                        </span>
                      </td>
                      <td className="mono">{fmtCell('EngRPM')}</td>
                      <td className="mono">{fmtCell('EngTq')}</td>
                      <td className="mono">{fmtCell('MAF')}</td>
                      <td className="mono">{fmtCell('MAP')}</td>
                      <td className="mono">{fmtCell('TempEGR')}</td>
                      <td className="mono">{fmtCell('ExTemp')}</td>
                      <td className="mono">{fmtCell('PrsEGR')}</td>
                      <td className="mono">{fmtCell('O2concEx')}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 8. Interactive 3D Diesel Engine Digital Twin — FINAL SECTION */}
      <Engine3DView
        twin={twin}
        streamData={streamData}
        selectedEngineId={selectedEngineId}
        inputMode={twin?.last_input_mode}
        isSimulated={Boolean(twin?.is_simulated || streamData?.stream_audit?.monitoring_mode?.includes('Simulated'))}
      />
    </div>
  );
}
