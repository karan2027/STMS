const http = require('http');
const mongoose = require('mongoose');
const app = require('./app');
const connectDB = require('./config/db');
const Road = require('./models/Road');
const Camera = require('./models/Camera');
const Junction = require('./models/Junction');
const PoliceOfficer = require('./models/PoliceOfficer');
const EnvironmentalTelemetry = require('./models/EnvironmentalTelemetry');
const DBStore = require('./services/dbStore');
const { attachLiveWebSocket } = require('./wsLive');
const { startLiveTelemetrySync } = require('./controllers/streamController');

const PORT = process.env.PORT || 5000;

const seedInitialData = async () => {
  try {
    const roadCount = await Road.countDocuments();
    if (roadCount === 0) {
      console.log('[SEED] Seeding initial Road: ROAD001...');
      await Road.create({
        roadId: 'ROAD001',
        name: 'Grand Trunk Express Avenue (Road-001)',
        description: 'Primary 4-lane arterial road fixed-camera monitor',
        lanes: 4,
        direction: 'Two-Way'
      });
    }

    const cameraCount = await Camera.countDocuments();
    if (cameraCount === 0) {
      console.log('[SEED] Seeding initial Camera: CAM001...');
      await Camera.create({
        cameraId: 'CAM001',
        name: 'Fixed CCTV Junction Cam 01',
        roadId: 'ROAD001',
        sourceType: 'recorded_video',
        sourcePath: 'data/videos/traffic_road_01.mp4',
        fps: 30
      });
    }

    const { junctions, policeOfficers, environmentalTelemetry } = DBStore.getInitialSeedData();

    const junctionCount = await Junction.countDocuments();
    if (junctionCount === 0 && Array.isArray(junctions) && junctions.length > 0) {
      console.log(`[SEED] Seeding ${junctions.length} default junctions (JUNC001, JUNC002)...`);
      for (const junc of junctions) {
        const exists = await Junction.findOne({ junctionId: junc.junctionId });
        if (!exists) {
          const { _id, createdAt, updatedAt, ...cleanJunc } = junc;
          await Junction.create(cleanJunc);
        }
      }
    }

    const officerCount = await PoliceOfficer.countDocuments();
    if (officerCount === 0 && Array.isArray(policeOfficers) && policeOfficers.length > 0) {
      console.log(`[SEED] Seeding ${policeOfficers.length} default police patrol units...`);
      for (const off of policeOfficers) {
        const exists = await PoliceOfficer.findOne({ officerId: off.officerId });
        if (!exists) {
          const { _id, createdAt, updatedAt, ...cleanOff } = off;
          await PoliceOfficer.create(cleanOff);
        }
      }
    }

    const envCount = await EnvironmentalTelemetry.countDocuments();
    if (envCount === 0 && Array.isArray(environmentalTelemetry) && environmentalTelemetry.length > 0) {
      console.log('[SEED] Seeding initial environmental telemetry record...');
      await EnvironmentalTelemetry.insertMany(environmentalTelemetry);
    }
  } catch (err) {
    console.error(`[SEED ERROR] Failed to seed initial data: ${err.message}`);
  }
};

const startServer = async () => {
  const isConnected = await connectDB();
  if (isConnected && mongoose.connection.readyState === 1) {
    await seedInitialData();
  } else {
    console.warn('[DB WARNING] Database disconnected. Seed skipped. Install/Start MongoDB to enable data persistence.');
  }

  const server = http.createServer(app);
  attachLiveWebSocket(server);
  const telemetrySyncTimer = startLiveTelemetrySync(10000);

  server.listen(PORT, () => {
    console.log(`===========================================================`);
    console.log(`[TRAFFIC MANAGEMENT BACKEND SERVER + WEBSOCKET STARTED]`);
    console.log(`Server URL: http://localhost:${PORT}`);
    console.log(`API Base  : http://localhost:${PORT}/api`);
    console.log(`WebSocket : ws://localhost:${PORT}/ws/live`);
    console.log(`===========================================================`);
  });

  const cleanup = () => {
    clearInterval(telemetrySyncTimer);
  };
  process.on('SIGINT', cleanup);
  process.on('SIGTERM', cleanup);
};

startServer();
