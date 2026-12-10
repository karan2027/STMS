import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Car,
  Bus,
  Truck,
  Bike,
  Activity,
  Clock,
  RefreshCw,
  Play,
  TrendingUp,
  Video,
  Upload,
  Wifi,
  WifiOff,
  Cpu,
  AlertTriangle,
  Scissors,
  ArrowRight,
  Maximize2
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend
} from 'recharts';
import MjpegStreamPlayer from '../components/MjpegStreamPlayer';
import VideoZoomModal from '../components/VideoZoomModal';
import { useTheme } from '../context/ThemeContext';
import { useLiveRealtime } from '../hooks/useLiveRealtime';
import {
  getTrafficSummary,
  getTrafficReadings,
  getAnalysisJobs,
  getLatestMultiBatch,
  getSimulationStatus,
  startLiveClipToSumo,
  getLiveClipToSumoStatus
} from '../services/api';

const VEHICLE_COLORS_LIGHT = {
  total: '#0F172A',
  cars: '#0F766E',
  motorcycles: '#0D9488',
  buses: '#D97706',
  trucks: '#64748B'
};

const VEHICLE_COLORS_DARK = {
  total: '#F8FAFC',
  cars: '#14B8A6',
  motorcycles: '#5EEAD4',
  buses: '#FBBF24',
  trucks: '#94A3B8'
};

function formatClock(dateObj) {
  return dateObj.toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  });
}

function formatIsoTime(isoStr) {
  if (!isoStr) return '—';
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return '—';
  return formatClock(d);
}

const Dashboard = () => {
  const { theme } = useTheme();
  const vehicleColors = theme === 'dark' ? VEHICLE_COLORS_DARK : VEHICLE_COLORS_LIGHT;

  // Real-time WebSocket / SSE telemetry from AI Engine + Backend
  const {
    overview,
    streamTicket,
    transport,
    connected: realtimeConnected,
    loading: liveLoading,
    errorMsg: liveError,
    loadSnapshot
  } = useLiveRealtime({ fallbackLabels: { ws: 'WS LIVE', sse: 'SSE LIVE' } });

  // Live digital clock (HH:MM:SS)
  const [clockText, setClockText] = useState(() => formatClock(new Date()));
  useEffect(() => {
    const t = setInterval(() => setClockText(formatClock(new Date())), 1000);
    return () => clearInterval(t);
  }, []);

  // Selected stream + graph period
  const [selectedStreamId, setSelectedStreamId] = useState('');
  const [graphWindowMin, setGraphWindowMin] = useState(30); // 10 | 30 | 0 (all)

  // Fallback historical summary/readings when no live stream is active
  const [histSummary, setHistSummary] = useState(null);
  const [histReadings, setHistReadings] = useState([]);
  const [videoSrc, setVideoSrc] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  // Timed live video capture state (5s / 10s / 20s / custom)
  const [clipDurationMode, setClipDurationMode] = useState(10); // 5 | 10 | 20 | 'custom'
  const [clipCustomSec, setClipCustomSec] = useState(15);
  const [clipJob, setClipJob] = useState(null);
  const [clipStarting, setClipStarting] = useState(false);
  const [clipError, setClipError] = useState('');
  const clipPollRef = useRef(null);

  // Latest multi-direction video batch & SUMO simulation status
  const [multiBatch, setMultiBatch] = useState(null);
  const [sumoStatus, setSumoStatus] = useState(null);
  const [inspectedDirection, setInspectedDirection] = useState(null);
  const isMountedRef = useRef(true);

  const fetchFallbackData = useCallback(async (isManual = false) => {
    try {
      if (isManual) setRefreshing(true);
      await loadSnapshot();
      const [sumRes, sumAnyRes, jobsRes, readRes, readAnyRes, batchRes, simRes] = await Promise.all([
        getTrafficSummary({ roadId: 'ROAD001' }).catch(() => ({ success: false })),
        getTrafficSummary({}).catch(() => ({ success: false })),
        getAnalysisJobs().catch(() => ({ data: [] })),
        getTrafficReadings({ roadId: 'ROAD001', limit: 30 }).catch(() => ({ success: false, data: [] })),
        getTrafficReadings({ limit: 30 }).catch(() => ({ success: false, data: [] })),
        getLatestMultiBatch().catch(() => ({ success: false, data: null })),
        getSimulationStatus().catch(() => ({ success: false, data: null }))
      ]);
      if (!isMountedRef.current) return;
      const chosenSum = (sumAnyRes?.success && (sumAnyRes.data?.totalVehicles > 0 || sumAnyRes.data?.corridorVehicles > 0))
        ? sumAnyRes.data
        : (sumRes?.success ? sumRes.data : null);
      if (chosenSum) setHistSummary(chosenSum);
      const chosenReadings = (readAnyRes?.success && readAnyRes.data?.length > 0)
        ? readAnyRes.data
        : (readRes?.success && Array.isArray(readRes.data) ? readRes.data : []);
      setHistReadings(chosenReadings);
      if (batchRes?.success) setMultiBatch(batchRes.data || null);
      if (simRes?.success) setSumoStatus(simRes.data || null);
      const batchCompletedDir = batchRes?.data?.directions?.find(
        (d) => d.status === 'completed' && d.processedVideoFilename
      );
      if (batchCompletedDir?.processedVideoFilename) {
        setVideoSrc(`/outputs/${batchCompletedDir.processedVideoFilename}`);
      } else if (jobsRes?.data?.length > 0) {
        const completed = jobsRes.data.find(
          (j) => j.status === 'completed' && (j.resultSummary?.outputs?.processedVideoFilename || j.processedVideoPath)
        );
        if (completed) {
          const fname =
            completed.resultSummary?.outputs?.processedVideoFilename ||
            completed.processedVideoPath?.split(/[\\/]/).pop();
          if (fname) setVideoSrc(`/outputs/${fname}`);
          // Also ensure histSummary reflects this latest completed job if summary query returned 0
          if ((!chosenSum || (chosenSum.totalVehicles === 0 && chosenSum.corridorVehicles === 0)) && completed.resultSummary?.vehicles) {
            const v = completed.resultSummary.vehicles;
            const lc = v.lineCrossings || v;
            setHistSummary({
              jobId: completed.jobId,
              totalVehicles: Number(lc.total || v.total || 0),
              corridorVehicles: Number(v.corridorMonitored?.total || lc.total || 0),
              vehicleCounts: {
                cars: Number(lc.cars || 0),
                motorcycles: Number(lc.motorcycles || 0),
                buses: Number(lc.buses || 0),
                trucks: Number(lc.trucks || 0)
              }
            });
          }
        }
      }
    } finally {
      if (isMountedRef.current) setRefreshing(false);
    }
  }, [loadSnapshot]);

  useEffect(() => {
    isMountedRef.current = true;
    fetchFallbackData(false);
    const t = setInterval(() => {
      getLatestMultiBatch().then((r) => {
        if (isMountedRef.current && r?.success) {
          setMultiBatch(r.data || null);
          const doneDir = r.data?.directions?.find((d) => d.status === 'completed' && d.processedVideoFilename);
          if (doneDir?.processedVideoFilename) {
            setVideoSrc(`/outputs/${doneDir.processedVideoFilename}`);
          }
        }
      }).catch(() => {});
      getSimulationStatus().then((r) => {
        if (isMountedRef.current && r?.success) setSumoStatus(r.data || null);
      }).catch(() => {});
    }, 3000);
    return () => {
      isMountedRef.current = false;
      clearInterval(t);
      if (clipPollRef.current) clearInterval(clipPollRef.current);
    };
  }, [fetchFallbackData]);

  const streams = overview?.streams || [];
  const aiOnline = Boolean(overview?.aiEngineOnline);

  // Pick selected stream, or first LIVE stream, or first available stream
  const activeStream = useMemo(() => {
    if (!streams.length) return null;
    if (selectedStreamId) {
      const found = streams.find((s) => s.streamId === selectedStreamId);
      if (found) return found;
    }
    return streams.find((s) => s.status === 'LIVE') || streams[0];
  }, [streams, selectedStreamId]);

  const m = activeStream?.metrics || null;
  const h = activeStream?.health || null;
  const isStreamLive = activeStream?.status === 'LIVE';
  const cameraConnected = Boolean(m?.cameraConnected ?? h?.is_connected ?? isStreamLive);
  const aiRunning = Boolean(m?.aiDetectionRunning ?? (aiOnline && isStreamLive));

  // Real counts: use live stream when LIVE, else latest completed multiBatch, else historical summary
  const countedCats = isStreamLive ? (m?.countedByCategory || null) : null;
  const batchTotals = !isStreamLive && multiBatch?.status === 'completed' ? multiBatch.totals : null;
  const totalDetected = isStreamLive && m
    ? Number(m.lineCrossedTotal ?? 0)
    : Number(batchTotals?.total ?? histSummary?.totalVehicles ?? histSummary?.corridorVehicles ?? 0);
  const carsCount = countedCats
    ? Number(countedCats.cars ?? 0)
    : Number(batchTotals?.cars ?? histSummary?.vehicleCounts?.cars ?? histSummary?.corridorCounts?.cars ?? 0);
  const motorcyclesCount = countedCats
    ? Number(countedCats.motorcycles ?? 0)
    : Number(batchTotals?.motorcycles ?? histSummary?.vehicleCounts?.motorcycles ?? histSummary?.corridorCounts?.motorcycles ?? 0);
  const busesCount = countedCats
    ? Number(countedCats.buses ?? 0)
    : Number(batchTotals?.buses ?? histSummary?.vehicleCounts?.buses ?? histSummary?.corridorCounts?.buses ?? 0);
  const trucksCount = countedCats
    ? Number(countedCats.trucks ?? 0)
    : Number(batchTotals?.trucks ?? histSummary?.vehicleCounts?.trucks ?? histSummary?.corridorCounts?.trucks ?? 0);

  const incomingFps = Number(m?.incomingFps ?? h?.fps ?? activeStream?.fps ?? 0);
  const processingFps = Number(m?.processingFps ?? 0);
  const displayedFps = Number(m?.displayedFps ?? 0);
  const latencyMs = m?.pipelineLatencyMs ?? m?.streamLatencyMs ?? h?.latency_ms ?? null;
  const droppedFrames = Number(m?.droppedFrames ?? h?.dropped_frames ?? 0);
  const lastFrameAt = m?.lastFrameAt ?? h?.last_frame_at ?? null;

  // Real-Time Traffic Graph Data (minute-by-minute from live AI detections, or fallback readings)
  const graphData = useMemo(() => {
    const liveHist = Array.isArray(m?.trafficHistory) ? m.trafficHistory : [];
    if (liveHist.length > 0) {
      const nowSec = Math.floor(Date.now() / 1000);
      const filtered = graphWindowMin > 0
        ? liveHist.filter((pt) => !pt.timestamp || (nowSec - pt.timestamp) <= graphWindowMin * 60)
        : liveHist;
      return filtered.map((pt) => ({
        time: pt.timeLabel,
        total: Number(pt.total || 0),
        cars: Number(pt.cars || 0),
        motorcycles: Number(pt.motorcycles || 0),
        buses: Number(pt.buses || 0),
        trucks: Number(pt.trucks || 0)
      }));
    }
    if (histReadings.length > 0) {
      return histReadings.map((r, idx) => ({
        time: r.timestamp
          ? new Date(r.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          : `T${idx + 1}`,
        total: Number(r.vehicleCounts?.total || 0),
        cars: Number(r.vehicleCounts?.cars || 0),
        motorcycles: Number(r.vehicleCounts?.motorcycles || 0),
        buses: Number(r.vehicleCounts?.buses || 0),
        trucks: Number(r.vehicleCounts?.trucks || 0)
      }));
    }
    return [];
  }, [m?.trafficHistory, histReadings, graphWindowMin]);

  const periodTotal = useMemo(
    () => graphData.reduce((acc, row) => acc + (row.total || 0), 0),
    [graphData]
  );

  const effectiveClipDuration = clipDurationMode === 'custom'
    ? Math.max(1, Math.min(300, Number(clipCustomSec) || 10))
    : Number(clipDurationMode);
  const isClipBusy = clipJob && ['RECORDING', 'PROCESSING_YOLO', 'SYNCING_SUMO'].includes(clipJob.status);

  const handleCaptureLiveWindow = async () => {
    if (!activeStream) {
      setClipError('No live stream available to capture.');
      return;
    }
    setClipError('');
    setClipStarting(true);
    if (clipPollRef.current) clearInterval(clipPollRef.current);

    try {
      const res = await startLiveClipToSumo({
        stream_id: activeStream.streamId,
        duration_seconds: effectiveClipDuration,
        approach: activeStream.approach || 'NORTH',
        controller_type: 'adaptive',
        use_gui: false
      });
      const created = res?.data;
      setClipJob(created);
      if (created?.job_id) {
        clipPollRef.current = setInterval(async () => {
          try {
            const st = await getLiveClipToSumoStatus(created.job_id);
            if (isMountedRef.current && st?.data) {
              setClipJob(st.data);
              if (st.data.status === 'COMPLETED' || st.data.status === 'FAILED') {
                clearInterval(clipPollRef.current);
                clipPollRef.current = null;
              }
            }
          } catch (e) {}
        }, 1000);
      }
    } catch (err) {
      setClipError(err.response?.data?.error || err.response?.data?.message || err.message || 'Failed to capture live stream window.');
    } finally {
      setClipStarting(false);
    }
  };

  if (liveLoading && !overview && !histSummary) {
    return (
      <div className="loading-box" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Connecting to Live Traffic Stream &amp; AI Analytics...</p>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* Header Bar */}
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="page-title">Live Traffic Monitoring &amp; Analytics</h2>
          <p className="page-subtitle">
            Low-latency mobile camera feed, YOLOv8 + ByteTrack detection, and real-time vehicle counting.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
          {streams.length > 1 && (
            <select
              value={activeStream?.streamId || ''}
              onChange={(e) => setSelectedStreamId(e.target.value)}
              className="btn-secondary"
              aria-label="Select live camera stream"
              style={{ padding: '0.42rem 0.65rem' }}
            >
              {streams.map((s) => (
                <option key={s.streamId} value={s.streamId}>
                  {s.name || s.streamId} ({s.status})
                </option>
              ))}
            </select>
          )}
          <span
            style={{
              fontSize: '0.74rem',
              fontWeight: 700,
              fontFamily: 'var(--font-mono)',
              padding: '0.35rem 0.65rem',
              borderRadius: '999px',
              background: realtimeConnected ? 'var(--status-low-bg)' : 'var(--status-severe-bg)',
              color: realtimeConnected ? 'var(--status-low-text)' : 'var(--status-severe-text)',
              border: `1px solid ${realtimeConnected ? 'var(--status-low-border)' : 'var(--status-severe-border)'}`
            }}
          >
            {realtimeConnected ? transport : 'DISCONNECTED'}
          </span>
          <button
            onClick={() => fetchFallbackData(true)}
            disabled={refreshing}
            className="btn-secondary"
          >
            <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />
            <span>{refreshing ? 'Syncing...' : 'Refresh'}</span>
          </button>
        </div>
      </div>

      {liveError && (
        <div
          style={{
            padding: '0.75rem 1rem',
            background: 'var(--status-severe-bg)',
            border: '1px solid var(--status-severe-border)',
            borderRadius: 'var(--radius-md)',
            color: 'var(--status-severe-text)',
            fontSize: '0.84rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.55rem'
          }}
        >
          <AlertTriangle size={16} />
          <span>{liveError}</span>
        </div>
      )}

      {/* Main Split: Left (Live Video) + Right (Live Analytics Panel) */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))',
          gap: '1rem',
          alignItems: 'stretch'
        }}
      >
        {/* LEFT SECTION: LIVE VIDEO */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Play size={16} color="var(--brand-primary)" />
              <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {activeStream ? `${activeStream.name || activeStream.streamId}` : 'Live Camera Feed'}
              </h3>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <span
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                  padding: '0.2rem 0.55rem',
                  borderRadius: '999px',
                  fontSize: '0.72rem',
                  fontWeight: 800,
                  letterSpacing: '0.04em',
                  background: isStreamLive ? '#DC2626' : 'var(--bg-surface-elevated)',
                  color: isStreamLive ? '#FFFFFF' : 'var(--text-secondary)',
                  border: isStreamLive ? 'none' : '1px solid var(--border-subtle)'
                }}
              >
                <span
                  style={{
                    width: '7px',
                    height: '7px',
                    borderRadius: '50%',
                    background: isStreamLive ? '#FFFFFF' : 'var(--text-subtle)'
                  }}
                />
                {isStreamLive ? 'LIVE' : (activeStream?.status || 'NO STREAM')}
              </span>
              <span
                style={{
                  fontSize: '0.72rem',
                  fontFamily: 'var(--font-mono)',
                  color: cameraConnected ? 'var(--status-low-text)' : 'var(--status-severe-text)',
                  fontWeight: 700
                }}
              >
                {cameraConnected ? 'Connected' : 'Disconnected'}
              </span>
            </div>
          </div>

          <div
            className="video-box"
            style={{
              flex: 1,
              minHeight: '360px',
              background: '#0b1514',
              borderRadius: 'var(--radius-md)',
              overflow: 'hidden',
              position: 'relative'
            }}
          >
            {isStreamLive ? (
              <MjpegStreamPlayer
                src={activeStream.annotatedStreamUrl}
                ticket={streamTicket}
                status={activeStream.status}
                lastError={activeStream.lastError}
                lastFrameAt={lastFrameAt}
                frameAgeMs={m?.frameAgeMs}
                alt={`Live AI annotated feed for ${activeStream.name || activeStream.streamId}`}
              />
            ) : multiBatch?.directions?.length > 0 ? (
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns:
                    multiBatch.directions.length === 1
                      ? '1fr'
                      : multiBatch.directions.length === 3
                        ? 'repeat(3, minmax(0, 1fr))'
                        : 'repeat(2, minmax(0, 1fr))',
                  gap: '0.5rem',
                  padding: '0.5rem',
                  width: '100%',
                  height: '100%',
                  minHeight: '360px'
                }}
              >
                {multiBatch.directions.map((d, idx) => {
                  const itemUrl =
                    d.annotatedVideoUrl ||
                    (d.processedVideoFilename
                      ? `/outputs/${encodeURIComponent(d.processedVideoFilename)}`
                      : d.filename
                        ? `/videos/${encodeURIComponent(d.filename)}`
                        : '');
                  const dens = d.densityLevel || d.traffic?.densityLevel || 'LOW';
                  return (
                    <div
                      key={`${d.direction}_${idx}`}
                      style={{
                        display: 'flex',
                        flexDirection: 'column',
                        background: '#0F1E28',
                        borderRadius: '8px',
                        border: '1px solid #1E3A4C',
                        overflow: 'hidden'
                      }}
                    >
                      <div
                        onClick={() => setInspectedDirection(d)}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          padding: '0.35rem 0.55rem',
                          background: '#132735',
                          color: '#F8FAFC',
                          fontSize: '0.72rem',
                          cursor: 'pointer'
                        }}
                      >
                        <span style={{ fontWeight: 800, color: '#5EEAD4' }}>{d.direction} ROAD</span>
                        <span style={{ color: '#CBD5E1' }}>
                          {d.counts?.total ?? 0} veh • {dens} • {d.videoDurationSec ? `${d.videoDurationSec}s` : d.status}
                        </span>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setInspectedDirection(d);
                          }}
                          title="Inspect Fullscreen / Zoom"
                          style={{
                            background: 'transparent',
                            border: 'none',
                            color: '#5EEAD4',
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            padding: 0
                          }}
                        >
                          <Maximize2 size={13} />
                        </button>
                      </div>
                      <div style={{ flex: 1, minHeight: '150px', background: '#000', position: 'relative' }}>
                        {itemUrl ? (
                          <video
                            key={itemUrl}
                            controls
                            autoPlay
                            muted
                            loop
                            playsInline
                            src={itemUrl}
                            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                          />
                        ) : (
                          <div style={{ color: '#94A3B8', fontSize: '0.75rem', padding: '1rem', textAlign: 'center' }}>
                            {d.status === 'processing' ? `Processing (${d.progress}%)...` : 'Video unavailable'}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : videoSrc ? (
              <video
                key={videoSrc}
                className="video-element"
                controls
                autoPlay
                muted
                loop
                playsInline
                src={videoSrc}
                style={{ width: '100%', height: '100%', objectFit: 'contain' }}
              />
            ) : (
              <div
                className="empty-box"
                style={{
                  height: '100%',
                  minHeight: '360px',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '0.75rem',
                  color: '#cbd5e1'
                }}
              >
                <p style={{ margin: 0 }}>No active live camera stream.</p>
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <Link to="/phone-streams" className="btn-primary" style={{ textDecoration: 'none', fontSize: '0.78rem' }}>
                    <Video size={14} /> Connect Mobile IP Webcam
                  </Link>
                  <Link to="/analysis" className="btn-secondary" style={{ textDecoration: 'none', fontSize: '0.78rem' }}>
                    <Upload size={14} /> Analyze Video File
                  </Link>
                </div>
              </div>
            )}
          </div>

          {/* Video FPS & Connection Strip */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(4, minmax(0, 1fr))',
              gap: '0.5rem',
              paddingTop: '0.25rem'
            }}
          >
            <div style={{ padding: '0.45rem 0.6rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', fontWeight: 600 }}>INCOMING FPS</div>
              <div style={{ fontSize: '0.95rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
                {incomingFps.toFixed(1)}
              </div>
            </div>
            <div style={{ padding: '0.45rem 0.6rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', fontWeight: 600 }}>PROCESSED FPS</div>
              <div style={{ fontSize: '0.95rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--brand-primary)' }}>
                {processingFps.toFixed(1)}
              </div>
            </div>
            <div style={{ padding: '0.45rem 0.6rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', fontWeight: 600 }}>STREAM FPS</div>
              <div style={{ fontSize: '0.95rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
                {displayedFps.toFixed(1)}
              </div>
            </div>
            <div style={{ padding: '0.45rem 0.6rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', fontWeight: 600 }}>ACTIVE IN ROI</div>
              <div style={{ fontSize: '0.95rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
                {m?.activeVehicles ?? 0}
              </div>
            </div>
          </div>

          {/* Timed Live Video Capture Processing (5s / 10s / 20s / Custom) */}
          <div style={{ padding: '0.65rem 0.75rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.4rem' }}>
              <span style={{ fontSize: '0.76rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.35rem', color: 'var(--text-primary)' }}>
                <Scissors size={13} color="var(--brand-primary)" />
                Process Selected Live Footage Window
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.3rem', flexWrap: 'wrap' }}>
                {[5, 10, 20].map((sec) => (
                  <button
                    key={sec}
                    type="button"
                    disabled={clipStarting || isClipBusy}
                    onClick={() => setClipDurationMode(sec)}
                    className={clipDurationMode === sec ? 'btn-primary' : 'btn-secondary'}
                    style={{ padding: '0.2rem 0.48rem', fontSize: '0.72rem' }}
                  >
                    {sec}s
                  </button>
                ))}
                <button
                  type="button"
                  disabled={clipStarting || isClipBusy}
                  onClick={() => setClipDurationMode('custom')}
                  className={clipDurationMode === 'custom' ? 'btn-primary' : 'btn-secondary'}
                  style={{ padding: '0.2rem 0.48rem', fontSize: '0.72rem' }}
                >
                  Custom
                </button>
                {clipDurationMode === 'custom' && (
                  <input
                    type="number"
                    min={1}
                    max={300}
                    value={clipCustomSec}
                    onChange={(e) => setClipCustomSec(e.target.value)}
                    aria-label="Custom duration in seconds"
                    style={{ width: '58px', padding: '0.2rem 0.35rem', fontSize: '0.74rem', borderRadius: '4px', border: '1px solid var(--border-medium)', background: 'var(--bg-surface)', color: 'var(--text-primary)' }}
                  />
                )}
                <button
                  type="button"
                  disabled={clipStarting || isClipBusy || !activeStream}
                  onClick={handleCaptureLiveWindow}
                  className="btn-primary"
                  style={{ padding: '0.22rem 0.6rem', fontSize: '0.74rem' }}
                >
                  {isClipBusy ? `${clipJob.status} (${clipJob.progress || 0}%)` : `Process ${effectiveClipDuration}s`}
                </button>
              </div>
            </div>
            {clipError && (
              <div style={{ fontSize: '0.74rem', color: 'var(--status-severe-text)' }}>{clipError}</div>
            )}
            {clipJob && (
              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                {clipJob.message}
                {clipJob.status === 'COMPLETED' && clipJob.counts && (
                  <span>
                    {' '}| Total: <strong>{clipJob.counts.total}</strong> (Cars: {clipJob.counts.cars}, Moto: {clipJob.counts.motorcycles}, Bus: {clipJob.counts.buses}, Truck: {clipJob.counts.trucks})
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT SECTION: LIVE ANALYTICS PANEL */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
          {/* Prominent Live Digital Clock */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              padding: '0.85rem 1rem',
              borderRadius: 'var(--radius-md)',
              background: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-subtle)'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <Clock size={22} color="var(--brand-primary)" />
              <div>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-subtle)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  Live System Time
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                  {activeStream ? `Stream: ${activeStream.streamId}` : 'Awaiting active stream'}
                </div>
              </div>
            </div>
            <div
              style={{
                fontSize: '2rem',
                fontWeight: 800,
                fontFamily: 'var(--font-mono)',
                letterSpacing: '0.06em',
                color: 'var(--text-primary)'
              }}
            >
              {clockText}
            </div>
          </div>

          {/* Total Vehicles Detected Hero Card */}
          <div
            style={{
              padding: '0.9rem 1rem',
              borderRadius: 'var(--radius-md)',
              background: 'var(--bg-surface-mint, var(--bg-surface-elevated))',
              border: '1px solid var(--border-medium)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}
          >
            <div>
              <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                Total Vehicles Detected (Line Crossed)
              </div>
              <div style={{ fontSize: '0.76rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>
                Unique ByteTrack IDs counted once across counting line
              </div>
            </div>
            <div style={{ fontSize: '2.25rem', fontWeight: 900, fontFamily: 'var(--font-mono)', color: 'var(--brand-primary)' }}>
              {totalDetected}
            </div>
          </div>

          {/* Vehicle Category Counts Grid */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
              gap: '0.75rem',
              flex: 1
            }}
          >
            {/* Cars */}
            <div style={{ padding: '0.75rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
                  <Car size={15} color={vehicleColors.cars} /> Cars
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>COCO class: car</div>
              </div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: vehicleColors.cars }}>
                {carsCount}
              </div>
            </div>

            {/* Motorcycles */}
            <div style={{ padding: '0.75rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
                  <Bike size={15} color={vehicleColors.motorcycles} /> Motorcycles
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>COCO class: motorcycle</div>
              </div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: vehicleColors.motorcycles }}>
                {motorcyclesCount}
              </div>
            </div>

            {/* Buses */}
            <div style={{ padding: '0.75rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
                  <Bus size={15} color={vehicleColors.buses} /> Buses
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>COCO class: bus</div>
              </div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: vehicleColors.buses }}>
                {busesCount}
              </div>
            </div>

            {/* Trucks */}
            <div style={{ padding: '0.75rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
                  <Truck size={15} color={vehicleColors.trucks} /> Trucks
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>COCO class: truck</div>
              </div>
              <div style={{ fontSize: '1.6rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: vehicleColors.trucks }}>
                {trucksCount}
              </div>
            </div>

            {/* Scooters (Honest model capability note) */}
            <div style={{ padding: '0.65rem 0.9rem', borderRadius: 'var(--radius-md)', background: 'var(--bg-surface-elevated)', border: '1px dashed var(--border-subtle)', gridColumn: 'span 2', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-secondary)' }}>
                  Scooters / Other 2-Wheelers
                </div>
                <div style={{ fontSize: '0.69rem', color: 'var(--text-subtle)' }}>
                  Standard YOLOv8n (COCO) groups scooters under Motorcycles (class 3)
                </div>
              </div>
              <span style={{ fontSize: '0.72rem', fontWeight: 700, fontFamily: 'var(--font-mono)', color: 'var(--text-subtle)' }}>
                N/A (Merged)
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* REAL-TIME TRAFFIC GRAPH */}
      <div className="glass-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem', flexWrap: 'wrap', gap: '0.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <TrendingUp size={16} color="var(--brand-primary)" />
            <h3 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Real-Time Traffic Activity (Minute-by-Minute)
            </h3>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-subtle)', fontFamily: 'var(--font-mono)' }}>
              • Period Total: {periodTotal} vehicles
            </span>
          </div>
          <div style={{ display: 'flex', gap: '0.35rem' }}>
            {[
              { label: '10m', val: 10 },
              { label: '30m', val: 30 },
              { label: 'All', val: 0 }
            ].map((opt) => (
              <button
                key={opt.label}
                onClick={() => setGraphWindowMin(opt.val)}
                className={graphWindowMin === opt.val ? 'btn-primary' : 'btn-secondary'}
                style={{ padding: '0.28rem 0.65rem', fontSize: '0.74rem' }}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {graphData.length === 0 ? (
          <div className="empty-box" style={{ minHeight: '220px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <p style={{ margin: 0 }}>
              No vehicle crossings recorded yet. Start a live camera stream to plot real minute-by-minute detections.
            </p>
          </div>
        ) : (
          <div style={{ height: '260px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={graphData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                <YAxis stroke="var(--text-subtle)" fontSize={11} tickLine={false} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--bg-surface)',
                    borderColor: 'var(--border-subtle)',
                    borderRadius: '8px',
                    color: 'var(--text-primary)',
                    fontSize: '12px'
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Line type="monotone" dataKey="total" name="Total Vehicles" stroke={vehicleColors.total} strokeWidth={2.5} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="cars" name="Cars" stroke={vehicleColors.cars} strokeWidth={2} dot={{ r: 2 }} />
                <Line type="monotone" dataKey="motorcycles" name="Motorcycles" stroke={vehicleColors.motorcycles} strokeWidth={2} dot={{ r: 2 }} />
                <Line type="monotone" dataKey="buses" name="Buses" stroke={vehicleColors.buses} strokeWidth={2} dot={{ r: 2 }} />
                <Line type="monotone" dataKey="trucks" name="Trucks" stroke={vehicleColors.trucks} strokeWidth={2} dot={{ r: 2 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* COMPACT LIVE SYSTEM STATUS */}
      <div className="glass-panel" style={{ padding: '0.85rem 1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.65rem' }}>
          <Cpu size={15} color="var(--brand-primary)" />
          <h3 style={{ margin: 0, fontSize: '0.88rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            Live System Status
          </h3>
        </div>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
            gap: '0.6rem',
            fontSize: '0.78rem'
          }}
        >
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>CAMERA</div>
            <div style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.3rem', color: cameraConnected ? 'var(--status-low-text)' : 'var(--status-severe-text)' }}>
              {cameraConnected ? <Wifi size={13} /> : <WifiOff size={13} />}
              {cameraConnected ? 'Connected' : 'Disconnected'}
            </div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>VIDEO STREAMING</div>
            <div style={{ fontWeight: 700, color: isStreamLive ? 'var(--status-low-text)' : 'var(--text-secondary)' }}>
              {isStreamLive ? 'Running' : 'Stopped'}
            </div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>AI DETECTION</div>
            <div style={{ fontWeight: 700, color: aiRunning ? 'var(--status-low-text)' : 'var(--text-secondary)' }}>
              {aiRunning ? 'Running' : 'Stopped'}
            </div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>INCOMING / PROC FPS</div>
            <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
              {incomingFps.toFixed(1)} / {processingFps.toFixed(1)}
            </div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>STREAM LATENCY</div>
            <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
              {latencyMs !== null && latencyMs !== undefined ? `${Number(latencyMs).toFixed(1)} ms` : '—'}
            </div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>DROPPED FRAMES</div>
            <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{droppedFrames}</div>
          </div>
          <div style={{ padding: '0.45rem 0.65rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)' }}>
            <div style={{ color: 'var(--text-subtle)', fontSize: '0.68rem' }}>LAST FRAME TIME</div>
            <div style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{formatIsoTime(lastFrameAt)}</div>
          </div>
        </div>
      </div>

      {/* MULTI-DIRECTION VIDEO ANALYSIS & SUMO SIMULATION STATUS */}
      {(multiBatch || (sumoStatus && sumoStatus.status && sumoStatus.status !== 'idle')) && (
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
            <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Multi-Direction Video Analysis &amp; SUMO Simulation Results
            </h3>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <Link to="/analysis" className="btn-secondary" style={{ textDecoration: 'none', padding: '0.28rem 0.6rem', fontSize: '0.75rem' }}>
                Upload Videos <ArrowRight size={13} />
              </Link>
              <Link to="/sumo-simulation" className="btn-secondary" style={{ textDecoration: 'none', padding: '0.28rem 0.6rem', fontSize: '0.75rem' }}>
                SUMO Twin <ArrowRight size={13} />
              </Link>
            </div>
          </div>

          {multiBatch && (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                <span>
                  Status: <strong style={{ color: 'var(--brand-primary)' }}>{multiBatch.status?.toUpperCase()}</strong> ({multiBatch.stageMessage})
                </span>
                <span style={{ fontFamily: 'var(--font-mono)' }}>
                  Total: {multiBatch.totals?.total ?? 0} | Cars: {multiBatch.totals?.cars ?? 0} | Moto: {multiBatch.totals?.motorcycles ?? 0} | Bus: {multiBatch.totals?.buses ?? 0} | Truck: {multiBatch.totals?.trucks ?? 0}
                  {multiBatch.processingDurationSec !== null && ` | Duration: ${multiBatch.processingDurationSec}s`}
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '0.6rem' }}>
                {(multiBatch.directions || []).map((d, idx) => (
                  <div key={idx} style={{ padding: '0.55rem 0.7rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', fontSize: '0.76rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                      <span>{d.direction}</span>
                      <span style={{ color: d.status === 'completed' ? 'var(--status-low-text)' : 'var(--text-subtle)' }}>{d.status}</span>
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-subtle)', fontFamily: 'var(--font-mono)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{d.filename}</div>
                    <div style={{ marginTop: '0.3rem', fontFamily: 'var(--font-mono)' }}>
                      Total: <strong>{d.counts?.total ?? 0}</strong> (C:{d.counts?.cars ?? 0} M:{d.counts?.motorcycles ?? 0} B:{d.counts?.buses ?? 0} T:{d.counts?.trucks ?? 0})
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {sumoStatus && (
            <div style={{ padding: '0.55rem 0.75rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', fontSize: '0.78rem', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
              <span>
                SUMO Status: <strong style={{ color: sumoStatus.status === 'running' ? 'var(--status-low-text)' : 'var(--text-secondary)' }}>{String(sumoStatus.status || 'idle').toUpperCase()}</strong>
                {sumoStatus.controller_type && ` (${sumoStatus.controller_type})`}
              </span>
              <span style={{ fontFamily: 'var(--font-mono)' }}>
                Sim Time: {Number(sumoStatus.sim_time || 0).toFixed(1)}s | Active Vehicles: {sumoStatus.vehicles?.length ?? sumoStatus.metrics?.active_vehicles ?? 0} | Throughput: {sumoStatus.metrics?.total_throughput ?? 0}
              </span>
            </div>
          )}
        </div>
      )}

      {inspectedDirection && (
        <VideoZoomModal
          directionItem={inspectedDirection}
          onClose={() => setInspectedDirection(null)}
        />
      )}
    </div>
  );
};

export default Dashboard;
