const express = require('express');
const router = express.Router();
const {
  analyzeSymptoms,
  interpretXRay,
  sendAppointmentReminder
} = require('../controllers/aiController');
const { protect } = require('../middleware/auth');

// All AI and messaging routes are authenticated
router.use(protect);

router.post('/analyze-symptoms', analyzeSymptoms);
router.post('/interpret-xray', interpretXRay);
router.post('/send-reminder', sendAppointmentReminder);

module.exports = router;
