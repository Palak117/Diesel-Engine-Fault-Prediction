import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { api } from './api/client';

vi.mock('./api/client', () => ({
  api: {
    getHealth: vi.fn(),
    listEngines: vi.fn(),
    createOrUpdateEngine: vi.fn(),
    getSensorSchema: vi.fn(),
    getSensorCapabilities: vi.fn(),
    getPresets: vi.fn(),
    getMetrics: vi.fn(),
    predict: vi.fn(),
    diagnoseSensors: vi.fn(),
    getForecastRequirements: vi.fn(),
    getMonitoringStream: vi.fn(),
    listForecastHistory: vi.fn(),
    getForecastVerifications: vi.fn(),
    runForecast: vi.fn(),
    ingestMonitoringStream: vi.fn(),
    getDigitalTwin: vi.fn(),
    listPredictionHistory: vi.fn(),
    listSensorDiagnosticHistory: vi.fn(),
    listMaintenance: vi.fn(),
    updateMaintenance: vi.fn(),
    getAnalyticsSummary: vi.fn(),
    getAnalyticsReport: vi.fn(),
  },
}));

const SIGNALS_17 = [
  'EngRPM', 'EngTq', 'TempEGR', 'TempCoEGR', 'PrsEGR', 'EGR_position_desired',
  'MAF', 'MAP', 'HPCInPrs', 'HPCOutTemp', 'CACOutTemp', 'InTemp', 'InThrPos',
  'ExTemp', 'LPTOutTemp', 'O2concEx', 'NOxconcEx',
];

const MOCK_METRICS = {
  binary_v2: {
    test_accuracy: 0.8924,
    balanced_accuracy: 0.9254,
    fault_precision: 0.9956,
    fault_recall: 0.8633,
    fault_f1: 0.9247,
  },
  multiclass_v2: {
    test_accuracy: 0.776,
    balanced_accuracy: 0.7408,
    macro_f1: 0.7803,
  },
  v1_vs_v2_comparison: [
    {
      task: 'Binary Engine Condition',
      v1_metric: '99.4% (synthetic leakage)',
      v2_metric: '89.24% acc / 92.54% bal acc',
    },
  ],
};

function makeSensorStatuses() {
  return SIGNALS_17.map((s) => {
    if (s === 'MAP') {
      return {
        sensor_name: 'MAP',
        actual_reading: -2.45,
        status: 'Abnormal',
        role_in_diagnosis: 'primary_fault_driver',
        diagnosability_tier: 'strongly_diagnosable',
        expected_healthy_baseline: {
          cross_sensor_expected: -0.25,
          operating_point_expected: -0.30,
          operating_point_iqr: '[-0.50, -0.05]',
        },
        measured_deviation: {
          cross_sensor_residual_z: -5.12,
          operating_point_residual_z: -4.2,
          raw_delta_vs_xs_expected: -2.2,
          healthy_threshold_p95_z: 1.9,
          healthy_threshold_p99_z: 3.1,
        },
        explanation: 'MAP reading is markedly lower than cross-sensor intake expectation.',
        possible_causes: ['Boost leak in charge pipe', 'VGT actuator stuck open'],
        recommended_inspection: ['Pressure-test intercooler piping'],
        suggested_actions: ['Inspect turbo outlet hose & clamps'],
        maintenance_priority: 'High',
      };
    }
    if (s === 'MAF') {
      return {
        sensor_name: 'MAF',
        actual_reading: 0.12,
        status: 'Watch',
        role_in_diagnosis: 'watch_elevation',
        diagnosability_tier: 'strongly_diagnosable',
        expected_healthy_baseline: {
          cross_sensor_expected: 0.55,
          operating_point_expected: 0.5,
          operating_point_iqr: '[0.20, 0.80]',
        },
        measured_deviation: {
          cross_sensor_residual_z: -2.15,
          operating_point_residual_z: -1.1,
          raw_delta_vs_xs_expected: -0.43,
          healthy_threshold_p95_z: 1.85,
          healthy_threshold_p99_z: 3.0,
        },
        explanation: 'MAF residual exceeds 95th percentile watch threshold.',
        possible_causes: ['Intake restriction'],
        recommended_inspection: ['Inspect air filter element'],
        suggested_actions: ['Verify MAF wiring'],
        maintenance_priority: 'Medium',
      };
    }
    return {
      sensor_name: s,
      actual_reading: 0.05,
      status: 'Normal',
      role_in_diagnosis:
        s === 'EngRPM' || s === 'EngTq' ? 'operating_reference_driver' : 'within_tolerance',
      diagnosability_tier: 'operating_point_context',
      expected_healthy_baseline: { cross_sensor_expected: 0.0, operating_point_expected: 0.0 },
      measured_deviation: { cross_sensor_residual_z: 0.12, operating_point_residual_z: 0.1 },
      explanation: `${s} matches expected baseline.`,
      possible_causes: [],
      recommended_inspection: [],
      suggested_actions: [],
      maintenance_priority: 'Low',
    };
  });
}

describe('AutoGuard AI V2 Redesigned Frontend', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.getHealth.mockResolvedValue({
      status: 'ok',
      api_version: '2.0.0',
      counts: { predictions: 4 },
    });
    api.listEngines.mockResolvedValue({
      engines: [
        { engine_id: 'ENG-001', name: 'Unit 1', status: 'Healthy' },
        { engine_id: 'ENG-TEST-EMPTY', name: 'Unit 2', status: 'Healthy' },
      ],
    });
    api.getSensorSchema.mockResolvedValue({
      supported_signals: SIGNALS_17.map((name) => ({
        name,
        scale: 'standardized_z_score_approx_[-15,15]',
      })),
    });
    api.getSensorCapabilities.mockResolvedValue({ capabilities: {} });
    api.getPresets.mockResolvedValue({
      presets: {
        Healthy: {
          label: 'Healthy Baseline (15-step)',
          ground_truth_label: 'Healthy',
          steps: [Object.fromEntries(SIGNALS_17.map((s) => [s, 0.15]))],
        },
      },
    });
    api.getMetrics.mockResolvedValue(MOCK_METRICS);
    api.predict.mockResolvedValue({
      prediction_id: 99,
      engine_id: 'ENG-001',
      diagnostic_timestamp: '2026-11-12T16:15:00.123Z',
      data_source: 'manual_workbench',
      binary_prediction: 'Faulty',
      fault_probability: 0.91,
      multiclass_prediction: 'MAPLowDrift_70',
      multiclass_confidence: 0.84,
      confidence_level: 'High Confidence',
      class_probabilities: { MAPLowDrift_70: 0.84, Healthy: 0.09, ExLeak_120: 0.07 },
      model_disagreement: false,
      uncertainty_warnings: [],
      context_mode: 'sequence_buffer',
      sequence_length_used: 15,
      history_buffer_used: true,
      history_records_used: 14,
      sensor_scale_detected: 'standardized_z_score',
      warnings: [],
      top_deviating_sensors: [
        { sensor: 'MAP', z_score_value: -2.45, absolute_z: 2.45, abs_z: 2.45 },
      ],
      sensor_diagnostics: {
        overall_sensor_diagnostic_summary: '1 Abnormal sensor detected (MAP).',
        abnormal_sensor_count: 1,
        sensor_statuses: makeSensorStatuses(),
      },
      predictive_maintenance: {
        detected_or_suspected_fault: 'MAPLowDrift_70',
        maintenance_priority: 'High',
        maintenance_ticket_id: 12,
        recommended_inspection: ['Inspect boost hoses'],
        suggested_maintenance_actions: ['Replace cracked charge hose'],
        explanation: 'Low MAP relative to RPM/MAF points to boost leak or drift.',
      },
    });
    api.getForecastRequirements.mockResolvedValue({
      minimum_required_steps: 5,
      recommended_steps: 10,
      horizons: [1, 3, 5, 10],
      validation_and_test_metrics: {
        1: { r2: 0.91, mae: 0.14 },
        3: { r2: 0.86, mae: 0.19 },
        5: { r2: 0.81, mae: 0.24 },
        10: { r2: 0.69, mae: 0.33 },
      },
    });
    api.getMonitoringStream.mockResolvedValue({
      total_stored: 2,
      readings: [
        {
          id: 1,
          recorded_at: '2026-11-12T16:00:00.100Z',
          source: 'manual_workbench',
          readings: { EngRPM: 0.1, MAP: 0.0 },
        },
        {
          id: 2,
          recorded_at: '2026-11-12T16:01:00.200Z',
          source: 'manual_workbench',
          readings: { EngRPM: 0.2, MAP: -0.1 },
        },
      ],
      stream_audit: { total_readings: 2, hardware_connected: false, sources: { manual_workbench: 2 } },
    });
    api.listForecastHistory.mockResolvedValue({ forecasts: [] });
    api.getForecastVerifications.mockResolvedValue({ verifications: [] });
  });

  it('renders collapsible left sidebar, strictly 17 supported inputs, Accuracy Summary on Workbench without detailed toggle, and full Detailed Model Performance in Analytics & Audit', async () => {
    const user = userEvent.setup();
    render(<App />);

    // Diagnostic Workbench immediately displays Offline Chronological Test Accuracy summary
    await waitFor(() => {
      expect(screen.getAllByText(/89\.24% Binary Screening Accuracy/i)[0]).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Untouched Chronological Test Split/i)[0]).toBeInTheDocument();
    expect(screen.getAllByText(/These are offline benchmark evaluation results/i)[0]).toBeInTheDocument();

    // Verify detailed comparison button is NOT present on Diagnostic Workbench
    expect(screen.queryByRole('button', { name: /Detailed Model Evaluation & V1 Comparison/i })).not.toBeInTheDocument();

    // Sidebar 5 routes exist
    const sidebar = screen.getByLabelText('Primary Sidebar');
    expect(within(sidebar).getByText('Diagnostic Workbench')).toBeInTheDocument();
    expect(within(sidebar).getByText('Future Forecasting')).toBeInTheDocument();
    expect(within(sidebar).getByText('Digital Twin & Stream')).toBeInTheDocument();
    expect(within(sidebar).getByText('History & Maintenance')).toBeInTheDocument();
    expect(within(sidebar).getByText('Analytics & Audit')).toBeInTheDocument();

    // Collapse sidebar works
    await user.click(screen.getByRole('button', { name: /Collapse sidebar/i }));
    expect(sidebar.className).toContain('collapsed');
    await user.click(screen.getByRole('button', { name: /Expand sidebar/i }));
    expect(sidebar.className).not.toContain('collapsed');

    // Strictly 17 supported signals exist, NO ExPrs, NO CHT/FuelFlow/OilTemp/Vibration/Battery/Alternator, NO RUL
    for (const sig of SIGNALS_17) {
      expect(screen.getByLabelText(sig)).toBeInTheDocument();
    }
    expect(screen.queryByLabelText('ExPrs')).not.toBeInTheDocument();
    expect(screen.queryByText(/Unsupported Telemetry/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Remaining Useful Life/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/\bRUL\b/)).not.toBeInTheDocument();

    // Navigate to Analytics & Audit where Detailed Model Evaluation button and full comparisons live
    await user.click(within(sidebar).getByText('Analytics & Audit'));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Detailed Model Evaluation & V1 Comparison/i })).toBeInTheDocument();
    });

    // Expandable Detailed Model Evaluation & V1 Comparison toggle works in Analytics & Audit
    await user.click(
      screen.getByRole('button', { name: /Detailed Model Evaluation & V1 Comparison/i })
    );
    expect(screen.getByText('99.4% (synthetic leakage)')).toBeInTheDocument();
  });

  it('keeps cleared inputs blank (never auto-zeros) and handles multi-open sensor accordion switching', async () => {
    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByLabelText('MAP')).toBeInTheDocument();
    });

    const rpmInput = screen.getByLabelText('EngRPM');
    const mapInput = screen.getByLabelText('MAP');
    expect(rpmInput.value).toBe('');
    expect(mapInput.value).toBe('');

    await user.type(rpmInput, '0.25');
    await user.type(mapInput, '-2.45');
    expect(rpmInput.value).toBe('0.25');

    // Clear resets back to blank '', not 0
    await user.click(screen.getByRole('button', { name: /^Clear$/i }));
    expect(rpmInput.value).toBe('');

    // Open Developer Test Bench to load dataset preset & Run Prediction to test multi-open accordion
    await user.click(screen.getByRole('button', { name: /Developer Test Bench/i }));
    await user.click(screen.getByRole('button', { name: /Load Preset \(15 steps\)/i }));
    await user.click(screen.getByRole('button', { name: /Run Engine & Sensor Diagnosis/i }));

    await waitFor(() => {
      expect(screen.getByText(/Individual Sensor Statuses \(17 Supported Signals\)/i)).toBeInTheDocument();
    });

    // Click MAP -> expands MAP details
    const mapRowBtn = screen.getByRole('button', { name: /Inspect sensor MAP/i });
    await user.click(mapRowBtn);
    expect(mapRowBtn).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(/Inspect turbo outlet hose & clamps/i)).toBeInTheDocument();

    // Click MAF -> both MAP and MAF remain open simultaneously (multi-open supported!)
    const mafRowBtn = screen.getByRole('button', { name: /Inspect sensor MAF/i });
    await user.click(mafRowBtn);
    expect(mafRowBtn).toHaveAttribute('aria-expanded', 'true');
    expect(mapRowBtn).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(/Verify MAF wiring/i)).toBeInTheDocument();

    // Collapse All closes both
    await user.click(screen.getByRole('button', { name: /Collapse All/i }));
    expect(mapRowBtn).toHaveAttribute('aria-expanded', 'false');
    expect(mafRowBtn).toHaveAttribute('aria-expanded', 'false');

    // Expand All re-opens all visible sensors
    await user.click(screen.getByRole('button', { name: /Expand All/i }));
    expect(mapRowBtn).toHaveAttribute('aria-expanded', 'true');
    expect(mafRowBtn).toHaveAttribute('aria-expanded', 'true');
  });

  it('blocks production forecast when selected engine has fewer than 5 chronological readings', async () => {
    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Future Forecasting')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: 'Future Forecasting' }));

    await waitFor(() => {
      expect(screen.getByText(/Insufficient History for ENG-001/i)).toBeInTheDocument();
    });
    const runFcBtn = screen.getByRole('button', { name: /Forecast ENG-001 \(\+1\/\+3\/\+5\/\+10\)/i });
    expect(runFcBtn).toBeDisabled();
  });

  it('supports multi-engine switching, data refresh, and hot engine registration', async () => {
    const user = userEvent.setup();
    api.listEngines.mockResolvedValue({
      engines: [
        { engine_id: 'ENG-001', name: 'Fleet Engine Alpha', reading_count: 6 },
        { engine_id: 'ENG-002', name: 'Fleet Engine Beta', reading_count: 6 },
      ],
    });
    api.createOrUpdateEngine.mockResolvedValue({
      engine: {
        engine_id: 'ENG-003',
        name: 'Fleet Engine Gamma',
        engine_model: 'Automotive Diesel Engine V2 (17-Signal RDE)',
        location: 'Diagnostic Bay 3',
        manufacturer: 'OEM Spec',
      },
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByLabelText(/Select Registered Engine:/i)).toBeInTheDocument();
    });

    const engineSelect = screen.getByLabelText(/Select Registered Engine:/i);
    expect(engineSelect).toHaveValue('ENG-001');

    // Switch to ENG-002
    await user.selectOptions(engineSelect, 'ENG-002');
    expect(engineSelect).toHaveValue('ENG-002');

    // Click "+ Engine" button to hot-register ENG-003
    const addEngineBtn = screen.getByRole('button', { name: /^Engine$/i });
    await user.click(addEngineBtn);

    expect(screen.getByText(/Register New Engine Profile/i)).toBeInTheDocument();

    const modal = screen.getByText(/Register New Engine Profile/i).closest('.modal-card');
    const idInput = within(modal).getByPlaceholderText(/ENG-002/i);
    const nameInput = within(modal).getByPlaceholderText(/Fleet Diesel Unit #2/i);
    fireEvent.change(idInput, { target: { value: 'ENG-003' } });
    fireEvent.change(nameInput, { target: { value: 'Fleet Engine Gamma' } });

    const submitBtn = within(modal).getByRole('button', { name: /Save Engine/i });
    fireEvent.submit(submitBtn.closest('form'));

    await waitFor(() => {
      expect(api.createOrUpdateEngine).toHaveBeenCalledWith(
        expect.objectContaining({
          engine_id: 'ENG-003',
          name: 'Fleet Engine Gamma',
        })
      );
    });
  });
});
