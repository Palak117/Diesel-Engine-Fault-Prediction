import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import {
  AlertTriangle,
  Box,
  Cpu,
  Eye,
  Layers,
  Maximize2,
  RotateCcw,
  RotateCw,
  ShieldAlert,
} from 'lucide-react';

// Physical engineering units (used strictly when input_mode === 'physical_measurement')
export const PHYSICAL_SIGNAL_UNITS = {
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

const HEALTH_STYLE = {
  normal: {
    status: 'normal',
    label: 'Normal',
    colorHex: '#10b981',
    colorThree: 0x10b981,
  },
  watch: {
    status: 'watch',
    label: 'Needs Attention',
    colorHex: '#f59e0b',
    colorThree: 0xf59e0b,
  },
  abnormal: {
    status: 'abnormal',
    label: 'Abnormal / Suspected Fault',
    colorHex: '#ef4444',
    colorThree: 0xef4444,
  },
  unmetered: {
    status: 'unmetered',
    label: 'Unmetered / Insufficient Evidence',
    colorHex: '#64748b',
    colorThree: 0x64748b,
  },
};

export const SELECTION_CYAN_HEX = '#22d3ee';
const SELECTION_CYAN_THREE = 0x22d3ee;

// Complete 11-Assembly Automotive Inline-4 Turbocharged Common-Rail Diesel Specification
export const DIESEL_COMPONENTS = [
  {
    id: 'engine_block',
    name: 'Engine Block, Crankcase & Sump',
    subsystem: 'block_crank',
    hasDedicatedSubsystemModel: false,
    signalRole: 'Related Operating Telemetry',
    sensors: ['EngRPM', 'EngTq'],
    unmetered: ['OilPrs', 'OilTemp', 'Vibration'],
    description:
      'Inline-4 cast-iron cylinder block with four honed bore sleeves, crankshaft counterweight assembly, front serpentine accessory belt drive, rear ring-gear flywheel, and lower oil sump.',
    explodeOffset: [0, -0.58, 0],
  },
  {
    id: 'cylinder_head',
    name: 'Cylinder Head & DOHC Valve Cover',
    subsystem: 'cylinder_head',
    hasDedicatedSubsystemModel: false,
    signalRole: 'Related Operating Telemetry',
    sensors: ['InTemp', 'ExTemp'],
    unmetered: ['CHT'],
    description:
      'Cross-flow 16-valve aluminum DOHC cylinder head casting with overhead cam cover, breather tower, glow/injector wells, and thermal boundary ports.',
    explodeOffset: [0, 1.28, 0],
  },
  {
    id: 'common_rail',
    name: 'Common Rail High-Pressure Fuel Rail',
    subsystem: 'fuel_injection',
    hasDedicatedSubsystemModel: false,
    signalRole: 'Related Operating Telemetry',
    sensors: ['EngTq', 'NOxconcEx'],
    unmetered: ['FuelFlow'],
    description:
      'Forged high-pressure diesel accumulator rail with four stainless delivery pipes feeding four top-mounted common-rail injectors and rail pressure control regulator.',
    explodeOffset: [-0.08, 1.98, 0.72],
  },
  {
    id: 'air_intake',
    name: 'Air Intake Duct, MAF & Throttle Body',
    subsystem: 'intake_maf_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['MAF', 'InThrPos', 'InTemp', 'HPCInPrs'],
    unmetered: [],
    description:
      'Pleated airbox, hot-film Mass Air Flow (MAF) metering housing, molded intake snorkel hose, and electronic intake throttle body regulating fresh charge flow.',
    explodeOffset: [-0.95, 0.72, 1.95],
  },
  {
    id: 'intake_manifold',
    name: 'Intake Manifold Plenum & 4 Runners',
    subsystem: 'intake_maf_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['MAP', 'InTemp', 'InThrPos', 'MAF'],
    unmetered: [],
    description:
      'Swirl-port pressurized cast-aluminum intake plenum with four curved cylinder head runners, boost pressure transducer (MAP), and manifold air temperature probe.',
    explodeOffset: [0, 0.56, 1.72],
  },
  {
    id: 'turbocharger',
    name: 'Turbocharger (Compressor & VGT Turbine)',
    subsystem: 'boost_map_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['HPCInPrs', 'HPCOutTemp', 'MAP', 'LPTOutTemp'],
    unmetered: [],
    description:
      'Variable-geometry exhaust turbine volute coupled via oil-cooled center housing to an aluminum high-pressure compressor snail housing driving boost generation.',
    explodeOffset: [0.18, 0.24, -1.95],
  },
  {
    id: 'intercooler',
    name: 'Charge Air Cooler (Intercooler)',
    subsystem: 'boost_map_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['CACOutTemp', 'HPCOutTemp', 'MAP', 'InTemp'],
    unmetered: [],
    description:
      'Front-mounted bar-and-plate aluminum charge-air heat exchanger with hot and cold cast end tanks and pressurized charge piping from compressor to throttle body.',
    explodeOffset: [-2.05, -0.15, 0],
  },
  {
    id: 'exhaust_manifold',
    name: '4-into-1 Cast Exhaust Manifold',
    subsystem: 'exhaust_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['ExTemp', 'PrsEGR', 'O2concEx'],
    unmetered: [],
    description:
      'High-nickel cast-iron exhaust runners converging from all four exhaust ports into the VGT turbine inlet flange and EGR take-off port.',
    explodeOffset: [0, 0.44, -1.28],
  },
  {
    id: 'egr_valve',
    name: 'High-Pressure EGR Valve Assembly',
    subsystem: 'egr_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['EGR_position_desired', 'PrsEGR', 'TempEGR'],
    unmetered: [],
    description:
      'Electrically actuated proportional Exhaust Gas Recirculation valve metering hot exhaust gas flow to suppress combustion flame temperature and NOx formation.',
    explodeOffset: [0.95, 0.78, -1.55],
  },
  {
    id: 'egr_cooler',
    name: 'EGR Cooler Heat Exchanger',
    subsystem: 'egr_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['TempCoEGR', 'TempEGR', 'PrsEGR'],
    unmetered: [],
    description:
      'Stainless shell-and-tube liquid-cooled EGR heat exchanger with return crossover pipe cooling recirculated exhaust gas prior to intake plenum mixing.',
    explodeOffset: [1.45, 0.92, -0.62],
  },
  {
    id: 'exhaust_aftertreatment',
    name: 'Exhaust Downpipe, DPF & Emission Sensors',
    subsystem: 'exhaust_subsystem',
    hasDedicatedSubsystemModel: true,
    signalRole: 'Directly Measured',
    sensors: ['LPTOutTemp', 'O2concEx', 'NOxconcEx', 'ExTemp'],
    unmetered: [],
    description:
      'Flexible corrugated turbine downpipe feeding a stainless DOC/DPF/SCR aftertreatment canister instrumented with wideband O2 lambda, NOx, and downstream EGT probes.',
    explodeOffset: [2.15, -0.12, -1.32],
  },
];

function normalizeSubsystemMap(subsystems) {
  if (!subsystems) return {};
  if (Array.isArray(subsystems)) {
    const map = {};
    subsystems.forEach((item) => {
      if (item && item.subsystem_id) {
        map[item.subsystem_id] = item;
      }
    });
    return map;
  }
  if (typeof subsystems === 'object') {
    return subsystems;
  }
  return {};
}

function buildSensorStatusMap(twin) {
  const map = {};
  const diagList = twin?.sensor_diagnostics?.sensor_statuses;
  if (Array.isArray(diagList)) {
    diagList.forEach((s) => {
      if (s?.sensor_name) {
        map[s.sensor_name] = s.status;
      }
    });
  }
  const abnList = twin?.sensor_diagnostics?.abnormal_sensors || twin?.abnormal_sensors;
  if (Array.isArray(abnList)) {
    abnList.forEach((s) => {
      if (s?.sensor_name && !map[s.sensor_name]) {
        map[s.sensor_name] = s.status || 'Abnormal';
      }
    });
  }
  const subs = normalizeSubsystemMap(twin?.subsystems);
  Object.values(subs).forEach((sub) => {
    if (sub?.sensors && typeof sub.sensors === 'object') {
      Object.entries(sub.sensors).forEach(([sig, sv]) => {
        if (sv?.status && !map[sig]) {
          map[sig] = sv.status;
        }
      });
    }
  });
  return map;
}

function extractModelZSignals(twin, latestReading) {
  const out = {};
  const subs = normalizeSubsystemMap(twin?.subsystems);
  Object.values(subs).forEach((sub) => {
    if (sub?.sensors && typeof sub.sensors === 'object') {
      Object.entries(sub.sensors).forEach(([sig, sv]) => {
        if (sv && sv.value !== undefined && sv.value !== null) {
          out[sig] = Number(sv.value);
        }
      });
    }
  });
  if (twin?.operating_point) {
    Object.entries(twin.operating_point).forEach(([sig, val]) => {
      if (out[sig] === undefined && val !== undefined && val !== null) {
        out[sig] = Number(val);
      }
    });
  }
  if (latestReading?.signals) {
    Object.entries(latestReading.signals).forEach(([sig, val]) => {
      if (val !== undefined && val !== null) {
        out[sig] = Number(val);
      }
    });
  }
  return out;
}

function formatTsUtc(ts) {
  if (!ts) return 'No stored telemetry';
  return `${String(ts).replace('T', ' ').slice(0, 23)} UTC`;
}

export function Engine3DView({ twin, streamData, selectedEngineId, isSimulated, inputMode: propInputMode }) {
  const mountRef = useRef(null);
  const sceneRef = useRef(null);
  const rendererRef = useRef(null);
  const cameraRef = useRef(null);
  const controlsRef = useRef(null);
  const groupsRef = useRef({});
  const selectionOutlineRef = useRef(null);
  const animFrameRef = useRef(null);
  const autoRotateRef = useRef(true);
  const explodedRef = useRef(false);
  const selectedIdRef = useRef('turbocharger');

  const [selectedId, setSelectedId] = useState('turbocharger');
  const [hoveredId, setHoveredId] = useState(null);
  const [autoRotate, setAutoRotate] = useState(true);
  const [exploded, setExploded] = useState(false);
  const [webglError, setWebglError] = useState(null);

  useEffect(() => {
    autoRotateRef.current = autoRotate;
  }, [autoRotate]);

  useEffect(() => {
    explodedRef.current = exploded;
  }, [exploded]);

  useEffect(() => {
    selectedIdRef.current = selectedId;
  }, [selectedId]);

  const readings = streamData?.readings || [];
  const latestReading = readings.length > 0 ? readings[readings.length - 1] : null;
  const hasAnyTelemetry = Boolean(
    twin && (twin.has_telemetry === true || latestReading || twin.last_recorded_at || twin.current_ml_state)
  );

  const inputMode = propInputMode || latestReading?.input_mode || twin?.last_input_mode || 'standardized_zscore';
  const isPhysicalMode = inputMode === 'physical_measurement';
  const rawInputs = latestReading?.raw_inputs || twin?.last_raw_inputs || {};
  const modelZSignals = useMemo(() => extractModelZSignals(twin, latestReading), [twin, latestReading]);
  const lastUpdatedTs = latestReading?.recorded_at || twin?.last_recorded_at || null;

  // Derive evidence-based component health statuses strictly from backend diagnostics & bound telemetry
  const componentStatuses = useMemo(() => {
    const subs = normalizeSubsystemMap(twin?.subsystems);
    const sensorStatuses = buildSensorStatusMap(twin);
    const result = {};

    DIESEL_COMPONENTS.forEach((comp) => {
      if (!hasAnyTelemetry) {
        result[comp.id] = {
          ...HEALTH_STYLE.unmetered,
          reason: 'Insufficient Evidence for Component-Level Diagnosis.',
        };
        return;
      }

      const boundAbnormal = comp.sensors.filter(
        (sig) => String(sensorStatuses[sig] || '').toLowerCase() === 'abnormal'
      );
      const boundWatch = comp.sensors.filter(
        (sig) => String(sensorStatuses[sig] || '').toLowerCase() === 'watch'
      );

      // Base structural / fuel components have NO dedicated subsystem ML model in the 17-signal dataset
      if (!comp.hasDedicatedSubsystemModel) {
        if (boundAbnormal.length > 0) {
          result[comp.id] = {
            ...HEALTH_STYLE.abnormal,
            reason: `Related operating telemetry deviation detected (${boundAbnormal.join(', ')}); direct ${comp.unmetered.join(', ')} channel(s) remain uninstrumented.`,
          };
          return;
        }
        if (boundWatch.length > 0) {
          result[comp.id] = {
            ...HEALTH_STYLE.watch,
            reason: `Related operating telemetry borderline (${boundWatch.join(', ')}); direct ${comp.unmetered.join(', ')} channel(s) remain uninstrumented.`,
          };
          return;
        }
        result[comp.id] = {
          ...HEALTH_STYLE.unmetered,
          reason: 'Insufficient Evidence for Component-Level Diagnosis.',
        };
        return;
      }

      // Instrumented subsystems rely on subsystem ML diagnostics + direct sensor residual evidence
      const subObj = subs[comp.subsystem];
      const subStatus = String(subObj?.status || '').toLowerCase();

      if (boundAbnormal.length > 0 || subStatus === 'abnormal') {
        result[comp.id] = {
          ...HEALTH_STYLE.abnormal,
          reason:
            boundAbnormal.length > 0
              ? `Direct sensor residual deviation detected in ${boundAbnormal.join(', ')}.`
              : `Subsystem (${comp.subsystem}) reported Abnormal physics-residual score.`,
        };
        return;
      }

      if (boundWatch.length > 0 || subStatus === 'watch') {
        result[comp.id] = {
          ...HEALTH_STYLE.watch,
          reason:
            boundWatch.length > 0
              ? `Minor signal residual elevation observed in ${boundWatch.join(', ')}.`
              : `Subsystem (${comp.subsystem}) operating in Watch boundary.`,
        };
        return;
      }

      const hasVerifiedSensorData =
        subStatus === 'normal' || comp.sensors.some((sig) => modelZSignals[sig] !== undefined || sensorStatuses[sig]);

      if (hasVerifiedSensorData) {
        result[comp.id] = {
          ...HEALTH_STYLE.normal,
          reason: 'Measured component signals match nominal V2 diesel physics baseline.',
        };
      } else {
        result[comp.id] = {
          ...HEALTH_STYLE.unmetered,
          reason: 'Insufficient Evidence for Component-Level Diagnosis.',
        };
      }
    });

    return result;
  }, [twin, hasAnyTelemetry, modelZSignals]);

  const statusesRef = useRef(componentStatuses);
  useEffect(() => {
    statusesRef.current = componentStatuses;
  }, [componentStatuses]);

  // Build detailed inline-4 turbocharged common-rail diesel Three.js geometry once on mount
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return undefined;

    let renderer;
    let scene;
    let camera;
    let controls;

    try {
      const width = container.clientWidth || 720;
      const height = container.clientHeight || 500;

      scene = new THREE.Scene();
      scene.background = new THREE.Color(0x0b1220);
      scene.fog = new THREE.FogExp2(0x0b1220, 0.032);
      sceneRef.current = scene;

      camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
      camera.position.set(5.9, 3.35, 6.25);
      cameraRef.current = camera;

      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
      renderer.setSize(width, height);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      rendererRef.current = renderer;

      container.innerHTML = '';
      container.appendChild(renderer.domElement);

      controls = new OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true;
      controls.dampingFactor = 0.075;
      controls.minDistance = 2.6;
      controls.maxDistance = 14.0;
      controls.target.set(0.0, 0.22, 0.0);
      controlsRef.current = controls;

      // Studio workshop lighting: balanced multi-angle illumination for realistic metallic shading
      scene.add(new THREE.HemisphereLight(0xf1f5f9, 0x1e293b, 1.1));

      const keyLight = new THREE.DirectionalLight(0xffffff, 1.6);
      keyLight.position.set(5.5, 8.2, 5.8);
      keyLight.castShadow = true;
      keyLight.shadow.mapSize.width = 1024;
      keyLight.shadow.mapSize.height = 1024;
      scene.add(keyLight);

      const frontFill = new THREE.DirectionalLight(0xd1d5db, 0.95);
      frontFill.position.set(-4.5, 5.2, 5.5);
      scene.add(frontFill);

      const rimLight = new THREE.DirectionalLight(0xb0bec5, 0.75);
      rimLight.position.set(-5.8, 3.6, -5.2);
      scene.add(rimLight);

      const underFill = new THREE.PointLight(0x94a3b8, 0.45, 12);
      underFill.position.set(0.5, -1.6, -1.2);
      scene.add(underFill);

      // Workshop ground grid
      const grid = new THREE.GridHelper(12, 24, 0x1e293b, 0x162032);
      grid.position.y = -1.62;
      scene.add(grid);

      const engineRoot = new THREE.Group();
      scene.add(engineRoot);

      const createdGeometries = [];
      const createdMaterials = [];
      const trackGeo = (g) => {
        createdGeometries.push(g);
        return g;
      };
      const trackMat = (m) => {
        createdMaterials.push(m);
        return m;
      };

      const makeMat = (hex, metalness = 0.74, roughness = 0.34, extra = {}) =>
        trackMat(
          new THREE.MeshStandardMaterial({
            color: hex,
            metalness,
            roughness,
            ...extra,
          })
        );

      const makeComponentGroup = (compId, offset = [0, 0, 0]) => {
        const grp = new THREE.Group();
        grp.userData.compId = compId;
        grp.userData.basePos = new THREE.Vector3(...offset);
        grp.position.copy(grp.userData.basePos);
        groupsRef.current[compId] = grp;
        engineRoot.add(grp);
        return grp;
      };

      const addMesh = (grp, geo, mat, pos = [0, 0, 0], rot = [0, 0, 0]) => {
        trackGeo(geo);
        const meshMat = trackMat(mat.clone());
        const mesh = new THREE.Mesh(geo, meshMat);
        mesh.position.set(...pos);
        mesh.rotation.set(...rot);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        mesh.userData.compId = grp.userData.compId;
        grp.add(mesh);
        return mesh;
      };

      const addTube = (grp, points, radius, mat, radialSegments = 14) => {
        const curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p)));
        const geo = new THREE.TubeGeometry(curve, 28, radius, radialSegments, false);
        return addMesh(grp, geo, mat);
      };

      const addFlange = (grp, pos, rot, radius = 0.14, depth = 0.05, mat) =>
        addMesh(grp, new THREE.CylinderGeometry(radius, radius, depth, 18), mat, pos, rot);

      const cylX = [-1.05, -0.35, 0.35, 1.05];

      // Consistent realistic metallic graphite grey / silver material palette
      const castGraphiteMat = makeMat(0x69717d, 0.82, 0.35); // Cast engine block, head, manifolds
      const machinedSilverMat = makeMat(0x828b98, 0.88, 0.22); // Machined bores, rail, pipes, flywheel, intercooler
      const deepGraphiteMat = makeMat(0x545c68, 0.72, 0.44); // Sump, belt, timing cover, accessory housing
      const metallicSilverMat = makeMat(0x757e8b, 0.84, 0.30); // Valve cover, plenum, housings, brackets

      // =====================================================================
      // 1. ENGINE BLOCK, CRANKCASE, 4 CYLINDER SLEEVES, BELT DRIVE & FLYWHEEL
      // =====================================================================
      const blockGrp = makeComponentGroup('engine_block');
      const ironMat = castGraphiteMat;
      const machinedSteelMat = machinedSilverMat;
      const beltMat = deepGraphiteMat;
      const sumpMat = deepGraphiteMat;

      // Main sculpted cast-iron block core
      addMesh(blockGrp, new THREE.BoxGeometry(2.85, 0.92, 1.18), ironMat, [0, -0.34, 0]);
      // Structural cooling ribs on intake & exhaust flanks
      for (let i = -3; i <= 3; i += 1) {
        addMesh(blockGrp, new THREE.BoxGeometry(0.06, 0.76, 1.24), ironMat, [i * 0.36, -0.32, 0]);
      }
      // 4 Honed Cylinder Bore Sleeves + Top Piston Crowns visible at deck line
      cylX.forEach((cx) => {
        addMesh(blockGrp, new THREE.CylinderGeometry(0.24, 0.24, 0.96, 24), machinedSteelMat, [cx, -0.28, 0]);
        addMesh(blockGrp, new THREE.CylinderGeometry(0.20, 0.20, 0.12, 20), ironMat, [cx, 0.15, 0]);
      });
      // Crankcase skirt + Tapered Oil Pan Sump + Sump Drain Flange
      addMesh(blockGrp, new THREE.BoxGeometry(2.74, 0.26, 1.08), sumpMat, [0, -0.92, 0]);
      addMesh(blockGrp, new THREE.BoxGeometry(2.54, 0.34, 0.92), sumpMat, [0, -1.20, 0]);
      // Front Timing Cover + Harmonic Balancer + Alternator / Water Pump Pulleys + Serpentine Belt
      addMesh(blockGrp, new THREE.BoxGeometry(0.22, 0.88, 0.98), ironMat, [-1.52, -0.35, 0]);
      addMesh(blockGrp, new THREE.CylinderGeometry(0.28, 0.28, 0.12, 24), machinedSteelMat, [-1.66, -0.58, 0], [0, 0, Math.PI / 2]);
      addMesh(blockGrp, new THREE.CylinderGeometry(0.16, 0.16, 0.12, 20), machinedSteelMat, [-1.66, -0.04, 0.34], [0, 0, Math.PI / 2]);
      addMesh(blockGrp, new THREE.CylinderGeometry(0.14, 0.14, 0.12, 20), machinedSteelMat, [-1.66, -0.14, -0.34], [0, 0, Math.PI / 2]);
      addTube(
        blockGrp,
        [
          [-1.66, -0.84, 0],
          [-1.66, -0.56, 0.28],
          [-1.66, -0.04, 0.48],
          [-1.66, 0.12, 0.32],
          [-1.66, -0.14, -0.46],
          [-1.66, -0.56, -0.28],
          [-1.66, -0.84, 0],
        ],
        0.025,
        beltMat,
        10
      );
      // Rear Heavy Machined Flywheel + Clutch Surface + Starter Ring Gear Rim
      addMesh(blockGrp, new THREE.CylinderGeometry(0.56, 0.56, 0.14, 36), machinedSteelMat, [1.56, -0.54, 0], [0, 0, Math.PI / 2]);
      addMesh(blockGrp, new THREE.TorusGeometry(0.56, 0.04, 12, 36), ironMat, [1.56, -0.54, 0], [0, Math.PI / 2, 0]);

      // =====================================================================
      // 2. DOHC CYLINDER HEAD & SCULPTED VALVE COVER
      // =====================================================================
      const headGrp = makeComponentGroup('cylinder_head');
      const alumMat = metallicSilverMat;
      const valveCoverMat = castGraphiteMat;

      // Cylinder head main deck casting with port bosses
      addMesh(headGrp, new THREE.BoxGeometry(2.88, 0.38, 1.22), alumMat, [0, 0.34, 0]);
      // Valve cover cam housings (twin DOHC humps) + oil filler neck
      addMesh(headGrp, new THREE.BoxGeometry(2.74, 0.24, 1.06), valveCoverMat, [0, 0.64, 0]);
      addMesh(headGrp, new THREE.BoxGeometry(2.68, 0.12, 0.34), valveCoverMat, [0, 0.78, 0.28]);
      addMesh(headGrp, new THREE.BoxGeometry(2.68, 0.12, 0.34), valveCoverMat, [0, 0.78, -0.28]);
      addMesh(headGrp, new THREE.CylinderGeometry(0.11, 0.11, 0.16, 18), machinedSteelMat, [-1.05, 0.86, 0.28]);
      // 4 Injector mounting bosses recessed in center valley
      cylX.forEach((cx) => {
        addMesh(headGrp, new THREE.CylinderGeometry(0.08, 0.09, 0.14, 14), alumMat, [cx, 0.72, 0]);
      });

      // =====================================================================
      // 3. COMMON RAIL HIGH-PRESSURE FUEL RAIL & 4 PIEZO INJECTORS
      // =====================================================================
      const railGrp = makeComponentGroup('common_rail');
      const stainlessMat = machinedSilverMat;
      const brassMat = metallicSilverMat;

      // Main forged fuel accumulator rail running along head intake edge
      addMesh(railGrp, new THREE.CylinderGeometry(0.075, 0.075, 2.48, 22), stainlessMat, [0, 0.92, 0.54], [0, 0, Math.PI / 2]);
      // High-pressure pump housing at front + end rail pressure sensor & control solenoid
      addMesh(railGrp, new THREE.BoxGeometry(0.32, 0.28, 0.32), alumMat, [-1.36, 0.62, 0.64]);
      addTube(railGrp, [[-1.36, 0.75, 0.64], [-1.26, 0.92, 0.54]], 0.032, stainlessMat);
      addMesh(railGrp, new THREE.CylinderGeometry(0.055, 0.055, 0.16, 14), brassMat, [1.30, 0.92, 0.54], [0, 0, Math.PI / 2]);
      // 4 Curved stainless delivery lines sweeping cleanly to 4 vertical diesel injectors
      cylX.forEach((cx) => {
        addMesh(railGrp, new THREE.CylinderGeometry(0.052, 0.044, 0.32, 16), stainlessMat, [cx, 0.88, 0]);
        addMesh(railGrp, new THREE.BoxGeometry(0.11, 0.08, 0.14), brassMat, [cx, 1.05, 0]);
        addTube(
          railGrp,
          [
            [cx, 0.92, 0.54],
            [cx, 1.04, 0.34],
            [cx, 0.98, 0.12],
            [cx, 0.93, 0.0],
          ],
          0.022,
          stainlessMat,
          10
        );
      });

      // =====================================================================
      // 4. AIR INTAKE DUCT, MAF SENSOR HOUSING & ELECTRONIC THROTTLE BODY
      // =====================================================================
      const airGrp = makeComponentGroup('air_intake');
      const polymerMat = deepGraphiteMat;
      const mafAccentMat = machinedSilverMat;

      // Pleated Airbox filter housing
      addMesh(airGrp, new THREE.BoxGeometry(0.76, 0.56, 0.66), polymerMat, [-1.72, 0.52, 1.48]);
      // Snorkel duct -> Hot-Film MAF sensor barrel -> Throttle Body toward Plenum
      addTube(
        airGrp,
        [
          [-1.34, 0.56, 1.48],
          [-0.98, 0.62, 1.46],
          [-0.64, 0.58, 1.38],
        ],
        0.13,
        polymerMat
      );
      // Distinct MAF Sensor Metering Barrel + Connector Boss
      addMesh(airGrp, new THREE.CylinderGeometry(0.155, 0.155, 0.26, 20), machinedSteelMat, [-0.98, 0.62, 1.46], [0, 0, Math.PI / 2]);
      addMesh(airGrp, new THREE.BoxGeometry(0.14, 0.14, 0.12), mafAccentMat, [-0.98, 0.80, 1.46]);
      // Electronic Throttle Body Valve Housing entering Plenum
      addMesh(airGrp, new THREE.CylinderGeometry(0.145, 0.145, 0.22, 20), alumMat, [-0.46, 0.55, 1.30], [0, -0.35, Math.PI / 2]);
      addMesh(airGrp, new THREE.CylinderGeometry(0.09, 0.09, 0.16, 16), polymerMat, [-0.46, 0.72, 1.30]);

      // =====================================================================
      // 5. INTAKE MANIFOLD PLENUM & 4 SWIRL-PORT RUNNERS (+Z)
      // =====================================================================
      const plenumGrp = makeComponentGroup('intake_manifold');
      const intakeAlumMat = metallicSilverMat;

      // Pressurized cylindrical/tapered intake plenum along +Z
      addMesh(plenumGrp, new THREE.CylinderGeometry(0.24, 0.24, 2.38, 22), intakeAlumMat, [0.12, 0.50, 1.12], [0, 0, Math.PI / 2]);
      // MAP + InTemp Boss on top of plenum
      addMesh(plenumGrp, new THREE.BoxGeometry(0.16, 0.12, 0.14), brassMat, [0.45, 0.74, 1.12]);
      // 4 Curved intake runners feeding cylinder head intake ports
      cylX.forEach((cx) => {
        addTube(
          plenumGrp,
          [
            [cx, 0.50, 1.05],
            [cx, 0.44, 0.82],
            [cx, 0.36, 0.61],
          ],
          0.115,
          intakeAlumMat,
          14
        );
        addFlange(plenumGrp, [cx, 0.36, 0.61], [Math.PI / 2, 0, 0], 0.145, 0.04, machinedSteelMat);
      });

      // =====================================================================
      // 6. VGT TURBOCHARGER ASSEMBLY (-Z Hot Side Twin Scrolls + CHRA)
      // =====================================================================
      const turboGrp = makeComponentGroup('turbocharger');
      const hotCastMat = castGraphiteMat;
      const compAlumMat = machinedSilverMat;

      // Exhaust VGT Turbine Snail Scroll (back/+X side)
      addMesh(turboGrp, new THREE.TorusGeometry(0.24, 0.12, 16, 28), hotCastMat, [0.22, 0.08, -1.24], [0, Math.PI / 2, 0]);
      // Center Housing Rotating Assembly (CHRA)
      addMesh(turboGrp, new THREE.CylinderGeometry(0.15, 0.15, 0.32, 20), ironMat, [0.0, 0.08, -1.24], [0, 0, Math.PI / 2]);
      // Cold Compressor Snail Scroll (front/-X side)
      addMesh(turboGrp, new THREE.TorusGeometry(0.26, 0.13, 16, 28), compAlumMat, [-0.24, 0.08, -1.24], [0, Math.PI / 2, 0]);
      // VGT Electronic Actuator Pod + Linkage Rod
      addMesh(turboGrp, new THREE.CylinderGeometry(0.11, 0.11, 0.20, 16), polymerMat, [0.04, 0.40, -1.36]);
      addMesh(turboGrp, new THREE.CylinderGeometry(0.018, 0.018, 0.26, 8), machinedSteelMat, [0.04, 0.25, -1.30]);

      // =====================================================================
      // 7. CHARGE AIR COOLER (INTERCOOLER) + CONTINUOUS CHARGE PIPING
      // =====================================================================
      const cacGrp = makeComponentGroup('intercooler');
      const chargePipeMat = machinedSilverMat;

      // Main finned aluminum core across front frame (-X)
      addMesh(cacGrp, new THREE.BoxGeometry(0.24, 0.72, 1.88), machinedSteelMat, [-2.28, -0.34, 0.0]);
      for (let row = -5; row <= 5; row += 1) {
        addMesh(cacGrp, new THREE.BoxGeometry(0.27, 0.025, 1.84), intakeAlumMat, [-2.28, -0.34 + row * 0.058, 0.0]);
      }
      // Left (-Z hot side) & Right (+Z cold side) Cast End Tanks
      addMesh(cacGrp, new THREE.BoxGeometry(0.26, 0.74, 0.24), intakeAlumMat, [-2.28, -0.34, -1.04]);
      addMesh(cacGrp, new THREE.BoxGeometry(0.26, 0.74, 0.24), intakeAlumMat, [-2.28, -0.34, 1.04]);
      // Hot Boost Charge Pipe: Turbo Compressor Scroll (-0.24, 0.08, -1.24) -> CAC Hot Tank (-2.28, -0.34, -1.04)
      addTube(
        cacGrp,
        [
          [-0.24, 0.28, -1.36],
          [-0.78, 0.36, -1.38],
          [-1.78, 0.04, -1.28],
          [-2.28, -0.18, -1.04],
        ],
        0.095,
        chargePipeMat
      );
      // Cooled Boost Return Pipe: CAC Cold Tank (-2.28, -0.34, 1.04) -> Intake Plenum Front Entry (-0.46, 0.55, 1.30)
      addTube(
        cacGrp,
        [
          [-2.28, -0.18, 1.04],
          [-1.82, 0.14, 1.24],
          [-0.95, 0.42, 1.30],
          [-0.46, 0.52, 1.24],
        ],
        0.095,
        chargePipeMat
      );

      // =====================================================================
      // 8. 4-INTO-1 CAST-IRON EXHAUST MANIFOLD (-Z)
      // =====================================================================
      const exhManGrp = makeComponentGroup('exhaust_manifold');
      const exhCastMat = castGraphiteMat;

      // 4 Swept cast runners converging into VGT turbine inlet flange
      cylX.forEach((cx) => {
        addTube(
          exhManGrp,
          [
            [cx, 0.36, -0.61],
            [cx * 0.72, 0.28, -0.94],
            [0.22, 0.24, -1.06],
          ],
          0.098,
          exhCastMat,
          14
        );
        addFlange(exhManGrp, [cx, 0.36, -0.61], [Math.PI / 2, 0, 0], 0.13, 0.04, exhCastMat);
      });
      // Turbine collector neck
      addMesh(exhManGrp, new THREE.CylinderGeometry(0.135, 0.15, 0.24, 18), exhCastMat, [0.22, 0.22, -1.10], [Math.PI / 2, 0, 0]);

      // =====================================================================
      // 9. HIGH-PRESSURE EGR VALVE ASSEMBLY
      // =====================================================================
      const egrValveGrp = makeComponentGroup('egr_valve');
      const egrBodyMat = metallicSilverMat;

      // Motorized EGR Valve Housing + Stepper Cap + Exhaust Tap Tube
      addMesh(egrValveGrp, new THREE.CylinderGeometry(0.145, 0.145, 0.28, 20), egrBodyMat, [0.92, 0.48, -1.05]);
      addMesh(egrValveGrp, new THREE.CylinderGeometry(0.12, 0.13, 0.18, 20), polymerMat, [0.92, 0.72, -1.05]);
      addMesh(egrValveGrp, new THREE.BoxGeometry(0.14, 0.08, 0.16), mafAccentMat, [0.92, 0.83, -1.05]);
      addTube(
        egrValveGrp,
        [
          [0.54, 0.30, -0.96],
          [0.74, 0.36, -1.02],
          [0.92, 0.44, -1.05],
        ],
        0.072,
        stainlessMat
      );

      // =====================================================================
      // 10. EGR COOLER HEAT EXCHANGER & RECIRCULATION RETURN PIPE
      // =====================================================================
      const egrCoolerGrp = makeComponentGroup('egr_cooler');

      // Shell-and-tube stainless cooler body along rear-top -Z edge
      addMesh(egrCoolerGrp, new THREE.CylinderGeometry(0.155, 0.155, 0.72, 22), stainlessMat, [1.34, 0.52, -0.68], [0, 0.55, Math.PI / 2]);
      // Coolant feed/return stub nipples
      addMesh(egrCoolerGrp, new THREE.CylinderGeometry(0.035, 0.035, 0.16, 12), brassMat, [1.22, 0.70, -0.62]);
      addMesh(egrCoolerGrp, new THREE.CylinderGeometry(0.035, 0.035, 0.16, 12), brassMat, [1.46, 0.70, -0.74]);
      // Connecting tube from EGR valve -> EGR cooler -> Crossover into Intake Plenum rear
      addTube(
        egrCoolerGrp,
        [
          [0.92, 0.48, -1.05],
          [1.06, 0.52, -0.88],
        ],
        0.068,
        stainlessMat
      );
      addTube(
        egrCoolerGrp,
        [
          [1.62, 0.52, -0.44],
          [1.76, 0.52, 0.35],
          [1.32, 0.50, 1.12],
        ],
        0.068,
        stainlessMat
      );

      // =====================================================================
      // 11. EXHAUST DOWNPIPE, DPF/SCR CANISTER & EMISSION PROBES
      // =====================================================================
      const afterGrp = makeComponentGroup('exhaust_aftertreatment');
      const dpfMat = machinedSilverMat;

      // Curved stainless downpipe with corrugated flex coupling from VGT turbine scroll exit
      addTube(
        afterGrp,
        [
          [0.44, 0.08, -1.24],
          [0.95, 0.02, -1.32],
          [1.36, -0.24, -1.26],
          [1.76, -0.34, -1.16],
        ],
        0.115,
        dpfMat
      );
      // Corrugated flex bellows rings
      for (let b = 0; b < 4; b += 1) {
        addMesh(afterGrp, new THREE.TorusGeometry(0.125, 0.02, 10, 20), stainlessMat, [1.14 + b * 0.07, -0.10 - b * 0.04, -1.29], [0, Math.PI / 2, 0]);
      }
      // Large DPF / DOC / SCR Cylindrical Aftertreatment Canister + Conical End Caps + Tailpipe
      addMesh(afterGrp, new THREE.CylinderGeometry(0.28, 0.28, 0.96, 26), dpfMat, [2.32, -0.34, -1.12], [0, 0, Math.PI / 2]);
      addMesh(afterGrp, new THREE.CylinderGeometry(0.12, 0.28, 0.22, 24), dpfMat, [1.73, -0.34, -1.12], [0, 0, -Math.PI / 2]);
      addMesh(afterGrp, new THREE.CylinderGeometry(0.28, 0.11, 0.22, 24), dpfMat, [2.91, -0.34, -1.12], [0, 0, -Math.PI / 2]);
      addMesh(afterGrp, new THREE.CylinderGeometry(0.10, 0.10, 0.34, 18), dpfMat, [3.18, -0.34, -1.12], [0, 0, Math.PI / 2]);
      // Wideband O2 Lambda Probe, NOx Sensor Boss & LPTOutTemp EGT Thermocouple
      [2.05, 2.34, 2.62].forEach((px, idx) => {
        addMesh(afterGrp, new THREE.CylinderGeometry(0.032, 0.032, 0.20, 12), idx === 1 ? mafAccentMat : brassMat, [px, -0.02, -1.12]);
      });

      // Click / Hover Raycasting
      const raycaster = new THREE.Raycaster();
      const pointer = new THREE.Vector2();
      let pointerDownPos = { x: 0, y: 0 };

      const getIntersections = (event) => {
        const rect = renderer.domElement.getBoundingClientRect();
        pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        return raycaster.intersectObjects(engineRoot.children, true);
      };

      const onPointerDown = (e) => {
        pointerDownPos = { x: e.clientX, y: e.clientY };
      };

      const onPointerUp = (e) => {
        const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
        if (dist < 6) {
          const hits = getIntersections(e);
          if (hits.length > 0) {
            const compId = hits[0].object.userData.compId;
            if (compId) setSelectedId(compId);
          }
        }
      };

      const onPointerMove = (e) => {
        const hits = getIntersections(e);
        if (hits.length > 0) {
          const compId = hits[0].object.userData.compId;
          setHoveredId(compId || null);
          renderer.domElement.style.cursor = 'pointer';
        } else {
          setHoveredId(null);
          renderer.domElement.style.cursor = 'grab';
        }
      };

      renderer.domElement.addEventListener('pointerdown', onPointerDown);
      renderer.domElement.addEventListener('pointerup', onPointerUp);
      renderer.domElement.addEventListener('pointermove', onPointerMove);

      const handleResize = () => {
        if (!container || !renderer) return;
        const w = container.clientWidth || 720;
        const h = container.clientHeight || 500;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      };
      window.addEventListener('resize', handleResize);

      // Render Loop: smooth turntable, exploded transition, and strictly orthogonal health vs cyan selection outline
      const clock = new THREE.Clock();
      const animate = () => {
        animFrameRef.current = requestAnimationFrame(animate);
        const dt = clock.getDelta();
        const elapsed = clock.getElapsedTime();

        if (autoRotateRef.current) {
          engineRoot.rotation.y += dt * 0.24;
        }

        const isExploded = explodedRef.current;
        const currentStatuses = statusesRef.current;
        const selId = selectedIdRef.current;

        DIESEL_COMPONENTS.forEach((comp) => {
          const grp = groupsRef.current[comp.id];
          if (!grp) return;

          const targetVec = new THREE.Vector3(
            comp.explodeOffset[0] * (isExploded ? 1 : 0),
            comp.explodeOffset[1] * (isExploded ? 1 : 0),
            comp.explodeOffset[2] * (isExploded ? 1 : 0)
          );
          grp.position.lerp(targetVec, 0.12);

          const isSelected = comp.id === selId;
          const cyanColor = new THREE.Color(SELECTION_CYAN_THREE);

          grp.traverse((child) => {
            if (!child.isMesh || !child.material) return;

            if (isSelected) {
              // Highlight ONLY the selected component with cyan / sky-blue selection effect
              child.material.emissive.copy(cyanColor);
              child.material.emissiveIntensity = 0.28;
            } else {
              // All unselected components keep clean metallic graphite grey / silver (no emissive)
              child.material.emissive.set(0x000000);
              child.material.emissiveIntensity = 0;
            }
          });
        });

        if (selectionOutlineRef.current) {
          selectionOutlineRef.current.update();
        }

        controls.update();
        renderer.render(scene, camera);
      };
      animate();

      return () => {
        window.removeEventListener('resize', handleResize);
        renderer.domElement.removeEventListener('pointerdown', onPointerDown);
        renderer.domElement.removeEventListener('pointerup', onPointerUp);
        renderer.domElement.removeEventListener('pointermove', onPointerMove);
        if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
        if (selectionOutlineRef.current) {
          selectionOutlineRef.current.geometry?.dispose?.();
          selectionOutlineRef.current.material?.dispose?.();
          selectionOutlineRef.current = null;
        }
        createdGeometries.forEach((g) => g.dispose?.());
        createdMaterials.forEach((m) => m.dispose?.());
        controls.dispose();
        renderer.dispose();
      };
    } catch (err) {
      setWebglError(err?.message || 'WebGL not available in this environment.');
      return undefined;
    }
  }, []);

  // Maintain dedicated Cyan (#22d3ee) Three.js BoxHelper selection outline on active assembly
  useEffect(() => {
    const scene = sceneRef.current;
    const grp = groupsRef.current[selectedId];
    if (!scene) return;

    if (selectionOutlineRef.current) {
      scene.remove(selectionOutlineRef.current);
      selectionOutlineRef.current.geometry?.dispose?.();
      selectionOutlineRef.current.material?.dispose?.();
      selectionOutlineRef.current = null;
    }

    if (grp) {
      const boxHelper = new THREE.BoxHelper(grp, SELECTION_CYAN_THREE);
      scene.add(boxHelper);
      selectionOutlineRef.current = boxHelper;
    }
  }, [selectedId, exploded]);

  const handleResetView = () => {
    if (cameraRef.current && controlsRef.current) {
      cameraRef.current.position.set(5.9, 3.35, 6.25);
      controlsRef.current.target.set(0.0, 0.22, 0.0);
      controlsRef.current.update();
    }
  };

  const selectedComp = DIESEL_COMPONENTS.find((c) => c.id === selectedId) || DIESEL_COMPONENTS[0];
  const selectedStatus = componentStatuses[selectedComp.id] || HEALTH_STYLE.unmetered;
  const subMap = normalizeSubsystemMap(twin?.subsystems);
  const selectedSubsystemObj = subMap[selectedComp.subsystem];
  const sensorStatusMap = buildSensorStatusMap(twin);

  return (
    <div className="card" style={{ marginTop: 18 }} data-testid="engine-3d-digital-twin">
      <div className="card-header">
        <div>
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Box size={16} color="#22d3ee" />
            Interactive 3D Diesel Engine Digital Twin — <span className="mono">{selectedEngineId}</span>
            <span className="badge badge-info" style={{ marginLeft: 4 }}>
              Section 8 · Spatial Twin
            </span>
          </h3>
          <p className="section-sub">
            Automotive Diesel Engine (Inline-4 Turbocharged Common-Rail) · Rotate, zoom, pan, or click any component to inspect telemetry and health status
          </p>
        </div>

        <div className="row-gap" style={{ flexWrap: 'wrap' }}>
          {isSimulated ? (
            <span className="badge badge-warning">SIMULATED DATA</span>
          ) : (
            <span className="badge badge-muted">Stored Telemetry Mode</span>
          )}
          <span
            className="badge"
            style={{
              background: isPhysicalMode ? 'rgba(34,211,238,0.14)' : 'rgba(148,163,184,0.16)',
              color: isPhysicalMode ? '#22d3ee' : '#cbd5e1',
              border: '1px solid rgba(148,163,184,0.28)',
            }}
          >
            {isPhysicalMode ? 'Physical Units Mode' : 'Standardized Z-Score Mode'}
          </span>
          <button type="button" className="btn btn-sm" onClick={handleResetView}>
            <RotateCcw size={13} /> Reset View
          </button>
          <button
            type="button"
            className={`btn btn-sm ${autoRotate ? 'btn-primary' : ''}`}
            onClick={() => setAutoRotate((v) => !v)}
          >
            <RotateCw size={13} /> {autoRotate ? 'Turntable Active' : 'Turntable Paused'}
          </button>
          <button
            type="button"
            className={`btn btn-sm ${exploded ? 'btn-primary' : ''}`}
            onClick={() => setExploded((v) => !v)}
          >
            <Maximize2 size={13} /> {exploded ? 'Assemble Engine' : 'Exploded View'}
          </button>
        </div>
      </div>

      {/* Component Quick-Navigation Chips: Border = Cyan selection only; Dot = Health status */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
        {DIESEL_COMPONENTS.map((c) => {
          const st = componentStatuses[c.id] || HEALTH_STYLE.unmetered;
          const active = c.id === selectedId;
          return (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedId(c.id)}
              data-selected={active ? 'true' : 'false'}
              data-health-status={st.status}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                padding: '5px 10px',
                borderRadius: 6,
                fontSize: 11.5,
                fontWeight: active ? 700 : 500,
                background: active ? 'rgba(34,211,238,0.14)' : 'rgba(15,23,42,0.75)',
                color: active ? '#e0f2fe' : '#cbd5e1',
                border: active ? `1.5px solid ${SELECTION_CYAN_HEX}` : '1px solid rgba(148,163,184,0.2)',
                cursor: 'pointer',
              }}
            >
              <span
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  background: st.colorHex,
                  boxShadow: active ? `0 0 6px ${SELECTION_CYAN_HEX}` : 'none',
                }}
              />
              {c.name}
            </button>
          );
        })}
      </div>

      {/* Main 3D Viewport + Side Component Inspector */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1.55fr) minmax(300px, 1fr)',
          gap: 14,
          alignItems: 'stretch',
        }}
      >
        {/* Left: Interactive 3D Viewport */}
        <div
          style={{
            position: 'relative',
            minHeight: 500,
            borderRadius: 10,
            border: '1px solid rgba(148,163,184,0.2)',
            background: '#0b1220',
            overflow: 'hidden',
          }}
        >
          {webglError ? (
            <div style={{ padding: 32, textAlign: 'center', color: '#94a3b8' }}>
              <AlertTriangle size={28} color="#f59e0b" style={{ marginBottom: 10 }} />
              <div style={{ fontWeight: 600, color: '#e2e8f0', marginBottom: 6 }}>
                3D WebGL Renderer Fallback Notice
              </div>
              <div style={{ fontSize: 12.5 }}>{webglError}</div>
              <div style={{ fontSize: 12, marginTop: 8 }}>
                You can still inspect all 11 diesel components and telemetry mappings using the component chips above.
              </div>
            </div>
          ) : (
            <div ref={mountRef} style={{ width: '100%', height: 500 }} data-testid="threejs-canvas-container" />
          )}

          {/* Top-left Hover / Selected Overlay HUD */}
          <div
            style={{
              position: 'absolute',
              top: 12,
              left: 12,
              padding: '7px 12px',
              borderRadius: 8,
              background: 'rgba(15,23,42,0.88)',
              border: `1px solid ${hoveredId ? 'rgba(148,163,184,0.35)' : SELECTION_CYAN_HEX}`,
              pointerEvents: 'none',
              fontSize: 11.5,
            }}
          >
            {hoveredId ? (
              <span>
                Hovering:{' '}
                <strong style={{ color: '#f8fafc' }}>
                  {DIESEL_COMPONENTS.find((c) => c.id === hoveredId)?.name}
                </strong>{' '}
                · Click to inspect
              </span>
            ) : (
              <span>
                Selected (Cyan Outline): <strong style={{ color: '#22d3ee' }}>{selectedComp.name}</strong> · Health:{' '}
                <strong style={{ color: selectedStatus.colorHex }}>{selectedStatus.label}</strong>
              </span>
            )}
          </div>

          {/* Bottom Color Health Legend & Controls Help HUD (non-overlapping flex bar) */}
          <div
            style={{
              position: 'absolute',
              bottom: 10,
              left: 12,
              right: 12,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 8,
              pointerEvents: 'none',
            }}
          >
            <div
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: 9,
                padding: '5px 10px',
                borderRadius: 8,
                background: 'rgba(15,23,42,0.88)',
                border: '1px solid rgba(148,163,184,0.2)',
                fontSize: 10.5,
              }}
            >
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#10b981' }} /> Normal
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#f59e0b' }} /> Needs Attention
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#ef4444' }} /> Abnormal
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#64748b' }} /> Unmetered
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: 2,
                    border: `2px solid ${SELECTION_CYAN_HEX}`,
                  }}
                />{' '}
                Selected
              </span>
            </div>

            <div
              className="mono"
              style={{
                padding: '5px 9px',
                borderRadius: 8,
                background: 'rgba(15,23,42,0.85)',
                border: '1px solid rgba(148,163,184,0.18)',
                fontSize: 10,
                color: '#94a3b8',
              }}
            >
              ROTATE: Left-Drag · ZOOM: Scroll · PAN: Right-Drag
            </div>
          </div>
        </div>

        {/* Right: Detailed Evidence-Driven Component Inspector Panel */}
        <div
          className="card-alt"
          data-testid="component-inspector-panel"
          style={{
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            borderLeft: `3px solid ${SELECTION_CYAN_HEX}`,
          }}
        >
          <div className="stack-sm">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
              <div>
                <div className="mono" style={{ fontSize: 11, color: SELECTION_CYAN_HEX, fontWeight: 700 }}>
                  SELECTED COMPONENT INSPECTOR
                </div>
                <h4 style={{ margin: '4px 0', fontSize: 16, fontWeight: 700, color: '#f8fafc' }}>
                  {selectedComp.name}
                </h4>
              </div>
              <span
                className="badge"
                data-testid="inspector-health-badge"
                style={{
                  background: `${selectedStatus.colorHex}22`,
                  color: selectedStatus.colorHex,
                  border: `1px solid ${selectedStatus.colorHex}66`,
                  fontWeight: 700,
                }}
              >
                {selectedStatus.label}
              </span>
            </div>

            <p style={{ fontSize: 12.5, color: '#cbd5e1', margin: 0, lineHeight: 1.48 }}>
              {selectedComp.description}
            </p>

            {/* Engineering Metadata Grid: Signal Role, Data Availability, Mode, Timestamp */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: '1fr 1fr',
                gap: 6,
                padding: '8px 10px',
                borderRadius: 8,
                background: 'rgba(15,23,42,0.72)',
                border: '1px solid rgba(148,163,184,0.16)',
                fontSize: 11,
              }}
            >
              <div>
                <span style={{ color: '#94a3b8' }}>Signal Role: </span>
                <strong style={{ color: selectedComp.hasDedicatedSubsystemModel ? '#22d3ee' : '#e2e8f0' }}>
                  {selectedComp.signalRole}
                </strong>
              </div>
              <div>
                <span style={{ color: '#94a3b8' }}>Data Availability: </span>
                <strong style={{ color: hasAnyTelemetry ? '#10b981' : '#f59e0b' }}>
                  {hasAnyTelemetry ? 'Stored Readings Present' : 'No Stored Readings'}
                </strong>
              </div>
              <div>
                <span style={{ color: '#94a3b8' }}>Active Scale: </span>
                <strong style={{ color: '#e2e8f0' }}>
                  {isPhysicalMode ? 'Physical (Engineering Units)' : 'Standardized Z-Score (μ≈0, σ≈1)'}
                </strong>
              </div>
              <div>
                <span style={{ color: '#94a3b8' }}>Last Updated: </span>
                <strong className="mono" style={{ color: '#e2e8f0' }}>
                  {formatTsUtc(lastUpdatedTs)}
                </strong>
              </div>
            </div>

            {/* Health Diagnostic Explanation */}
            <div
              style={{
                padding: '9px 11px',
                borderRadius: 8,
                background: 'rgba(15,23,42,0.65)',
                border: `1px solid ${selectedStatus.colorHex}44`,
                fontSize: 12,
              }}
            >
              <div style={{ fontWeight: 700, color: selectedStatus.colorHex, marginBottom: 4, display: 'flex', alignItems: 'center', gap: 6 }}>
                <Cpu size={13} /> Diagnostic Basis ({selectedComp.subsystem})
              </div>
              <div style={{ color: '#e2e8f0' }}>{selectedStatus.reason}</div>
              {selectedSubsystemObj?.health_score !== undefined && (
                <div className="mono" style={{ fontSize: 11, color: '#94a3b8', marginTop: 4 }}>
                  Subsystem Health Score: {selectedSubsystemObj.health_score} · Residual RMS: {selectedSubsystemObj.residual_rms_z}σ
                </div>
              )}
            </div>

            {/* Bound Telemetry Signals with Strict Unit Integrity */}
            <div>
              <div
                style={{
                  fontSize: 11.5,
                  fontWeight: 700,
                  color: '#94a3b8',
                  marginBottom: 6,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                }}
              >
                <Eye size={13} /> Bound Telemetry Signals ({selectedComp.sensors.length})
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                {selectedComp.sensors.map((sig) => {
                  const zVal = modelZSignals[sig];
                  const physVal = rawInputs[sig];
                  const sensorSt = sensorStatusMap[sig];
                  const hasZ = zVal !== undefined && zVal !== null && Number.isFinite(Number(zVal));
                  const hasPhys = isPhysicalMode && physVal !== undefined && physVal !== null && Number.isFinite(Number(physVal));
                  const isAbn = String(sensorSt || '').toLowerCase() === 'abnormal';
                  const isWatch = String(sensorSt || '').toLowerCase() === 'watch';
                  const sigColor = isAbn ? '#f87171' : isWatch ? '#fbbf24' : '#e2e8f0';

                  let primaryText = 'Sensor Data Unavailable.';
                  let secondaryText = null;

                  if (hasPhys) {
                    primaryText = `${Number(physVal).toFixed(2)} ${PHYSICAL_SIGNAL_UNITS[sig] || ''}`;
                    if (hasZ) {
                      secondaryText =
                        sig === 'EGR_position_desired'
                          ? 'Model scale: 1:1 % (0–75 raw)'
                          : `Calibrated model z: ${Number(zVal).toFixed(3)} σ`;
                    }
                  } else if (hasZ) {
                    if (sig === 'EGR_position_desired') {
                      primaryText = `${Number(zVal).toFixed(2)} % (0–75 raw)`;
                    } else if (['EngRPM', 'TempEGR', 'ExTemp', 'MAP', 'HPCOutTemp', 'HPCInTemp', 'EngTq'].includes(sig) && Math.abs(Number(zVal)) > 30) {
                      primaryText = `${Number(zVal).toFixed(2)} ${PHYSICAL_SIGNAL_UNITS[sig] || 'units'} (Raw Physical)`;
                    } else {
                      primaryText = `${Number(zVal).toFixed(3)} z-score (σ)`;
                    }
                  }

                  return (
                    <div
                      key={sig}
                      data-testid={`inspector-signal-${sig}`}
                      style={{
                        padding: '6px 9px',
                        borderRadius: 6,
                        background: 'rgba(15,23,42,0.82)',
                        border: `1px solid ${isAbn ? '#ef444466' : isWatch ? '#f59e0b55' : 'rgba(148,163,184,0.16)'}`,
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 6, flexWrap: 'wrap' }}>
                        <span className="mono" style={{ fontSize: 11, color: '#94a3b8' }}>
                          {sig}
                        </span>
                        {sensorSt && (
                          <span className="mono" style={{ fontSize: 9.5, color: sigColor, fontWeight: 700, textAlign: 'right' }}>
                            {sensorSt}
                          </span>
                        )}
                      </div>
                      <div className="mono" style={{ fontSize: 12.5, fontWeight: 700, color: sigColor, marginTop: 2 }}>
                        {primaryText}
                      </div>
                      {secondaryText && (
                        <div className="mono" style={{ fontSize: 10, color: '#94a3b8', marginTop: 1 }}>
                          {secondaryText}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Explicitly Unmetered Hardware Channels */}
            {selectedComp.unmetered.length > 0 && (
              <div
                style={{
                  padding: '8px 10px',
                  borderRadius: 8,
                  background: 'rgba(100,116,139,0.14)',
                  border: '1px solid rgba(100,116,139,0.35)',
                  fontSize: 11.5,
                  color: '#cbd5e1',
                }}
              >
                <div style={{ fontWeight: 700, color: '#e2e8f0', marginBottom: 4, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <ShieldAlert size={13} color="#94a3b8" /> Uninstrumented Channels — Sensor Data Unavailable.
                </div>
                <div style={{ marginBottom: 4 }}>
                  {selectedComp.unmetered.join(', ')} are not instrumented on this test bench (Sensor Data Unavailable.) — values are never fabricated.
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                  {selectedComp.unmetered.map((ch) => (
                    <span key={ch} className="badge badge-muted mono" style={{ fontSize: 10.5 }}>
                      {ch}: Sensor Data Unavailable.
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* 3D Model Honest Limitation Disclaimer */}
          <div
            style={{
              marginTop: 12,
              paddingTop: 10,
              borderTop: '1px solid rgba(148,163,184,0.16)',
              fontSize: 11,
              color: '#94a3b8',
              display: 'flex',
              alignItems: 'flex-start',
              gap: 6,
            }}
          >
            <Layers size={13} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>
              Conceptual automotive diesel assembly visualization driven strictly by stored 17-signal telemetry and physics residuals. Not a CAD blueprint or live ECU hardware stream.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Engine3DView;
