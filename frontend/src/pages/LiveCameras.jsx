import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Video,
  RefreshCw,
  Smartphone,
  Radio,
  Play,
  Square,
  AlertTriangle,
  Settings,
  ShieldAlert
} from 'lucide-react';
import {
  startStream,
  stopStream
} from '../services/api';
import MjpegStreamPlayer from '../components/MjpegStreamPlayer';
import { useLiveRealtime } from '../hooks/useLiveRealtime';

const LiveCameras = () => {
  const {
    overview,
    streamTicket,
    transport,
    loading,
    errorMsg,
    setErrorMsg,
    loadSnapshot
  } = useLiveRealtime({ fallbackLabels: { ws: 'WS LIVE', sse: 'SSE LIVE' } });
  const [selectedStreamId, setSelectedStreamId] = useState(null);

  useEffect(() => {
    const streams = overview?.streams || [];
    if (streams.length > 0 && (!selectedStreamId || !streams.some((s) => s.streamId === selectedStreamId))) {
      setSelectedStreamId(streams[0].streamId);
    }
  }, [overview, selectedStreamId]);

  const streams = overview?.streams || [];
  const selectedStream = streams.find((s) => s.streamId === selectedStreamId) || streams[0] || null;
  const metrics = selectedStream?.metrics || null;
  const modelCaps = overview?.modelCapabilities || null;
  const detections = metrics?.detections || [];
  const displayedFps = selectedStream?.displayedFps ?? metrics?.displayedFps ?? selectedStream?.fps ?? 0;
  const processingFps = selectedStream?.processingFps ?? metrics?.processingFps ?? 0;
  const frameAgeMs = selectedStream?.frameAgeMs ?? metrics?.frameAgeMs ?? null;
  const streamLatencyMs = selectedStream?.pipelineLatencyMs ?? metrics?.pipelineLatencyMs ?? selectedStream?.latencyMs ?? null;
  const droppedFrames = selectedStream?.droppedFrames ?? metrics?.droppedFrames ?? 0;
  const reconnectAttempts = selectedStream?.reconnectAttempts ?? 0;

  const formatConnectionState = (s) => {
    if (!s) return 'STOPPED';
    const st = s.status || 'STOPPED';
    const ageMs = s.frameAgeMs ?? s.metrics?.frameAgeMs;
    if (st === 'LIVE' && typeof ageMs === 'number' && ageMs >= 4500) {
      return 'STALE FRAMES';
    }
    if (st === 'LIVE') return 'LIVE (FRESH)';
    if (st === 'STALLED') return 'CONNECTED (STALE)';
    if (st === 'CONNECTING' || st === 'RETRYING') return 'RECONNECTING';
    if (st === 'OFFLINE') return 'CAMERA OFFLINE';
    return st;
  };

  const handleStart = async (id) => {
    setErrorMsg('');
    try {
      await startStream(id);
      await loadSnapshot();
    } catch (err) {
      setErrorMsg(err.response?.data?.message || err.message);
    }
  };

  const handleStop = async (id) => {
    setErrorMsg('');
    try {
      await stopStream(id);
      await loadSnapshot();
    } catch (err) {
      setErrorMsg(err.response?.data?.message || err.message);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h2 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Video size={22} /> Live Camera Monitoring &amp; Real AI Detections
          </h2>
          <p className="page-subtitle">
            Ultra-low-latency Moto G32 IP Webcam via Tailscale (<code>100.104.29.10:8080/video</code>) with latest-frame-first YOLOv8 + ByteTrack inference.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <span className={`health-pill ${transport.includes('LIVE') ? 'live' : 'stalled'}`}>{transport}</span>
          <span className={`health-pill ${overview?.aiEngineOnline ? 'live' : 'offline'}`}>
            {overview?.aiEngineOnline ? 'AI ENGINE ONLINE' : 'AI ENGINE OFFLINE'}
          </span>
          <button type="button" className="btn-secondary" onClick={loadSnapshot}>
            <RefreshCw size={15} /> Refresh
          </button>
          <Link to="/phone-streams" className="btn-primary" style={{ textDecoration: 'none' }}>
            <Settings size={15} /> Manage Cameras
          </Link>
        </div>
      </div>

      {errorMsg && (
        <div className="panel" style={{ borderColor: 'var(--status-severe-border)', backgroundColor: 'var(--status-severe-bg)', marginBottom: '1rem', color: 'var(--status-severe-text)' }}>
          <AlertTriangle size={15} style={{ verticalAlign: 'middle', marginRight: '0.4rem' }} />
          {errorMsg}
        </div>
      )}

      {/* Honest Emergency Capability Banner */}
      {modelCaps && !modelCaps.emergencyClassesSupported && (
        <div className="safety-banner" style={{ marginBottom: '1rem' }}>
          <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShieldAlert size={16} />
            <strong>Emergency Vehicle Detection: Unavailable</strong> — {modelCaps.emergencyLimitation}
          </span>
        </div>
      )}

      {/* Main Live Video + Real Telemetry Panel */}
      <div className="live-monitor-layout">
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Smartphone size={17} />
              <strong>{selectedStream ? selectedStream.name : 'No Live Camera Selected'}</strong>
              {selectedStream && (
                <span className={`health-pill ${(selectedStream.status || 'stopped').toLowerCase()}`}>
                  {formatConnectionState(selectedStream)}
                </span>
              )}
            </div>
            {selectedStream && (
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  Disp: {displayedFps ? `${displayedFps} FPS` : '0 FPS'}
                  {' • '}AI: {processingFps ? `${processingFps} FPS` : '0 FPS'}
                  {frameAgeMs !== null ? ` • Age: ${Math.round(frameAgeMs)} ms` : ''}
                  {streamLatencyMs ? ` • Lat: ${Math.round(streamLatencyMs)} ms` : ''}
                </span>
                {selectedStream.status === 'LIVE' || selectedStream.status === 'CONNECTING' || selectedStream.status === 'STALLED' || selectedStream.status === 'RETRYING' ? (
                  <button type="button" className="btn-secondary" onClick={() => handleStop(selectedStream.streamId)}>
                    <Square size={13} /> Stop
                  </button>
                ) : (
                  <button type="button" className="btn-primary" onClick={() => handleStart(selectedStream.streamId)}>
                    <Play size={13} /> Start
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="stream-preview-box" style={{ borderRadius: '6px', minHeight: '320px' }}>
            {selectedStream && selectedStream.status !== 'STOPPED' && overview?.aiEngineOnline ? (
              <MjpegStreamPlayer
                key={selectedStream.streamId}
                src={selectedStream.annotatedStreamUrl}
                ticket={streamTicket}
                status={selectedStream.status}
                lastError={selectedStream.lastError}
                lastFrameAt={selectedStream.lastFrameAt}
                frameAgeMs={frameAgeMs}
                alt={`Live AI annotated feed for ${selectedStream.name}`}
              />
            ) : selectedStream ? (
              <div style={{ textAlign: 'center', color: '#cbd5e1', padding: '1.5rem' }}>
                <Radio size={36} style={{ marginBottom: '0.5rem', opacity: 0.7 }} />
                <div style={{ fontWeight: 700 }}>
                  Camera {selectedStream.streamId} is {selectedStream.status || 'STOPPED'}
                </div>
                <div style={{ fontSize: '0.78rem', marginTop: '0.25rem', opacity: 0.85, maxWidth: '420px' }}>
                  {selectedStream.lastError
                    ? selectedStream.lastError
                    : !overview?.aiEngineOnline
                      ? 'AI Engine is offline. Start the Python FastAPI service on port 8000.'
                      : 'Click Start to begin live Tailscale IP Webcam + YOLO stream processing.'}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#cbd5e1', padding: '1.5rem' }}>
                <Video size={36} style={{ marginBottom: '0.5rem', opacity: 0.6 }} />
                <div>No Moto G32 Tailscale camera configured yet.</div>
                <Link to="/phone-streams" className="btn-primary" style={{ marginTop: '0.75rem', textDecoration: 'none' }}>
                  Configure Moto G32 Tailscale Camera
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Real-Time Camera Telemetry */}
        <div className="panel">
          <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.85rem' }}>Real Camera Telemetry</h3>
          {selectedStream ? (
            <>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem', fontSize: '0.82rem', marginBottom: '1rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Camera ID</span>
                  <strong style={{ fontFamily: 'var(--font-mono)' }}>{selectedStream.streamId}</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Road / Approach</span>
                  <strong>{selectedStream.roadName} ({selectedStream.approach})</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Last Frame Received</span>
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.74rem' }}>
                    {selectedStream.lastFrameAt ? new Date(selectedStream.lastFrameAt).toLocaleTimeString() : 'Never'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Frame Age / Stream Latency</span>
                  <strong style={{ fontFamily: 'var(--font-mono)', fontSize: '0.76rem' }}>
                    {frameAgeMs !== null ? `${Math.round(frameAgeMs)} ms` : '—'} / {streamLatencyMs !== null ? `${Math.round(streamLatencyMs)} ms` : '—'}
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Displayed / AI FPS</span>
                  <strong style={{ fontFamily: 'var(--font-mono)', fontSize: '0.76rem' }}>
                    {displayedFps || 0} FPS / {processingFps || 0} FPS
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Dropped Frames / Reconnects</span>
                  <strong style={{ fontFamily: 'var(--font-mono)', fontSize: '0.76rem' }}>
                    {droppedFrames} / {reconnectAttempts}
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Density / Congestion</span>
                  <span className={`status-badge ${(metrics?.congestionLevel || 'low').toLowerCase()}`}>
                    {metrics?.densityLevel || 'LOW'} / {metrics?.congestionLevel || 'LOW'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Speed</span>
                  <strong>
                    {metrics?.averageSpeedKmh === null || metrics?.averageSpeedKmh === undefined
                      ? 'Unavailable (uncalibrated)'
                      : `${metrics.averageSpeedKmh} km/h`}
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-muted)' }}>Flow (Last 60s / Rate)</span>
                  <strong style={{ fontFamily: 'var(--font-mono)' }}>
                    {metrics?.intervalCount ?? 0} veh/min ({metrics?.flowRateVph ?? 0} veh/hr)
                  </strong>
                </div>
              </div>

              <h4 style={{ fontSize: '0.74rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
                Real Vehicle Class Counts (Current Frame / Line Total: {metrics?.lineCrossedTotal ?? 0})
              </h4>
              <div className="mini-metrics-grid" style={{ padding: 0, borderTop: 'none', marginBottom: '1rem' }}>
                <div className="mini-metric-cell">
                  <div className="mini-metric-label">Cars</div>
                  <div className="mini-metric-val">{metrics?.classCounts?.cars ?? 0}</div>
                </div>
                <div className="mini-metric-cell">
                  <div className="mini-metric-label">Bikes</div>
                  <div className="mini-metric-val">{metrics?.classCounts?.motorcycles ?? 0}</div>
                </div>
                <div className="mini-metric-cell">
                  <div className="mini-metric-label">Buses</div>
                  <div className="mini-metric-val">{metrics?.classCounts?.buses ?? 0}</div>
                </div>
                <div className="mini-metric-cell">
                  <div className="mini-metric-label">Trucks</div>
                  <div className="mini-metric-val">{metrics?.classCounts?.trucks ?? 0}</div>
                </div>
              </div>

              <h4 style={{ fontSize: '0.74rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                Live Tracked Objects ({detections.length})
              </h4>
              {detections.length === 0 ? (
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  {selectedStream.status === 'LIVE' ? 'No vehicles currently detected in frame.' : 'Stream inactive.'}
                </div>
              ) : (
                <div className="table-wrapper" style={{ maxHeight: '180px', overflowY: 'auto' }}>
                  <table className="custom-table">
                    <thead>
                      <tr>
                        <th>Track</th>
                        <th>Class</th>
                        <th>Conf</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detections.map((d, idx) => (
                        <tr key={`${d.trackId}_${idx}`}>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>#{d.trackId}</td>
                          <td style={{ textTransform: 'capitalize' }}>{d.className}</td>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>{Math.round((d.confidence || 0) * 100)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : (
            <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Select or add a live camera to inspect real telemetry.</div>
          )}
        </div>
      </div>

      {/* Multi-Camera Grid */}
      <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.75rem' }}>
        Registered Live Cameras ({streams.length})
      </h3>
      {loading ? (
        <div className="loading-box"><div className="spinner" /><span>Loading camera feeds...</span></div>
      ) : streams.length === 0 ? (
        <div className="panel empty-box">No live cameras registered.</div>
      ) : (
        <div className="control-room-grid">
          {streams.map((s) => (
            <div
              key={s.streamId}
              className="stream-tile"
              style={{
                cursor: 'pointer',
                border: selectedStream?.streamId === s.streamId ? '2px solid var(--brand-primary)' : undefined
              }}
              onClick={() => setSelectedStreamId(s.streamId)}
            >
              <div className="stream-tile-header">
                <div>
                  <strong>{s.name}</strong>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{s.roadName} • {s.approach}</div>
                </div>
                <span className={`health-pill ${(s.status || 'stopped').toLowerCase()}`}>{s.status || 'STOPPED'}</span>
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
                    frameAgeMs={s.frameAgeMs ?? s.metrics?.frameAgeMs}
                    alt={s.name}
                  />
                ) : (
                  <span style={{ color: '#cbd5e1', fontSize: '0.78rem', textAlign: 'center', padding: '0.5rem' }}>
                    {s.status || 'STOPPED'}
                    {s.lastError ? ` — ${s.lastError}` : ''}
                  </span>
                )}
              </div>
              <div style={{ padding: '0.6rem 0.9rem', fontSize: '0.76rem', display: 'flex', justifyContent: 'space-between' }}>
                <span>In ROI: <strong>{s.metrics?.activeVehicles ?? 0}</strong></span>
                <span>Line Crossed: <strong>{s.metrics?.lineCrossedTotal ?? 0}</strong></span>
                <span>{s.metrics?.congestionLevel || 'LOW'}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default LiveCameras;
