import React from 'react';
import { Link } from 'react-router-dom';
import {
  Video,
  Upload,
  Play,
  CheckCircle2,
  AlertCircle,
  Cpu,
  RotateCcw,
  FileVideo,
  Compass,
  ArrowRight
} from 'lucide-react';
import JobProgressBar from '../components/JobProgressBar';
import StatusBadge from '../components/StatusBadge';
import { useVideoAnalysis } from '../context/VideoAnalysisContext';

const PRELOADED_VIDEOS = [
  { value: '', label: '-- Upload a video file below (or select sample) --' },
  { value: 'traffic_road_01.mp4', label: 'traffic_road_01.mp4 (Corridor Sample)' },
  { value: 'v3.mp4', label: 'v3.mp4 (Heavy Congestion Queue)' },
  { value: 'v1.mp4', label: 'v1.mp4 (Urban Arterial Flow)' },
  { value: 'v2.mp4', label: 'v2.mp4 (Multi-Lane Transit)' },
  { value: 'v4.mp4', label: 'v4.mp4 (Junction Stream)' }
];

const VideoAnalysis = () => {
  const {
    videoCount,
    setVideoCount,
    slots,
    updateSlot,
    controllerType,
    setControllerType,
    useGui,
    setUseGui,
    activeBatch,
    loading,
    error,
    submitBatch,
    resetBatch
  } = useVideoAnalysis();

  const activeSlots = slots.slice(0, videoCount);
  const handleSubmit = (actionType) => submitBatch(actionType);
  const handleReset = () => resetBatch();

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div className="page-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="page-title">Multi-Direction Video Analysis &amp; SUMO Integration</h2>
          <p className="page-subtitle">
            Upload 1 to 4 directional traffic videos (North, South, East, West), run YOLOv8 + ByteTrack vehicle detection, and send extracted real traffic demand directly into the existing SUMO intersection simulation.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <Link to="/" className="btn-secondary" style={{ textDecoration: 'none' }}>
            Main Dashboard <ArrowRight size={14} />
          </Link>
          <Link to="/sumo-simulation" className="btn-secondary" style={{ textDecoration: 'none' }}>
            SUMO Simulation <ArrowRight size={14} />
          </Link>
        </div>
      </div>

      <div className="split-sidebar-grid">
        {/* LEFT PANEL: MULTI-VIDEO UPLOADER */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Cpu size={16} color="var(--brand-primary)" />
              <span>1. Select Number of Traffic Videos</span>
            </h3>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: '0.5rem' }}>
            {[1, 2, 3, 4].map((cnt) => (
              <button
                key={cnt}
                type="button"
                disabled={loading}
                onClick={() => setVideoCount(cnt)}
                className={videoCount === cnt ? 'btn-primary' : 'btn-secondary'}
                style={{ justifyContent: 'center', padding: '0.5rem 0.4rem', fontSize: '0.8rem' }}
              >
                {cnt} {cnt === 1 ? 'Video' : 'Videos'}
              </button>
            ))}
          </div>

          {/* Dynamic Upload Fields */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {activeSlots.map((slot, idx) => (
              <div
                key={idx}
                style={{
                  padding: '0.75rem',
                  borderRadius: 'var(--radius-md)',
                  background: 'var(--bg-surface-elevated)',
                  border: '1px solid var(--border-subtle)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.5rem'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                  <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                    <FileVideo size={14} color="var(--brand-primary)" />
                    Video {idx + 1}
                  </span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                    <Compass size={13} color="var(--text-subtle)" />
                    <select
                      value={slot.direction}
                      disabled={loading}
                      onChange={(e) => updateSlot(idx, { direction: e.target.value })}
                      className="btn-secondary"
                      style={{ padding: '0.25rem 0.5rem', fontSize: '0.76rem' }}
                      aria-label={`Direction for Video ${idx + 1}`}
                    >
                      <option value="NORTH">North</option>
                      <option value="SOUTH">South</option>
                      <option value="EAST">East</option>
                      <option value="WEST">West</option>
                    </select>
                  </div>
                </div>

                <label
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    padding: '0.5rem 0.65rem',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px dashed var(--border-medium)',
                    cursor: loading ? 'not-allowed' : 'pointer',
                    fontSize: '0.78rem',
                    color: slot.file ? 'var(--brand-primary)' : 'var(--text-secondary)'
                  }}
                >
                  <Upload size={14} />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {slot.file ? `Uploaded: ${slot.file.name}` : `Choose .mp4 / .avi / .mov for ${slot.direction}`}
                  </span>
                  <input
                    type="file"
                    accept=".mp4,.avi,.mov,.mkv"
                    disabled={loading}
                    style={{ display: 'none' }}
                    onChange={(e) => {
                      const f = e.target.files?.[0] || null;
                      const objUrl = f ? URL.createObjectURL(f) : '';
                      updateSlot(idx, {
                        file: f,
                        samplePath: f ? '' : slot.samplePath,
                        previewUrl: objUrl,
                        durationSec: null
                      });
                    }}
                  />
                </label>

                {!slot.file && (
                  <select
                    value={slot.samplePath}
                    disabled={loading}
                    onChange={(e) => {
                      const sp = e.target.value;
                      updateSlot(idx, {
                        samplePath: sp,
                        previewUrl: sp ? `/videos/${encodeURIComponent(sp)}` : '',
                        durationSec: null
                      });
                    }}
                    className="btn-secondary"
                    style={{ width: '100%', padding: '0.35rem 0.5rem', fontSize: '0.75rem' }}
                  >
                    {PRELOADED_VIDEOS.map((pv) => (
                      <option key={pv.value} value={pv.value}>{pv.label}</option>
                    ))}
                  </select>
                )}

                {/* Per-slot Video Preview, Duration & Upload/Analysis Status */}
                {(slot.previewUrl || slot.file || slot.samplePath) && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', marginTop: '0.2rem' }}>
                    {slot.previewUrl && (
                      <video
                        src={slot.previewUrl}
                        controls
                        muted
                        preload="metadata"
                        onLoadedMetadata={(e) => {
                          const dur = Number(e.currentTarget.duration || 0);
                          if (dur > 0) updateSlot(idx, { durationSec: Number(dur.toFixed(1)) });
                        }}
                        style={{
                          width: '100%',
                          maxHeight: '115px',
                          borderRadius: 'var(--radius-sm)',
                          background: '#000',
                          objectFit: 'contain'
                        }}
                      />
                    )}
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: 'var(--text-subtle)' }}>
                      <span>Upload: <strong style={{ color: 'var(--status-low-text)' }}>Ready</strong></span>
                      <span>Duration: <strong>{slot.durationSec ? `${slot.durationSec}s` : '—'}</strong></span>
                      <span>
                        Analysis:{' '}
                        <strong>
                          {activeBatch?.directions?.find((d) => d.direction === slot.direction)?.status?.toUpperCase() || 'PENDING'}
                        </strong>
                      </span>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* SUMO Options */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <span>SUMO Signal Mode:</span>
              <select
                value={controllerType}
                disabled={loading}
                onChange={(e) => setControllerType(e.target.value)}
                className="btn-secondary"
                style={{ padding: '0.25rem 0.5rem', fontSize: '0.76rem' }}
              >
                <option value="adaptive">Adaptive (AI)</option>
                <option value="fixed">Fixed-Time</option>
              </select>
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={useGui} disabled={loading} onChange={(e) => setUseGui(e.target.checked)} />
              <span>Open SUMO GUI</span>
            </label>
          </div>

          {error && (
            <div style={{ padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', background: 'var(--status-severe-bg)', border: '1px solid var(--status-severe-border)', color: 'var(--status-severe-text)', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <AlertCircle size={15} />
              <span>{error}</span>
            </div>
          )}

          {/* TWO SEPARATE BUTTONS IN ONE ROW */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.65rem' }}>
            <button
              type="button"
              disabled={loading}
              onClick={() => handleSubmit('analyze')}
              className="btn-primary"
              style={{ justifyContent: 'center', padding: '0.65rem 0.75rem', fontSize: '0.84rem' }}
            >
              <Play size={15} />
              <span>Analyze Traffic</span>
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => handleSubmit('sumo')}
              className="btn-secondary"
              style={{
                justifyContent: 'center',
                padding: '0.65rem 0.75rem',
                fontSize: '0.84rem',
                borderColor: 'var(--brand-primary)',
                color: 'var(--brand-primary)',
                fontWeight: 700
              }}
            >
              <Cpu size={15} />
              <span>Send to SUMO Simulation</span>
            </button>
          </div>

          {activeBatch && (
            <button type="button" onClick={handleReset} className="btn-secondary" style={{ justifyContent: 'center', fontSize: '0.78rem' }}>
              <RotateCcw size={13} /> Reset Batch
            </button>
          )}
        </div>

        {/* RIGHT PANEL: REAL DETECTION & SUMO INTEGRATION RESULTS */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Video size={16} color="var(--brand-primary)" />
              <span>Detection Results &amp; SUMO Integration Status</span>
            </h3>
            {activeBatch && (
              <StatusBadge
                level={activeBatch.status === 'completed' ? 'LOW' : (activeBatch.status === 'failed' ? 'SEVERE' : 'MODERATE')}
                label={activeBatch.status.toUpperCase()}
              />
            )}
          </div>

          {!activeBatch ? (
            <div className="empty-box" style={{ minHeight: '280px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', gap: '0.5rem' }}>
              <p style={{ margin: 0 }}>
                Select 1–4 directional videos on the left, then click <strong>Analyze Traffic</strong> or <strong>Send to SUMO Simulation</strong>.
              </p>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-subtle)' }}>
                Results will also appear automatically on the Main Dashboard.
              </span>
            </div>
          ) : (
            <>
              <JobProgressBar
                progress={activeBatch.progress || 0}
                status={activeBatch.status}
                stage={activeBatch.stageMessage}
              />

              {/* Combined Totals */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, minmax(0, 1fr))', gap: '0.5rem' }}>
                {[
                  { label: 'Total', val: activeBatch.totals?.total ?? 0 },
                  { label: 'Cars', val: activeBatch.totals?.cars ?? 0 },
                  { label: 'Motorcycles', val: activeBatch.totals?.motorcycles ?? 0 },
                  { label: 'Buses', val: activeBatch.totals?.buses ?? 0 },
                  { label: 'Trucks', val: activeBatch.totals?.trucks ?? 0 }
                ].map((item) => (
                  <div key={item.label} style={{ padding: '0.55rem', borderRadius: 'var(--radius-sm)', background: 'var(--bg-surface-elevated)', border: '1px solid var(--border-subtle)', textAlign: 'center' }}>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-subtle)', fontWeight: 700 }}>{item.label.toUpperCase()}</div>
                    <div style={{ fontSize: '1.25rem', fontWeight: 800, fontFamily: 'var(--font-mono)', color: 'var(--brand-primary)' }}>{item.val}</div>
                  </div>
                ))}
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-subtle)' }}>
                Note: Standard YOLOv8n (COCO) groups scooters under Motorcycles (class 3).
                {activeBatch.processingDurationSec !== null && ` • Total processing time: ${activeBatch.processingDurationSec}s`}
              </div>

              {/* Individual Traffic Analysis Result Boxes (1 per uploaded video) */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.65rem' }}>
                {(activeBatch.directions || []).map((d, i) => (
                  <div
                    key={`${d.direction}_${i}`}
                    style={{
                      padding: '0.75rem',
                      borderRadius: 'var(--radius-md)',
                      background: 'var(--bg-surface-elevated)',
                      border: '1px solid var(--border-subtle)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '0.45rem'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 800, fontSize: '0.86rem', color: 'var(--brand-primary)' }}>
                        {d.direction} ROAD
                      </span>
                      <StatusBadge
                        level={d.densityLevel || d.traffic?.densityLevel || 'LOW'}
                        label={d.status === 'completed' ? (d.densityLevel || d.traffic?.densityLevel || 'DONE') : d.status.toUpperCase()}
                      />
                    </div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-subtle)', fontFamily: 'var(--font-mono)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {d.filename}
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.3rem', fontSize: '0.78rem' }}>
                      <span>Cars: <strong>{d.counts?.cars ?? 0}</strong></span>
                      <span>Bikes/Scooty: <strong>{d.counts?.motorcycles ?? 0}</strong></span>
                      <span>Trucks: <strong>{d.counts?.trucks ?? 0}</strong></span>
                      <span>Buses: <strong>{d.counts?.buses ?? 0}</strong></span>
                    </div>
                    <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '0.35rem', display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem' }}>
                      <span>Total: <strong style={{ color: 'var(--brand-primary)' }}>{d.counts?.total ?? 0}</strong></span>
                      <span>Rate: <strong>{d.vehiclesPerMinute ?? 0}/min</strong></span>
                      <span>Conf: <strong>{Math.round((d.averageConfidence ?? 0.85) * 100)}%</strong></span>
                    </div>
                    {d.error && (
                      <div style={{ fontSize: '0.72rem', color: 'var(--status-severe-text)' }}>{d.error}</div>
                    )}
                  </div>
                ))}
              </div>

              {/* AI Signal Recommendation Panel */}
              {activeBatch.aiRecommendation && (
                <div
                  style={{
                    padding: '0.85rem 1rem',
                    borderRadius: 'var(--radius-md)',
                    background: 'var(--status-low-bg)',
                    border: '1px solid var(--status-low-border)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.45rem'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                    <span style={{ fontWeight: 800, fontSize: '0.88rem', color: 'var(--status-low-text)' }}>
                      AI SIGNAL RECOMMENDATION: {activeBatch.aiRecommendation.recommendedDirection} GREEN
                    </span>
                    <span style={{ fontSize: '0.78rem', fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                      Duration: {activeBatch.aiRecommendation.recommendedGreenDurationSec}s • Status: {activeBatch.aiRecommendation.currentSignalStatus}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-primary)' }}>
                    {activeBatch.aiRecommendation.reason}
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                    <span>
                      Priority Vehicles: <strong>{activeBatch.aiRecommendation.vehicleCount}</strong> ({activeBatch.aiRecommendation.trafficDensity})
                    </span>
                    {activeBatch.aiRecommendation.otherDirectionsWaiting?.length > 0 && (
                      <span>
                        • Waiting:{' '}
                        {activeBatch.aiRecommendation.otherDirectionsWaiting
                          .map((w) => `${w.direction} (${w.vehicleCount} veh)`)
                          .join(', ')}
                      </span>
                    )}
                  </div>
                </div>
              )}

              {/* SUMO Simulation Status Box */}
              {activeBatch.sumoSimulation?.requested && (
                <div
                  style={{
                    padding: '0.75rem 0.9rem',
                    borderRadius: 'var(--radius-md)',
                    background: activeBatch.sumoSimulation.status === 'running' ? 'var(--status-low-bg)' : 'var(--bg-surface-elevated)',
                    border: `1px solid ${activeBatch.sumoSimulation.status === 'running' ? 'var(--status-low-border)' : 'var(--border-subtle)'}`
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                    <span style={{ fontWeight: 700, fontSize: '0.84rem' }}>
                      SUMO Intersection Simulation: {activeBatch.sumoSimulation.status.toUpperCase()}
                    </span>
                    {activeBatch.sumoSimulation.status === 'running' && (
                      <Link to="/sumo-simulation" className="btn-primary" style={{ textDecoration: 'none', padding: '0.25rem 0.6rem', fontSize: '0.74rem' }}>
                        View SUMO Twin <ArrowRight size={13} />
                      </Link>
                    )}
                  </div>
                  {activeBatch.sumoSimulation.error && (
                    <div style={{ fontSize: '0.78rem', color: 'var(--status-severe-text)' }}>
                      {activeBatch.sumoSimulation.error}
                    </div>
                  )}
                  {activeBatch.sumoSimulation.configUsed && (
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                      Arrival Rate: {activeBatch.sumoSimulation.configUsed.arrival_rate_vph} veh/hr | Distribution: N={activeBatch.sumoSimulation.configUsed.distribution.north}, S={activeBatch.sumoSimulation.configUsed.distribution.south}, E={activeBatch.sumoSimulation.configUsed.distribution.east}, W={activeBatch.sumoSimulation.configUsed.distribution.west}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default VideoAnalysis;
