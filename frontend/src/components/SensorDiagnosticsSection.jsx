import React, { useEffect, useMemo, useState } from 'react';
import { Activity, ChevronDown, ChevronRight } from 'lucide-react';
import { priorityBadgeClass, statusBadgeClass } from './Charts';

const ROLE_META = {
  primary_fault_driver: { label: 'Primary Fault Driver', cls: 'badge badge-abnormal' },
  secondary_correlated_deviation: { label: 'Secondary Correlated (Coupled)', cls: 'badge badge-purple' },
  coupled_downstream_effect: { label: 'Coupled Downstream Effect', cls: 'badge badge-purple' },
  secondary_correlated_shift: { label: 'Secondary Correlated Shift', cls: 'badge badge-purple' },
  independent_sensor_anomaly: { label: 'Independent Sensor Anomaly', cls: 'badge badge-abnormal' },
  isolated_sensor_anomaly: { label: 'Isolated Sensor Outlier', cls: 'badge badge-high' },
  watch_elevation: { label: 'Watch (> p95)', cls: 'badge badge-watch' },
  operating_reference_driver: { label: 'Operating Reference', cls: 'badge badge-info' },
  within_tolerance: { label: 'Within Tolerance', cls: 'badge badge-normal' },
  not_provided: { label: 'Not Provided', cls: 'badge badge-muted' },
  cannot_evaluate: { label: 'Cannot Evaluate', cls: 'badge badge-muted' },
};

const STATUS_ORDER = {
  Abnormal: 0,
  'Secondary Correlated Deviation': 1,
  Watch: 2,
  'Cannot Evaluate': 3,
  Normal: 4,
  'Not Provided': 5,
};

export function SensorDiagnosticsSection({
  diagnostics,
  partialMode = false,
  inputMode = 'standardized_zscore',
  rawInputs = null,
  physicalEvaluations = null,
  unitsConfig = null,
}) {
  const [expandedSensors, setExpandedSensors] = useState(() => new Set());
  const [statusFilter, setStatusFilter] = useState('ALL');

  const sensorStatuses = useMemo(() => {
    const raw = diagnostics?.sensor_statuses || [];
    return [...raw].sort((a, b) => {
      const oa = STATUS_ORDER[a.status] ?? 9;
      const ob = STATUS_ORDER[b.status] ?? 9;
      if (oa !== ob) return oa - ob;
      const za = Math.abs(
        a.measured_deviation?.cross_sensor_residual_z ??
        a.measured_deviation?.operating_point_residual_z ??
        0
      );
      const zb = Math.abs(
        b.measured_deviation?.cross_sensor_residual_z ??
        b.measured_deviation?.operating_point_residual_z ??
        0
      );
      return zb - za;
    });
  }, [diagnostics]);

  useEffect(() => {
    setExpandedSensors(new Set());
    setStatusFilter('ALL');
  }, [diagnostics]);

  if (!diagnostics || sensorStatuses.length === 0) return null;

  const counts = sensorStatuses.reduce((acc, s) => {
    acc[s.status] = (acc[s.status] || 0) + 1;
    return acc;
  }, {});

  const visibleList =
    statusFilter === 'ALL'
      ? sensorStatuses
      : sensorStatuses.filter((s) => s.status === statusFilter);

  function toggleSensor(name) {
    setExpandedSensors((prev) => {
      const next = new Set(prev);
      if (next.has(name)) {
        next.delete(name);
      } else {
        next.add(name);
      }
      return next;
    });
  }

  function expandAll() {
    setExpandedSensors(new Set(visibleList.map((s) => s.sensor_name)));
  }

  function collapseAll() {
    setExpandedSensors(new Set());
  }

  const isPhysical = inputMode === 'physical_measurement';

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Activity size={16} color="#22d3ee" />
            Individual Sensor Statuses ({sensorStatuses.length} Supported Signals)
          </h3>
          <p className="section-sub">
            {isPhysical
              ? 'Primary values in engineering units alongside converted model z-scores. Click any sensor row to inspect residuals, baseline, and actions.'
              : 'Click any sensor row to inspect its baseline, residuals, causes, and inspection actions.'}
            {partialMode ? ' (Partial evaluation using Operating-Point baselines only.)' : ''}
          </p>
        </div>

        <div className="row-gap" style={{ flexWrap: 'wrap' }}>
          <div className="row-gap">
            <button
              type="button"
              className="btn btn-sm"
              onClick={expandAll}
              title="Expand details for all visible sensors"
            >
              Expand All
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={collapseAll}
              title="Collapse all expanded sensors"
            >
              Collapse All
            </button>
          </div>

          <div className="row-gap" style={{ flexWrap: 'wrap' }}>
            {['Abnormal', 'Watch', 'Normal', 'Not Provided', 'Cannot Evaluate'].map((st) =>
              counts[st] ? (
                <button
                  key={st}
                  type="button"
                  className={`btn btn-sm ${statusFilter === st ? 'btn-primary' : ''}`}
                  onClick={() => setStatusFilter((cur) => (cur === st ? 'ALL' : st))}
                >
                  {st}: {counts[st]}
                </button>
              ) : null
            )}
            {statusFilter !== 'ALL' && (
              <button type="button" className="btn btn-sm" onClick={() => setStatusFilter('ALL')}>
                Show All
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="sensor-accordion-list">
        {visibleList.map((item) => {
          const sName = item.sensor_name;
          const isOpen = expandedSensors.has(sName);
          const base = item.expected_healthy_baseline || null;
          const dev = item.measured_deviation || null;
          const roleInfo = ROLE_META[item.role_in_diagnosis] || null;
          const xsZ = dev?.cross_sensor_residual_z;
          const opZ = dev?.operating_point_residual_z;
          const rawDelta = dev?.raw_delta_vs_xs_expected ?? dev?.raw_delta_vs_op_expected;
          const p95 = dev?.healthy_threshold_p95_z ?? dev?.healthy_op_threshold_p95_z;
          const p99 = dev?.healthy_threshold_p99_z ?? dev?.healthy_op_threshold_p99_z;

          const physEval = (physicalEvaluations || []).find((e) => e.sensor_name === sName);
          const unit = item.engineering_unit || physEval?.engineering_unit || unitsConfig?.[sName]?.unit || '';
          const physVal = item.physical_reading ?? (rawInputs ? rawInputs[sName] : null) ?? physEval?.entered_value;
          const zVal = item.converted_zscore ?? item.actual_reading ?? physEval?.converted_model_value;
          const plausibility = item.physical_plausibility || physEval?.status || 'Plausible';

          return (
            <div key={item.sensor_name} className={`sensor-row-wrap status-${item.status}`}>
              <button
                type="button"
                className="sensor-row-btn"
                onClick={() => toggleSensor(item.sensor_name)}
                aria-expanded={isOpen}
                aria-label={`Inspect sensor ${item.sensor_name}`}
              >
                <div className="row-gap" style={{ alignItems: 'center' }}>
                  {isOpen ? <ChevronDown size={15} color="#22d3ee" /> : <ChevronRight size={15} color="#94a3b8" />}
                  <span className="mono" style={{ fontWeight: 700, fontSize: 13.5, minWidth: 155 }}>
                    {item.sensor_name}
                  </span>
                  {/* Primary Diagnostic Status: Normal / Watch / Abnormal strictly from residual/ML logic */}
                  <span className={statusBadgeClass(item.status)}>{item.status}</span>
                  {roleInfo && item.status !== 'Normal' && (
                    <span className={roleInfo.cls}>{roleInfo.label}</span>
                  )}
                  {/* Physical Plausibility: Separate secondary badge in physical mode */}
                  {isPhysical && (
                    <span
                      className={plausibility === 'Physical Out Of Range' ? 'badge badge-warn' : 'badge badge-muted'}
                      style={{ fontSize: 10, padding: '1px 6px' }}
                      title={`Plausibility bound: ${unitsConfig?.[sName]?.typicalRange || ''}`}
                    >
                      {plausibility === 'Physical Out Of Range' ? 'Range: Out of Bounds' : 'Range: Plausible'}
                    </span>
                  )}
                </div>

                <div className="row-gap mono" style={{ fontSize: 12, color: '#cbd5e1', alignItems: 'center' }}>
                  {isPhysical && physVal !== null && physVal !== undefined ? (
                    <>
                      <span>
                        Phys: <strong style={{ color: '#38bdf8' }}>{Number(physVal).toFixed(1)} {unit}</strong>
                      </span>
                      <span style={{ color: '#94a3b8', fontSize: 11 }}>
                        ({zVal !== null && zVal !== undefined ? `${Number(zVal) >= 0 ? '+' : ''}${Number(zVal).toFixed(2)}z` : ''})
                      </span>
                    </>
                  ) : (
                    <span>
                      Val: <strong>{String(item.actual_reading)}</strong>
                    </span>
                  )}
                  {xsZ !== undefined && xsZ !== null && (
                    <span style={{ color: Math.abs(xsZ) >= (p99 ?? 3.5) ? '#f87171' : '#94a3b8' }}>
                      XS: {xsZ >= 0 ? `+${xsZ}` : xsZ}z
                    </span>
                  )}
                  {opZ !== undefined && opZ !== null && (
                    <span style={{ color: '#94a3b8' }}>OP: {opZ >= 0 ? `+${opZ}` : opZ}z</span>
                  )}
                  {item.status === 'Abnormal' && (
                    <span className={priorityBadgeClass(item.maintenance_priority)}>
                      {item.maintenance_priority}
                    </span>
                  )}
                </div>
              </button>

              {isOpen && (
                <div className="sensor-row-detail">
                  <div className="row-between" style={{ marginBottom: 8 }}>
                    <div className="row-gap" style={{ alignItems: 'center' }}>
                      <strong className="mono" style={{ fontSize: 14 }}>
                        {item.sensor_name}
                      </strong>
                      <span className={statusBadgeClass(item.status)}>{item.status}</span>
                      {roleInfo && <span className={roleInfo.cls}>{roleInfo.label}</span>}
                      <span className="badge badge-muted">
                        Tier: {item.diagnosability_tier?.replace('_', ' ')}
                      </span>
                    </div>
                    <span className={priorityBadgeClass(item.maintenance_priority)}>
                      Priority: {item.maintenance_priority}
                    </span>
                  </div>

                  <div className="kv-strip">
                    {isPhysical ? (
                      <>
                        <div className="kv-item">
                          <label>Physical Reading (Primary)</label>
                          <span style={{ color: '#38bdf8', fontWeight: 700, fontSize: 14 }}>
                            {physVal !== null && physVal !== undefined ? `${Number(physVal).toFixed(2)} ${unit}` : 'Not Provided'}
                          </span>
                        </div>
                        <div className="kv-item">
                          <label>Converted Model Z-Score</label>
                          <span style={{ color: '#10b981', fontWeight: 600 }}>
                            {zVal !== null && zVal !== undefined ? `${Number(zVal) >= 0 ? '+' : ''}${Number(zVal).toFixed(4)}z` : 'Not Provided'}
                          </span>
                        </div>
                        <div className="kv-item">
                          <label>Diagnostic Status</label>
                          <span>
                            <span className={statusBadgeClass(item.status)} style={{ fontSize: 11, marginRight: 6 }}>
                              {item.status}
                            </span>
                            {roleInfo && <span className={roleInfo.cls} style={{ fontSize: 10 }}>{roleInfo.label}</span>}
                          </span>
                        </div>
                        <div className="kv-item">
                          <label>Physical Plausibility (Range Bound)</label>
                          <span>
                            <span
                              className={plausibility === 'Physical Out Of Range' ? 'badge badge-warn' : 'badge badge-normal'}
                              style={{ fontSize: 10, marginRight: 6 }}
                            >
                              {plausibility}
                            </span>
                            {unitsConfig?.[sName]?.typicalRange || ''}
                          </span>
                        </div>
                        <div className="kv-item">
                          <label>Calibration Profile</label>
                          <span>
                            {sName === 'EGR_position_desired'
                              ? 'Verified Direct 1:1 [0.0–75.0%]'
                              : 'Calibrated Diesel Baseline Profile (μ, σ)'}
                          </span>
                        </div>
                      </>
                    ) : (
                      <>
                        <div className="kv-item">
                          <label>Actual Submitted Reading</label>
                          <span>{String(item.actual_reading)}</span>
                        </div>
                        <div className="kv-item">
                          <label>Diagnostic Status</label>
                          <span>
                            <span className={statusBadgeClass(item.status)} style={{ fontSize: 11 }}>
                              {item.status}
                            </span>
                          </span>
                        </div>
                      </>
                    )}

                    <div className="kv-item">
                      <label>Expected Healthy Baseline</label>
                      <span>
                        {base
                          ? base.cross_sensor_expected !== undefined && base.cross_sensor_expected !== 'Unavailable (partial submission)'
                            ? `${base.cross_sensor_expected} ± ${base.cross_sensor_std} (XS R²=${base.cross_sensor_healthy_r2})`
                            : `${base.operating_point_expected} ± ${base.operating_point_std} (OP R²=${base.operating_point_healthy_r2})`
                          : 'Not Applicable / Unavailable'}
                      </span>
                    </div>
                    <div className="kv-item">
                      <label>Cross-Sensor Residual</label>
                      <span>
                        {xsZ !== undefined && xsZ !== null
                          ? `${xsZ >= 0 ? '+' : ''}${xsZ} sigma`
                          : 'Unavailable'}
                      </span>
                    </div>
                    <div className="kv-item">
                      <label>Operating-Point Residual</label>
                      <span>
                        {opZ !== undefined && opZ !== null
                          ? `${opZ >= 0 ? '+' : ''}${opZ} sigma`
                          : 'Unavailable'}
                      </span>
                    </div>
                    {dev?.decoupled_cross_sensor_residual_z !== undefined && (
                      <div className="kv-item">
                        <label>Decoupled Peer Residual</label>
                        <span style={{ color: '#c084fc', fontWeight: 600 }}>
                          {dev.decoupled_cross_sensor_residual_z >= 0 ? '+' : ''}
                          {dev.decoupled_cross_sensor_residual_z} sigma
                        </span>
                      </div>
                    )}
                    {item.attributed_to && item.attributed_to.length > 0 && (
                      <div className="kv-item">
                        <label>Coupled Attribution</label>
                        <span style={{ color: '#c084fc' }}>
                          Driven by {item.attributed_to.join(', ')}
                        </span>
                      </div>
                    )}
                    <div className="kv-item">
                      <label>Healthy p95 / p99 Thresholds</label>
                      <span>
                        {p95 !== undefined ? `${p95}z / ${p99}z` : 'No threshold baseline'}
                      </span>
                    </div>
                    <div className="kv-item">
                      <label>Measured Deviation</label>
                      <span>
                        {rawDelta !== undefined
                          ? `${rawDelta >= 0 ? '+' : ''}${rawDelta}`
                          : '—'}
                      </span>
                    </div>
                  </div>

                  <div style={{ fontSize: 12.8, marginBottom: 10 }}>
                    <strong>Diagnostic Assessment:</strong> {item.explanation}
                    {item.status === 'Abnormal' && (
                      <div style={{ fontSize: 11.5, color: '#94a3b8', marginTop: 4 }}>
                        Note: Abnormal residual indicates statistical deviation relative to Healthy baselines,
                        not confirmed physical component failure until inspected.
                      </div>
                    )}
                  </div>

                  {(item.possible_causes?.length > 0 ||
                    item.recommended_inspection?.length > 0 ||
                    item.suggested_actions?.length > 0) && (
                      <div className="grid-3" style={{ gap: 10 }}>
                        <div className="card-alt">
                          <div style={{ fontSize: 11.5, fontWeight: 600, color: '#fbbf24', marginBottom: 4 }}>
                            Possible Causes
                          </div>
                          {item.possible_causes?.length > 0 ? (
                            <ul className="bullet-list">
                              {item.possible_causes.map((c, idx) => (
                                <li key={idx}>{c}</li>
                              ))}
                            </ul>
                          ) : (
                            <div style={{ fontSize: 12, color: '#94a3b8' }}>None flagged.</div>
                          )}
                        </div>

                        <div className="card-alt">
                          <div style={{ fontSize: 11.5, fontWeight: 600, color: '#22d3ee', marginBottom: 4 }}>
                            Recommended Inspection Steps
                          </div>
                          {item.recommended_inspection?.length > 0 ? (
                            <ul className="bullet-list">
                              {item.recommended_inspection.map((step, idx) => (
                                <li key={idx}>{step}</li>
                              ))}
                            </ul>
                          ) : (
                            <div style={{ fontSize: 12, color: '#94a3b8' }}>No inspection required.</div>
                          )}
                        </div>

                        <div className="card-alt">
                          <div style={{ fontSize: 11.5, fontWeight: 600, color: '#34d399', marginBottom: 4 }}>
                            Suggested Corrective Actions
                          </div>
                          {item.suggested_actions?.length > 0 ? (
                            <ul className="bullet-list">
                              {item.suggested_actions.map((act, idx) => (
                                <li key={idx}>{act}</li>
                              ))}
                            </ul>
                          ) : (
                            <div style={{ fontSize: 12, color: '#94a3b8' }}>No maintenance action needed.</div>
                          )}
                        </div>
                      </div>
                    )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
