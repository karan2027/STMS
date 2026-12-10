const axios = require('axios');
const AIService = require('../services/aiService');

const base = () => AIService.getBaseUrl();

async function proxyGet(req, res, pathSuffix) {
  try {
    const response = await axios.get(`${base()}/simulation${pathSuffix}`, { timeout: 10000 });
    return res.json(response.data);
  } catch (err) {
    const status = err.response?.status || 503;
    const detail = err.response?.data?.detail || err.message || 'AI Engine simulation service unavailable';
    return res.status(status).json({ success: false, error: detail });
  }
}

async function proxyPost(req, res, pathSuffix, timeout = 30000) {
  try {
    const response = await axios.post(`${base()}/simulation${pathSuffix}`, req.body || {}, { timeout });
    return res.json(response.data);
  } catch (err) {
    const status = err.response?.status || 503;
    const detail = err.response?.data?.detail || err.message || 'AI Engine simulation service unavailable';
    return res.status(status).json({ success: false, error: detail });
  }
}

async function proxyDelete(req, res, pathSuffix) {
  try {
    const response = await axios.delete(`${base()}/simulation${pathSuffix}`, { timeout: 10000 });
    return res.json(response.data);
  } catch (err) {
    const status = err.response?.status || 503;
    const detail = err.response?.data?.detail || err.message || 'AI Engine simulation service unavailable';
    return res.status(status).json({ success: false, error: detail });
  }
}

exports.getEnvironment = (req, res) => proxyGet(req, res, '/env');
exports.startSimulation = (req, res) => proxyPost(req, res, '/start', 20000);
exports.pauseSimulation = (req, res) => proxyPost(req, res, '/pause');
exports.resumeSimulation = (req, res) => proxyPost(req, res, '/resume');
exports.stopSimulation = (req, res) => proxyPost(req, res, '/stop');
exports.restartSimulation = (req, res) => proxyPost(req, res, '/restart', 20000);
exports.resetSimulation = (req, res) => proxyPost(req, res, '/reset');
exports.stepSimulation = (req, res) => proxyPost(req, res, '/step');
exports.setSpeed = (req, res) => proxyPost(req, res, '/speed');
exports.getStatus = (req, res) => proxyGet(req, res, '/status');
exports.getMetrics = (req, res) => proxyGet(req, res, '/metrics');
exports.getVehicles = (req, res) => proxyGet(req, res, '/vehicles');
exports.getApproaches = (req, res) => proxyGet(req, res, '/approaches');
exports.getSignals = (req, res) => proxyGet(req, res, '/signals');
exports.manualSignalControl = (req, res) => proxyPost(req, res, '/signals/manual');
exports.setControlMode = (req, res) => proxyPost(req, res, '/control-mode');
exports.triggerEmergency = (req, res) => proxyPost(req, res, '/emergency');
exports.toggleLaneIncident = (req, res) => proxyPost(req, res, '/incident');
exports.listScenarios = (req, res) => proxyGet(req, res, '/scenarios');
exports.saveScenario = (req, res) => proxyPost(req, res, '/scenarios');
exports.duplicateScenario = (req, res) => proxyPost(req, res, `/scenarios/${encodeURIComponent(req.params.scenarioId)}/duplicate`);
exports.deleteScenario = (req, res) => proxyDelete(req, res, `/scenarios/${encodeURIComponent(req.params.scenarioId)}`);
exports.getHistory = (req, res) => proxyGet(req, res, '/history');
exports.runComparison = (req, res) => proxyPost(req, res, '/comparison', 180000);

// SSE real-time stream for SUMO simulation updates (avoids excessive polling)
exports.streamSimulation = (req, res) => {
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  res.flushHeaders?.();

  let closed = false;
  req.on('close', () => {
    closed = true;
    clearInterval(timer);
  });

  const pushTick = async () => {
    if (closed) return;
    try {
      const response = await axios.get(`${base()}/simulation/status`, { timeout: 3000 });
      if (!closed && response.data) {
        res.write(`data: ${JSON.stringify(response.data)}\n\n`);
      }
    } catch (err) {
      if (!closed) {
        res.write(`data: ${JSON.stringify({ success: false, error: err.message })}\n\n`);
      }
    }
  };

  pushTick();
  const timer = setInterval(pushTick, 500);
};

exports.startLiveClipToSumo = (req, res, next) =>
  forward(req, res, next, 'post', '/simulation/live-clip/start', req.body || {});

exports.getLiveClipToSumoStatus = (req, res, next) =>
  forward(req, res, next, 'get', `/simulation/live-clip/status/${encodeURIComponent(req.params.jobId)}`);
