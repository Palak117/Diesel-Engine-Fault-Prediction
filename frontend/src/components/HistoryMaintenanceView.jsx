import React, { useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  ClipboardList,
  Database,
  Eye,
  FlaskConical,
  History,
  RefreshCw,
  Save,
  ShieldAlert,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import {
  ProbabilityBars,
  ResidualBars,
  priorityBadgeClass,
  statusBadgeClass,
  EnginePredictionTrendChart,
  MaintenanceOverviewChart,
} from './Charts';

const ALL_17_SIGNALS = [
  'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
  'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
  'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx',
];

const BLANK_VERIFY_FORM = Object.fromEntries(ALL_17_SIGNALS.map((s) => [s, '']));

function formatTs(ts) {
  if (!ts) return '—';
  return String(ts).replace('T', ' ').slice(0, 23);
}

export function HistoryMaintenanceView({ selectedEngineId, refreshTick, onDataMutated, isActive }) {
  const [maintStatusFilter, setMaintStatusFilter] = useState('');
  const [maintPrioFilter, setMaintPrioFilter] = useState('');
  const [condFilter, setCondFilter] = useState('');

  const [maintenanceRows, setMaintenanceRows] = useState([]);
  const [maintTotal, setMaintTotal] = useState(0);
  const [predictionRows, setPredictionRows] = useState([]);
  const [predTotal, setPredTotal] = useState(0);
  const [diagRuns, setDiagRuns] = useState([]);
  const [readingRows, setReadingRows] = useState([]);

  // 5-record batch pagination states with independent View More (5 additional) controls
  const [maintVisibleCount, setMaintVisibleCount] = useState(5);
  const [predVisibleCount, setPredVisibleCount] = useState(5);
  const [diagVisibleCount, setDiagVisibleCount] = useState(5);
  const [readingVisibleCount, setReadingVisibleCount] = useState(5);

  const [draftEdits, setDraftEdits] = useState({});
  const [savingId, setSavingId] = useState(null);
  const [verifyingTicketId, setVerifyingTicketId] = useState(null);
  const [verifyInputMode, setVerifyInputMode] = useState('standardized_zscore');
  const [verifyForm, setVerifyForm] = useState({ ...BLANK_VERIFY_FORM });
  const [verifyNotes, setVerifyNotes] = useState('');
  const [verifyStatus, setVerifyStatus] = useState('Resolved');
  const [verifyJson, setVerifyJson] = useState('');
  const [submittingVerify, setSubmittingVerify] = useState(false);

  const [detailPred, setDetailPred] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function loadEngineHistories() {
    if (!selectedEngineId) return;
    setLoading(true);
    setError('');
    try {
      const [mRes, pRes, dRes, sRes] = await Promise.all([
        api.listMaintenance({
          engine_id: selectedEngineId,
          status: maintStatusFilter,
          priority: maintPrioFilter,
          limit: 50,
        }),
        api.listPredictionHistory({
          engine_id: selectedEngineId,
          condition: condFilter,
          limit: 50,
        }),
        api.listSensorDiagnosticHistory({
          engine_id: selectedEngineId,
          limit: 20,
        }),
        api.getMonitoringStream(selectedEngineId, 30),
      ]);
      setMaintenanceRows(mRes.items || []);
      setMaintTotal(mRes.total || 0);
      setPredictionRows(pRes.items || []);
      setPredTotal(pRes.total || 0);
      setDiagRuns(dRes.items || []);
      setReadingRows([...(sRes.readings || [])].reverse());

      const drafts = {};
      (mRes.items || []).forEach((item) => {
        drafts[item.id] = {
          status: item.status,
          technician_notes: item.technician_notes || '',
        };
      });
      setDraftEdits(drafts);
    } catch (e) {
      setError(e.message || 'Failed to load engine history.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setDetailPred(null);
    loadEngineHistories();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEngineId, maintStatusFilter, maintPrioFilter, condFilter, refreshTick, isActive]);

  async function saveTicketUpdate(recordId) {
    const draft = draftEdits[recordId];
    if (!draft) return;
    const rec = maintenanceRecords.find((r) => r.id === recordId);
    if (draft.status === 'Resolved' && rec?.verification_status !== 'Verified Restored') {
      setError(
        "Cannot mark work order Resolved without passing post-repair verification. Click 'Verify Repair & Retest' below to submit fresh post-repair telemetry."
      );
      return;
    }
    setSavingId(recordId);
    setError('');
    try {
      await api.updateMaintenance(recordId, draft);
      await loadEngineHistories();
      if (onDataMutated) onDataMutated();
    } catch (e) {
      setError(e.message || 'Failed to update maintenance work order.');
    } finally {
      setSavingId(null);
    }
  }

  function openVerifyDrawer(rec) {
    if (verifyingTicketId === rec.id) {
      setVerifyingTicketId(null);
      return;
    }
    setVerifyingTicketId(rec.id);
    setVerifyInputMode('standardized_zscore');
    setVerifyForm({ ...BLANK_VERIFY_FORM });
    setVerifyNotes(draftEdits[rec.id]?.technician_notes || rec.technician_notes || '');
    setVerifyStatus('Resolved');
    setVerifyJson('');
    setError('');
  }

  function applyVerifyJson() {
    try {
      const parsed = JSON.parse(verifyJson);
      const obj = Array.isArray(parsed) ? parsed[parsed.length - 1] : parsed;
      if (!obj || typeof obj !== 'object') {
        throw new Error('Expected JSON object of 17 sensor readings.');
      }
      const next = { ...BLANK_VERIFY_FORM };
      ALL_17_SIGNALS.forEach((sig) => {
        if (obj[sig] !== undefined && obj[sig] !== null && obj[sig] !== '') {
          next[sig] = String(obj[sig]);
        }
      });
      setVerifyForm(next);
      setError('');
    } catch (e) {
      setError(`Verification JSON error: ${e.message}`);
    }
  }

  async function submitPostMaintenanceVerification(recordId) {
    setSubmittingVerify(true);
    setError('');
    try {
      const readingPayload = {};
      const missing = [];
      ALL_17_SIGNALS.forEach((sig) => {
        const raw = String(verifyForm[sig] ?? '').trim();
        if (raw === '') {
          missing.push(sig);
        } else {
          const val = Number(raw);
          if (!Number.isFinite(val)) {
            throw new Error(`Signal '${sig}' must be a finite numeric value.`);
          }
          readingPayload[sig] = val;
        }
      });
      if (missing.length > 0) {
        throw new Error(
          `Fresh post-maintenance verification requires all 17 supported readings (missing: ${missing.slice(0, 5).join(', ')}${missing.length > 5 ? '...' : ''}).`
        );
      }
      await api.verifyMaintenance(recordId, {
        input_mode: verifyInputMode,
        reading: {
          ...readingPayload,
          input_mode: verifyInputMode,
        },
        technician_repair_notes: verifyNotes,
        status: verifyStatus,
      });
      setVerifyingTicketId(null);
      await loadEngineHistories();
      if (onDataMutated) onDataMutated();
    } catch (e) {
      setError(e.message || 'Post-maintenance verification failed.');
    } finally {
      setSubmittingVerify(false);
    }
  }

  async function openPredDetail(id) {
    try {
      const d = await api.getPredictionDetail(id);
      setDetailPred(d);
    } catch (e) {
      setError(e.message || 'Failed to load prediction details.');
    }
  }

  useEffect(() => {
    setMaintVisibleCount(5);
    setPredVisibleCount(5);
    setDiagVisibleCount(5);
    setReadingVisibleCount(5);
  }, [selectedEngineId]);

  const latestPred = predictionRows.length > 0 ? predictionRows[0] : null;
  const olderPreds = predictionRows.length > 1 ? predictionRows.slice(1) : [];

  const visibleMaintRows = maintenanceRows.slice(0, maintVisibleCount);
  const visibleOlderPreds = olderPreds.slice(0, predVisibleCount);
  const visibleDiagRuns = diagRuns.slice(0, diagVisibleCount);
  const visibleReadingRows = readingRows.slice(0, readingVisibleCount);

  return (
    <div className="stack-md">
      {/* Header Bar */}
      <div className="card">
        <div className="row-between">
          <div>
            <h2 className="card-title">
              <History size={16} color="#22d3ee" />
              Engine-Specific History &amp; Maintenance — <span className="mono">{selectedEngineId}</span>
            </h2>
            <p className="section-sub">
              Strictly isolated to <strong>{selectedEngineId}</strong>: latest ML outcome, work orders, sensor
              diagnostic runs, and reading history.
            </p>
          </div>
          <button type="button" className="btn btn-sm" onClick={loadEngineHistories} disabled={loading}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
        {error && (
          <div className="alert alert-danger" style={{ marginTop: 10 }}>
            <div>{error}</div>
          </div>
        )}
      </div>

      {/* Latest Saved Result vs Historical Records (Section 8 & 10) */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Latest Saved Engine Prediction ({selectedEngineId})</h3>
          {latestPred && (
            <div className="row-gap">
              <span className={statusBadgeClass(latestPred.condition)}>{latestPred.condition}</span>
              <span className={priorityBadgeClass(latestPred.priority)}>{latestPred.priority} Priority</span>
            </div>
          )}
        </div>
        {!latestPred ? (
          <p style={{ margin: 0, color: '#94a3b8' }}>No saved predictions exist for {selectedEngineId} yet.</p>
        ) : (
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Prediction ID &amp; Time</div>
              <div className="kpi-value mono">#{latestPred.id}</div>
              <div className="kpi-note mono">{formatTs(latestPred.created_at)}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Predicted Fault Category</div>
              <div className="kpi-value mono" style={{ fontSize: 15 }}>
                {latestPred.predicted_fault_category}
              </div>
              <div className="kpi-note">
                Category prob: {(latestPred.multiclass_confidence * 100).toFixed(1)}%
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Binary Fault Probability</div>
              <div className="kpi-value mono">{(latestPred.fault_probability * 100).toFixed(1)}%</div>
              <div className="kpi-note">Context: {latestPred.temporal_context_rows} rows</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Physics Residual L2</div>
              <div className="kpi-value mono">{latestPred.health_residual_norm}</div>
              <div className="kpi-note">
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ marginTop: 4 }}
                  onClick={() => openPredDetail(latestPred.id)}
                >
                  <Eye size={12} /> Inspect Latest Details
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Engine Prediction Trend & Maintenance Visual Overview */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <Activity size={16} color="#22d3ee" />
                Prediction Trend Timeline — {selectedEngineId}
              </h3>
              <p className="section-sub">
                Chronological timeline of model fault probability vs 0.45 decision threshold.
              </p>
            </div>
          </div>
          <EnginePredictionTrendChart predictions={predictionRows} maxPoints={25} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <ClipboardList size={16} color="#f59e0b" />
                Work Order Distribution — {selectedEngineId}
              </h3>
              <p className="section-sub">
                Current breakdown of active, in-progress, and verified resolved tickets.
              </p>
            </div>
          </div>
          <MaintenanceOverviewChart records={maintenanceRows} />
        </div>
      </div>

      {/* Maintenance Work Orders */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <ClipboardList size={16} color="#f59e0b" />
              Maintenance Work Orders for {selectedEngineId} ({maintTotal})
            </h3>
            <p className="section-sub">Update work order status and save technician notes directly to SQLite.</p>
          </div>

          <div className="row-gap">
            <select
              className="select select-inline"
              value={maintStatusFilter}
              onChange={(e) => setMaintStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="Open">Open</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
              <option value="Dismissed">Dismissed</option>
            </select>
            <select
              className="select select-inline"
              value={maintPrioFilter}
              onChange={(e) => setMaintPrioFilter(e.target.value)}
            >
              <option value="">All Priorities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
        </div>

        {maintenanceRows.length === 0 ? (
          <p style={{ color: '#94a3b8', margin: 0 }}>
            No maintenance records found for {selectedEngineId}.
          </p>
        ) : (
          <div>
            <div className="stack-sm">
              {visibleMaintRows.map((rec) => {
              const draft = draftEdits[rec.id] || {
                status: rec.status,
                technician_notes: rec.technician_notes || '',
              };
              return (
                <div key={rec.id} className="card-alt">
                  <div className="row-between" style={{ marginBottom: 6 }}>
                    <div className="row-gap">
                      <strong className="mono">Work Order #{rec.id}</strong>
                      <span className="mono">{rec.fault_category}</span>
                      <span className={priorityBadgeClass(rec.priority)}>{rec.priority}</span>
                      <span className={statusBadgeClass(rec.status)}>{rec.status}</span>
                      <span
                        className={
                          rec.verification_status === 'Verified Restored'
                            ? 'badge badge-healthy'
                            : rec.verification_status?.includes('Failed')
                            ? 'badge badge-danger'
                            : 'badge badge-muted'
                        }
                      >
                        {rec.verification_status || 'Unverified'}
                      </span>
                    </div>
                    <span className="mono" style={{ fontSize: 11.5, color: '#94a3b8' }}>
                      Created: {formatTs(rec.created_at)} · Updated: {formatTs(rec.updated_at)}
                    </span>
                  </div>

                  <p style={{ margin: '0 0 6px', fontSize: 12.5 }}>
                    <strong>Inspection:</strong> {rec.recommended_inspection}
                  </p>
                  <p style={{ margin: '0 0 8px', fontSize: 12, color: '#94a3b8' }}>{rec.explanation}</p>

                  <div className="row-gap">
                    <select
                      className="select"
                      style={{ width: 145 }}
                      aria-label={`Status for work order ${rec.id}`}
                      value={draft.status}
                      onChange={(e) =>
                        setDraftEdits((prev) => ({
                          ...prev,
                          [rec.id]: { ...draft, status: e.target.value },
                        }))
                      }
                    >
                      <option value="Open">Open</option>
                      <option value="In Progress">In Progress</option>
                      <option value="Resolved" disabled={rec.verification_status !== 'Verified Restored'}>
                        Resolved {rec.verification_status !== 'Verified Restored' ? '(Requires Retest)' : ''}
                      </option>
                      <option value="Dismissed">Dismissed</option>
                    </select>
                    <input
                      type="text"
                      className="input"
                      style={{ flex: 1, minWidth: 220 }}
                      placeholder="Enter technician inspection notes..."
                      value={draft.technician_notes}
                      onChange={(e) =>
                        setDraftEdits((prev) => ({
                          ...prev,
                          [rec.id]: { ...draft, technician_notes: e.target.value },
                        }))
                      }
                    />
                    <button
                      type="button"
                      className="btn btn-sm btn-primary"
                      disabled={savingId === rec.id}
                      onClick={() => saveTicketUpdate(rec.id)}
                    >
                      <Save size={13} /> {savingId === rec.id ? 'Saving...' : 'Save Ticket'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => openVerifyDrawer(rec)}
                    >
                      <FlaskConical size={13} />{' '}
                      {verifyingTicketId === rec.id ? 'Close Retest' : 'Verify Repair & Retest'}
                    </button>
                  </div>

                  {/* Interactive Post-Maintenance Verification Workbench */}
                  {verifyingTicketId === rec.id && (
                    <div
                      className="card"
                      style={{ marginTop: 12, borderColor: 'rgba(34, 211, 238, 0.4)', background: '#0b1220' }}
                    >
                      <div className="row-between" style={{ marginBottom: 8 }}>
                        <strong style={{ fontSize: 13 }}>
                          Post-Maintenance Verification Retest — Work Order #{rec.id} ({rec.engine_id})
                        </strong>
                        <span className="badge badge-info">Requires Fresh Post-Repair Telemetry</span>
                      </div>
                      <p className="section-sub" style={{ marginBottom: 10 }}>
                        Closing a work order never changes engine health automatically. Record the actual inspection/repair performed and submit fresh post-repair readings to verify restoration via ML &amp; physics residuals.
                      </p>

                      <div className="grid-2" style={{ marginBottom: 10 }}>
                        <div>
                          <label style={{ fontSize: 11.5, color: '#94a3b8' }}>
                            Actual Inspection / Repair Performed
                          </label>
                          <input
                            type="text"
                            className="input"
                            placeholder="e.g., Tightened boost hose clamp & cleaned soot from MAP port..."
                            value={verifyNotes}
                            onChange={(e) => setVerifyNotes(e.target.value)}
                          />
                        </div>
                        <div>
                          <label style={{ fontSize: 11.5, color: '#94a3b8' }}>
                            Updated Ticket Status
                          </label>
                          <select
                            className="select"
                            value={verifyStatus}
                            onChange={(e) => setVerifyStatus(e.target.value)}
                          >
                            <option value="Resolved">Resolved</option>
                            <option value="In Progress">In Progress</option>
                          </select>
                        </div>
                      </div>

                      <div className="row-between" style={{ marginBottom: 10, padding: '6px 10px', background: '#0f172a', borderRadius: 6 }}>
                        <span style={{ fontSize: 12, color: '#94a3b8' }}>Verification Input Scale:</span>
                        <div className="row-gap" style={{ gap: 14 }}>
                          <label style={{ fontSize: 12, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 5 }}>
                            <input
                              type="radio"
                              name={`verify-mode-${rec.id}`}
                              value="standardized_zscore"
                              checked={verifyInputMode === 'standardized_zscore'}
                              onChange={() => setVerifyInputMode('standardized_zscore')}
                            />
                            Standardized (z-score)
                          </label>
                          <label style={{ fontSize: 12, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 5 }}>
                            <input
                              type="radio"
                              name={`verify-mode-${rec.id}`}
                              value="physical_measurement"
                              checked={verifyInputMode === 'physical_measurement'}
                              onChange={() => setVerifyInputMode('physical_measurement')}
                            />
                            Physical Engineering Units
                          </label>
                        </div>
                      </div>

                      <div style={{ marginBottom: 10 }}>
                        <label style={{ fontSize: 11.5, color: '#94a3b8' }}>
                          Optional JSON Quick-Fill (17 fresh post-repair signals)
                        </label>
                        <div className="row-gap" style={{ marginTop: 4 }}>
                          <input
                            type="text"
                            className="input mono"
                            style={{ flex: 1 }}
                            placeholder='{"EngRPM": 0.19, "EngTq": 0.24, ...}'
                            value={verifyJson}
                            onChange={(e) => setVerifyJson(e.target.value)}
                          />
                          <button type="button" className="btn btn-sm" onClick={applyVerifyJson}>
                            Fill Inputs
                          </button>
                        </div>
                      </div>

                      <div
                        style={{
                          display: 'grid',
                          gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))',
                          gap: 6,
                          marginBottom: 12,
                        }}
                      >
                        {ALL_17_SIGNALS.map((sig) => (
                          <div key={sig}>
                            <label
                              htmlFor={`verify-${rec.id}-${sig}`}
                              className="mono"
                              style={{ fontSize: 10.5, color: '#94a3b8', display: 'block' }}
                            >
                              {sig}
                            </label>
                            <input
                              id={`verify-${rec.id}-${sig}`}
                              type="number"
                              step="any"
                              className="input mono"
                              style={{ padding: '4px 6px', fontSize: 12 }}
                              placeholder="Required"
                              value={verifyForm[sig]}
                              onChange={(e) =>
                                setVerifyForm((prev) => ({ ...prev, [sig]: e.target.value }))
                              }
                            />
                          </div>
                        ))}
                      </div>

                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={submittingVerify}
                        onClick={() => submitPostMaintenanceVerification(rec.id)}
                      >
                        {submittingVerify
                          ? 'Running Post-Maintenance ML Verification...'
                          : 'Submit Fresh Readings & Verify Repair'}
                      </button>
                    </div>
                  )}

                  {/* Persisted Before-and-After Comparison Card */}
                  {rec.verification_comparison?.verification_verdict && (
                    <div
                      className="card"
                      style={{
                        marginTop: 10,
                        borderColor:
                          rec.verification_comparison.verification_verdict === 'Verified Restored'
                            ? 'rgba(16, 185, 129, 0.45)'
                            : 'rgba(239, 68, 68, 0.45)',
                        background: '#0d1526',
                      }}
                    >
                      <div className="row-between" style={{ marginBottom: 8 }}>
                        <div className="row-gap">
                          {rec.verification_comparison.verification_verdict === 'Verified Restored' ? (
                            <CheckCircle2 size={16} color="#10b981" />
                          ) : (
                            <ShieldAlert size={16} color="#ef4444" />
                          )}
                          <strong style={{ fontSize: 13 }}>
                            Post-Maintenance Verification: {rec.verification_comparison.verification_verdict}
                          </strong>
                        </div>
                        <span className="mono" style={{ fontSize: 11, color: '#94a3b8' }}>
                          Verified: {formatTs(rec.verification_comparison.verified_at)}
                        </span>
                      </div>

                      <p style={{ margin: '0 0 10px', fontSize: 12.2, color: '#cbd5e1' }}>
                        {rec.verification_comparison.verdict_explanation}
                      </p>

                      <div className="grid-2" style={{ gap: 10 }}>
                        <div className="card-alt">
                          <div style={{ fontSize: 11.5, fontWeight: 700, color: '#94a3b8', marginBottom: 4 }}>
                            BEFORE REPAIR (Pred #{rec.verification_comparison.before_repair?.prediction_id || '—'})
                          </div>
                          <div className="mono" style={{ fontSize: 12 }}>
                            Condition:{' '}
                            <strong>{rec.verification_comparison.before_repair?.condition}</strong> · Category:{' '}
                            <strong>{rec.verification_comparison.before_repair?.fault_category}</strong>
                          </div>
                          <div className="mono" style={{ fontSize: 12, marginTop: 3, color: '#cbd5e1' }}>
                            P(Fault):{' '}
                            {rec.verification_comparison.before_repair?.fault_probability !== null
                              ? `${(rec.verification_comparison.before_repair.fault_probability * 100).toFixed(1)}%`
                              : '—'}{' '}
                            · Residual L2: {rec.verification_comparison.before_repair?.health_residual_norm ?? '—'}
                          </div>
                        </div>

                        <div className="card-alt">
                          <div style={{ fontSize: 11.5, fontWeight: 700, color: '#22d3ee', marginBottom: 4 }}>
                            AFTER REPAIR RETEST (Pred #{rec.verification_comparison.after_repair?.prediction_id || '—'})
                          </div>
                          <div className="mono" style={{ fontSize: 12 }}>
                            Condition:{' '}
                            <strong
                              style={{
                                color:
                                  rec.verification_comparison.after_repair?.condition === 'Healthy'
                                    ? '#34d399'
                                    : '#f87171',
                              }}
                            >
                              {rec.verification_comparison.after_repair?.condition}
                            </strong>{' '}
                            · Category: <strong>{rec.verification_comparison.after_repair?.fault_category}</strong>
                          </div>
                          <div className="mono" style={{ fontSize: 12, marginTop: 3, color: '#cbd5e1' }}>
                            P(Fault):{' '}
                            {(rec.verification_comparison.after_repair?.fault_probability * 100).toFixed(1)}% ·
                            Residual L2: {rec.verification_comparison.after_repair?.health_residual_norm}
                            {rec.verification_comparison.residual_norm_delta !== null &&
                              ` (Δ ${rec.verification_comparison.residual_norm_delta >= 0 ? '-' : '+'}${Math.abs(rec.verification_comparison.residual_norm_delta)})`}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
            </div>
            {maintenanceRows.length > 5 && (
              <div style={{ textAlign: 'center', marginTop: 12, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                {maintVisibleCount < maintenanceRows.length ? (
                  <button
                    type="button"
                    className="btn btn-sm btn-outline"
                    onClick={() => setMaintVisibleCount((c) => Math.min(maintenanceRows.length, c + 5))}
                  >
                    View More (5 additional of {maintenanceRows.length - maintVisibleCount} remaining)
                  </button>
                ) : (
                  <span className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                    All {maintenanceRows.length} work orders displayed
                  </span>
                )}
                {maintVisibleCount > 5 && (
                  <button
                    type="button"
                    className="btn btn-sm"
                    style={{ color: '#94a3b8' }}
                    onClick={() => setMaintVisibleCount(5)}
                  >
                    Collapse to 5
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Historical Predictions & Sensor Diagnostic Runs */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Prior Prediction History ({olderPreds.length} prior / {predTotal} total)</h3>
            </div>
            <select
              className="select select-inline"
              style={{ minWidth: 130 }}
              value={condFilter}
              onChange={(e) => setCondFilter(e.target.value)}
            >
              <option value="">All Conditions</option>
              <option value="Healthy">Healthy</option>
              <option value="Faulty">Faulty</option>
            </select>
          </div>
          {olderPreds.length === 0 ? (
            <p style={{ color: '#94a3b8', margin: 0 }}>
              {latestPred ? 'Only the latest prediction is recorded so far.' : 'No predictions yet.'}
            </p>
          ) : (
            <div>
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Timestamp</th>
                      <th>Condition</th>
                      <th>Category</th>
                      <th>Fault Prob</th>
                      <th>Detail</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleOlderPreds.map((p) => (
                      <tr key={p.id}>
                        <td className="mono">#{p.id}</td>
                        <td className="mono">{formatTs(p.created_at)}</td>
                        <td>
                          <span className={statusBadgeClass(p.condition)}>{p.condition}</span>
                        </td>
                        <td className="mono">{p.predicted_fault_category}</td>
                        <td className="mono">{(p.fault_probability * 100).toFixed(1)}%</td>
                        <td>
                          <button type="button" className="btn btn-sm" onClick={() => openPredDetail(p.id)}>
                            <Eye size={12} /> View
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {olderPreds.length > 5 && (
                <div style={{ textAlign: 'center', marginTop: 10, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                  {predVisibleCount < olderPreds.length ? (
                    <button
                      type="button"
                      className="btn btn-sm btn-outline"
                      onClick={() => setPredVisibleCount((c) => Math.min(olderPreds.length, c + 5))}
                    >
                      View More (5 additional of {olderPreds.length - predVisibleCount} remaining)
                    </button>
                  ) : (
                    <span className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                      All {olderPreds.length} prior predictions displayed
                    </span>
                  )}
                  {predVisibleCount > 5 && (
                    <button
                      type="button"
                      className="btn btn-sm"
                      style={{ color: '#94a3b8' }}
                      onClick={() => setPredVisibleCount(5)}
                    >
                      Collapse to 5
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Separate Partial/Sensor Diagnostic Runs History */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <Activity size={16} color="#22d3ee" />
              Sensor Diagnostic Runs ({diagRuns.length})
            </h3>
          </div>
          {diagRuns.length === 0 ? (
            <p style={{ color: '#94a3b8', margin: 0 }}>
              No standalone partial/sensor diagnostic checks logged for {selectedEngineId} yet.
            </p>
          ) : (
            <div>
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Run</th>
                      <th>Timestamp</th>
                      <th>Mode</th>
                      <th>Abn</th>
                      <th>Watch</th>
                      <th>Normal</th>
                      <th>Not Prov</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleDiagRuns.map((d) => (
                      <tr key={d.id}>
                        <td className="mono">#{d.id}</td>
                        <td className="mono">{formatTs(d.created_at)}</td>
                        <td className="mono">{d.mode}</td>
                        <td className="mono">{d.abnormal_sensor_count}</td>
                        <td className="mono">{d.watch_sensor_count}</td>
                        <td className="mono">{d.normal_sensor_count}</td>
                        <td className="mono">{d.not_provided_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {diagRuns.length > 5 && (
                <div style={{ textAlign: 'center', marginTop: 10, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                  {diagVisibleCount < diagRuns.length ? (
                    <button
                      type="button"
                      className="btn btn-sm btn-outline"
                      onClick={() => setDiagVisibleCount((c) => Math.min(diagRuns.length, c + 5))}
                    >
                      View More (5 additional of {diagRuns.length - diagVisibleCount} remaining)
                    </button>
                  ) : (
                    <span className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                      All {diagRuns.length} diagnostic runs displayed
                    </span>
                  )}
                  {diagVisibleCount > 5 && (
                    <button
                      type="button"
                      className="btn btn-sm"
                      style={{ color: '#94a3b8' }}
                      onClick={() => setDiagVisibleCount(5)}
                    >
                      Collapse to 5
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Sensor Readings History */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            <Database size={16} color="#22d3ee" />
            Stored Sensor Readings History · Tests: {Math.min(readingRows.length, 10)}/10 runs recorded ({selectedEngineId})
          </h3>
        </div>
        {readingRows.length === 0 ? (
          <p style={{ color: '#94a3b8', margin: 0 }}>No readings saved for {selectedEngineId}.</p>
        ) : (
          <div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Timestamp</th>
                    <th>Source</th>
                    <th>EngRPM</th>
                    <th>EngTq</th>
                    <th>MAF</th>
                    <th>MAP</th>
                    <th>TempEGR</th>
                    <th>ExTemp</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleReadingRows.map((r) => (
                    <tr key={r.id}>
                      <td className="mono">#{r.id}</td>
                      <td className="mono">{formatTs(r.recorded_at)}</td>
                      <td className="mono">{r.source}</td>
                      <td className="mono">{Number(r.signals?.EngRPM ?? 0).toFixed(3)}</td>
                      <td className="mono">{Number(r.signals?.EngTq ?? 0).toFixed(3)}</td>
                      <td className="mono">{Number(r.signals?.MAF ?? 0).toFixed(3)}</td>
                      <td className="mono">{Number(r.signals?.MAP ?? 0).toFixed(3)}</td>
                      <td className="mono">{Number(r.signals?.TempEGR ?? 0).toFixed(3)}</td>
                      <td className="mono">{Number(r.signals?.ExTemp ?? 0).toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {readingRows.length > 5 && (
              <div style={{ textAlign: 'center', marginTop: 10, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                {readingVisibleCount < readingRows.length ? (
                  <button
                    type="button"
                    className="btn btn-sm btn-outline"
                    onClick={() => setReadingVisibleCount((c) => Math.min(readingRows.length, c + 5))}
                  >
                    View More (5 additional of {readingRows.length - readingVisibleCount} remaining)
                  </button>
                ) : (
                  <span className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                    All {readingRows.length} readings displayed
                  </span>
                )}
                {readingVisibleCount > 5 && (
                  <button
                    type="button"
                    className="btn btn-sm"
                    style={{ color: '#94a3b8' }}
                    onClick={() => setReadingVisibleCount(5)}
                  >
                    Collapse to 5
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Prediction Detail Modal */}
      {detailPred && (
        <div className="modal-backdrop" onClick={() => setDetailPred(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="row-between" style={{ marginBottom: 12 }}>
              <h3 className="card-title">
                Prediction #{detailPred.id} — {detailPred.engine_id} ({detailPred.predicted_fault_category})
              </h3>
              <button type="button" className="btn btn-sm" onClick={() => setDetailPred(null)}>
                <X size={14} /> Close
              </button>
            </div>
            <div className="grid-2">
              <div className="card-alt">
                <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 8 }}>Class Probabilities</div>
                <ProbabilityBars
                  classProbabilities={detailPred.class_probabilities}
                  predictedCategory={detailPred.predicted_fault_category}
                />
              </div>
              <div className="card-alt">
                <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 8 }}>Top Physics Residuals</div>
                <ResidualBars residuals={detailPred.top_sensor_residuals_z} />
              </div>
            </div>
            {detailPred.sensor_diagnostics?.abnormal_sensors?.length > 0 && (
              <div className="card-alt" style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                  Persisted Abnormal Sensors ({detailPred.sensor_diagnostics.abnormal_sensors.length})
                </div>
                <ul className="bullet-list">
                  {detailPred.sensor_diagnostics.abnormal_sensors.map((a) => (
                    <li key={a.sensor_name}>
                      <strong className="mono">{a.sensor_name}</strong> ({a.maintenance_priority}): {a.explanation}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {detailPred.maintenance_record && (
              <div className="card-alt" style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
                  Linked Work Order #{detailPred.maintenance_record.id} ({detailPred.maintenance_record.status})
                </div>
                <p style={{ margin: 0, fontSize: 12.5 }}>{detailPred.maintenance_record.explanation}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
