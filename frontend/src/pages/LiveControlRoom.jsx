import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Play,
  Square,
  Radio,
  Settings,
  ShieldAlert,
  Smartphone
} from 'lucide-react';
import {
  startStream,
  stopStream
} from '../services/api';
import MjpegStreamPlayer from '../components/MjpegStreamPlayer';
import { useLiveRealtime } from '../hooks/useLiveRealtime';

const LiveControlRoom = () => {
  const {
    overview,
    streamTicket,
    transport: transportName,
    connected: sseConnected,
    loading,
    errorMsg: actionErr,
    setErrorMsg: setActionErr,
    loadSnapshot
  } = useLiveRealtime({ fallbackLabels: { ws: 'WS LIVE (1s)', sse: 'SSE LIVE (1s)' } });
  const [alerts] = useState([]);
  const [stopAlertMode, setStopAlertMode] = useState(15); // 5 | 15 | 30 | 60 | 'custom'
  const [customStopSec, setCustomStopSec] = useState(15);
  const stopThresholdSec = stopAlertMode === 'custom' ? Math.max(1, Number(customStopSec) || 15) : Number(stopAlertMode);

  const handleToggleStream = async (stream) => {
    setActionErr('');
    try {
      if (stream.status === 'LIVE' || stream.status === 'CONNECTING' || stream.status === 'RETRYING') {
        await stopStream(stream.streamId);
      } else {
        await startStream(stream.streamId);
      }
      await loadSnapshot();
    } catch (err) {
      setActionErr(err.response?.data?.message || err.message);
    }
  };

  const streams = overview?.streams || [];
  const junctions = overview?.junctions || {};

  // Build derived live alerts from stream health, emergencies, accidents, fail-safe
  const liveConditions = [];
  Object.entries(junctions).forEach(([jid, dec]) => {
    if (dec.failSafeMode) {
      liveConditions.push({
        id: `fs_${jid}`,
        severity: 'CRITICAL',
        title: `FAIL-SAFE MODE (${jid})`,
        message: 'All streams offline or stalled; running fixed-time schedule.'
      });
    }
    if (dec.emergencyOverride?.isActive) {
      liveConditions.push({
        id: `em_${jid}`,
        severity: 'CRITICAL',
        title: `EMERGENCY CORRIDOR (${jid})`,
        message: `${dec.emergencyOverride.vehicleType} on ${dec.emergencyOverride.approach}`
      });
    }
    (dec.warnings || []).forEach((w, idx) => {
      liveConditions.push({
        id: `warn_${jid}_${idx}`,
        severity: 'HIGH',
        title: `Junction Warning (${jid})`,
        message: w
      });
    });
  });
  streams.forEach((s) => {
    if (s.status === 'STALLED' || s.status === 'OFFLINE') {
      liveConditions.push({
        id: `lost_${s.streamId}`,
        severity: 'HIGH',
        title: `Stream ${s.status}: ${s.roadName}`,
        message: `Phone stream ${s.streamId} is ${s.status.toLowerCase()}. Waiting for reconnect.`
      });
    }
    if (s.metrics?.accidentDetected) {
      liveConditions.push({
        id: `acc_${s.streamId}`,
        severity: 'CRITICAL',
        title: `Possible Accident on ${s.roadName}`,
        message: `Kinematic collision heuristic triggered on ${s.approach}.`
      });
    }
    if (s.metrics?.animalHazardDetected) {
      liveConditions.push({
        id: `anm_${s.streamId}`,
        severity: 'HIGH',
        title: `Stray Animal Hazard on ${s.roadName}`,
        message: `Caution signal hold active on ${s.approach}.`
      });
    }
    (s.metrics?.stoppedVehicles || []).forEach((sv) => {
      if ((sv.stoppedDurationSec || 0) >= stopThresholdSec) {
        liveConditions.push({
          id: `stop_${s.streamId}_${sv.trackId}`,
          severity: 'HIGH',
          title: `Long-Duration Stopped Vehicle (${s.roadName})`,
          message: `Track #${sv.trackId} (${sv.category}) stationary for ${sv.stoppedDurationSec}s (threshold ${stopThresholdSec}s). Possible obstruction for review.`
        });
      }
    });
  });

  const allStoppedVehicles = streams.flatMap((s) =>
    (s.metrics?.stoppedVehicles || []).map((sv) => ({ ...sv, roadName: s.roadName }))
  );

  const getDecisionForStream = (s) => {
    if (!s.junctionId || !junctions[s.junctionId]) {
      return {
        state: 'N/A',
        secondsRemaining: 0,
        reason: s.junctionId
          ? 'Waiting for AI Engine junction decision (start streams or AI service)...'
          : 'Advisory only — standalone road (no junction signal plan)',
        confidence: s.status === 'LIVE' ? 0.9 : 0.2
      };
    }
    const dec = junctions[s.junctionId];
    return (
      dec.approachesDecision?.[s.approach] || {
        state: dec.signalStates?.[s.approach] || 'RED',
        secondsRemaining: dec.remainingSeconds || 0,
        reason: `Phase ${dec.phaseState}`,
        confidence: 0.8
      }
    );
  };

  const getNextPhaseSummary = (dec) => {
    if (!dec || dec.advisoryOnly) return 'Standalone monitoring (no phase rotation)';
    const phases = dec.phases || [];
    if (phases.length <= 1) return 'Single approach';
    const nextIdx = ((dec.activePhaseIndex || 0) + 1) % phases.length;
    const nextApproaches = phases[nextIdx] || [];
    return `${nextApproaches.join(' + ')} (demand-weighted turn)`;
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h2 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Radio size={22} /> Live Control Room (Multi-Phone Signals)
          </h2>
          <p className="page-subtitle">
            Real-time per-road computer-vision status and recommended RED / YELLOW / GREEN signal decisions across all connected phones.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.6rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <span className={`health-pill ${sseConnected ? 'live' : 'stalled'}`}>
            {transportName}
          </span>
          <span className={`health-pill ${overview?.aiEngineOnline ? 'live' : 'offline'}`}>
            {overview?.aiEngineOnline ? 'AI ENGINE ONLINE' : 'AI ENGINE OFFLINE'}
          </span>
          <Link to="/phone-streams" className="btn-primary" style={{ textDecoration: 'none' }}>
            <Settings size={15} /> Setup Phone Streams
          </Link>
        </div>
      </div>

      {/* Mandatory Safety Warning Banner */}
      <div className="safety-banner">
        <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <ShieldAlert size={18} />
          Recommended signal only. Not connected to real traffic lights.
        </span>
        {overview?.demoMode && (
          <span className="status-badge moderate">SIMULATED DEMO MODE ACTIVE</span>
        )}
      </div>

      {actionErr && (
        <div
          className="panel"
          style={{
            borderColor: '#ef4444',
            background: 'rgba(239, 68, 68, 0.14)',
            marginBottom: '1rem',
            color: 'var(--text-primary)'
          }}
        >
          {actionErr}
        </div>
      )}

      {/* Junction Summary Bars */}
      {Object.entries(junctions).map(([jid, dec]) => {
        const totalWaiting = streams
          .filter((s) => s.junctionId === jid)
          .reduce((acc, s) => acc + (s.metrics?.queueCount ?? s.metrics?.activeVehicles ?? 0), 0);
        const greenList = (dec.activeApproaches || []).filter(
          (a) => dec.signalStates?.[a] === 'GREEN'
        );
        return (
          <div
            key={jid}
            className="panel"
            style={{
              marginBottom: '1.15rem',
              borderLeft: `5px solid ${dec.failSafeMode ? '#DC2626' : '#0F766E'}`
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.8rem', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                  Junction {jid} {dec.failSafeMode ? '• FAIL-SAFE MODE' : dec.advisoryOnly ? '• ADVISORY ONLY' : '• ADAPTIVE WEBSTER'}
                </div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700, marginTop: '0.2rem' }}>
                  {dec.advisoryOnly
                    ? 'Single Road Monitoring — No Signal Plan'
                    : greenList.length > 0
                    ? `GREEN NOW: ${greenList.join(' + ')} (${dec.remainingSeconds}s remaining)`
                    : `CLEARANCE PHASE: ${dec.phaseState} (${dec.remainingSeconds}s)`}
                </div>
              </div>
              <div style={{ display: 'flex', gap: '1.25rem', flexWrap: 'wrap', fontSize: '0.82rem' }}>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>NEXT UP</span>
                  <strong>{getNextPhaseSummary(dec)}</strong>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>TOTAL WAITING</span>
                  <strong>{totalWaiting} vehicles</strong>
                </div>
              </div>
            </div>
          </div>
        );
      })}

      {/* Responsive Multi-Phone Tile Grid */}
      {loading ? (
        <div className="loading-box"><div className="spinner" /><span>Connecting to live streams...</span></div>
      ) : streams.length === 0 ? (
        <div className="panel empty-box">
          <Smartphone size={36} />
          <p>No phone streams registered yet.</p>
          <Link to="/phone-streams" className="btn-primary" style={{ textDecoration: 'none' }}>
            Add Your First Phone Stream
          </Link>
        </div>
      ) : (
        <div className="control-room-grid">
          {streams.map((s) => {
            const dec = getDecisionForStream(s);
            const sigState = dec.state || 'N/A';
            const lampClass =
              sigState === 'GREEN'
                ? 'green'
                : sigState === 'YELLOW'
                ? 'yellow'
                : sigState === 'RED'
                ? 'red'
                : 'na';
            const m = s.metrics || {};
            const isRunning = ['LIVE', 'CONNECTING', 'STALLED', 'RETRYING'].includes(s.status);
            const dispFps = s.displayedFps ?? m.displayedFps ?? s.fps ?? 0;
            const procFps = s.processingFps ?? m.processingFps ?? 0;
            const ageMs = s.frameAgeMs ?? m.frameAgeMs ?? null;
            const latMs = s.pipelineLatencyMs ?? m.pipelineLatencyMs ?? s.latencyMs ?? null;

            return (
              <div key={s.streamId} className="stream-tile">
                <div className="stream-tile-header">
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>{s.roadName || s.name}</div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                      {s.junctionId ? `${s.junctionId} • ${s.approach}` : 'Standalone Road (Advisory Only)'}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                    <span className={`health-pill ${(s.status || 'stopped').toLowerCase()}`}>
                      {s.status || 'STOPPED'}
                    </span>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: '0.25rem 0.5rem', fontSize: '0.72rem' }}
                      onClick={() => handleToggleStream(s)}
                      title={isRunning ? 'Stop stream' : 'Start stream'}
                    >
                      {isRunning ? <Square size={12} /> : <Play size={12} />}
                    </button>
                  </div>
                </div>

                <div className="stream-preview-box">
                  {s.status !== 'STOPPED' && overview?.aiEngineOnline ? (
                    <MjpegStreamPlayer
                      compact
                      src={s.annotatedStreamUrl}
                      ticket={streamTicket}
                      status={s.status}
                      lastError={s.lastError}
                      lastFrameAt={s.lastFrameAt}
                      frameAgeMs={ageMs}
                      alt={`Live annotated view of ${s.roadName}`}
                    />
                  ) : (
                    <div style={{ textAlign: 'center', color: '#cbd5e1', padding: '1rem', fontSize: '0.8rem' }}>
                      <Activity size={28} style={{ marginBottom: '0.4rem', opacity: 0.7 }} />
                      <div>
                        {s.status === 'STOPPED'
                          ? 'Stream stopped — press Start to ingest'
                          : s.lastError
                            ? `${s.status}: ${s.lastError}`
                            : `Stream status: ${s.status}`}
                      </div>
                    </div>
                  )}
                  <div
                    style={{
                      position: 'absolute',
                      bottom: '6px',
                      right: '8px',
                      background: 'rgba(0,0,0,0.65)',
                      color: '#fff',
                      fontSize: '0.68rem',
                      fontFamily: 'var(--font-mono)',
                      padding: '2px 6px',
                      borderRadius: '4px'
                    }}
                  >
                    {dispFps ? `${dispFps} FPS` : '0 FPS'} (AI {procFps || 0}) • {ageMs !== null ? `${Math.round(ageMs)} ms age` : (latMs ? `${Math.round(latMs)} ms` : '—')}
                  </div>
                </div>

                {/* Per-road CV Metrics */}
                <div className="mini-metrics-grid">
                  <div className="mini-metric-cell">
                    <div className="mini-metric-label">In ROI</div>
                    <div className="mini-metric-val">{m.activeVehicles ?? 0}</div>
                  </div>
                  <div className="mini-metric-cell">
                    <div className="mini-metric-label">Queue</div>
                    <div className="mini-metric-val">{m.queueCount ?? 0}</div>
                  </div>
                  <div className="mini-metric-cell">
                    <div className="mini-metric-label">Speed</div>
                    <div className="mini-metric-val">
                      {m.averageSpeedKmh === null || m.averageSpeedKmh === undefined
                        ? <span style={{ fontSize: '0.72rem' }}>Uncalib.</span>
                        : <>{m.averageSpeedKmh} <span style={{ fontSize: '0.65rem' }}>km/h</span></>}
                    </div>
                  </div>
                  <div className="mini-metric-cell">
                    <div className="mini-metric-label">Congestion</div>
                    <div className="mini-metric-val" style={{ fontSize: '0.78rem' }}>{m.congestionLevel || 'LOW'}</div>
                  </div>
                </div>

                {/* Movement Breakdown, Entry/Exit & Stopped Category Summary */}
                <div style={{ fontSize: '0.73rem', color: 'var(--text-secondary)', padding: '0.45rem 0.55rem', borderRadius: '6px', background: 'var(--bg-canvas-subtle)', marginBottom: '0.6rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.35rem' }}>
                    <span>
                      <strong>Moving:</strong> {m.movingCount ?? 0} &bull; <strong>Slow:</strong> {m.slowMovingCount ?? 0} &bull; <strong>Stopped:</strong> {m.stoppedCount ?? 0}
                    </span>
                    <span>
                      <strong>In:</strong> {m.entriesTotal ?? 0} ({m.entriesPerMinute ?? 0}/m) &bull; <strong>Out:</strong> {m.exitsTotal ?? 0} ({m.exitsPerMinute ?? 0}/m)
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.35rem', color: 'var(--text-muted)' }}>
                    <span>
                      Stopped by Type: {m.stoppedByCategory?.cars ?? 0}C / {m.stoppedByCategory?.motorcycles ?? 0}M / {m.stoppedByCategory?.buses ?? 0}B / {m.stoppedByCategory?.trucks ?? 0}T
                    </span>
                    {m.congestionReason && <span>{m.congestionReason}</span>}
                  </div>
                </div>

                {/* Signal Decision Lamp + Countdown + Plain-English Reason */}
                <div className="signal-decision-row">
                  <div className={`signal-lamp ${lampClass}`}>
                    {sigState === 'N/A' ? 'INFO' : `${dec.secondsRemaining ?? 0}s`}
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 800, fontSize: '0.9rem' }}>
                      {sigState === 'N/A' ? 'MONITORING ONLY' : `RECOMMENDED: ${sigState}`}
                    </div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: '0.15rem' }}>
                      {dec.reason}
                    </div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: '0.2rem', fontFamily: 'var(--font-mono)' }}>
                      Confidence: {Math.round((dec.confidence ?? 0) * 100)}%
                      {m.experimentalSignalLightColor && m.experimentalSignalLightColor !== 'UNKNOWN'
                        ? ` • Real Light (Exp): ${m.experimentalSignalLightColor}`
                        : ''}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Stopped Vehicle Duration & Obstruction Monitor */}
      <div className="panel" style={{ marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem', marginBottom: '0.75rem' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0, display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Activity size={17} /> Stopped Vehicle Duration Monitor ({allStoppedVehicles.length} active)
          </h3>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', flexWrap: 'wrap', fontSize: '0.75rem' }}>
            <span style={{ color: 'var(--text-muted)' }}>Alert Threshold:</span>
            {[5, 15, 30, 60].map((sec) => (
              <button
                key={sec}
                type="button"
                className={stopAlertMode === sec ? 'btn-primary' : 'btn-secondary'}
                style={{ padding: '0.2rem 0.5rem', fontSize: '0.72rem' }}
                onClick={() => setStopAlertMode(sec)}
              >
                {sec}s
              </button>
            ))}
            <button
              type="button"
              className={stopAlertMode === 'custom' ? 'btn-primary' : 'btn-secondary'}
              style={{ padding: '0.2rem 0.5rem', fontSize: '0.72rem' }}
              onClick={() => setStopAlertMode('custom')}
            >
              Custom
            </button>
            {stopAlertMode === 'custom' && (
              <input
                type="number"
                min={1}
                max={600}
                className="field-control"
                style={{ width: '68px', padding: '0.2rem 0.35rem', fontSize: '0.72rem' }}
                value={customStopSec}
                onChange={(e) => setCustomStopSec(e.target.value)}
              />
            )}
          </div>
        </div>
        {allStoppedVehicles.length === 0 ? (
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            No vehicles currently stopped in any monitored region.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="custom-table" style={{ fontSize: '0.8rem' }}>
              <thead>
                <tr>
                  <th>Track ID</th>
                  <th>Category</th>
                  <th>Camera / Road</th>
                  <th>Stopped Since</th>
                  <th>Duration</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {allStoppedVehicles.map((sv) => {
                  const isLong = (sv.stoppedDurationSec || 0) >= stopThresholdSec;
                  return (
                    <tr key={`${sv.cameraId}_${sv.trackId}`}>
                      <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>#{sv.trackId}</td>
                      <td style={{ textTransform: 'capitalize' }}>{sv.category}</td>
                      <td>{sv.roadName || sv.cameraId} ({sv.approach})</td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.74rem' }}>
                        {sv.stoppedStartTime ? new Date(sv.stoppedStartTime).toLocaleTimeString() : '—'}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700 }}>{sv.stoppedDurationSec}s</td>
                      <td>
                        <span className={`status-badge ${isLong ? 'severe' : 'moderate'}`}>
                          {isLong ? `LONG STOP (>=${stopThresholdSec}s)` : 'STOPPED'}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Alerts List */}
      <div className="panel">
        <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
          <AlertTriangle size={17} /> Control Room Alerts & Stream Health Warnings
        </h3>
        {liveConditions.length === 0 && alerts.length === 0 ? (
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>No active stream or safety alerts.</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {liveConditions.map((a) => (
              <div
                key={a.id}
                style={{
                  padding: '0.6rem 0.85rem',
                  borderRadius: '6px',
                  border: '1px solid var(--border-subtle)',
                  backgroundColor: 'var(--bg-canvas-subtle)',
                  fontSize: '0.82rem'
                }}
              >
                <span className={`status-badge ${a.severity === 'CRITICAL' ? 'severe' : 'high'}`} style={{ marginRight: '0.5rem' }}>
                  {a.severity}
                </span>
                <strong>{a.title}:</strong> {a.message}
              </div>
            ))}
            {alerts.slice(0, 5).map((a) => (
              <div
                key={a.alertId}
                style={{
                  padding: '0.6rem 0.85rem',
                  borderRadius: '6px',
                  border: '1px solid var(--border-subtle)',
                  fontSize: '0.8rem'
                }}
              >
                <span className="status-badge moderate" style={{ marginRight: '0.5rem' }}>{a.severity}</span>
                <strong>{a.title}:</strong> {a.message}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default LiveControlRoom;
