import React, { useEffect, useState } from 'react';
import { BarChart3, Download, FileText, Info, RefreshCw, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';
import {
  priorityBadgeClass,
  statusBadgeClass,
  EnginePredictionTrendChart,
  MaintenanceOverviewChart,
} from './Charts';
import { ModelPerformanceSection } from './ModelPerformanceSection';

export function AnalyticsAuditView({ selectedEngineId, metrics, refreshTick, isActive }) {
  const [scope, setScope] = useState('engine'); // 'engine' | 'fleet'
  const [summary, setSummary] = useState(null);
  const [scopePredictions, setScopePredictions] = useState([]);
  const [scopeMaintenance, setScopeMaintenance] = useState([]);
  const [report, setReport] = useState(null);
  const [loadingReport, setLoadingReport] = useState(false);
  const [error, setError] = useState('');

  async function refresh() {
    setError('');
    try {
      let targetEngineId = '';
      let targetClassification = '';
      if (scope === 'engine') {
        targetEngineId = selectedEngineId;
      } else if (scope === 'operational') {
        targetClassification = 'Operational';
      } else if (scope === 'test') {
        targetClassification = 'Test';
      } else if (scope === 'archived') {
        targetClassification = 'Archived';
      }
      const [s, pRes, mRes] = await Promise.all([
        api.getAnalyticsSummary(targetEngineId, targetClassification),
        api.listPredictionHistory({
          engine_id: scope === 'engine' ? selectedEngineId : undefined,
          limit: 30,
        }),
        api.listMaintenance({
          engine_id: scope === 'engine' ? selectedEngineId : undefined,
          limit: 50,
        }),
      ]);
      setSummary(s);
      setScopePredictions(pRes.items || []);
      setScopeMaintenance(mRes.items || []);
    } catch (e) {
      setError(e.message || 'Failed to load analytics.');
    }
  }

  useEffect(() => {
    setReport(null);
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEngineId, scope, refreshTick, isActive]);

  async function generateReport() {
    setLoadingReport(true);
    setError('');
    try {
      const r = await api.getEngineReport(selectedEngineId);
      // Omit RUL fields cleanly from the UI report view per Section 9.7
      const { rul_capability: _omitRul, ...cleanReport } = r;
      setReport(cleanReport);
    } catch (e) {
      setError(e.message || 'Failed to compile engine report.');
    } finally {
      setLoadingReport(false);
    }
  }

  function downloadReportJson() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `autoguard_diagnostic_report_${selectedEngineId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const faultEntries = Object.entries(summary?.fault_category_distribution || {});
  const maxFaultCount = Math.max(1, ...faultEntries.map(([, c]) => c));

  return (
    <div className="stack-md">
      {error && (
        <div className="alert alert-danger">
          <ShieldAlert size={16} />
          <div>{error}</div>
        </div>
      )}

      {/* 1. Separated Analytics Metrics (Section 9.1 - 9.4) */}
      {summary && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                <BarChart3 size={16} color="#22d3ee" />
                Analytics &amp; Telemetry Operations (
                {scope === 'engine' ? `Engine: ${selectedEngineId}` : 'Fleet-Wide'})
              </h2>
              <p className="section-sub">
                Counts derived strictly from SQLite records; ML predictions, sensor diagnostic checks, forecast
                runs, and work orders are tracked separately.
              </p>
            </div>
            <div className="row-gap" style={{ flexWrap: 'wrap' }}>
              <button
                type="button"
                className={`btn btn-sm ${scope === 'engine' ? 'btn-primary' : ''}`}
                onClick={() => setScope('engine')}
              >
                {selectedEngineId} Only
              </button>
              <button
                type="button"
                className={`btn btn-sm ${scope === 'fleet' ? 'btn-primary' : ''}`}
                onClick={() => setScope('fleet')}
              >
                All Fleet ({summary.total_engines ?? 0})
              </button>
              <button
                type="button"
                className={`btn btn-sm ${scope === 'operational' ? 'btn-primary' : ''}`}
                onClick={() => setScope('operational')}
              >
                Operational ({summary.fleet_classification?.Operational ?? summary.operational_engines ?? 0})
              </button>
              <button
                type="button"
                className={`btn btn-sm ${scope === 'test' ? 'btn-primary' : ''}`}
                onClick={() => setScope('test')}
              >
                Test ({summary.fleet_classification?.Test ?? summary.test_engines ?? 0})
              </button>
              <button
                type="button"
                className={`btn btn-sm ${scope === 'archived' ? 'btn-primary' : ''}`}
                onClick={() => setScope('archived')}
              >
                Archived ({summary.fleet_classification?.Archived ?? summary.archived_engines ?? 0})
              </button>
              <button type="button" className="btn btn-sm" onClick={refresh}>
                <RefreshCw size={14} /> Refresh
              </button>
            </div>
          </div>

          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Registered Engines</div>
              <div className="kpi-value mono">{summary.total_engines}</div>
              <div className="kpi-note mono">
                Op {summary.fleet_classification?.Operational ?? summary.total_engines} · Test {summary.fleet_classification?.Test ?? 0} · Arch {summary.fleet_classification?.Archived ?? 0}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Stored Sensor Rows</div>
              <div className="kpi-value mono">{summary.total_sensor_readings}</div>
              <div className="kpi-note">
                {summary.quarantined_sensor_readings > 0
                  ? `Valid telemetry · ${summary.quarantined_sensor_readings} quarantined`
                  : `Scope: ${summary.scope_engine_id || summary.scope_classification}`}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">ML Prediction Runs</div>
              <div className="kpi-value mono">{summary.total_predictions}</div>
              <div className="kpi-note">
                Healthy {summary.healthy_predictions} · Faulty {summary.faulty_predictions}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Sensor Diagnostic Runs</div>
              <div className="kpi-value mono">{summary.total_sensor_diagnostic_runs ?? 0}</div>
              <div className="kpi-note">Partial/sensor checks only</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Forecast Runs</div>
              <div className="kpi-value mono">{summary.total_forecasts ?? 0}</div>
              <div className="kpi-note">Saved +1..+10 runs</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Fault Rate / Avg Latency</div>
              <div className="kpi-value mono">{(summary.fault_rate * 100).toFixed(1)}%</div>
              <div className="kpi-note">{summary.average_inference_latency_ms} ms mean inference</div>
            </div>
          </div>

          <div className="grid-2" style={{ marginTop: 14 }}>
            <div className="card-alt">
              <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 8 }}>
                Fault Category Distribution (Persisted ML Predictions)
              </div>
              {faultEntries.length === 0 ? (
                <p style={{ margin: 0, color: '#94a3b8', fontSize: 12.5 }}>No saved ML predictions in this scope.</p>
              ) : (
                <div className="stack-sm">
                  {faultEntries.map(([cat, cnt]) => (
                    <div key={cat}>
                      <div className="row-between" style={{ fontSize: 12, marginBottom: 3 }}>
                        <span className="mono">{cat}</span>
                        <span className="mono">{cnt}</span>
                      </div>
                      <div className="progress-track">
                        <div
                          className="progress-fill"
                          style={{
                            width: `${(cnt / maxFaultCount) * 100}%`,
                            background: cat === 'Healthy' ? '#10b981' : '#3b82f6',
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card-alt">
              <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 8 }}>
                Maintenance Work Order Breakdown
              </div>
              <div className="stack-sm">
                <div>
                  <div style={{ fontSize: 11.5, color: '#94a3b8', marginBottom: 4 }}>By Status</div>
                  <div className="row-gap">
                    {Object.entries(summary.maintenance_by_status || {}).map(([st, cnt]) => (
                      <span key={st} className={statusBadgeClass(st)}>
                        {st}: {cnt}
                      </span>
                    ))}
                    {Object.keys(summary.maintenance_by_status || {}).length === 0 && (
                      <span style={{ color: '#94a3b8', fontSize: 12 }}>None</span>
                    )}
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 11.5, color: '#94a3b8', marginBottom: 4 }}>By Priority</div>
                  <div className="row-gap">
                    {Object.entries(summary.maintenance_by_priority || {}).map(([pr, cnt]) => (
                      <span key={pr} className={priorityBadgeClass(pr)}>
                        {pr}: {cnt}
                      </span>
                    ))}
                    {Object.keys(summary.maintenance_by_priority || {}).length === 0 && (
                      <span style={{ color: '#94a3b8', fontSize: 12 }}>None</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Operational Data Transparency & Integrity Callout */}
      <div className="alert alert-info" style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
        <Info size={18} style={{ color: '#38bdf8', flexShrink: 0, marginTop: 2 }} />
        <div style={{ flex: 1, fontSize: 12.5, lineHeight: 1.5 }}>
          <strong>Operational Data Integrity:</strong> Live fleet analytics reflect actual persisted telemetry, inference latency, and work order tracking. Per rigorous machine learning methodology, production telemetry is not assigned synthetic "live accuracy" scores without verified ground-truth labels. Rigorous offline model benchmarks (evaluated on the untouched 314,000+ sample test split) are documented in Section 3 below.
        </div>
      </div>

      {/* Real-Data Graphs: Prediction Trend & Maintenance Distribution */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <BarChart3 size={16} color="#22d3ee" />
                Prediction Trend Timeline ({scope === 'engine' ? selectedEngineId : 'Fleet Samples'})
              </h3>
              <p className="section-sub">
                Chronological timeline of model fault probability vs 0.45 decision threshold.
              </p>
            </div>
          </div>
          <EnginePredictionTrendChart predictions={scopePredictions} maxPoints={25} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">
                <FileText size={16} color="#f59e0b" />
                Work Order Distribution ({scope === 'engine' ? selectedEngineId : 'Fleet Tickets'})
              </h3>
              <p className="section-sub">
                Breakdown of Open, In Progress, and Verified Resolved maintenance tickets.
              </p>
            </div>
          </div>
          <MaintenanceOverviewChart records={scopeMaintenance} />
        </div>
      </div>

      {/* 2. Engine Diagnostic Report Compiler (No RUL Section — Section 9.5 & 9.7) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <FileText size={16} color="#22d3ee" />
              Engine Diagnostic Report — <span className="mono">{selectedEngineId}</span>
            </h3>
            <p className="section-sub">
              Combines Digital Twin snapshot, latest ML prediction, sensor diagnostic findings, forecast runs, and
              maintenance records strictly for {selectedEngineId}.
            </p>
          </div>
          <div className="row-gap">
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={loadingReport}
              onClick={generateReport}
            >
              {loadingReport ? 'Compiling...' : `Generate Report (${selectedEngineId})`}
            </button>
            {report && (
              <button type="button" className="btn btn-sm" onClick={downloadReportJson}>
                <Download size={14} /> Export JSON
              </button>
            )}
          </div>
        </div>

        {report && (
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Latest Engine Status</div>
              <div className="kpi-value mono">{report.engine?.status}</div>
              <div className="kpi-note">
                Twin Index: {report.digital_twin_snapshot?.overall_health_index ?? 'No telemetry'}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">ML Prediction Records</div>
              <div className="kpi-value mono">{report.prediction_stats?.total_predictions ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Sensor Diagnostic Runs</div>
              <div className="kpi-value mono">{report.sensor_diagnostic_stats?.total_runs ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Forecast Runs</div>
              <div className="kpi-value mono">{report.forecast_stats?.total_forecasts ?? 0}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Maintenance Records</div>
              <div className="kpi-value mono">{report.maintenance_stats?.total_records ?? 0}</div>
            </div>
          </div>
        )}
      </div>

      {/* 3. Addendum: AutoGuard AI Model Performance Section */}
      <ModelPerformanceSection metrics={metrics} />
    </div>
  );
}
