import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Archive,
  BarChart3,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  History,
  LineChart,
  Menu,
  Plus,
  RefreshCw,
  Settings,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-react';
import { api } from './api/client';
import { DiagnosticWorkbench } from './components/DiagnosticWorkbench';
import { ForecastView } from './components/ForecastView';
import { DigitalTwinView } from './components/DigitalTwinView';
import { HistoryMaintenanceView } from './components/HistoryMaintenanceView';
import { AnalyticsAuditView } from './components/AnalyticsAuditView';

export const SIDEBAR_TABS = [
  { id: 'workbench', label: 'Diagnostic Workbench', icon: Activity },
  { id: 'forecast', label: 'Future Forecasting', icon: LineChart },
  { id: 'twin', label: 'Digital Twin & Stream', icon: Cpu },
  { id: 'history', label: 'History & Maintenance', icon: History },
  { id: 'analytics', label: 'Analytics & Audit', icon: BarChart3 },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('workbench');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [health, setHealth] = useState(null);
  const [backendError, setBackendError] = useState('');
  const [engines, setEngines] = useState([]);
  const [selectedEngineId, setSelectedEngineId] = useState(
    () => localStorage.getItem('autoguard_selected_engine_id') || 'ENG-001'
  );
  const [schema, setSchema] = useState(null);
  const [capabilities, setCapabilities] = useState(null);
  const [presets, setPresets] = useState({});
  const [metrics, setMetrics] = useState(null);
  const [refreshTick, setRefreshTick] = useState(0);

  // Register Engine modal state
  const [showNewEngine, setShowNewEngine] = useState(false);
  const [newEngineForm, setNewEngineForm] = useState({
    engine_id: '',
    name: '',
    manufacturer: '',
    engine_model: 'Automotive Diesel Engine V2 (17-Signal RDE)',
    location: 'Diagnostic Bay #2',
    classification: 'Operational',
    notes: '',
  });
  const [creatingEngine, setCreatingEngine] = useState(false);
  const [createErr, setCreateErr] = useState('');

  // Manage / Delete / Archive Engine modal state
  const [showManageEngine, setShowManageEngine] = useState(false);
  const [deletionSummary, setDeletionSummary] = useState(null);
  const [deleteConfirmInput, setDeleteConfirmInput] = useState('');
  const [manageLoading, setManageLoading] = useState(false);
  const [manageErr, setManageErr] = useState('');
  const [manageSuccessMsg, setManageSuccessMsg] = useState('');

  async function loadBootstrap() {
    setBackendError('');
    try {
      const [h, eng, sc, cap, pr, met] = await Promise.all([
        api.getHealth(),
        api.listEngines(),
        api.getSensorSchema(),
        api.getSensorCapabilities(),
        api.getPresets(),
        api.getMetrics(),
      ]);
      setHealth(h);
      const list = eng.engines || [];
      setEngines(list);
      if (list.length > 0 && !list.some((e) => e.engine_id === selectedEngineId)) {
        setSelectedEngineId(list[0].engine_id);
      }
      setSchema(sc);
      setCapabilities(cap);
      setPresets(pr.presets || {});
      setMetrics(met);
    } catch (e) {
      setBackendError(
        `Backend unreachable (${e.message}). Make sure FastAPI is running on http://127.0.0.1:8000.`
      );
    }
  }

  async function refreshHeaderCounts() {
    try {
      const [h, eng] = await Promise.all([api.getHealth(), api.listEngines()]);
      setHealth(h);
      setEngines(eng.engines || []);
      setRefreshTick((t) => t + 1);
    } catch {
      // ignore transient background refresh failure
    }
  }

  useEffect(() => {
    loadBootstrap();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSelectTab(tabId) {
    setActiveTab(tabId);
    setMobileMenuOpen(false);
  }

  function handleSelectEngine(id) {
    setSelectedEngineId(id);
    try {
      localStorage.setItem('autoguard_selected_engine_id', id);
    } catch {
      // localStorage may be disabled in some environments
    }
  }

  async function handleCreateEngine(e) {
    e.preventDefault();
    setCreatingEngine(true);
    setCreateErr('');
    try {
      const res = await api.createOrUpdateEngine(newEngineForm);
      await refreshHeaderCounts();
      handleSelectEngine(res.engine.engine_id);
      setShowNewEngine(false);
      setNewEngineForm({
        engine_id: '',
        name: '',
        manufacturer: '',
        engine_model: 'Automotive Diesel Engine V2 (17-Signal RDE)',
        location: 'Diagnostic Bay #2',
        classification: 'Operational',
        notes: '',
      });
    } catch (err) {
      setCreateErr(err.message || 'Could not register engine.');
    } finally {
      setCreatingEngine(false);
    }
  }

  async function openManageEngineModal() {
    setManageErr('');
    setManageSuccessMsg('');
    setDeleteConfirmInput('');
    setManageLoading(true);
    setShowManageEngine(true);
    try {
      const summary = await api.getEngineDeletionSummary(selectedEngineId);
      setDeletionSummary(summary);
    } catch (err) {
      setManageErr(err.message || 'Could not fetch engine summary.');
    } finally {
      setManageLoading(false);
    }
  }

  async function handleArchiveEngine() {
    setManageLoading(true);
    setManageErr('');
    try {
      const res = await api.archiveEngine(selectedEngineId);
      await refreshHeaderCounts();
      setManageSuccessMsg(res.message);
      const summary = await api.getEngineDeletionSummary(selectedEngineId);
      setDeletionSummary(summary);
    } catch (err) {
      setManageErr(err.message || 'Could not archive engine.');
    } finally {
      setManageLoading(false);
    }
  }

  async function handleReactivateEngine(idToReactivate) {
    const targetId = idToReactivate || selectedEngineId;
    setManageLoading(true);
    setManageErr('');
    try {
      const res = await api.reactivateEngine(targetId);
      await refreshHeaderCounts();
      setManageSuccessMsg(res.message);
      if (showManageEngine) {
        const summary = await api.getEngineDeletionSummary(targetId);
        setDeletionSummary(summary);
      }
    } catch (err) {
      setManageErr(err.message || 'Could not reactivate engine.');
    } finally {
      setManageLoading(false);
    }
  }

  async function handleDeleteEnginePermanently() {
    if (deleteConfirmInput.trim() !== selectedEngineId.trim()) {
      setManageErr(`Confirmation failed: Type '${selectedEngineId}' exactly.`);
      return;
    }
    setManageLoading(true);
    setManageErr('');
    try {
      const res = await api.deleteEnginePermanently(selectedEngineId, {
        confirm_engine_id: deleteConfirmInput.trim(),
        reason: 'Operator requested permanent deletion with typed confirmation',
      });
      setShowManageEngine(false);
      setDeleteConfirmInput('');
      const eng = await api.listEngines();
      const list = eng.engines || [];
      setEngines(list);
      // Switch to first remaining engine or ENG-001
      const nextId = list.length > 0 ? list[0].engine_id : 'ENG-001';
      handleSelectEngine(nextId);
      await refreshHeaderCounts();
      alert(`Engine '${res.engine_id}' has been permanently deleted along with ${res.total_purged_records} associated record(s).`);
    } catch (err) {
      setManageErr(err.message || 'Permanent deletion failed.');
    } finally {
      setManageLoading(false);
    }
  }

  return (
    <div className="app-layout">
      <div
        className={`sidebar-backdrop ${mobileMenuOpen ? 'visible' : ''}`}
        onClick={() => setMobileMenuOpen(false)}
      />

      <aside
        className={`sidebar ${sidebarCollapsed ? 'collapsed' : ''} ${mobileMenuOpen ? 'mobile-open' : ''
          }`}
        aria-label="Primary Sidebar"
      >
        <div className="sidebar-brand">
          <div className="row-gap" style={{ minWidth: 0 }}>
            <div className="brand-mark">
              <ShieldCheck size={18} />
            </div>
            {!sidebarCollapsed && (
              <div style={{ minWidth: 0 }}>
                <div style={{ fontSize: 13.5, fontWeight: 700, letterSpacing: '-0.01em' }}>
                  AutoGuard AI
                </div>
                <div style={{ fontSize: 11, color: '#64748b' }}>Predictive Maint V2</div>
              </div>
            )}
          </div>
          <button
            type="button"
            className="btn btn-sm desktop-collapse-btn"
            style={{ padding: '4px 6px' }}
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            onClick={() => setSidebarCollapsed((c) => !c)}
          >
            {sidebarCollapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
          </button>
          <button
            type="button"
            className="btn btn-sm mobile-menu-btn"
            style={{ padding: '4px 6px' }}
            aria-label="Close navigation drawer"
            onClick={() => setMobileMenuOpen(false)}
          >
            <X size={14} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {SIDEBAR_TABS.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                className={`sidebar-link ${isActive ? 'active' : ''}`}
                aria-current={isActive ? 'page' : undefined}
                title={sidebarCollapsed ? tab.label : undefined}
                onClick={() => handleSelectTab(tab.id)}
              >
                <Icon size={17} style={{ flexShrink: 0 }} />
                {!sidebarCollapsed && <span>{tab.label}</span>}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          {sidebarCollapsed ? (
            <div className="mono" style={{ textAlign: 'center' }} title="Frozen V2 Models">
              V2
            </div>
          ) : (
            <div>
              <div style={{ fontWeight: 600, color: '#94a3b8' }}>Frozen V2 Artifacts</div>
              <div className="mono" style={{ marginTop: 2 }}>
                17 signals · 10 classes · +1..+10
              </div>
            </div>
          )}
        </div>
      </aside>

      <div className={`workspace-wrapper ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
        <header className="app-header">
          <div className="row-gap" style={{ minWidth: 0 }}>
            <button
              type="button"
              className="btn btn-sm mobile-menu-btn"
              aria-label="Open navigation menu"
              onClick={() => setMobileMenuOpen(true)}
            >
              <Menu size={16} />
            </button>
            <div>
              <h1 className="header-title">AutoGuard AI — Predictive Maintenance V2</h1>
              <div className="header-sub">
                17-Signal Diesel Telemetry · Physics Residuals · Sensor-Level Maintenance ·
                Multi-Horizon Forecasting
              </div>
            </div>
          </div>

          <div className="row-gap" style={{ flexWrap: 'wrap' }}>
            {health ? (
              <span className="badge badge-healthy mono" data-testid="api-status-badge">
                API v{health.api_version} Online · {health.counts?.predictions ?? 0} preds
              </span>
            ) : (
              <button type="button" className="btn btn-sm" onClick={loadBootstrap}>
                <RefreshCw size={13} /> Reconnect API
              </button>
            )}

            <div className="row-gap">
              <label htmlFor="engine-sel" style={{ fontSize: 12, color: '#94a3b8' }}>
                Select Registered Engine:
              </label>
              <select
                id="engine-sel"
                className="select select-inline mono"
                value={selectedEngineId}
                onChange={(e) => handleSelectEngine(e.target.value)}
              >
                {engines.map((e) => (
                  <option key={e.engine_id} value={e.engine_id}>
                    {e.engine_id}{e.name ? ` (${e.name})` : ''} [{e.classification || 'Operational'}]
                  </option>
                ))}
                {engines.length === 0 && <option value="ENG-001">ENG-001</option>}
              </select>
              {(() => {
                const cur = engines.find((e) => e.engine_id === selectedEngineId);
                const cls = cur?.classification || 'Operational';
                const badgeStyle =
                  cls === 'Operational'
                    ? 'badge-healthy'
                    : cls === 'Test'
                      ? 'badge-info'
                      : 'badge-muted';
                return (
                  <span className={`badge ${badgeStyle} mono`} title={`Engine classification: ${cls}`}>
                    {cls}
                  </span>
                );
              })()}
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setShowNewEngine(true)}
              >
                <Plus size={14} /> Engine
              </button>
              <button
                type="button"
                className="btn btn-sm btn-outline"
                onClick={openManageEngineModal}
                title="Manage, Archive, or Permanently Delete this Engine"
              >
                <Settings size={14} /> Manage
              </button>
            </div>
          </div>
        </header>

        <main className="main-content">
          {(() => {
            const cur = engines.find((e) => e.engine_id === selectedEngineId);
            if (cur?.classification === 'Archived') {
              return (
                <div className="alert alert-warning" style={{ marginBottom: 16 }}>
                  <div style={{ flex: 1 }}>
                    <Archive size={16} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                    <strong>Archived Engine ({selectedEngineId}):</strong> This engine is in Archived status. Historical telemetry, predictions, and work orders are available in read-only mode.
                  </div>
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    onClick={() => handleReactivateEngine(selectedEngineId)}
                  >
                    Reactivate Engine
                  </button>
                </div>
              );
            }
            return null;
          })()}

          {backendError && (
            <div className="alert alert-danger" style={{ marginBottom: 16 }}>
              <div style={{ flex: 1 }}>
                <strong>Connection Error:</strong> {backendError}
              </div>
              <button type="button" className="btn btn-sm" onClick={loadBootstrap}>
                Retry
              </button>
            </div>
          )}

          <div style={{ display: activeTab === 'workbench' ? 'block' : 'none' }}>
            <DiagnosticWorkbench
              selectedEngineId={selectedEngineId}
              schema={schema}
              capabilities={capabilities}
              presets={presets}
              metrics={metrics}
              onDataMutated={refreshHeaderCounts}
              onNavigateTab={handleSelectTab}
            />
          </div>

          <div style={{ display: activeTab === 'forecast' ? 'block' : 'none' }}>
            <ForecastView
              selectedEngineId={selectedEngineId}
              presets={presets}
              onDataMutated={refreshHeaderCounts}
              isActive={activeTab === 'forecast'}
            />
          </div>

          <div style={{ display: activeTab === 'twin' ? 'block' : 'none' }}>
            <DigitalTwinView
              selectedEngineId={selectedEngineId}
              onDataMutated={refreshHeaderCounts}
              isActive={activeTab === 'twin'}
            />
          </div>

          <div style={{ display: activeTab === 'history' ? 'block' : 'none' }}>
            <HistoryMaintenanceView
              selectedEngineId={selectedEngineId}
              refreshTick={refreshTick}
              onDataMutated={refreshHeaderCounts}
              isActive={activeTab === 'history'}
            />
          </div>

          <div style={{ display: activeTab === 'analytics' ? 'block' : 'none' }}>
            <AnalyticsAuditView
              selectedEngineId={selectedEngineId}
              metrics={metrics}
              refreshTick={refreshTick}
              isActive={activeTab === 'analytics'}
            />
          </div>
        </main>
      </div>

      {/* Register Engine Modal */}
      {showNewEngine && (
        <div className="modal-backdrop" onClick={() => setShowNewEngine(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 480 }}>
            <div className="row-between" style={{ marginBottom: 12 }}>
              <h3 className="card-title">Register New Engine Profile</h3>
              <button type="button" className="btn btn-sm" onClick={() => setShowNewEngine(false)}>
                <X size={14} />
              </button>
            </div>
            <form className="stack-sm" onSubmit={handleCreateEngine}>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Engine ID *</label>
                <input
                  required
                  className="input mono"
                  placeholder="ENG-002"
                  value={newEngineForm.engine_id}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, engine_id: e.target.value }))}
                />
              </div>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Display Name *</label>
                <input
                  required
                  className="input"
                  placeholder="Fleet Diesel Unit #2"
                  value={newEngineForm.name}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, name: e.target.value }))}
                />
              </div>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Manufacturer</label>
                <input
                  className="input"
                  placeholder="e.g. Cummins / MAN / Bosch Dyno"
                  value={newEngineForm.manufacturer}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, manufacturer: e.target.value }))}
                />
              </div>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Fleet Classification *</label>
                <select
                  className="select mono"
                  value={newEngineForm.classification}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, classification: e.target.value }))}
                >
                  <option value="Operational">Operational (Live Fleet Engine)</option>
                  <option value="Test">Test (Bench / Simulation Engine)</option>
                  <option value="Archived">Archived (Decommissioned Unit)</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Location</label>
                <input
                  className="input"
                  value={newEngineForm.location}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, location: e.target.value }))}
                />
              </div>
              <div>
                <label style={{ fontSize: 12, color: '#94a3b8' }}>Notes</label>
                <input
                  className="input"
                  value={newEngineForm.notes}
                  onChange={(e) => setNewEngineForm((p) => ({ ...p, notes: e.target.value }))}
                />
              </div>
              {createErr && <div className="alert alert-danger">{createErr}</div>}
              <button type="submit" className="btn btn-primary" disabled={creatingEngine}>
                {creatingEngine ? 'Saving...' : 'Save Engine'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Manage / Archive / Permanently Delete Engine Modal */}
      {showManageEngine && (
        <div className="modal-backdrop" onClick={() => setShowManageEngine(false)}>
          <div className="modal-card" style={{ maxWidth: 620 }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="card-title">
                <Settings size={18} /> Manage Engine — {selectedEngineId}
              </h3>
              <button
                type="button"
                className="btn btn-sm"
                aria-label="Close manage engine modal"
                onClick={() => setShowManageEngine(false)}
              >
                <X size={15} />
              </button>
            </div>

            {manageLoading && !deletionSummary && (
              <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>
                Loading engine profile &amp; associated records...
              </div>
            )}

            {manageSuccessMsg && (
              <div className="alert alert-success" style={{ marginBottom: 12 }}>
                <CheckCircle2 size={16} />
                <span>{manageSuccessMsg}</span>
              </div>
            )}

            {manageErr && (
              <div className="alert alert-danger" style={{ marginBottom: 12 }}>
                <AlertTriangle size={16} />
                <span>{manageErr}</span>
              </div>
            )}

            {deletionSummary && (
              <div className="stack-sm">
                <div className="card-alt">
                  <div style={{ fontSize: 13, fontWeight: 600, color: '#f1f5f9' }}>
                    Engine Profile: {deletionSummary.name}
                  </div>
                  <div className="mono" style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>
                    Model: {deletionSummary.engine_model} · Classification: {deletionSummary.classification} · Status: {deletionSummary.status}
                  </div>
                  <div style={{ marginTop: 6, fontSize: 11.5, color: '#64748b' }}>
                    Created: {deletionSummary.created_at ? deletionSummary.created_at.slice(0, 19).replace('T', ' ') : '—'} UTC
                  </div>
                </div>

                {/* Pre-deletion Impact Summary */}
                <div className="card-alt">
                  <div style={{ fontSize: 12.5, fontWeight: 600, color: '#cbd5e1', marginBottom: 8 }}>
                    Associated Historical Records (Strict Engine Ownership):
                  </div>
                  <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Sensor Readings</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.sensor_readings ?? 0}</div>
                    </div>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>ML Predictions</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.predictions ?? 0}</div>
                    </div>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Forecasts</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.forecasts ?? 0}</div>
                    </div>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Work Orders</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.maintenance_records ?? 0}</div>
                    </div>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Diagnostic Runs</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.sensor_diagnostic_runs ?? 0}</div>
                    </div>
                    <div style={{ background: '#0b1120', padding: '6px 10px', borderRadius: 6 }}>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Verifications</div>
                      <div className="mono" style={{ fontSize: 15, fontWeight: 700 }}>{deletionSummary.counts?.forecast_verifications ?? 0}</div>
                    </div>
                  </div>
                </div>

                {/* Operation A: Archive / Reactivate */}
                <div className="card-alt" style={{ borderLeft: '3px solid #38bdf8' }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: '#e2e8f0', marginBottom: 4 }}>
                    Operation A: Archive Engine (Preserves History)
                  </div>
                  <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 10px 0' }}>
                    {deletionSummary.classification === 'Archived'
                      ? 'This engine is currently Archived. Reactivating will restore it to active operational status.'
                      : 'Changes status to Archived while 100% preserving all historical telemetry, predictions, forecasts, and work orders. Excluded from active operational ingestion by default.'}
                  </p>
                  {deletionSummary.classification === 'Archived' ? (
                    <button
                      type="button"
                      className="btn btn-sm btn-primary"
                      disabled={manageLoading}
                      onClick={() => handleReactivateEngine(selectedEngineId)}
                    >
                      <CheckCircle2 size={14} /> Reactivate Engine to Operational
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn-sm"
                      disabled={manageLoading}
                      onClick={handleArchiveEngine}
                    >
                      <Archive size={14} /> Archive Engine
                    </button>
                  )}
                </div>

                {/* Operation B: Permanently Delete Engine */}
                <div className="card-alt" style={{ borderLeft: '3px solid #ef4444', background: '#1c1015' }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: '#f87171', marginBottom: 4 }}>
                    Operation B: Permanently Delete Engine (Danger Zone)
                  </div>
                  <p style={{ fontSize: 12, color: '#fca5a5', margin: '0 0 10px 0' }}>
                    Permanent deletion <strong>cannot be undone</strong>. All {deletionSummary.total_associated_records} associated record(s) will be permanently deleted via database cascade. Unrelated engines and fleet statistics remain completely safe.
                  </p>
                  <div style={{ marginBottom: 10 }}>
                    <label style={{ fontSize: 11.5, color: '#cbd5e1', display: 'block', marginBottom: 4 }}>
                      To confirm permanent deletion, type exact Engine ID <strong className="mono" style={{ color: '#fff' }}>{selectedEngineId}</strong> below:
                    </label>
                    <input
                      type="text"
                      className="input mono"
                      placeholder={`Type '${selectedEngineId}' to confirm`}
                      value={deleteConfirmInput}
                      onChange={(e) => setDeleteConfirmInput(e.target.value)}
                      style={{ borderColor: deleteConfirmInput.trim() === selectedEngineId.trim() ? '#ef4444' : '#334155' }}
                    />
                  </div>
                  <button
                    type="button"
                    className="btn btn-sm"
                    style={{
                      background: deleteConfirmInput.trim() === selectedEngineId.trim() ? '#dc2626' : '#475569',
                      color: '#fff',
                      cursor: deleteConfirmInput.trim() === selectedEngineId.trim() ? 'pointer' : 'not-allowed',
                    }}
                    disabled={manageLoading || deleteConfirmInput.trim() !== selectedEngineId.trim()}
                    onClick={handleDeleteEnginePermanently}
                  >
                    <Trash2 size={14} /> Permanently Delete Engine ({selectedEngineId})
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
