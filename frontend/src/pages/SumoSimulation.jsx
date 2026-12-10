import React, { useState, useEffect, useRef } from 'react';
import {
  Play, Pause, Square, RotateCcw, RefreshCw, StepForward, Cpu,
  Siren, Sliders, BarChart2, GitCompare, History, Save, Copy, Trash2,
  AlertTriangle, CheckCircle2, Radio, Monitor, Maximize2, X, Video
} from 'lucide-react';
import LiveVideoToSumoPanel from '../components/LiveVideoToSumoPanel';
import {
  ResponsiveContainer, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend
} from 'recharts';
import {
  API_BASE,
  getSimulationStatus,
  startSimulation,
  pauseSimulation,
  resumeSimulation,
  stopSimulation,
  restartSimulation,
  resetSimulation,
  stepSimulation,
  setSimulationSpeed,
  setSimulationControlMode,
  manualSimulationSignal,
  triggerSimulationEmergency,
  toggleSimulationIncident,
  getSimulationScenarios,
  saveSimulationScenario,
  duplicateSimulationScenario,
  deleteSimulationScenario,
  getSimulationHistory,
  runSimulationComparison
} from '../services/api';

const VEH_COLORS = {
  car: '#111827',           // Black
  motorcycle: '#FACC15',    // Yellow
  auto_rickshaw: '#F59E0B', // Amber
  bus: '#2563EB',           // Blue
  truck: '#10B981',         // Green
  emergency: '#EF4444',     // Red
  bicycle: '#06B6D4'        // Cyan
};

const SIG_COLORS = {
  GREEN: '#22C55E',
  YELLOW: '#EAB308',
  RED: '#EF4444'
};

const IntersectionCanvas = ({ vehicles = [], signals = {}, size = 480, maxWidth = '480px', legendSize = '0.75rem' }) => {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const W = 480;
    const H = 480;
    const cx = W / 2;
    const cy = H / 2;
    const scale = 0.72; // 1 meter = 0.72 px -> wider, clearer roads & larger vehicles

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.scale(canvas.width / W, canvas.height / H);
    ctx.fillStyle = '#0F172A';
    ctx.fillRect(0, 0, W, H);

    const roadHalf = Math.max(20, 14 * scale); // wider 3-lane road clearly visible

    // Draw Asphalt Roads
    ctx.fillStyle = '#1E293B';
    ctx.fillRect(cx - roadHalf, 0, roadHalf * 2, H); // N-S road
    ctx.fillRect(0, cy - roadHalf, W, roadHalf * 2); // E-W road

    // Central Junction Box
    ctx.fillStyle = '#263348';
    ctx.fillRect(cx - roadHalf, cy - roadHalf, roadHalf * 2, roadHalf * 2);

    // Center Double Yellow Medians
    ctx.strokeStyle = '#FACC15';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, 0); ctx.lineTo(cx, cy - roadHalf);
    ctx.moveTo(cx, cy + roadHalf); ctx.lineTo(cx, H);
    ctx.moveTo(0, cy); ctx.lineTo(cx - roadHalf, cy);
    ctx.moveTo(cx + roadHalf, cy); ctx.lineTo(W, cy);
    ctx.stroke();

    // Dashed Lane Dividers
    ctx.strokeStyle = '#64748B';
    ctx.setLineDash([6, 6]);
    ctx.lineWidth = 1;
    const laneW = roadHalf / 3;
    for (let i = 1; i <= 2; i++) {
      // Vertical lanes
      [-1, 1].forEach((side) => {
        const lx = cx + side * i * laneW;
        ctx.beginPath();
        ctx.moveTo(lx, 0); ctx.lineTo(lx, cy - roadHalf);
        ctx.moveTo(lx, cy + roadHalf); ctx.lineTo(lx, H);
        ctx.stroke();
      });
      // Horizontal lanes
      [-1, 1].forEach((side) => {
        const ly = cy + side * i * laneW;
        ctx.beginPath();
        ctx.moveTo(0, ly); ctx.lineTo(cx - roadHalf, ly);
        ctx.moveTo(cx + roadHalf, ly); ctx.lineTo(W, ly);
        ctx.stroke();
      });
    }
    ctx.setLineDash([]);

    // Stop Lines & Actual SUMO Signal Indicators
    const appSig = signals.approaches || {};
    const drawSignalBar = (x1, y1, x2, y2, state) => {
      ctx.strokeStyle = SIG_COLORS[state] || '#EF4444';
      ctx.lineWidth = 5;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    };

    // North incoming (top-left of N-S road in right-hand traffic: x from cx - roadHalf to cx)
    drawSignalBar(cx - roadHalf, cy - roadHalf - 2, cx - 2, cy - roadHalf - 2, appSig.NORTH);
    // South incoming (bottom-right: x from cx to cx + roadHalf)
    drawSignalBar(cx + 2, cy + roadHalf + 2, cx + roadHalf, cy + roadHalf + 2, appSig.SOUTH);
    // East incoming (top-right: y from cy - roadHalf to cy)
    drawSignalBar(cx + roadHalf + 2, cy - roadHalf, cx + roadHalf + 2, cy - 2, appSig.EAST);
    // West incoming (bottom-left: y from cy to cy + roadHalf)
    drawSignalBar(cx - roadHalf - 2, cy + 2, cx - roadHalf - 2, cy + roadHalf, appSig.WEST);

    // Compass Labels
    ctx.fillStyle = '#94A3B8';
    ctx.font = 'bold 11px monospace';
    ctx.fillText(`NORTH (${appSig.NORTH || 'RED'})`, cx - 42, 16);
    ctx.fillText(`SOUTH (${appSig.SOUTH || 'RED'})`, cx - 42, H - 8);
    ctx.fillText(`WEST (${appSig.WEST || 'RED'})`, 8, cy - roadHalf - 10);
    ctx.fillText(`EAST (${appSig.EAST || 'RED'})`, W - 95, cy - roadHalf - 10);

    // Draw Real SUMO Vehicles
    vehicles.forEach((v) => {
      const px = cx + v.x * scale;
      const py = cy - v.y * scale; // SUMO +Y is North (up)
      if (px < -20 || px > W + 20 || py < -20 || py > H + 20) return;

      const color = VEH_COLORS[v.type] || '#111827';
      const len = v.type === 'bus' ? 18 : v.type === 'truck' ? 15 : v.type === 'motorcycle' ? 9 : 12;
      const wid = v.type === 'bus' || v.type === 'truck' ? 8 : v.type === 'motorcycle' ? 5 : 7;

      ctx.save();
      ctx.translate(px, py);
      // SUMO angle: 0 = North, 90 = East, 180 = South, 270 = West
      ctx.rotate(((v.angle || 0) * Math.PI) / 180);
      ctx.fillStyle = color;
      ctx.fillRect(-wid / 2, -len / 2, wid, len);
      ctx.strokeStyle = v.type === 'emergency' || v.type === 'car' ? '#E2E8F0' : '#0F172A';
      ctx.lineWidth = v.type === 'emergency' ? 1.8 : 1.0;
      ctx.strokeRect(-wid / 2, -len / 2, wid, len);
      ctx.restore();
    });
    ctx.restore();
  }, [vehicles, signals, size]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.6rem', width: '100%' }}>
      <canvas
        ref={canvasRef}
        width={size}
        height={size}
        style={{
          width: '100%',
          maxWidth,
          aspectRatio: '1 / 1',
          borderRadius: '12px',
          border: '1px solid var(--border-subtle, #334155)',
          background: '#0F172A'
        }}
      />
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.65rem', fontSize: legendSize, justifyContent: 'center' }}>
        {Object.entries(VEH_COLORS).map(([k, c]) => (
          <span key={k} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', color: 'var(--text-secondary)' }}>
            <span style={{ width: 10, height: 10, borderRadius: 2, background: c, display: 'inline-block' }} />
            {k.replace('_', ' ')}
          </span>
        ))}
      </div>
    </div>
  );
};

export default function SumoSimulation() {
  const [tab, setTab] = useState('twin'); // twin | config | analytics | comparison | history
  const [simState, setSimState] = useState(null);
  const [scenarios, setScenarios] = useState([]);
  const [selectedScenarioId, setSelectedScenarioId] = useState('balanced');
  const [editableConfig, setEditableConfig] = useState(null);
  const [controllerType, setControllerType] = useState('adaptive');
  const [useGui, setUseGui] = useState(false);
  const [speedMult, setSpeedMult] = useState(1.0);
  const [history, setHistory] = useState([]);
  const [comparison, setComparison] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [infoMsg, setInfoMsg] = useState('');
  const [twinZoomed, setTwinZoomed] = useState(false);

  // Load initial scenarios, history, and subscribe to SSE stream
  useEffect(() => {
    const init = async () => {
      try {
        const [stRes, scRes, hiRes] = await Promise.all([
          getSimulationStatus(),
          getSimulationScenarios(),
          getSimulationHistory()
        ]);
        if (stRes?.data) setSimState(stRes.data);
        if (scRes?.data) {
          setScenarios(scRes.data);
          const def = scRes.data.find((s) => s.id === 'balanced') || scRes.data[0];
          if (def) setEditableConfig(JSON.parse(JSON.stringify(def)));
        }
        if (hiRes?.data) setHistory(hiRes.data);
      } catch (err) {
        setErrorMsg(err?.response?.data?.error || err.message || 'Failed to connect to simulation backend.');
      }
    };
    init();

    const es = new EventSource(`${API_BASE}/simulation/stream`);
    es.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        if (parsed?.success && parsed.data) {
          setSimState(parsed.data);
          setErrorMsg('');
        } else if (parsed?.error) {
          setErrorMsg(parsed.error);
        }
      } catch (e) {}
    };
    es.onerror = () => {
      // Browser auto-reconnects EventSource
    };
    return () => es.close();
  }, []);

  const handleSelectScenario = (id) => {
    setSelectedScenarioId(id);
    const found = scenarios.find((s) => s.id === id);
    if (found) setEditableConfig(JSON.parse(JSON.stringify(found)));
  };

  const runAction = async (fn, successNote = '') => {
    setBusy(true);
    setErrorMsg('');
    setInfoMsg('');
    try {
      const res = await fn();
      if (res?.data && res.data.status) setSimState(res.data);
      if (successNote) setInfoMsg(successNote);
    } catch (err) {
      setErrorMsg(err?.response?.data?.error || err?.response?.data?.detail || err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleStart = () =>
    runAction(
      () =>
        startSimulation({
          scenario_id: selectedScenarioId,
          controller_type: controllerType,
          control_mode: 'automatic',
          use_gui: useGui,
          speed_multiplier: speedMult,
          custom_config: editableConfig
        }),
      'SUMO simulation started.'
    );

  const handleRunComparison = async () => {
    setComparing(true);
    setErrorMsg('');
    try {
      const res = await runSimulationComparison({
        scenario_id: selectedScenarioId,
        duration_seconds: Math.min(300, editableConfig?.duration_seconds || 180),
        seed: editableConfig?.seed || 42,
        custom_config: editableConfig
      });
      if (res?.data) setComparison(res.data);
    } catch (err) {
      setErrorMsg(err?.response?.data?.error || err.message);
    } finally {
      setComparing(false);
    }
  };

  const refreshScenarios = async () => {
    try {
      const res = await getSimulationScenarios();
      if (res?.data) setScenarios(res.data);
    } catch (err) {
      setErrorMsg(err?.response?.data?.error || err.message);
    }
  };

  const refreshHistory = async () => {
    try {
      const res = await getSimulationHistory();
      if (res?.data) setHistory(res.data);
    } catch (err) {
      setErrorMsg(err?.response?.data?.error || err.message);
    }
  };

  const status = simState?.status || 'IDLE';
  const isRunning = status === 'RUNNING';
  const isPaused = status === 'PAUSED';
  const isActive = isRunning || isPaused;
  const approaches = simState?.approaches || {};
  const signals = simState?.signals || {};
  const ai = simState?.ai_decision || {};
  const metrics = simState?.metrics || {};
  const chartHistory = simState?.chart_history || [];
  const sumoReady = simState?.environment?.ready !== false;

  const categoryChartData = Object.entries(metrics.generated_by_category || {}).map(([k, v]) => ({
    category: k.replace('_', ' '),
    generated: v,
    active: (metrics.active_by_category || {})[k] || 0
  }));

  const directionChartData = ['NORTH', 'SOUTH', 'EAST', 'WEST'].map((d) => ({
    direction: d,
    vehicles: approaches[d]?.vehicle_count || 0,
    waiting: approaches[d]?.waiting_count || 0,
    queue_m: approaches[d]?.queue_length_m || 0,
    avg_wait_s: approaches[d]?.average_waiting_time || 0
  }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* Header */}
      <div className="glass-panel" style={{ padding: '1rem 1.25rem', borderRadius: '12px', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Cpu size={20} color="#0F766E" />
            SUMO DIGITAL TWIN | SIMULATION CONTROL ROOM
          </h2>
          <p style={{ margin: '0.2rem 0 0', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            Real-time Eclipse SUMO + TraCI Closed-Loop AI Signal Control (separate from live camera mode)
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
          <span className={`status-badge ${simState?.connected ? 'low' : 'mod'}`}>
            <Radio size={12} style={{ marginRight: 4 }} />
            TraCI: {simState?.connected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
          <span className={`status-badge ${isRunning ? 'low' : isPaused ? 'mod' : status === 'ERROR' ? 'severe' : 'info'}`}>
            STATUS: {status}
          </span>
          <span className="status-badge info">
            SIM TIME: {simState?.sim_time ?? 0}s
          </span>
          <span className="status-badge info">
            REAL TIME: {simState?.real_elapsed_seconds ?? 0}s
          </span>
        </div>
      </div>

      {!sumoReady && (
        <div className="glass-panel" style={{ padding: '0.85rem 1rem', border: '1px solid #EF4444', borderRadius: '10px', color: '#EF4444', display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <AlertTriangle size={18} />
          <span>SUMO is not available in the AI Engine environment. Run <code>pip install eclipse-sumo traci sumolib</code> in <code>ai-engine/</code>.</span>
        </div>
      )}

      {errorMsg && (
        <div className="glass-panel" style={{ padding: '0.75rem 1rem', border: '1px solid #EF4444', borderRadius: '10px', color: '#EF4444', fontSize: '0.85rem' }}>
          <strong>Error:</strong> {errorMsg}
        </div>
      )}
      {infoMsg && (
        <div className="glass-panel" style={{ padding: '0.75rem 1rem', border: '1px solid #10B981', borderRadius: '10px', color: '#10B981', fontSize: '0.85rem' }}>
          <CheckCircle2 size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} />
          {infoMsg}
        </div>
      )}

      {/* Control Toolbar */}
      <div className="glass-panel" style={{ padding: '0.9rem 1rem', borderRadius: '12px', display: 'flex', flexWrap: 'wrap', gap: '0.6rem', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
          <select
            value={selectedScenarioId}
            onChange={(e) => handleSelectScenario(e.target.value)}
            disabled={isActive}
            style={{ padding: '0.45rem 0.65rem', borderRadius: '8px', border: '1px solid var(--border-subtle)', background: 'var(--bg-surface)', color: 'var(--text-primary)' }}
          >
            {scenarios.map((s) => (
              <option key={s.id} value={s.id} style={{ background: 'var(--bg-surface)', color: 'var(--text-primary)' }}>{s.name}</option>
            ))}
          </select>

          <select
            value={controllerType}
            onChange={(e) => {
              const val = e.target.value;
              setControllerType(val);
              if (isActive) runAction(() => setSimulationControlMode(simState?.control_mode || 'automatic', val));
            }}
            style={{ padding: '0.45rem 0.65rem', borderRadius: '8px', border: '1px solid var(--border-subtle)', background: 'var(--bg-surface)', color: 'var(--text-primary)' }}
          >
            <option value="adaptive" style={{ background: 'var(--bg-surface)', color: 'var(--text-primary)' }}>AI Adaptive (Webster + Demand)</option>
            <option value="max_pressure" style={{ background: 'var(--bg-surface)', color: 'var(--text-primary)' }}>Max-Pressure (ITS Backpressure)</option>
            <option value="fixed" style={{ background: 'var(--bg-surface)', color: 'var(--text-primary)' }}>Fixed-Time Control</option>
          </select>

          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.82rem', cursor: 'pointer' }}>
            <input type="checkbox" checked={useGui} onChange={(e) => setUseGui(e.target.checked)} disabled={isActive} />
            <Monitor size={14} /> Open SUMO-GUI
          </label>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', alignItems: 'center' }}>
          {!isActive && (
            <button className="btn btn-primary" onClick={handleStart} disabled={busy || !sumoReady}>
              <Play size={15} /> Start
            </button>
          )}
          {isRunning && (
            <button className="btn btn-secondary" onClick={() => runAction(pauseSimulation)} disabled={busy}>
              <Pause size={15} /> Pause
            </button>
          )}
          {isPaused && (
            <button className="btn btn-primary" onClick={() => runAction(resumeSimulation)} disabled={busy}>
              <Play size={15} /> Resume
            </button>
          )}
          {isActive && (
            <>
              <button className="btn btn-secondary" onClick={() => runAction(() => stepSimulation(1))} disabled={busy}>
                <StepForward size={15} /> Step +1s
              </button>
              <button className="btn btn-danger" onClick={() => runAction(stopSimulation, 'Simulation stopped.')} disabled={busy}>
                <Square size={15} /> Stop
              </button>
              <button className="btn btn-secondary" onClick={() => runAction(restartSimulation, 'Simulation restarted.')} disabled={busy}>
                <RefreshCw size={15} /> Restart
              </button>
            </>
          )}
          <button className="btn btn-secondary" onClick={() => runAction(resetSimulation, 'Simulation reset.')} disabled={busy}>
            <RotateCcw size={15} /> Reset
          </button>

          <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem', marginLeft: '0.4rem' }}>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Speed:</span>
            {[0.5, 1, 2, 5, 10].map((sp) => (
              <button
                key={sp}
                className={`btn ${speedMult === sp ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '0.28rem 0.5rem', fontSize: '0.75rem' }}
                onClick={() => {
                  setSpeedMult(sp);
                  if (isActive) runAction(() => setSimulationSpeed(sp));
                }}
              >
                {sp}x
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
        {[
          { id: 'twin', label: 'Live Control & Twin', icon: Cpu },
          { id: 'config', label: 'Traffic Config & Scenarios', icon: Sliders },
          { id: 'analytics', label: 'Live Analytics & Charts', icon: BarChart2 },
          { id: 'comparison', label: 'Fixed vs Adaptive Comparison', icon: GitCompare },
          { id: 'history', label: 'Session History', icon: History },
          { id: 'live_clip', label: 'Live Video to SUMO Simulation', icon: Video }
        ].map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              className={`btn ${tab === t.id ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => {
                setTab(t.id);
                if (t.id === 'history') refreshHistory();
              }}
            >
              <Icon size={15} /> {t.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: LIVE CONTROL & DIGITAL TWIN */}
      {tab === 'twin' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '1rem' }}>
          {/* Left: Digital Twin Canvas */}
          <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', gap: '0.5rem' }}>
              <h3 style={{ margin: 0, fontSize: '0.98rem' }}>4-Way Digital Twin (Live TraCI Positions)</h3>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  Active Vehicles: <strong>{metrics.total_vehicles_active || 0}</strong>
                </span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ fontSize: '0.75rem', padding: '0.3rem 0.6rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
                  onClick={() => setTwinZoomed(true)}
                  title="Open enlarged SUMO view"
                >
                  <Maximize2 size={14} /> Zoom
                </button>
              </div>
            </div>
            <IntersectionCanvas vehicles={simState?.vehicles || []} signals={signals} />
          </div>

          {/* Right: Signal Control + AI Decision + Directional Cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {/* Signal Control Panel */}
            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h3 style={{ margin: 0, fontSize: '0.98rem' }}>
                  {simState?.control_mode === 'manual' ? 'MANUAL SIGNAL CONTROL' : 'AI AUTOMATIC CONTROL ACTIVE'}
                </h3>
                <div style={{ display: 'flex', gap: '0.4rem' }}>
                  <button
                    className={`btn ${simState?.control_mode !== 'manual' ? 'btn-primary' : 'btn-secondary'}`}
                    style={{ fontSize: '0.75rem', padding: '0.3rem 0.6rem' }}
                    onClick={() => runAction(() => setSimulationControlMode('automatic'))}
                    disabled={!isActive}
                  >
                    Auto AI
                  </button>
                  <button
                    className={`btn ${simState?.control_mode === 'manual' ? 'btn-primary' : 'btn-secondary'}`}
                    style={{ fontSize: '0.75rem', padding: '0.3rem 0.6rem' }}
                    onClick={() => runAction(() => setSimulationControlMode('manual'))}
                    disabled={!isActive}
                  >
                    Manual
                  </button>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginBottom: '0.75rem', fontSize: '0.82rem' }}>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.5rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Actual Phase</div>
                  <div style={{ fontWeight: 700 }}>{signals.current_phase || 'NS_GREEN'}</div>
                </div>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.5rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Remaining</div>
                  <div style={{ fontWeight: 700 }}>{signals.remaining_seconds ?? 0}s</div>
                </div>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.5rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Demand (NS / EW)</div>
                  <div style={{ fontWeight: 700 }}>{ai.demand_scores?.NS ?? 0} / {ai.demand_scores?.EW ?? 0}</div>
                </div>
              </div>

              <div style={{ fontSize: '0.82rem', padding: '0.6rem', borderRadius: '8px', background: 'var(--bg-surface-elevated)', marginBottom: '0.75rem' }}>
                <strong>AI Decision Reason:</strong> {ai.reason || 'Waiting for simulation...'}
                {signals.actual_ryg_state && (
                  <div style={{ marginTop: '0.25rem', fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'monospace' }}>
                    SUMO RYG State ({signals.tls_id}): {signals.actual_ryg_state} | Next: {signals.next_expected_phase}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
                {['EAST', 'WEST', 'NORTH', 'SOUTH'].map((dir) => (
                  <button
                    key={dir}
                    className={signals.approaches?.[dir] === 'GREEN' ? 'btn btn-primary' : 'btn btn-secondary'}
                    style={{ fontSize: '0.76rem', fontWeight: 700 }}
                    onClick={() => runAction(() => manualSimulationSignal(`${dir}_GREEN`), `Safely activating ${dir} GREEN signal...`)}
                    disabled={!isActive}
                  >
                    {dir} GREEN ACTIVATION
                  </button>
                ))}
                <button
                  className="btn btn-danger"
                  style={{ fontSize: '0.78rem' }}
                  onClick={() => runAction(() => triggerSimulationEmergency('EAST'), 'Injected Emergency Ambulance on EAST approach!')}
                  disabled={!isActive}
                >
                  <Siren size={14} /> Inject Ambulance (East)
                </button>
                <button
                  className="btn btn-secondary"
                  style={{ fontSize: '0.78rem' }}
                  onClick={() => {
                    const hasNorth = (simState?.active_incidents || []).some((x) => x.approach === 'NORTH');
                    runAction(
                      () => toggleSimulationIncident('NORTH', 1, !hasNorth),
                      hasNorth ? 'Cleared North Lane 1 incident.' : 'Simulated North Lane 1 blockage!'
                    );
                  }}
                  disabled={!isActive}
                >
                  <AlertTriangle size={14} /> {(simState?.active_incidents || []).some((x) => x.approach === 'NORTH') ? 'Clear North Incident' : 'Block North Lane 1'}
                </button>
              </div>
            </div>

            {/* 4 Directional Traffic Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.75rem' }}>
              {['NORTH', 'SOUTH', 'EAST', 'WEST'].map((dir) => {
                const d = approaches[dir] || {};
                const sig = signals.approaches?.[dir] || 'RED';
                return (
                  <div key={dir} className="glass-panel" style={{ padding: '0.8rem', borderRadius: '10px', borderLeft: `4px solid ${SIG_COLORS[sig] || '#EF4444'}` }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                      <strong>{dir}</strong>
                      <span className={`status-badge ${sig === 'GREEN' ? 'low' : sig === 'YELLOW' ? 'mod' : 'severe'}`}>{sig}</span>
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.25rem', fontSize: '0.78rem' }}>
                      <span>Vehicles: <strong>{d.vehicle_count ?? 0}</strong></span>
                      <span>Waiting: <strong>{d.waiting_count ?? 0}</strong></span>
                      <span>Queue: <strong>{d.queue_length_m ?? 0}m</strong></span>
                      <span>Avg Speed: <strong>{d.average_speed_kmh ?? 0} km/h</strong></span>
                      <span>Avg Wait: <strong>{d.average_waiting_time ?? 0}s</strong></span>
                      <span>Density: <strong>{d.density_level || 'LOW'}</strong></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: TRAFFIC CONFIG & SCENARIOS */}
      {tab === 'config' && editableConfig && (
        <div className="glass-panel" style={{ padding: '1.1rem', borderRadius: '12px', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
            <h3 style={{ margin: 0 }}>Scenario & Traffic Configuration ({editableConfig.name})</h3>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                className="btn btn-primary"
                onClick={() => runAction(async () => { await saveSimulationScenario(editableConfig); await refreshScenarios(); }, 'Configuration saved.')}
              >
                <Save size={15} /> Save Config
              </button>
              <button
                className="btn btn-secondary"
                onClick={() => runAction(async () => { await duplicateSimulationScenario(editableConfig.id); await refreshScenarios(); }, 'Configuration duplicated.')}
              >
                <Copy size={15} /> Duplicate
              </button>
              {!editableConfig.builtin && (
                <button
                  className="btn btn-danger"
                  onClick={() => runAction(async () => { await deleteSimulationScenario(editableConfig.id); await refreshScenarios(); handleSelectScenario('balanced'); }, 'Deleted custom config.')}
                >
                  <Trash2 size={15} /> Delete
                </button>
              )}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.85rem', fontSize: '0.85rem' }}>
            <label>
              Scenario Name
              <input
                type="text"
                value={editableConfig.name}
                onChange={(e) => setEditableConfig({ ...editableConfig, name: e.target.value })}
                style={{ width: '100%', padding: '0.4rem', marginTop: 4, background: 'var(--bg-surface)', color: 'var(--text-primary)', border: '1px solid var(--border-subtle)', borderRadius: '6px' }}
              />
            </label>
            <label>
              Total Arrival Rate (veh/hour)
              <input
                type="number"
                min={60}
                max={6000}
                value={editableConfig.arrival_rate_vph}
                onChange={(e) => setEditableConfig({ ...editableConfig, arrival_rate_vph: Number(e.target.value) })}
                style={{ width: '100%', padding: '0.4rem', marginTop: 4, background: 'var(--bg-surface)', color: 'var(--text-primary)', border: '1px solid var(--border-subtle)', borderRadius: '6px' }}
              />
            </label>
            <label>
              Simulation Duration (seconds)
              <input
                type="number"
                min={30}
                max={3600}
                value={editableConfig.duration_seconds}
                onChange={(e) => setEditableConfig({ ...editableConfig, duration_seconds: Number(e.target.value) })}
                style={{ width: '100%', padding: '0.4rem', marginTop: 4, background: 'var(--bg-surface)', color: 'var(--text-primary)', border: '1px solid var(--border-subtle)', borderRadius: '6px' }}
              />
            </label>
            <label>
              Random Seed
              <input
                type="number"
                value={editableConfig.seed}
                onChange={(e) => setEditableConfig({ ...editableConfig, seed: Number(e.target.value) })}
                style={{ width: '100%', padding: '0.4rem', marginTop: 4, background: 'var(--bg-surface)', color: 'var(--text-primary)', border: '1px solid var(--border-subtle)', borderRadius: '6px' }}
              />
            </label>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem', fontSize: '0.85rem' }}>
            <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.8rem', borderRadius: '8px' }}>
              <strong>Directional Distribution (Shares)</strong>
              {['north', 'south', 'east', 'west'].map((d) => (
                <div key={d} style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6 }}>
                  <span style={{ textTransform: 'capitalize' }}>{d}</span>
                  <input
                    type="number"
                    step="0.05"
                    min={0}
                    max={1}
                    value={editableConfig.distribution?.[d] ?? 0.25}
                    onChange={(e) =>
                      setEditableConfig({
                        ...editableConfig,
                        distribution: { ...editableConfig.distribution, [d]: Number(e.target.value) }
                      })
                    }
                    style={{ width: 80 }}
                  />
                </div>
              ))}
            </div>

            <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.8rem', borderRadius: '8px' }}>
              <strong>Signal Timing Constraints (s)</strong>
              {[
                ['min_green', 'Min Green'],
                ['max_green', 'Max Green'],
                ['yellow_time', 'Yellow Clearance'],
                ['all_red_time', 'All-Red Clearance'],
                ['fixed_ns_green', 'Fixed N-S Green'],
                ['fixed_ew_green', 'Fixed E-W Green']
              ].map(([k, lbl]) => (
                <div key={k} style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6 }}>
                  <span>{lbl}</span>
                  <input
                    type="number"
                    min={0}
                    max={180}
                    value={editableConfig.signal_timings?.[k] ?? 10}
                    onChange={(e) =>
                      setEditableConfig({
                        ...editableConfig,
                        signal_timings: { ...editableConfig.signal_timings, [k]: Number(e.target.value) }
                      })
                    }
                    style={{ width: 80 }}
                  />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: LIVE ANALYTICS & CHARTS */}
      {tab === 'analytics' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {/* KPI Summary Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(155px, 1fr))', gap: '0.65rem' }}>
            {[
              ['Generated', metrics.total_vehicles_generated ?? 0],
              ['Active in Net', metrics.total_vehicles_active ?? 0],
              ['Completed', metrics.total_vehicles_completed ?? 0],
              ['Waiting Now', metrics.total_vehicles_waiting ?? 0],
              ['Avg Speed', `${metrics.average_speed_kmh ?? 0} km/h`],
              ['Avg Wait', `${metrics.average_waiting_time ?? 0} s`],
              ['Max Wait', `${metrics.max_waiting_time ?? 0} s`],
              ['Avg Queue', `${metrics.average_queue_length_m ?? 0} m`],
              ['Max Queue', `${metrics.max_queue_length_m ?? 0} m`],
              ['Congestion', `${metrics.congestion_percentage ?? 0}%`],
              ['Throughput', `${metrics.throughput_vph ?? 0} vph`],
              ['Total Stops', metrics.total_stops ?? 0],
              ['CO2 Emitted', `${metrics.total_co2_g ?? 0} g`],
              ['Fuel Used', `${metrics.total_fuel_ml ?? 0} mL`],
              ['Avg Noise', `${metrics.average_noise_dba ?? 0} dBA`],
              ['Signal Changes', signals.total_signal_changes ?? 0],
              ['Avg Green', `${signals.average_green_duration ?? 0} s`]
            ].map(([label, val]) => (
              <div key={label} className="glass-panel" style={{ padding: '0.65rem 0.8rem', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.73rem', color: 'var(--text-muted)' }}>{label}</div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700 }}>{val}</div>
              </div>
            ))}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1rem' }}>
            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px', height: 290 }}>
              <h4 style={{ margin: '0 0 0.5rem' }}>Direction Metrics (Vehicles, Waiting, Queue m)</h4>
              <ResponsiveContainer width="100%" height="88%">
                <BarChart data={directionChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="direction" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="vehicles" fill="#3B82F6" name="Vehicles" />
                  <Bar dataKey="waiting" fill="#EF4444" name="Waiting" />
                  <Bar dataKey="queue_m" fill="#F59E0B" name="Queue (m)" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px', height: 290 }}>
              <h4 style={{ margin: '0 0 0.5rem' }}>Vehicle Categories (Generated vs Active)</h4>
              <ResponsiveContainer width="100%" height="88%">
                <BarChart data={categoryChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="category" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="generated" fill="#10B981" name="Generated" />
                  <Bar dataKey="active" fill="#8B5CF6" name="Active" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px', height: 290 }}>
              <h4 style={{ margin: '0 0 0.5rem' }}>Average Speed (km/h) & Congestion (%) Over Time</h4>
              <ResponsiveContainer width="100%" height="88%">
                <LineChart data={chartHistory}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="sim_time" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="avg_speed_kmh" stroke="#10B981" dot={false} name="Avg Speed (km/h)" />
                  <Line type="monotone" dataKey="congestion_pct" stroke="#EF4444" dot={false} name="Congestion (%)" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px', height: 290 }}>
              <h4 style={{ margin: '0 0 0.5rem' }}>Queue Length by Direction Over Time (m)</h4>
              <ResponsiveContainer width="100%" height="88%">
                <LineChart data={chartHistory}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="sim_time" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="north_queue" stroke="#3B82F6" dot={false} name="North" />
                  <Line type="monotone" dataKey="south_queue" stroke="#10B981" dot={false} name="South" />
                  <Line type="monotone" dataKey="east_queue" stroke="#F59E0B" dot={false} name="East" />
                  <Line type="monotone" dataKey="west_queue" stroke="#8B5CF6" dot={false} name="West" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: FIXED VS ADAPTIVE COMPARISON */}
      {tab === 'comparison' && (
        <div className="glass-panel" style={{ padding: '1.1rem', borderRadius: '12px', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div>
              <h3 style={{ margin: 0 }}>Fixed-Time vs Adaptive AI Benchmark</h3>
              <p style={{ margin: '0.2rem 0 0', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                Runs both controllers headlessly on SUMO using identical scenario ({editableConfig?.name}) and random seed ({editableConfig?.seed}).
              </p>
            </div>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              <button className="btn btn-primary" onClick={handleRunComparison} disabled={comparing || !sumoReady}>
                <GitCompare size={15} /> {comparing ? 'Running 3-Way SUMO Benchmarks...' : 'Run Fixed vs Adaptive vs Max-Pressure'}
              </button>
              {comparison && (
                <button
                  className="btn btn-secondary"
                  onClick={() => {
                    const rows = [
                      ['Metric', 'Fixed-Time', 'Adaptive AI', 'Max-Pressure', 'Adaptive Improvement %'],
                      ['Avg Waiting Time (s)', comparison.fixed_time.average_waiting_time, comparison.adaptive_ai.average_waiting_time, comparison.max_pressure?.average_waiting_time ?? '', comparison.improvements.average_waiting_time_pct],
                      ['Avg Queue Length (m)', comparison.fixed_time.average_queue_length_m, comparison.adaptive_ai.average_queue_length_m, comparison.max_pressure?.average_queue_length_m ?? '', comparison.improvements.average_queue_length_pct],
                      ['Throughput (vph)', comparison.fixed_time.throughput_vph, comparison.adaptive_ai.throughput_vph, comparison.max_pressure?.throughput_vph ?? '', comparison.improvements.throughput_pct],
                      ['Total CO2 (g)', comparison.fixed_time.total_co2_g ?? '', comparison.adaptive_ai.total_co2_g ?? '', comparison.max_pressure?.total_co2_g ?? '', comparison.improvements.co2_reduction_pct ?? ''],
                      ['Total Fuel (mL)', comparison.fixed_time.total_fuel_ml ?? '', comparison.adaptive_ai.total_fuel_ml ?? '', comparison.max_pressure?.total_fuel_ml ?? '', comparison.improvements.fuel_reduction_pct ?? '']
                    ];
                    const csv = rows.map((r) => r.join(',')).join('\n');
                    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `sumo_comparison_${comparison.scenario_id}.csv`;
                    a.click();
                    URL.revokeObjectURL(url);
                  }}
                >
                  Export CSV
                </button>
              )}
            </div>
          </div>

          {comparison && (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.86rem' }}>
                <thead>
                  <tr style={{ borderBottom: '2px solid var(--border-subtle)', textAlign: 'left' }}>
                    <th style={{ padding: '0.6rem' }}>Metric</th>
                    <th style={{ padding: '0.6rem' }}>Fixed-Time</th>
                    <th style={{ padding: '0.6rem' }}>Adaptive AI</th>
                    <th style={{ padding: '0.6rem' }}>Max-Pressure</th>
                    <th style={{ padding: '0.6rem' }}>Adaptive vs Fixed (%)</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ['Average Waiting Time (s)', comparison.fixed_time.average_waiting_time, comparison.adaptive_ai.average_waiting_time, comparison.max_pressure?.average_waiting_time ?? '-', comparison.improvements.average_waiting_time_pct],
                    ['Total Waiting Time (s)', comparison.fixed_time.total_waiting_time, comparison.adaptive_ai.total_waiting_time, comparison.max_pressure?.total_waiting_time ?? '-', comparison.improvements.total_waiting_time_pct],
                    ['Average Queue Length (m)', comparison.fixed_time.average_queue_length_m, comparison.adaptive_ai.average_queue_length_m, comparison.max_pressure?.average_queue_length_m ?? '-', comparison.improvements.average_queue_length_pct],
                    ['Max Queue Length (m)', comparison.fixed_time.max_queue_length_m, comparison.adaptive_ai.max_queue_length_m, comparison.max_pressure?.max_queue_length_m ?? '-', comparison.improvements.max_queue_length_pct],
                    ['Total Stops', comparison.fixed_time.total_stops, comparison.adaptive_ai.total_stops, comparison.max_pressure?.total_stops ?? '-', comparison.improvements.total_stops_pct],
                    ['Vehicles Completed', comparison.fixed_time.total_vehicles_completed, comparison.adaptive_ai.total_vehicles_completed, comparison.max_pressure?.total_vehicles_completed ?? '-', comparison.improvements.vehicles_completed_pct],
                    ['Average Speed (km/h)', comparison.fixed_time.average_speed_kmh, comparison.adaptive_ai.average_speed_kmh, comparison.max_pressure?.average_speed_kmh ?? '-', comparison.improvements.average_speed_pct],
                    ['Throughput (veh/hr)', comparison.fixed_time.throughput_vph, comparison.adaptive_ai.throughput_vph, comparison.max_pressure?.throughput_vph ?? '-', comparison.improvements.throughput_pct],
                    ['CO2 Emissions (g)', comparison.fixed_time.total_co2_g ?? 0, comparison.adaptive_ai.total_co2_g ?? 0, comparison.max_pressure?.total_co2_g ?? '-', comparison.improvements.co2_reduction_pct ?? 0],
                    ['Fuel Consumed (mL)', comparison.fixed_time.total_fuel_ml ?? 0, comparison.adaptive_ai.total_fuel_ml ?? 0, comparison.max_pressure?.total_fuel_ml ?? '-', comparison.improvements.fuel_reduction_pct ?? 0]
                  ].map(([m, fVal, aVal, mpVal, imp]) => (
                    <tr key={m} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                      <td style={{ padding: '0.55rem', fontWeight: 600 }}>{m}</td>
                      <td style={{ padding: '0.55rem' }}>{fVal}</td>
                      <td style={{ padding: '0.55rem' }}>{aVal}</td>
                      <td style={{ padding: '0.55rem' }}>{mpVal}</td>
                      <td style={{ padding: '0.55rem', fontWeight: 700, color: imp >= 0 ? '#10B981' : '#EF4444' }}>
                        {imp >= 0 ? `+${imp}%` : `${imp}%`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: SESSION HISTORY */}
      {tab === 'history' && (
        <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
          <h3 style={{ margin: '0 0 0.75rem' }}>Historical SUMO Simulation Sessions</h3>
          {history.length === 0 ? (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>No completed simulation sessions recorded yet.</p>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
                <thead>
                  <tr style={{ borderBottom: '2px solid var(--border-subtle)', textAlign: 'left' }}>
                    <th style={{ padding: '0.5rem' }}>Session ID</th>
                    <th style={{ padding: '0.5rem' }}>Scenario</th>
                    <th style={{ padding: '0.5rem' }}>Controller</th>
                    <th style={{ padding: '0.5rem' }}>Status</th>
                    <th style={{ padding: '0.5rem' }}>Sim Dur (s)</th>
                    <th style={{ padding: '0.5rem' }}>Completed Veh</th>
                    <th style={{ padding: '0.5rem' }}>Avg Wait (s)</th>
                    <th style={{ padding: '0.5rem' }}>Throughput (vph)</th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((h) => (
                    <tr key={h.session_id} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                      <td style={{ padding: '0.5rem', fontFamily: 'monospace' }}>{h.session_id}</td>
                      <td style={{ padding: '0.5rem' }}>{h.scenario_name}</td>
                      <td style={{ padding: '0.5rem' }}>{h.controller_type}</td>
                      <td style={{ padding: '0.5rem' }}>{h.status}</td>
                      <td style={{ padding: '0.5rem' }}>{h.summary?.sim_duration_seconds ?? 0}</td>
                      <td style={{ padding: '0.5rem' }}>{h.summary?.total_vehicles_completed ?? 0}</td>
                      <td style={{ padding: '0.5rem' }}>{h.summary?.average_waiting_time ?? 0}</td>
                      <td style={{ padding: '0.5rem' }}>{h.summary?.throughput_vph ?? 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 6: LIVE VIDEO TO SUMO SIMULATION */}
      {tab === 'live_clip' && (
        <LiveVideoToSumoPanel
          simState={simState}
          controllerType={controllerType}
          useGui={useGui}
          renderSumoTwin={() => (
            <div className="glass-panel" style={{ padding: '1rem', borderRadius: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', gap: '0.5rem', flexWrap: 'wrap' }}>
                <h3 style={{ margin: 0, fontSize: '0.98rem' }}>4-Way Digital Twin (Live TraCI Positions)</h3>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    Active Vehicles: <strong>{metrics.total_vehicles_active || 0}</strong>
                  </span>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ fontSize: '0.75rem', padding: '0.3rem 0.6rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
                    onClick={() => setTwinZoomed(true)}
                    title="Open enlarged SUMO view"
                  >
                    <Maximize2 size={14} /> Zoom
                  </button>
                </div>
              </div>
              <IntersectionCanvas vehicles={simState?.vehicles || []} signals={signals} />
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginTop: '0.75rem', fontSize: '0.78rem' }}>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.45rem 0.6rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Phase</div>
                  <div style={{ fontWeight: 700 }}>{signals.current_phase || 'NS_GREEN'}</div>
                </div>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.45rem 0.6rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Remaining</div>
                  <div style={{ fontWeight: 700 }}>{signals.remaining_seconds ?? 0}s</div>
                </div>
                <div style={{ background: 'var(--bg-surface-elevated)', padding: '0.45rem 0.6rem', borderRadius: '8px' }}>
                  <div style={{ color: 'var(--text-muted)' }}>Demand (NS / EW)</div>
                  <div style={{ fontWeight: 700 }}>{ai.demand_scores?.NS ?? 0} / {ai.demand_scores?.EW ?? 0}</div>
                </div>
              </div>
            </div>
          )}
        />
      )}

      {twinZoomed && (
        <div
          onClick={() => setTwinZoomed(false)}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 1000,
            background: 'rgba(15, 23, 42, 0.85)',
            backdropFilter: 'blur(4px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '1.25rem'
          }}
        >
          <div
            className="glass-panel"
            onClick={(e) => e.stopPropagation()}
            style={{
              width: 'min(94vw, 920px)',
              maxHeight: '95vh',
              overflowY: 'auto',
              padding: '1.25rem',
              borderRadius: '14px',
              background: 'var(--bg-surface, #0F172A)',
              border: '1px solid var(--border-subtle, #334155)'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.9rem', gap: '0.75rem', flexWrap: 'wrap' }}>
              <h3 style={{ margin: 0, fontSize: '1.15rem' }}>4-Way Digital Twin (Live TraCI Positions)</h3>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.9rem', fontSize: '0.88rem' }}>
                <span>Active Vehicles: <strong>{metrics.total_vehicles_active || 0}</strong></span>
                <span>Phase: <strong>{signals.current_phase || 'NS_GREEN'}</strong></span>
                <span>Remaining: <strong>{signals.remaining_seconds ?? 0}s</strong></span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ padding: '0.35rem 0.7rem', display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}
                  onClick={() => setTwinZoomed(false)}
                >
                  <X size={16} /> Close
                </button>
              </div>
            </div>
            <IntersectionCanvas
              vehicles={simState?.vehicles || []}
              signals={signals}
              size={820}
              maxWidth="min(76vh, 840px)"
              legendSize="0.9rem"
            />
          </div>
        </div>
      )}
    </div>
  );
}
