import React, { useState, useEffect } from 'react';
import { getSystemHealth } from '../services/api';
import { Cpu, Server, HardDrive, ShieldCheck, Activity, RefreshCw } from 'lucide-react';

const SystemHealth = () => {
  const [healthData, setHealthData] = useState(null);
  const [loading, setLoading] = useState(true);
  const isMountedRef = React.useRef(true);

  useEffect(() => {
    isMountedRef.current = true;
    fetchHealth();
    const interval = setInterval(fetchHealth, 5000);
    return () => {
      isMountedRef.current = false;
      clearInterval(interval);
    };
  }, []);

  const fetchHealth = async () => {
    try {
      const hRes = await getSystemHealth();
      if (!isMountedRef.current) return;
      if (hRes.success) setHealthData(hRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      if (isMountedRef.current) setLoading(false);
    }
  };

  const host = healthData?.host;
  const proc = healthData?.process;
  const ai = healthData?.aiEngine;
  const aiHw = ai?.hardware;
  const dbInfo = healthData?.database;

  return (
    <div className="page-container">
      <div className="page-header flex justify-between items-center mb-6">
        <div>
          <h2 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Cpu className="text-brand" /> System Architecture, Live AI Engine &amp; Resource Health
          </h2>
          <p className="text-sm text-secondary">
            Live host hardware telemetry, Python AI Engine inference metrics, camera connection statuses, and processing error diagnostics.
          </p>
        </div>
        <button className="btn-secondary text-xs flex items-center gap-1.5" onClick={fetchHealth} disabled={loading}>
          <RefreshCw size={14} /> Refresh Health
        </button>
      </div>

      {/* Live AI Engine & Hardware Telemetry Banner */}
      <div className="card p-6 mb-8 bg-gradient-to-r from-slate-900 to-slate-800 text-white border-2 border-slate-700 shadow-xl">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <span className={`badge text-xs uppercase mb-1 block w-fit ${ai?.online ? 'badge-emerald' : 'badge-amber'}`}>
              {ai?.online ? 'LIVE PYTHON AI ENGINE ONLINE' : 'PYTHON AI ENGINE OFFLINE'}
            </span>
            <h3 className="text-xl font-bold text-white">
              Active Compute Node — {aiHw?.cudaAvailable ? `GPU CUDA (${aiHw?.device || 'CUDA'})` : `CPU (${host?.cpuCores || aiHw?.cpuCores || 0} cores)`}
            </h3>
            <p className="text-xs text-gray-300 mt-1 max-w-xl">
              Model loaded: {ai?.modelLoaded ? (ai?.modelCapabilities?.modelName || 'YOLOv8') : 'Not loaded'} •
              Streams: {ai?.streamsLive ?? 0} LIVE / {ai?.streamsRegistered ?? 0} registered •
              Emergency detection: {ai?.modelCapabilities?.emergencyClassesSupported ? 'Supported' : 'Unavailable (COCO classes only)'}
            </p>
          </div>
          <div className="text-right">
            <span className="text-xs text-gray-400 block">Actual AI Processing Rate</span>
            <span className="text-3xl font-extrabold font-mono text-emerald-400">
              {ai?.online ? `${ai?.averageProcessingFps ?? 0} FPS` : '-- FPS'}
            </span>
            <span className="text-[11px] text-gray-300 block">
              {ai?.streamsLive > 0 ? 'Measured across live streams' : 'No live streams running'}
            </span>
          </div>
        </div>
      </div>

      {/* System Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Host Machine */}
        <div className="card p-5">
          <h3 className="font-bold text-base mb-3 flex items-center gap-2">
            <Server size={18} className="text-brand" /> Host Computing Hardware
          </h3>
          <div className="space-y-3 text-xs">
            <div className="info-row">
              <span className="text-muted">OS / Platform:</span>
              <span className="font-mono font-bold text-primary">{host?.platform} ({host?.release})</span>
            </div>
            <div className="info-row">
              <span className="text-muted">Processor:</span>
              <span className="font-medium text-primary truncate max-w-[180px]">{host?.cpuModel}</span>
            </div>
            <div className="info-row">
              <span className="text-muted">CPU Cores:</span>
              <span className="font-mono font-bold text-primary">{host?.cpuCores} Cores</span>
            </div>
            <div className="info-row">
              <span className="text-muted">System Memory:</span>
              <span className="font-mono font-bold text-primary">
                {host?.usedMemoryGb} GB / {host?.totalMemoryGb} GB ({host?.memoryUsagePercent}%)
              </span>
            </div>
          </div>
        </div>

        {/* Backend Node.js Process */}
        <div className="card p-5">
          <h3 className="font-bold text-base mb-3 flex items-center gap-2">
            <Activity size={18} className="text-brand" /> Backend API Process
          </h3>
          <div className="space-y-3 text-xs">
            <div className="info-row">
              <span className="text-muted">Node.js Version:</span>
              <span className="font-mono font-bold text-primary">{proc?.nodeVersion}</span>
            </div>
            <div className="info-row">
              <span className="text-muted">Process Uptime:</span>
              <span className="font-mono font-bold text-primary">
                {Math.floor((proc?.uptimeSeconds || 0) / 60)}m {(proc?.uptimeSeconds || 0) % 60}s
              </span>
            </div>
            <div className="info-row">
              <span className="text-muted">Heap Memory Used:</span>
              <span className="font-mono font-bold text-primary">{proc?.memoryUsageMb?.heapUsed} MB</span>
            </div>
            <div className="info-row">
              <span className="text-muted">RSS Memory:</span>
              <span className="font-mono font-bold text-primary">{proc?.memoryUsageMb?.rss} MB</span>
            </div>
          </div>
        </div>

        {/* Database & Resilient Caching */}
        <div className="card p-5">
          <h3 className="font-bold text-base mb-3 flex items-center gap-2">
            <HardDrive size={18} className="text-brand" /> Storage &amp; AI Stream Telemetry
          </h3>
          <div className="space-y-3 text-xs">
            <div className="info-row">
              <span className="text-muted">Storage Engine:</span>
              <span className="font-medium text-primary">{dbInfo?.storageEngine || 'Loading...'}</span>
            </div>
            <div className="info-row">
              <span className="text-muted">Database Status:</span>
              <span className="font-mono font-bold text-primary">{dbInfo?.status || 'UNKNOWN'}</span>
            </div>
            <div className="info-row">
              <span className="text-muted">AI Streams Live:</span>
              <span className="font-mono font-bold text-primary">{ai?.streamsLive ?? 0} / {ai?.streamsRegistered ?? 0}</span>
            </div>
            <div className="info-row">
              <span className="text-muted">Recent Processing Errors:</span>
              <span className="font-mono font-bold text-primary">{ai?.recentErrors?.length ?? 0}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Live Stream Health & Recent Errors */}
      {ai?.streams?.length > 0 && (
        <div className="card p-6 mb-8">
          <h3 className="font-bold text-base mb-3 flex items-center gap-2">
            <ShieldCheck size={18} className="text-brand" /> Registered Camera Stream Health
          </h3>
          <div className="space-y-2 text-xs">
            {ai.streams.map((st) => (
              <div key={st.streamId} className="info-row" style={{ padding: '0.4rem 0', borderBottom: '1px solid var(--border-subtle, #e2e8f0)' }}>
                <span className="font-mono font-bold">{st.streamId}</span>
                <span>{st.status}</span>
                <span className="font-mono">Capture {st.fps} FPS / AI {st.processingFps} FPS (skip={st.effectiveSkip ?? '-'})</span>
                <span className="text-muted">{st.lastError ? `Err: ${st.lastError}` : 'No errors'}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default SystemHealth;
