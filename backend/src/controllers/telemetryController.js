const os = require('os');
const mongoose = require('mongoose');
const AIService = require('../services/aiService');
const { getDbMode } = require('../config/db');

// GET /api/telemetry/system-health (and /api/system/health) - Live backend + AI engine hardware, stream FPS & error stats
exports.getSystemHealth = async (req, res, next) => {
  try {
    const totalMem = os.totalmem();
    const freeMem = os.freemem();
    const usedMem = totalMem - freeMem;
    const cpuLoad = os.loadavg();

    let aiHealth = { status: 'offline' };
    let aiHardware = null;
    let aiOverview = null;
    try {
      aiHealth = await AIService.checkHealth();
    } catch (e) {}

    if (aiHealth && aiHealth.status === 'ok') {
      try {
        const hwRes = await AIService.getSystemHardware();
        aiHardware = hwRes?.data || hwRes;
      } catch (e) {}
      try {
        const ovRes = await AIService.getLiveOverview();
        aiOverview = ovRes?.data || null;
      } catch (e) {}
    }

    const aiStreams = aiOverview?.streams || [];
    const liveStreams = aiStreams.filter(s => s.health?.status === 'LIVE');
    const avgProcessingFps = liveStreams.length > 0
      ? Number((liveStreams.reduce((sum, s) => sum + (s.metrics?.processingFps || 0), 0) / liveStreams.length).toFixed(2))
      : 0;
    const recentErrors = aiOverview?.recentErrors || [];
    const mongoReady = mongoose.connection.readyState === 1;
    const dbMode = getDbMode();
    const isExternalMongo = mongoReady && dbMode === 'external';
    const isEmbeddedMemory = mongoReady && dbMode === 'embedded-memory';

    res.json({
      success: true,
      data: {
        host: {
          platform: os.platform(),
          release: os.release(),
          cpuModel: os.cpus()[0]?.model || 'Multi-Core Processor',
          cpuCores: os.cpus().length,
          totalMemoryGb: parseFloat((totalMem / (1024 ** 3)).toFixed(2)),
          usedMemoryGb: parseFloat((usedMem / (1024 ** 3)).toFixed(2)),
          memoryUsagePercent: parseFloat(((usedMem / totalMem) * 100).toFixed(1)),
          loadAverage: cpuLoad
        },
        process: {
          uptimeSeconds: Math.round(process.uptime()),
          memoryUsageMb: {
            rss: Number((process.memoryUsage().rss / (1024 * 1024)).toFixed(1)),
            heapTotal: Number((process.memoryUsage().heapTotal / (1024 * 1024)).toFixed(1)),
            heapUsed: Number((process.memoryUsage().heapUsed / (1024 * 1024)).toFixed(1))
          },
          nodeVersion: process.version
        },
        aiEngine: {
          online: aiHealth?.status === 'ok',
          status: aiHealth?.status || 'offline',
          modelLoaded: Boolean(aiHealth?.model_loaded ?? aiHealth?.modelLoaded),
          modelCapabilities: aiOverview?.modelCapabilities || aiHealth?.modelCapabilities || null,
          hardware: aiHardware,
          streamsRegistered: aiStreams.length,
          streamsLive: liveStreams.length,
          averageProcessingFps: avgProcessingFps,
          streams: aiStreams.map(s => ({
            streamId: s.streamId,
            status: s.health?.status || 'STOPPED',
            fps: s.health?.fps ?? 0,
            processingFps: s.metrics?.processingFps ?? 0,
            effectiveSkip: s.metrics?.effectiveSkip ?? null,
            reconnectAttempts: s.health?.reconnect_attempts ?? 0,
            lastFrameAt: s.health?.last_frame_at || null,
            lastError: s.health?.last_error || null
          })),
          recentErrors
        },
        database: {
          storageEngine: isExternalMongo
            ? 'MongoDB (Connected)'
            : isEmbeddedMemory
              ? 'Embedded In-Memory MongoDB (Local MongoDB disconnected)'
              : 'In-Memory Resilient Fallback (MongoDB disconnected)',
          status: isExternalMongo
            ? 'CONNECTED_ACTIVE'
            : isEmbeddedMemory
              ? 'EMBEDDED_MEMORY_FALLBACK'
              : 'IN_MEMORY_FALLBACK'
        },
        timestamp: new Date().toISOString()
      }
    });
  } catch (err) {
    next(err);
  }
};
