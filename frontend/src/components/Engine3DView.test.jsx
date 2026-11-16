import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Engine3DView, DIESEL_COMPONENTS, SELECTION_CYAN_HEX } from './Engine3DView';

describe('Engine3DView (Interactive 3D Diesel Engine Digital Twin)', () => {
  const zScoreReadings = [
    {
      id: 101,
      recorded_at: '2026-11-13T12:00:00Z',
      source: 'manual',
      input_mode: 'standardized_zscore',
      signals: {
        EngRPM: 0.12,
        EngTq: -0.08,
        MAF: -1.54,
        MAP: 0.25,
        InThrPos: 0.67,
        InTemp: 2.5,
        HPCInPrs: -0.1,
        HPCOutTemp: 0.15,
        LPTOutTemp: 0.05,
        CACOutTemp: 0.02,
        TempEGR: 0.3,
        TempCoEGR: 0.18,
        PrsEGR: 0.42,
        EGR_position_desired: 22.0,
        ExTemp: 0.11,
        O2concEx: -0.04,
        NOxconcEx: 0.09,
      },
    },
  ];

  const physicalReadings = [
    {
      id: 558,
      recorded_at: '2026-11-13T16:40:00Z',
      source: 'manual_physical_bench',
      input_mode: 'physical_measurement',
      raw_inputs: {
        EngRPM: 2000,
        EngTq: 180,
        MAF: 48,
        MAP: 165,
        InThrPos: 85,
        InTemp: 45,
        HPCInPrs: 98,
        HPCOutTemp: 110,
        LPTOutTemp: 300,
        CACOutTemp: 42,
        TempEGR: 280,
        TempCoEGR: 95,
        PrsEGR: 175,
        EGR_position_desired: 22,
        ExTemp: 420,
        O2concEx: 8.5,
        NOxconcEx: 320,
      },
      signals: {
        EngRPM: 0,
        EngTq: 0,
        MAF: 0,
        MAP: 0,
        InThrPos: 0,
        InTemp: 0,
        HPCInPrs: 0,
        HPCOutTemp: 0,
        LPTOutTemp: 0,
        CACOutTemp: 0,
        TempEGR: 0,
        TempCoEGR: 0,
        PrsEGR: 0,
        EGR_position_desired: 22,
        ExTemp: 0,
        O2concEx: 0,
        NOxconcEx: 0,
      },
    },
  ];

  // Real backend array-format subsystems
  const mockTwinArray = {
    engine_id: 'ENG-TEST-001',
    has_telemetry: true,
    last_recorded_at: '2026-11-13T12:00:00Z',
    last_input_mode: 'standardized_zscore',
    current_ml_state: {
      condition: 'Healthy',
      fault_probability: 0.06,
    },
    subsystems: [
      { subsystem_id: 'intake_maf_subsystem', status: 'Normal', health_score: 96.5, residual_rms_z: 0.35 },
      { subsystem_id: 'boost_map_subsystem', status: 'Normal', health_score: 94.0, residual_rms_z: 0.41 },
      { subsystem_id: 'egr_subsystem', status: 'Normal', health_score: 95.2, residual_rms_z: 0.28 },
      { subsystem_id: 'exhaust_subsystem', status: 'Normal', health_score: 97.0, residual_rms_z: 0.22 },
    ],
    sensor_diagnostics: {
      sensor_statuses: [
        { sensor_name: 'EngRPM', status: 'Normal' },
        { sensor_name: 'EngTq', status: 'Normal' },
        { sensor_name: 'MAF', status: 'Normal' },
        { sensor_name: 'MAP', status: 'Normal' },
        { sensor_name: 'InThrPos', status: 'Normal' },
        { sensor_name: 'InTemp', status: 'Normal' },
        { sensor_name: 'ExTemp', status: 'Normal' },
        { sensor_name: 'NOxconcEx', status: 'Normal' },
      ],
    },
    unavailable_channels: [
      { name: 'OilPrs', label: 'Engine Oil Pressure' },
      { name: 'FuelFlow', label: 'Fuel Flow Rate' },
    ],
  };

  it('renders Section 8 title, spatial twin badge, and diesel description', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    expect(screen.getByText(/Interactive 3D Diesel Engine Digital Twin/i)).toBeInTheDocument();
    expect(screen.getByText(/Section 8 · Spatial Twin/i)).toBeInTheDocument();
    expect(screen.getByText(/Automotive Diesel Engine/i)).toBeInTheDocument();
  });

  it('renders all 11 automotive diesel component navigation chips', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    expect(DIESEL_COMPONENTS).toHaveLength(11);
    DIESEL_COMPONENTS.forEach((comp) => {
      expect(screen.getAllByText(comp.name).length).toBeGreaterThanOrEqual(1);
    });
  });

  it('keeps selection highlight cyan and orthogonal to component health (never turns unmetered green)', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    // Click Engine Block (base assembly without dedicated subsystem model)
    const blockChip = screen.getByRole('button', { name: /Engine Block, Crankcase & Sump/i });
    fireEvent.click(blockChip);

    expect(blockChip).toHaveAttribute('data-selected', 'true');
    expect(blockChip).toHaveAttribute('data-health-status', 'unmetered');
    expect(blockChip.style.border).toContain('rgb(34, 211, 238)'); // #22d3ee cyan
    expect(SELECTION_CYAN_HEX).toBe('#22d3ee');

    // Inspector must keep Grey/Insufficient Evidence status rather than turning Normal/Green
    expect(screen.getByTestId('inspector-health-badge')).toHaveTextContent(/Unmetered \/ Insufficient Evidence/i);
    expect(screen.getByText(/Insufficient Evidence for Component-Level Diagnosis\./i)).toBeInTheDocument();
  });

  it('displays Sensor Data Unavailable. for unmetered channels on Common Rail and Block', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    const railChip = screen.getByRole('button', { name: /Common Rail High-Pressure Fuel Rail/i });
    fireEvent.click(railChip);

    expect(screen.getByText(/Uninstrumented Channels — Sensor Data Unavailable\./i)).toBeInTheDocument();
    expect(screen.getByText(/FuelFlow are not instrumented on this test bench/i)).toBeInTheDocument();
  });

  it('displays standardized z-scores in z-score (σ) without attaching physical units', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    const mafChip = screen.getByRole('button', { name: /Air Intake Duct, MAF & Throttle Body/i });
    fireEvent.click(mafChip);

    const mafBox = screen.getByTestId('inspector-signal-MAF');
    expect(mafBox).toHaveTextContent('-1.540 z-score (σ)');
    expect(mafBox).not.toHaveTextContent('g/s');

    const thrBox = screen.getByTestId('inspector-signal-InThrPos');
    expect(thrBox).toHaveTextContent('0.670 z-score (σ)');
    expect(thrBox).not.toHaveTextContent('%');

    const egrChip = screen.getByRole('button', { name: /High-Pressure EGR Valve Assembly/i });
    fireEvent.click(egrChip);
    expect(screen.getByTestId('inspector-signal-EGR_position_desired')).toHaveTextContent('22.00 % (0–75 raw)');
  });

  it('displays physical measurements with engineering units and calibrated z-score in physical mode', () => {
    const physTwin = {
      ...mockTwinArray,
      last_input_mode: 'physical_measurement',
      last_raw_inputs: physicalReadings[0].raw_inputs,
    };

    render(
      <Engine3DView
        twin={physTwin}
        streamData={{ count: 1, total_stored: 5, readings: physicalReadings }}
        selectedEngineId="ENG-001"
        isSimulated={false}
      />
    );

    expect(screen.getByText('Physical Units Mode')).toBeInTheDocument();
    const mafChip = screen.getByRole('button', { name: /Air Intake Duct, MAF & Throttle Body/i });
    fireEvent.click(mafChip);

    const mafBox = screen.getByTestId('inspector-signal-MAF');
    expect(mafBox).toHaveTextContent('48.00 g/s');
    expect(mafBox).toHaveTextContent(/Calibrated model z: 0\.000 σ/i);
  });

  it('reflects abnormal sensor residual from backend array subsystems and sensor_statuses', () => {
    const faultTwin = {
      ...mockTwinArray,
      subsystems: [
        { subsystem_id: 'intake_maf_subsystem', status: 'Abnormal', health_score: 42.0, residual_rms_z: 3.1 },
        { subsystem_id: 'boost_map_subsystem', status: 'Normal', health_score: 94.0, residual_rms_z: 0.4 },
      ],
      sensor_diagnostics: {
        sensor_statuses: [{ sensor_name: 'MAF', status: 'Abnormal' }],
      },
    };

    render(
      <Engine3DView
        twin={faultTwin}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={false}
      />
    );

    const mafChip = screen.getByRole('button', { name: /Air Intake Duct, MAF & Throttle Body/i });
    fireEvent.click(mafChip);

    expect(mafChip).toHaveAttribute('data-health-status', 'abnormal');
    expect(screen.getByTestId('inspector-health-badge')).toHaveTextContent(/Abnormal \/ Suspected Fault/i);
    expect(screen.getByText(/Direct sensor residual deviation detected in MAF/i)).toBeInTheDocument();
  });

  it('shows insufficient evidence and unavailable sensor notice when engine has no telemetry', () => {
    render(
      <Engine3DView
        twin={{ has_telemetry: false, subsystems: [] }}
        streamData={{ count: 0, total_stored: 0, readings: [] }}
        selectedEngineId="ENG-EMPTY"
        isSimulated={false}
      />
    );

    expect(screen.getByText(/Insufficient Evidence for Component-Level Diagnosis\./i)).toBeInTheDocument();
    expect(screen.getAllByText('Sensor Data Unavailable.').length).toBeGreaterThanOrEqual(1);
  });

  it('renders SIMULATED DATA badge and interactive camera controls', () => {
    render(
      <Engine3DView
        twin={mockTwinArray}
        streamData={{ count: 1, total_stored: 5, readings: zScoreReadings }}
        selectedEngineId="ENG-TEST-001"
        isSimulated={true}
      />
    );

    expect(screen.getByText('SIMULATED DATA')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Reset View/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Turntable Active/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Exploded View/i })).toBeInTheDocument();
  });
});
