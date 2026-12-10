const path = require('path');
const fs = require('fs');
const axios = require('axios');
const DBStore = require('../services/dbStore');
const AIService = require('../services/aiService');

const multiBatches = new Map();
let latestMultiBatchId = null;

exports.getJobs = async (req, res, next) => {
  try {
    const jobs = await DBStore.getJobs();
    res.json({ success: true, count: jobs.length, data: jobs });
  } catch (err) {
    next(err);
  }
};

exports.getJobById = async (req, res, next) => {
  try {
    const job = await DBStore.getJobById(req.params.jobId);
    if (!job) {
      return res.status(404).json({ success: false, message: `Job not found with ID ${req.params.jobId}`, errorCode: 'JOB_NOT_FOUND' });
    }
    res.json({ success: true, data: job });
  } catch (err) {
    next(err);
  }
};

exports.startAnalysis = async (req, res, next) => {
  try {
    let { videoPath, cameraId = 'CAM001', roadId = 'ROAD001' } = req.body;

    if (!videoPath || typeof videoPath !== 'string') {
      return res.status(400).json({ success: false, message: 'Valid videoPath is required', errorCode: 'MISSING_VIDEO_PATH' });
    }

    // Security: Strict validation of identifiers against injection
    if (!/^[a-zA-Z0-9_-]{1,64}$/.test(roadId) || !/^[a-zA-Z0-9_-]{1,64}$/.test(cameraId)) {
      return res.status(400).json({ success: false, message: 'Invalid roadId or cameraId format', errorCode: 'INVALID_ID' });
    }

    const videosBaseDir = path.resolve(__dirname, '../../../data/videos');
    const resolvedPath = path.isAbsolute(videoPath)
      ? path.resolve(videoPath)
      : path.resolve(videosBaseDir, videoPath);

    // Security: Strict directory boundary check to prevent path traversal
    if (resolvedPath !== videosBaseDir && !resolvedPath.startsWith(videosBaseDir + path.sep)) {
      return res.status(403).json({
        success: false,
        message: 'Security policy violation: videoPath must reside within the authorized data/videos repository',
        errorCode: 'FORBIDDEN_PATH'
      });
    }

    const allowedExts = ['.mp4', '.avi', '.mov', '.mkv'];
    const fileExt = path.extname(resolvedPath).toLowerCase();
    if (!allowedExts.includes(fileExt)) {
      return res.status(400).json({
        success: false,
        message: `Unsupported video file format (${fileExt}). Allowed formats: ${allowedExts.join(', ')}`,
        errorCode: 'INVALID_FORMAT'
      });
    }

    if (!fs.existsSync(resolvedPath)) {
      return res.status(404).json({
        success: false,
        message: `Video file not found: ${path.basename(resolvedPath)}`,
        errorCode: 'VIDEO_NOT_FOUND'
      });
    }

    // Ensure Road & Camera exist
    let road = await DBStore.getRoadById(roadId);
    if (!road) {
      road = await DBStore.createRoad({ roadId, name: `Main Road ${roadId}`, description: 'Auto-created during analysis' });
    }
    let camera = await DBStore.getCameraById(cameraId);
    if (!camera) {
      camera = await DBStore.createCamera({ cameraId, name: `Camera ${cameraId}`, roadId, sourcePath: resolvedPath });
    }

    const jobId = `JOB_${Date.now()}_${Math.floor(Math.random() * 1000)}`;
    const job = await DBStore.createJob({
      jobId,
      videoPath: resolvedPath,
      videoFilename: path.basename(resolvedPath),
      cameraId,
      roadId,
      status: 'processing',
      stageMessage: 'Initializing AI computer vision pipeline...',
      startedAt: new Date()
    });

    res.status(202).json({
      success: true,
      message: 'Analysis job started',
      data: job
    });

    // Run AI processing asynchronously
    (async () => {
      try {
        const onProgress = async (progData) => {
          try {
            await DBStore.updateJob(jobId, {
              progress: typeof progData.progress === 'number' ? progData.progress : 0,
              stageMessage: progData.stage || 'Processing video frames...',
              currentFrame: progData.frame || 0,
              totalFrames: progData.total || 0
            });
          } catch (e) {
            console.warn(`[BACKEND] Error updating job progress for ${jobId}:`, e.message);
          }
        };

        const result = await AIService.runAnalysis({
          jobId,
          videoPath: resolvedPath,
          cameraId,
          roadId,
          progressCallback: onProgress
        });

        // Save aggregated readings
        if (result && result.readings && Array.isArray(result.readings)) {
          const docReadings = result.readings.map(r => {
            const lineCounts = r.cumulativeCounts || {
              total: result.vehicles?.total || 0,
              car: result.vehicles?.cars || 0,
              motorcycle: result.vehicles?.motorcycles || 0,
              bus: result.vehicles?.buses || 0,
              truck: result.vehicles?.trucks || 0
            };

            const corridorRunning = r.corridorCumulativeCounts || {
              total: r.uniqueMonitoredCorridor || result.vehicles?.corridorMonitored?.total || 0,
              cars: result.vehicles?.corridorMonitored?.cars || 0,
              motorcycles: result.vehicles?.corridorMonitored?.motorcycles || 0,
              buses: result.vehicles?.corridorMonitored?.buses || 0,
              trucks: result.vehicles?.corridorMonitored?.trucks || 0
            };

            return {
              jobId,
              cameraId,
              roadId,
              timestamp: r.timestamp ? new Date(r.timestamp) : new Date(),
              vehicleCounts: {
                total: lineCounts.total !== undefined ? lineCounts.total : 0,
                cars: (lineCounts.car !== undefined ? lineCounts.car : lineCounts.cars) || 0,
                motorcycles: (lineCounts.motorcycle !== undefined ? lineCounts.motorcycle : lineCounts.motorcycles) || 0,
                buses: (lineCounts.bus !== undefined ? lineCounts.bus : lineCounts.buses) || 0,
                trucks: (lineCounts.truck !== undefined ? lineCounts.truck : lineCounts.trucks) || 0
              },
              corridorCounts: {
                total: corridorRunning.total || 0,
                cars: corridorRunning.cars || 0,
                motorcycles: corridorRunning.motorcycles || 0,
                buses: corridorRunning.buses || 0,
                trucks: corridorRunning.trucks || 0
              },
              activeInRoi: r.activeInRoi !== undefined ? r.activeInRoi : (result.vehicles?.averageRoiDensity || 0),
              stationaryCount: r.stationaryInRoi !== undefined ? r.stationaryInRoi : (result.vehicles?.stationaryVehiclesCount || 0),
              averageSpeedKmh: r.average_speed_kmh || result.traffic.averageSpeedKmh,
              trafficFlowVehiclesPerHour: r.traffic_flow_vph || result.traffic.averageFlowVehiclesPerHour,
              densityLevel: r.density_level || result.traffic.densityLevel,
              congestionLevel: r.congestion_level || result.traffic.congestionLevel,
              directionData: r.directionCounts || { directionA: 0, directionB: 0 },
              source: 'video',
              analysisVersion: '1.0.0'
            };
          });

          await DBStore.insertReadings(docReadings);
          console.log(`[BACKEND] Saved ${docReadings.length} traffic readings to Database Store for Job ${jobId}`);
        }

        await DBStore.updateJob(jobId, {
          status: 'completed',
          progress: 100,
          stageMessage: 'Analysis completed successfully',
          resultSummary: result,
          completedAt: new Date()
        });

      } catch (err) {
        console.error(`[BACKEND ERROR] Analysis job ${jobId} failed: ${err.message}`);
        await DBStore.updateJob(jobId, {
          status: 'failed',
          stageMessage: 'Analysis job failed',
          errorMessage: err.message
        });
      }
    })();

  } catch (err) {
    next(err);
  }
};

exports.uploadVideo = async (req, res, next) => {
  try {
    if (!req.file) {
      return res.status(400).json({ success: false, message: 'No video file uploaded', errorCode: 'NO_FILE' });
    }

    const videoPath = req.file.path;
    const { cameraId = 'CAM001', roadId = 'ROAD001' } = req.body;

    req.body.videoPath = videoPath;
    return exports.startAnalysis(req, res, next);
  } catch (err) {
    next(err);
  }
};

function buildSumoConfigFromDirections(dirResults, totals) {
  const dirCounts = { NORTH: 0, SOUTH: 0, EAST: 0, WEST: 0 };
  let totalDurationSec = 0;
  for (const d of dirResults) {
    if (d.status !== 'completed') continue;
    const key = String(d.direction || 'NORTH').toUpperCase();
    if (dirCounts[key] !== undefined) {
      dirCounts[key] += Number(d.counts?.total || 0);
    }
    totalDurationSec += Number(d.videoDurationSec || 15);
  }

  const totalCount = Math.max(0, Number(totals.total || 0));
  const avgDurSec = dirResults.length > 0 ? Math.max(5, totalDurationSec / dirResults.length) : 15;
  const rawVph = totalCount > 0 ? Math.round((totalCount / avgDurSec) * 3600) : 360;
  const arrivalRateVph = Math.max(60, Math.min(6000, rawVph));

  let distribution;
  if (totalCount > 0) {
    distribution = {
      north: Number((dirCounts.NORTH / totalCount).toFixed(4)),
      south: Number((dirCounts.SOUTH / totalCount).toFixed(4)),
      east: Number((dirCounts.EAST / totalCount).toFixed(4)),
      west: Number((dirCounts.WEST / totalCount).toFixed(4))
    };
  } else {
    const activeDirs = new Set(dirResults.map((d) => String(d.direction || '').toUpperCase()));
    const n = Math.max(1, activeDirs.size);
    distribution = {
      north: activeDirs.has('NORTH') ? Number((1 / n).toFixed(4)) : 0,
      south: activeDirs.has('SOUTH') ? Number((1 / n).toFixed(4)) : 0,
      east: activeDirs.has('EAST') ? Number((1 / n).toFixed(4)) : 0,
      west: activeDirs.has('WEST') ? Number((1 / n).toFixed(4)) : 0
    };
  }

  const catSum = Number(totals.cars || 0) + Number(totals.motorcycles || 0) + Number(totals.buses || 0) + Number(totals.trucks || 0);
  const vehicleMix = catSum > 0
    ? {
        car: Number((totals.cars / catSum).toFixed(4)),
        motorcycle: Number((totals.motorcycles / catSum).toFixed(4)),
        auto_rickshaw: 0,
        bus: Number((totals.buses / catSum).toFixed(4)),
        truck: Number((totals.trucks / catSum).toFixed(4)),
        emergency: 0
      }
    : { car: 0.55, motorcycle: 0.25, auto_rickshaw: 0, bus: 0.10, truck: 0.10, emergency: 0 };

  return {
    id: 'uploaded_videos',
    name: 'Uploaded Multi-Direction Traffic',
    description: `Generated from ${dirResults.length} analyzed traffic video(s)`,
    traffic_volume: arrivalRateVph > 2000 ? 'high' : (arrivalRateVph > 900 ? 'medium' : 'low'),
    arrival_rate_vph: arrivalRateVph,
    duration_seconds: 300,
    distribution,
    vehicle_mix: vehicleMix
  };
}

exports.getMultiBatches = async (req, res) => {
  const list = Array.from(multiBatches.values()).reverse().slice(0, 20);
  res.json({ success: true, count: list.length, data: list });
};

exports.getMultiBatchById = async (req, res) => {
  const batch = multiBatches.get(req.params.batchId);
  if (!batch) {
    return res.status(404).json({ success: false, message: 'Multi-video batch not found' });
  }
  res.json({ success: true, data: batch });
};

exports.getLatestMultiBatch = async (req, res) => {
  const batch = latestMultiBatchId ? multiBatches.get(latestMultiBatchId) : null;
  res.json({ success: true, data: batch || null });
};

exports.startMultiAnalysis = async (req, res, next) => {
  try {
    const action = req.body.action === 'sumo' ? 'sumo' : 'analyze';
    const controllerType = req.body.controllerType === 'fixed' ? 'fixed' : 'adaptive';
    const useGui = req.body.useGui === true || req.body.useGui === 'true';

    let items = [];
    if (typeof req.body.items === 'string') {
      items = JSON.parse(req.body.items);
    } else if (Array.isArray(req.body.items)) {
      items = req.body.items;
    }

    if (!Array.isArray(items) || items.length < 1 || items.length > 4) {
      return res.status(400).json({
        success: false,
        message: 'Provide between 1 and 4 directional video items.'
      });
    }

    const videosBaseDir = path.resolve(__dirname, '../../../data/videos');
    const allowedExts = ['.mp4', '.avi', '.mov', '.mkv'];
    const uploadedFiles = Array.isArray(req.files) ? req.files : [];

    const resolvedItems = [];
    for (let i = 0; i < items.length; i++) {
      const it = items[i] || {};
      const direction = String(it.direction || 'NORTH').toUpperCase();
      if (!['NORTH', 'SOUTH', 'EAST', 'WEST'].includes(direction)) {
        return res.status(400).json({ success: false, message: `Invalid direction: ${direction}` });
      }

      let resolvedPath = null;
      if (typeof it.fileIndex === 'number' && uploadedFiles[it.fileIndex]) {
        resolvedPath = uploadedFiles[it.fileIndex].path;
      } else if (it.videoPath && typeof it.videoPath === 'string') {
        resolvedPath = path.isAbsolute(it.videoPath)
          ? path.resolve(it.videoPath)
          : path.resolve(videosBaseDir, it.videoPath);
      }

      if (!resolvedPath) {
        return res.status(400).json({ success: false, message: `Missing video file or path for ${direction}` });
      }
      if (resolvedPath !== videosBaseDir && !resolvedPath.startsWith(videosBaseDir + path.sep)) {
        return res.status(403).json({ success: false, message: 'videoPath must reside in data/videos' });
      }
      const ext = path.extname(resolvedPath).toLowerCase();
      if (!allowedExts.includes(ext)) {
        return res.status(400).json({ success: false, message: `Unsupported format (${ext})` });
      }
      if (!fs.existsSync(resolvedPath)) {
        return res.status(404).json({ success: false, message: `Video not found: ${path.basename(resolvedPath)}` });
      }

      resolvedItems.push({
        direction,
        videoPath: resolvedPath,
        filename: path.basename(resolvedPath),
        roadId: `ROAD_${direction}`,
        cameraId: `CAM_${direction}`
      });
    }

    const batchId = `BATCH_${Date.now()}`;
    const startWallMs = Date.now();
    const batch = {
      batchId,
      action,
      controllerType,
      status: 'processing',
      progress: 5,
      stageMessage: `Processing ${resolvedItems.length} directional video(s)...`,
      startedAt: new Date(startWallMs).toISOString(),
      completedAt: null,
      processingDurationSec: null,
      directions: resolvedItems.map((it) => ({
        direction: it.direction,
        filename: it.filename,
        status: 'queued',
        progress: 0,
        counts: { total: 0, cars: 0, motorcycles: 0, buses: 0, trucks: 0 },
        traffic: null,
        videoDurationSec: 0,
        processedVideoFilename: null,
        error: null
      })),
      totals: { total: 0, cars: 0, motorcycles: 0, buses: 0, trucks: 0 },
      sumoSimulation: {
        requested: action === 'sumo',
        status: action === 'sumo' ? 'pending' : 'not_requested',
        error: null,
        configUsed: null,
        data: null
      }
    };

    multiBatches.set(batchId, batch);
    latestMultiBatchId = batchId;

    res.status(202).json({ success: true, data: batch });

    // Background execution of real AI detection & optional SUMO start
    (async () => {
      try {
        for (let i = 0; i < resolvedItems.length; i++) {
          const item = resolvedItems[i];
          const dirEntry = batch.directions[i];
          dirEntry.status = 'processing';
          batch.stageMessage = `Analyzing ${item.direction} (${item.filename})...`;

          try {
            const jobId = `${batchId}_${item.direction}`;
            const result = await AIService.runAnalysis({
              jobId,
              videoPath: item.videoPath,
              cameraId: item.cameraId,
              roadId: item.roadId,
              progressCallback: (progData) => {
                if (typeof progData?.progress === 'number') {
                  dirEntry.progress = progData.progress;
                  const overall = Math.round(
                    ((i + progData.progress / 100) / resolvedItems.length) * (action === 'sumo' ? 85 : 100)
                  );
                  batch.progress = Math.max(5, Math.min(99, overall));
                }
              }
            });

            const v = result?.vehicles || {};
            const durationSec = Number(result?.metadata?.durationSeconds || 15);
            const processedFilename = result?.outputs?.processedVideoFilename || null;
            const sourceFilename = item.filename || (item.videoPath ? path.basename(item.videoPath) : null);
            const annotatedVideoUrl = processedFilename
              ? `/outputs/${encodeURIComponent(processedFilename)}`
              : (sourceFilename ? `/videos/${encodeURIComponent(sourceFilename)}` : null);

            dirEntry.status = 'completed';
            dirEntry.progress = 100;
            dirEntry.counts = {
              total: Number(v.total || 0),
              cars: Number(v.cars || 0),
              motorcycles: Number(v.motorcycles || 0),
              buses: Number(v.buses || 0),
              trucks: Number(v.trucks || 0)
            };
            dirEntry.traffic = result?.traffic || null;
            dirEntry.densityLevel = result?.traffic?.densityLevel || 'LOW';
            dirEntry.congestionLevel = result?.traffic?.congestionLevel || 'LOW';
            dirEntry.vehiclesPerMinute = durationSec > 0
              ? Number(((dirEntry.counts.total / durationSec) * 60).toFixed(1))
              : 0;
            dirEntry.averageConfidence = Number(
              result?.traffic?.averageConfidence ?? result?.metadata?.averageConfidence ?? 0.85
            );
            dirEntry.videoDurationSec = durationSec;
            dirEntry.processedVideoFilename = processedFilename;
            dirEntry.annotatedVideoUrl = annotatedVideoUrl;

            // Persist completed directional job & readings to DBStore so Dashboard, Analytics & History stay in sync
            try {
              await DBStore.createJob({
                jobId,
                videoPath: item.videoPath,
                videoFilename: item.filename,
                cameraId: item.cameraId,
                roadId: item.roadId,
                status: 'completed',
                progress: 100,
                stageMessage: `Multi-direction (${item.direction}) analysis completed`,
                resultSummary: result,
                processedVideoPath: result?.outputs?.processedVideoPath || null,
                startedAt: new Date(startWallMs),
                completedAt: new Date()
              });
              if (result?.readings && Array.isArray(result.readings)) {
                const docReadings = result.readings.map((r) => {
                  const lc = r.cumulativeCounts || {};
                  return {
                    jobId,
                    cameraId: item.cameraId,
                    roadId: item.roadId,
                    timestamp: r.timestamp ? new Date(r.timestamp) : new Date(),
                    vehicleCounts: {
                      total: lc.total ?? v.total ?? 0,
                      cars: lc.car ?? lc.cars ?? v.cars ?? 0,
                      motorcycles: lc.motorcycle ?? lc.motorcycles ?? v.motorcycles ?? 0,
                      buses: lc.bus ?? lc.buses ?? v.buses ?? 0,
                      trucks: lc.truck ?? lc.trucks ?? v.trucks ?? 0
                    },
                    averageSpeedKmh: r.average_speed_kmh || result?.traffic?.averageSpeedKmh || 0,
                    trafficFlowVehiclesPerHour: r.traffic_flow_vph || result?.traffic?.averageFlowVehiclesPerHour || 0,
                    densityLevel: r.density_level || result?.traffic?.densityLevel || 'LOW',
                    congestionLevel: r.congestion_level || result?.traffic?.congestionLevel || 'LOW',
                    source: 'video',
                    analysisVersion: '1.0.0'
                  };
                });
                await DBStore.insertReadings(docReadings);
              }
            } catch (dbErr) {
              console.warn(`[BACKEND] Non-fatal DBStore save warning for ${jobId}:`, dbErr.message);
            }
          } catch (dirErr) {
            dirEntry.status = 'failed';
            dirEntry.error = dirErr.message || 'AI video processing failed';
          }

          // Recompute combined totals
          batch.totals = batch.directions.reduce(
            (acc, d) => {
              acc.total += Number(d.counts?.total || 0);
              acc.cars += Number(d.counts?.cars || 0);
              acc.motorcycles += Number(d.counts?.motorcycles || 0);
              acc.buses += Number(d.counts?.buses || 0);
              acc.trucks += Number(d.counts?.trucks || 0);
              return acc;
            },
            { total: 0, cars: 0, motorcycles: 0, buses: 0, trucks: 0 }
          );
        }

        const anySuccess = batch.directions.some((d) => d.status === 'completed');
        if (!anySuccess) {
          batch.status = 'failed';
          batch.stageMessage = 'All directional video analyses failed.';
          batch.completedAt = new Date().toISOString();
          batch.processingDurationSec = Number(((Date.now() - startWallMs) / 1000).toFixed(2));
          return;
        }

        // Compute deterministic AI Signal Recommendation from actual directional counts & density
        const completedDirs = batch.directions.filter((d) => d.status === 'completed');
        const densityWeight = { LOW: 1.0, MODERATE: 1.25, HIGH: 1.5, SEVERE: 1.8 };
        const scoredDirs = completedDirs.map((d) => {
          const total = Number(d.counts?.total || 0);
          const heavy = Number(d.counts?.buses || 0) + Number(d.counts?.trucks || 0);
          const dens = String(d.densityLevel || d.traffic?.densityLevel || 'LOW').toUpperCase();
          const demandScore = Number(((total + heavy * 0.5) * (densityWeight[dens] || 1.0)).toFixed(2));
          return {
            direction: d.direction,
            vehicleCount: total,
            densityLevel: dens,
            vehiclesPerMinute: Number(d.vehiclesPerMinute || 0),
            demandScore
          };
        }).sort((a, b) => b.demandScore - a.demandScore || b.vehicleCount - a.vehicleCount);

        const topDir = scoredDirs[0];
        const totalDemand = scoredDirs.reduce((s, x) => s + x.demandScore, 0) || 1;
        const share = topDir.demandScore / totalDemand;
        const recGreenSec = Math.max(15, Math.min(60, Math.round(15 + share * 45)));
        batch.aiRecommendation = {
          recommendedDirection: topDir.direction,
          vehicleCount: topDir.vehicleCount,
          trafficDensity: topDir.densityLevel,
          recommendedGreenDurationSec: recGreenSec,
          reason: `${topDir.direction} has the highest calculated traffic demand (${topDir.vehicleCount} vehicles, ${topDir.densityLevel} density, score ${topDir.demandScore}).`,
          currentSignalStatus: 'ADVISORY_READY',
          otherDirectionsWaiting: scoredDirs.slice(1).map((d) => ({
            direction: d.direction,
            vehicleCount: d.vehicleCount,
            trafficDensity: d.densityLevel,
            signalStatus: 'RED (Waiting)'
          })),
          demandRanking: scoredDirs
        };

        if (action === 'sumo') {
          batch.stageMessage = 'Sending extracted directional traffic to existing SUMO simulation...';
          batch.progress = 90;
          try {
            const customConfig = buildSumoConfigFromDirections(batch.directions, batch.totals);
            const simRes = await axios.post(
              `${AIService.getBaseUrl()}/simulation/start`,
              {
                scenario_id: 'balanced',
                controller_type: controllerType,
                control_mode: 'automatic',
                use_gui: useGui,
                speed_multiplier: 1.0,
                custom_config: customConfig
              },
              { timeout: 25000 }
            );
            batch.sumoSimulation = {
              requested: true,
              status: 'running',
              error: null,
              configUsed: customConfig,
              data: simRes.data?.data || null
            };
            batch.stageMessage = 'Analysis completed and SUMO simulation started.';
          } catch (sumoErr) {
            batch.sumoSimulation = {
              requested: true,
              status: 'failed',
              error: sumoErr.response?.data?.detail || sumoErr.message || 'Failed to start SUMO simulation',
              configUsed: null,
              data: null
            };
            batch.stageMessage = `Video analysis completed, but SUMO start failed: ${batch.sumoSimulation.error}`;
          }
        } else {
          batch.stageMessage = 'Multi-direction traffic analysis completed.';
        }

        batch.status = 'completed';
        batch.progress = 100;
        batch.completedAt = new Date().toISOString();
        batch.processingDurationSec = Number(((Date.now() - startWallMs) / 1000).toFixed(2));
      } catch (err) {
        batch.status = 'failed';
        batch.stageMessage = err.message || 'Multi-video processing failed';
        batch.completedAt = new Date().toISOString();
        batch.processingDurationSec = Number(((Date.now() - startWallMs) / 1000).toFixed(2));
      }
    })();
  } catch (err) {
    next(err);
  }
};
