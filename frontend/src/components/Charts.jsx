import React from 'react';

export function priorityBadgeClass(priority) {
  const p = String(priority || '').toLowerCase();
  if (p === 'critical') return 'badge badge-critical';
  if (p === 'high') return 'badge badge-high';
  if (p === 'medium') return 'badge badge-medium';
  if (p === 'low') return 'badge badge-low';
  return 'badge badge-muted';
}

export function statusBadgeClass(status) {
  const s = String(status || '').toLowerCase();
  if (s.includes('conflicting') || s.includes('inspection') || s.includes('unconfirmed')) return 'badge badge-watch';
  if (s === 'healthy' || s === 'normal' || s === 'resolved') return 'badge badge-healthy';
  if (s.includes('coupled') || s.includes('secondary')) return 'badge badge-purple';
  if (s === 'watch' || s === 'in progress') return 'badge badge-watch';
  if (s === 'open') return 'badge badge-high';
  if (s === 'faulty' || s === 'abnormal' || s === 'critical') return 'badge badge-abnormal';
  if (s === 'not provided' || s === 'cannot evaluate' || s === 'dismissed' || s === 'archived') return 'badge badge-muted';
  return 'badge badge-info';
}

export function ProbabilityBars({ classProbabilities = {}, predictedCategory = '' }) {
  const entries = Object.entries(classProbabilities).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return null;

  return (
    <div className="stack-sm">
      {entries.map(([cls, prob]) => {
        const pct = (Number(prob) * 100).toFixed(1);
        const isTop = cls === predictedCategory;
        const fill =
          cls === 'Healthy'
            ? '#10b981'
            : isTop
              ? '#ef4444'
              : '#3b82f6';
        return (
          <div key={cls}>
            <div className="row-between" style={{ fontSize: 12, marginBottom: 3 }}>
              <span className="mono" style={{ fontWeight: isTop ? 700 : 400, color: isTop ? '#fff' : '#cbd5e1' }}>
                {cls}
              </span>
              <span className="mono" style={{ color: isTop ? '#22d3ee' : '#94a3b8' }}>
                {pct}%
              </span>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${Math.min(100, Math.max(0, Number(prob) * 100))}%`, background: fill }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function ResidualBars({ residuals = [] }) {
  if (!residuals) return null;
  const entries = Array.isArray(residuals)
    ? residuals.map((r) => ({
        sensor: r.sensor || r.sensor_name,
        residual_z: Number(r.residual_z ?? r.xs_res_z ?? 0),
      }))
    : Object.entries(residuals).map(([sensor, val]) => ({
        sensor,
        residual_z:
          typeof val === 'object' && val !== null
            ? Number(val.residual_z ?? val.xs_res_z ?? 0)
            : Number(val),
      }));

  if (!entries.length) return null;
  const maxAbs = Math.max(4, ...entries.map((r) => Math.abs(r.residual_z || 0)));

  return (
    <div className="stack-sm">
      {entries.map((item) => {
        const name = item.sensor;
        const z = Number(item.residual_z || 0);
        const absZ = Math.abs(z);
        const widthPct = Math.min(100, (absZ / maxAbs) * 100);
        const color = absZ >= 3.5 ? '#ef4444' : absZ >= 2.0 ? '#f59e0b' : '#22d3ee';
        return (
          <div key={name}>
            <div className="row-between" style={{ fontSize: 12, marginBottom: 3 }}>
              <span className="mono">{name}</span>
              <span className="mono" style={{ color }}>
                {z >= 0 ? `+${z.toFixed(2)}` : z.toFixed(2)} z
              </span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${widthPct}%`, background: color }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function ForecastTrajectoryChart({ currentValues = {}, forecasts = [], selectedSignals = [] }) {
  if (!forecasts.length || !selectedSignals.length) return null;

  const pointsX = [
    { label: 'Current', step: 0, values: currentValues },
    ...forecasts.map((f) => ({ label: `+${f.horizon_step}`, step: f.horizon_step, values: f })),
  ];

  const allVals = [];
  selectedSignals.forEach((sig) => {
    pointsX.forEach((pt) => {
      const v = Number(pt.values?.[sig]);
      if (Number.isFinite(v)) allVals.push(v);
    });
  });

  if (!allVals.length) return null;
  const rawMin = Math.min(...allVals);
  const rawMax = Math.max(...allVals);
  const pad = Math.max(0.25, (rawMax - rawMin) * 0.16);
  const yMin = rawMin - pad;
  const yMax = rawMax + pad;

  const width = 680;
  const height = 250;
  const m = { left: 50, right: 22, top: 18, bottom: 34 };
  const plotW = width - m.left - m.right;
  const plotH = height - m.top - m.bottom;
  const palette = ['#22d3ee', '#f59e0b', '#10b981', '#a78bfa', '#f97316'];

  const mapX = (idx) =>
    m.left + (pointsX.length === 1 ? plotW / 2 : (idx / (pointsX.length - 1)) * plotW);
  const mapY = (val) => m.top + ((yMax - val) / (yMax - yMin || 1)) * plotH;
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * (yMax - yMin));

  return (
    <div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: 'auto', display: 'block' }}>
        {yTicks.map((tick, idx) => {
          const y = mapY(tick);
          return (
            <g key={idx}>
              <line x1={m.left} y1={y} x2={width - m.right} y2={y} stroke="#223049" strokeDasharray="3 3" />
              <text x={m.left - 8} y={y + 4} fill="#8294b0" fontSize="10.5" textAnchor="end" fontFamily="JetBrains Mono">
                {tick.toFixed(2)}
              </text>
            </g>
          );
        })}

        {pointsX.map((pt, idx) => {
          const x = mapX(idx);
          return (
            <g key={pt.label}>
              <line x1={x} y1={m.top} x2={x} y2={height - m.bottom} stroke="#1d283d" />
              <text x={x} y={height - 10} fill="#9fb0c9" fontSize="11" textAnchor="middle" fontFamily="JetBrains Mono">
                {pt.label}
              </text>
            </g>
          );
        })}

        {selectedSignals.map((sig, sIdx) => {
          const stroke = palette[sIdx % palette.length];
          const coords = pointsX
            .map((pt, idx) => ({
              x: mapX(idx),
              y: mapY(Number(pt.values?.[sig])),
              val: Number(pt.values?.[sig]),
              label: pt.label,
            }))
            .filter((c) => Number.isFinite(c.val));
          const pathD = coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(' ');
          return (
            <g key={sig}>
              <path d={pathD} fill="none" stroke={stroke} strokeWidth="2.4" />
              {coords.map((c, idx) => (
                <circle key={idx} cx={c.x} cy={c.y} r="4.2" fill="#090d14" stroke={stroke} strokeWidth="2">
                  <title>{`${sig} (${c.label}): ${c.val.toFixed(4)}`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>

      <div className="row-gap" style={{ marginTop: 8 }}>
        {selectedSignals.map((sig, sIdx) => (
          <span key={sig} className="badge badge-muted mono">
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: 99,
                background: palette[sIdx % palette.length],
                display: 'inline-block',
              }}
            />
            {sig}
          </span>
        ))}
      </div>
    </div>
  );
}

/**
 * Graph 1: Engine Prediction Trend Chart
 * Chronological timeline of prediction history, displaying fault probability over time,
 * 45% binary decision threshold, and Healthy vs Faulty state classification.
 */
export function EnginePredictionTrendChart({ predictions = [], maxPoints = 25 }) {
  if (!predictions || predictions.length === 0) {
    return (
      <div className="card-alt" style={{ padding: '28px 16px', textAlign: 'center', color: '#94a3b8' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#cbd5e1', marginBottom: 4 }}>
          No Prediction History Available
        </div>
        <div style={{ fontSize: 12, color: '#64748b' }}>
          Run an engine diagnosis or stream sensor telemetry to observe chronological prediction trends.
        </div>
      </div>
    );
  }

  // Sort chronologically (oldest to newest)
  const sorted = [...predictions]
    .sort((a, b) => (a.id && b.id ? a.id - b.id : String(a.created_at || '').localeCompare(String(b.created_at || ''))))
    .slice(-maxPoints);

  const width = 680;
  const height = 240;
  const m = { left: 45, right: 25, top: 22, bottom: 38 };
  const plotW = width - m.left - m.right;
  const plotH = height - m.top - m.bottom;

  const yMin = 0.0;
  const yMax = 1.0;
  const threshold = 0.45;

  const mapX = (idx) =>
    m.left + (sorted.length === 1 ? plotW / 2 : (idx / (sorted.length - 1)) * plotW);
  const mapY = (prob) => m.top + (1 - Math.min(1, Math.max(0, prob))) * plotH;

  const thresholdY = mapY(threshold);

  const points = sorted.map((p, idx) => {
    const rawProb = Number(p.fault_probability ?? p.probabilities?.Faulty ?? 0);
    const prob = Number.isFinite(rawProb) ? rawProb : 0;
    const isFaulty = p.condition === 'Faulty' || prob > threshold;
    const x = mapX(idx);
    const y = mapY(prob);
    const ts = p.created_at ? String(p.created_at).slice(11, 19) : `#${p.id || idx + 1}`;
    return {
      ...p,
      x,
      y,
      prob,
      isFaulty,
      ts,
      label: p.predicted_fault_category || (isFaulty ? 'Faulty' : 'Healthy'),
    };
  });

  const lineD = points.map((pt, i) => `${i === 0 ? 'M' : 'L'} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`).join(' ');
  const areaD = `${lineD} L ${points[points.length - 1].x.toFixed(1)} ${(height - m.bottom).toFixed(1)} L ${points[0].x.toFixed(1)} ${(height - m.bottom).toFixed(1)} Z`;

  const yTicks = [0.0, 0.25, 0.5, 0.75, 1.0];

  return (
    <div>
      <div className="row-between" style={{ marginBottom: 6, fontSize: 12 }}>
        <div className="row-gap" style={{ gap: 12 }}>
          <span className="mono" style={{ color: '#94a3b8' }}>
            Latest: <strong style={{ color: points[points.length - 1].isFaulty ? '#ef4444' : '#10b981' }}>
              {(points[points.length - 1].prob * 100).toFixed(1)}% ({points[points.length - 1].isFaulty ? 'Faulty' : 'Healthy'})
            </strong>
          </span>
          <span className="mono" style={{ color: '#64748b' }}>
            Total Samples: {sorted.length}
          </span>
        </div>
        <div className="row-gap" style={{ gap: 10 }}>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, color: '#10b981', fontSize: 11.5 }}>
            <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#10b981' }} /> Healthy
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, color: '#ef4444', fontSize: 11.5 }}>
            <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#ef4444' }} /> Faulty
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, color: '#f59e0b', fontSize: 11.5 }}>
            <span style={{ width: 14, height: 2, background: '#f59e0b', borderTop: '1px dashed #f59e0b' }} /> Threshold (0.45)
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: 'auto', display: 'block' }}>
        <defs>
          <linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.25" />
            <stop offset="100%" stopColor="#22d3ee" stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {/* Y Grid & Labels */}
        {yTicks.map((tick) => {
          const y = mapY(tick);
          return (
            <g key={tick}>
              <line x1={m.left} y1={y} x2={width - m.right} y2={y} stroke="#1e293b" strokeDasharray="3 3" />
              <text x={m.left - 8} y={y + 4} fill="#64748b" fontSize="10" textAnchor="end" fontFamily="JetBrains Mono">
                {(tick * 100).toFixed(0)}%
              </text>
            </g>
          );
        })}

        {/* 45% Decision Threshold Line */}
        <line
          x1={m.left}
          y1={thresholdY}
          x2={width - m.right}
          y2={thresholdY}
          stroke="#f59e0b"
          strokeWidth="1.5"
          strokeDasharray="4 4"
        />
        <text
          x={width - m.right - 4}
          y={thresholdY - 5}
          fill="#f59e0b"
          fontSize="9.5"
          textAnchor="end"
          fontFamily="JetBrains Mono"
        >
          Decision Threshold 0.45
        </text>

        {/* Area under curve */}
        <path d={areaD} fill="url(#trendGradient)" />

        {/* Trend line */}
        <path d={lineD} fill="none" stroke="#22d3ee" strokeWidth="2.2" />

        {/* Data points */}
        {points.map((pt, idx) => {
          const fillColor = pt.isFaulty ? '#ef4444' : '#10b981';
          return (
            <g key={pt.id || idx}>
              <circle
                cx={pt.x}
                cy={pt.y}
                r={idx === points.length - 1 ? 5 : 3.8}
                fill={fillColor}
                stroke="#090d14"
                strokeWidth="1.8"
                style={{ cursor: 'pointer' }}
              >
                <title>{`Prediction #${pt.id || idx + 1}: ${pt.label} (${(pt.prob * 100).toFixed(1)}% prob) @ ${pt.ts}`}</title>
              </circle>
              {/* Show X timestamp label for selected points */}
              {(points.length <= 8 || idx === 0 || idx === points.length - 1 || idx % Math.ceil(points.length / 6) === 0) && (
                <text
                  x={pt.x}
                  y={height - 12}
                  fill="#64748b"
                  fontSize="9.5"
                  textAnchor="middle"
                  fontFamily="JetBrains Mono"
                >
                  {pt.ts}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/**
 * Graph 2: Maintenance Work Order Overview Chart
 * Compact SVG doughnut chart representing the distribution of work orders by status
 * (Open, In Progress, Closed/Resolved), with total count and status breakdown.
 */
export function MaintenanceOverviewChart({ records = [] }) {
  if (!records || records.length === 0) {
    return (
      <div className="card-alt" style={{ padding: '28px 16px', textAlign: 'center', color: '#94a3b8' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#cbd5e1', marginBottom: 4 }}>
          No Maintenance Work Orders
        </div>
        <div style={{ fontSize: 12, color: '#64748b' }}>
          Maintenance work orders are created and tracked when sensor anomalies or engine faults occur.
        </div>
      </div>
    );
  }

  const counts = {
    open: 0,
    inProgress: 0,
    resolved: 0,
    other: 0,
  };

  records.forEach((r) => {
    const st = String(r.status || '').toLowerCase();
    if (st === 'open') {
      counts.open += 1;
    } else if (st === 'in progress') {
      counts.inProgress += 1;
    } else if (st === 'resolved' || st === 'closed') {
      counts.resolved += 1;
    } else {
      counts.other += 1;
    }
  });

  const total = records.length;

  const slices = [
    { label: 'Open', count: counts.open, color: '#f59e0b' },
    { label: 'In Progress', count: counts.inProgress, color: '#22d3ee' },
    { label: 'Resolved', count: counts.resolved, color: '#10b981' },
    ...(counts.other > 0 ? [{ label: 'Other', count: counts.other, color: '#64748b' }] : []),
  ].filter((s) => s.count > 0);

  // SVG Doughnut geometry
  const size = 200;
  const cx = 95;
  const cy = 100;
  const rOuter = 70;
  const rInner = 46;

  let startAngle = -Math.PI / 2;

  const paths = slices.map((s) => {
    const fraction = s.count / total;
    const angle = fraction * 2 * Math.PI;
    const endAngle = startAngle + angle;

    // Outer arc points
    const x1 = cx + rOuter * Math.cos(startAngle);
    const y1 = cy + rOuter * Math.sin(startAngle);
    const x2 = cx + rOuter * Math.cos(endAngle);
    const y2 = cy + rOuter * Math.sin(endAngle);

    // Inner arc points
    const x3 = cx + rInner * Math.cos(endAngle);
    const y3 = cy + rInner * Math.sin(endAngle);
    const x4 = cx + rInner * Math.cos(startAngle);
    const y4 = cy + rInner * Math.sin(startAngle);

    const largeArc = angle > Math.PI ? 1 : 0;

    const pathData =
      slices.length === 1
        ? `M ${cx} ${cy - rOuter} A ${rOuter} ${rOuter} 0 1 1 ${cx - 0.001} ${cy - rOuter} M ${cx} ${cy - rInner} A ${rInner} ${rInner} 0 1 0 ${cx - 0.001} ${cy - rInner} Z`
        : `M ${x1} ${y1} A ${rOuter} ${rOuter} 0 ${largeArc} 1 ${x2} ${y2} L ${x3} ${y3} A ${rInner} ${rInner} 0 ${largeArc} 0 ${x4} ${y4} Z`;

    startAngle = endAngle;
    return { ...s, pathData, fraction };
  });

  const verifiedRestoredCount = records.filter(
    (r) => r.verification_status === 'Verified Restored'
  ).length;

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
      <div style={{ flexShrink: 0 }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          {paths.map((p) => (
            <path key={p.label} d={p.pathData} fill={p.color} stroke="#090d14" strokeWidth="1.5">
              <title>{`${p.label}: ${p.count} (${(p.fraction * 100).toFixed(1)}%)`}</title>
            </path>
          ))}
          {/* Doughnut Center text */}
          <text x={cx} y={cy - 2} textAnchor="middle" fill="#ffffff" fontSize="22" fontWeight="700" fontFamily="JetBrains Mono">
            {total}
          </text>
          <text x={cx} y={cy + 15} textAnchor="middle" fill="#94a3b8" fontSize="10.5">
            Work Orders
          </text>
        </svg>
      </div>

      <div style={{ flex: 1, minWidth: 160 }}>
        <div className="stack-sm">
          {slices.map((s) => (
            <div key={s.label} className="row-between" style={{ fontSize: 12.5 }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 9, height: 9, borderRadius: '50%', background: s.color }} />
                <span>{s.label}</span>
              </span>
              <span className="mono" style={{ fontWeight: 600 }}>
                {s.count} <span style={{ color: '#64748b', fontSize: 11 }}>({((s.count / total) * 100).toFixed(0)}%)</span>
              </span>
            </div>
          ))}

          {verifiedRestoredCount > 0 && (
            <div
              style={{
                marginTop: 8,
                padding: '6px 8px',
                background: 'rgba(16, 185, 129, 0.1)',
                border: '1px solid rgba(16, 185, 129, 0.25)',
                borderRadius: 6,
                fontSize: 11.5,
                color: '#34d399',
              }}
            >
              ✓ {verifiedRestoredCount} ticket(s) verified restored with fresh post-repair telemetry
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
