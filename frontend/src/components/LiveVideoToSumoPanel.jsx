import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import {
  Video,
  Scissors,
  Play,
  Cpu,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Activity
} from 'lucide-react';
import {
  API_BASE,
  getStreams,
  fetchStreamTicket,
  startLiveClipToSumo,
  getLiveClipToSumoStatus
} from '../services/api';
import MjpegStreamPlayer from './MjpegStreamPlayer';

const PRESET_DURATIONS = [5, 10, 20];

const LiveVideoToSumoPanel = ({
  simState,
  controllerType = 'adaptive',
  useGui = false,
  renderSumoTwin
}) => {
  const [streams, setStreams] = useState([]);
  const [selectedStreamId, setSelectedStreamId] = useState('');
  const [streamTicket, setStreamTicket] = useState(null);
  const [loadingStreams, setLoadingStreams] = useState(true);

  const [durationMode, setDurationMode] = useState(10); // 5 | 10 | 20 | 'custom'
  const [customSeconds, setCustomSeconds] = useState(15);
  const [approach, setApproach] = useState('NORTH');

  const [job, setJob] = useState(null);
  const [starting, setStarting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [videoViewMode, setVideoViewMode] = useState('live'); // 'live' | 'clip' | 'yolo'
  const pollRef = useRef(null);

  const loadStreams = async () => {
    try {
      setLoadingStreams(true);
      const tk = await fetchStreamTicket().catch(() => null);
      setStreamTicket(tk);
      const res = await getStreams().catch(() => ({ success: false, data: [] }));
      const list = res?.data || [];
      setStreams(list);
      if (list.length > 0 && !selectedStreamId) {
        const live = list.find((s) => s.status === 'LIVE') || list[0];
        setSelectedStreamId(live.streamId);
        if (['NORTH', 'SOUTH', 'EAST', 'WEST'].includes((live.approach || '').toUpperCase())) {
          setApproach(live.approach.toUpperCase());
        }
      }
    } finally {
      setLoadingStreams(false);
    }
  };

  useEffect(() => {
    loadStreams();
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const selectedStream = streams.find((s) => s.streamId === selectedStreamId) || streams[0] || null;
  const effectiveDuration = durationMode === 'custom'
    ? Math.max(1, Math.min(300, Number(customSeconds) || 10))
    : Number(durationMode);

  const isJobBusy = job && ['RECORDING', 'PROCESSING_YOLO', 'SYNCING_SUMO'].includes(job.status);

  const handleStartClipping = async () => {
    if (!selectedStream) {
      setErrorMsg('No IP Webcam stream registered. Please register a stream in Live Streams first.');
      return;
    }
    setErrorMsg('');
    setStarting(true);
    setVideoViewMode('live');
    if (pollRef.current) clearInterval(pollRef.current);

    try {
      const res = await startLiveClipToSumo({
        stream_id: selectedStream.streamId,
        duration_seconds: effectiveDuration,
        approach,
        controller_type: controllerType,
        use_gui: useGui
      });
      const created = res?.data;
      setJob(created);

      if (created?.job_id) {
        pollRef.current = setInterval(async () => {
          try {
            const st = await getLiveClipToSumoStatus(created.job_id);
            const data = st?.data;
            if (data) {
              setJob(data);
              if (data.status === 'COMPLETED') {
                clearInterval(pollRef.current);
                pollRef.current = null;
                if (data.processed_video_filename) {
                  setVideoViewMode('yolo');
                }
              } else if (data.status === 'FAILED') {
                clearInterval(pollRef.current);
                pollRef.current = null;
                setErrorMsg(data.error || data.message || 'Live clip processing failed.');
              }
            }
          } catch (err) {
            clearInterval(pollRef.current);
            pollRef.current = null;
            setErrorMsg(err.response?.data?.message || err.message);
          }
        }, 500);
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.response?.data?.message || err.message);
    } finally {
      setStarting(false);
    }
  };

  const backendOrigin = API_BASE.replace(/\/api\/?$/, '');
  const rawClipUrl = job?.clip_filename ? `${backendOrigin}/outputs/${job.clip_filename}` : null;
  const yoloClipUrl = job?.processed_video_filename ? `${backendOrigin}/outputs/${job.processed_video_filename}` : null;

  const counts = job?.counts;
  const traffic = job?.traffic;
  const sumoSync = job?.sumo_sync;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* Controls Card */}
      <div className="glass-panel" style={{ padding: '1rem 1.25rem', borderRadius: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.85rem' }}>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.02rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Scissors size={18} color="#0F766E" />
              Live Video Clipping &amp; SUMO Simulation
            </h3>
            <p style={{ margin: '0.2rem 0 0', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              Record a clip from your connected IP Webcam, extract vehicle counts with YOLOv8, and feed real traffic demand into SUMO.
            </p>
          </div>
          <button type="button" className="btn btn-secondary" onClick={loadStreams} disabled={loadingStreams || isJobBusy}>
            <RefreshCw size={14} /> Refresh Streams
          </button>
        </div>

        {errorMsg && (
          <div style={{ padding: '0.65rem 0.85rem', borderRadius: '8px', marginBottom: '0.85rem', background: 'rgba(239,68,68,0.12)', border: '1px solid #EF4444', color: '#EF4444', fontSize: '0.82rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <AlertTriangle size={15} /> {errorMsg}
          </div>
        )}

        {streams.length === 0 && !loadingStreams ? (
          <div style={{ padding: '0.85rem', borderRadius: '8px', background: 'var(--bg-surface-elevated)', fontSize: '0.85rem' }}>
            No IP Webcam stream registered yet.{' '}
            <Link to="/phone-streams" style={{ color: 'var(--brand-primary)', fontWeight: 600 }}>
              Go to Live Streams
            </Link>{' '}
            to connect your camera first.
          </div>
        ) : (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.85rem', alignItems: 'flex-end' }}>
            {/* Camera Stream Selector */}
            <div style={{ minWidth: '210px', flex: '1 1 210px' }}>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.3rem', color: 'var(--text-muted)' }}>
                CONNECTED IP WEBCAM STREAM
              </label>
              <select
                value={selectedStreamId}
                onChange={(e) => setSelectedStreamId(e.target.value)}
                disabled={isJobBusy}
                style={{ width: '100%', padding: '0.45rem 0.6rem', borderRadius: '8px', border: '1px solid var(--border-subtle)', background: 'var(--bg-surface)', color: 'var(--text-primary)' }}
              >
                {streams.map((s) => (
                  <option key={s.streamId} value={s.streamId}>
                    {s.name || s.roadName} ({s.status || 'STOPPED'})
                  </option>
                ))}
              </select>
            </div>

            {/* SUMO Approach Mapping */}
            <div style={{ minWidth: '140px' }}>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.3rem', color: 'var(--text-muted)' }}>
                SUMO APPROACH
              </label>
              <select
                value={approach}
                onChange={(e) => setApproach(e.target.value)}
                disabled={isJobBusy}
                style={{ width: '100%', padding: '0.45rem 0.6rem', borderRadius: '8px', border: '1px solid var(--border-subtle)', background: 'var(--bg-surface)', color: 'var(--text-primary)' }}
              >
                <option value="NORTH">NORTH</option>
                <option value="SOUTH">SOUTH</option>
                <option value="EAST">EAST</option>
                <option value="WEST">WEST</option>
                <option value="ALL">ALL (Balanced)</option>
              </select>
            </div>

            {/* Clipping Duration Selector */}
            <div style={{ flex: '1 1 280px' }}>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.3rem', color: 'var(--text-muted)' }}>
                CLIPPING DURATION
              </label>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem', alignItems: 'center' }}>
                {PRESET_DURATIONS.map((sec) => (
                  <button
                    key={sec}
                    type="button"
                    disabled={isJobBusy}
                    className={`btn ${durationMode === sec ? 'btn-primary' : 'btn-secondary'}`}
                    style={{ fontSize: '0.78rem', padding: '0.4rem 0.7rem' }}
                    onClick={() => setDurationMode(sec)}
                  >
                    {sec} Seconds
                  </button>
                ))}
                <button
                  type="button"
                  disabled={isJobBusy}
                  className={`btn ${durationMode === 'custom' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ fontSize: '0.78rem', padding: '0.4rem 0.7rem' }}
                  onClick={() => setDurationMode('custom')}
                >
                  Custom Seconds
                </button>
                {durationMode === 'custom' && (
                  <input
                    type="number"
                    min={1}
                    max={300}
                    disabled={isJobBusy}
                    value={customSeconds}
                    onChange={(e) => setCustomSeconds(e.target.value)}
                    placeholder="Seconds"
                    style={{ width: '80px', padding: '0.4rem 0.5rem', borderRadius: '8px', border: '1px solid var(--border-subtle)', background: 'var(--bg-surface)', color: 'var(--text-primary)', fontFamily: 'monospace' }}
                  />
                )}
              </div>
            </div>

            {/* Start Clipping Button */}
            <div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={handleStartClipping}
                disabled={starting || isJobBusy || !selectedStream}
                style={{ padding: '0.52rem 1rem', fontWeight: 700, display: 'inline-flex', alignItems: 'center', gap: '0.4rem' }}
              >
                <Play size={15} />
                {isJobBusy ? 'Processing...' : 'Start Clipping'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Processing Status, Vehicle Counts & SUMO Sync Bar */}
      {job && (
        <div className="glass-panel" style={{ padding: '0.9rem 1.15rem', borderRadius: '12px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.88rem', fontWeight: 600 }}>
              <Activity size={16} color={job.status === 'FAILED' ? '#EF4444' : '#10B981'} />
              <span>Status: {job.status}</span>
              <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>— {job.message}</span>
            </div>
            <span style={{ fontFamily: 'monospace', fontSize: '0.82rem', fontWeight: 700 }}>{job.progress ?? 0}%</span>
          </div>
          <div style={{ width: '100%', height: '8px', borderRadius: '999px', background: 'var(--bg-surface-elevated)', overflow: 'hidden' }}>
            <div
              style={{
                width: `${job.progress ?? 0}%`,
                height: '100%',
                background: job.status === 'FAILED' ? '#EF4444' : '#10B981',
                transition: 'width 0.3s ease'
              }}
            />
          </div>

          {(counts || sumoSync) && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.6rem', marginTop: '0.85rem', fontSize: '0.8rem' }}>
              <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.55rem 0.7rem', borderRadius: '8px' }}>
                <div style={{ color: 'var(--text-muted)' }}>Total Detected</div>
                <div style={{ fontSize: '1.1rem', fontWeight: 700 }}>{counts?.total ?? 0}</div>
              </div>
              <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.55rem 0.7rem', borderRadius: '8px' }}>
                <div style={{ color: 'var(--text-muted)' }}>Cars / Bikes</div>
                <div style={{ fontWeight: 700 }}>{counts?.cars ?? 0} Cars &bull; {counts?.motorcycles ?? 0} Bikes</div>
              </div>
              <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.55rem 0.7rem', borderRadius: '8px' }}>
                <div style={{ color: 'var(--text-muted)' }}>Buses / Trucks</div>
                <div style={{ fontWeight: 700 }}>{counts?.buses ?? 0} Buses &bull; {counts?.trucks ?? 0} Trucks</div>
              </div>
              <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.55rem 0.7rem', borderRadius: '8px' }}>
                <div style={{ color: 'var(--text-muted)' }}>Density / Speed</div>
                <div style={{ fontWeight: 700 }}>{traffic?.densityLevel || 'LOW'} &bull; {traffic?.averageSpeedKmh ?? 0} km/h</div>
              </div>
              <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.55rem 0.7rem', borderRadius: '8px' }}>
                <div style={{ color: 'var(--text-muted)' }}>SUMO Sync</div>
                <div style={{ fontWeight: 700, color: sumoSync?.synced ? '#10B981' : 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                  {sumoSync?.synced ? <><CheckCircle2 size={14} /> {sumoSync.arrival_rate_vph} vph ({sumoSync.approach})</> : 'Pending'}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Side-by-Side Comparison: Camera Footage vs SUMO Simulation */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1rem' }}>
        {/* Left: Original Camera / Recorded Clip / YOLOv8 Processed Footage */}
        <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
            <h3 style={{ margin: 0, fontSize: '0.98rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <Video size={17} /> Camera Footage ({selectedStream?.name || 'IP Webcam'})
            </h3>
            <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
              <button
                type="button"
                className={`btn ${videoViewMode === 'live' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ fontSize: '0.72rem', padding: '0.28rem 0.55rem' }}
                onClick={() => setVideoViewMode('live')}
              >
                Live Stream
              </button>
              {rawClipUrl && (
                <button
                  type="button"
                  className={`btn ${videoViewMode === 'clip' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ fontSize: '0.72rem', padding: '0.28rem 0.55rem' }}
                  onClick={() => setVideoViewMode('clip')}
                >
                  Original Clip
                </button>
              )}
              {yoloClipUrl && (
                <button
                  type="button"
                  className={`btn ${videoViewMode === 'yolo' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ fontSize: '0.72rem', padding: '0.28rem 0.55rem' }}
                  onClick={() => setVideoViewMode('yolo')}
                >
                  YOLOv8 Processed
                </button>
              )}
            </div>
          </div>

          <div className="stream-preview-box" style={{ borderRadius: '10px', overflow: 'hidden', minHeight: '320px', background: '#0F172A', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            {videoViewMode === 'yolo' && yoloClipUrl ? (
              <video key={yoloClipUrl} src={yoloClipUrl} controls autoPlay loop muted style={{ width: '100%', maxHeight: '460px', objectFit: 'contain' }} />
            ) : videoViewMode === 'clip' && rawClipUrl ? (
              <video key={rawClipUrl} src={rawClipUrl} controls autoPlay loop muted style={{ width: '100%', maxHeight: '460px', objectFit: 'contain' }} />
            ) : selectedStream ? (
              <MjpegStreamPlayer
                key={selectedStream.streamId}
                src={selectedStream.annotatedStreamUrl}
                ticket={streamTicket}
                status={selectedStream.status}
                lastError={selectedStream.lastError}
                lastFrameAt={selectedStream.lastFrameAt}
                frameAgeMs={selectedStream.frameAgeMs}
                alt={`Live camera feed for ${selectedStream.name}`}
              />
            ) : (
              <span style={{ color: '#94A3B8', fontSize: '0.85rem' }}>No connected IP Webcam stream selected.</span>
            )}
          </div>
        </div>

        {/* Right: Existing SUMO Digital Twin Visualization */}
        {renderSumoTwin ? renderSumoTwin() : (
          <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
            <h3 style={{ margin: 0, fontSize: '0.98rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <Cpu size={17} /> SUMO Simulation
            </h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
              Active Vehicles: {simState?.metrics?.total_vehicles_active || 0}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default LiveVideoToSumoPanel;
