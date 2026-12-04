import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getCameras, createCamera, deleteCamera, testCameraConnection, getRoads, getJunctions } from '../services/api';
import { Camera, Smartphone, Plus, Trash2, CheckCircle, AlertTriangle, RefreshCw, Radio, Info, Wifi } from 'lucide-react';

const CameraManagement = () => {
  const [cameras, setCameras] = useState([]);
  const [roads, setRoads] = useState([]);
  const [junctions, setJunctions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [testingId, setTestingId] = useState(null);

  const [formData, setFormData] = useState({
    cameraId: '',
    name: '',
    roadId: 'ROAD_N01',
    junctionId: 'JUNC001',
    sourceType: 'mobile_stream',
    streamUrl: 'http://100.104.29.10:8080/video',
    ipAddress: '100.104.29.10',
    port: 8080,
    isMobileCamera: true,
    fps: 30
  });

  useEffect(() => {
    fetchInitial();
  }, []);

  const fetchInitial = async () => {
    try {
      setLoading(true);
      const [cRes, rRes, jRes] = await Promise.all([
        getCameras(),
        getRoads(),
        getJunctions()
      ]);
      if (cRes.success) setCameras(cRes.data);
      if (rRes.success) setRoads(rRes.data);
      if (jRes.success) setJunctions(jRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleTestConnection = async (cameraId) => {
    try {
      setTestingId(cameraId);
      setTestResult(null);
      const res = await testCameraConnection(cameraId);
      setTestResult({ cameraId, ...res });
      fetchInitial();
    } catch (err) {
      setTestResult({
        cameraId,
        success: false,
        message: err.response?.data?.message || err.message
      });
    } finally {
      setTestingId(null);
    }
  };

  const handleDelete = async (cameraId) => {
    if (!window.confirm(`Are you sure you want to delete camera ${cameraId}?`)) return;
    try {
      await deleteCamera(cameraId);
      fetchInitial();
    } catch (err) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleCreateCamera = async (e) => {
    e.preventDefault();
    try {
      await createCamera(formData);
      setShowAddModal(false);
      setFormData({
        cameraId: '',
        name: '',
        roadId: roads[0]?.roadId || 'ROAD_N01',
        junctionId: 'JUNC001',
        sourceType: 'mobile_stream',
        streamUrl: 'http://100.104.29.10:8080/video',
        ipAddress: '100.104.29.10',
        port: 8080,
        isMobileCamera: true,
        fps: 30
      });
      fetchInitial();
    } catch (err) {
      alert(`Failed to create camera: ${err.response?.data?.message || err.message}`);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header flex justify-between items-center flex-wrap gap-3 mb-6">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Camera Hardware & Stream Management</h2>
          <p className="text-sm text-secondary">
            Configure your Moto G32 Android IP Webcam over Tailscale (<code>http://100.104.29.10:8080/video</code>) and assign cameras to junction approaches.
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <Link to="/phone-streams" className="btn-secondary flex items-center gap-2" style={{ textDecoration: 'none' }}>
            <Smartphone size={16} /> Tailscale Phone Setup
          </Link>
          <button
            className="btn-primary flex items-center gap-2"
            onClick={() => setShowAddModal(true)}
          >
            <Plus size={16} /> Register New Camera
          </button>
        </div>
      </div>

      {/* Android Mobile Phone Streaming Instructions Card */}
      <div className="card p-5 mb-8 bg-surface-mint border border-medium">
        <div className="flex items-start gap-4 flex-wrap">
          <div className="p-3 bg-brand/10 rounded-lg text-brand mt-1 flex-shrink-0">
            <Smartphone size={28} />
          </div>
          <div className="flex-1">
            <h3 className="font-bold text-base text-primary mb-1">
              Moto G32 IP Webcam via Tailscale Guide
            </h3>
            <p className="text-xs text-secondary leading-relaxed mb-3">
              Stream live video from your Moto G32 over Tailscale without requiring a shared Wi-Fi network or public port forwarding.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
              <div className="bg-surface p-2.5 rounded border border-subtle">
                <span className="font-bold block text-primary mb-1">1. Install IP Webcam</span>
                <span className="text-muted">Install &ldquo;IP Webcam&rdquo; on Moto G32 and set 640x480 resolution with 35–50% quality for lowest latency.</span>
              </div>
              <div className="bg-surface p-2.5 rounded border border-subtle">
                <span className="font-bold block text-primary mb-1">2. Connect Tailscale</span>
                <span className="text-muted">Ensure Tailscale is active on Moto G32 (<code>100.104.29.10</code>) and Dell laptop (<code>100.90.243.30</code>).</span>
              </div>
              <div className="bg-surface p-2.5 rounded border border-subtle">
                <span className="font-bold block text-primary mb-1">3. Start Server</span>
                <span className="text-muted">Tap &ldquo;Start server&rdquo; in IP Webcam on port 8080: <code className="bg-canvas-subtle px-1 rounded">http://100.104.29.10:8080/video</code></span>
              </div>
              <div className="bg-surface p-2.5 rounded border border-subtle">
                <span className="font-bold block text-primary mb-1">4. Register &amp; Verify</span>
                <span className="text-muted">Click &ldquo;Test Probe&rdquo; or open Phone Streams to verify live MJPEG frame delivery.</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Registered Cameras Table */}
      <div className="card overflow-hidden">
        <div className="p-4 border-b border-subtle flex justify-between items-center flex-wrap gap-2">
          <h3 className="font-bold text-base">Registered Camera Devices ({cameras.length})</h3>
          <button className="btn-secondary text-xs flex items-center gap-1.5" onClick={fetchInitial}>
            <RefreshCw size={13} /> Refresh
          </button>
        </div>

        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>Camera ID</th>
                <th>Name / Description</th>
                <th>Type</th>
                <th>Junction / Road</th>
                <th>Stream Endpoint</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {cameras.map((cam) => {
                const isTesting = testingId === cam.cameraId;
                return (
                  <tr key={cam.cameraId}>
                    <td className="font-mono text-xs font-semibold">{cam.cameraId}</td>
                    <td>
                      <span className="font-medium text-primary block">{cam.name}</span>
                      <span className="text-[11px] text-muted">{cam.resolution?.width}x{cam.resolution?.height} @ {cam.fps}fps</span>
                    </td>
                    <td>
                      {cam.isMobileCamera ? (
                        <span className="badge badge-amber text-xs flex items-center gap-1 w-fit">
                          <Smartphone size={11} /> Mobile
                        </span>
                      ) : (
                        <span className="badge badge-emerald text-xs flex items-center gap-1 w-fit">
                          <Camera size={11} /> CCTV
                        </span>
                      )}
                    </td>
                    <td>
                      <span className="font-mono text-xs">{cam.junctionId || 'JUNC001'}</span>
                      <span className="text-[11px] text-muted block">{cam.roadId}</span>
                    </td>
                    <td className="max-w-[200px] truncate text-xs text-muted font-mono">
                      {cam.streamUrl || cam.sourcePath || '—'}
                    </td>
                    <td>
                      <span className="badge badge-emerald text-xs flex items-center gap-1 w-fit">
                        <CheckCircle size={12} /> {(cam.status || 'offline').toUpperCase()}
                      </span>
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <button
                          className="btn-secondary text-xs py-1 px-2.5 flex items-center gap-1"
                          onClick={() => handleTestConnection(cam.cameraId)}
                          disabled={isTesting}
                        >
                          <Radio size={12} className={isTesting ? 'animate-pulse' : ''} />
                          {isTesting ? 'Testing...' : 'Test Probe'}
                        </button>
                        <button
                          className="btn-danger text-xs py-1 px-2"
                          onClick={() => handleDelete(cam.cameraId)}
                          title="Delete Camera"
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Test Result Toast */}
      {testResult && (
        <div className={`mt-4 p-4 rounded-lg border flex items-center justify-between ${
          testResult.success ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-300 text-emerald-800 dark:text-emerald-300' : 'bg-red-50 dark:bg-red-950/30 border-red-300 text-red-800 dark:text-red-300'
        }`}>
          <div className="flex items-center gap-2 text-sm">
            {testResult.success ? <CheckCircle size={18} /> : <AlertTriangle size={18} />}
            <span>
              <strong>[{testResult.cameraId}]</strong> {testResult.message}
              {testResult.latencyMs && ` (Latency: ${testResult.latencyMs}ms)`}
            </span>
          </div>
          <button className="text-xs font-bold underline" onClick={() => setTestResult(null)}>Dismiss</button>
        </div>
      )}

      {/* Add Camera Modal */}
      {showAddModal && (
        <div className="modal-backdrop fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="modal-content card p-6 max-w-lg w-full bg-surface shadow-2xl">
            <h3 className="font-bold text-xl mb-4">Register Surveillance Camera</h3>

            <form onSubmit={handleCreateCamera} className="space-y-4">
              <div>
                <label className="text-xs font-bold text-muted block mb-1">Camera Unique ID</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. CAM_MOBILE_02"
                  className="input-text w-full"
                  value={formData.cameraId}
                  onChange={(e) => setFormData({ ...formData, cameraId: e.target.value })}
                />
              </div>

              <div>
                <label className="text-xs font-bold text-muted block mb-1">Display Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Android Field Unit Southbound"
                  className="input-text w-full"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-bold text-muted block mb-1">Source Type</label>
                  <select
                    className="input-select w-full"
                    value={formData.sourceType}
                    onChange={(e) => setFormData({
                      ...formData,
                      sourceType: e.target.value,
                      isMobileCamera: e.target.value === 'mobile_stream'
                    })}
                  >
                    <option value="mobile_stream">Moto G32 IP Webcam (Tailscale MJPEG)</option>
                    <option value="recorded_video">Local Pre-recorded Loop</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-bold text-muted block mb-1">Assigned Junction</label>
                  <select
                    className="input-select w-full"
                    value={formData.junctionId}
                    onChange={(e) => setFormData({ ...formData, junctionId: e.target.value })}
                  >
                    {junctions.map(j => (
                      <option key={j.junctionId} value={j.junctionId}>{j.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="text-xs font-bold text-muted block mb-1">Road / Approach Assignment</label>
                <select
                  className="input-select w-full"
                  value={formData.roadId}
                  onChange={(e) => setFormData({ ...formData, roadId: e.target.value })}
                >
                  {roads.map(r => (
                    <option key={r.roadId} value={r.roadId}>{r.name} ({r.roadId})</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs font-bold text-muted block mb-1">Stream URL / Network Endpoint</label>
                <input
                  type="text"
                  placeholder="http://100.104.29.10:8080/video"
                  className="input-text w-full font-mono text-xs"
                  value={formData.streamUrl}
                  onChange={(e) => setFormData({ ...formData, streamUrl: e.target.value })}
                />
                <span className="text-[11px] text-muted mt-1 block">
                  Default Moto G32 Tailscale endpoint: http://100.104.29.10:8080/video
                </span>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-subtle">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setShowAddModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Save & Register Camera
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default CameraManagement;
