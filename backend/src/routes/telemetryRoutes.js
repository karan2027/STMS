const express = require('express');
const router = express.Router();
const telemetryController = require('../controllers/telemetryController');

router.get('/system-health', telemetryController.getSystemHealth);

module.exports = router;
