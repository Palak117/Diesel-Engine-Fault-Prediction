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
